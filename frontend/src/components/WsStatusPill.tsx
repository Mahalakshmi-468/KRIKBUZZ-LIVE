import { RefreshCw, Wifi, WifiOff } from "lucide-react";
import type { WsConnectionState } from "../types/api";

interface WsStatusPillProps {
  state: WsConnectionState;
  lastSeq: number;
  onReconnect?: () => void;
}

const LABELS: Record<WsConnectionState, string> = {
  live: "LIVE WS",
  connecting: "CONNECTING",
  reconnecting: "RECONNECTING",
  offline: "OFFLINE",
};

const STYLES: Record<WsConnectionState, string> = {
  live: "border-[#d4af63]/45 bg-[#11382a]/85 text-[#f5f0e6]",
  connecting: "border-[#c27d53]/40 bg-[#1b2520] text-[#c9c2b2]",
  reconnecting: "border-[#c27d53]/70 bg-[#2d1f16] text-[#f5c79e]",
  offline: "border-red-400/50 bg-red-950/70 text-red-200",
};

export function WsStatusPill({ state, lastSeq, onReconnect }: WsStatusPillProps) {
  const Icon = state === "offline" ? WifiOff : state === "reconnecting" ? RefreshCw : Wifi;

  return (
    <div className="inline-flex items-center gap-2">
      <span
        role="status"
        aria-live="polite"
        className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-[11px] font-medium tracking-wider ${STYLES[state]}`}
      >
        <Icon
          className={`h-3 w-3 ${state === "live" ? "text-[#d4af63]" : ""} ${state === "reconnecting" ? "animate-spin" : ""}`}
          aria-hidden="true"
        />
        <span>{LABELS[state]}</span>
        <span className="text-[#948f82]">|</span>
        <span className="font-[var(--font-mono)] text-[#d4af63]">#{lastSeq}</span>
      </span>
      {onReconnect && state !== "connecting" && (
        <button
          type="button"
          onClick={onReconnect}
          title="Test WebSocket reconnect and sequence replay"
          className="rounded-full border border-[#d4af63]/25 bg-[#141c18] p-1.5 text-[#c9c2b2] transition-colors hover:border-[#d4af63]/60 hover:text-[#d4af63]"
          aria-label="Reconnect WebSocket stream"
        >
          <RefreshCw className="h-3 w-3" />
        </button>
      )}
    </div>
  );
}
