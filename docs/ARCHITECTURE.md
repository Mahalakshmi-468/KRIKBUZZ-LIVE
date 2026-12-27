# Architecture — Krikbuzz Live

## Overview

Krikbuzz Live is separated cleanly into a React/TypeScript SPA frontend and a Python/FastAPI backend backed by PostgreSQL (primary persistence), Redis (Pub/Sub, distributed locks, and rate limiting), and a modular LLM provider layer (Gemini API primary, deterministic fallbacks when unconfigured).

```mermaid
flowchart LR
  User["Fan / Admin Browser (React + Vite)"] -->|HTTPS REST /api/*| API["FastAPI Backend"]
  User <-->|WebSocket /ws?matchId=demo&since=N| WS["MatchHub WebSocket"]
  API --> DB["PostgreSQL (SQLAlchemy + Alembic)"]
  API --> AI["Modular AI Layer (Gemini + Fallbacks)"]
  SIM["Demo Simulator (3s loop)"] --> DB
  SIM -->|Distributed NX Lock| REDIS["Redis Pub/Sub & Locks"]
  SIM -->|Publish ball events| REDIS
  REDIS -->|Fan-out to all instances| WS
  API -->|Chat & Leaderboard events| REDIS
  SIM -.->|Async non-blocking task| AI
```

## Key Design Decisions (Beginner-Friendly Explanation)

1. **PostgreSQL as Single Source of Truth**
   Every run, wicket, extra, prediction, leaderboard score, and chat message is calculated from stored relational rows. Nothing displayed on screen is hardcoded or fabricated.

2. **Real-Time Atomic WebSocket Replay (`/ws?matchId=demo&since=<seq>`)**
   To prevent the classic race condition where a ball is inserted *between* querying missed balls and joining the live broadcast:
   - First, the server subscribes the client's `asyncio.Queue` to `MatchHub`.
   - Second, the server queries PostgreSQL for all balls with `seq > since` ordered ascending.
   - Third, it sends all replayed balls and tracks `last_sent_seq`.
   - Finally, it streams live events from the queue, skipping any `ball` with `seq <= last_sent_seq`.
   - Result: **no missed deliveries, no duplicates, strict ascending order**.

3. **Multi-Instance Redis Pub/Sub & Simulator Lock**
   - In production with `REDIS_URL` set, `PubSubBroker` publishes every match event to Redis channel `krikbuzz:match:{id}` so every backend instance broadcasts to its connected WebSocket fans.
   - The `demo` simulator acquires a Redis `SET NX EX` lock (`krikbuzz:lock:sim:demo`) so multiple backend instances never insert duplicate deliveries for the same tick.
   - In local dev without Redis, the app falls back safely to in-process asyncio Pub/Sub (explicitly logged).

4. **Non-Blocking AI Commentary**
   A ball is committed and broadcast to fans *immediately* with a deterministic grounded line. Gemini commentary runs asynchronously in a background task and sends a `{"type":"commentary","seq":...}` patch once complete — so slow or failing LLM calls never stall live scoring.

5. **Strict Cricket Scoring Engine (`backend/app/services/scoring.py`)**
   Pure functions separate legal deliveries (`dot`, `run`, `four`, `six`, `wicket`, `bye`, `leg_bye`) from illegal deliveries (`wide`, `no_ball`). Overs and run rate use exact legal-ball counts.

## Scaling to 100,000 Concurrent Fans

*Note: Krikbuzz Live has NOT been load-tested to 100,000 concurrent users. Below is the documented architecture evolution required to reach that scale:*

1. **Dedicated WebSocket Edge Gateway / Horizontal Pods:** Run stateless FastAPI WebSocket pods behind an L7 load balancer (ALB / Envoy / NGINX) tuned for high file-descriptor limits (`ulimit -n`), terminating TLS at the edge.
2. **Redis Cluster or NATS JetStream Fan-Out:** Partition Pub/Sub channels per match/shard to avoid single-node Redis saturation. Consider a Go/Rust edge fan-out gateway subscribing once to Redis and fanning out to 10k+ sockets per node.
3. **Read Replicas + Caching for Replay & Analytics:** Serve `GET /api/matches/:id/balls?since=...`, `/analytics`, and `/leaderboard` from PostgreSQL read replicas plus short-TTL Redis caches (keyed by `match_id:last_seq`) so 100k reconnecting clients do not hammer the primary writer.
4. **Connection Pooling (PgBouncer):** Place PgBouncer in transaction pooling mode in front of PostgreSQL.
5. **Separated Worker Processes:** Move the simulator, prediction settlement, and Gemini commentary enrichment out of API pods into a dedicated worker (e.g., Celery / ARQ / standalone asyncio process).
6. **CDN + Edge Caching:** Serve the React static bundle via CDN (Cloudflare / Vercel / CloudFront) and cache static match metadata briefly.
7. **Observability & Backpressure:** Export Prometheus metrics (WS connections, publish-to-deliver p95/p99 latency, DB pool wait, Redis lag, LLM error rate) and drop slow clients cleanly rather than stalling broadcast loops.
