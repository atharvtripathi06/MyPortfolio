"""Curated hospital FAQ retrieval. Answers only from approved rows."""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HospitalFAQ

_STOPWORDS = {
    "the", "a", "an", "is", "are", "do", "does", "what", "when", "where", "how", "can", "i",
    "you", "we", "my", "to", "of", "for", "and", "in", "on", "at", "please", "tell", "me",
    "about", "hospital", "mediflow", "क्या", "कहाँ", "कब", "कैसे", "मुझे", "है", "का", "की",
    "ಮತ್ತು", "ಏನು", "ಎಲ್ಲಿ", "ಯಾವಾಗ", "ಹೇಗೆ", "ನನಗೆ", "ಆಸ್ಪತ್ರೆ",
}


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[\w\u0900-\u097F\u0C80-\u0CFF]+", text.lower())
        if len(token) > 1 and token not in _STOPWORDS
    }


def search_faqs(db: Session, query: str, language: str = "en", limit: int = 3) -> list[tuple[HospitalFAQ, int]]:
    rows = list(
        db.scalars(
            select(HospitalFAQ).where(HospitalFAQ.approved.is_(True), HospitalFAQ.language == language)
        )
    )
    if not rows:
        rows = list(
            db.scalars(select(HospitalFAQ).where(HospitalFAQ.approved.is_(True), HospitalFAQ.language == "en"))
        )
    query_tokens = _tokens(query)
    scored: list[tuple[HospitalFAQ, int]] = []
    for row in rows:
        haystack = f"{row.topic} {row.question} {row.keywords} {row.answer}"
        row_tokens = _tokens(haystack)
        overlap = len(query_tokens & row_tokens)
        phrase_bonus = 0
        lowered = query.lower().strip()
        for keyword in [k.strip().lower() for k in row.keywords.split(",") if k.strip()]:
            if keyword and keyword in lowered:
                phrase_bonus += 3
        if lowered and lowered in row.question.lower():
            phrase_bonus += 4
        score = overlap + phrase_bonus
        if score > 0:
            scored.append((row, score))
    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:limit]


def best_faq(db: Session, query: str, language: str = "en") -> HospitalFAQ | None:
    results = search_faqs(db, query, language, limit=1)
    if not results:
        return None
    row, score = results[0]
    if score < 2 and len(_tokens(query)) > 1:
        return None
    return row
