import { useState } from "react";
import { Menu, X, Radio } from "lucide-react";
import type { ServiceCheckState } from "../../types/api";
import { StatusBadge } from "../StatusBadge";

interface NavbarProps {
  apiState: ServiceCheckState;
}

const NAV_ITEMS = [
  { label: "Live Centre", href: "#overview" },
  { label: "BallPulse", href: "#modules" },
  { label: "MatchDNA", href: "#modules" },
  { label: "FanArena", href: "#modules" },
  { label: "CricketIQ", href: "#modules" },
];

export function Navbar({ apiState }: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const badgeLabel =
    apiState === "online"
      ? "API Online"
      : apiState === "checking"
        ? "Checking API"
        : "API Unreachable";

  return (
    <header className="sticky top-0 z-50 border-b border-[#d4af63]/15 bg-[#0b1612]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <a
          href="#overview"
          className="flex items-center gap-3 focus-visible:rounded-md"
          aria-label="Krikbuzz Live home"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-full border border-[#d4af63]/45 bg-[#11382a] text-[#d4af63]">
            <Radio className="h-4 w-4" aria-hidden="true" />
          </span>
          <div className="leading-tight">
            <span className="block font-[var(--font-display)] text-xl font-bold tracking-wide text-[#f5f0e6]">
              Krikbuzz <span className="text-[#d4af63]">Live</span>
            </span>
            <span className="block text-[10px] font-medium uppercase tracking-[0.22em] text-[#948f82]">
              Match Intelligence
            </span>
          </div>
        </a>

        <nav aria-label="Primary navigation" className="hidden items-center gap-7 md:flex">
          {NAV_ITEMS.map((item) => (
            <a
              key={item.label}
              href={item.href}
              className="text-sm font-medium text-[#c9c2b2] transition-colors hover:text-[#d4af63]"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <StatusBadge state={apiState} label={badgeLabel} />
        </div>

        <button
          type="button"
          className="inline-flex items-center justify-center rounded-md border border-[#d4af63]/25 p-2 text-[#f5f0e6] transition-colors hover:bg-[#11382a] md:hidden"
          onClick={() => setMobileOpen((open) => !open)}
          aria-expanded={mobileOpen}
          aria-controls="mobile-nav"
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div
          id="mobile-nav"
          className="border-t border-[#d4af63]/15 bg-[#0d1411] px-4 py-4 md:hidden"
        >
          <nav aria-label="Mobile navigation" className="flex flex-col gap-3">
            {NAV_ITEMS.map((item) => (
              <a
                key={item.label}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-md px-3 py-2 text-sm font-medium text-[#c9c2b2] transition-colors hover:bg-[#141c18] hover:text-[#d4af63]"
              >
                {item.label}
              </a>
            ))}
          </nav>
          <div className="mt-4 border-t border-[#d4af63]/10 pt-4">
            <StatusBadge state={apiState} label={badgeLabel} />
          </div>
        </div>
      )}
    </header>
  );
}
