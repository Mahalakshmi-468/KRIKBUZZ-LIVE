# API Contract — Krikbuzz Live

Base URL (local dev): `http://127.0.0.1:8000` (proxied at `/api` from Vite on `5173`).

## Required Competition Endpoints

### Health
- `GET /api/health`
  - Response `200`: `{"status":"ok"}`

### Authentication
- `POST /api/auth/signup`
  - Body: `{"email":"user@example.com","password":"password123","name":"User"}`
  - Response `201`: `{"token":"JWT_TOKEN","user":{"id":"...","email":"...","name":"...","role":"fan"}}`
  - Note: Public signup always enforces `role = "fan"` server-side.
- `POST /api/auth/login`
  - Body: `{"email":"user@example.com","password":"password123"}`
  - Response `200`: `{"token":"JWT_TOKEN","user":{"id":"...","email":"...","name":"...","role":"fan"}}`
- `GET /api/auth/me` *(Bearer JWT required)*
  - Response `200`: user profile with `id`, `email`, `name`, `role`, `created_at`.

### Matches & Deliveries
- `GET /api/matches`
  - Returns array of match summaries with computed scoreboards.
- `GET /api/matches/{id}`
  - Returns a single match summary with scoreboard, innings scores, and recent balls.
- `GET /api/matches/{id}/balls?since=<seq>`
  - Response `200`: `{"balls":[...]}` — every stored ball with `seq > since`, ordered ascending.

### Predictions & Leaderboard
- `POST /api/matches/{id}/predictions` *(Bearer JWT required)*
  - Body: `{"innings":1,"over":5,"bucket":"6-10"}`
  - Allowed buckets: `"0-5"`, `"6-10"`, `"11+"`
  - Rules: One prediction per user per over (`409` on duplicate). Locked once the first ball of `(innings, over)` exists (`409`).
  - Scoring on over completion: exact = `10 pts`, adjacent = `3 pts`, otherwise `0 pts`.
- `GET /api/matches/{id}/predictions/me` *(Bearer JWT required)*
  - Returns authenticated user's prediction history and settled points.
- `GET /api/matches/{id}/leaderboard`
  - Returns ranked leaderboard computed strictly from stored predictions.

### Community Chat
- `GET /api/matches/{id}/chat?limit=50`
  - Returns recent persisted approved messages.
- `POST /api/matches/{id}/chat` *(Bearer JWT required)*
  - Body: `{"text":"What a great shot!"}`
  - Rate limit: max **5 messages per user per 10 seconds** (`429` with `Retry-After`).
  - Moderation: abusive/disallowed messages rejected with **`422`** and never persisted or broadcast.

### CricketIQ & Insights
- `POST /api/matches/{id}/ask`
  - Body: `{"question":"What is the current score?"}`
  - Response `200`: `{"answer":"...","source":"...","grounded":true}`
- `GET /api/matches/{id}/summary?innings=1`
  - Returns AI-generated innings summary (3 highlights, scoring pattern, wickets, momentum).
- `GET /api/matches/{id}/analytics?innings=1`
  - Returns MatchDNA analytics computed strictly from stored balls.
- `GET /api/matches/{id}/engagement`
  - Returns CrowdSense real fan engagement metrics from DB counts.

### Admin Simulation
- `POST /api/matches/{id}/simulate` *(Bearer JWT + `role="admin"` required)*
  - Non-authenticated requests return `401`; fan role returns `403`.
  - Body (optional): `{"count":1,"reset":false}`

## WebSocket Endpoint

- `ws://<host>/ws?matchId=<id>&since=<seq>`
- Server replays every persisted ball with `seq > since` in order, then streams live JSON events:
  - `{"type":"ball","seq":1,"over_number":1,"ball_number":1,...}`
  - `{"type":"commentary","seq":1,"commentary":"...","commentary_source":"gemini"}`
  - `{"type":"chat","id":"...","user_name":"...","text":"...","created_at":"..."}`
  - `{"type":"leaderboard","match_id":"demo","entries":[...]}`
  - `{"type":"match_reset","match_id":"demo"}`
  - `{"type":"ping"}` (keepalive heartbeat)
