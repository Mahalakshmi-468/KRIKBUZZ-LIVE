# AI Design — Krikbuzz Live (CricketIQ)

## Modular Provider Architecture

Located in `backend/app/ai/`:
- `provider.py` — Defines abstract `LLMProvider` and `GeminiProvider` (REST API via `httpx`, backend-only `GEMINI_API_KEY`, configurable `GEMINI_MODEL`). Swap in OpenAI, Anthropic, or a local model by adding a subclass in `get_llm_provider()`.
- `commentary.py` — Single-line ball commentary with non-blocking async enrichment.
- `moderation.py` — Hybrid AI + deterministic safety screen for fan chat.
- `cricket_iq.py` — Strictly database-grounded Q&A with explicit unsupported-question refusal.
- `summary.py` — AI innings summary (3 highlights, scoring pattern, wicket summary, momentum).

> **Important status note:** No live `GEMINI_API_KEY` was configured in this environment. All AI features were tested in **fallback mode** (`source="fallback"` / `"database_fallback"` / `"guardrail"`). Add `GEMINI_API_KEY` to `.env` to activate live Gemini responses.

## 1. AI Ball Commentary
- The simulator immediately saves and broadcasts each delivery with deterministic grounded commentary so the live feed is **never delayed**.
- If `GEMINI_API_KEY` is configured, `_enrich_commentary_async()` runs in the background, prompts Gemini using **only** the actual ball fields, saves the upgraded text to `balls.commentary`, and emits a WebSocket `{"type":"commentary","seq":...}` update.

## 2. CricketIQ — Ask the Match
1. Checks unsupported/out-of-scope patterns (weather, predictions/odds, external trivia, umpires, career stats). If unsupported, returns `grounded: false` and explicitly states there is not enough stored match data.
2. Queries PostgreSQL for the match and all deliveries.
3. Computes exact structured facts (`build_match_facts`) using the deterministic scoring service.
4. Passes ONLY those facts as source of truth to Gemini (temperature `0.0`), or generates a structured database answer when Gemini is unconfigured/unavailable.

## 3. Chat Moderation & Failure Policy
- **Policy:** Fail-safe **hybrid local + LLM screening**.
- A fast deterministic regex/spam screen always runs first to block clear profanity, harassment, threats, and repeated-character spam with **HTTP 422**.
- When `GEMINI_API_KEY` is set, Gemini performs nuanced classification (`ALLOW` / `BLOCK: <reason>`).
- **When the LLM is unavailable or times out:** the system falls back to the deterministic local filter rather than crashing chat or allowing unscreened abuse through. Rejected messages are **never** persisted or broadcast.

## 4. AI Innings Summary
- Explicitly labeled **AI-generated** in the UI (`ai_generated: true` in API response).
- Always cached per `(match_id, innings, through_seq)` in `innings_summaries` to avoid redundant LLM calls.
