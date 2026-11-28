from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.orm import Session, joinedload

from app.ai.gemini import gemini
from app.core.config import settings
from app.database.session import get_db
from app.models import Department, Doctor, HospitalFAQ
from app.services.appointments import (
    find_available_slots_for_range,
    get_available_slots,
    local_today,
    to_local,
)
from app.services.faq import search_faqs
from app.services.serializers import department_dict, doctor_dict, slot_dict

router = APIRouter(tags=["catalog"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"
    return {
        "status": "ok" if database == "ok" else "degraded",
        "database": database,
        "ai_provider": settings.ai_provider,
        "demo_mode": settings.demo_mode,
    }


@router.get("/config")
def config():
    return {
        "hospital": {
            "name": settings.hospital_name,
            "phone": settings.hospital_phone,
            "address": settings.hospital_address,
            "timezone": settings.hospital_timezone,
        },
        "demo_mode": settings.demo_mode,
        "demo_notice": "All doctors, patients, appointments and conversations are synthetic demonstration data.",
        "ai": {
            "provider": settings.ai_provider,
            "gemini_configured": bool(settings.gemini_api_key),
            "fallback": "Deterministic multilingual rule engine with validated backend tools.",
            "model": settings.gemini_model if settings.gemini_api_key else None,
        },
        "voice": {
            "mode": "browser-web-speech",
            "stt": "Browser SpeechRecognition (Chrome/Edge recommended)",
            "tts": "Browser speechSynthesis",
            "languages": ["en-IN", "hi-IN", "kn-IN"],
            "note": "Voice availability depends on the browser and installed system voices. Text always works.",
        },
        "languages": ["en", "hi", "kn"],
    }


@router.get("/departments")
def departments(db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Department).options(joinedload(Department.doctors)).order_by(Department.name)
    ).unique()
    return {"items": [department_dict(row) for row in rows]}


@router.get("/doctors")
def doctors(
    department: str | None = Query(default=None),
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    statement = (
        select(Doctor)
        .options(joinedload(Doctor.department))
        .order_by(Doctor.department_id, Doctor.name)
    )
    if active_only:
        statement = statement.where(Doctor.active.is_(True))
    if department:
        statement = statement.join(Department).where(
            (Department.slug == department) | (Department.name.ilike(f"%{department}%"))
        )
    rows = db.scalars(statement).unique()
    return {"items": [doctor_dict(row) for row in rows]}


@router.get("/doctors/{doctor_id}/slots")
def doctor_slots(
    doctor_id: int,
    day: date | None = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
):
    doctor = db.get(Doctor, doctor_id)
    if doctor is None or not doctor.active:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    target = day or local_today()
    if day:
        if day < local_today():
            raise HTTPException(status_code=422, detail="Please choose a future date.")
        slots = get_available_slots(db, doctor.id, target, limit=20)
    else:
        slots = find_available_slots_for_range(db, doctor.id, target, days=14, limit=20)
        if slots:
            target = to_local(slots[0].start_time).date()
    return {
        "doctor": doctor_dict(doctor),
        "date": target.isoformat(),
        "slots": [slot_dict(slot) for slot in slots],
    }


@router.get("/faqs")
def faqs(
    q: str = Query(default="", max_length=300),
    language: str = Query(default="en", pattern="^(en|hi|kn)$"),
    db: Session = Depends(get_db),
):
    if q.strip():
        results = search_faqs(db, q, language, limit=5)
        return {
            "items": [
                {
                    "id": row.id,
                    "topic": row.topic,
                    "question": row.question,
                    "answer": row.answer,
                    "language": row.language,
                    "source": row.source,
                    "score": score,
                }
                for row, score in results
            ]
        }
    rows = db.scalars(
        select(HospitalFAQ)
        .where(HospitalFAQ.language == language, HospitalFAQ.approved.is_(True))
        .order_by(HospitalFAQ.topic)
    )
    return {
        "items": [
            {
                "id": row.id,
                "topic": row.topic,
                "question": row.question,
                "answer": row.answer,
                "language": row.language,
                "source": row.source,
            }
            for row in rows
        ]
    }
