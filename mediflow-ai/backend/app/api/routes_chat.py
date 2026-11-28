from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.orchestrator import process_message, start_conversation
from app.database.session import get_db
from app.models import Conversation
from app.schemas import ChatMessageRequest, ChatStartRequest, LanguageUpdate
from app.services.serializers import conversation_dict

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/sessions", status_code=201)
def create_session(payload: ChatStartRequest, db: Session = Depends(get_db)):
    return start_conversation(db, language=payload.language, channel=payload.channel)


@router.get("/sessions/{conversation_id}")
def get_session(conversation_id: str, db: Session = Depends(get_db)):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation_dict(conversation, include_messages=True)


@router.patch("/sessions/{conversation_id}/language")
def set_language(conversation_id: str, payload: LanguageUpdate, db: Session = Depends(get_db)):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    conversation.language = payload.language
    db.commit()
    return {"conversation_id": conversation.id, "language": conversation.language}


@router.post("/messages")
async def send_message(payload: ChatMessageRequest, db: Session = Depends(get_db)):
    conversation = db.get(Conversation, payload.conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found. Please start a new conversation.")
    language = payload.language or conversation.language
    return await process_message(db, conversation, payload.message, language)
