"""CricketIQ — strictly database-grounded Ask the Match service.

Process:
1. Query actual match & delivery rows from the database.
2. Build a structured factual snapshot (source of truth).
3. Detect unsupported / out-of-scope questions and explicitly refuse them.
4. Answer factually via Gemini (when configured) strictly constrained to the
   snapshot, OR via deterministic structured answer synthesis when Gemini is
   not configured / unavailable.

Never invents scores, wickets, players, weather, future outcomes, or facts.
"""

import re
from typing import Any, Sequence

from app.ai.provider import LLMUnavailableError, get_llm_provider
from app.models.entities import Ball, Match
from app.services.scoring import (
    compute_all_innings_scorecards,
    compute_batter_stats,
    compute_bowler_stats,
    group_balls_by_over,
)

# Topics clearly NOT stored in the match database
_UNSUPPORTED_PATTERNS = [
    r"\b(weather|temperature|rain\s+forecast|humidity|wind\s+speed|pitch\s+report)\b",
    r"\b(who\s+will\s+win|predict\s+the\s+winner|odds|betting|dream11|fantasy)\b",
    r"\b(umpire|third\s+umpire|referee|commentator\s+name|crowd\s+attendance|ticket\s+price)\b",
    r"\b(career\s+average|world\s+cup\s+history|head[\s-]to[\s-]head|ranking|salary|age|wife|born)\b",
    r"\b(capital\s+of|president|prime\s+minister|stock\s+price|recipe|code\s+for)\b",
]
_UNSUPPORTED_RE = [re.compile(p, re.IGNORECASE) for p in _UNSUPPORTED_PATTERNS]

_SUPPORTED_HINT_RE = re.compile(
    r"\b(score|runs?|wickets?|overs?|run\s*rate|crr|rr|boundar(?:y|ies)|fours?|4s|sixes?|6s|"
    r"extras?|wides?|no[\s-]?balls?|byes?|leg[\s-]?byes?|dots?|last\s+(?:\d+|five|three|four|six)|"
    r"recent|previous\s+over|last\s+over|batter|batsman|bowler|batting|bowling|innings|"
    r"summary|status|match|team|playing|who\s+is|how\s+many|what\s+happened|target|highest|over\s+\d+)\b",
    re.IGNORECASE,
)


def _format_ball_short(b: Ball) -> str:
    over_str = f"{b.over_number - 1}.{b.ball_number}"
    if b.wicket:
        return f"{over_str}: W ({b.dismissed_batter or b.batter} {b.wicket_type or 'out'} off {b.bowler})"
    if b.extra_type == "wide":
        return f"{over_str}: {b.total_runs}wd"
    if b.extra_type == "no_ball":
        return f"{over_str}: {b.total_runs}nb"
    if b.extra_type == "bye":
        return f"{over_str}: {b.extras}b"
    if b.extra_type == "leg_bye":
        return f"{over_str}: {b.extras}lb"
    return f"{over_str}: {b.total_runs} run(s) ({b.batter} vs {b.bowler})"


def build_match_facts(match: Match, balls: Sequence[Ball]) -> dict[str, Any]:
    """Assemble exact database-backed facts for CricketIQ."""
    scorecards = compute_all_innings_scorecards(match, balls)
    active = next((sc for sc in scorecards if sc.innings == match.current_innings), scorecards[0])
    overs_map = group_balls_by_over(balls, match.current_innings)

    completed_overs_summary = [
        {
            "over": ov,
            "runs": sum(b.total_runs for b in ov_balls),
            "wickets": sum(1 for b in ov_balls if b.wicket),
            "legal_balls": sum(1 for b in ov_balls if b.is_legal),
        }
        for ov, ov_balls in overs_map.items()
    ]

    last_five = [_format_ball_short(b) for b in balls[-5:]]
    total_fours = sum(sc.fours for sc in scorecards)
    total_sixes = sum(sc.sixes for sc in scorecards)

    return {
        "match_id": match.id,
        "name": match.name,
        "venue": match.venue,
        "is_demo": match.is_demo,
        "status": match.status,
        "current_innings": match.current_innings,
        "batting_team": active.batting_team,
        "bowling_team": active.bowling_team,
        "score": f"{active.runs}/{active.wickets}",
        "runs": active.runs,
        "wickets": active.wickets,
        "overs": active.overs,
        "legal_balls": active.legal_balls,
        "run_rate": active.run_rate,
        "extras": active.extras,
        "wides": active.wides,
        "no_balls": active.no_balls,
        "byes": active.byes,
        "leg_byes": active.leg_byes,
        "fours": active.fours,
        "sixes": active.sixes,
        "total_match_fours": total_fours,
        "total_match_sixes": total_sixes,
        "dots": active.dots,
        "target_score": match.target_score,
        "result_text": match.result_text,
        "current_batter": active.current_batter,
        "current_bowler": active.current_bowler,
        "total_balls_recorded": len(balls),
        "last_five_deliveries": last_five,
        "overs_summary": completed_overs_summary,
        "batting": compute_batter_stats(balls, match.current_innings),
        "bowling": compute_bowler_stats(balls, match.current_innings),
    }


def _is_unsupported_question(question: str) -> bool:
    for pattern in _UNSUPPORTED_RE:
        if pattern.search(question):
            return True
    if not _SUPPORTED_HINT_RE.search(question):
        return True
    return False


def _answer_deterministically(question: str, facts: dict[str, Any]) -> str:
    """Synthesize a strictly factual answer from computed DB facts."""
    q = question.lower().strip()

    if facts["total_balls_recorded"] == 0:
        return (
            f"No deliveries have been recorded yet for {facts['name']} (match ID: {facts['match_id']}). "
            "I cannot report scores or statistics until balls are persisted."
        )

    if re.search(r"last\s+(five|5)|recent\s+deliver|recent\s+ball", q):
        items = facts["last_five_deliveries"]
        return "Last 5 deliveries: " + "; ".join(items) + "."

    if re.search(r"previous\s+over|last\s+over", q):
        overs_list = facts["overs_summary"]
        completed = [o for o in overs_list if o["legal_balls"] >= 6]
        if not completed:
            if overs_list:
                cur = overs_list[-1]
                return (
                    f"No over has completed yet. In the current over (Over {cur['over']}), "
                    f"{cur['runs']} run(s) and {cur['wickets']} wicket(s) have been recorded "
                    f"from {cur['legal_balls']} legal ball(s)."
                )
            return "There is not enough over data recorded yet to answer about the previous over."
        prev = completed[-1]
        return (
            f"In the previous completed over (Over {prev['over']}), "
            f"{prev['runs']} run(s) were scored with {prev['wickets']} wicket(s)."
        )

    over_match = re.search(r"\bover\s+(\d+)\b", q)
    if over_match:
        target_over = int(over_match.group(1))
        found = next((o for o in facts["overs_summary"] if o["over"] == target_over), None)
        if not found:
            return (
                f"I don't have stored delivery data for over {target_over} in innings "
                f"{facts['current_innings']} yet."
            )
        return (
            f"In over {target_over}, {found['runs']} run(s) and {found['wickets']} wicket(s) "
            f"were recorded ({found['legal_balls']} legal ball(s))."
        )

    if re.search(r"\bboundar(?:y|ies)|fours?|4s|sixes?|6s\b", q):
        total = facts["fours"] + facts["sixes"]
        return (
            f"In innings {facts['current_innings']}, {facts['batting_team']} have hit "
            f"{total} boundaries: {facts['fours']} four(s) and {facts['sixes']} six(es)."
        )

    if re.search(r"\brun\s*rate|\bcrr\b|\brr\b", q):
        return (
            f"The current run rate for {facts['batting_team']} is {facts['run_rate']:.2f} "
            f"({facts['runs']} runs in {facts['overs']} overs, {facts['legal_balls']} legal balls)."
        )

    if re.search(r"\bextras?|wides?|no[\s-]?balls?|byes?|leg[\s-]?byes?\b", q):
        return (
            f"Extras conceded in innings {facts['current_innings']}: {facts['extras']} total "
            f"({facts['wides']} wide(s), {facts['no_balls']} no-ball(s), "
            f"{facts['byes']} bye(s), {facts['leg_byes']} leg-bye(s))."
        )

    if re.search(r"\bwickets?\b", q):
        return (
            f"{facts['wickets']} wicket(s) have fallen in innings {facts['current_innings']} "
            f"({facts['batting_team']} are {facts['score']} in {facts['overs']} overs)."
        )

    if re.search(r"\bover(?:s)?\b", q) and "run" not in q and "score" not in q:
        return (
            f"{facts['overs']} overs ({facts['legal_balls']} legal balls) have been bowled "
            f"in innings {facts['current_innings']}."
        )

    if re.search(r"\bbatter|batsman|batting\b", q):
        batters = facts["batting"]
        if not batters:
            return "No batting stats are stored yet."
        top = sorted(batters, key=lambda b: -b["runs"])[:3]
        summary = ", ".join(
            f"{b['batter']} {b['runs']}({b['balls']})" + ("" if not b["out"] else " [out]")
            for b in top
        )
        return f"Current innings batting leaders: {summary}."

    if re.search(r"\bbowler|bowling\b", q):
        bowlers = facts["bowling"]
        if not bowlers:
            return "No bowling stats are stored yet."
        top = sorted(bowlers, key=lambda b: (-b["wickets"], b["economy"]))[:3]
        summary = ", ".join(
            f"{b['bowler']} {b['wickets']}/{b['runs_conceded']} ({b['overs']} ov)"
            for b in top
        )
        return f"Current innings bowling figures: {summary}."

    return (
        f"{facts['batting_team']} are {facts['score']} after {facts['overs']} overs "
        f"(run rate {facts['run_rate']:.2f}) in innings {facts['current_innings']} "
        f"against {facts['bowling_team']}, with {facts['fours']} four(s), {facts['sixes']} six(es), "
        f"and {facts['extras']} extra(s)."
    )


async def ask_the_match(
    question: str,
    match: Match,
    balls: Sequence[Ball],
) -> tuple[str, str, bool]:
    """Return (answer, source, grounded) strictly from stored match data."""
    cleaned_question = question.strip()
    if _is_unsupported_question(cleaned_question):
        return (
            "I don't have enough stored match data to answer that question. "
            "CricketIQ only answers factual questions about persisted match deliveries, "
            "scores, wickets, overs, run rate, boundaries, extras, batters, and bowlers.",
            "guardrail",
            False,
        )

    facts = build_match_facts(match, balls)
    if facts["total_balls_recorded"] == 0:
        return _answer_deterministically(cleaned_question, facts), "database", True

    provider = get_llm_provider()
    if not provider.is_configured:
        return _answer_deterministically(cleaned_question, facts), "database_fallback", True

    system_instruction = (
        "You are CricketIQ, a strictly factual cricket analyst. Answer the user's question "
        "using ONLY the JSON match facts supplied below. "
        "Never invent numbers, player names, venues, predictions, or external facts. "
        "If the facts do not contain the answer, clearly state that there is not enough "
        "stored match data to answer. Keep the answer concise (1-3 sentences)."
    )
    prompt = f"Match facts (source of truth):\n{facts}\n\nUser question: {cleaned_question}"
    try:
        answer = await provider.generate_text(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=0.0,
            max_output_tokens=160,
        )
        return answer, "gemini", True
    except LLMUnavailableError:
        return _answer_deterministically(cleaned_question, facts), "database_fallback", True
