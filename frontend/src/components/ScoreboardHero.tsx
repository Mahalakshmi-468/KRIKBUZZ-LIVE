import { motion } from "framer-motion";
import { MapPin, Sparkles } from "lucide-react";
import stadiumNightImg from "../assets/images/stadium-night.jpg";
import type { Ball, MatchSummary, WsConnectionState } from "../types/api";
import { BallBadge } from "./BallBadge";
import { WsStatusPill } from "./WsStatusPill";

interface ScoreboardHeroProps {
  match: MatchSummary | null;
  balls: Ball[];
  wsState: WsConnectionState;
  lastSeq: number;
  lastEventAt: string | null;
  onReconnect: () => void;
  compact?: boolean;
}

export function ScoreboardHero({
  match,
  balls,
  wsState,
  lastSeq,
  lastEventAt,
  onReconnect,
  compact = false,
}: ScoreboardHeroProps) {
  const sc = match?.scoreboard;
  const recentBalls = balls.slice(-8);
  const latestBall = balls[balls.length - 1];

  return (
    <section
      aria-label="Live match scoreboard"
      className="relative overflow-hidden border-b border-[#d4af63]/20"
    >
      <img
        src={stadiumNightImg}
        alt="Floodlit cricket stadium at night"
        className="absolute inset-0 h-full w-full object-cover object-center opacity-40"
      />
      <div
        className="absolute inset-0 bg-gradient-to-t from-[#0d1411] via-[#0b1f18]/85 to-[#0a1410]/80"
        aria-hidden="true"
      />

      <div
        className={`relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 ${
          compact ? "py-8" : "py-12 lg:py-16"
        }`}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            {match?.is_demo && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#c27d53]/60 bg-[#2d1d13]/80 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] text-[#f5c79e]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#c27d53]" />
                Demo Match — Simulated
              </span>
            )}
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#d4af63]/30 bg-[#11382a]/80 px-3 py-1 text-[11px] font-medium uppercase tracking-[0.16em] text-[#d4af63]">
              Innings {match?.current_innings ?? 1} • {match?.status ?? "loading"}
            </span>
          </div>

          <WsStatusPill state={wsState} lastSeq={lastSeq} onReconnect={onReconnect} />
        </div>

        <div className="mt-6 grid gap-8 lg:grid-cols-[1.25fr_0.75fr] lg:items-end">
          <div>
            <p className="flex items-center gap-2 text-xs font-medium text-[#c9c2b2]">
              <MapPin className="h-3.5 w-3.5 text-[#c27d53]" aria-hidden="true" />
              {match?.venue ?? "Connecting to Krikbuzz Live Arena..."}
            </p>
            <h1
              className={`mt-2 font-[var(--font-display)] font-bold leading-tight text-[#f5f0e6] ${
                compact ? "text-3xl sm:text-4xl" : "text-4xl sm:text-5xl lg:text-6xl"
              }`}
            >
              {match ? (
                <>
                  {match.team_home}{" "}
                  <span className="text-[#d4af63]/70">vs</span>{" "}
                  {match.team_away}
                </>
              ) : (
                "Loading Live Match…"
              )}
            </h1>

            {latestBall?.commentary && (
              <motion.p
                key={latestBall.seq}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className="mt-5 inline-flex max-w-2xl items-start gap-2.5 rounded-lg border border-[#d4af63]/20 bg-[#0d1411]/80 px-4 py-3 text-sm text-[#f5f0e6]"
              >
                <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-[#d4af63]" aria-hidden="true" />
                <span>
                  {latestBall.commentary}{" "}
                  <span className="ml-1 text-[10px] uppercase tracking-wider text-[#948f82]">
                    ({latestBall.commentary_source === "gemini" ? "AI Gemini" : "Live Feed"})
                  </span>
                </span>
              </motion.p>
            )}
          </div>

          <div className="rounded-xl border border-[#d4af63]/25 bg-[#0d1411]/88 p-6 shadow-2xl shadow-black/40 backdrop-blur-sm">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[#d4af63]">
                  {sc?.batting_team ?? "—"} Batting
                </p>
                <motion.p
                  key={`${sc?.runs}-${sc?.wickets}`}
                  initial={{ scale: 1.03 }}
                  animate={{ scale: 1 }}
                  className="mt-1 font-[var(--font-mono)] text-5xl font-bold tracking-tight text-[#f5f0e6]"
                >
                  {sc ? `${sc.runs}/${sc.wickets}` : "0/0"}
                </motion.p>
                <p className="mt-1 text-xs text-[#948f82]">
                  {match?.target_score
                    ? `Target ${match.target_score} • Need ${Math.max(0, match.target_score - (sc?.runs ?? 0))} runs`
                    : `vs ${sc?.bowling_team ?? "—"}`}
                </p>
              </div>
              <div className="text-right">
                <p className="text-[11px] uppercase tracking-wider text-[#948f82]">Overs</p>
                <p className="font-[var(--font-mono)] text-2xl font-semibold text-[#f5f0e6]">
                  {sc?.overs ?? "0.0"}
                </p>
                <p className="mt-2 text-[11px] uppercase tracking-wider text-[#948f82]">
                  Run Rate
                </p>
                <p className="font-[var(--font-mono)] text-lg font-semibold text-[#d4af63]">
                  {sc ? sc.run_rate.toFixed(2) : "0.00"}
                </p>
              </div>
            </div>

            {sc && (sc.current_batter || sc.current_bowler) && (
              <div className="mt-4 grid grid-cols-2 gap-3 border-t border-[#d4af63]/15 pt-4 text-xs">
                <div>
                  <span className="block text-[#948f82]">Batter</span>
                  <span className="font-medium text-[#f5f0e6]">{sc.current_batter ?? "—"}</span>
                </div>
                <div className="text-right">
                  <span className="block text-[#948f82]">Bowler</span>
                  <span className="font-medium text-[#f5f0e6]">{sc.current_bowler ?? "—"}</span>
                </div>
              </div>
            )}

            <div className="mt-4 border-t border-[#d4af63]/15 pt-4">
              <div className="flex items-center justify-between text-[11px] text-[#948f82]">
                <span>Recent Balls</span>
                <span>{lastEventAt ? `Updated ${lastEventAt}` : "Awaiting delivery"}</span>
              </div>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {recentBalls.length > 0 ? (
                  recentBalls.map((b) => <BallBadge key={b.seq} ball={b} size="sm" />)
                ) : (
                  <span className="text-xs text-[#948f82]">No deliveries persisted yet.</span>
                )}
              </div>
            </div>

            {match?.result_text && (
              <p className="mt-4 rounded-md border border-[#d4af63]/40 bg-[#11382a] px-3 py-2 text-center text-xs font-semibold text-[#d4af63]">
                {match.result_text}
              </p>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
