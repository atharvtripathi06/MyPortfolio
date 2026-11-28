from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_staff
from app.database.session import get_db
from app.models import Appointment, AvailabilitySlot, Department, Doctor, Escalation
from app.schemas import (
    AppointmentStatusUpdate,
    CancelRequest,
    DoctorCreate,
    DoctorUpdate,
    EscalationUpdate,
    RescheduleRequest,
    SlotBatchCreate,
)
from app.services import analytics
from app.services.appointments import (
    HOSPITAL_TZ,
    cancel_appointment,
    get_appointment_by_reference,
    local_day_bounds,
    local_today,
    reschedule_appointment,
    set_appointment_status,
)
from app.services.errors import MediFlowError
from app.services.escalations import list_escalations, update_escalation
from app.services.serializers import (
    appointment_dict,
    conversation_dict,
    doctor_dict,
    escalation_dict,
)

router = APIRouter(dependencies=[Depends(get_current_staff)], tags=["staff"])


@router.get("/analytics/overview")
def analytics_overview(db: Session = Depends(get_db)):
    return analytics.overview(db)


@router.get("/appointments")
def appointments(
    search: str | None = Query(default=None, max_length=120),
    status: str | None = Query(default=None),
    department: str | None = Query(default=None),
    day: date | None = Query(default=None, alias="date"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    if status and status not in {"confirmed", "completed", "cancelled", "no_show"}:
        raise HTTPException(status_code=422, detail="Unsupported status filter.")

    statement = (
        select(Appointment)
        .join(Appointment.patient)
        .join(Appointment.doctor)
        .join(Appointment.slot)
    )
    if department:
        statement = statement.join(Department, Doctor.department_id == Department.id).where(
            Department.slug == department
        )
    if status:
        statement = statement.where(Appointment.status == status)
    if day:
        start, end = local_day_bounds(day)
        statement = statement.where(
            AvailabilitySlot.start_time >= start, AvailabilitySlot.start_time < end
        )
    if search and search.strip():
        from app.models import Patient

        term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Appointment.appointment_reference.ilike(term),
                Patient.name.ilike(term),
                Patient.contact.ilike(term),
                Doctor.name.ilike(term),
            )
        )

    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    rows = (
        db.scalars(
            statement.options(
                joinedload(Appointment.patient),
                joinedload(Appointment.doctor).joinedload(Doctor.department),
                joinedload(Appointment.slot),
            )
            .order_by(AvailabilitySlot.start_time.desc())
            .offset(offset)
            .limit(limit)
        )
        .unique()
        .all()
    )
    return {
        "items": [appointment_dict(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/appointments/{reference}")
def appointment_detail(reference: str, db: Session = Depends(get_db)):
    appointment = get_appointment_by_reference(db, reference)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    return appointment_dict(appointment)


@router.post("/appointments/{reference}/cancel")
def appointment_cancel(
    reference: str, payload: CancelRequest | None = None, db: Session = Depends(get_db)
):
    try:
        appointment = cancel_appointment(
            db, reference=reference, reason=payload.reason if payload else None
        )
    except MediFlowError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return appointment_dict(appointment)


@router.post("/appointments/{reference}/reschedule")
def appointment_reschedule(
    reference: str, payload: RescheduleRequest, db: Session = Depends(get_db)
):
    if not payload.confirm:
        raise HTTPException(
            status_code=422, detail="Reschedule requires explicit confirmation (confirm=true)."
        )
    try:
        appointment, old_start = reschedule_appointment(
            db, reference=reference, new_slot_id=payload.new_slot_id
        )
    except MediFlowError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return {"appointment": appointment_dict(appointment), "previous_start": old_start.isoformat() + "Z"}


@router.patch("/appointments/{reference}/status")
def appointment_status(
    reference: str, payload: AppointmentStatusUpdate, db: Session = Depends(get_db)
):
    try:
        appointment = set_appointment_status(db, reference=reference, status=payload.status)
    except MediFlowError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return appointment_dict(appointment)


@router.get("/escalations")
def escalations(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if status and status not in {"pending", "acknowledged", "resolved"}:
        raise HTTPException(status_code=422, detail="Unsupported escalation status.")
    rows = list_escalations(db, status=status)
    return {"items": [escalation_dict(row) for row in rows], "total": len(rows)}


@router.patch("/escalations/{escalation_id}")
def escalation_update(
    escalation_id: int, payload: EscalationUpdate, db: Session = Depends(get_db)
):
    try:
        escalation = update_escalation(
            db,
            escalation_id,
            status=payload.status,
            assigned_staff=payload.assigned_staff,
        )
    except MediFlowError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return escalation_dict(escalation)


@router.get("/conversations")
def conversations(
    status: str | None = Query(default=None),
    language: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    from app.models import Conversation

    statement = select(Conversation).order_by(Conversation.started_at.desc())
    if status:
        statement = statement.where(Conversation.status == status)
    if language:
        statement = statement.where(Conversation.language == language)
    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    rows = db.scalars(statement.offset(offset).limit(limit)).all()
    return {
        "items": [conversation_dict(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/conversations/{conversation_id}")
def conversation_detail(conversation_id: str, db: Session = Depends(get_db)):
    from app.models import Conversation

    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation_dict(conversation, include_messages=True)


def _slugify(name: str, db: Session) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "doctor"
    candidate = base
    counter = 2
    while db.scalar(select(Doctor.id).where(Doctor.slug == candidate)):
        candidate = f"{base}-{counter}"
        counter += 1
    return candidate


@router.post("/doctors", status_code=201)
def create_doctor(payload: DoctorCreate, db: Session = Depends(get_db)):
    department = db.get(Department, payload.department_id)
    if department is None:
        raise HTTPException(status_code=422, detail="Department not found.")
    doctor = Doctor(
        **payload.model_dump(exclude={"department_id"}),
        department_id=department.id,
        slug=_slugify(payload.name, db),
    )
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return doctor_dict(doctor)


@router.patch("/doctors/{doctor_id}")
def update_doctor(doctor_id: int, payload: DoctorUpdate, db: Session = Depends(get_db)):
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    data = payload.model_dump(exclude_unset=True)
    if "department_id" in data:
        department = db.get(Department, data["department_id"])
        if department is None:
            raise HTTPException(status_code=422, detail="Department not found.")
    for field, value in data.items():
        setattr(doctor, field, value)
    db.commit()
    db.refresh(doctor)
    return doctor_dict(doctor)


@router.post("/doctors/{doctor_id}/slots", status_code=201)
def create_slots(doctor_id: int, payload: SlotBatchCreate, db: Session = Depends(get_db)):
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    if payload.date < local_today():
        raise HTTPException(status_code=422, detail="Cannot create slots in the past.")
    created = []
    skipped = 0
    for raw in payload.times:
        if not re.fullmatch(r"\d{1,2}:\d{2}", raw.strip()):
            raise HTTPException(status_code=422, detail=f"Invalid time: {raw}")
        hour, minute = (int(part) for part in raw.strip().split(":"))
        if hour > 23 or minute > 59:
            raise HTTPException(status_code=422, detail=f"Invalid time: {raw}")
        local_start = datetime.combine(payload.date, time(hour, minute), tzinfo=HOSPITAL_TZ)
        start_utc = local_start.astimezone(timezone.utc).replace(tzinfo=None)
        end_utc = start_utc + timedelta(minutes=doctor.appointment_duration_minutes)
        existing = db.scalar(
            select(AvailabilitySlot).where(
                AvailabilitySlot.doctor_id == doctor.id,
                AvailabilitySlot.start_time == start_utc,
            )
        )
        if existing:
            skipped += 1
            continue
        slot = AvailabilitySlot(
            doctor_id=doctor.id, start_time=start_utc, end_time=end_utc, status="available"
        )
        db.add(slot)
        created.append(slot)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Some slots already exist.") from None
    return {
        "created": len(created),
        "skipped": skipped,
        "date": payload.date.isoformat(),
        "slots": [
            {
                "id": slot.id,
                "start_time": slot.start_time.isoformat() + "Z",
                "status": slot.status,
            }
            for slot in created
        ],
    }
