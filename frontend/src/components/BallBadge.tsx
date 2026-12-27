import type { Ball } from "../types/api";

export function formatBallLabel(ball: Ball): string {
  if (ball.wicket) return "W";
  if (ball.extra_type === "wide") return `${ball.total_runs}WD`;
  if (ball.extra_type === "no_ball") return `${ball.total_runs}NB`;
  if (ball.extra_type === "bye") return `${ball.extras}B`;
  if (ball.extra_type === "leg_bye") return `${ball.extras}LB`;
  if (ball.total_runs === 0) return "•";
  return String(ball.total_runs);
}

export function getBallStyle(ball: Ball): string {
  if (ball.wicket) {
    return "border-red-400/70 bg-red-900/70 text-red-100";
  }
  if (ball.delivery_type === "six") {
    return "border-[#d4af63] bg-[#d4af63] text-[#0b1612] font-bold";
  }
  if (ball.delivery_type === "four") {
    return "border-[#c27d53] bg-[#c27d53]/85 text-[#f5f0e6] font-bold";
  }
  if (ball.extra_type) {
    return "border-[#d4af63]/50 bg-[#1a4d3a]/80 text-[#d4af63]";
  }
  if (ball.total_runs === 0) {
    return "border-[#f5f0e6]/15 bg-[#1b2520] text-[#948f82]";
  }
  return "border-[#d4af63]/25 bg-[#11382a] text-[#f5f0e6]";
}

interface BallBadgeProps {
  ball: Ball;
  size?: "sm" | "md";
}

export function BallBadge({ ball, size = "md" }: BallBadgeProps) {
  const sizeClass =
    size === "sm"
      ? "h-7 min-w-7 px-1.5 text-[11px]"
      : "h-9 min-w-9 px-2 text-xs";

  return (
    <span
      title={`Over ${ball.over_number - 1}.${ball.ball_number} — ${ball.commentary ?? ball.delivery_type}`}
      aria-label={`Over ${ball.over_number - 1}.${ball.ball_number}: ${formatBallLabel(ball)}`}
      className={`inline-flex items-center justify-center rounded-full border font-[var(--font-mono)] font-semibold transition-transform ${sizeClass} ${getBallStyle(ball)}`}
    >
      {formatBallLabel(ball)}
    </span>
  );
}
