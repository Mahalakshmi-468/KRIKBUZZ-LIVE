"""AI Innings Summary generator — 3 highlights, scoring, wickets, momentum."""

import json
from typing import Sequence

from app.ai.provider import LLMUnavailableError, get_llm_provider
from app.models.entities import Ball, Match
from app.services.scoring import compute_all_innings_scorecards, group_balls_by_over


def build_fallback_summary(match: Match, balls: Sequence[Ball], innings: int) -> dict:
    """Deterministic innings summary built strictly from persisted delivery rows."""
    innings_balls = [b for b in balls if b.innings == innings]
    scorecards = compute_all_innings_scorecards(match, balls)
    sc = next((s for s in scorecards if s.innings == innings), scorecards[0])
    overs_map = group_balls_by_over(balls, innings)

    if not innings_balls:
        return {
            "highlights": [
                "No deliveries have been recorded in this innings yet.",
                "Live insights will update automatically as balls arrive.",
                "Match analytics require persisted ball records.",
            ],
            "scoring_pattern": "Waiting for the first delivery to calculate scoring patterns.",
            "wicket_summary": "No wickets recorded yet.",
            "momentum_summary": "No momentum observations available yet.",
            "source": "fallback",
        }

    over_totals = [(ov, sum(b.total_runs for b in ob)) for ov, ob in overs_map.items()]
    best_over = max(over_totals, key=lambda x: x[1])
    wickets = [b for b in innings_balls if b.wicket]
    boundaries = sc.fours + sc.sixes

    highlights = [
        f"{sc.batting_team} stand at {sc.runs}/{sc.wickets} after {sc.overs} overs (run rate {sc.run_rate:.2f}).",
        f"Most productive over: Over {best_over[0]} yielded {best_over[1]} run(s).",
        f"Boundary count: {boundaries} total ({sc.fours} four(s) and {sc.sixes} six(es)) with {sc.extras} extra(s).",
    ]

    boundary_runs = sc.fours * 4 + sc.sixes * 6
    pct = round((boundary_runs / sc.runs) * 100, 1) if sc.runs > 0 else 0.0
    scoring_pattern = (
        f"{boundary_runs} of {sc.runs} runs ({pct}%) came from boundaries across "
        f"{sc.legal_balls} legal deliveries, with {sc.dots} dot ball(s)."
    )

    if wickets:
        details = ", ".join(
            f"{w.dismissed_batter or w.batter} ({w.over_number - 1}.{w.ball_number})"
            for w in wickets[-3:]
        )
        wicket_summary = f"{len(wickets)} wicket(s) fallen. Recent dismissals: {details}."
    else:
        wicket_summary = f"No wickets have fallen across {sc.overs} overs."

    if len(over_totals) >= 2:
        first_half = over_totals[: len(over_totals) // 2]
        second_half = over_totals[len(over_totals) // 2 :]
        avg_early = round(sum(r for _, r in first_half) / len(first_half), 1)
        avg_late = round(sum(r for _, r in second_half) / len(second_half), 1)
        trend = "accelerating" if avg_late > avg_early else "slowing" if avg_late < avg_early else "steady"
        momentum_summary = (
            f"Run scoring is {trend}: early overs averaged {avg_early} runs/over compared "
            f"to {avg_late} runs/over in the latest phase."
        )
    else:
        momentum_summary = (
            f"Opening over pace is {over_totals[0][1]} run(s) so far; more overs are needed "
            "to observe momentum swings."
        )

    return {
        "highlights": highlights,
        "scoring_pattern": scoring_pattern,
        "wicket_summary": wicket_summary,
        "momentum_summary": momentum_summary,
        "source": "fallback",
    }


async def generate_innings_summary(match: Match, balls: Sequence[Ball], innings: int) -> dict:
    """Generate AI innings summary (3 highlights, scoring, wickets, momentum)."""
    fallback = build_fallback_summary(match, balls, innings)
    innings_balls = [b for b in balls if b.innings == innings]
    if not innings_balls:
        return fallback

    provider = get_llm_provider()
    if not provider.is_configured:
        return fallback

    system_instruction = (
        "You are a factual cricket analyst. Return STRICT JSON only with keys: "
        '"highlights" (array of exactly 3 short strings), '
        '"scoring_pattern" (string), "wicket_summary" (string), "momentum_summary" (string). '
        "Use ONLY the facts provided — never invent scores or players."
    )
    prompt = f"Grounded summary facts:\n{json.dumps(fallback)}"
    try:
        raw = await provider.generate_text(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=0.2,
            max_output_tokens=280,
        )
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = json.loads(cleaned)
        highlights = parsed.get("highlights")
        if (
            isinstance(highlights, list)
            and len(highlights) == 3
            and isinstance(parsed.get("scoring_pattern"), str)
            and isinstance(parsed.get("wicket_summary"), str)
            and isinstance(parsed.get("momentum_summary"), str)
        ):
            return {
                "highlights": [str(h) for h in highlights],
                "scoring_pattern": parsed["scoring_pattern"],
                "wicket_summary": parsed["wicket_summary"],
                "momentum_summary": parsed["momentum_summary"],
                "source": "gemini",
            }
    except (LLMUnavailableError, json.JSONDecodeError, ValueError):
        pass
    return fallback
