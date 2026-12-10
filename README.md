# FindIt AI — Intelligent Lost & Found Platform

An autonomous, multi-agent Lost & Found recovery ecosystem powered by FastAPI, SQLAlchemy, React, Tailwind CSS, Framer Motion, Computer Vision similarity, semantic NLP matching, geolocation radar, and encrypted ownership verification.

## Architecture

- **Backend (`/backend`)**:
  - **FastAPI + WebSocket** (`app/main.py`, `app/realtime.py`)
  - **SQLAlchemy Models** (`app/models.py`): `Users`, `Items`, `Matches`, `Verification`, `Notifications`, `Recovery`, `AuditLogs`, `SystemConfig`, `AgentEvents`
  - **6 Autonomous AI Agents** (`app/agents.py`, `app/ai_engine.py`):
    1. **Report Analysis Agent** — image signature + NLP attribute + vector embedding extraction
    2. **Matching Agent** — 4-factor weighted scoring (`Image 35% + NLP 30% + Location 20% + Time 15%`)
    3. **Ownership Verification Agent** — Fernet-encrypted private Q&A evaluation
    4. **Notification Agent** — WebSocket + persisted in-app/simulated email alerts
    5. **Recovery Coordination Agent** — safe public meetup scheduling, relay chat, mutual consent, dual confirmation
    6. **Fraud Detection Agent** — duplicate report & repeated failed-attempt escalation
  - **AI Mode**: Runs out-of-the-box in clearly labeled **Simulated AI Mode** (`simulated`), or switch to live OpenAI LLM/Vision by setting `OPENAI_API_KEY` in `.env`.

- **Frontend (`/frontend`)**:
  - React 18 + TypeScript + Vite + Tailwind CSS + Framer Motion + Lucide Icons
  - All 10 platform pages: Landing, Auth, User Dashboard, Report Lost, Report Found, AI Matching Dashboard, Ownership Verification, Notifications, Recovery Tracking, and Admin Command Console.

## Running Locally

### 1. Start Backend
```powershell
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### 2. Start Frontend
```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:5173`.

## Demo Credentials
- **Lost Item Reporter**: `alex@findit.demo` / `DemoUser123!`
- **Found Item Reporter**: `maya@findit.demo` / `DemoUser123!`
- **Administrator**: `admin@findit.demo` / `AdminFindIt123!`
