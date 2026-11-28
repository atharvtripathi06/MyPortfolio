# MediFlow AI — API Contracts

This document describes the public API endpoints available for the MediFlow AI prototype.

All dates and times in responses are in UTC with `Z` suffix (e.g., `"2024-01-15T09:30:00Z"`). The frontend converts these to `Asia/Kolkata` for display.

---

## Authentication

### POST /api/auth/login

Obtain a JWT token for staff dashboard access.

**Request Body**:
```json
{
  "email": "string",
  "password": "string"
}
```

**Response** (200):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in_minutes": 480,
  "staff": {
    "id": 1,
    "name": "Demo Receptionist",
    "email": "reception@mediflow.demo",
    "role": "receptionist"
  }
}
```

**Error** (401):
```json
{
  "error": {
    "message": "Incorrect email or password.",
    "code": "auth_error"
  }
}
```

### GET /api/auth/me

Get information about the current staff user.

**Headers**: `Authorization: Bearer <token>`

**Response** (200):
```json
{
  "id": 1,
  "name": "Demo Receptionist",
  "email": "reception@mediflow.demo",
  "role": "receptionist"
}
```

---

## Configuration

### GET /api/config

Runtime configuration for the frontend.

**Response** (200):
```json
{
  "hospital": {
    "name": "MediFlow General Hospital",
    "phone": "+91 80 4000 1234",
    "address": "12 Health Avenue, Bengaluru 560001",
    "timezone": "Asia/Kolkata"
  },
  "demo_mode": true,
  "demo_notice": "All doctors, patients, appointments and conversations are synthetic demonstration data.",
  "ai": {
    "provider": "demo-rules",
    "gemini_configured": false,
    "fallback": "Deterministic multilingual rule engine with validated backend tools.",
    "model": null
  },
  "voice": {
    "mode": "browser-web-speech",
    "stt": "Browser SpeechRecognition",
    "tts": "Browser speechSynthesis",
    "languages": ["en-IN", "hi-IN", "kn-IN"],
    "note": "Voice availability depends on browser and installed system voices."
  },
  "languages": ["en", "hi", "kn"]
}
```

---

## Catalog (Public, No Auth Required)

### GET /api/departments

List all hospital departments.

**Response** (200):
```json
{
  "items": [
    {
      "id": 1,
      "slug": "cardiology",
      "name": "Cardiology",
      "name_hi": "हृदय रोग विभाग",
      "name_kn": "ಹೃದಯರೋಗ ವಿಭಾಗ",
      "description": "Heart health consultations...",
      "location": "Block A, 2nd floor",
      "phone": "+91 80 4000 1201",
      "doctor_count": 2
    }
  ]
}
```

### GET /api/doctors

List doctors, optionally filtered by department.

**Query Parameters**:
- `department` (optional): department slug or name
- `active_only` (optional): `true` (default) or `false`

**Response** (200):
```json
{
  "items": [
    {
      "id": 1,
      "name": "Dr. Ananya Rao",
      "slug": "ananya-rao",
      "department": "Cardiology",
      "department_slug": "cardiology",
      "specialization": "Interventional Cardiology",
      "qualifications": "MBBS, MD, DM (Cardiology)",
      "bio": "Senior cardiologist...",
      "languages": ["English", "Hindi", "Kannada"],
      "experience_years": 14,
      "consultation_fee": 900,
      "appointment_duration_minutes": 30,
      "available_days": [0, 1, 2, 3, 4, 5, 6],
      "active": true
    }
  ]
}
```

### GET /api/doctors/{doctor_id}/slots

Get available slots for a doctor.

**Query Parameters**:
- `date` (optional): ISO date string (`YYYY-MM-DD`). If omitted, returns slots starting from today.

**Response** (200):
```json
{
  "doctor": { ... doctor object ... },
  "date": "2024-01-15",
  "slots": [
    {
      "id": 123,
      "doctor_id": 1,
      "start_time": "2024-01-15T09:30:00Z",
      "end_time": "2024-01-15T10:00:00Z",
      "status": "available"
    }
  ]
}
```

---

## Chat (Public)

### POST /api/chat/sessions

Start a new conversation session.

**Request Body**:
```json
{
  "language": "en",
  "channel": "web"
}
```

**Response** (201):
```json
{
  "id": "conv_1234567890abcdef",
  "channel": "web",
  "language": "en",
  "started_at": "2024-01-15T10:00:00Z",
  "ended_at": null,
  "summary": "Conversation started",
  "intent": "UNKNOWN_INTENT",
  "stage": "IDLE",
  "status": "active",
  "escalation_status": "none",
  "ai_provider": "demo-rules",
  "collected": {},
  "message_count": 1,
  "messages": [
    {
      "id": 1,
      "role": "assistant",
      "message": "Hello! I'm MediFlow...",
      "timestamp": "2024-01-15T10:00:00Z",
      "intent": "UNKNOWN_INTENT",
      "meta": {
        "quick_replies": ["Book appointment", "Find a doctor", ...],
        "cards": [],
        "provider": "demo-rules"
      }
    }
 ]
}
```

### POST /api/chat/messages

Send a message and get the assistant's response.

**Request Body**:
```json
{
  "conversation_id": "conv_1234567890abcdef",
  "message": "I need a cardiology appointment",
  "language": "en"
}
```

**Response** (200):
```json
{
  "conversation_id": "conv_1234567890abcdef",
  "message": { ... message object ... },
  "reply": "I found these slots with Dr. Ananya Rao...",
  "intent": "BOOK_APPOINTMENT",
  "language": "en",
  "stage": "BOOK_SLOT",
  "status": "active",
  "quick_replies": ["10:30 AM", "11:00 AM"],
  "cards": [
    {
      "type": "slots",
      "items": [
        {
          "slot_id": 456,
          "doctor_id": 1,
          "doctor_name": "Dr. Ananya Rao",
          "department": "Cardiology",
          "start_time": "2024-01-15T09:30:00Z",
          "label": "9:30 AM",
          "local_date": "15 Jan 2024"
        }
      ]
    }
  ],
  "appointment": null,
  "escalation": null,
  "safety": null,
  "provider": "demo-rules",
  "ai_note": null,
  "tools_used": []
}
```

### PATCH /api/chat/sessions/{conversation_id}/language

Change the conversation language.

**Request Body**:
```json
{ "language": "hi" }
```

### GET /api/chat/sessions/{conversation_id}

Get full conversation details including all messages.

---

## Appointments (Staff Auth Required)

### GET /api/appointments

Search and filter appointments.

**Query Parameters**:
- `search`: reference, patient name, contact, or doctor name
- `status`: `confirmed`, `completed`, `cancelled`, `no_show`
- `department`: department slug
- `date`: ISO date for appointments on that day
- `limit`, `offset`: pagination

**Response**:
```json
{
  "items": [
    {
      "id": 42,
      "reference": "MF-2EFDB7",
      "status": "confirmed",
      "reason": null,
      "created_at": "2024-01-15T09:00:00Z",
      "updated_at": "2024-01-15T09:00:00Z",
      "cancelled_at": null,
      "patient": { "id": 7, "name": "Deepa Krishnan", "contact": "+919800000107" },
      "doctor": { "id": 1, "name": "Dr. Ananya Rao", "specialization": "Cardiology", "department": "Cardiology" },
      "slot": { "id": 456, "start_time": "2024-01-15T16:00:00Z", "end_time": "2024-01-15T16:30:00Z" }
    }
  ],
  "total": 14,
  "limit": 20,
  "offset": 0
}
```

### GET /api/appointments/{reference}

Get a single appointment by reference.

### POST /api/appointments/{reference}/cancel

Cancel an existing appointment.

**Request Body**:
```json
{ "reason": "Patient request" }
```

### POST /api/appointments/{reference}/reschedule

Move an appointment to a new slot.

**Request Body**:
```json
{
  "new_slot_id": 789,
  "confirm": true
}
```

### PATCH /api/appointments/{reference}/status

Update the appointment status.

**Request Body**:
```json
{ "status": "completed" }
```

---

## Escalations (Staff Auth Required)

### GET /api/escalations

List escalations, optionally filtered by status.

**Query Parameter**: `status` = `pending`, `acknowledged`, or `resolved`

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "reference": "ESC-DEMO01",
      "conversation_id": "conv_...",
      "reason": "Possible medical emergency: chest pain, difficulty breathing",
      "priority": "urgent",
      "status": "pending",
      "assigned_staff": null,
      "summary": "Patient reported severe pain...",
      "patient_contact": "+919800000201",
      "created_at": "2024-01-15T11:30:00Z",
      "updated_at": "2024-01-15T11:30:00Z",
      "language": "hi"
    }
  ],
  "total": 2
}
```

### PATCH /api/escalations/{id}

Update an escalation.

**Request Body**:
```json
{
  "status": "acknowledged",
  "assigned_staff": "Dr. Sharma"
}
```

---

## Analytics (Staff Auth Required)

### GET /api/analytics/overview

Get dashboard metrics.

**Response**:
```json
{
  "totals": {
    "appointments": 14,
    "today": 2,
    "confirmed": 8,
    "completed": 4,
    "cancelled": 2,
    "pending_escalations": 1,
    "conversations": 45,
    "doctors": 12,
    "departments": 6,
    "booked_today": 2
  },
  "appointment_series": [{ "date": "2024-01-09", "appointments": 1 }, ...],
  "escalation_series": [{ "date": "2024-01-09", "escalations": 0 }, ...],
  "department_distribution": [{ "department": "Cardiology", "appointments": 5 }, ...],
  "intent_distribution": [{ "intent": "BOOK_APPOINTMENT", "count": 25 }, ...],
  "generated_at": "2024-01-15T12:00:00+05:30",
  "timezone": "Asia/Kolkata"
}
```

---

## Doctors (Staff Auth for create/update)

### POST /api/doctors

Create a new doctor entry.

### PATCH /api/doctors/{id}

Update a doctor.

---

## Slots (Staff Auth for create)

### POST /api/doctors/{doctor_id}/slots

Create availability slots.

**Request Body**:
```json
{
  "date": "2024-01-20",
  "times": ["09:00", "09:30", "10:00"]
}
```

**Response**:
```json
{
  "created": 3,
  "skipped": 0,
  "date": "2024-01-20",
  "slots": [
    { "id": 901, "start_time": "2024-01-20T09:00:00Z", "status": "available" },
    ...
  ]
}
```