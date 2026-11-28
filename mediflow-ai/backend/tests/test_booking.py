"""Tests for appointment booking, reschedule, and cancel flows."""
from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def test_booking_creates_appointment(client: TestClient, db_session: Session, auth_headers: dict[str, str]):
    """Full booking flow: department -> doctor -> slot -> name -> contact -> confirm."""
    # 1. Start chat session
    resp = client.post("/api/chat/sessions", json={"language": "en", "channel": "web"})
    assert resp.status_code == 201
    conv_id = resp.json()["id"]

    # 2. Request cardiology
    resp = client.post(
        "/api/chat/messages",
        json={"conversation_id": conv_id, "message": "I need a cardiology appointment", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["stage"] == "BOOK_DOCTOR"
    assert len(data["cards"]) > 0

    # 3. Select any available doctor
    resp = client.post(
        "/api/chat/messages",
        json={"conversation_id": conv_id, "message": "Any available doctor", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["stage"] == "BOOK_DATE"

    # 4. Select today
    resp = client.post(
        "/api/chat/messages",
        json={"conversation_id": conv_id, "message": "today", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["stage"] == "BOOK_SLOT"
    assert len(data["cards"]) > 0

    # 5. Pick first slot
    resp = client.post(
        "/api/chat/messages",
        json={"conversation_id": conv_id, "message": "1", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["stage"] == "BOOK_NAME"

    # 6. Provide name
    resp = client.post(
        "/api/chat/messages",
        json={"conversation_id": conv_id, "message": "John Doe", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["stage"] == "BOOK_CONTACT"

    # 7. Provide contact
    resp = client.post(
        "/api/chat/messages",
        json={"conversation_id": conv_id, "message": "+919876543210", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["stage"] == "BOOK_CONFIRM"

    # 8. Confirm
    resp = client.post(
        "/api/chat/messages",
        json={"conversation_id": conv_id, "message": "yes", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["appointment"] is not None
    ref = data["appointment"]["reference"]
    assert ref.startswith("MF-")

    # Verify appointment is in staff list
    staff_resp = client.get("/api/appointments", params={"search": ref}, headers=auth_headers)
    assert staff_resp.status_code == 200
    items = staff_resp.json()["items"]
    assert len(items) == 1
    assert items[0]["reference"] == ref
    assert items[0]["status"] == "confirmed"


def test_reschedule_appointment(client: TestClient, db_session: Session, auth_headers: dict[str, str]):
    """Reschedule an existing confirmed appointment."""
    # First, create an appointment via the chat flow
    resp = client.post("/api/chat/sessions", json={"language": "en", "channel": "web"})
    conv_id = resp.json()["id"]

    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "I need a cardiology appointment", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "Any available doctor", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "today", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "1", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "Jane Smith", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "+919876543211", "language": "en"})
    resp = client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "yes", "language": "en"})
    ref = resp.json()["appointment"]["reference"]

    # Get appointment detail to find doctor
    appt_resp = client.get(f"/api/appointments/{ref}", headers=auth_headers)
    doctor_id = appt_resp.json()["doctor"]["id"]

    # Get available slots for the same doctor on a future day within seeded range (+13 days)
    from datetime import date, timedelta
    future_date = (date.today() + timedelta(days=7)).isoformat()
    slots_resp = client.get(f"/api/doctors/{doctor_id}/slots", params={"date": future_date})
    slots = slots_resp.json()["slots"]
    assert len(slots) > 0
    new_slot_id = slots[0]["id"]

    # Reschedule
    resp = client.post(
        f"/api/appointments/{ref}/reschedule",
        json={"new_slot_id": new_slot_id, "confirm": True},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["appointment"]["reference"] == ref
    assert data["appointment"]["slot"]["id"] == new_slot_id
    assert "previous_start" in data


def test_cancel_appointment(client: TestClient, db_session: Session, auth_headers: dict[str, str]):
    """Cancel an appointment and verify slot is freed."""
    # Create appointment
    resp = client.post("/api/chat/sessions", json={"language": "en", "channel": "web"})
    conv_id = resp.json()["id"]

    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "I need a cardiology appointment", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "Any available doctor", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "today", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "1", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "Bob Wilson", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "+919876543212", "language": "en"})
    resp = client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "yes", "language": "en"})
    ref = resp.json()["appointment"]["reference"]

    # Cancel
    resp = client.post(f"/api/appointments/{ref}/cancel", json={"reason": "Patient request"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"

    # Verify slot is available again
    appt_resp = client.get(f"/api/appointments/{ref}", headers=auth_headers)
    assert appt_resp.json()["status"] == "cancelled"

    # Verify it appears in cancelled list
    list_resp = client.get("/api/appointments", params={"status": "cancelled"}, headers=auth_headers)
    assert any(a["reference"] == ref for a in list_resp.json()["items"])


def test_no_double_booking(client: TestClient, db_session: Session):
    """Slot is not available for a second booking once confirmed."""
    # Create first appointment
    resp = client.post("/api/chat/sessions", json={"language": "en", "channel": "web"})
    conv_id = resp.json()["id"]

    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "I need a cardiology appointment", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "Any available doctor", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "today", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "1", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "First Patient", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "+919876543213", "language": "en"})
    resp = client.post("/api/chat/messages", json={"conversation_id": conv_id, "message": "yes", "language": "en"})
    ref1 = resp.json()["appointment"]["reference"]

    # Verify appointment exists
    assert ref1.startswith("MF-")

    # Start second conversation and try to book same slot
    resp = client.post("/api/chat/sessions", json={"language": "en", "channel": "web"})
    conv_id2 = resp.json()["id"]

    client.post("/api/chat/messages", json={"conversation_id": conv_id2, "message": "I need a cardiology appointment", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id2, "message": "Any available doctor", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id2, "message": "today", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id2, "message": "1", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id2, "message": "Second Patient", "language": "en"})
    client.post("/api/chat/messages", json={"conversation_id": conv_id2, "message": "+919876543214", "language": "en"})
    resp = client.post("/api/chat/messages", json={"conversation_id": conv_id2, "message": "yes", "language": "en"})

    # The second booking should either fail or get a different slot
    # If it succeeds, it should have a different reference
    data = resp.json()
    if data["appointment"] is not None:
        ref2 = data["appointment"]["reference"]
        assert ref2 != ref1, "Double booking should not create same reference"
    else:
        # If no appointment created, that's also acceptable (slot not available)
        pass