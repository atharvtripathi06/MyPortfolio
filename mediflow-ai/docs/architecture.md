# MediFlow AI — Architecture

MediFlow AI is a prototype for an autonomous multilingual hospital receptionist system. It demonstrates:

- **End-to-end booking flow**: patient conversation → slot validation → confirmed appointment
- **Deterministic safety layer**: red-flag rules that create staff escalations
- **Real slot validation**: slots come from the database and are validated at booking time
- **Multi-language support**: English, Hindi, Kannada for the patient interface
- **Staff dashboard**: overview, appointments, escalations, and conversation audit

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Front-End (React)                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────────────┐ │
│  │  Welcome Page   │  │  Assistant UI   │  │  Staff Dashboard   │ │
│  │    (Landing)    │  │   (Chat Flow)   │  │  (Admin Panel)     │ │
│  └─────────────────┘  └─────────────────┘  └──────────────────────┘ │
│           │                    │                     │              │
│           ▼                    ▼                     ▼              │
│   ┌───────────────────────────────────────────────────────────────┐│
│   │                   React Router                                ││
│   │  /              → WelcomePage (patient)                        ││
│   │  /assistant     → AssistantPage (chat)                         ││
│   │  /staff/login   → StaffLoginPage (login)                       ││
│   │  /staff         → StaffLayout (protected)                      ││
│   │  /staff/appointments → AppointmentsPage                     ││
│   │  /staff/doctors       → DoctorsPage                          ││
│   │  /staff/escalations  → EscalationsPage                        ││
│   │  /staff/conversations→ ConversationsPage                      ││
│   └───────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────┘
                     │ HTTP API (JSON over HTTPS)
└─────────────────────────────────────────────────────────────────────┘
                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Back-End (FastAPI)                              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────┐│
│  │     Routes      │  │     AI          │  │    Services         ││
│  │  /api/config    │  │  orchestration  │  │  appointments       ││
│  │  /api/chat/*    │  │  - safety.py    │  │  escalations        ││
│  │  /api/departments│ │  - dialogue.py  │  │  analytics          ││
│  │  /api/doctors   │  │  - nlu.py       │  │  faq.py             ││
│  │  /api/appointments│ - gemini.py   │  │  serializers        ││
│  │  /api/escalations│  │                 │  └─────────────────────┘│
│  └─────────────────┘  └─────────────────┘          │              │
│           │                     │                    │              │
│           └───────────┬─────────┴────────────┬───────┘              │
│                       ▼                      ▼                      │
│           ┌─────────────────────┐┌──────────────────────┐           │
│           │   SQL Database      ││  Staff Authentication│           │
│           │  SQLite/PGHasma     ││  ✓ PBKDF2 + JWT      │           │
│           │  SQLAlchemy models  ││  ✓ Token-based auth  │           │
│           │  Alembic migrations ││  ✓ Staff session    │           │
│           └─────────────────────┘└──────────────────────┘           │
└─────────────────────────────────────────────────────────────────────┘
```

## Key Design Decisions

### 1. Deterministic Safety Layer (`safety.py`)

The safety layer evaluates patient input for red-flag patterns **before** any language model is consulted. Rules are defined as regex patterns for keywords such as "chest pain," "cannot breathe," "seizure," "unconscious," etc.

When a red flag is detected:
- No LLM response is returned to the patient
- A priority escalation record is created
- The conversation transitions to an `ESCALATED` state

**Important**: Staff must manually review and act. MediFlow does NOT dispatch emergency services or call any numbers automatically.

### 2. State Machine Booking Flow (`dialogue.py`)

The booking process is driven by a deterministic state machine that guarantees:

- Slot availability is validated **transactionally** at confirmation
- The partial unique index `uq_appointment_active_slot` prevents double bookings
- Cancelled appointments free their slots (only confirmed bookings block)
- Reschedules validate the new slot before releasing the old one

### 3. AI Provider: Demo Rules Engine (Default)

Without a Gemini API key, the system uses a deterministic rule engine for understanding patient intent and extracting entities. It is **not a fallback**—it is the **primary and validated** behavior.

With a Gemini key, the system:
- Uses structured extraction to improve entity matching
- Calls the grounded FAQ tool only for FAQ questions
- Still runs all safety and booking validation through the state machine

### 4. Database Schema

- **PostgreSQL** for production (via `DATABASE_URL`)
- **SQLite** for local zero-setup demo (`sqlite:///./mediflow.db`)
- Alembic migrations are defined and can be applied to PostgreSQL
- All times stored as naive UTC, serialized with `Z` suffix
- Local display uses `Asia/Kolkata`

### 5. Staff Authentication

- PBKDF2 password hashing (bcrypt-style iteration)
- JWT tokens signed with HS256
- Tokens expire after 8 hours
- Staff user `reception@mediflow.demo` / `MediFlow#2026` is seeded

### 6. Voice Support

- Browser Web Speech API for speech-to-text (STT) and speech synthesis (TTS)
- No server-side processing, no credentials required
- Three locales: `en-IN`, `hi-IN`, `kn-IN`
- Graceful degradation to text when voice unavailable

## Data Flow Example: Book Appointment

```
Patient: "I need a cardiology appointment tomorrow."

1. NLU extracts:
   - intent = BOOK_APPOINTMENT
   - department_slug = "cardiology"
   - requested_date = tomorrow

2. Safety check: NO red flags

3. State machine advances to BOOK_DEPARTMENT → BOOK_DOCTOR → BOOK_DATE → BOOK_SLOT

4. Patient selects slot → State machine advances to BOOK_NAME

5. Patient provides name and contact

6. State machine advances to BOOK_CONFIRM

7. Backend validates:
   - Slot is still available
   - No conflict with existing confirmed bookings
   - Transaction commits

8. Response: "Your appointment is confirmed. Reference MF-XXXXXX."
```

## Response Format

All API responses include:

- `provider`: `"demo-rules"` or `"gemini"` or `"gemini-tools"`
- `safety`: `null` or `{ category, priority, emergency, reason }` for escalations
- `quick_replies`: array of suggested follow-ups
- `cards`: structured data for rendering (departments, doctors, slots, appointment, escalation)
- `ai_note`: explanation of any fallback behavior
- `tools_used`: which read-only database tools were called

## Multi-Language

- All UI text is in i18n JSON with fallback to English
- FAQ responses are provided in all three languages from the database
- Bot responses and slot times are always localized to Asia/Kolkata
- Conversation `language` is set at session start and held for the entire visit