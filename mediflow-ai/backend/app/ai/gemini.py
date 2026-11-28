"""Optional Google Gemini integration.

Two capabilities are implemented over the REST API:
1. Structured understanding (intent + entities) merged with the rule engine.
2. A real function-calling loop for grounded hospital information.

If the API key is missing or the call fails, the deterministic engine remains in
charge and the UI labels the assistant as "Demo rules". No fabricated success.
"""
from __future__ import annotations

import json
import re
from datetime import date
from typing import Any

import httpx

from app.ai import messages as msg
from app.core.config import settings

INTENTS = {
    "BOOK_APPOINTMENT",
    "CHECK_AVAILABILITY",
    "RESCHEDULE_APPOINTMENT",
    "CANCEL_APPOINTMENT",
    "FIND_DOCTOR",
    "HOSPITAL_FAQ",
    "DEPARTMENT_INFORMATION",
    "CONTACT_HOSPITAL",
    "HUMAN_HANDOFF",
    "URGENT_CONCERN",
    "UNKNOWN_INTENT",
}

TOOL_DECLARATIONS = [
    {
        "name": "search_hospital_faq",
        "description": "Search the hospital's approved FAQ knowledge base. Use this before answering any hospital information question.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "The patient's question or key topic."}
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_departments",
        "description": "List the hospital's departments with location and description.",
        "parameters": {"type": "OBJECT", "properties": {}},
    },
    {
        "name": "get_doctors",
        "description": "List active doctors, optionally filtered by department name or slug.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "department": {"type": "STRING", "description": "Department name or slug, optional."}
            },
        },
    },
    {
        "name": "get_available_slots",
        "description": "Get real available appointment slots for a doctor on a date. Never invent slots.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "doctor_name": {"type": "STRING"},
                "date": {"type": "STRING", "description": "Date as YYYY-MM-DD or 'tomorrow'."},
            },
            "required": ["doctor_name"],
        },
    },
]


class GeminiUnavailable(RuntimeError):
    pass


class GeminiClient:
    def __init__(self) -> None:
        self.api_key = settings.gemini_api_key
        self.model = settings.gemini_model
        self.base_url = settings.gemini_base_url.rstrip("/")

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    async def _post(self, payload: dict) -> dict:
        if not self.enabled:
            raise GeminiUnavailable("GEMINI_API_KEY is not configured")
        url = f"{self.base_url}/models/{self.model}:generateContent"
        async with httpx.AsyncClient(timeout=25.0) as client:
            response = await client.post(
                url,
                params={"key": self.api_key},
                json=payload,
                headers={"Content-Type": "application/json"},
            )
        if response.status_code >= 400:
            raise GeminiUnavailable(f"Gemini HTTP {response.status_code}: {response.text[:300]}")
        return response.json()

    @staticmethod
    def _text_from_response(data: dict) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        return "".join(part.get("text", "") for part in parts if part.get("text")).strip()

    async def understand(
        self,
        *,
        message: str,
        language: str,
        stage: str,
        collected: dict,
        departments: list[dict],
        doctors: list[dict],
        today: date,
        history: list[dict],
    ) -> dict[str, Any] | None:
        system = (
            "You are the intent and entity extractor for a hospital reception assistant. "
            "Return ONLY a JSON object. Never diagnose, prescribe, or invent doctors, slots or policies. "
            "The patient may write in English, Hindi or Kannada. Normalise to these fields:\n"
            '{"intent": one of ' + json.dumps(sorted(INTENTS)) + ', '
            '"department_slug": string or "", "doctor_name": string or "", '
            '"date": "YYYY-MM-DD" or "", "time": "HH:MM" or "", '
            '"patient_name": string or "", "contact": string or "", '
            '"reference": "MF-XXXXXX" or "", "confirmation": "yes" | "no" | "unknown", '
            '"language": "en" | "hi" | "kn"}\n'
            "Use empty strings when the message does not contain a value. Do not guess dates."
        )
        prompt = json.dumps(
            {
                "today": today.isoformat(),
                "selected_language": language,
                "conversation_stage": stage,
                "already_collected": collected,
                "departments": departments,
                "doctors": doctors,
                "recent_messages": history[-8:],
                "latest_patient_message": message,
            },
            ensure_ascii=False,
        )
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 512,
                "responseMimeType": "application/json",
            },
        }
        data = await self._post(payload)
        text = self._text_from_response(data)
        if not text:
            return None
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if not match:
                return None
            try:
                parsed = json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
        return parsed if isinstance(parsed, dict) else None

    async def answer_with_tools(
        self,
        *,
        question: str,
        language: str,
        history: list[dict],
        registry: Any,
        max_steps: int = 4,
    ) -> tuple[str | None, list[str]]:
        """Run a Gemini function-calling loop against real backend tools."""
        language_name = msg.LANGUAGE_NAMES.get(language, {}).get(language, "English")
        system = (
            f"You are MediFlow, the reception assistant at {settings.hospital_name}. "
            f"Reply in {language_name}. Answer ONLY from the tool results. "
            "Never invent hospital policies, doctors, availability, prices, or booking references. "
            "If the tools return no approved information, say clearly that you do not have approved "
            "information and offer hospital staff. Never diagnose, interpret reports, prescribe, or "
            "give treatment advice. Keep the reply to 2-4 short sentences."
        )
        contents: list[dict] = []
        for item in history[-8:]:
            role = "user" if item.get("role") == "patient" else "model"
            text = item.get("message", "")
            if text:
                contents.append({"role": role, "parts": [{"text": text}]})
        contents.append({"role": "user", "parts": [{"text": question}]})
        tools_used: list[str] = []

        for _ in range(max_steps):
            payload = {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": contents,
                "tools": [{"functionDeclarations": TOOL_DECLARATIONS}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 700},
            }
            data = await self._post(payload)
            candidates = data.get("candidates") or []
            if not candidates:
                return None, tools_used
            content = candidates[0].get("content") or {}
            parts = content.get("parts") or []
            calls = [part["functionCall"] for part in parts if part.get("functionCall")]
            if not calls:
                text = "".join(part.get("text", "") for part in parts if part.get("text")).strip()
                return (text or None), tools_used
            contents.append({"role": "model", "parts": parts})
            response_parts = []
            for call in calls:
                name = call.get("name", "")
                args = call.get("args") or {}
                result = registry.call(name, args)
                tools_used.append(name)
                response_parts.append(
                    {
                        "functionResponse": {
                            "name": name,
                            "response": {"result": result},
                        }
                    }
                )
            contents.append({"role": "user", "parts": response_parts})
        return None, tools_used


gemini = GeminiClient()
