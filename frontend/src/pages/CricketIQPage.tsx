import { useEffect, useState } from "react";
import { RefreshCw, Send, ShieldCheck, ShieldX, Sparkles } from "lucide-react";
import { useLiveMatch } from "../contexts/LiveMatchContext";
import { api } from "../services/api";
import type { InningsSummary } from "../types/api";

interface QAEntry {
  id: number;
  question: string;
  answer: string;
  source: string | null;
  grounded: boolean;
}

const SUGGESTED_QUESTIONS = [
  "What is the current score?",
  "How many wickets have fallen?",
  "What is the current run rate?",
  "How many boundaries have been hit?",
  "How many runs were scored in the previous over?",
  "What happened in the last five deliveries?",
  "What is the weather forecast tomorrow?",
];

export function CricketIQPage() {
  const { matchId, match } = useLiveMatch();
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [history, setHistory] = useState<QAEntry[]>([]);
  const [summary, setSummary] = useState<InningsSummary | null>(null);
  const [loadingSummary, setLoadingSummary] = useState(false);

  const loadSummary = async () => {
    setLoadingSummary(true);
    try {
      const s = await api.getSummary(matchId);
      setSummary(s);
    } catch {
      // Keep prior state
    } finally {
      setLoadingSummary(false);
    }
  };

  useEffect(() => {
    void loadSummary();
  }, [matchId, match?.scoreboard.completed_overs]);

  const submitQuestion = async (qText: string) => {
    const trimmed = qText.trim();
    if (!trimmed) return;
    setAsking(true);
    setQuestion("");
    try {
      const res = await api.askMatch(matchId, trimmed);
      setHistory((prev) => [
        {
          id: Date.now(),
          question: trimmed,
          answer: res.answer,
          source: res.source,
          grounded: res.grounded,
        },
        ...prev,
      ]);
    } catch (err) {
      setHistory((prev) => [
        {
          id: Date.now(),
          question: trimmed,
          answer: err instanceof Error ? err.message : "Failed to query CricketIQ.",
          source: "error",
          grounded: false,
        },
        ...prev,
      ]);
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <header className="border-b border-[#d4af63]/20 pb-6">
        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
          <Sparkles className="h-3.5 w-3.5" /> CricketIQ — Grounded Match Intelligence
        </p>
        <h1 className="mt-1 font-[var(--font-display)] text-4xl font-bold text-[#f5f0e6]">
          Ask the Match
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-[#c9c2b2]">
          Every answer is retrieved strictly from stored PostgreSQL match deliveries.
          Questions outside the stored data are explicitly refused rather than hallucinated.
        </p>
      </header>

      <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr]">
        <section className="space-y-5 rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void submitQuestion(question);
            }}
            className="flex gap-2.5"
          >
            <label htmlFor="cricketiq-input" className="sr-only">
              Ask a factual question about the match
            </label>
            <input
              id="cricketiq-input"
              type="text"
              maxLength={400}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about score, wickets, run rate, boundaries, last 5 balls…"
              className="flex-1 rounded-lg border border-[#d4af63]/30 bg-[#0d1411] px-4 py-2.5 text-sm text-[#f5f0e6] placeholder:text-[#948f82]"
            />
            <button
              type="submit"
              disabled={asking || !question.trim()}
              className="inline-flex items-center gap-2 rounded-lg border border-[#d4af63]/60 bg-[#11382a] px-5 py-2.5 text-sm font-semibold text-[#f5f0e6] hover:bg-[#1a4d3a] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              {asking ? "Checking…" : "Ask"}
            </button>
          </form>

          <div className="flex flex-wrap gap-2">
            {SUGGESTED_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                disabled={asking}
                onClick={() => void submitQuestion(q)}
                className="rounded-full border border-[#d4af63]/25 bg-[#0d1411] px-3 py-1.5 text-xs text-[#c9c2b2] transition-colors hover:border-[#d4af63]/60 hover:text-[#f5f0e6]"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="space-y-4 pt-2">
            {history.map((item) => (
              <article
                key={item.id}
                className="rounded-xl border border-[#d4af63]/15 bg-[#0d1411]/85 p-4"
              >
                <p className="text-xs font-medium text-[#d4af63]">Q: {item.question}</p>
                <p className="mt-2 text-sm leading-relaxed text-[#f5f0e6]">{item.answer}</p>
                <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-[#948f82]">
                  {item.grounded ? (
                    <span className="inline-flex items-center gap-1 rounded bg-[#11382a] px-2 py-0.5 text-[#d4af63]">
                      <ShieldCheck className="h-3 w-3" /> Grounded in DB
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded bg-[#2d1d13] px-2 py-0.5 text-[#f5c79e]">
                      <ShieldX className="h-3 w-3" /> Refused / Unsupported
                    </span>
                  )}
                  <span>Source: {item.source ?? "unknown"}</span>
                </div>
              </article>
            ))}

            {history.length === 0 && (
              <p className="py-10 text-center text-sm text-[#948f82]">
                Select a suggested prompt above or ask your own factual match question.
              </p>
            )}
          </div>
        </section>

        <section className="rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90 p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#c27d53]">
                AI-Generated Summary
              </p>
              <h2 className="mt-1 font-[var(--font-display)] text-2xl font-bold text-[#f5f0e6]">
                Innings {summary?.innings ?? match?.current_innings ?? 1} Brief
              </h2>
            </div>
            <button
              type="button"
              onClick={() => void loadSummary()}
              disabled={loadingSummary}
              className="rounded-md border border-[#d4af63]/30 p-2 text-[#c9c2b2] hover:text-[#d4af63]"
              aria-label="Refresh AI innings summary"
            >
              <RefreshCw className={`h-4 w-4 ${loadingSummary ? "animate-spin" : ""}`} />
            </button>
          </div>

          {summary ? (
            <div className="mt-5 space-y-5 text-sm">
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#d4af63]">
                  Three Key Highlights
                </h3>
                <ul className="mt-2 space-y-2 text-[#f5f0e6]">
                  {summary.highlights.map((h, i) => (
                    <li key={i} className="flex gap-2 rounded-lg bg-[#0d1411]/75 p-3 text-xs leading-relaxed">
                      <span className="font-[var(--font-mono)] font-bold text-[#d4af63]">
                        0{i + 1}
                      </span>
                      <span>{h}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#c27d53]">
                  Scoring Pattern
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-[#c9c2b2]">
                  {summary.scoring_pattern}
                </p>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#c27d53]">
                  Wickets
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-[#c9c2b2]">
                  {summary.wicket_summary}
                </p>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#c27d53]">
                  Momentum
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-[#c9c2b2]">
                  {summary.momentum_summary}
                </p>
              </div>

              <p className="border-t border-[#d4af63]/10 pt-3 text-[11px] text-[#948f82]">
                Generated through seq #{summary.through_seq} • Provider: {summary.source} (AI-generated insight)
              </p>
            </div>
          ) : (
            <p className="py-10 text-center text-xs text-[#948f82]">Loading summary…</p>
          )}
        </section>
      </div>
    </div>
  );
}
