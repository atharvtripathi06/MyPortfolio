"""Human escalation records. Staff notification is exposed via the dashboard only."""
from __future__ import annotations

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Conversation, ConversationMessage, Escalation, utcnow
from app.services.errors import NotFoundError, ValidationError


def _reference(db: Session) -> str:
    for _ in range(8):
        reference = "ESC-" + secrets.token_hex(3).upper()
        if not db.scalar(select(Escalation.id).where(Escalation.reference == reference)):
            return reference
    raise ValidationError("Could not allocate an escalation reference.")


def build_summary(db: Session, conversation_id: str, limit: int = 8) -> str:
    messages = list(
        db.scalars(
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.timestamp.desc())
            .limit(limit)
        )
    )
    lines = [f"{m.role}: {m.message[:240]}" for m in reversed(messages)]
    return "\n".join(lines)[-1600:]


def create_escalation(
    db: Session,
    *,
    conversation: Conversation,
    reason: str,
    priority: str = "high",
    patient_contact: str | None = None,
) -> tuple[Escalation, bool]:
    """Create one open escalation per conversation. Returns (escalation, created)."""
    if priority not in {"urgent", "high", "normal"}:
        priority = "high"
    existing = db.scalar(
        select(Escalation).where(
            Escalation.conversation_id == conversation.id,
            Escalation.status.in_(["pending", "acknowledged"]),
        )
    )
    if existing:
        return existing, False

    escalation = Escalation(
        reference=_reference(db),
        conversation_id=conversation.id,
        reason=reason[:240],
        priority=priority,
        status="pending",
        summary=build_summary(db, conversation.id),
        patient_contact=patient_contact,
    )
    db.add(escalation)
    conversation.escalation_status = "pending"
    conversation.status = "escalated"
    db.commit()
    db.refresh(escalation)
    return escalation, True


def list_escalations(db: Session, status: str | None = None) -> list[Escalation]:
    statement = select(Escalation).order_by(Escalation.created_at.desc())
    if status:
        statement = statement.where(Escalation.status == status)
    return list(db.scalars(statement))


def update_escalation(
    db: Session, escalation_id: int, *, status: str | None, assigned_staff: str | None
) -> Escalation:
    escalation = db.get(Escalation, escalation_id)
    if escalation is None:
        raise NotFoundError("Escalation not found.")
    if status is not None:
        if status not in {"pending", "acknowledged", "resolved"}:
            raise ValidationError("Unsupported escalation status.")
        escalation.status = status
        if escalation.conversation:
            escalation.conversation.escalation_status = status
            if status == "resolved":
                escalation.conversation.status = "closed"
                escalation.conversation.ended_at = escalation.conversation.ended_at or utcnow()
    if assigned_staff is not None:
        escalation.assigned_staff = assigned_staff.strip()[:120] or None
    escalation.updated_at = utcnow()
    db.commit()
    db.refresh(escalation)
    return escalation
