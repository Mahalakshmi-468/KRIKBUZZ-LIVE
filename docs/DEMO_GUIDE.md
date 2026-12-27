# 20-Minute Competition Judge Walkthrough Guide

This script demonstrates every mandatory Krikbuzz Live capability using real backend data and live WebSockets.

## Pre-Demo Checklist
1. Backend running with database reachable (`GET /api/health` → `{"status":"ok"}`).
2. Frontend running (`http://localhost:5173` or deployed HTTPS URL).
3. Optional: Configure `GEMINI_API_KEY` to show live Gemini commentary & Q&A alongside fallback resilience.
4. Optional: Configure `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD` to showcase admin-only controls.

## Timed Script (20 Minutes)

### 0:00–2:00 — Product Vision & Match Centre Hero
- Open `/` (Home / Live Match Centre).
- Highlight the **Cinematic Cricket Intelligence** visual identity (emerald, ivory, charcoal, copper/gold) with real locally stored floodlit stadium photography.
- Point out the explicit **`Demo Match — Simulated`** badge (`match_id = "demo"`).

### 2:00–4:00 — 1. Signup & Login
- Click **Sign Up**, register a new fan account (e.g., `judge@example.com`).
- Open DevTools → Network to show `POST /api/auth/signup` returning `{ token, user: { role: "fan" } }`.
- Navigate to **Profile** to confirm JWT-backed session (`GET /api/auth/me`) and server-enforced `fan` role.
- Log out and log back in via **Log In** (`POST /api/auth/login`).

### 4:00–7:00 — 2–4. Live Demo Match, Scoreboard & Ball-by-Ball Updates
- Open **Live Board** (`/live`) and **BallPulse** (`/ballpulse`).
- Watch a new delivery arrive every ~3 seconds via WebSocket (`/ws?matchId=demo&since=<seq>`).
- Point out:
  - Legal vs illegal deliveries (wides/no-balls do not advance overs; byes/leg-byes do).
  - Run rate calculated strictly from legal balls.
  - Distinct BallPulse markers for dots, boundaries, extras, and wickets.
  - Instant grounded commentary on every ball (non-blocking async enrichment).

### 7:00–9:00 — 5. WebSocket Disconnection & Missed-Ball Replay
- Note the current sequence number `#N` in the top `LIVE WS | #N` pill.
- Demonstrate in two ways:
  1. Click the **Reconnect** button on the WS pill (or open DevTools → Offline for 10 seconds, letting 3+ deliveries persist).
  2. Call `GET /api/matches/demo/balls?since=<old_seq>` to prove persisted sequence replay.
- Re-enable network: show the WS pill switch `RECONNECTING → LIVE WS` and replay every missed delivery **in exact ascending order with zero duplicates**.

### 9:00–12:00 — 6–8. Over Predictions, Locking & Leaderboard Scoring
- Open **FanArena** (`/fanarena`).
- Submit a prediction (`0-5`, `6-10`, or `11+`) for the next open over.
- Explain transactional uniqueness (one prediction per user per over) and server-side lock once the first ball of that over is bowled (`HTTP 409`).
- Wait for the over to finish (6 legal balls): show automatic settlement (`10 pts` exact, `3 pts` adjacent, `0 pts` wrong) and real-time leaderboard broadcast update with achievement badge.

### 12:00–14:30 — 9–10. Real-Time Chat, Rate Limiting & AI Moderation
- Open **Fan Zone** (`/fanzone`).
- Send a normal cheering message (`"Great shot!"`) — persisted & broadcast live.
- Attempt an abusive message (`"You are such a stupid idiot"`) — blocked with **HTTP 422**, red moderation notice shown, message NOT persisted or broadcast.
- Send 6 rapid messages within 10 seconds — 6th message rejected with **HTTP 429** and `Retry-After` header.

### 14:30–17:00 — 11–13. CricketIQ, Refusal & MatchDNA Analytics
- Open **CricketIQ** (`/cricketiq`).
- Ask factual prompts: *"What is the current score?"*, *"How many boundaries have been hit?"*, *"What happened in the last five deliveries?"* — verify answers match the live scoreboard identically.
- Ask an unsupported prompt: *"What is the weather forecast tomorrow?"* — show explicit refusal badge (`Refused / Unsupported`).
- Show the **AI-Generated Innings Brief** (3 key highlights, scoring pattern, wickets, momentum).
- Open **MatchDNA** (`/matchdna`) to walk through Runs Per Over, Momentum Index, Scoring Distribution, and Partnerships derived strictly from stored balls.

### 17:00–20:00 — 14–15. Architecture, Admin RBAC & Scalability
- Explain the PostgreSQL-first Alembic schema, atomic WS replay-before-live queue pattern, Redis Pub/Sub + NX simulator lock, and modular Gemini provider.
- (Optional with admin login) Show admin-only `+1 Ball` / `+6 Balls` / `Reset Demo` panel on `/live` (`403` for fans, `200` for admins).
- Walk through the **100,000 concurrent fans** scaling plan in `docs/ARCHITECTURE.md` — honestly noting it is an architectural design, not yet load-tested at 100k scale.
