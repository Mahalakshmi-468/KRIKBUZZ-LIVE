import { useMemo, useState } from "react";
import { Waves } from "lucide-react";
import pitchFieldImg from "../assets/images/pitch-field.jpg";
import { BallBadge } from "../components/BallBadge";
import { WsStatusPill } from "../components/WsStatusPill";
import { useLiveMatch } from "../contexts/LiveMatchContext";

type FilterKey = "all" | "boundaries" | "wickets" | "extras" | "dots";

const FILTERS: { key: FilterKey; label: string }[] = [
  { key: "all", label: "All Deliveries" },
  { key: "boundaries", label: "Boundaries" },
  { key: "wickets", label: "Wickets" },
  { key: "extras", label: "Extras" },
  { key: "dots", label: "Dots" },
];

export function BallPulsePage() {
  const { balls, wsState, lastSeq, forceReconnect } = useLiveMatch();
  const [filter, setFilter] = useState<FilterKey>("all");

  const filtered = useMemo(() => {
    const ordered = [...balls].reverse();
    switch (filter) {
      case "boundaries":
        return ordered.filter((b) => b.delivery_type === "four" || b.delivery_type === "six");
      case "wickets":
        return ordered.filter((b) => b.wicket);
      case "extras":
        return ordered.filter((b) => Boolean(b.extra_type));
      case "dots":
        return ordered.filter((b) => b.is_legal && b.total_runs === 0 && !b.wicket);
      default:
        return ordered;
    }
  }, [balls, filter]);

  return (
    <div>
      <section className="relative overflow-hidden border-b border-[#d4af63]/20 py-10">
        <img
          src={pitchFieldImg}
          alt="Green cricket pitch and field"
          className="absolute inset-0 h-full w-full object-cover opacity-25"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0d1411] via-[#0b1f18]/85 to-[#0a1410]/85" />
        <div className="relative mx-auto flex max-w-7xl flex-wrap items-end justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div>
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
              <Waves className="h-3.5 w-3.5" /> BallPulse Delivery Intelligence
            </p>
            <h1 className="mt-1 font-[var(--font-display)] text-4xl font-bold text-[#f5f0e6]">
              Every Delivery, Sequenced Live
            </h1>
            <p className="mt-2 max-w-xl text-sm text-[#c9c2b2]">
              Real-time persisted deliveries with strictly increasing sequence IDs, legal
              vs illegal tags, and grounded commentary.
            </p>
          </div>
          <WsStatusPill state={wsState} lastSeq={lastSeq} onReconnect={forceReconnect} />
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap gap-2" role="tablist" aria-label="Filter deliveries">
            {FILTERS.map((f) => (
              <button
                key={f.key}
                type="button"
                role="tab"
                aria-selected={filter === f.key}
                onClick={() => setFilter(f.key)}
                className={`rounded-full border px-4 py-1.5 text-xs font-medium transition-colors ${
                  filter === f.key
                    ? "border-[#d4af63] bg-[#11382a] text-[#d4af63]"
                    : "border-[#f5f0e6]/15 bg-[#141c18] text-[#c9c2b2] hover:border-[#d4af63]/40"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
          <p className="font-[var(--font-mono)] text-xs text-[#948f82]">
            Showing {filtered.length} of {balls.length} deliveries
          </p>
        </div>

        <div className="mt-8 relative space-y-4 border-l border-[#d4af63]/20 pl-6">
          {filtered.map((ball) => (
            <article
              key={ball.seq}
              className="relative rounded-xl border border-[#d4af63]/15 bg-[#141c18]/85 p-4 transition-colors hover:border-[#d4af63]/35"
            >
              <span
                className="absolute -left-[31px] top-6 h-2.5 w-2.5 rounded-full border border-[#d4af63] bg-[#0d1411]"
                aria-hidden="true"
              />
              <div className="flex flex-wrap items-start gap-4">
                <BallBadge ball={ball} />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div className="flex flex-wrap items-center gap-2 font-[var(--font-mono)]">
                      <span className="font-semibold text-[#d4af63]">
                        Innings {ball.innings} • Ov {ball.over_number - 1}.{ball.ball_number}
                      </span>
                      <span className="text-[#948f82]">seq #{ball.seq}</span>
                      {!ball.is_legal && (
                        <span className="rounded bg-[#c27d53]/25 px-2 py-0.5 text-[10px] uppercase text-[#f5c79e]">
                          Illegal ({ball.extra_type})
                        </span>
                      )}
                      {ball.wicket && (
                        <span className="rounded bg-red-900/70 px-2 py-0.5 text-[10px] uppercase text-red-200">
                          Wicket
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-[#948f82]">
                      {ball.commentary_source === "gemini" ? "AI Gemini" : "Live Fallback"}
                    </span>
                  </div>
                  <p className="mt-2 text-sm text-[#f5f0e6]">{ball.commentary}</p>
                  <p className="mt-1.5 text-xs text-[#948f82]">
                    {ball.bowler} → {ball.batter} • Batter runs: {ball.runs_batter} • Extras:{" "}
                    {ball.extras} • Total: {ball.total_runs}
                  </p>
                </div>
              </div>
            </article>
          ))}

          {filtered.length === 0 && (
            <div className="rounded-xl border border-[#d4af63]/15 bg-[#141c18]/70 p-10 text-center text-sm text-[#948f82]">
              No deliveries match the selected filter yet.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
