from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Appointment, AvailabilitySlot, Conversation, Department, Doctor, Escalation
from app.services.appointments import HOSPITAL_TZ, local_day_bounds, local_today


def overview(db: Session) -> dict:
    today = local_today()
    start, end = local_day_bounds(today)

    total_appointments = db.scalar(select(func.count(Appointment.id))) or 0
    today_appointments = db.scalar(
        select(func.count(Appointment.id))
        .join(AvailabilitySlot, Appointment.slot_id == AvailabilitySlot.id)
        .where(AvailabilitySlot.start_time >= start, AvailabilitySlot.start_time < end)
    ) or 0
    pending = db.scalar(
        select(func.count(Appointment.id)).where(Appointment.status == "confirmed")
    ) or 0
    completed = db.scalar(
        select(func.count(Appointment.id)).where(Appointment.status == "completed")
    ) or 0
    cancelled = db.scalar(
        select(func.count(Appointment.id)).where(Appointment.status == "cancelled")
    ) or 0
    pending_escalations = db.scalar(
        select(func.count(Escalation.id)).where(Escalation.status == "pending")
    ) or 0
    total_conversations = db.scalar(select(func.count(Conversation.id))) or 0
    booked_today = db.scalar(
        select(func.count(Appointment.id))
        .join(AvailabilitySlot, Appointment.slot_id == AvailabilitySlot.id)
        .where(
            AvailabilitySlot.start_time >= start,
            AvailabilitySlot.start_time < end,
            Appointment.status == "confirmed",
        )
    ) or 0
    doctors = db.scalar(select(func.count(Doctor.id)).where(Doctor.active.is_(True))) or 0
    departments = db.scalar(select(func.count(Department.id))) or 0

    # Last 7 local days: appointments created and escalations created.
    appointment_series = []
    escalation_series = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_start, day_end = local_day_bounds(day)
        created = db.scalar(
            select(func.count(Appointment.id)).where(
                Appointment.created_at >= day_start, Appointment.created_at < day_end
            )
        ) or 0
        escalations = db.scalar(
            select(func.count(Escalation.id)).where(
                Escalation.created_at >= day_start, Escalation.created_at < day_end
            )
        ) or 0
        appointment_series.append({"date": day.isoformat(), "appointments": created})
        escalation_series.append({"date": day.isoformat(), "escalations": escalations})

    dept_rows = db.execute(
        select(Department.name, func.count(Appointment.id))
        .join(Doctor, Doctor.department_id == Department.id)
        .join(Appointment, Appointment.doctor_id == Doctor.id)
        .where(Appointment.status != "cancelled")
        .group_by(Department.name)
        .order_by(func.count(Appointment.id).desc())
    ).all()

    intent_rows = db.execute(
        select(Conversation.intent, func.count(Conversation.id))
        .group_by(Conversation.intent)
        .order_by(func.count(Conversation.id).desc())
        .limit(6)
    ).all()

    return {
        "totals": {
            "appointments": total_appointments,
            "today": today_appointments,
            "confirmed": pending,
            "completed": completed,
            "cancelled": cancelled,
            "pending_escalations": pending_escalations,
            "conversations": total_conversations,
            "doctors": doctors,
            "departments": departments,
            "booked_today": booked_today,
        },
        "appointment_series": appointment_series,
        "escalation_series": escalation_series,
        "department_distribution": [
            {"department": name, "appointments": count} for name, count in dept_rows
        ],
        "intent_distribution": [{"intent": intent, "count": count} for intent, count in intent_rows],
        "generated_at": __import__("datetime").datetime.now(HOSPITAL_TZ).isoformat(),
        "timezone": str(HOSPITAL_TZ),
    }
