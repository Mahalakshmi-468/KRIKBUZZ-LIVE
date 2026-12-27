import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { LogOut, Shield, Trophy, User } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useLiveMatch } from "../contexts/LiveMatchContext";
import { api } from "../services/api";
import type { PredictionRecord } from "../types/api";

export function ProfilePage() {
  const { user, token, logout } = useAuth();
  const { matchId, leaderboard } = useLiveMatch();
  const navigate = useNavigate();
  const [predictions, setPredictions] = useState<PredictionRecord[]>([]);

  useEffect(() => {
    if (!token) return;
    api
      .getMyPredictions(matchId, token)
      .then(setPredictions)
      .catch(() => {});
  }, [matchId, token, leaderboard]);

  if (!user) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-20 text-center">
        <h1 className="font-[var(--font-display)] text-3xl font-bold text-[#f5f0e6]">
          Sign In Required
        </h1>
        <p className="mt-2 text-sm text-[#948f82]">
          Log in to view your Krikbuzz Live profile, role, and prediction record.
        </p>
        <Link
          to="/login"
          className="mt-6 inline-block rounded-md border border-[#d4af63]/60 bg-[#11382a] px-6 py-2.5 text-sm font-semibold text-[#f5f0e6]"
        >
          Go to Login
        </Link>
      </div>
    );
  }

  const myRow = leaderboard.find((e) => e.user_id === user.id);

  return (
    <div className="mx-auto max-w-4xl space-y-8 px-4 py-12 sm:px-6 lg:px-8">
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#d4af63]/25 bg-[#141c18]/90 p-6">
        <div className="flex items-center gap-4">
          <span className="flex h-14 w-14 items-center justify-center rounded-full border border-[#d4af63]/50 bg-[#11382a] text-[#d4af63]">
            <User className="h-7 w-7" />
          </span>
          <div>
            <h1 className="font-[var(--font-display)] text-3xl font-bold text-[#f5f0e6]">
              {user.name}
            </h1>
            <p className="text-sm text-[#948f82]">{user.email}</p>
            <span className="mt-2 inline-flex items-center gap-1 rounded-full border border-[#d4af63]/35 bg-[#11382a] px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-[#d4af63]">
              <Shield className="h-3 w-3" /> Role: {user.role}
            </span>
          </div>
        </div>

        <button
          type="button"
          onClick={() => {
            logout();
            navigate("/");
          }}
          className="inline-flex items-center gap-2 rounded-lg border border-red-400/40 bg-red-950/50 px-4 py-2 text-xs font-semibold text-red-200 hover:bg-red-900/50"
        >
          <LogOut className="h-3.5 w-3.5" /> Log Out
        </button>
      </section>

      <section className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/85 p-5">
          <p className="text-xs uppercase tracking-wider text-[#948f82]">Leaderboard Rank</p>
          <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#d4af63]">
            {myRow ? `#${myRow.rank}` : "—"}
          </p>
        </div>
        <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/85 p-5">
          <p className="text-xs uppercase tracking-wider text-[#948f82]">Total Points</p>
          <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#f5f0e6]">
            {myRow?.points ?? 0}
          </p>
        </div>
        <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/85 p-5">
          <p className="text-xs uppercase tracking-wider text-[#948f82]">Predictions Made</p>
          <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#f5f0e6]">
            {predictions.length}
          </p>
        </div>
      </section>

      <section className="rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
        <h2 className="flex items-center gap-2 font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
          <Trophy className="h-5 w-5 text-[#d4af63]" /> Prediction History
        </h2>
        <div className="mt-4 space-y-2">
          {predictions.map((p) => (
            <div
              key={p.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-[#0d1411]/80 px-4 py-2.5 text-xs"
            >
              <span className="text-[#f5f0e6]">
                Innings {p.innings}, Over {p.over} — predicted{" "}
                <strong className="font-[var(--font-mono)] text-[#d4af63]">{p.bucket}</strong>
              </span>
              <span className="font-[var(--font-mono)] text-[#c9c2b2]">
                {p.settled
                  ? `Actual: ${p.actual_runs} (${p.actual_bucket}) • ${p.points} pts`
                  : "Pending"}
              </span>
            </div>
          ))}
          {predictions.length === 0 && (
            <p className="py-6 text-center text-xs text-[#948f82]">
              No predictions submitted yet.{" "}
              <Link to="/fanarena" className="text-[#d4af63] hover:underline">
                Visit FanArena
              </Link>
            </p>
          )}
        </div>
      </section>
    </div>
  );
}
