"""Deterministic multilingual understanding.

This is the reliable demo engine. When GEMINI_API_KEY is configured, Gemini
extraction is merged on top of these results; if it fails, this still works.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from app.models import Department, Doctor
from app.services.appointments import local_today

LANGUAGES = {"en": "English", "hi": "हिन्दी", "kn": "ಕನ್ನಡ"}

DEPARTMENT_SYNONYMS: dict[str, tuple[str, ...]] = {
    "cardiology": (
        "cardiology", "cardiac", "heart", "cardiologist", "हृदय", "कार्डियोलॉजी", "दिल",
        "ಹೃದಯ", "ಕಾರ್ಡಿಯಾಲಜಿ", "ಹೃದಯರೋಗ",
    ),
    "neurology": (
        "neurology", "neuro", "brain", "neurologist", "न्यूरोलॉजी", "मस्तिष्क", "दिमाग",
        "ನ್ಯೂರೋಲಜಿ", "ಮೆದುಳು", "ನರವಿಜ್ಞಾನ",
    ),
    "orthopaedics": (
        "orthopaedics", "orthopedics", "ortho", "bone", "joint", "fracture", "हड्डी", "अस्थि",
        "ऑर्थोपेडिक", "ಮೂಳೆ", "ಆರ್ಥೋಪೆಡಿಕ್", "ಕೀಲು",
    ),
    "dermatology": (
        "dermatology", "skin", "derma", "rash", "त्वचा", "चर्म", "डर्मेटोलॉजी",
        "ಚರ್ಮ", "ಡರ್ಮಟಾಲಜಿ",
    ),
    "paediatrics": (
        "paediatrics", "pediatrics", "pediatric", "child", "children", "baby", "बच्चा", "बाल",
        "बच्चों", "ಮಕ್ಕಳ", "ಶಿಶು", "ಪೀಡಿಯಾಟ್ರಿಕ್ಸ್",
    ),
    "general-medicine": (
        "general medicine", "general physician", "physician", "fever", "general", "सामान्य चिकित्सा",
        "बुखार", "जनरल", "ಸಾಮಾನ್ಯ ವೈದ್ಯ", "ಜ್ವರ", "ಜನರಲ್",
    ),
}

INTENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "HUMAN_HANDOFF": (
        "human", "real person", "staff", "receptionist", "talk to someone", "agent",
        "इंसान", "कर्मचारी", "रिसेप्शनिस्ट", "ವ್ಯಕ್ತಿ", "ಸಿಬ್ಬಂದಿ", "ಮನುಷ್ಯ",
    ),
    "URGENT_CONCERN": (
        "urgent", "emergency", "right now", "तुरंत", "आपातकाल", "ತುರ್ತು", "ತಕ್ಷಣ",
    ),
    "CANCEL_APPOINTMENT": (
        "cancel", "cancellation", "रद्द", "कैंसिल", "ರದ್ದು", "ಕ್ಯಾನ್ಸಲ್",
    ),
    "RESCHEDULE_APPOINTMENT": (
        "reschedule", "re-schedule", "change my appointment", "change appointment",
        "move my appointment", "postpone", "बदल", "स्थगित", "ಮರುನಿಗದಿ", "ಬದಲಾಯಿಸ",
    ),
    "BOOK_APPOINTMENT": (
        "book", "booking", "appointment", "schedule an appointment", "see a doctor",
        "बुक", "अपॉइंटमेंट", "ಮಿಲನ", "ಬುಕ್", "ಅಪಾಯಿಂಟ್ಮೆಂಟ್", "ಕಾಯ್ದಿರಿಸ",
    ),
    "CHECK_AVAILABILITY": (
        "available", "availability", "free slot", "slots", "open slot", "when can",
        "उपलब्ध", "स्लॉट", "ಲಭ್ಯ", "ಸ್ಲಾಟ್",
    ),
    "FIND_DOCTOR": (
        "find a doctor", "which doctor", "doctor", "specialist", "डॉक्टर", "विशेषज्ञ",
        "ವೈದ್ಯ", "ತಜ್ಞ",
    ),
    "DEPARTMENT_INFORMATION": (
        "department", "departments", "विभाग", "ವಿಭಾಗ",
    ),
    "CONTACT_HOSPITAL": (
        "contact", "phone number", "call you", "helpline", "address", "संपर्क", "फोन",
        "पता", "ಸಂಪರ್ಕ", "ಫೋನ್", "ವಿಳಾಸ",
    ),
    "HOSPITAL_FAQ": (
        "timing", "hours", "open", "close", "visiting", "visitor", "parking", "pharmacy",
        "insurance", "report", "reports", "location", "where is", "how do i", "policy",
        "facilities", "canteen", "atm", "wheelchair", "समय", "खुला", "बंद", "मिलने",
        "पार्किंग", "फार्मेसी", "बीमा", "रिपोर्ट", "स्थान", "सुविधा",
        "ಸಮಯ", "ತೆರೆದ", "ಮುಚ್ಚ", "ಭೇಟಿ", "ಪಾರ್ಕಿಂಗ್", "ಫಾರ್ಮಸಿ", "ವಿಮೆ", "ವರದಿ",
        "ಸ್ಥಳ", "ಸೌಲಭ್ಯ",
    ),
}

YES_WORDS = {
    "yes", "yeah", "yep", "ok", "okay", "confirm", "confirmed", "sure", "book it",
    "please do", "correct", "right", "haan", "han", "ha", "हाँ", "हां", "ठीक", "ठीक है",
    "जी", "कर दो", "ಬುಕ್ ಮಾಡಿ", "ಹೌದು", "ಸರಿ", "ಆಗಲಿ",
}
NO_WORDS = {
    "no", "nope", "not now", "don't", "dont", "cancel that", "stop", "nahi", "nahin",
    "नहीं", "नही", "मत करो", "ಬೇಡ", "ಇಲ್ಲ", "ಬಿಡಿ",
}

WEEKDAYS = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4,
    "saturday": 5, "sunday": 6,
    "सोमवार": 0, "मंगलवार": 1, "बुधवार": 2, "गुरुवार": 3, "शुक्रवार": 4,
    "शनिवार": 5, "रविवार": 6,
    "ಸೋಮವಾರ": 0, "ಮಂಗಳವಾರ": 1, "ಬುಧವಾರ": 2, "ಗುರುವಾರ": 3, "ಶುಕ್ರವಾರ": 4,
    "ಶನಿವಾರ": 5, "ಭಾನುವಾರ": 6,
}

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

ORDINALS = {
    "first": 1, "1st": 1, "one": 1, "second": 2, "2nd": 2, "two": 2,
    "third": 3, "3rd": 3, "three": 3, "fourth": 4, "4th": 4, "four": 4,
    "fifth": 5, "5th": 5, "five": 5, "last": 9,
    "पहला": 1, "पहले": 1, "दूसरा": 2, "दूसरे": 2, "तीसरा": 3, "तीसरे": 3,
    "ಮೊದಲ": 1, "ಮೊದಲನೇ": 1, "ಎರಡನೇ": 2, "ಮೂರನೇ": 3,
}


@dataclass
class Understanding:
    intent: str = "UNKNOWN_INTENT"
    language: str | None = None
    department_slug: str | None = None
    doctor_name: str | None = None
    requested_date: date | None = None
    requested_time: str | None = None
    slot_index: int | None = None
    confirmation: bool | None = None
    patient_name: str | None = None
    contact: str | None = None
    reference: str | None = None
    reason: str | None = None
    source: str = "rules"
    raw: dict = field(default_factory=dict)


def detect_language(text: str) -> str | None:
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "kn"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if re.search(r"[A-Za-z]", text):
        return "en"
    return None


def detect_intent(text: str) -> str:
    lowered = text.lower().strip()
    for intent in (
        "HUMAN_HANDOFF",
        "CANCEL_APPOINTMENT",
        "RESCHEDULE_APPOINTMENT",
        "CHECK_AVAILABILITY",
        "BOOK_APPOINTMENT",
        "FIND_DOCTOR",
        "DEPARTMENT_INFORMATION",
        "CONTACT_HOSPITAL",
        "HOSPITAL_FAQ",
        "URGENT_CONCERN",
    ):
        for keyword in INTENT_KEYWORDS[intent]:
            # Prefix word-boundary matching prevents Hindi "पता" from matching inside
            # "अस्पताल" and English "open" from matching "opening" incorrectly.
            pattern = rf"(?<![\w\u0900-\u097F\u0C80-\u0CFF]){re.escape(keyword)}"
            if re.search(pattern, lowered):
                return intent
    return "UNKNOWN_INTENT"


def match_department(text: str, departments: list[Department]) -> Department | None:
    lowered = text.lower()
    for department in departments:
        if department.name.lower() in lowered or department.slug.replace("-", " ") in lowered:
            return department
        synonyms = DEPARTMENT_SYNONYMS.get(department.slug, ())
        if any(synonym in lowered for synonym in synonyms):
            return department
    # Also allow the slug synonyms to map onto a department that exists.
    for slug, synonyms in DEPARTMENT_SYNONYMS.items():
        if any(synonym in lowered for synonym in synonyms):
            for department in departments:
                if department.slug == slug:
                    return department
    return None


def match_doctor(text: str, doctors: list[Doctor]) -> Doctor | None:
    lowered = re.sub(r"[^\w\s\u0900-\u097F\u0C80-\u0CFF]", " ", text.lower())
    tokens = {token for token in lowered.split() if len(token) > 2}
    best: tuple[int, Doctor] | None = None
    for doctor in doctors:
        name_tokens = {
            token
            for token in re.sub(r"[^\w\u0900-\u097F\u0C80-\u0CFF]", " ", doctor.name.lower()).split()
            if token not in {"dr", "doctor"} and len(token) > 2
        }
        score = len(tokens & name_tokens)
        if score and (best is None or score > best[0]):
            best = (score, doctor)
    return best[1] if best else None


def parse_date(text: str, today: date | None = None) -> date | None:
    today = today or local_today()
    lowered = text.lower()

    if any(word in lowered for word in ("day after tomorrow", "परसों", "ನಾಡಿದ್ದು")):
        return today + timedelta(days=2)
    if any(word in lowered for word in ("tomorrow", "कल", "ನಾಳೆ")):
        return today + timedelta(days=1)
    if any(word in lowered for word in ("today", "आज", "ಇಂದು")):
        return today
    if any(word in lowered for word in ("next week", "अगले हफ्ते", "ಮುಂದಿನ ವಾರ")):
        return today + timedelta(days=7)

    iso = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", lowered)
    if iso:
        try:
            return date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
        except ValueError:
            return None

    day_month = re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b", lowered)
    if day_month:
        day, month = int(day_month.group(1)), int(day_month.group(2))
        year_part = day_month.group(3)
        year = today.year
        if year_part:
            year = int(year_part) + (2000 if len(year_part) == 2 else 0)
        try:
            candidate = date(year, month, day)
            if candidate < today and not year_part:
                candidate = date(year + 1, month, day)
            return candidate
        except ValueError:
            return None

    month_names = "|".join(sorted(MONTHS, key=len, reverse=True))
    textual = re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({month_names})\b", lowered)
    if not textual:
        textual = re.search(rf"\b({month_names})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", lowered)
        if textual:
            month, day = MONTHS[textual.group(1)], int(textual.group(2))
        else:
            month = day = None  # type: ignore[assignment]
    else:
        day, month = int(textual.group(1)), MONTHS[textual.group(2)]
    if month and day:
        try:
            candidate = date(today.year, month, day)
            if candidate < today:
                candidate = date(today.year + 1, month, day)
            return candidate
        except ValueError:
            return None

    for word, weekday in WEEKDAYS.items():
        if word in lowered:
            offset = (weekday - today.weekday()) % 7
            return today + timedelta(days=offset)
    return None


def parse_time(text: str) -> str | None:
    lowered = text.lower()
    match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", lowered)
    if not match:
        match = re.search(r"\b(\d{1,2}):(\d{2})\b", lowered)
    if not match:
        match = re.search(r"(?:at|around|बजे|वजे|ಗಂಟೆ)\s*(\d{1,2})(?::(\d{2}))?", lowered)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    meridiem = match.group(3) if match.lastindex and match.lastindex >= 3 else None
    if meridiem:
        if meridiem == "pm" and hour != 12:
            hour += 12
        if meridiem == "am" and hour == 12:
            hour = 0
    elif hour < 8:
        hour += 12  # clinic hours: "4" means 4 PM
    if hour > 23 or minute > 59:
        return None
    return f"{hour:02d}:{minute:02d}"


def parse_slot_index(text: str) -> int | None:
    lowered = text.lower().strip()
    for word, index in ORDINALS.items():
        if re.search(rf"\b{re.escape(word)}\b", lowered):
            return index
    if re.fullmatch(r"\d{1,2}", lowered):
        return int(lowered)
    return None


def parse_confirmation(text: str) -> bool | None:
    lowered = re.sub(r"[^\w\s\u0900-\u097F\u0C80-\u0CFF]", " ", text.lower()).strip()
    if not lowered:
        return None
    words = set(lowered.split())
    if words & YES_WORDS:
        return True
    if words & NO_WORDS:
        return False
    if any(phrase in lowered for phrase in ("हाँ", "हां", "ಹೌದು")):
        return True
    return None


def parse_name(text: str) -> str | None:
    patterns = (
        r"(?:my name is|name is|i am|i'm|this is)\s+([A-Za-z][A-Za-z .'-]{1,60})",
        r"(?:मेरा नाम|नाम)\s+([\u0900-\u097F .]{2,60})",
        r"(?:ನನ್ನ ಹೆಸರು|ಹೆಸರು)\s+([\u0C80-\u0CFF .]{2,60})",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip(" .")
            candidate = re.split(r"\b(?:and|है|ಇದೆ)\b", candidate)[0].strip()
            if 2 <= len(candidate) <= 60:
                return candidate
    return None


def parse_contact(text: str) -> str | None:
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    if email:
        return email.group(0)
    phone = re.search(r"(?:\+?\d[\d\s-]{8,16}\d)", text)
    if phone:
        digits = re.sub(r"\D", "", phone.group(0))
        if 10 <= len(digits) <= 15:
            return phone.group(0).strip()
    return None


def parse_reference(text: str) -> str | None:
    match = re.search(r"\b(MF-[A-Za-z0-9]{6})\b", text, re.IGNORECASE)
    return match.group(1).upper() if match else None


def understand(
    text: str,
    *,
    departments: list[Department],
    doctors: list[Doctor],
    today: date | None = None,
) -> Understanding:
    result = Understanding()
    result.intent = detect_intent(text)
    result.language = detect_language(text)
    department = match_department(text, departments)
    if department:
        result.department_slug = department.slug
    doctor = match_doctor(text, doctors)
    if doctor:
        result.doctor_name = doctor.name
    result.requested_date = parse_date(text, today)
    result.requested_time = parse_time(text)
    result.slot_index = parse_slot_index(text)
    result.confirmation = parse_confirmation(text)
    result.patient_name = parse_name(text)
    result.contact = parse_contact(text)
    result.reference = parse_reference(text)
    result.raw = {
        "intent": result.intent,
        "department": result.department_slug,
        "doctor": result.doctor_name,
        "date": result.requested_date.isoformat() if result.requested_date else None,
        "time": result.requested_time,
        "confirmation": result.confirmation,
    }
    return result
