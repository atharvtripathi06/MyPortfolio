# MediFlow AI

**MediFlow AI** is a prototype of an autonomous, multilingual hospital receptionist system that:

- Accepts patient booking requests via chat or voice
- Validates real slot availability from a database
- Creates staff notifications for safety concerns
- Provides a secure staff dashboard for reviewing and managing appointments

## Quick Links

| Feature | Access |
|---------|--------|
| View demo | Click "Start a conversation" on the landing page |
| Staff dashboard | Click "Open staff dashboard" or visit `/staff` |
| Demo login | `reception@mediflow.demo` / `MediFlow#2026` |
| API docs | <http://127.0.0.1:8000/docs> |
| Setup guide | `docs/setup-guide.md` |
| Architecture | `docs/architecture.md` |
| API contracts | `docs/api-contracts.md` |
| Demo script | `docs/demo-script.md` |

## Key Features

### Patient Experience (English, Hindi, Kannada)
- Natural conversation interface
- Voice input with Web Speech API
- Real slot validation with department/doctor filter
- Booking reference for future changes

### Safety Layer
- Deterministic red-flag detection
- Staff escalation queue
- No automated emergency dispatch

### Staff Dashboard
- Overview analytics with Recharts
- Appointment search and management
- Doctor and slot management
- Conversation transcripts
- Escalation prioritization

## Technical Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts, Lucide |
| Backend | Python 3.12, FastAPI, SQLAlchemy, Alembic, Pydantic |
| Database | SQLite (demo) / PostgreSQL (production) |
| Auth | PBKDF2 + JWT |
| Voice | Web Speech API |
| AI | Deterministic rules (default) / Gemini API (optional) |

## Development Setup

```bash
# Terminal 1: Backend
cd mediflow-ai/backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2: Frontend
cd mediflow-ai/frontend
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1
```

## Architecture Overview

```
Patient Interface  ←→  REST API  ←→  Database
       ↓                ↑              ↑
   Staff Dashboard  ----+---- Auth & Tools
```

- **Patient interface**: public, stateless, three languages
- **Chat backend**: deterministic state machine with safety pre-checks
- **Tools**: read-only FAQ/search exposed to LLM; mutations go through the state machine
- **Staff API**: JWT-protected, full administrative capabilities

## Data Model Highlights

- **Bookings**: `confirmed`/`completed`/`cancelled`/`no_show` states
- **Slots**: Partial unique index prevents double bookings
- **Escalations**: `pending`/`acknowledged`/`resolved` with priority `urgent`/`high`/`normal`
- **Conversations**: retained for audit, includes intent and language

## Important Notes

⚠️ **This is a demo prototype.** All data is synthetic.
⚠️ **Not for medical use** — does not diagnose, prescribe, or replace clinical judgment.
⚠️ **No automated emergency dispatch** — staff must act on escalations.

For production use, add rate limiting, audit logging, and integration with hospital EMR systems.

## License

MIT — feel free to fork and experiment.