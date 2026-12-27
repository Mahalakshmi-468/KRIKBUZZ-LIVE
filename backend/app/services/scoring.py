"""Pure, testable cricket scoring calculations derived from stored deliveries.

Rules enforced:
- Wides and no-balls are illegal deliveries (`is_legal = False`) and do NOT
  advance legal ball count or overs.
- Byes and leg-byes are legal deliveries (`is_legal = True`) unless paired with
  a no-ball.
- Extras are always included in total team runs.
- Overs are formatted strictly as `<completed_overs>.<balls_in_current_over>`.
- Run rate uses exact legal balls: `runs / (legal_balls / 6.0)`.
- Over numbers are 1-indexed (over 1 = legal balls 1..6, over 2 = 7..12, etc.).
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Sequence

from app.models.entities import Ball, Match
from app.schemas.match import InningsScorecard

LEGAL_DELIVERY_TYPES = {"dot", "run", "four", "six", "wicket", "bye", "leg_bye"}
ILLEGAL_DELIVERY_TYPES = {"wide", "no_ball"}


@dataclass(frozen=True)
class DeliveryPosition:
    """Computed over/ball coordinate for the NEXT delivery in an innings."""

    over_number: int
    ball_number: int
    legal_balls_before: int


def format_overs(legal_balls: int) -> str:
    """Convert legal delivery count to cricket overs string (e.g. 7 -> '1.1')."""
    if legal_balls < 0:
        raise ValueError("legal_balls must be non-negative")
    completed = legal_balls // 6
    remainder = legal_balls % 6
    return f"{completed}.{remainder}"


def compute_run_rate(total_runs: int, legal_balls: int) -> float:
    """Compute exact run rate rounded to 2 decimal places."""
    if legal_balls <= 0:
        return 0.0
    return round(total_runs / (legal_balls / 6.0), 2)


def next_delivery_position(legal_balls_so_far: int, is_legal: bool) -> DeliveryPosition:
    """Return 1-indexed (over_number, ball_number) for the upcoming delivery."""
    if legal_balls_so_far < 0:
        raise ValueError("legal_balls_so_far must be non-negative")
    over_number = (legal_balls_so_far // 6) + 1
    in_over_before = legal_balls_so_far % 6
    ball_number = in_over_before + 1 if is_legal else max(in_over_before, 1)
    return DeliveryPosition(
        over_number=over_number,
        ball_number=ball_number,
        legal_balls_before=legal_balls_so_far,
    )


def classify_bucket(runs: int) -> str:
    """Map actual runs in an over into the required prediction bucket."""
    if runs <= 5:
        return "0-5"
    if runs <= 10:
        return "6-10"
    return "11+"


def score_prediction(predicted_bucket: str, actual_runs: int) -> tuple[int, str]:
    """Calculate prediction points (10 exact, 3 adjacent, 0 otherwise)."""
    actual_bucket = classify_bucket(actual_runs)
    order = ["0-5", "6-10", "11+"]
    p_idx = order.index(predicted_bucket)
    a_idx = order.index(actual_bucket)
    diff = abs(p_idx - a_idx)
    if diff == 0:
        return 10, actual_bucket
    if diff == 1:
        return 3, actual_bucket
    return 0, actual_bucket


def is_over_complete(balls_in_over: Iterable[Ball]) -> bool:
    """Return True once an over has 6 legal deliveries recorded."""
    legal_count = sum(1 for b in balls_in_over if b.is_legal)
    return legal_count >= 6


def compute_over_runs(balls_in_over: Iterable[Ball]) -> int:
    """Sum total runs (batter + extras) across all deliveries in an over."""
    return sum(int(b.total_runs) for b in balls_in_over)


def compute_innings_scorecard(
    innings: int,
    batting_team: str,
    bowling_team: str,
    balls: Sequence[Ball],
) -> InningsScorecard:
    """Compute a complete, exact scorecard from persisted Ball rows."""
    innings_balls = [b for b in balls if b.innings == innings]

    runs = 0
    wickets = 0
    legal_balls = 0
    extras = 0
    wides = 0
    no_balls = 0
    byes = 0
    leg_byes = 0
    fours = 0
    sixes = 0
    dots = 0
    last_seq = 0
    current_batter: str | None = None
    current_bowler: str | None = None

    for b in innings_balls:
        runs += b.total_runs
        extras += b.extras
        if b.is_legal:
            legal_balls += 1
        if b.wicket:
            wickets += 1
        if b.extra_type == "wide":
            wides += b.extras
        elif b.extra_type == "no_ball":
            no_balls += b.extras
        elif b.extra_type == "bye":
            byes += b.extras
        elif b.extra_type == "leg_bye":
            leg_byes += b.extras
        if b.runs_batter == 4 and b.delivery_type == "four":
            fours += 1
        elif b.runs_batter == 6 and b.delivery_type == "six":
            sixes += 1
        if b.is_legal and b.total_runs == 0 and not b.wicket:
            dots += 1
        if b.seq > last_seq:
            last_seq = b.seq
        current_batter = b.batter
        current_bowler = b.bowler

    completed_overs = legal_balls // 6
    # Next predictable over is the first over that has NOT started yet.
    started_overs = {b.over_number for b in innings_balls}
    next_over = (legal_balls // 6) + 1
    while next_over in started_overs:
        next_over += 1

    return InningsScorecard(
        innings=innings,
        batting_team=batting_team,
        bowling_team=bowling_team,
        runs=runs,
        wickets=wickets,
        legal_balls=legal_balls,
        overs=format_overs(legal_balls),
        run_rate=compute_run_rate(runs, legal_balls),
        extras=extras,
        wides=wides,
        no_balls=no_balls,
        byes=byes,
        leg_byes=leg_byes,
        fours=fours,
        sixes=sixes,
        dots=dots,
        completed_overs=completed_overs,
        next_predictable_over=next_over,
        current_batter=current_batter,
        current_bowler=current_bowler,
        last_seq=last_seq,
    )


def compute_all_innings_scorecards(match: Match, balls: Sequence[Ball]) -> list[InningsScorecard]:
    """Compute scorecards for innings 1 and (if started) innings 2."""
    # Determine which team batted first
    if match.current_innings == 1:
        inn1_bat, inn1_bowl = match.batting_team, match.bowling_team
        inn2_bat, inn2_bowl = match.bowling_team, match.batting_team
    else:
        inn1_bat, inn1_bowl = match.bowling_team, match.batting_team
        inn2_bat, inn2_bowl = match.batting_team, match.bowling_team

    scorecards = [compute_innings_scorecard(1, inn1_bat, inn1_bowl, balls)]
    has_inn2 = match.current_innings == 2 or any(b.innings == 2 for b in balls)
    if has_inn2:
        scorecards.append(compute_innings_scorecard(2, inn2_bat, inn2_bowl, balls))
    return scorecards


def group_balls_by_over(balls: Sequence[Ball], innings: int) -> dict[int, list[Ball]]:
    """Group an innings' deliveries by 1-indexed over_number in sequence order."""
    grouped: dict[int, list[Ball]] = defaultdict(list)
    for b in balls:
        if b.innings == innings:
            grouped[b.over_number].append(b)
    return dict(sorted(grouped.items()))


def compute_batter_stats(balls: Sequence[Ball], innings: int) -> list[dict]:
    """Aggregate batting stats strictly from stored balls."""
    stats: dict[str, dict] = {}
    for b in balls:
        if b.innings != innings:
            continue
        entry = stats.setdefault(
            b.batter,
            {
                "batter": b.batter,
                "runs": 0,
                "balls": 0,
                "fours": 0,
                "sixes": 0,
                "out": False,
                "dismissal": None,
            },
        )
        entry["runs"] += b.runs_batter
        if b.extra_type != "wide":
            entry["balls"] += 1
        if b.runs_batter == 4 and b.delivery_type == "four":
            entry["fours"] += 1
        elif b.runs_batter == 6 and b.delivery_type == "six":
            entry["sixes"] += 1
        if b.wicket and (b.dismissed_batter == b.batter or b.dismissed_batter is None):
            entry["out"] = True
            entry["dismissal"] = b.wicket_type or "out"

    result = []
    for entry in stats.values():
        sr = round((entry["runs"] / entry["balls"]) * 100, 1) if entry["balls"] > 0 else 0.0
        result.append({**entry, "strike_rate": sr})
    return result


def compute_bowler_stats(balls: Sequence[Ball], innings: int) -> list[dict]:
    """Aggregate bowling figures strictly from stored balls."""
    stats: dict[str, dict] = {}
    for b in balls:
        if b.innings != innings:
            continue
        entry = stats.setdefault(
            b.bowler,
            {
                "bowler": b.bowler,
                "legal_balls": 0,
                "runs_conceded": 0,
                "wickets": 0,
                "wides": 0,
                "no_balls": 0,
            },
        )
        if b.is_legal:
            entry["legal_balls"] += 1
        # Byes and leg-byes are not charged against the bowler
        if b.extra_type in ("bye", "leg_bye"):
            entry["runs_conceded"] += b.runs_batter
        else:
            entry["runs_conceded"] += b.total_runs
        if b.wicket and b.wicket_type != "run out":
            entry["wickets"] += 1
        if b.extra_type == "wide":
            entry["wides"] += b.extras
        elif b.extra_type == "no_ball":
            entry["no_balls"] += b.extras

    result = []
    for entry in stats.values():
        result.append(
            {
                **entry,
                "overs": format_overs(entry["legal_balls"]),
                "economy": compute_run_rate(entry["runs_conceded"], entry["legal_balls"]),
            }
        )
    return result
