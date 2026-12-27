import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  MessageSquare,
  Sparkles,
  Trophy,
  Users,
  Waves,
} from "lucide-react";
import {
  Bar,
  BarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import batsmanImg from "../assets/images/batsman-action.jpg";
import crowdImg from "../assets/images/stadium-crowd.jpg";
import batBallImg from "../assets/images/bat-ball-grass.jpg";
import { ScoreboardHero } from "../components/ScoreboardHero";
import { BallBadge } from "../components/BallBadge";
import { useLiveMatch } from "../contexts/LiveMatchContext";
import { api } from "../services/api";
import type { InningsSummary } from "../types/api";

export function HomePage() {
  const {
    matchId,
    match,
    balls,
    analytics,
    leaderboard,
    chatMessages,
    engagement,
    wsState,
    lastSeq,
    lastEventAt,
    error,
    forceReconnect,
  } = useLiveMatch();

  const [summary, setSummary] = useState<InningsSummary | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getSummary(matchId)
      .then((s) => {
        if (active) setSummary(s);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [matchId, match?.scoreboard.completed_overs, balls.length === 0]);

  const latestFeed = [...balls].reverse().slice(0, 6);
  const recentOversChart = analytics?.runs_per_over.slice(-8) ?? [];
  const nextOver = match?.scoreboard.next_predictable_over ?? 1;

  return (
    <div>
      <ScoreboardHero
        match={match}
        balls={balls}
        wsState={wsState}
        lastSeq={lastSeq}
        lastEventAt={lastEventAt}
        onReconnect={forceReconnect}
      />

      <div className="mx-auto max-w-7xl space-y-12 px-4 py-12 sm:px-6 lg:px-8">
        {error && (
          <div
            role="alert"
            className="rounded-lg border border-red-400/40 bg-red-950/50 px-4 py-3 text-sm text-red-200"
          >
            Backend connection issue: {error}
          </div>
        )}

        {/* CrowdSense live engagement strip */}
        <section
          aria-label="CrowdSense engagement metrics"
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/85 p-5">
            <p className="flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#948f82]">
              <Waves className="h-3.5 w-3.5 text-[#d4af63]" /> Deliveries Stored
            </p>
            <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#f5f0e6]">
              {balls.length}
            </p>
            <p className="mt-1 text-xs text-[#948f82]">Latest sequence #{lastSeq}</p>
          </div>

          <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/85 p-5">
            <p className="flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#948f82]">
              <Trophy className="h-3.5 w-3.5 text-[#c27d53]" /> Predictions
            </p>
            <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#f5f0e6]">
              {engagement?.total_predictions ?? 0}
            </p>
            <p className="mt-1 text-xs text-[#948f82]">
              {engagement?.participation_rate_pct ?? 0}% fan participation
            </p>
          </div>

          <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/85 p-5">
            <p className="flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#948f82]">
              <MessageSquare className="h-3.5 w-3.5 text-[#d4af63]" /> Fan Chat
            </p>
            <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#f5f0e6]">
              {engagement?.total_chat_messages ?? 0}
            </p>
            <p className="mt-1 text-xs text-[#948f82]">
              {engagement?.active_chat_users ?? 0} active fan(s)
            </p>
          </div>

          <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/85 p-5">
            <p className="flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#948f82]">
              <Users className="h-3.5 w-3.5 text-[#c27d53]" /> Boundary Rate
            </p>
            <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#d4af63]">
              {analytics ? `${analytics.boundary_percentage.toFixed(1)}%` : "0.0%"}
            </p>
            <p className="mt-1 text-xs text-[#948f82]">
              {analytics?.scoreboard.fours ?? 0} fours • {analytics?.scoreboard.sixes ?? 0} sixes
            </p>
          </div>
        </section>

        {/* Ball-by-ball + AI Insight */}
        <section className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr]">
          <div className="rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
            <div className="flex items-center justify-between gap-4 border-b border-[#d4af63]/15 pb-4">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#c27d53]">
                  BallPulse Feed
                </p>
                <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
                  Live Ball-by-Ball Commentary
                </h2>
              </div>
              <Link
                to="/ballpulse"
                className="inline-flex items-center gap-1.5 text-xs font-medium text-[#d4af63] hover:underline"
              >
                Full Timeline <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            <div className="mt-4 space-y-3">
              {latestFeed.length > 0 ? (
                latestFeed.map((ball) => (
                  <div
                    key={ball.seq}
                    className="flex items-start gap-3 rounded-lg border border-[#d4af63]/10 bg-[#0d1411]/70 p-3"
                  >
                    <BallBadge ball={ball} size="sm" />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2 text-xs text-[#948f82]">
                        <span className="font-[var(--font-mono)] text-[#d4af63]">
                          Ov {ball.over_number - 1}.{ball.ball_number} • #{ball.seq}
                        </span>
                        <span>
                          {ball.bowler} to {ball.batter}
                        </span>
                      </div>
                      <p className="mt-1 text-sm text-[#f5f0e6]">{ball.commentary}</p>
                    </div>
                  </div>
                ))
              ) : (
                <p className="py-8 text-center text-sm text-[#948f82]">
                  Waiting for the first simulated delivery to arrive…
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-col gap-6">
            <div className="relative overflow-hidden rounded-2xl border border-[#d4af63]/20 bg-[#141c18]">
              <img
                src={batsmanImg}
                alt="Cricket batsman playing a shot"
                className="h-44 w-full object-cover opacity-50"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-[#141c18] via-[#141c18]/75 to-transparent" />
              <div className="relative -mt-20 p-6">
                <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
                  <Sparkles className="h-3.5 w-3.5" /> AI-Generated Match Insight
                </p>
                <h2 className="mt-1 font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
                  CricketIQ Innings Pulse
                </h2>
                <ul className="mt-3 space-y-2 text-sm text-[#c9c2b2]">
                  {(summary?.highlights ?? []).slice(0, 3).map((line, i) => (
                    <li key={i} className="flex gap-2">
                      <span className="font-[var(--font-mono)] text-xs text-[#d4af63]">
                        0{i + 1}
                      </span>
                      <span>{line}</span>
                    </li>
                  ))}
                  {!summary && (
                    <li className="text-xs text-[#948f82]">Loading grounded AI summary…</li>
                  )}
                </ul>
                <Link
                  to="/cricketiq"
                  className="mt-4 inline-flex items-center gap-1.5 rounded-md border border-[#d4af63]/40 bg-[#11382a] px-4 py-2 text-xs font-semibold text-[#f5f0e6] transition-colors hover:bg-[#1a4d3a]"
                >
                  Ask CricketIQ <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>

            <div className="rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
              <div className="flex items-center justify-between gap-2">
                <h3 className="flex items-center gap-2 font-[var(--font-display)] text-xl font-bold text-[#f5f0e6]">
                  <BarChart3 className="h-4 w-4 text-[#c27d53]" /> MatchDNA Preview
                </h3>
                <Link to="/matchdna" className="text-xs text-[#d4af63] hover:underline">
                  Explore
                </Link>
              </div>
              <div className="mt-4 h-44 w-full">
                {recentOversChart.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={recentOversChart}>
                      <XAxis dataKey="over" stroke="#948f82" fontSize={11} />
                      <YAxis stroke="#948f82" fontSize={11} width={28} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0d1411",
                          borderColor: "rgba(212,175,99,0.4)",
                          borderRadius: "8px",
                          color: "#f5f0e6",
                        }}
                      />
                      <Bar dataKey="runs" fill="#d4af63" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex h-full items-center justify-center text-xs text-[#948f82]">
                    Over chart appears once deliveries are persisted.
                  </div>
                )}
              </div>
            </div>
          </div>
        </section>

        {/* FanArena & Fan Zone previews with editorial photography */}
        <section className="grid gap-6 md:grid-cols-3">
          <Link
            to="/fanarena"
            className="group relative overflow-hidden rounded-2xl border border-[#d4af63]/20 bg-[#141c18] p-6 transition-colors hover:border-[#d4af63]/50"
          >
            <img
              src={batBallImg}
              alt="Cricket bat and ball on turf"
              className="absolute inset-0 h-full w-full object-cover opacity-20 transition-transform duration-500 group-hover:scale-105"
            />
            <div className="relative">
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
                FanArena Prediction
              </p>
              <h3 className="mt-2 font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
                Predict Over {nextOver}
              </h3>
              <p className="mt-2 text-sm text-[#c9c2b2]">
                Choose 0-5, 6-10, or 11+ before the over begins. Exact match earns 10 points.
              </p>
              <span className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[#d4af63]">
                Enter Arena <ArrowRight className="h-3.5 w-3.5" />
              </span>
            </div>
          </Link>

          <div className="rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
            <div className="flex items-center justify-between">
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#c27d53]">
                Leaderboard
              </p>
              <Link to="/fanarena" className="text-xs text-[#d4af63] hover:underline">
                View all
              </Link>
            </div>
            <div className="mt-3 space-y-2.5">
              {leaderboard.slice(0, 4).map((entry) => (
                <div
                  key={entry.user_id}
                  className="flex items-center justify-between rounded-lg bg-[#0d1411]/80 px-3 py-2 text-xs"
                >
                  <span className="truncate text-[#f5f0e6]">
                    <span className="mr-2 font-[var(--font-mono)] text-[#d4af63]">
                      #{entry.rank}
                    </span>
                    {entry.name}
                  </span>
                  <span className="font-[var(--font-mono)] font-semibold text-[#d4af63]">
                    {entry.points} pts
                  </span>
                </div>
              ))}
              {leaderboard.length === 0 && (
                <p className="py-5 text-center text-xs text-[#948f82]">
                  No settled predictions yet. Be the first on the board!
                </p>
              )}
            </div>
          </div>

          <Link
            to="/fanzone"
            className="group relative overflow-hidden rounded-2xl border border-[#d4af63]/20 bg-[#141c18] p-6 transition-colors hover:border-[#d4af63]/50"
          >
            <img
              src={crowdImg}
              alt="Cricket fans celebrating in stadium stands"
              className="absolute inset-0 h-full w-full object-cover opacity-20 transition-transform duration-500 group-hover:scale-105"
            />
            <div className="relative">
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
                Fan Zone Chat
              </p>
              <h3 className="mt-2 font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
                Recent Discussions
              </h3>
              <div className="mt-3 space-y-2">
                {chatMessages.slice(-2).map((m) => (
                  <p key={m.id} className="truncate rounded bg-[#0d1411]/80 px-2.5 py-1.5 text-xs text-[#c9c2b2]">
                    <span className="font-semibold text-[#f5f0e6]">{m.user_name}:</span>{" "}
                    {m.text}
                  </p>
                ))}
                {chatMessages.length === 0 && (
                  <p className="text-xs text-[#c9c2b2]">
                    Moderated real-time fan chat with rate limiting. Join the conversation!
                  </p>
                )}
              </div>
              <span className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[#d4af63]">
                Open Chat <ArrowRight className="h-3.5 w-3.5" />
              </span>
            </div>
          </Link>
        </section>
      </div>
    </div>
  );
}
