# Database Schema — Krikbuzz Live

Primary production engine: **PostgreSQL 16+** via SQLAlchemy 2 + `psycopg` v3 + Alembic migrations.
Automated test suite uses an isolated SQLite temp database via `DATABASE_URL` override in `backend/app/tests/conftest.py`.

## Tables & Constraints

| Table | Purpose | Key Indexes & Constraints |
|---|---|---|
| `users` | Registered fan/admin accounts (`bcrypt` password hash) | `UNIQUE(email)`, `CHECK(role IN ('fan', 'admin'))` |
| `matches` | Match metadata, teams, demo flag, innings & status | `PK(id)` (default demo uses `id = 'demo'`), `CHECK(status ...)`, `CHECK(current_innings IN (1, 2))` |
| `balls` | Persisted delivery events (source of truth for all stats) | `UNIQUE(match_id, seq)`, `INDEX(match_id, seq)`, `INDEX(match_id, innings, over_number)`, `FK(match_id)` CASCADE |
| `predictions` | Fan over run-bucket predictions & settled points | `UNIQUE(user_id, match_id, innings, over)`, `INDEX(match_id, innings, over)`, `CHECK(bucket IN ('0-5','6-10','11+'))` |
| `chat_messages` | Approved persistent match chat messages | `INDEX(match_id, created_at)`, `FK(user_id)`, `FK(match_id)` CASCADE |
| `innings_summaries` | Cached AI innings summaries keyed by `through_seq` | `INDEX(match_id, innings, through_seq)`, `FK(match_id)` CASCADE |

## Migrations (Alembic)

- Config: `backend/alembic.ini`, `backend/alembic/env.py` (reads `DATABASE_URL` from app settings).
- Initial revision: `backend/alembic/versions/0001_initial_schema.py`.

Run against PostgreSQL:
```powershell
cd backend
alembic upgrade head
```

Rollback one step:
```powershell
alembic downgrade -1
```

## Transaction Safety

- Predictions enforce uniqueness both via pre-check and database `UNIQUE(user_id, match_id, innings, over)` constraint, converting any concurrent `IntegrityError` into `HTTP 409`.
- Prediction settlement runs inside a DB commit only when `is_over_complete()` confirms 6 legal balls.
- Every ball gets a strictly increasing `seq` per `match_id`, protected by `UNIQUE(match_id, seq)`.
