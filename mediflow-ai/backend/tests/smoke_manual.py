import json
import sys
import time

import httpx

sys.stdout.reconfigure(encoding="utf-8")

BASE = "http://127.0.0.1:8000/api"
c = httpx.Client(base_url=BASE, timeout=30)


def show(label, r):
    print(f"\n=== {label} [{r.status_code}] ===")
    try:
        data = r.json()
    except Exception:
        print(r.text[:500])
        return None
    if isinstance(data, dict) and "reply" in data:
        print("intent:", data.get("intent"), "| stage:", data.get("stage"), "| provider:", data.get("provider"))
        print("reply:", data["reply"][:400].replace("\n", " | "))
        print("quick:", data.get("quick_replies"))
        print("cards:", [card.get("type") for card in data.get("cards", [])])
        if data.get("appointment"):
            print("appointment:", data["appointment"].get("reference"), data["appointment"].get("status"))
        if data.get("escalation"):
            print("escalation:", data["escalation"].get("reference"), data["escalation"].get("status"))
    else:
        print(json.dumps(data, ensure_ascii=False)[:600])
    return data


for _ in range(20):
    try:
        if c.get("/health").status_code == 200:
            break
    except Exception:
        time.sleep(0.5)

show("health", c.get("/health"))

start = c.post("/chat/sessions", json={"language": "en"})
start_data = start.json()
session = start_data["id"]
print("session:", session, "messages:", len(start_data.get("messages", [])))

r = show("book cardiology tomorrow", c.post("/chat/messages", json={"conversation_id": session, "message": "I want to book a cardiology appointment tomorrow", "language": "en"}))
r = show("any doctor", c.post("/chat/messages", json={"conversation_id": session, "message": "Any available doctor", "language": "en"}))
r = show("choose slot 1", c.post("/chat/messages", json={"conversation_id": session, "message": "1", "language": "en"}))
r = show("name", c.post("/chat/messages", json={"conversation_id": session, "message": "Test Patient", "language": "en"}))
r = show("contact", c.post("/chat/messages", json={"conversation_id": session, "message": "9876500001", "language": "en"}))
r = show("confirm", c.post("/chat/messages", json={"conversation_id": session, "message": "yes", "language": "en"}))
reference = (r.get("appointment") or {}).get("reference")

login = c.post("/auth/login", json={"email": "reception@mediflow.demo", "password": "MediFlow#2026"})
show("login", login)
token = login.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
show("appointments", c.get("/appointments", headers=headers, params={"search": reference or ""}))
show("analytics", c.get("/analytics/overview", headers=headers))

faq = c.post("/chat/sessions", json={"language": "hi"}).json()["id"]
show("hindi faq", c.post("/chat/messages", json={"conversation_id": faq, "message": "अस्पताल का समय क्या है?", "language": "hi"}))
faq2 = c.post("/chat/sessions", json={"language": "kn"}).json()["id"]
show("kannada faq", c.post("/chat/messages", json={"conversation_id": faq2, "message": "ಆಸ್ಪತ್ರೆಯ ಸಮಯ ಏನು?", "language": "kn"}))

red = c.post("/chat/sessions", json={"language": "en"}).json()["id"]
show("red flag", c.post("/chat/messages", json={"conversation_id": red, "message": "I have severe chest pain and cannot breathe", "language": "en"}))
show("escalations", c.get("/escalations", headers=headers, params={"status": "pending"}))

if reference:
    res = c.post("/chat/sessions", json={"language": "en"}).json()["id"]
    show("reschedule start", c.post("/chat/messages", json={"conversation_id": res, "message": f"reschedule {reference}", "language": "en"}))
    show("reschedule date", c.post("/chat/messages", json={"conversation_id": res, "message": "tomorrow", "language": "en"}))
    show("reschedule slot", c.post("/chat/messages", json={"conversation_id": res, "message": "1", "language": "en"}))
    show("reschedule confirm", c.post("/chat/messages", json={"conversation_id": res, "message": "yes", "language": "en"}))
    show("rescheduled appointment", c.get(f"/appointments/{reference}", headers=headers))

    can = c.post("/chat/sessions", json={"language": "en"}).json()["id"]
    show("cancel start", c.post("/chat/messages", json={"conversation_id": can, "message": f"cancel {reference}", "language": "en"}))
    show("cancel confirm", c.post("/chat/messages", json={"conversation_id": can, "message": "yes", "language": "en"}))
    show("cancelled appointment", c.get(f"/appointments/{reference}", headers=headers))

show("conversations", c.get("/conversations", headers=headers))
print("\nDONE")
