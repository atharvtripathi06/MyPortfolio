"""AI orchestration: safety -> understanding -> dialogue -> optional grounded tools."""
from __future__ import annotations

import json
import logging
import re
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import messages as msg
from app.ai.dialogue import Turn, handle_turn
from app.ai.gemini import gemini
from app.ai.nlu import Understanding, match_department, match_doctor, parse_date, understand
from app.ai.safety import screen_message
from app.core.config import settings
from app.models import Conversation, ConversationMessage, Department, Doctor, utcnow
from app.services.appointments import format_local_date, format_local_time, get_available_slots, local_today
from app.services.faq import search_faqs
from app.services.serializers import (
    conversation_dict,
    department_dict,
    doctor_dict,
    escalation_dict,
    iso_z,
)

logger = logging.getLogger("mediflow.ai")


class ToolRegistry:
    """Executes the read-only tools exposed to Gemini. Mutations stay in the state machine."""

    def __init__(self, db: Session, language: str):
        self.db = db
        self.language = language

    def call(self, name: str, args: dict[str, Any]) -> Any:
        try:
            if name == "search_hospital_faq":
                return self._search_faq(str(args.get("query", "")))
            if name == "get_departments":
                return self._departments()
            if name == "get_doctors":
                return self._doctors(str(args.get("department", "")))
            if name == "get_available_slots":
                return self._slots(str(args.get("doctor_name", "")), str(args.get("date", "")))
            return {"error": f"Unknown tool: {name}"}
        except Exception as exc:  # never leak internals to the model
            logger.warning("Tool %s failed: %s", name, exc)
            return {"error": "The information service could not complete that request."}

    def _search_faq(self, query: str) -> dict:
        rows = search_faqs(self.db, query, self.language, limit=3)
        return {
            "results": [
                {
                    "topic": row.topic,
                    "question": row.question,
                    "answer": row.answer,
                    "source": row.source,
                }
                for row, _score in rows
            ]
        }

    def _departments(self) -> dict:
        rows = self.db.scalars(select(Department).order_by(Department.name))
        return {
            "departments": [
                {
                    "name": row.name,
                    "local_name": msg.department_name(row, self.language),
                    "description": row.description,
                    "location": row.location,
                    "phone": row.phone,
                }
                for row in rows
            ]
        }

    def _doctors(self, department_query: str) -> dict:
        departments = list(self.db.scalars(select(Department)))
        department = match_department(department_query, departments) if department_query else None
        statement = select(Doctor).where(Doctor.active.is_(True)).order_by(Doctor.name)
        if department:
            statement = statement.where(Doctor.department_id == department.id)
        doctors = list(self.db.scalars(statement))
        return {
            "doctors": [
                {
                    "name": doctor.name,
                    "department": doctor.department.name,
                    "specialization": doctor.specialization,
                    "experience_years": doctor.experience_years,
                    "languages": doctor.languages,
                }
                for doctor in doctors
            ]
        }

    def _slots(self, doctor_name: str, date_text: str) -> dict:
        doctors = list(self.db.scalars(select(Doctor).where(Doctor.active.is_(True))))
        doctor = match_doctor(doctor_name, doctors)
        if doctor is None:
            return {"error": "Doctor not found", "slots": []}
        day = None
        if date_text:
            try:
                day = date.fromisoformat(date_text)
            except ValueError:
                day = parse_date(date_text)
        day = day or local_today()
        slots = get_available_slots(self.db, doctor.id, day, limit=8)
        return {
            "doctor": doctor.name,
            "date": day.isoformat(),
            "slots": [
                {
                    "start_time": iso_z(slot.start_time),
                    "label": format_local_time(slot.start_time),
                    "date_label": format_local_date(slot.start_time),
                }
                for slot in slots
            ],
        }


def _merge_understanding(
    rules: Understanding,
    extracted: dict[str, Any],
    departments: list[Department],
    doctors: list[Doctor],
) -> Understanding:
    merged = Understanding(**{**rules.__dict__})
    merged.source = "gemini+rules"
    merged.raw = {**rules.raw, "gemini": extracted}

    gemini_intent = str(extracted.get("intent") or "").upper()
    if gemini_intent and gemini_intent in {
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
    }:
        if merged.intent == "UNKNOWN_INTENT":
            merged.intent = gemini_intent

    department_slug = str(extracted.get("department_slug") or "").strip().lower()
    if department_slug and not merged.department_slug:
        for department in departments:
            if department.slug == department_slug or department.name.lower() == department_slug:
                merged.department_slug = department.slug
                break

    doctor_name = str(extracted.get("doctor_name") or "").strip()
    if doctor_name and not merged.doctor_name:
        matched = match_doctor(doctor_name, doctors)
        if matched:
            merged.doctor_name = matched.name

    date_text = str(extracted.get("date") or "").strip()
    if date_text and not merged.requested_date:
        try:
            candidate = date.fromisoformat(date_text)
            if candidate >= local_today():
                merged.requested_date = candidate
        except ValueError:
            pass

    time_text = str(extracted.get("time") or "").strip()
    if time_text and not merged.requested_time and re.fullmatch(r"\d{2}:\d{2}", time_text):
        merged.requested_time = time_text

    if not merged.patient_name:
        name = str(extracted.get("patient_name") or "").strip()
        if 2 <= len(name) <= 60:
            merged.patient_name = name

    if not merged.contact:
        contact = str(extracted.get("contact") or "").strip()
        if contact:
            merged.contact = contact

    if not merged.reference:
        reference = str(extracted.get("reference") or "").strip().upper()
        if re.fullmatch(r"MF-[A-Z0-9]{6}", reference):
            merged.reference = reference

    if merged.confirmation is None:
        confirmation = str(extracted.get("confirmation") or "").lower()
        if confirmation == "yes":
            merged.confirmation = True
        elif confirmation == "no":
            merged.confirmation = False

    return merged


def _history(db: Session, conversation: Conversation, limit: int = 10) -> list[dict]:
    rows = list(
        self_messages(db, conversation.id, limit)
    )
    return [{"role": row.role, "message": row.message} for row in rows]


def self_messages(db: Session, conversation_id: str, limit: int = 10):
    return db.scalars(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.timestamp.desc(), ConversationMessage.id.desc())
        .limit(limit)
    ).all()[::-1]


def start_conversation(db: Session, language: str = "en", channel: str = "web") -> dict:
    conversation = Conversation(
        channel=channel,
        language=language,
        intent="UNKNOWN_INTENT",
        stage="IDLE",
        status="active",
        collected={},
        ai_provider=settings.ai_provider,
    )
    db.add(conversation)
    db.flush()
    greeting = msg.t("greeting", language)
    quick_replies = msg.quick(language, "book", "departments", "doctors", "hours", "human")
    assistant_message = ConversationMessage(
        conversation_id=conversation.id,
        role="assistant",
        message=greeting,
        intent="UNKNOWN_INTENT",
        meta={"quick_replies": quick_replies, "cards": [], "provider": settings.ai_provider},
    )
    db.add(assistant_message)
    conversation.summary = "Conversation started"
    db.commit()
    db.refresh(conversation)
    data = conversation_dict(conversation, include_messages=True)
    data["ai_provider"] = conversation.ai_provider
    return data


async def process_message(
    db: Session, conversation: Conversation, text: str, language: str
) -> dict:
    conversation.language = language
    if conversation.status == "closed":
        conversation.status = "active"
        conversation.ended_at = None

    patient_message = ConversationMessage(
        conversation_id=conversation.id,
        role="patient",
        message=text,
        timestamp=utcnow(),
    )
    db.add(patient_message)
    db.flush()

    safety = screen_message(text)
    provider = settings.ai_provider
    ai_note: str | None = None

    departments = list(db.scalars(select(Department)))
    doctors = list(db.scalars(select(Doctor).where(Doctor.active.is_(True))))
    rules = understand(text, departments=departments, doctors=doctors)

    if gemini.enabled and not safety.is_red_flag:
        try:
            extracted = await gemini.understand(
                message=text,
                language=language,
                stage=conversation.stage,
                collected=conversation.collected or {},
                departments=[{"slug": d.slug, "name": d.name} for d in departments],
                doctors=[
                    {"name": d.name, "department": d.department.name if d.department else ""}
                    for d in doctors
                ],
                today=local_today(),
                history=_history(db, conversation),
            )
            if extracted:
                rules = _merge_understanding(rules, extracted, departments, doctors)
                provider = "gemini"
            else:
                ai_note = "Gemini returned no structured result; the rule engine handled this turn."
        except Exception as exc:
            logger.warning("Gemini understanding failed: %s", exc)
            ai_note = "Gemini was unavailable; the rule engine handled this turn."
            provider = "demo-rules"

    turn: Turn = handle_turn(db, conversation, text, language, rules)
    tools_used: list[str] = []

    if (
        gemini.enabled
        and not safety.is_red_flag
        and turn.intent == "HOSPITAL_FAQ"
        and turn.stage == "IDLE"
    ):
        try:
            registry = ToolRegistry(db, language)
            answer, tools_used = await gemini.answer_with_tools(
                question=text,
                language=language,
                history=_history(db, conversation),
                registry=registry,
            )
            if answer:
                turn.reply = answer
                turn.cards = []
                provider = "gemini-tools"
        except Exception as exc:
            logger.warning("Gemini tool call failed: %s", exc)
            ai_note = "Gemini tools were unavailable; the approved FAQ entry was used instead."

    conversation.intent = turn.intent
    conversation.stage = turn.stage
    conversation.status = turn.status
    conversation.ai_provider = provider
    if turn.escalation:
        conversation.summary = turn.escalation.get("summary") or conversation.summary
    else:
        conversation.summary = f"{turn.intent}: {turn.reply[:300]}"

    meta = {
        "quick_replies": turn.quick_replies,
        "cards": turn.cards,
        "provider": provider,
        "safety": turn.safety,
        "appointment_reference": (turn.appointment or {}).get("reference"),
        "escalation_reference": (turn.escalation or {}).get("reference"),
        "tools_used": tools_used,
        "ai_note": ai_note,
        "understanding_source": rules.source,
    }
    assistant_message = ConversationMessage(
        conversation_id=conversation.id,
        role="assistant",
        message=turn.reply,
        timestamp=utcnow(),
        intent=turn.intent,
        meta=meta,
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    return {
        "conversation_id": conversation.id,
        "message": {
            "id": assistant_message.id,
            "role": "assistant",
            "message": assistant_message.message,
            "timestamp": iso_z(assistant_message.timestamp),
            "intent": assistant_message.intent,
            "meta": meta,
        },
        "reply": turn.reply,
        "intent": turn.intent,
        "language": language,
        "stage": turn.stage,
        "status": turn.status,
        "quick_replies": turn.quick_replies,
        "cards": turn.cards,
        "appointment": turn.appointment,
        "escalation": turn.escalation,
        "safety": turn.safety,
        "provider": provider,
        "ai_note": ai_note,
        "tools_used": tools_used,
    }
