# Krikbuzz Live

**AI-Powered Real-Time Cricket Match Centre** — India AI Open Round 2 competition project.

Krikbuzz Live is a full-stack real-time cricket platform combining a continuous simulated demo match (`match_id = "demo"`), gap-free WebSocket sequence replay, strict cricket scoring rules, transactional over predictions & leaderboard, moderated real-time fan chat, MatchDNA analytics, CrowdSense engagement metrics, and database-grounded CricketIQ AI features.

## Tech Stack

- **Frontend:** React 18, Vite 6, TypeScript, Tailwind CSS v4, React Router, Framer Motion, Lucide React, Recharts
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, WebSockets, `bcrypt`, `PyJWT`, `httpx`
- **Database & Infra:** PostgreSQL 16 (production primary), Redis 7 (Pub/Sub, distributed simulator lock, multi-instance rate limiting, with safe single-instance local fallback)
- **AI:** Modular LLM provider layer (`GeminiProvider` via `GEMINI_API_KEY`, backend-only, with deterministic grounded fallbacks)
- **Testing:** Pytest, HTTPX, FastAPI TestClient & WebSocket tests

## Features Implemented

- **Live Match Centre (`/`)** — Cinematic floodlit stadium hero, live scoreboard, recent balls ribbon, AI summary preview, MatchDNA preview, CrowdSense metrics, FanArena & chat previews.
- **Live Match Dashboard (`/live`)** — Batting & bowling tables computed from DB, run-rate progression chart, wicket timeline, extras breakdown, and admin-only simulation controls.
- **BallPulse (`/ballpulse`)** — Sequenced delivery-by-delivery timeline with filters (All, Boundaries, Wickets, Extras, Dots) and commentary source tags.
- **MatchDNA (`/matchdna`)** — Runs per over, momentum index, scoring distribution pie, boundary %, and partnerships computed strictly from stored balls.
- **FanArena (`/fanarena`)** — Over run-bucket predictions (`0-5`, `6-10`, `11+`), automatic lock on first ball, transactional settlement (`10`/`3`/`0` pts), leaderboard, badges, and personal history.
- **Fan Zone (`/fanzone`)** — Real-time match chat with server-side rate limiting (5 msgs / 10s, HTTP 429) and AI + fallback moderation (HTTP 422 on abusive text).
- **CricketIQ (`/cricketiq`)** — Grounded natural-language Q&A (`POST /api/matches/:id/ask`), explicit refusal of unsupported questions, and cached AI innings summaries.
- **Authentication (`/login`, `/signup`, `/profile`)** — `bcrypt` password hashing, JWT Bearer auth, server-side `fan`/`admin` RBAC.

## Project Structure

```text
KRIKBUZZ-LIVE/
├── backend/
│   ├── alembic/                  # Alembic env & 0001_initial_schema migration
│   ├── app/
│   │   ├── ai/                   # Modular provider, commentary, moderation, CricketIQ, summary
│   │   ├── api/routes/           # health, auth, matches, ws
│   │   ├── core/                 # Env settings, bcrypt & JWT helpers
│   │   ├── database/             # PostgreSQL-first SQLAlchemy engine & session
│   │   ├── models/               # Normalized ORM entities
│   │   ├── schemas/              # Pydantic request/response contracts
│   │   ├── services/             # Pure cricket scoring, analytics, predictions, rate limiter
│   │   ├── simulator/            # Continuous demo match engine (3s loop)
│   │   ├── websocket/            # Atomic replay hub + Redis/in-memory Pub/Sub broker
│   │   └── tests/                # 21 automated pytest integration/WS tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── assets/images/        # 6 locally stored licensed cricket photos
│   │   ├── components/           # AppShell, ScoreboardHero, BallBadge, WsStatusPill
│   │   ├── contexts/             # AuthContext, LiveMatchContext (WS replay/reconnect)
│   │   ├── pages/                # 10 connected pages
│   │   ├── services/             # Typed REST & WS client
│   │   └── types/                # Shared TypeScript interfaces
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vercel.json
├── docs/
│   ├── ARCHITECTURE.md           # System design + 100k scaling plan
│   ├── API.md                    # Exact REST & WebSocket contracts
│   ├── DATABASE.md               # Normalized schema & Alembic guide
│   ├── AI_DESIGN.md              # Grounding, fallback & moderation policy
│   ├── IMAGE_CREDITS.md          # Local photography credits & licenses
│   └── DEMO_GUIDE.md             # 20-minute competition walkthrough
├── docker-compose.yml            # Full Postgres + Redis + Backend + Frontend stack
├── render.yaml                   # Render blueprint for managed deployment
└── .env.example
```

## Quick Start

### Option A: Docker Compose (Recommended — real PostgreSQL 16 + Redis 7)
```powershell
Copy-Item .env.example .env
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/api/health`

### Option B: Local Python + Node Development
1. Copy `.env.example` to `.env` and set your PostgreSQL `DATABASE_URL` (e.g., Neon, Supabase, Render, or local Postgres). Leave `REDIS_URL` empty to use the safe in-memory fallback locally.
2. Backend:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
3. Frontend:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api` and `/ws` automatically.

## Running Automated Tests
```powershell
# Backend (uses isolated temp SQLite DB automatically via conftest.py)
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend typecheck & production build
cd frontend
npm run typecheck
npm run build
```

## Deployment
- **Render Blueprint:** Push to GitHub and deploy via [render.yaml](render.yaml) (provisions managed PostgreSQL, Redis, persistent WebSocket backend, and static frontend).
- **Separate Hosting (Vercel + Railway/Render/Fly + Neon + Upstash):**
  - Deploy `frontend/` with [frontend/vercel.json](frontend/vercel.json), setting `VITE_API_BASE_URL` and `VITE_WS_BASE_URL`.
  - Deploy `backend/` using [backend/Dockerfile](backend/Dockerfile), setting `ENVIRONMENT=production`, `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS`, and `GEMINI_API_KEY`.

## Known Limitations
- PostgreSQL and Redis were not installed in the development environment where this repo was generated, so automated tests ran against an isolated SQLite test DB and in-memory Pub/Sub fallback; live PostgreSQL/Redis integration and cloud deployment must be verified after provisioning credentials.
- No `GEMINI_API_KEY` was supplied during development, so AI features were verified in deterministic fallback mode.
- The 100,000 concurrent fan plan in `docs/ARCHITECTURE.md` is a design roadmap and has not been load-tested.
