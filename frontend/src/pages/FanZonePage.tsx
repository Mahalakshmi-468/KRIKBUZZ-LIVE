import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { MessageSquare, Send, ShieldAlert, Users } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useLiveMatch } from "../contexts/LiveMatchContext";
import { api, ApiError } from "../services/api";

export function FanZonePage() {
  const { user, token } = useAuth();
  const { matchId, chatMessages, engagement, wsState } = useLiveMatch();
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [feedback, setFeedback] = useState<{ kind: "err" | "warn"; text: string } | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages.length]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !text.trim()) return;
    setSending(true);
    setFeedback(null);
    try {
      await api.postChat(matchId, text.trim(), token);
      setText("");
    } catch (err) {
      if (err instanceof ApiError && err.status === 422) {
        setFeedback({ kind: "err", text: `Moderation blocked (422): ${err.message}` });
      } else if (err instanceof ApiError && err.status === 429) {
        setFeedback({ kind: "warn", text: err.message });
      } else {
        setFeedback({
          kind: "err",
          text: err instanceof Error ? err.message : "Failed to send message.",
        });
      }
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-10 sm:px-6 lg:px-8">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[#d4af63]/20 pb-5">
        <div>
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#d4af63]">
            <MessageSquare className="h-3.5 w-3.5" /> Fan Zone — Moderated Live Chat
          </p>
          <h1 className="mt-1 font-[var(--font-display)] text-4xl font-bold text-[#f5f0e6]">
            Match Community Stream
          </h1>
          <p className="mt-1 text-sm text-[#948f82]">
            Server-side rate limit: 5 messages per 10 seconds • AI moderation rejects abusive
            posts with HTTP 422.
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs text-[#c9c2b2]">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#d4af63]/25 bg-[#141c18] px-3 py-1">
            <Users className="h-3.5 w-3.5 text-[#d4af63]" />
            {engagement?.active_chat_users ?? 0} active
          </span>
          <span className="rounded-full border border-[#d4af63]/25 bg-[#141c18] px-3 py-1 font-[var(--font-mono)] text-[#d4af63]">
            {wsState}
          </span>
        </div>
      </header>

      <section className="flex h-[460px] flex-col rounded-2xl border border-[#d4af63]/20 bg-[#141c18]/90">
        <div className="flex-1 space-y-3 overflow-y-auto p-5" aria-live="polite">
          {chatMessages.map((msg) => {
            const mine = user?.id === msg.user_id;
            return (
              <div
                key={msg.id}
                className={`flex flex-col ${mine ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-[82%] rounded-xl border px-4 py-2.5 text-sm ${
                    mine
                      ? "border-[#d4af63]/45 bg-[#11382a] text-[#f5f0e6]"
                      : "border-[#f5f0e6]/10 bg-[#0d1411] text-[#f5f0e6]"
                  }`}
                >
                  <div className="mb-1 flex items-center gap-2 text-[11px]">
                    <span className="font-semibold text-[#d4af63]">{msg.user_name}</span>
                    <span className="text-[#948f82]">
                      {new Date(msg.created_at).toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit",
                      })}
                    </span>
                  </div>
                  <p className="break-words">{msg.text}</p>
                </div>
              </div>
            );
          })}

          {chatMessages.length === 0 && (
            <div className="flex h-full items-center justify-center text-sm text-[#948f82]">
              No messages yet. Start the match discussion below!
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <div className="border-t border-[#d4af63]/15 p-4">
          {feedback && (
            <p
              role="alert"
              className={`mb-3 flex items-center gap-2 rounded-md border px-3 py-2 text-xs ${
                feedback.kind === "err"
                  ? "border-red-400/40 bg-red-950/50 text-red-200"
                  : "border-[#c27d53]/50 bg-[#2d1d13]/70 text-[#f5c79e]"
              }`}
            >
              <ShieldAlert className="h-4 w-4 shrink-0" />
              <span>{feedback.text}</span>
            </p>
          )}

          {!user ? (
            <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-[#c9c2b2]">
              <span>Log in to post messages in Fan Zone.</span>
              <div className="flex gap-2">
                <Link
                  to="/login"
                  className="rounded-md border border-[#d4af63]/50 bg-[#11382a] px-3 py-1.5 font-semibold text-[#f5f0e6]"
                >
                  Log In
                </Link>
                <Link
                  to="/signup"
                  className="rounded-md border border-[#f5f0e6]/20 px-3 py-1.5 text-[#c9c2b2]"
                >
                  Sign Up
                </Link>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSend} className="flex gap-2.5">
              <label htmlFor="chat-input" className="sr-only">
                Send a message to Fan Zone
              </label>
              <input
                id="chat-input"
                type="text"
                maxLength={500}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Share your reaction to the match…"
                className="flex-1 rounded-lg border border-[#d4af63]/25 bg-[#0d1411] px-4 py-2.5 text-sm text-[#f5f0e6] placeholder:text-[#948f82]"
              />
              <button
                type="submit"
                disabled={sending || !text.trim()}
                className="inline-flex items-center gap-2 rounded-lg border border-[#d4af63]/60 bg-[#11382a] px-5 py-2.5 text-sm font-semibold text-[#f5f0e6] transition-colors hover:bg-[#1a4d3a] disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                Send
              </button>
            </form>
          )}
        </div>
      </section>
    </div>
  );
}
