from __future__ import annotations

from datetime import datetime, timezone


def iso_z(value: datetime | None) -> str | None:
    """Serialise a naive-UTC datetime with an explicit Z so browsers parse it correctly."""
    if value is None:
        return None
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value.replace(microsecond=0).isoformat() + "Z"


def slot_dict(slot) -> dict:
    return {
        "id": slot.id,
        "doctor_id": slot.doctor_id,
        "start_time": iso_z(slot.start_time),
        "end_time": iso_z(slot.end_time),
        "status": slot.status,
    }


def doctor_dict(doctor, include_slots: bool = False) -> dict:
    data = {
        "id": doctor.id,
        "name": doctor.name,
        "slug": doctor.slug,
        "department_id": doctor.department_id,
        "department": doctor.department.name if doctor.department else None,
        "department_slug": doctor.department.slug if doctor.department else None,
        "specialization": doctor.specialization,
        "qualifications": doctor.qualifications,
        "bio": doctor.bio,
        "languages": [lang.strip() for lang in doctor.languages.split(",") if lang.strip()],
        "experience_years": doctor.experience_years,
        "consultation_fee": doctor.consultation_fee,
        "appointment_duration_minutes": doctor.appointment_duration_minutes,
        "available_days": [int(day) for day in doctor.available_days.split(",") if day.strip().isdigit()],
        "active": doctor.active,
    }
    if include_slots:
        data["slots"] = [slot_dict(slot) for slot in doctor.slots]
    return data


def department_dict(department) -> dict:
    return {
        "id": department.id,
        "slug": department.slug,
        "name": department.name,
        "name_hi": department.name_hi,
        "name_kn": department.name_kn,
        "description": department.description,
        "location": department.location,
        "phone": department.phone,
        "doctor_count": len([d for d in department.doctors if d.active]),
    }


def patient_dict(patient) -> dict:
    return {
        "id": patient.id,
        "name": patient.name,
        "contact": patient.contact,
        "preferred_language": patient.preferred_language,
        "created_at": iso_z(patient.created_at),
    }


def appointment_dict(appointment) -> dict:
    doctor = appointment.doctor
    slot = appointment.slot
    return {
        "id": appointment.id,
        "reference": appointment.appointment_reference,
        "status": appointment.status,
        "reason": appointment.reason,
        "created_at": iso_z(appointment.created_at),
        "updated_at": iso_z(appointment.updated_at),
        "cancelled_at": iso_z(appointment.cancelled_at),
        "patient": {
            "id": appointment.patient.id,
            "name": appointment.patient.name,
            "contact": appointment.patient.contact,
        },
        "doctor": {
            "id": doctor.id,
            "name": doctor.name,
            "specialization": doctor.specialization,
            "department": doctor.department.name if doctor.department else None,
        },
        "slot": {
            "id": slot.id,
            "start_time": iso_z(slot.start_time),
            "end_time": iso_z(slot.end_time),
        },
    }


def conversation_dict(conversation, include_messages: bool = False) -> dict:
    data = {
        "id": conversation.id,
        "channel": conversation.channel,
        "language": conversation.language,
        "started_at": iso_z(conversation.started_at),
        "ended_at": iso_z(conversation.ended_at),
        "summary": conversation.summary,
        "intent": conversation.intent,
        "stage": conversation.stage,
        "status": conversation.status,
        "escalation_status": conversation.escalation_status,
        "ai_provider": conversation.ai_provider,
        "collected": conversation.collected or {},
        "message_count": len(conversation.messages),
    }
    if include_messages:
        data["messages"] = [
            {
                "id": message.id,
                "role": message.role,
                "message": message.message,
                "timestamp": iso_z(message.timestamp),
                "intent": message.intent,
                "meta": message.meta,
            }
            for message in conversation.messages
        ]
    return data


def escalation_dict(escalation) -> dict:
    return {
        "id": escalation.id,
        "reference": escalation.reference,
        "conversation_id": escalation.conversation_id,
        "reason": escalation.reason,
        "priority": escalation.priority,
        "status": escalation.status,
        "assigned_staff": escalation.assigned_staff,
        "summary": escalation.summary,
        "patient_contact": escalation.patient_contact,
        "created_at": iso_z(escalation.created_at),
        "updated_at": iso_z(escalation.updated_at),
        "language": escalation.conversation.language if escalation.conversation else None,
    }
