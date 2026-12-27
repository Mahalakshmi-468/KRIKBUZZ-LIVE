import { useState } from "react";
import { Play, RotateCcw, Shield } from "lucide-react";
import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ScoreboardHero } from "../components/ScoreboardHero";
import { BallBadge } from "../components/BallBadge";
import { useAuth } from "../contexts/AuthContext";
import { useLiveMatch } from "../contexts/LiveMatchContext";
import { api } from "../services/api";

export function LiveMatchPage() {
  const { user, token } = useAuth();
  const {
    matchId,
    match,
    balls,
    analytics,
    wsState,
    lastSeq,
    lastEventAt,
    forceReconnect,
    refreshAll,
  } = useLiveMatch();
  const [adminBusy, setAdminBusy] = useState(false);
  const [adminMsg, setAdminMsg] = useState<string | null>(null);

  const handleSimulate = async (count: number, reset = false) => {
    if (!token) return;
    setAdminBusy(true);
    setAdminMsg(null);
    try {
      const res = await api.simulate(matchId, { count, reset }, token);
      if (reset) {
        setAdminMsg("Demo match reset cleanly.");
        await refreshAll();
      } else {
        setAdminMsg(`Simulated ${res.generated_count} ball(s) (latest seq #${res.latest_seq}).`);
      }
    } catch (err) {
      setAdminMsg(err instanceof Error ? err.message : "Simulation command failed.");
    } finally {
      setAdminBusy(false);
    }
  };

  return (
    <div>
      <ScoreboardHero
        match={match}
        balls={balls}
        wsState={wsState}
        lastSeq={lastSeq}
        lastEventAt={lastEventAt}
        onReconnect={forceReconnect}
        compact
      />

      <div className="mx-auto max-w-7xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
        {user?.role === "admin" && (
          <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#c27d53]/45 bg-[#221811]/70 p-4">
            <div className="flex items-center gap-2.5">
              <Shield className="h-4 w-4 text-[#c27d53]" />
              <div className="text-xs">
                <p className="font-semibold text-[#f5f0e6]">Admin Match Controls</p>
                <p className="text-[#c9c2b2]">Backend enforces admin role on POST /api/matches/demo/simulate</p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={adminBusy}
                onClick={() => void handleSimulate(1)}
                className="inline-flex items-center gap-1.5 rounded-md border border-[#d4af63]/50 bg-[#11382a] px-3 py-1.5 text-xs font-medium text-[#f5f0e6] hover:bg-[#1a4d3a] disabled:opacity-50"
              >
                <Play className="h-3 w-3" /> +1 Ball
              </button>
              <button
                type="button"
                disabled={adminBusy}
                onClick={() => void handleSimulate(6)}
                className="inline-flex items-center gap-1.5 rounded-md border border-[#d4af63]/50 bg-[#11382a] px-3 py-1.5 text-xs font-medium text-[#f5f0e6] hover:bg-[#1a4d3a] disabled:opacity-50"
              >
                <Play className="h-3 w-3" /> +6 Balls
              </button>
              <button
                type="button"
                disabled={adminBusy}
                onClick={() => void handleSimulate(1, true)}
                className="inline-flex items-center gap-1.5 rounded-md border border-red-400/40 bg-red-950/60 px-3 py-1.5 text-xs font-medium text-red-200 hover:bg-red-900/60 disabled:opacity-50"
              >
                <RotateCcw className="h-3 w-3" /> Reset Demo
              </button>
            </div>
            {adminMsg && (
              <p className="w-full text-xs text-[#d4af63]" role="status">
                {adminMsg}
              </p>
            )}
          </section>
        )}

        {/* Batting & Bowling scorecards */}
        <section className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-5">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Batting Scorecard
            </h2>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#d4af63]/15 uppercase tracking-wider text-[#948f82]">
                  <tr>
                    <th className="py-2 pr-3">Batter</th>
                    <th className="py-2 px-2 text-right">R</th>
                    <th className="py-2 px-2 text-right">B</th>
                    <th className="py-2 px-2 text-right">4s</th>
                    <th className="py-2 px-2 text-right">6s</th>
                    <th className="py-2 pl-2 text-right">SR</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#f5f0e6]/5">
                  {(analytics?.batting ?? []).map((b) => (
                    <tr key={b.batter}>
                      <td className="py-2.5 pr-3 font-medium text-[#f5f0e6]">
                        {b.batter}
                        <span className="ml-2 text-[10px] text-[#948f82]">
                          {b.out ? b.dismissal : "not out"}
                        </span>
                      </td>
                      <td className="py-2.5 px-2 text-right font-[var(--font-mono)] font-bold text-[#d4af63]">
                        {b.runs}
                      </td>
                      <td className="py-2.5 px-2 text-right font-[var(--font-mono)] text-[#c9c2b2]">
                        {b.balls}
                      </td>
                      <td className="py-2.5 px-2 text-right font-[var(--font-mono)] text-[#c9c2b2]">
                        {b.fours}
                      </td>
                      <td className="py-2.5 px-2 text-right font-[var(--font-mono)] text-[#c9c2b2]">
                        {b.sixes}
                      </td>
                      <td className="py-2.5 pl-2 text-right font-[var(--font-mono)] text-[#948f82]">
                        {b.strike_rate.toFixed(1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {(analytics?.batting.length ?? 0) === 0 && (
                <p className="py-6 text-center text-xs text-[#948f82]">No batting data yet.</p>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-5">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Bowling Figures
            </h2>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#d4af63]/15 uppercase tracking-wider text-[#948f82]">
                  <tr>
                    <th className="py-2 pr-3">Bowler</th>
                    <th className="py-2 px-2 text-right">Ov</th>
                    <th className="py-2 px-2 text-right">R</th>
                    <th className="py-2 px-2 text-right">W</th>
                    <th className="py-2 pl-2 text-right">Econ</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#f5f0e6]/5">
                  {(analytics?.bowling ?? []).map((bw) => (
                    <tr key={bw.bowler}>
                      <td className="py-2.5 pr-3 font-medium text-[#f5f0e6]">{bw.bowler}</td>
                      <td className="py-2.5 px-2 text-right font-[var(--font-mono)] text-[#c9c2b2]">
                        {bw.overs}
                      </td>
                      <td className="py-2.5 px-2 text-right font-[var(--font-mono)] text-[#c9c2b2]">
                        {bw.runs_conceded}
                      </td>
                      <td className="py-2.5 px-2 text-right font-[var(--font-mono)] font-bold text-[#d4af63]">
                        {bw.wickets}
                      </td>
                      <td className="py-2.5 pl-2 text-right font-[var(--font-mono)] text-[#948f82]">
                        {bw.economy.toFixed(2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {(analytics?.bowling.length ?? 0) === 0 && (
                <p className="py-6 text-center text-xs text-[#948f82]">No bowling data yet.</p>
              )}
            </div>
          </div>
        </section>

        {/* Run Rate Progression + Wicket Timeline */}
        <section className="grid gap-6 lg:grid-cols-[1.3fr_0.7fr]">
          <div className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-5">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Run Rate Progression
            </h2>
            <div className="mt-4 h-64 w-full">
              {(analytics?.runs_per_over.length ?? 0) > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={analytics?.runs_per_over ?? []}>
                    <XAxis dataKey="over" stroke="#948f82" fontSize={11} />
                    <YAxis stroke="#948f82" fontSize={11} width={34} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0d1411",
                        borderColor: "rgba(212,175,99,0.4)",
                        color: "#f5f0e6",
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="run_rate"
                      stroke="#d4af63"
                      strokeWidth={2.5}
                      dot={{ r: 3, fill: "#d4af63" }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-xs text-[#948f82]">
                  Waiting for overs data…
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-5">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Wicket Timeline
            </h2>
            <div className="mt-4 space-y-2.5">
              {(analytics?.wicket_timeline ?? []).map((w) => (
                <div
                  key={w.seq}
                  className="flex items-center justify-between rounded-lg border border-red-400/20 bg-red-950/30 px-3 py-2 text-xs"
                >
                  <div>
                    <p className="font-semibold text-[#f5f0e6]">
                      W{w.wicket_number}: {w.batter}
                    </p>
                    <p className="text-[#948f82]">
                      {w.wicket_type} • {w.bowler}
                    </p>
                  </div>
                  <div className="text-right font-[var(--font-mono)]">
                    <p className="text-red-200">{w.team_score}/{w.wicket_number}</p>
                    <p className="text-[#948f82]">Ov {w.over}</p>
                  </div>
                </div>
              ))}
              {(analytics?.wicket_timeline.length ?? 0) === 0 && (
                <p className="py-8 text-center text-xs text-[#948f82]">
                  No wickets fallen yet in this innings.
                </p>
              )}
            </div>
          </div>
        </section>

        {/* Latest commentary stream */}
        <section className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-5">
          <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
            Extras & Delivery Stream
          </h2>
          {match?.scoreboard && (
            <p className="mt-1 text-xs text-[#948f82]">
              Extras: {match.scoreboard.extras} (Wides {match.scoreboard.wides}, No-balls{" "}
              {match.scoreboard.no_balls}, Byes {match.scoreboard.byes}, Leg-byes{" "}
              {match.scoreboard.leg_byes}) • Dots: {match.scoreboard.dots}
            </p>
          )}
          <div className="mt-4 space-y-2.5">
            {[...balls]
              .reverse()
              .slice(0, 15)
              .map((b) => (
                <div
                  key={b.seq}
                  className="flex items-center gap-3 rounded-lg bg-[#0d1411]/70 px-3 py-2.5"
                >
                  <BallBadge ball={b} size="sm" />
                  <span className="w-14 shrink-0 font-[var(--font-mono)] text-xs text-[#d4af63]">
                    {b.over_number - 1}.{b.ball_number}
                  </span>
                  <span className="flex-1 text-sm text-[#f5f0e6]">{b.commentary}</span>
                </div>
              ))}
          </div>
        </section>
      </div>
    </div>
  );
}
