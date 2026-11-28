from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_staff
from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.database.session import get_db
from app.models import StaffUser
from app.schemas import LoginRequest

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    staff = db.scalar(select(StaffUser).where(StaffUser.email == payload.email.strip().lower()))
    if staff is None or not staff.active or not verify_password(payload.password, staff.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    token = create_access_token(staff.email, {"name": staff.name, "role": staff.role})
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in_minutes": settings.jwt_expires_minutes,
        "staff": {"id": staff.id, "name": staff.name, "email": staff.email, "role": staff.role},
    }


@router.get("/me")
def me(staff: StaffUser = Depends(get_current_staff)):
    return {"id": staff.id, "name": staff.name, "email": staff.email, "role": staff.role}
