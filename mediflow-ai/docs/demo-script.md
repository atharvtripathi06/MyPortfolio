# MediFlow AI — 5-Minute Demo Script

This script guides a live demonstration of the MediFlow AI prototype. Adjust timing based on your audience's pace.

## Demo Environment

**URLs**:
- Patient interface: <http://127.0.0.1:5173/>
- Staff dashboard: <http://127.0.0.1:5173/staff>
- Login: `reception@mediflow.demo` / `MediFlow#2026`

**Backend health**: <http://127.0.0.1:8000/api/health>

---

## Part 1: Welcome Page (1 min)

### 1.1 Overview the Landing Page

Navigate to the root URL.

**Key points to highlight**:
- "AI Receptionist · English · हिन्दी · ಕನ್ನಡ" badge
- Demo badge (all synthetic data)
- "Start a conversation" primary CTA
- Voice / text toggle
- Three feature cards (multilingual, real slots, safety)
- "Open staff dashboard" link

### 1.2 Explain the Demo Mode

Show that all doctors, appointments are synthetic. Point to the FAQ section explaining voice availability depends on browser/system.

---

## Part 2: Patient Chat Flow (2 min)

### 2.1 Start a Conversation

Click "Start a conversation".

**Expected greeting**:
> "Hello! I'm MediFlow, the hospital reception assistant..."

Show quick replies: `Book appointment`, `Departments`, `Find a doctor`, `Hospital hours`, `Talk to staff`.

### 2.2 Book an Appointment (English)

Type or select: `I need a cardiology appointment tomorrow.`

Observe:
- Slots appear with doctor name
- Quick replies become time options (`9:30 AM — Dr. Ananya Rao`)
- Patient says `1` (or clicks)

Bot asks: `What's your name?` and `How can I contact you?`

Patient provides: `Rahul` and `+91 98765 43210`

Bot confirms: `Your appointment is confirmed. Reference MF-XXXXXX.`

### 2.3 Verify the Booking

Point out:
- The appointment card appears
- Reference number is visible
- "Reschedule" and "Cancel" options are available

### 2.4 Test Language Switching

Click the Hindi / हिन्दी / ಕನ್ನಡ selector.

Switch to `हिन्दी` and restart a new conversation.

Bot's greeting changes to Hindi (show the translation).

### 2.5 Demonstrate FAQ

Type: `What are the hospital timings?`

Observe:
- Bot returns Hindi answer: "आउटपेशेंट विभाग..."
- Shows FAQ source reference

---

## Part 3: Safety Escalation (1 min)

### 3.1 Trigger Red Flag

In the conversation, type (deviate from booking flow):

> "मेरे सीने में बहुत दर्द है और सांस नहीं आ रही है"  
> *(My chest hurts badly and I can't breathe)*

**Observe in Chat**:
- Bot response: "This sounds like a medical emergency. Please call 108 immediately..."
- Response should NOT include a booking card
- An escalation record is created

### 3.2 Check Staff Dashboard

Navigate to `/staff` (or click "View on staff dashboard").

Log in if prompted.

Go to **Escalations** tab:

- See the pending urgent escalation with red background
- Reference `ESC-...` with reason "chest pain, difficulty breathing"
- Action buttons: **Acknowledge**, **Resolve**, **Assign to me**

---

## Part 4: Staff Dashboard - Appointments (30 sec)

### 4.1 Overview Tab

Show:
- Cards: Today's appointments, Confirmed, Pending escalations, Total conversations
- Line chart: appointments created over last 7 days
- Bar chart: appointments by department

### 4.2 Appointments Page

Filter by "Today":

- List with status badges
- Click a row to see details
- Test reschedule: set new date, pick new slot
- Test cancel: show slot is released (status changes, no double-booking)

---

## Part 5: Staff Dashboard - Doctors (30 sec)

### 5.1 Doctors Page

- List with photo initials, specialization, languages, days available
- **Activate / Deactivate** toggle (show active = teal, inactive = greyed)
- **Add doctor** button shows form with languages, days, fees
- **Add availability** for a doctor shows time presets or custom times
- After creating slots, they appear in the OPD calendar

---

## Part 6: Conversations Audit (30 sec)

### 6.1 Conversations Page

- Search by language filter
- See transcript of any conversation with intent, language, provider
- Find the Hindi red-flag conversation
- Show escalation record is linked

---

## Part 7: Safety Reminder (15 sec)

Close with:

> "This is a demo. In a real emergency, call 108 immediately. The AI cannot dispatch ambulances or provide medical advice. All bookings are validated atomically against real slots. Staff must always follow hospital protocols."

---

## Cleanup (Optional)

If you need a fresh state:

1. Stop the dev servers (Ctrl+C in both terminals)
2. Reset the database:
```bash
cd mediflow-ai/backend
python -m app.database.seed --reset
```
3. Restart servers

---

## Key Talking Points

| Feature | What to Highlight |
|---------|-------------------|
| Real slots | "Slots from the database, validated at confirmation" |
| Safety | "Deterministic rules create escalations, LLM never overrides" |
| Multilingual | "English, Hindi, Kannada - no Google Translate" |
| Voice | "Browser speech API - no server-side processing" |
| No medical advice | "Always call 108 for emergencies" |
| Staff auth | "JWT login with PBKDF2 hashing" |
| Demo data | "Synthetic doctors, patients, appointments" |

---

## Common Questions & Answers

**Q: Can this handle real patients?**
A: The booking system is real, but it's a prototype. In production, you'd add rate limits, audit logging, and integration with hospital EMR systems.

**Q: Does AI call 108?**
A: No. The escalation notifies staff through the dashboard. Human staff must make emergency calls.

**Q: Can I add more languages?**
A: Yes. Extend the translations JSON and add FAQ entries for each language.

**Q: Will slots double-book?**
A: No. The `uq_appointment_active_slot` constraint prevents this. Only `confirmed` appointments block a slot; `cancelled` releases it.