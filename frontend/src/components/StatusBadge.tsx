import type { ServiceCheckState } from "../types/api";

interface StatusBadgeProps {
  state: ServiceCheckState;
  label: string;
}

const STATE_STYLES: Record<ServiceCheckState, string> = {
  online: "border-[#d4af63]/40 bg-[#11382a]/80 text-[#f5f0e6]",
  checking: "border-[#c27d53]/40 bg-[#1b2520] text-[#c9c2b2]",
  error: "border-red-400/40 bg-red-950/60 text-red-200",
};

const DOT_STYLES: Record<ServiceCheckState, string> = {
  online: "bg-[#d4af63]",
  checking: "bg-[#c27d53] animate-pulse",
  error: "bg-red-400",
};

export function StatusBadge({ state, label }: StatusBadgeProps) {
  return (
    <span
      role="status"
      aria-live="polite"
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium tracking-wide ${STATE_STYLES[state]}`}
    >
      <span className={`h-2 w-2 rounded-full ${DOT_STYLES[state]}`} aria-hidden="true" />
      {label}
    </span>
  );
}
