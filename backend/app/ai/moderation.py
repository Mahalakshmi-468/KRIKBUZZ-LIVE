"""AI + deterministic fallback chat moderation service.

Failure Policy (documented in docs/AI_DESIGN.md):
- Primary: Gemini classification when GEMINI_API_KEY is configured.
- Fallback: Deterministic local toxicity/abuse keyword & pattern filter whenever
  the LLM service is unconfigured or unavailable (fail-safe hybrid policy —
  rejects clearly abusive messages with HTTP 422 while allowing normal fan
  banter so chat remains usable during an LLM outage).
"""

import re
from dataclasses import dataclass

from app.ai.provider import LLMUnavailableError, get_llm_provider

# Focused abuse/harassment/hate/spam patterns for the deterministic fallback
_ABUSIVE_PATTERNS = [
    r"\b(idiot|moron|stupid|dumbass|loser|scumbag|trash\s+human)\b",
    r"\b(fuck|fucking|shit|bitch|bastard|asshole|dickhead|motherfucker|slut|whore)\b",
    r"\b(kill\s+yourself|kys|die\s+you|hate\s+you|i\s+will\s+hurt)\b",
    r"\b(scam|spam|buy\s+crypto|free\s+money|cheat\s+fix(?:ing)?)\b",
]
_COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in _ABUSIVE_PATTERNS]


@dataclass(frozen=True)
class ModerationResult:
    """Decision returned before persisting or broadcasting a chat message."""

    allowed: bool
    reason: str | None
    source: str  # "gemini" | "fallback"


def _local_moderate(text: str) -> ModerationResult:
    for pattern in _COMPILED_PATTERNS:
        if pattern.search(text):
            return ModerationResult(
                allowed=False,
                reason="Message blocked by moderation policy for abusive or disallowed language.",
                source="fallback",
            )
    # Reject excessive repeated-character spam
    if re.search(r"(.)\1{9,}", text):
        return ModerationResult(
            allowed=False,
            reason="Message blocked by moderation policy as spam.",
            source="fallback",
        )
    return ModerationResult(allowed=True, reason=None, source="fallback")


async def moderate_chat_message(text: str) -> ModerationResult:
    """Check chat message safety using Gemini (if configured) + fallback rules."""
    cleaned = text.strip()
    if not cleaned:
        return ModerationResult(allowed=False, reason="Message cannot be empty.", source="fallback")

    # Always apply fast deterministic safety screen first
    local_check = _local_moderate(cleaned)
    if not local_check.allowed:
        return local_check

    provider = get_llm_provider()
    if not provider.is_configured:
        return local_check

    system_instruction = (
        "You are a sports chat moderator. Classify whether the fan message is safe "
        "for a public cricket match chat. Mild sporting excitement is ALLOW. "
        "Profanity, insults, harassment, hate speech, threats, or spam are BLOCK. "
        "Respond strictly with either 'ALLOW' or 'BLOCK: <short reason>'."
    )
    try:
        verdict = await provider.generate_text(
            prompt=f"Fan message: {cleaned}",
            system_instruction=system_instruction,
            temperature=0.0,
            max_output_tokens=30,
        )
        upper = verdict.upper()
        if upper.startswith("BLOCK"):
            reason = verdict.split(":", 1)[1].strip() if ":" in verdict else "Abusive content detected."
            return ModerationResult(allowed=False, reason=reason, source="gemini")
        return ModerationResult(allowed=True, reason=None, source="gemini")
    except LLMUnavailableError:
        # Fail-safe policy: fall back to deterministic local safety screen
        return local_check
