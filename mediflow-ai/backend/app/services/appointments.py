"""Availability and transactional appointment operations.

The AI never writes to the database directly: every mutation in this module is
validated, wrapped in a transaction, and backed by a unique constraint on slot_id.
"""
from __future__ import annotations

import re
import secrets
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models import Appointment, AvailabilitySlot, Doctor, Patient, utcnow
from app.services.errors import AppointmentConflictError, NotFoundError, SlotUnavailableError, ValidationError

# India has no daylight saving; a fixed offset keeps Windows and Linux behaviour identical.
HOSPITAL_TZ = timezone(timedelta(hours=5, minutes=30))
SLOT_LOOKAHEAD_DAYS = 21


def local_today() -> date:
    return datetime.now(HOSPITAL_TZ).date()


def local_day_bounds(day: date) -> tuple[datetime, datetime]:
    start_local = datetime.combine(day, time.min, tzinfo=HOSPITAL_TZ)
    end_local = start_local + timedelta(days=1)
    return (
        start_local.astimezone(timezone.utc).replace(tzinfo=None),
        end_local.astimezone(timezone.utc).replace(tzinfo=None),
    )


def to_local(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc).astimezone(HOSPITAL_TZ)


def format_local(value: datetime) -> str:
    return to_local(value).strftime("%a %d %b, %I:%M %p").replace(" 0", " ")


def format_local_time(value: datetime) -> str:
    return to_local(value).strftime("%I:%M %p").lstrip("0")


def format_local_date(value: datetime) -> str:
    return to_local(value).strftime("%a %d %b %Y").replace(" 0", " ")


def normalize_contact(contact: str) -> str:
    cleaned = contact.strip()
    if "@" in cleaned:
        return cleaned.lower()
    digits = re.sub(r"[^\d+]", "", cleaned)
    return digits


def validate_contact(contact: str) -> str:
    normalized = normalize_contact(contact)
    if "@" in normalized:
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValidationError("Please provide a valid email address.")
        return normalized
    digits = re.sub(r"\D", "", normalized)
    if len(digits) < 10 or len(digits) > 15:
        raise ValidationError("Please provide a valid phone number with at least 10 digits.")
    return normalized


def get_available_slots(
    db: Session, doctor_id: int, day: date, limit: int = 8
) -> list[AvailabilitySlot]:
    if day < local_today():
        return []
    start, end = local_day_bounds(day)
    now = utcnow()
    statement = (
        select(AvailabilitySlot)
        .where(
            AvailabilitySlot.doctor_id == doctor_id,
            AvailabilitySlot.status == "available",
            AvailabilitySlot.start_time >= start,
            AvailabilitySlot.start_time < end,
            AvailabilitySlot.start_time > now,
        )
        .order_by(AvailabilitySlot.start_time)
        .limit(limit)
    )
    return list(db.scalars(statement))


def find_available_slots_for_range(
    db: Session, doctor_id: int, start_day: date, days: int = 7, limit: int = 6
) -> list[AvailabilitySlot]:
    for offset in range(days):
        slots = get_available_slots(db, doctor_id, start_day + timedelta(days=offset), limit=limit)
        if slots:
            return slots
    return []


def _generate_reference(db: Session) -> str:
    for _ in range(8):
        reference = "MF-" + secrets.token_hex(3).upper()
        exists = db.scalar(select(Appointment.id).where(Appointment.appointment_reference == reference))
        if not exists:
            return reference
    raise AppointmentConflictError("Could not allocate an appointment reference. Please try again.")


def _upsert_patient(db: Session, name: str, contact: str, language: str) -> Patient:
    clean_name = " ".join(name.split()).strip()[:120]
    if len(clean_name) < 2:
        raise ValidationError("Please provide the patient's full name.")
    normalized = validate_contact(contact)
    patient = db.scalar(select(Patient).where(Patient.contact == normalized))
    if patient is None:
        patient = Patient(name=clean_name, contact=normalized, preferred_language=language)
        db.add(patient)
        db.flush()
    else:
        if patient.name != clean_name:
            patient.name = clean_name
        patient.preferred_language = language
    return patient


def get_appointment_by_reference(db: Session, reference: str) -> Appointment | None:
    ref = reference.strip().upper()
    return db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor).joinedload(Doctor.department),
            joinedload(Appointment.slot),
        )
        .where(Appointment.appointment_reference == ref)
    )


def book_appointment(
    db: Session,
    *,
    doctor_id: int,
    slot_id: int,
    patient_name: str,
    contact: str,
    language: str = "en",
    conversation_id: str | None = None,
    reason: str | None = None,
) -> Appointment:
    slot = db.scalar(
        select(AvailabilitySlot).where(AvailabilitySlot.id == slot_id).with_for_update()
    )
    if slot is None or slot.doctor_id != doctor_id:
        raise SlotUnavailableError("That slot no longer exists. Please choose another time.")
    if slot.status != "available":
        raise SlotUnavailableError("That slot has just been booked. Please choose another time.")
    if slot.start_time <= utcnow():
        raise SlotUnavailableError("That slot is in the past. Please choose a future time.")

    patient = _upsert_patient(db, patient_name, contact, language)

    duplicate = db.scalar(
        select(Appointment.id).where(
            Appointment.slot_id == slot_id,
            Appointment.status == "confirmed",
        )
    )
    if duplicate:
        raise SlotUnavailableError("That slot has just been booked. Please choose another time.")

    slot.status = "booked"
    appointment = Appointment(
        patient_id=patient.id,
        doctor_id=doctor_id,
        slot_id=slot.id,
        appointment_reference=_generate_reference(db),
        status="confirmed",
        reason=(reason or "")[:240] or None,
        conversation_id=conversation_id,
    )
    db.add(appointment)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise SlotUnavailableError("That slot was booked by someone else moments ago.") from exc
    db.refresh(appointment)
    return appointment


def reschedule_appointment(
    db: Session, *, reference: str, new_slot_id: int
) -> tuple[Appointment, datetime]:
    appointment = get_appointment_by_reference(db, reference)
    if appointment is None:
        raise NotFoundError("No appointment was found with that reference.")
    if appointment.status != "confirmed":
        raise AppointmentConflictError("Only confirmed appointments can be rescheduled.")
    if appointment.slot.start_time <= utcnow():
        raise AppointmentConflictError("This appointment has already taken place and cannot be rescheduled.")

    new_slot = db.scalar(
        select(AvailabilitySlot).where(AvailabilitySlot.id == new_slot_id).with_for_update()
    )
    if new_slot is None or new_slot.doctor_id != appointment.doctor_id:
        raise SlotUnavailableError("Please choose an available slot with the same doctor.")
    if new_slot.status != "available" or new_slot.start_time <= utcnow():
        raise SlotUnavailableError("That slot is no longer available. Please choose another time.")

    old_start = appointment.slot.start_time
    old_slot = appointment.slot
    old_slot.status = "available"
    new_slot.status = "booked"
    appointment.slot_id = new_slot.id
    appointment.updated_at = utcnow()
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise SlotUnavailableError("That slot was taken moments ago. Please choose another time.") from exc
    db.refresh(appointment)
    return appointment, old_start


def cancel_appointment(db: Session, *, reference: str, reason: str | None = None) -> Appointment:
    appointment = get_appointment_by_reference(db, reference)
    if appointment is None:
        raise NotFoundError("No appointment was found with that reference.")
    if appointment.status == "cancelled":
        raise AppointmentConflictError("This appointment is already cancelled.")
    if appointment.status == "completed":
        raise AppointmentConflictError("A completed appointment cannot be cancelled.")
    appointment.status = "cancelled"
    appointment.cancelled_at = utcnow()
    appointment.updated_at = utcnow()
    if reason:
        appointment.reason = reason[:240]
    appointment.slot.status = "available"
    db.commit()
    db.refresh(appointment)
    return appointment


def set_appointment_status(db: Session, *, reference: str, status: str) -> Appointment:
    if status not in {"confirmed", "completed", "cancelled", "no_show"}:
        raise ValidationError("Unsupported appointment status.")
    appointment = get_appointment_by_reference(db, reference)
    if appointment is None:
        raise NotFoundError("No appointment was found with that reference.")
    if status == "cancelled" and appointment.status != "cancelled":
        return cancel_appointment(db, reference=reference)
    if status in {"confirmed", "completed", "no_show"}:
        appointment.status = status
        appointment.updated_at = utcnow()
        if status != "confirmed":
            appointment.slot.status = "booked"
        db.commit()
        db.refresh(appointment)
    return appointment
