"""Conversation state machine for the reception workflow.

The state machine owns every transactional decision. The LLM can enrich
understanding and answer grounded FAQs, but it cannot bypass validation or
invent a booking. This keeps the demo reliable without an API key and keeps
mutations safe when Gemini is enabled.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import messages as msg
from app.ai.nlu import Understanding, match_department, match_doctor, parse_date, parse_slot_index
from app.ai.safety import CLINICAL_GUIDANCE, EMERGENCY_GUIDANCE, SafetyAssessment, screen_message
from app.core.config import settings
from app.models import Appointment, AvailabilitySlot, Conversation, Department, Doctor, utcnow
from app.services.appointments import (
    HOSPITAL_TZ,
    book_appointment,
    cancel_appointment,
    format_local_date,
    format_local_time,
    get_available_slots,
    get_appointment_by_reference,
    local_today,
    reschedule_appointment,
    validate_contact,
)
from app.services.errors import MediFlowError, NotFoundError, SlotUnavailableError
from app.services.escalations import create_escalation
from app.services.faq import best_faq
from app.services.serializers import appointment_dict, doctor_dict, escalation_dict, iso_z

BOOKING_STAGES = {
    "BOOK_DEPARTMENT",
    "BOOK_DOCTOR",
    "BOOK_DATE",
    "BOOK_SLOT",
    "BOOK_NAME",
    "BOOK_CONTACT",
    "BOOK_CONFIRM",
    "BOOK_COMPLETED",
}
RESCHEDULE_STAGES = {"RESCHEDULE_REF", "RESCHEDULE_DATE", "RESCHEDULE_SLOT", "RESCHEDULE_CONFIRM"}
CANCEL_STAGES = {"CANCEL_REF", "CANCEL_CONFIRM"}
RESET_PHRASES = (
    "start over", "main menu", "reset", "restart", "फिर से शुरू", "मुख्य मेनू", "रीसेट",
    "ಮತ್ತೆ ಪ್ರಾರಂಭ", "ಮುಖ್ಯ ಮೆನು", "ಮರುಹೊಂದಿಸಿ",
)
GREETINGS = {"hi", "hello", "hey", "namaste", "नमस्ते", "नमस्कार", "ನಮಸ್ಕಾರ", "ಹಾಯ್"}


@dataclass
class Turn:
    reply: str
    intent: str = "UNKNOWN_INTENT"
    stage: str = "IDLE"
    language: str = "en"
    quick_replies: list[str] = field(default_factory=list)
    cards: list[dict] = field(default_factory=list)
    appointment: dict | None = None
    escalation: dict | None = None
    safety: dict | None = None
    status: str = "active"


def _update_collected(conversation: Conversation, **values) -> dict:
    data = dict(conversation.collected or {})
    data.update(values)
    conversation.collected = data
    return data


def _clear_collected(conversation: Conversation) -> None:
    conversation.collected = {}


def _set_stage(conversation: Conversation, stage: str) -> None:
    conversation.stage = stage


def _intent(conversation: Conversation, intent: str) -> str:
    if intent and intent != "UNKNOWN_INTENT":
        conversation.intent = intent
    return conversation.intent


def _dept(db: Session, department_id: int | None) -> Department | None:
    if not department_id:
        return None
    return db.get(Department, department_id)


def _doc(db: Session, doctor_id: int | None) -> Doctor | None:
    if not doctor_id:
        return None
    return db.get(Doctor, doctor_id)


def _department_doctors(db: Session, department_id: int) -> list[Doctor]:
    return list(
        db.scalars(
            select(Doctor)
            .where(Doctor.department_id == department_id, Doctor.active.is_(True))
            .order_by(Doctor.name)
        )
    )


def _department_card(department: Department, language: str) -> dict:
    return {
        "id": department.id,
        "slug": department.slug,
        "name": department.name,
        "local_name": msg.department_name(department, language),
        "description": department.description,
        "location": department.location,
        "doctor_count": len([d for d in department.doctors if d.active]),
    }


def _slot_options(
    db: Session,
    *,
    department: Department,
    doctor: Doctor | None,
    day: date,
    language: str,
    limit: int = 6,
) -> list[dict]:
    doctors = [doctor] if doctor else _department_doctors(db, department.id)
    slots: list[AvailabilitySlot] = []
    for candidate in doctors:
        slots.extend(get_available_slots(db, candidate.id, day, limit=3))
    slots.sort(key=lambda item: item.start_time)
    slots = slots[:limit]
    options = []
    for slot in slots:
        options.append(
            {
                "slot_id": slot.id,
                "doctor_id": slot.doctor_id,
                "doctor_name": slot.doctor.name,
                "department": department.name,
                "start_time": iso_z(slot.start_time),
                "label": format_local_time(slot.start_time),
                "local_date": format_local_date(slot.start_time),
            }
        )
    return options


def _find_next_slot_day(
    db: Session, *, department: Department, doctor: Doctor | None, start: date, days: int = 14
) -> tuple[date, list[dict]] | None:
    for offset in range(1, days + 1):
        candidate = start + timedelta(days=offset)
        options = _slot_options(
            db, department=department, doctor=doctor, day=candidate, language="en", limit=6
        )
        if options:
            return candidate, options
    return None


def _slot_lines(options: list[dict]) -> str:
    return "\n".join(
        f"{index}. {option['label']} — {option['doctor_name']}"
        for index, option in enumerate(options, start=1)
    )


def _slot_cards(options: list[dict]) -> list[dict]:
    return [{"type": "slots", "items": options}]


def _doctor_cards(doctors: list[Doctor]) -> list[dict]:
    return [{"type": "doctors", "items": [doctor_dict(doctor) for doctor in doctors]}]


def _department_cards(departments: list[Department], language: str) -> list[dict]:
    return [
        {"type": "departments", "items": [_department_card(department, language) for department in departments]}
    ]


def _escalation_card(escalation) -> dict:
    return {"type": "escalation", "escalation": escalation_dict(escalation)}


def _appointment_card(appointment: Appointment) -> dict:
    return {"type": "appointment", "appointment": appointment_dict(appointment)}


def _summary(db: Session, conversation: Conversation, text: str) -> None:
    recent = conversation.messages[-4:] if conversation.messages else []
    parts = [f"{m.role}: {m.message[:120]}" for m in recent]
    conversation.summary = (" | ".join(parts) + f" | latest: {text[:120]}")[-900:]


def _reset_flow(conversation: Conversation) -> None:
    _clear_collected(conversation)
    _set_stage(conversation, "IDLE")
    conversation.status = "active"
    conversation.escalation_status = "none" if conversation.escalation_status == "none" else conversation.escalation_status


def _handle_safety(
    db: Session, conversation: Conversation, text: str, language: str, assessment: SafetyAssessment
) -> Turn:
    collected = conversation.collected or {}
    escalation, created = create_escalation(
        db,
        conversation=conversation,
        reason=assessment.reason,
        priority=assessment.priority,
        patient_contact=collected.get("contact"),
    )
    if assessment.emergency:
        base = EMERGENCY_GUIDANCE.get(language, EMERGENCY_GUIDANCE["en"])
    else:
        base = CLINICAL_GUIDANCE.get(language, CLINICAL_GUIDANCE["en"])
    note_key = "escalation_note_created" if created else "escalation_note_existing"
    note = msg.t(note_key, language, reference=escalation.reference)
    conversation.intent = "URGENT_CONCERN"
    conversation.stage = "ESCALATED"
    conversation.status = "escalated"
    _summary(db, conversation, text)
    return Turn(
        reply=f"{base}\n\n{note}",
        intent="URGENT_CONCERN",
        stage="ESCALATED",
        language=language,
        quick_replies=msg.quick(language, "book", "main"),
        cards=[_escalation_card(escalation)],
        escalation=escalation_dict(escalation),
        safety={
            "category": assessment.category,
            "priority": assessment.priority,
            "emergency": assessment.emergency,
            "reason": assessment.reason,
        },
        status="escalated",
    )


def _start_handoff(
    db: Session, conversation: Conversation, text: str, language: str, *, priority: str = "high",
    reason: str = "Patient requested a human receptionist",
) -> Turn:
    escalation, created = create_escalation(
        db,
        conversation=conversation,
        reason=reason,
        priority=priority,
        patient_contact=(conversation.collected or {}).get("contact"),
    )
    key = "handoff_created" if created else "handoff_existing"
    conversation.intent = "HUMAN_HANDOFF"
    conversation.stage = "ESCALATED"
    conversation.status = "escalated"
    _summary(db, conversation, text)
    return Turn(
        reply=msg.t(key, language, reference=escalation.reference),
        intent="HUMAN_HANDOFF",
        stage="ESCALATED",
        language=language,
        quick_replies=msg.quick(language, "book", "hours", "main"),
        cards=[_escalation_card(escalation)],
        escalation=escalation_dict(escalation),
        status="escalated",
    )


def _ask_department(language: str) -> tuple[str, list[str]]:
    return msg.t("ask_department", language), msg.quick(language, "departments", "human")


def _ask_doctor(language: str, department: Department) -> tuple[str, list[str]]:
    return (
        msg.t("ask_doctor", language, department=msg.department_name(department, language)),
        [msg.t("any_doctor", language)],
    )


def _advance_booking(
    db: Session, conversation: Conversation, language: str, understanding: Understanding
) -> Turn:
    """Move the booking workflow forward based on what is already collected."""
    collected = dict(conversation.collected or {})
    department = _dept(db, collected.get("department_id"))
    doctor = _doc(db, collected.get("doctor_id"))

    if department is None:
        _set_stage(conversation, "BOOK_DEPARTMENT")
        reply, quick = _ask_department(language)
        departments = list(db.scalars(select(Department).order_by(Department.name)))
        return Turn(
            reply=reply,
            intent="BOOK_APPOINTMENT",
            stage="BOOK_DEPARTMENT",
            language=language,
            quick_replies=quick,
            cards=_department_cards(departments, language),
        )

    if not collected.get("doctor_choice_done"):
        _set_stage(conversation, "BOOK_DOCTOR")
        reply, quick = _ask_doctor(language, department)
        doctors = _department_doctors(db, department.id)
        return Turn(
            reply=reply,
            intent="BOOK_APPOINTMENT",
            stage="BOOK_DOCTOR",
            language=language,
            quick_replies=quick,
            cards=_doctor_cards(doctors),
        )

    requested_day = None
    if collected.get("date"):
        try:
            requested_day = date.fromisoformat(collected["date"])
        except ValueError:
            requested_day = None
    if requested_day is None:
        _set_stage(conversation, "BOOK_DATE")
        return Turn(
            reply=msg.t("ask_date", language),
            intent="BOOK_APPOINTMENT",
            stage="BOOK_DATE",
            language=language,
            quick_replies=msg.quick(language, "today", "tomorrow"),
        )

    options = collected.get("options") or []
    if not options:
        _set_stage(conversation, "BOOK_SLOT")
        options = _slot_options(
            db, department=department, doctor=doctor, day=requested_day, language=language
        )
        if not options:
            nxt = _find_next_slot_day(
                db, department=department, doctor=doctor, start=requested_day
            )
            if nxt is None:
                return Turn(
                    reply=msg.t("no_slots", language, department=msg.department_name(department, language)),
                    intent="BOOK_APPOINTMENT",
                    stage="IDLE",
                    language=language,
                    quick_replies=msg.quick(language, "departments", "human", "main"),
                )
            next_day, options = nxt
            _update_collected(conversation, date=next_day.isoformat(), options=options)
            reply = msg.t(
                "next_slots_intro",
                language,
                date=msg.format_date_label(requested_day, language),
                next_date=msg.format_date_label(next_day, language),
            )
        else:
            _update_collected(conversation, options=options)
            reply = msg.t(
                "slots_intro",
                language,
                department=msg.department_name(department, language),
                date=msg.format_date_label(requested_day, language),
            )
        return Turn(
            reply=f"{reply}\n{_slot_lines(options)}\n\n{msg.t('ask_slot', language)}",
            intent="BOOK_APPOINTMENT",
            stage="BOOK_SLOT",
            language=language,
            quick_replies=[],
            cards=_slot_cards(options),
        )

    # Options already exist and a slot has been chosen.
    selected = collected.get("selected_option")
    if selected:
        if not collected.get("patient_name"):
            _set_stage(conversation, "BOOK_NAME")
            return Turn(
                reply=msg.t("ask_name", language),
                intent="BOOK_APPOINTMENT",
                stage="BOOK_NAME",
                language=language,
            )
        if not collected.get("contact"):
            _set_stage(conversation, "BOOK_CONTACT")
            return Turn(
                reply=msg.t("ask_contact", language, name=collected.get("patient_name", "")),
                intent="BOOK_APPOINTMENT",
                stage="BOOK_CONTACT",
                language=language,
            )
        _set_stage(conversation, "BOOK_CONFIRM")
        return Turn(
            reply=_confirmation_text(collected, language),
            intent="BOOK_APPOINTMENT",
            stage="BOOK_CONFIRM",
            language=language,
            quick_replies=msg.quick(language, "yes", "no"),
            cards=_slot_cards([selected]),
        )

    _set_stage(conversation, "BOOK_SLOT")
    return Turn(
        reply=(
            f"{msg.t('slots_intro', language, department=msg.department_name(department, language), date=msg.format_date_label(requested_day, language))}\n"
            f"{_slot_lines(options)}\n\n{msg.t('ask_slot', language)}"
        ),
        intent="BOOK_APPOINTMENT",
        stage="BOOK_SLOT",
        language=language,
        cards=_slot_cards(options),
    )


def _confirmation_text(collected: dict, language: str) -> str:
    selected = collected.get("selected_option") or {}
    return msg.t(
        "confirm_booking",
        language,
        doctor=selected.get("doctor_name", ""),
        department=selected.get("department", ""),
        date=selected.get("local_date", collected.get("date", "")),
        time=selected.get("label", ""),
        name=collected.get("patient_name", ""),
        contact=collected.get("contact", ""),
    )


def _select_option(options: list[dict], understanding: Understanding, text: str) -> dict | None:
    index = understanding.slot_index or parse_slot_index(text)
    if index and 1 <= index <= len(options):
        return options[index - 1]
    requested_time = understanding.requested_time
    if requested_time:
        for option in options:
            start = option.get("start_time")
            if not start:
                continue
            try:
                local = datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(HOSPITAL_TZ)
            except ValueError:
                continue
            if local.strftime("%H:%M") == requested_time:
                return option
    return None


def _handle_booking_turn(
    db: Session,
    conversation: Conversation,
    text: str,
    language: str,
    understanding: Understanding,
) -> Turn:
    stage = conversation.stage
    collected = dict(conversation.collected or {})

    # A new department/doctor/date can be supplied at any booking step.
    departments = list(db.scalars(select(Department)))
    doctors = list(db.scalars(select(Doctor).where(Doctor.active.is_(True))))
    department = match_department(text, departments)
    doctor = match_doctor(text, doctors)

    if stage == "BOOK_DEPARTMENT":
        if department:
            _update_collected(
                conversation,
                department_id=department.id,
                department_name=department.name,
                doctor_id=None,
                doctor_name=None,
                doctor_choice_done=False,
                options=[],
                selected_option=None,
                selected_slot_id=None,
            )
            return _advance_booking(db, conversation, language, understanding)
        if understanding.intent == "HOSPITAL_FAQ":
            return _handle_faq(db, conversation, text, language)
        _set_stage(conversation, "BOOK_DEPARTMENT")
        reply, quick = _ask_department(language)
        return Turn(
            reply=f"{msg.t('choose_option', language)}\n\n{reply}",
            intent="BOOK_APPOINTMENT",
            stage="BOOK_DEPARTMENT",
            language=language,
            quick_replies=quick,
            cards=_department_cards(departments, language),
        )

    if stage == "BOOK_DOCTOR":
        if doctor:
            _update_collected(
                conversation,
                department_id=doctor.department_id,
                department_name=doctor.department.name,
                doctor_id=doctor.id,
                doctor_name=doctor.name,
                doctor_choice_done=True,
                options=[],
                selected_option=None,
                selected_slot_id=None,
            )
            return _advance_booking(db, conversation, language, understanding)
        if department and department.id != collected.get("department_id"):
            _update_collected(
                conversation,
                department_id=department.id,
                department_name=department.name,
                doctor_id=None,
                doctor_name=None,
                doctor_choice_done=False,
            )
            return _advance_booking(db, conversation, language, understanding)
        if understanding.requested_date:
            _update_collected(
                conversation,
                doctor_id=None,
                doctor_name=None,
                doctor_choice_done=True,
                date=understanding.requested_date.isoformat(),
                options=[],
                selected_option=None,
            )
            return _advance_booking(db, conversation, language, understanding)
        lowered = text.lower()
        if any(word in lowered for word in ("any", "first available", "कोई भी", "ಯಾವುದೇ")):
            _update_collected(
                conversation,
                doctor_id=None,
                doctor_name=None,
                doctor_choice_done=True,
                options=[],
                selected_option=None,
            )
            return _advance_booking(db, conversation, language, understanding)
        _set_stage(conversation, "BOOK_DOCTOR")
        current = _dept(db, collected.get("department_id"))
        reply, quick = _ask_doctor(language, current) if current else _ask_department(language)
        return Turn(
            reply=f"{msg.t('choose_option', language)}\n\n{reply}",
            intent="BOOK_APPOINTMENT",
            stage="BOOK_DOCTOR",
            language=language,
            quick_replies=quick,
            cards=_doctor_cards(_department_doctors(db, current.id)) if current else [],
        )

    if stage == "BOOK_DATE":
        requested = understanding.requested_date or parse_date(text)
        if requested:
            _update_collected(
                conversation,
                date=requested.isoformat(),
                options=[],
                selected_option=None,
            )
            return _advance_booking(db, conversation, language, understanding)
        if understanding.intent == "HOSPITAL_FAQ":
            return _handle_faq(db, conversation, text, language)
        _set_stage(conversation, "BOOK_DATE")
        return Turn(
            reply=f"{msg.t('choose_option', language)}\n\n{msg.t('ask_date', language)}",
            intent="BOOK_APPOINTMENT",
            stage="BOOK_DATE",
            language=language,
            quick_replies=msg.quick(language, "today", "tomorrow"),
        )

    if stage == "BOOK_SLOT":
        options = collected.get("options") or []
        if understanding.requested_date:
            _update_collected(
                conversation,
                date=understanding.requested_date.isoformat(),
                options=[],
                selected_option=None,
            )
            return _advance_booking(db, conversation, language, understanding)
        selected = _select_option(options, understanding, text)
        if selected is None:
            return Turn(
                reply=f"{msg.t('invalid_slot', language)}\n\n{_slot_lines(options)}",
                intent="BOOK_APPOINTMENT",
                stage="BOOK_SLOT",
                language=language,
                cards=_slot_cards(options),
            )
        _update_collected(conversation, selected_option=selected, selected_slot_id=selected["slot_id"])
        return _advance_booking(db, conversation, language, understanding)

    if stage == "BOOK_NAME":
        candidate = understanding.patient_name
        if not candidate:
            stripped = text.strip()
            blocked = {"yes", "no", "haan", "nahi", "हाँ", "नहीं", "ಹೌದು", "ಇಲ್ಲ", "cancel", "रद्द", "ರದ್ದು"}
            if (
                2 <= len(stripped) <= 60
                and not any(char.isdigit() for char in stripped)
                and "@" not in stripped
                and stripped.lower() not in blocked
            ):
                candidate = stripped
        if not candidate or len(candidate) < 2:
            _set_stage(conversation, "BOOK_NAME")
            return Turn(
                reply=msg.t("invalid_name", language),
                intent="BOOK_APPOINTMENT",
                stage="BOOK_NAME",
                language=language,
            )
        _update_collected(conversation, patient_name=candidate)
        return _advance_booking(db, conversation, language, understanding)

    if stage == "BOOK_CONTACT":
        contact = understanding.contact or text.strip()
        try:
            validated = validate_contact(contact)
        except MediFlowError:
            _set_stage(conversation, "BOOK_CONTACT")
            return Turn(
                reply=msg.t("invalid_contact", language),
                intent="BOOK_APPOINTMENT",
                stage="BOOK_CONTACT",
                language=language,
            )
        _update_collected(conversation, contact=validated)
        return _advance_booking(db, conversation, language, understanding)

    if stage == "BOOK_CONFIRM":
        confirmed = understanding.confirmation
        if confirmed is False:
            _set_stage(conversation, "IDLE")
            _clear_collected(conversation)
            return Turn(
                reply=msg.t("booking_aborted", language),
                intent="BOOK_APPOINTMENT",
                stage="IDLE",
                language=language,
                quick_replies=msg.quick(language, "book", "departments", "human", "main"),
            )
        if confirmed is not True:
            _set_stage(conversation, "BOOK_CONFIRM")
            return Turn(
                reply=msg.t("choose_option", language) + "\n" + _confirmation_text(collected, language),
                intent="BOOK_APPOINTMENT",
                stage="BOOK_CONFIRM",
                language=language,
                quick_replies=msg.quick(language, "yes", "no"),
            )

        selected = collected.get("selected_option") or {}
        try:
            appointment = book_appointment(
                db,
                doctor_id=selected.get("doctor_id"),
                slot_id=selected.get("slot_id"),
                patient_name=collected.get("patient_name", ""),
                contact=collected.get("contact", ""),
                language=language,
                conversation_id=conversation.id,
            )
        except SlotUnavailableError:
            department = _dept(db, collected.get("department_id"))
            day = date.fromisoformat(collected.get("date"))
            options = _slot_options(
                db, department=department, doctor=_doc(db, collected.get("doctor_id")), day=day, language=language
            )
            _update_collected(conversation, options=options, selected_option=None, selected_slot_id=None)
            _set_stage(conversation, "BOOK_SLOT")
            return Turn(
                reply=f"{msg.t('slot_taken', language)}\n{_slot_lines(options)}",
                intent="BOOK_APPOINTMENT",
                stage="BOOK_SLOT",
                language=language,
                cards=_slot_cards(options),
            )
        except MediFlowError as exc:
            _set_stage(conversation, "BOOK_CONFIRM")
            return Turn(
                reply=msg.t("booking_failed", language, error=exc.message),
                intent="BOOK_APPOINTMENT",
                stage="BOOK_CONFIRM",
                language=language,
                quick_replies=msg.quick(language, "yes", "no"),
            )

        conversation.patient_id = appointment.patient_id
        conversation.status = "completed"
        conversation.stage = "BOOK_COMPLETED"
        conversation.summary = (
            f"Booked {appointment.appointment_reference} with {appointment.doctor.name} "
            f"on {format_local_date(appointment.slot.start_time)} at {format_local_time(appointment.slot.start_time)}"
        )
        _update_collected(
            conversation,
            last_reference=appointment.appointment_reference,
            last_booking_at=iso_z(utcnow()),
            options=[],
            selected_option=None,
        )
        return Turn(
            reply=msg.t(
                "booking_success",
                language,
                reference=appointment.appointment_reference,
                doctor=appointment.doctor.name,
                department=appointment.doctor.department.name,
                date=format_local_date(appointment.slot.start_time),
                time=format_local_time(appointment.slot.start_time),
            ),
            intent="BOOK_APPOINTMENT",
            stage="BOOK_COMPLETED",
            language=language,
            quick_replies=msg.quick(language, "book", "cancel", "reschedule", "main"),
            cards=[_appointment_card(appointment)],
            appointment=appointment_dict(appointment),
            status="completed",
        )

    # Completed: allow a fresh booking.
    return _advance_booking(db, conversation, language, understanding)


def _handle_faq(db: Session, conversation: Conversation, text: str, language: str) -> Turn:
    faq = best_faq(db, text, language)
    _intent(conversation, "HOSPITAL_FAQ")
    _set_stage(conversation, "IDLE")
    if faq is None:
        return Turn(
            reply=msg.t("faq_not_found", language),
            intent="HOSPITAL_FAQ",
            stage="IDLE",
            language=language,
            quick_replies=msg.quick(language, "human", "book", "departments", "main"),
        )
    return Turn(
        reply=faq.answer,
        intent="HOSPITAL_FAQ",
        stage="IDLE",
        language=language,
        quick_replies=msg.quick(language, "book", "human", "hours", "main"),
    )


def _handle_department_info(
    db: Session, conversation: Conversation, text: str, language: str
) -> Turn:
    departments = list(db.scalars(select(Department).order_by(Department.name)))
    department = match_department(text, departments)
    _intent(conversation, "DEPARTMENT_INFORMATION")
    _set_stage(conversation, "IDLE")
    if department:
        doctors = _department_doctors(db, department.id)
        reply = msg.t(
            "department_info",
            language,
            name=msg.department_name(department, language),
            description=department.description,
            location=department.location,
            phone=department.phone,
        )
        return Turn(
            reply=reply,
            intent="DEPARTMENT_INFORMATION",
            stage="IDLE",
            language=language,
            quick_replies=msg.quick(language, "book", "doctors", "human", "main"),
            cards=_doctor_cards(doctors),
        )
    return Turn(
        reply=msg.t("departments_intro", language),
        intent="DEPARTMENT_INFORMATION",
        stage="IDLE",
        language=language,
        quick_replies=msg.quick(language, "book", "doctors", "human", "main"),
        cards=_department_cards(departments, language),
    )


def _handle_find_doctor(
    db: Session, conversation: Conversation, text: str, language: str
) -> Turn:
    departments = list(db.scalars(select(Department)))
    doctors = list(db.scalars(select(Doctor).where(Doctor.active.is_(True)).order_by(Doctor.name)))
    department = match_department(text, departments)
    doctor = match_doctor(text, doctors)
    _intent(conversation, "FIND_DOCTOR")
    _set_stage(conversation, "IDLE")
    if doctor:
        return Turn(
            reply=msg.t(
                "doctor_line",
                language,
                name=doctor.name,
                specialization=doctor.specialization,
                experience=doctor.experience_years,
                fee=doctor.consultation_fee,
            )
            + f"\n{doctor.department.name} · {doctor.department.location}",
            intent="FIND_DOCTOR",
            stage="IDLE",
            language=language,
            quick_replies=[msg.quick(language, "book")[0], msg.quick(language, "availability")[0], msg.quick(language, "main")[0]],
            cards=_doctor_cards([doctor]),
        )
    if department:
        scoped = [d for d in doctors if d.department_id == department.id]
        return Turn(
            reply=msg.t(
                "doctors_intro",
                language,
                in_department=msg.t("in_department", language, department=msg.department_name(department, language)),
            ),
            intent="FIND_DOCTOR",
            stage="IDLE",
            language=language,
            quick_replies=[msg.t("any_doctor", language), msg.quick(language, "book")[0], msg.quick(language, "main")[0]],
            cards=_doctor_cards(scoped),
        )
    return Turn(
        reply=msg.t("doctors_intro", language, in_department="") + "\n" + msg.t("ask_department", language),
        intent="FIND_DOCTOR",
        stage="IDLE",
        language=language,
        quick_replies=msg.quick(language, "departments", "book", "human", "main"),
        cards=_doctor_cards(doctors[:8]),
    )


def _handle_cancel_turn(
    db: Session, conversation: Conversation, text: str, language: str, understanding: Understanding
) -> Turn:
    collected = dict(conversation.collected or {})
    reference = understanding.reference or collected.get("pending_reference")

    if conversation.stage == "CANCEL_REF":
        if reference:
            appointment = get_appointment_by_reference(db, reference)
            if appointment is None or appointment.status != "confirmed":
                return Turn(
                    reply=msg.t("appointment_not_found", language),
                    intent="CANCEL_APPOINTMENT",
                    stage="CANCEL_REF",
                    language=language,
                    quick_replies=msg.quick(language, "human", "main"),
                )
            _update_collected(conversation, pending_reference=appointment.appointment_reference)
            _set_stage(conversation, "CANCEL_CONFIRM")
            return Turn(
                reply=msg.t(
                    "cancel_confirm",
                    language,
                    doctor=appointment.doctor.name,
                    department=appointment.doctor.department.name,
                    date=format_local_date(appointment.slot.start_time),
                    time=format_local_time(appointment.slot.start_time),
                    reference=appointment.appointment_reference,
                ),
                intent="CANCEL_APPOINTMENT",
                stage="CANCEL_CONFIRM",
                language=language,
                quick_replies=msg.quick(language, "yes", "no"),
            )
        _set_stage(conversation, "CANCEL_REF")
        return Turn(
            reply=msg.t("ask_cancel_reference", language),
            intent="CANCEL_APPOINTMENT",
            stage="CANCEL_REF",
            language=language,
            quick_replies=msg.quick(language, "main"),
        )

    if conversation.stage == "CANCEL_CONFIRM":
        if understanding.confirmation is False:
            _set_stage(conversation, "IDLE")
            _clear_collected(conversation)
            return Turn(
                reply=msg.t("cancel_aborted", language),
                intent="CANCEL_APPOINTMENT",
                stage="IDLE",
                language=language,
                quick_replies=msg.quick(language, "book", "main"),
            )
        if understanding.confirmation is not True:
            return Turn(
                reply=msg.t("choose_option", language),
                intent="CANCEL_APPOINTMENT",
                stage="CANCEL_CONFIRM",
                language=language,
                quick_replies=msg.quick(language, "yes", "no"),
            )
        try:
            appointment = cancel_appointment(
                db, reference=collected.get("pending_reference", "")
            )
        except MediFlowError as exc:
            _set_stage(conversation, "IDLE")
            _clear_collected(conversation)
            return Turn(
                reply=exc.message,
                intent="CANCEL_APPOINTMENT",
                stage="IDLE",
                language=language,
                quick_replies=msg.quick(language, "book", "human", "main"),
            )
        _set_stage(conversation, "IDLE")
        _clear_collected(conversation)
        return Turn(
            reply=msg.t("cancel_success", language, reference=appointment.appointment_reference),
            intent="CANCEL_APPOINTMENT",
            stage="IDLE",
            language=language,
            quick_replies=msg.quick(language, "book", "main"),
            appointment=appointment_dict(appointment),
            cards=[_appointment_card(appointment)],
        )

    _set_stage(conversation, "CANCEL_REF")
    return Turn(
        reply=msg.t("ask_cancel_reference", language),
        intent="CANCEL_APPOINTMENT",
        stage="CANCEL_REF",
        language=language,
    )


def _handle_reschedule_turn(
    db: Session, conversation: Conversation, text: str, language: str, understanding: Understanding
) -> Turn:
    collected = dict(conversation.collected or {})
    stage = conversation.stage

    if stage == "RESCHEDULE_REF":
        reference = understanding.reference
        if reference:
            appointment = get_appointment_by_reference(db, reference)
            if appointment is None or appointment.status != "confirmed":
                return Turn(
                    reply=msg.t("appointment_not_found", language),
                    intent="RESCHEDULE_APPOINTMENT",
                    stage="RESCHEDULE_REF",
                    language=language,
                    quick_replies=msg.quick(language, "human", "main"),
                )
            _update_collected(
                conversation,
                pending_reference=appointment.appointment_reference,
                reschedule_doctor_id=appointment.doctor_id,
                reschedule_department_id=appointment.doctor.department_id,
                options=[],
                selected_option=None,
            )
            _set_stage(conversation, "RESCHEDULE_DATE")
            return Turn(
                reply=msg.t(
                    "reschedule_current",
                    language,
                    doctor=appointment.doctor.name,
                    department=appointment.doctor.department.name,
                    date=format_local_date(appointment.slot.start_time),
                    time=format_local_time(appointment.slot.start_time),
                    reference=appointment.appointment_reference,
                ),
                intent="RESCHEDULE_APPOINTMENT",
                stage="RESCHEDULE_DATE",
                language=language,
                quick_replies=msg.quick(language, "today", "tomorrow"),
            )
        _set_stage(conversation, "RESCHEDULE_REF")
        return Turn(
            reply=msg.t("ask_reschedule_reference", language),
            intent="RESCHEDULE_APPOINTMENT",
            stage="RESCHEDULE_REF",
            language=language,
            quick_replies=msg.quick(language, "main"),
        )

    if stage == "RESCHEDULE_DATE":
        requested = understanding.requested_date or parse_date(text)
        if not requested:
            return Turn(
                reply=msg.t("ask_date", language),
                intent="RESCHEDULE_APPOINTMENT",
                stage="RESCHEDULE_DATE",
                language=language,
                quick_replies=msg.quick(language, "today", "tomorrow"),
            )
        doctor = _doc(db, collected.get("reschedule_doctor_id"))
        department = _dept(db, collected.get("reschedule_department_id"))
        if doctor is None or department is None:
            _set_stage(conversation, "IDLE")
            _clear_collected(conversation)
            return Turn(
                reply=msg.t("appointment_not_found", language),
                intent="RESCHEDULE_APPOINTMENT",
                stage="IDLE",
                language=language,
            )
        options = _slot_options(db, department=department, doctor=doctor, day=requested, language=language)
        reply_prefix = ""
        if not options:
            original_day = requested
            nxt = _find_next_slot_day(db, department=department, doctor=doctor, start=requested)
            if nxt is None:
                _set_stage(conversation, "IDLE")
                return Turn(
                    reply=msg.t("no_slots", language, department=msg.department_name(department, language)),
                    intent="RESCHEDULE_APPOINTMENT",
                    stage="IDLE",
                    language=language,
                    quick_replies=msg.quick(language, "human", "main"),
                )
            next_day, options = nxt
            requested = next_day
            reply_prefix = msg.t(
                "next_slots_intro",
                language,
                date=msg.format_date_label(original_day, language),
                next_date=msg.format_date_label(next_day, language),
            )
        else:
            reply_prefix = msg.t(
                "slots_intro",
                language,
                department=msg.department_name(department, language),
                date=msg.format_date_label(requested, language),
            )
        _update_collected(
            conversation,
            date=requested.isoformat(),
            options=options,
            selected_option=None,
            selected_slot_id=None,
        )
        _set_stage(conversation, "RESCHEDULE_SLOT")
        return Turn(
            reply=f"{reply_prefix}\n{_slot_lines(options)}\n\n{msg.t('ask_slot', language)}",
            intent="RESCHEDULE_APPOINTMENT",
            stage="RESCHEDULE_SLOT",
            language=language,
            cards=_slot_cards(options),
        )

    if stage == "RESCHEDULE_SLOT":
        options = collected.get("options") or []
        selected = _select_option(options, understanding, text)
        if selected is None:
            return Turn(
                reply=f"{msg.t('invalid_slot', language)}\n{_slot_lines(options)}",
                intent="RESCHEDULE_APPOINTMENT",
                stage="RESCHEDULE_SLOT",
                language=language,
                cards=_slot_cards(options),
            )
        _update_collected(conversation, selected_option=selected, selected_slot_id=selected["slot_id"])
        _set_stage(conversation, "RESCHEDULE_CONFIRM")
        return Turn(
            reply=msg.t(
                "reschedule_confirm",
                language,
                reference=collected.get("pending_reference", ""),
                doctor=selected.get("doctor_name", ""),
                date=selected.get("local_date", ""),
                time=selected.get("label", ""),
            ),
            intent="RESCHEDULE_APPOINTMENT",
            stage="RESCHEDULE_CONFIRM",
            language=language,
            quick_replies=msg.quick(language, "yes", "no"),
            cards=_slot_cards([selected]),
        )

    if stage == "RESCHEDULE_CONFIRM":
        if understanding.confirmation is False:
            _set_stage(conversation, "IDLE")
            _clear_collected(conversation)
            return Turn(
                reply=msg.t("reschedule_aborted", language),
                intent="RESCHEDULE_APPOINTMENT",
                stage="IDLE",
                language=language,
                quick_replies=msg.quick(language, "book", "main"),
            )
        if understanding.confirmation is not True:
            return Turn(
                reply=msg.t("choose_option", language),
                intent="RESCHEDULE_APPOINTMENT",
                stage="RESCHEDULE_CONFIRM",
                language=language,
                quick_replies=msg.quick(language, "yes", "no"),
            )
        selected = collected.get("selected_option") or {}
        try:
            appointment, _old = reschedule_appointment(
                db,
                reference=collected.get("pending_reference", ""),
                new_slot_id=selected.get("slot_id"),
            )
        except SlotUnavailableError:
            doctor = _doc(db, collected.get("reschedule_doctor_id"))
            department = _dept(db, collected.get("reschedule_department_id"))
            day = date.fromisoformat(collected.get("date"))
            options = _slot_options(db, department=department, doctor=doctor, day=day, language=language)
            _update_collected(conversation, options=options, selected_option=None, selected_slot_id=None)
            _set_stage(conversation, "RESCHEDULE_SLOT")
            return Turn(
                reply=f"{msg.t('slot_taken', language)}\n{_slot_lines(options)}",
                intent="RESCHEDULE_APPOINTMENT",
                stage="RESCHEDULE_SLOT",
                language=language,
                cards=_slot_cards(options),
            )
        except MediFlowError as exc:
            _set_stage(conversation, "RESCHEDULE_CONFIRM")
            return Turn(
                reply=exc.message,
                intent="RESCHEDULE_APPOINTMENT",
                stage="RESCHEDULE_CONFIRM",
                language=language,
                quick_replies=msg.quick(language, "yes", "no"),
            )
        _set_stage(conversation, "IDLE")
        _clear_collected(conversation)
        return Turn(
            reply=msg.t(
                "reschedule_success",
                language,
                reference=appointment.appointment_reference,
                date=format_local_date(appointment.slot.start_time),
                time=format_local_time(appointment.slot.start_time),
                doctor=appointment.doctor.name,
            ),
            intent="RESCHEDULE_APPOINTMENT",
            stage="IDLE",
            language=language,
            quick_replies=msg.quick(language, "book", "cancel", "main"),
            appointment=appointment_dict(appointment),
            cards=[_appointment_card(appointment)],
        )

    _set_stage(conversation, "RESCHEDULE_REF")
    return Turn(
        reply=msg.t("ask_reschedule_reference", language),
        intent="RESCHEDULE_APPOINTMENT",
        stage="RESCHEDULE_REF",
        language=language,
    )


def handle_turn(
    db: Session,
    conversation: Conversation,
    text: str,
    language: str,
    understanding: Understanding | None = None,
) -> Turn:
    if understanding is None:
        from app.ai.nlu import understand

        departments = list(db.scalars(select(Department)))
        doctors = list(db.scalars(select(Doctor)))
        understanding = understand(text, departments=departments, doctors=doctors)

    safety = screen_message(text)
    if safety.is_red_flag:
        return _handle_safety(db, conversation, text, language, safety)

    lowered = text.lower().strip()
    if any(phrase in lowered for phrase in RESET_PHRASES):
        _reset_flow(conversation)
        conversation.intent = "UNKNOWN_INTENT"
        return Turn(
            reply=msg.t("greeting", language),
            intent="UNKNOWN_INTENT",
            stage="IDLE",
            language=language,
            quick_replies=msg.quick(language, "book", "departments", "doctors", "hours", "human"),
        )

    if understanding.intent == "HUMAN_HANDOFF":
        return _start_handoff(db, conversation, text, language)

    stage = conversation.stage
    intent = understanding.intent

    if stage == "BOOK_COMPLETED":
        _set_stage(conversation, "IDLE")
        _clear_collected(conversation)
        stage = "IDLE"

    # If an escalation is open, keep helping but be honest about its status.
    if stage == "ESCALATED":
        if intent in {"BOOK_APPOINTMENT", "CHECK_AVAILABILITY"} or understanding.department_slug:
            _clear_collected(conversation)
            _set_stage(conversation, "IDLE")
            conversation.status = "active"
        elif intent in {"HOSPITAL_FAQ", "DEPARTMENT_INFORMATION", "FIND_DOCTOR", "CONTACT_HOSPITAL"}:
            pass
        else:
            open_escalation = next(
                (e for e in conversation.escalations if e.status in {"pending", "acknowledged"}), None
            )
            reference = open_escalation.reference if open_escalation else "—"
            return Turn(
                reply=msg.t("escalated_status", language, reference=reference),
                intent="HUMAN_HANDOFF",
                stage="ESCALATED",
                language=language,
                quick_replies=msg.quick(language, "book", "hours", "main"),
                status="escalated",
            )

    if intent == "URGENT_CONCERN" and not safety.is_red_flag:
        return _start_handoff(
            db,
            conversation,
            text,
            language,
            priority="urgent",
            reason="Patient expressed an urgent concern",
        )

    # New workflow intents can interrupt the current one.
    if intent == "CANCEL_APPOINTMENT" and stage not in CANCEL_STAGES:
        if stage in BOOKING_STAGES and stage != "BOOK_COMPLETED":
            _set_stage(conversation, "IDLE")
            _clear_collected(conversation)
            return Turn(
                reply=msg.t("booking_aborted", language),
                intent="CANCEL_APPOINTMENT",
                stage="IDLE",
                language=language,
                quick_replies=msg.quick(language, "cancel", "book", "main"),
            )
        _clear_collected(conversation)
        _set_stage(conversation, "CANCEL_REF")
        return _handle_cancel_turn(db, conversation, text, language, understanding)

    if intent == "RESCHEDULE_APPOINTMENT" and stage not in RESCHEDULE_STAGES:
        if stage in BOOKING_STAGES and stage != "BOOK_COMPLETED":
            _set_stage(conversation, "IDLE")
            _clear_collected(conversation)
        else:
            _clear_collected(conversation)
        _set_stage(conversation, "RESCHEDULE_REF")
        return _handle_reschedule_turn(db, conversation, text, language, understanding)

    if stage in CANCEL_STAGES:
        return _handle_cancel_turn(db, conversation, text, language, understanding)
    if stage in RESCHEDULE_STAGES:
        return _handle_reschedule_turn(db, conversation, text, language, understanding)

    if intent in {"HOSPITAL_FAQ", "CONTACT_HOSPITAL"}:
        if intent == "CONTACT_HOSPITAL":
            conversation.intent = "CONTACT_HOSPITAL"
            conversation.stage = "IDLE"
            return Turn(
                reply=msg.t(
                    "contact_hospital",
                    language,
                    hospital=settings.hospital_name,
                    phone=settings.hospital_phone,
                    address=settings.hospital_address,
                ),
                intent="CONTACT_HOSPITAL",
                stage="IDLE",
                language=language,
                quick_replies=msg.quick(language, "book", "hours", "human", "main"),
            )
        return _handle_faq(db, conversation, text, language)

    if intent == "DEPARTMENT_INFORMATION":
        return _handle_department_info(db, conversation, text, language)

    if intent == "FIND_DOCTOR":
        return _handle_find_doctor(db, conversation, text, language)

    if stage in BOOKING_STAGES:
        return _handle_booking_turn(db, conversation, text, language, understanding)

    if intent in {"BOOK_APPOINTMENT", "CHECK_AVAILABILITY"}:
        conversation.status = "active"
        conversation.intent = "BOOK_APPOINTMENT" if intent == "BOOK_APPOINTMENT" else "CHECK_AVAILABILITY"
        _set_stage(conversation, "BOOK_DEPARTMENT")
        departments = list(db.scalars(select(Department).order_by(Department.name)))
        doctors = list(db.scalars(select(Doctor).where(Doctor.active.is_(True))))
        department = match_department(text, departments)
        doctor = match_doctor(text, doctors)
        _clear_collected(conversation)
        if doctor:
            _update_collected(
                conversation,
                department_id=doctor.department_id,
                department_name=doctor.department.name,
                doctor_id=doctor.id,
                doctor_name=doctor.name,
                doctor_choice_done=True,
            )
        elif department:
            _update_collected(
                conversation,
                department_id=department.id,
                department_name=department.name,
                doctor_choice_done=False,
            )
        if understanding.requested_date:
            _update_collected(conversation, date=understanding.requested_date.isoformat())
        return _advance_booking(db, conversation, language, understanding)

    # Department name alone starts a booking; otherwise handle as FAQ, then unknown.
    departments = list(db.scalars(select(Department)))
    department = match_department(text, departments)
    if department:
        _clear_collected(conversation)
        _update_collected(
            conversation,
            department_id=department.id,
            department_name=department.name,
            doctor_choice_done=False,
        )
        _set_stage(conversation, "BOOK_DOCTOR")
        conversation.intent = "BOOK_APPOINTMENT"
        return _advance_booking(db, conversation, language, understanding)

    faq = best_faq(db, text, language)
    if faq:
        return _handle_faq(db, conversation, text, language)

    if lowered in GREETINGS:
        _set_stage(conversation, "IDLE")
        conversation.intent = "UNKNOWN_INTENT"
        return Turn(
            reply=msg.t("greeting", language),
            intent="UNKNOWN_INTENT",
            stage="IDLE",
            language=language,
            quick_replies=msg.quick(language, "book", "departments", "doctors", "hours", "human"),
        )

    unknown_count = int((conversation.collected or {}).get("unknown_count", 0)) + 1
    _update_collected(conversation, unknown_count=unknown_count)
    if unknown_count >= 3:
        return _start_handoff(
            db,
            conversation,
            text,
            language,
            priority="normal",
            reason="Repeated unclear or unsupported requests",
        )
    _set_stage(conversation, "IDLE")
    return Turn(
        reply=msg.t("unknown", language),
        intent="UNKNOWN_INTENT",
        stage="IDLE",
        language=language,
        quick_replies=msg.quick(language, "book", "departments", "doctors", "hours", "human"),
    )
