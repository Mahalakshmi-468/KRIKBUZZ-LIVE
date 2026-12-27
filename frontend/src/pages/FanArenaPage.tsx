import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Award, CheckCircle2, Lock, Trophy } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useLiveMatch } from "../contexts/LiveMatchContext";
import { api } from "../services/api";
import type { PredictionBucket, PredictionRecord } from "../types/api";

const BUCKETS: { value: PredictionBucket; title: string; subtitle: string }[] = [
  { value: "0-5", title: "0–5 Runs", subtitle: "Tight bowling over" },
  { value: "6-10", title: "6–10 Runs", subtitle: "Balanced run flow" },
  { value: "11+", title: "11+ Runs", subtitle: "Big boundary over" },
];

export function FanArenaPage() {
  const { user, token } = useAuth();
  const { matchId, match, leaderboard, engagement, refreshLeaderboard, refreshEngagement } =
    useLiveMatch();

  const currentInnings = match?.current_innings ?? 1;
  const nextOver = match?.scoreboard.next_predictable_over ?? 1;

  const [selectedBucket, setSelectedBucket] = useState<PredictionBucket>("6-10");
  const [targetOver, setTargetOver] = useState<number>(nextOver);
  const [myPredictions, setMyPredictions] = useState<PredictionRecord[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ kind: "ok" | "err"; text: string } | null>(null);

  useEffect(() => {
    setTargetOver((prev) => (prev < nextOver ? nextOver : prev));
  }, [nextOver]);

  useEffect(() => {
    if (!token) {
      setMyPredictions([]);
      return;
    }
    api
      .getMyPredictions(matchId, token)
      .then(setMyPredictions)
      .catch(() => {});
  }, [matchId, token, leaderboard]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setSubmitting(true);
    setFeedback(null);
    try {
      await api.submitPrediction(
        matchId,
        { innings: currentInnings, over: targetOver, bucket: selectedBucket },
        token
      );
      setFeedback({
        kind: "ok",
        text: `Prediction locked for Innings ${currentInnings}, Over ${targetOver}: ${selectedBucket} runs.`,
      });
      const mine = await api.getMyPredictions(matchId, token);
      setMyPredictions(mine);
      await Promise.all([refreshLeaderboard(), refreshEngagement()]);
    } catch (err) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : "Could not submit prediction.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const myPoints = myPredictions.reduce((sum, p) => sum + (p.points ?? 0), 0);

  return (
    <div className="mx-auto max-w-7xl space-y-10 px-4 py-10 sm:px-6 lg:px-8">
      <header className="border-b border-[#d4af63]/20 pb-6">
        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
          <Trophy className="h-3.5 w-3.5" /> FanArena — Predictions & Leaderboard
        </p>
        <h1 className="mt-1 font-[var(--font-display)] text-4xl font-bold text-[#f5f0e6]">
          Predict the Next Over
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-[#c9c2b2]">
          One prediction per fan per over, locked automatically once the first ball is
          bowled. Exact bucket = <strong className="text-[#d4af63]">10 pts</strong>, adjacent
          bucket = <strong className="text-[#c27d53]">3 pts</strong>, incorrect = 0 pts.
        </p>
      </header>

      <div className="grid gap-8 lg:grid-cols-[1.05fr_0.95fr]">
        <section className="rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Submit Prediction
            </h2>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#d4af63]/30 bg-[#11382a] px-3 py-1 font-[var(--font-mono)] text-xs text-[#d4af63]">
              <Lock className="h-3 w-3" /> Next Open: Over {nextOver}
            </span>
          </div>

          {!user ? (
            <div className="mt-6 rounded-xl border border-[#d4af63]/20 bg-[#0d1411]/80 p-6 text-center">
              <p className="text-sm text-[#c9c2b2]">
                Sign in to submit predictions and climb the live FanArena leaderboard.
              </p>
              <div className="mt-4 flex justify-center gap-3">
                <Link
                  to="/login"
                  className="rounded-md border border-[#d4af63]/50 bg-[#11382a] px-4 py-2 text-xs font-semibold text-[#f5f0e6]"
                >
                  Log In
                </Link>
                <Link
                  to="/signup"
                  className="rounded-md border border-[#f5f0e6]/20 px-4 py-2 text-xs font-medium text-[#c9c2b2]"
                >
                  Sign Up
                </Link>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="mt-6 space-y-5">
              <div>
                <label
                  htmlFor="target-over"
                  className="block text-xs font-medium uppercase tracking-wider text-[#948f82]"
                >
                  Innings {currentInnings} — Target Over
                </label>
                <input
                  id="target-over"
                  type="number"
                  min={nextOver}
                  max={match?.format_overs ?? 20}
                  value={targetOver}
                  onChange={(e) => setTargetOver(Number(e.target.value))}
                  className="mt-2 w-32 rounded-md border border-[#d4af63]/30 bg-[#0d1411] px-3 py-2 font-[var(--font-mono)] text-sm text-[#f5f0e6]"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                {BUCKETS.map((b) => {
                  const active = selectedBucket === b.value;
                  return (
                    <button
                      key={b.value}
                      type="button"
                      onClick={() => setSelectedBucket(b.value)}
                      className={`rounded-xl border p-4 text-left transition-colors ${
                        active
                          ? "border-[#d4af63] bg-[#11382a] text-[#f5f0e6]"
                          : "border-[#f5f0e6]/15 bg-[#0d1411]/70 text-[#c9c2b2] hover:border-[#d4af63]/40"
                      }`}
                    >
                      <p className="font-[var(--font-mono)] text-lg font-bold text-[#d4af63]">
                        {b.title}
                      </p>
                      <p className="mt-1 text-xs text-[#948f82]">{b.subtitle}</p>
                    </button>
                  );
                })}
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-md border border-[#d4af63]/70 bg-[#11382a] py-2.5 text-sm font-semibold text-[#f5f0e6] transition-colors hover:bg-[#1a4d3a] disabled:opacity-50"
              >
                {submitting
                  ? "Submitting…"
                  : `Lock In "${selectedBucket}" for Over ${targetOver}`}
              </button>

              {feedback && (
                <p
                  role={feedback.kind === "err" ? "alert" : "status"}
                  className={`rounded-md border px-3 py-2 text-xs ${
                    feedback.kind === "ok"
                      ? "border-[#d4af63]/40 bg-[#11382a]/60 text-[#d4af63]"
                      : "border-red-400/40 bg-red-950/50 text-red-200"
                  }`}
                >
                  {feedback.text}
                </p>
              )}
            </form>
          )}

          {/* CrowdSense prediction breakdown */}
          <div className="mt-8 border-t border-[#d4af63]/15 pt-5">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[#948f82]">
              CrowdSense Distribution ({engagement?.total_predictions ?? 0} total)
            </p>
            <div className="mt-3 grid grid-cols-3 gap-3 text-center">
              {BUCKETS.map((b) => (
                <div key={b.value} className="rounded-lg bg-[#0d1411]/80 p-3">
                  <p className="font-[var(--font-mono)] text-xs text-[#948f82]">{b.value}</p>
                  <p className="mt-1 font-[var(--font-mono)] text-xl font-bold text-[#f5f0e6]">
                    {engagement?.prediction_distribution[b.value] ?? 0}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="space-y-6">
          <div className="rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Live Leaderboard
            </h2>
            <div className="mt-4 space-y-2.5">
              {leaderboard.map((entry) => (
                <div
                  key={entry.user_id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-[#d4af63]/15 bg-[#0d1411]/80 px-4 py-3"
                >
                  <div className="min-w-0">
                    <p className="flex items-center gap-2 text-sm font-semibold text-[#f5f0e6]">
                      <span className="font-[var(--font-mono)] text-[#d4af63]">
                        #{entry.rank}
                      </span>
                      <span className="truncate">{entry.name}</span>
                    </p>
                    <p className="mt-0.5 flex items-center gap-1.5 text-[11px] text-[#948f82]">
                      <Award className="h-3 w-3 text-[#c27d53]" />
                      {entry.badge} • {entry.exact_hits} exact / {entry.adjacent_hits} adj
                    </p>
                  </div>
                  <p className="shrink-0 font-[var(--font-mono)] text-lg font-bold text-[#d4af63]">
                    {entry.points} <span className="text-xs font-normal text-[#948f82]">pts</span>
                  </p>
                </div>
              ))}
              {leaderboard.length === 0 && (
                <p className="py-8 text-center text-sm text-[#948f82]">
                  No predictions submitted yet. Start predicting to appear here!
                </p>
              )}
            </div>
          </div>

          {user && (
            <div className="rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
              <div className="flex items-center justify-between">
                <h2 className="font-[var(--font-display)] text-xl font-bold text-[#f5f0e6]">
                  My Predictions
                </h2>
                <span className="font-[var(--font-mono)] text-sm font-semibold text-[#d4af63]">
                  {myPoints} pts
                </span>
              </div>
              <div className="mt-3 space-y-2">
                {myPredictions.map((p) => (
                  <div
                    key={p.id}
                    className="flex items-center justify-between rounded-lg bg-[#0d1411]/70 px-3 py-2 text-xs"
                  >
                    <span className="text-[#f5f0e6]">
                      Inn {p.innings} • Ov {p.over}:{" "}
                      <strong className="font-[var(--font-mono)] text-[#d4af63]">{p.bucket}</strong>
                    </span>
                    {p.settled ? (
                      <span className="inline-flex items-center gap-1 font-[var(--font-mono)] text-[#c9c2b2]">
                        <CheckCircle2 className="h-3.5 w-3.5 text-[#d4af63]" />
                        Actual {p.actual_runs} ({p.points} pts)
                      </span>
                    ) : (
                      <span className="text-[#c27d53]">Pending settlement</span>
                    )}
                  </div>
                ))}
                {myPredictions.length === 0 && (
                  <p className="py-4 text-center text-xs text-[#948f82]">
                    You haven&apos;t submitted any predictions yet.
                  </p>
                )}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
