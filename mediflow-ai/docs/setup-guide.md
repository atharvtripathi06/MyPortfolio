# MediFlow AI — Setup Guide

This guide covers running the MediFlow AI prototype on your machine.

## Prerequisites

| Requirement | Version |
|-------------|---------|
| Python      | 3.12+   |
| Node.js     | 18+     |
| Git         | 2.30+   |
| (Optional) Docker | for PostgreSQL |

---

## Quick Start (Zero-Setup Demo)

The project ships with SQLite as the default database, so you can start immediately without installing PostgreSQL.

### Terminal 1: Start the Backend

```bash
cd mediflow-ai/backend

# Install Python dependencies (create a venv first if desired)
python -m venv .venv
.\.venv\Scripts\activate  # Windows
# or: source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt

# Start the API server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

You should see:
```
INFO:     Started server process [...]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Terminal 2: Start the Frontend

```bash
cd mediflow-ai/frontend

# Install JavaScript dependencies
npm.cmd install

# Start the dev server
npm.cmd run dev -- --host 127.0.0.1
```

You should see:
```
  VITE v5.4.21  ready in 654 ms

  ➜  Local:   http://127.0.0.1:5173/
  ➜  Network: use --host to expose to the network
```

### Open in Browser

Navigate to: <http://127.0.0.1:5173/>

---

## Demo Credentials

Use these credentials to access the staff dashboard:

| Field | Value |
|-------|-------|
| Email | `reception@mediflow.demo` |
| Password | `MediFlow#2026` |

After logging in, you can view:

- **Overview**: Today's appointments, pending escalations, totals
- **Appointments**: Search, filter, reschedule, cancel bookings
- **Doctors**: List doctors, add new, manage availability slots
- **Escalations**: Review red-flag requests, acknowledge, resolve
- **Conversations**: Audit transcripts with intent and language tags

---

## Production Setup (PostgreSQL)

For a production-like environment, use PostgreSQL.

### Option 1: Docker Compose

```yaml
# docker-compose.yml in project root
version: "3.8"
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: mediflow
      POSTGRES_PASSWORD: securepassword
      POSTGRES_DB: mediflow
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "5432:5432"

volumes:
  pgdata:
```

Then:

```bash
docker compose up -d
```

### Option 2: Local PostgreSQL

1. Install PostgreSQL 15+
2. Create database and user
3. Set `DATABASE_URL` environment variable

---

## Environment Configuration

Copy `.env.example` to `.env` and customize:

```bash
cd mediflow-ai

# Copy and edit
copy .env.example .env    # Windows
# or: cp .env.example .env  # macOS/Linux

# Edit .env:
# - Set DEMO_MODE=false for production
# - Add GEMINI_API_KEY=your-key
# - Set DATABASE_URL for PostgreSQL
# - Change JWT_SECRET to a strong secret
```

---

## Database Migrations

MediFlow AI uses Alembic for schema migrations.

```bash
cd mediflow-ai/backend

# Auto-generate migration (after model changes)
python -m alembic revision --autogenerate -m "Add new feature"

# Apply migrations
python -m alembic upgrade head

# Create initial migration (if needed)
python -m alembic revision --autogenerate -m "initial"
python -m alembic upgrade head
```

---

## Resetting Demo Data

To clear and re-seed the synthetic database:

```bash
cd mediflow-ai/backend

# Reset runs migrations and seeds fresh demo data
python -m app.database.seed --reset
```

This is safe for demo environments only. In production, back up your data before any destructive operations.

---

## Development Tools

### TypeScript Type Check

```bash
cd mediflow-ai/frontend
npm.cmd run typecheck
```

### Build for Production

```bash
cd mediflow-ai/frontend
npm.cmd run build
```

The built files go to `dist/`.

### Start Production Preview

```bash
npm.cmd run preview
# Serves on http://localhost:4173
```

---

## Common Issues

### "Cannot reach the MediFlow service"

- Verify backend is running on port 8000
- Check `VITE_API_URL` is empty or matches the backend
- Ensure no firewall blocks localhost

### "Microphone access was blocked"

- Click the lock/camera icon in browser address bar
- Allow `microphone` permission
- Or switch to text input

### "No Hindi/Kannada voice is installed"

The browser TTS engine falls back to English when system voices are missing. This is expected on clean Windows installs. Text replies work regardless.

### Staff Login Fails

- Ensure backend is running (seed data includes staff user)
- Run reset if you've modified authentication
- Check `JWT_SECRET` matches between runs

---

## Project Structure

```
mediflow-ai/
├── backend/           # Python FastAPI service
│   ├── app/
│   │   ├── ai/           # Dialogue state machine, NLU
│   │   ├── api/          # Route handlers
│   │   ├── core/         # Config, security
│   │   ├── database/     # SQLAlchemy models, sessions, seed
│   │   └── services/     # Business logic
│   ├── requirements.txt
│   └── alembic/
├── frontend/          # React + TypeScript
│   ├── src/
│   │   ├── components/   # UI and layout
│   │   ├── features/     # Hooks and contexts
│   │   ├── i18n/         # Translations
│   │   ├── pages/        # Page-level components
│   │   ├── services/     # API client
│   │   └── styles/       # Tailwind config
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   ├── architecture.md
│   ├── api-contracts.md
│   └── setup-guide.md
├── .env.example
└── README.md
```