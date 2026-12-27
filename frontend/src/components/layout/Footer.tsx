export function Footer() {
  return (
    <footer className="border-t border-[#d4af63]/15 bg-[#0a100d]">
      <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-8 text-xs text-[#948f82] sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
        <div>
          <span className="font-medium text-[#f5f0e6]">Krikbuzz Live</span>{" "}
          <span className="mx-2 text-[#d4af63]/40">|</span>
          AI-Powered Real-Time Cricket Match Centre
        </div>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <span>India AI Open Round 2</span>
          <span className="text-[#d4af63]/40">•</span>
          <span>Phase 1 Foundation Shell</span>
        </div>
      </div>
    </footer>
  );
}
