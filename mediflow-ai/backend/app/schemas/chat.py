from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Language = Literal["en", "hi", "kn"]


class ChatStartRequest(BaseModel):
    language: Language = "en"
    channel: str = Field(default="web", max_length=20)


class ChatMessageRequest(BaseModel):
    conversation_id: str = Field(min_length=8, max_length=64)
    message: str = Field(min_length=1, max_length=1200)
    language: Language | None = None

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty")
        return cleaned


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=6, max_length=200)


class CancelRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=240)


class RescheduleRequest(BaseModel):
    new_slot_id: int
    confirm: bool = False


class EscalationUpdate(BaseModel):
    status: Literal["pending", "acknowledged", "resolved"] | None = None
    assigned_staff: str | None = Field(default=None, max_length=120)


class DoctorCreate(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    department_id: int
    specialization: str = Field(min_length=2, max_length=160)
    qualifications: str = Field(default="", max_length=200)
    bio: str = Field(default="", max_length=1000)
    languages: str = Field(default="English", max_length=160)
    experience_years: int = Field(default=5, ge=0, le=60)
    consultation_fee: int = Field(default=500, ge=0, le=100_000)
    appointment_duration_minutes: int = Field(default=30, ge=10, le=120)
    available_days: str = Field(default="1,2,3,4,5", max_length=60)
    active: bool = True


class DoctorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=120)
    department_id: int | None = None
    specialization: str | None = Field(default=None, min_length=2, max_length=160)
    qualifications: str | None = Field(default=None, max_length=200)
    bio: str | None = Field(default=None, max_length=1000)
    languages: str | None = Field(default=None, max_length=160)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    consultation_fee: int | None = Field(default=None, ge=0, le=100_000)
    appointment_duration_minutes: int | None = Field(default=None, ge=10, le=120)
    available_days: str | None = Field(default=None, max_length=60)
    active: bool | None = None


class SlotGenerateRequest(BaseModel):
    doctor_id: int
    date: date
    times: list[str] = Field(default_factory=list, max_length=20)


class SlotBatchCreate(BaseModel):
    date: date
    times: list[str] = Field(default_factory=list, min_length=1, max_length=20)


class AppointmentStatusUpdate(BaseModel):
    status: Literal["confirmed", "completed", "cancelled", "no_show"]
    reason: str | None = Field(default=None, max_length=240)


class LanguageUpdate(BaseModel):
    language: Language


