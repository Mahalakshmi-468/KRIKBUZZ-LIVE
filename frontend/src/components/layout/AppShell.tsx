import { useState } from "react";
import { NavLink, Link } from "react-router-dom";
import { LogOut, Menu, Radio, User, X } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { useLiveMatch } from "../../contexts/LiveMatchContext";
import { WsStatusPill } from "../WsStatusPill";

const NAV_LINKS = [
  { to: "/", label: "Match Centre" },
  { to: "/live", label: "Live Board" },
  { to: "/ballpulse", label: "BallPulse" },
  { to: "/matchdna", label: "MatchDNA" },
  { to: "/fanarena", label: "FanArena" },
  { to: "/fanzone", label: "Fan Zone" },
  { to: "/cricketiq", label: "CricketIQ" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const { wsState, lastSeq, forceReconnect } = useLiveMatch();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-50 border-b border-[#d4af63]/15 bg-[#0a1410]/92 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6 lg:px-8">
          <Link
            to="/"
            className="flex shrink-0 items-center gap-2.5 focus-visible:rounded-md"
            aria-label="Krikbuzz Live home"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-full border border-[#d4af63]/50 bg-[#11382a] text-[#d4af63]">
              <Radio className="h-4 w-4" aria-hidden="true" />
            </span>
            <div className="leading-tight">
              <span className="block font-[var(--font-display)] text-xl font-bold tracking-wide text-[#f5f0e6]">
                Krikbuzz <span className="text-[#d4af63]">Live</span>
              </span>
              <span className="block text-[9px] font-medium uppercase tracking-[0.22em] text-[#948f82]">
                Cricket Intelligence
              </span>
            </div>
          </Link>

          <nav aria-label="Primary navigation" className="hidden items-center gap-1 lg:flex">
            {NAV_LINKS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-[#11382a] text-[#d4af63]"
                      : "text-[#c9c2b2] hover:bg-[#141c18] hover:text-[#f5f0e6]"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            <WsStatusPill state={wsState} lastSeq={lastSeq} onReconnect={forceReconnect} />
            {user ? (
              <div className="flex items-center gap-2">
                <Link
                  to="/profile"
                  className="inline-flex items-center gap-2 rounded-full border border-[#d4af63]/30 bg-[#141c18] px-3 py-1.5 text-xs font-medium text-[#f5f0e6] transition-colors hover:border-[#d4af63]/60"
                >
                  <User className="h-3.5 w-3.5 text-[#d4af63]" />
                  <span>{user.name}</span>
                  {user.role === "admin" && (
                    <span className="rounded bg-[#c27d53]/25 px-1.5 py-0.5 text-[10px] uppercase text-[#e6b38a]">
                      Admin
                    </span>
                  )}
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  aria-label="Log out"
                  title="Log out"
                  className="rounded-full border border-[#f5f0e6]/15 p-1.5 text-[#948f82] transition-colors hover:border-red-400/50 hover:text-red-200"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  to="/login"
                  className="rounded-md px-3 py-1.5 text-xs font-medium text-[#c9c2b2] transition-colors hover:text-[#f5f0e6]"
                >
                  Log In
                </Link>
                <Link
                  to="/signup"
                  className="rounded-md border border-[#d4af63]/60 bg-[#11382a] px-3.5 py-1.5 text-xs font-semibold text-[#f5f0e6] transition-colors hover:bg-[#1a4d3a]"
                >
                  Sign Up
                </Link>
              </div>
            )}
          </div>

          <button
            type="button"
            className="inline-flex items-center justify-center rounded-md border border-[#d4af63]/25 p-2 text-[#f5f0e6] lg:hidden"
            onClick={() => setMobileOpen((o) => !o)}
            aria-expanded={mobileOpen}
            aria-controls="mobile-nav-drawer"
            aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {mobileOpen && (
          <div
            id="mobile-nav-drawer"
            className="border-t border-[#d4af63]/15 bg-[#0d1411] px-4 py-4 lg:hidden"
          >
            <nav aria-label="Mobile navigation" className="grid grid-cols-2 gap-2">
              {NAV_LINKS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `rounded-md px-3 py-2 text-sm font-medium ${
                      isActive
                        ? "bg-[#11382a] text-[#d4af63]"
                        : "text-[#c9c2b2] hover:bg-[#141c18]"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#d4af63]/10 pt-4">
              <WsStatusPill state={wsState} lastSeq={lastSeq} onReconnect={forceReconnect} />
              {user ? (
                <div className="flex items-center gap-2">
                  <Link
                    to="/profile"
                    onClick={() => setMobileOpen(false)}
                    className="rounded-md border border-[#d4af63]/30 px-3 py-1.5 text-xs text-[#f5f0e6]"
                  >
                    {user.name}
                  </Link>
                  <button
                    type="button"
                    onClick={() => {
                      logout();
                      setMobileOpen(false);
                    }}
                    className="rounded-md border border-red-400/30 px-3 py-1.5 text-xs text-red-200"
                  >
                    Log Out
                  </button>
                </div>
              ) : (
                <div className="flex items-center gap-2">
                  <Link
                    to="/login"
                    onClick={() => setMobileOpen(false)}
                    className="rounded-md border border-[#f5f0e6]/20 px-3 py-1.5 text-xs text-[#f5f0e6]"
                  >
                    Log In
                  </Link>
                  <Link
                    to="/signup"
                    onClick={() => setMobileOpen(false)}
                    className="rounded-md bg-[#11382a] px-3 py-1.5 text-xs font-semibold text-[#d4af63]"
                  >
                    Sign Up
                  </Link>
                </div>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-[#d4af63]/15 bg-[#080d0b]">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-7 text-xs text-[#948f82] sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <div>
            <span className="font-semibold text-[#f5f0e6]">Krikbuzz Live</span>
            <span className="mx-2 text-[#d4af63]/40">|</span>
            <span>AI-Powered Real-Time Cricket Match Centre</span>
          </div>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span>Demo Match ID: <code className="text-[#d4af63]">demo</code> (Simulated)</span>
            <span className="text-[#d4af63]/40">•</span>
            <span>India AI Open Round 2</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
