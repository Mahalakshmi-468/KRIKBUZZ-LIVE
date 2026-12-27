"""AI Ball Commentary service — asynchronous, strictly grounded, with safe fallback."""

from app.ai.provider import LLMUnavailableError, get_llm_provider
from app.models.entities import Ball


def build_fallback_commentary(ball: Ball) -> str:
    """Deterministic commentary derived strictly from actual delivery fields."""
    over_label = f"{ball.over_number - 1}.{ball.ball_number}"
    if ball.wicket:
        how = ball.wicket_type or "out"
        who = ball.dismissed_batter or ball.batter
        return f"Over {over_label}: WICKET! {who} dismissed ({how}) off {ball.bowler}."
    if ball.extra_type == "wide":
        return f"Over {over_label}: Wide ball from {ball.bowler}, {ball.total_runs} extra run(s) added."
    if ball.extra_type == "no_ball":
        return (
            f"Over {over_label}: No-ball from {ball.bowler}! "
            f"{ball.total_runs} total run(s) off the delivery."
        )
    if ball.extra_type == "bye":
        return f"Over {over_label}: {ball.extras} bye(s) taken off {ball.bowler}."
    if ball.extra_type == "leg_bye":
        return f"Over {over_label}: {ball.extras} leg-bye(s) taken off {ball.bowler}."
    if ball.delivery_type == "six":
        return f"Over {over_label}: SIX! {ball.batter} clears the rope off {ball.bowler}."
    if ball.delivery_type == "four":
        return f"Over {over_label}: FOUR! {ball.batter} finds the boundary off {ball.bowler}."
    if ball.total_runs == 0:
        return f"Over {over_label}: Dot ball — {ball.bowler} keeps {ball.batter} quiet."
    run_word = "run" if ball.runs_batter == 1 else "runs"
    return f"Over {over_label}: {ball.batter} takes {ball.runs_batter} {run_word} off {ball.bowler}."


async def generate_ball_commentary(ball: Ball) -> tuple[str, str]:
    """Generate one concise grounded commentary line.

    Returns (commentary_text, source) where source is 'gemini' or 'fallback'.
    """
    provider = get_llm_provider()
    if not provider.is_configured:
        return build_fallback_commentary(ball), "fallback"

    system_instruction = (
        "You are a concise cricket commentator. Write exactly ONE short broadcast "
        "commentary sentence (max 22 words) using ONLY the facts provided. "
        "Do NOT invent scores, venue details, match situations, or extra player names."
    )
    prompt = (
        f"Over: {ball.over_number - 1}.{ball.ball_number}\n"
        f"Bowler: {ball.bowler}\n"
        f"Batter: {ball.batter}\n"
        f"Delivery type: {ball.delivery_type}\n"
        f"Runs off bat: {ball.runs_batter}\n"
        f"Extras: {ball.extras} ({ball.extra_type or 'none'})\n"
        f"Total runs on ball: {ball.total_runs}\n"
        f"Wicket: {ball.wicket} ({ball.wicket_type or 'none'})"
    )
    try:
        text = await provider.generate_text(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=0.4,
            max_output_tokens=60,
        )
        return text.replace("\n", " ").strip(), "gemini"
    except LLMUnavailableError:
        return build_fallback_commentary(ball), "fallback"
