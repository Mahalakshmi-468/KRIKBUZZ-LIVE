"""MatchDNA analytics service — every metric computed strictly from stored balls."""

from typing import Any, Sequence

from app.models.entities import Ball, Match
from app.services.scoring import (
    compute_all_innings_scorecards,
    compute_batter_stats,
    compute_bowler_stats,
    compute_run_rate,
    group_balls_by_over,
)


def compute_match_analytics(match: Match, balls: Sequence[Ball], innings: int | None = None) -> dict[str, Any]:
    """Build complete MatchDNA analytics payload from persisted delivery rows."""
    target_innings = innings if innings in (1, 2) else match.current_innings
    innings_balls = [b for b in balls if b.innings == target_innings]
    overs_map = group_balls_by_over(balls, target_innings)

    scorecards = compute_all_innings_scorecards(match, balls)
    active_scorecard = next(
        (sc for sc in scorecards if sc.innings == target_innings),
        scorecards[0],
    )

    runs_per_over: list[dict[str, Any]] = []
    wicket_timeline: list[dict[str, Any]] = []
    partnerships: list[dict[str, Any]] = []

    cumulative_runs = 0
    cumulative_legal_balls = 0
    previous_runs = 0

    for over_num, over_balls in overs_map.items():
        over_runs = sum(b.total_runs for b in over_balls)
        over_wickets = sum(1 for b in over_balls if b.wicket)
        over_fours = sum(1 for b in over_balls if b.delivery_type == "four")
        over_sixes = sum(1 for b in over_balls if b.delivery_type == "six")
        over_extras = sum(b.extras for b in over_balls)
        over_legal = sum(1 for b in over_balls if b.is_legal)
        cumulative_runs += over_runs
        cumulative_legal_balls += over_legal
        crr = compute_run_rate(cumulative_runs, cumulative_legal_balls)
        momentum_delta = over_runs - previous_runs
        previous_runs = over_runs

        runs_per_over.append(
            {
                "over": over_num,
                "runs": over_runs,
                "wickets": over_wickets,
                "fours": over_fours,
                "sixes": over_sixes,
                "extras": over_extras,
                "cumulative_runs": cumulative_runs,
                "run_rate": crr,
                "momentum_index": over_runs - (over_wickets * 4),
                "momentum_delta": momentum_delta,
                "legal_balls": over_legal,
            }
        )

    # Wicket timeline & partnerships computed sequentially
    current_partnership_runs = 0
    current_partnership_balls = 0
    wicket_number = 0
    running_runs = 0
    running_batters: set[str] = set()

    for b in innings_balls:
        running_runs += b.total_runs
        current_partnership_runs += b.total_runs
        if b.is_legal:
            current_partnership_balls += 1
        running_batters.add(b.batter)

        if b.wicket:
            wicket_number += 1
            wicket_timeline.append(
                {
                    "wicket_number": wicket_number,
                    "seq": b.seq,
                    "over": f"{b.over_number - 1}.{b.ball_number}",
                    "over_number": b.over_number,
                    "batter": b.dismissed_batter or b.batter,
                    "bowler": b.bowler,
                    "wicket_type": b.wicket_type or "out",
                    "team_score": running_runs,
                }
            )
            partnerships.append(
                {
                    "wicket_number": wicket_number,
                    "label": f"Wkt {wicket_number}",
                    "runs": current_partnership_runs,
                    "balls": current_partnership_balls,
                    "batters": sorted(running_batters),
                }
            )
            current_partnership_runs = 0
            current_partnership_balls = 0
            running_batters = set()

    if current_partnership_runs > 0 or current_partnership_balls > 0:
        partnerships.append(
            {
                "wicket_number": wicket_number + 1,
                "label": "Current",
                "runs": current_partnership_runs,
                "balls": current_partnership_balls,
                "batters": sorted(running_batters),
            }
        )

    # Scoring distribution counts
    scoring_distribution = {
        "dots": sum(1 for b in innings_balls if b.is_legal and b.total_runs == 0 and not b.wicket),
        "singles": sum(1 for b in innings_balls if b.runs_batter == 1 and b.extra_type is None),
        "doubles": sum(1 for b in innings_balls if b.runs_batter == 2 and b.extra_type is None),
        "triples": sum(1 for b in innings_balls if b.runs_batter == 3 and b.extra_type is None),
        "fours": sum(1 for b in innings_balls if b.delivery_type == "four"),
        "sixes": sum(1 for b in innings_balls if b.delivery_type == "six"),
        "wickets": sum(1 for b in innings_balls if b.wicket),
        "extras": sum(1 for b in innings_balls if b.extra_type is not None),
    }

    boundary_runs = (scoring_distribution["fours"] * 4) + (scoring_distribution["sixes"] * 6)
    boundary_pct = round((boundary_runs / running_runs) * 100, 1) if running_runs > 0 else 0.0

    return {
        "match_id": match.id,
        "innings": target_innings,
        "scoreboard": active_scorecard.model_dump(),
        "runs_per_over": runs_per_over,
        "wicket_timeline": wicket_timeline,
        "partnerships": partnerships,
        "scoring_distribution": scoring_distribution,
        "boundary_runs": boundary_runs,
        "boundary_percentage": boundary_pct,
        "batting": compute_batter_stats(balls, target_innings),
        "bowling": compute_bowler_stats(balls, target_innings),
    }
