import { BarChart3 } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import stadiumDuskImg from "../assets/images/stadium-dusk.jpg";
import { useLiveMatch } from "../contexts/LiveMatchContext";

const PIE_COLORS = ["#3a4a42", "#d4af63", "#c27d53", "#1a4d3a", "#e6c67c", "#9e3c3c"];

export function MatchDNAPage() {
  const { analytics } = useLiveMatch();

  const distData = analytics
    ? [
        { name: "Dots", value: analytics.scoring_distribution.dots },
        { name: "Singles", value: analytics.scoring_distribution.singles },
        { name: "2s/3s", value: analytics.scoring_distribution.doubles + analytics.scoring_distribution.triples },
        { name: "Fours", value: analytics.scoring_distribution.fours },
        { name: "Sixes", value: analytics.scoring_distribution.sixes },
        { name: "Wickets", value: analytics.scoring_distribution.wickets },
      ].filter((d) => d.value > 0)
    : [];

  return (
    <div>
      <section className="relative overflow-hidden border-b border-[#d4af63]/20 py-10">
        <img
          src={stadiumDuskImg}
          alt="Cricket stadium at dusk"
          className="absolute inset-0 h-full w-full object-cover opacity-25"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0d1411] via-[#0b1f18]/85 to-[#0a1410]/85" />
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
            <BarChart3 className="h-3.5 w-3.5" /> MatchDNA Analytics
          </p>
          <h1 className="mt-1 font-[var(--font-display)] text-4xl font-bold text-[#f5f0e6]">
            Data-Driven Cricket Intelligence
          </h1>
          <p className="mt-2 max-w-xl text-sm text-[#c9c2b2]">
            Every chart and percentage is computed directly on the backend from persisted
            ball records — zero fabricated values.
          </p>
        </div>
      </section>

      <div className="mx-auto max-w-7xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/90 p-5">
            <p className="text-xs uppercase tracking-wider text-[#948f82]">Boundary Runs</p>
            <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#d4af63]">
              {analytics?.boundary_runs ?? 0}
            </p>
            <p className="mt-1 text-xs text-[#948f82]">
              {analytics?.boundary_percentage.toFixed(1) ?? "0.0"}% of total runs
            </p>
          </div>
          <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/90 p-5">
            <p className="text-xs uppercase tracking-wider text-[#948f82]">Current Run Rate</p>
            <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#f5f0e6]">
              {analytics ? analytics.scoreboard.run_rate.toFixed(2) : "0.00"}
            </p>
            <p className="mt-1 text-xs text-[#948f82]">
              {analytics?.scoreboard.overs ?? "0.0"} overs bowled
            </p>
          </div>
          <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/90 p-5">
            <p className="text-xs uppercase tracking-wider text-[#948f82]">Fours / Sixes</p>
            <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#f5f0e6]">
              {analytics?.scoring_distribution.fours ?? 0}{" "}
              <span className="text-[#948f82]">/</span>{" "}
              {analytics?.scoring_distribution.sixes ?? 0}
            </p>
            <p className="mt-1 text-xs text-[#948f82]">Extras: {analytics?.scoreboard.extras ?? 0}</p>
          </div>
          <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/90 p-5">
            <p className="text-xs uppercase tracking-wider text-[#948f82]">Dot Balls</p>
            <p className="mt-2 font-[var(--font-mono)] text-3xl font-bold text-[#c27d53]">
              {analytics?.scoring_distribution.dots ?? 0}
            </p>
            <p className="mt-1 text-xs text-[#948f82]">
              {analytics?.wicket_timeline.length ?? 0} wicket(s) fallen
            </p>
          </div>
        </section>

        <section className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Runs Per Over
            </h2>
            <div className="mt-4 h-64">
              {(analytics?.runs_per_over.length ?? 0) > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics?.runs_per_over ?? []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(245,240,230,0.08)" />
                    <XAxis dataKey="over" stroke="#948f82" fontSize={11} />
                    <YAxis stroke="#948f82" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0d1411",
                        borderColor: "rgba(212,175,99,0.4)",
                        color: "#f5f0e6",
                      }}
                    />
                    <Bar dataKey="runs" fill="#d4af63" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-xs text-[#948f82]">
                  Waiting for delivery records…
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Match Momentum Index
            </h2>
            <p className="text-xs text-[#948f82]">Over runs minus wicket penalty (4 per wicket)</p>
            <div className="mt-3 h-60">
              {(analytics?.runs_per_over.length ?? 0) > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={analytics?.runs_per_over ?? []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(245,240,230,0.08)" />
                    <XAxis dataKey="over" stroke="#948f82" fontSize={11} />
                    <YAxis stroke="#948f82" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0d1411",
                        borderColor: "rgba(194,125,83,0.5)",
                        color: "#f5f0e6",
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="momentum_index"
                      stroke="#c27d53"
                      fill="rgba(194,125,83,0.28)"
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-xs text-[#948f82]">
                  Waiting for delivery records…
                </div>
              )}
            </div>
          </div>
        </section>

        <section className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Scoring Distribution
            </h2>
            <div className="mt-4 h-64">
              {distData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={distData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={52}
                      outerRadius={88}
                      paddingAngle={3}
                      label={({ name, value }) => `${name}: ${value}`}
                    >
                      {distData.map((_, i) => (
                        <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0d1411",
                        borderColor: "rgba(212,175,99,0.4)",
                        color: "#f5f0e6",
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-xs text-[#948f82]">
                  Waiting for delivery records…
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
            <h2 className="font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
              Partnerships
            </h2>
            <div className="mt-4 space-y-3">
              {(analytics?.partnerships ?? []).map((p) => {
                const maxRuns = Math.max(
                  1,
                  ...(analytics?.partnerships ?? []).map((x) => x.runs)
                );
                const widthPct = Math.round((p.runs / maxRuns) * 100);
                return (
                  <div key={p.wicket_number} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-[#f5f0e6]">
                        {p.label}: {p.batters.join(" & ")}
                      </span>
                      <span className="font-[var(--font-mono)] text-[#d4af63]">
                        {p.runs} runs ({p.balls} balls)
                      </span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-[#0d1411]">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-[#1a4d3a] to-[#d4af63]"
                        style={{ width: `${widthPct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
              {(analytics?.partnerships.length ?? 0) === 0 && (
                <p className="py-10 text-center text-xs text-[#948f82]">
                  No partnership data stored yet.
                </p>
              )}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
