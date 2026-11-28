"""Tests for FAQ retrieval and multilingual support."""
from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def test_faq_english(client: TestClient, db_session: Session):
    """FAQ search returns English answers."""
    resp = client.get("/api/faqs", params={"q": "hospital timings", "language": "en"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) > 0
    item = data["items"][0]
    assert item["language"] == "en"
    assert "8:00 AM" in item["answer"] or "8 AM" in item["answer"]


def test_faq_hindi(client: TestClient, db_session: Session):
    """FAQ search returns Hindi answers."""
    resp = client.get("/api/faqs", params={"q": "अस्पताल का समय", "language": "hi"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) > 0
    item = data["items"][0]
    assert item["language"] == "hi"
    assert "सुबह" in item["answer"] or "8:00" in item["answer"]


def test_faq_kannada(client: TestClient, db_session: Session):
    """FAQ search returns Kannada answers."""
    resp = client.get("/api/faqs", params={"q": "ಆಸ್ಪತ್ರೆಯ ಸಮಯ", "language": "kn"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) > 0
    item = data["items"][0]
    assert item["language"] == "kn"
    # Check for time-related terms in Kannada
    assert "8" in item["answer"] or "ಬೆಳಿಗ್ಗೆ" in item["answer"]


def test_faq_list_all_languages(client: TestClient, db_session: Session):
    """Listing FAQs without query returns all approved entries for that language."""
    for lang in ["en", "hi", "kn"]:
        resp = client.get("/api/faqs", params={"language": lang})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) >= 10  # 11 topics seeded
        for item in data["items"]:
            assert item["language"] == lang


def test_chat_faq_flow(client: TestClient, db_session: Session):
    """Chat flow for FAQ question returns grounded answer."""
    resp = client.post("/api/chat/sessions", json={"language": "en", "channel": "web"})
    conv_id = resp.json()["id"]

    resp = client.post(
        "/api/chat/messages",
        json={"conversation_id": conv_id, "message": "What are the hospital hours?", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] == "HOSPITAL_FAQ"
    assert "8:00 AM" in data["reply"] or "8 AM" in data["reply"]


def test_chat_faq_multilingual(client: TestClient, db_session: Session):
    """Chat FAQ works in Hindi and Kannada."""
    for lang, keyword in [("hi", "सुबह"), ("kn", "8")]:
        resp = client.post("/api/chat/sessions", json={"language": lang, "channel": "web"})
        conv_id = resp.json()["id"]

        question = "हॉस्पिटल का समय क्या है?" if lang == "hi" else "ಆಸ್ಪತ್ರೆಯ ಸಮಯ ಏನು?"
        resp = client.post(
            "/api/chat/messages",
            json={"conversation_id": conv_id, "message": question, "language": lang},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["intent"] == "HOSPITAL_FAQ"
        assert keyword in data["reply"]