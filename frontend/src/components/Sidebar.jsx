import { Link, NavLink, useLocation } from "react-router-dom";

const NAV_LINKS = [
  { to: "/", label: "AI Legal Chat", badge: "RAG" },
  { to: "/traffic", label: "Traffic Laws", badge: "14" },
  { to: "/laws", label: "Indian Laws", badge: "20" },
  { to: "/about", label: "About & Sources", badge: null },
];

export function SidebarToggleIcon({ className = "h-4 w-4" }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <rect x="3" y="4" width="18" height="16" rx="2.5" />
      <path d="M9 4v16" />
    </svg>
  );
}

export default function Sidebar({
  user,
  onLogout,
  recentHistory,
  onNewChat,
  onSelectHistory,
  sidebarOpen,
  onToggleSidebar,
  mobileOpen,
  onCloseMobile,
}) {
  const location = useLocation();
  const isChatRoute = location.pathname === "/" || location.pathname === "/chat";

  return (
    <>
      {mobileOpen && (
        <div
          onClick={onCloseMobile}
          className="fixed inset-0 z-40 bg-black/75 backdrop-blur-sm lg:hidden"
        />
      )}

      <aside
        aria-hidden={!sidebarOpen && !mobileOpen ? undefined : false}
        className={`fixed inset-y-0 left-0 z-50 flex flex-col overflow-hidden bg-gradient-to-b from-[#0b1736] via-[#070c18] to-[#020306] backdrop-blur-xl transition-all duration-200 ease-out lg:static ${
          mobileOpen ? "w-72 translate-x-0 border-r border-white/[0.08]" : "w-72 -translate-x-full"
        } ${
          sidebarOpen
            ? "lg:w-72 lg:translate-x-0 lg:border-r lg:border-white/[0.08] lg:opacity-100"
            : "lg:w-0 lg:translate-x-0 lg:border-r-0 lg:opacity-0 lg:pointer-events-none"
        }`}
      >
        <div className="flex h-full w-72 flex-col">
          {/* Brand Header + Antigravity-style Fold Toggle */}
          <div className="flex items-center justify-between border-b border-white/[0.07] px-4 py-4">
            <Link to="/" onClick={onCloseMobile} className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-gold-400 via-rosegold-400 to-gold-600 text-sm font-extrabold text-obsidian-950 shadow-glow">
                LZ
              </div>
              <div>
                <span className="font-display text-base font-bold tracking-tight text-slate-100">
                  Low<span className="text-gold-400">ZAI</span>
                </span>
                <p className="text-xs text-slate-400">Indian Legal Intelligence</p>
              </div>
            </Link>

            <button
              type="button"
              onClick={onToggleSidebar}
              title="Fold sidebar (Ctrl+B)"
              aria-label="Fold sidebar"
              className="hidden rounded-lg border border-white/[0.08] bg-obsidian-850 p-1.5 text-slate-300 transition hover:border-gold-400/40 hover:text-gold-300 lg:inline-flex"
            >
              <SidebarToggleIcon />
            </button>

            <button
              type="button"
              onClick={onCloseMobile}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-obsidian-800 hover:text-slate-100 lg:hidden"
              aria-label="Close menu"
            >
              ✕
            </button>
          </div>

          {/* New Chat CTA */}
          <div className="p-3.5">
            <Link
              to="/"
              onClick={() => {
                onNewChat();
                onCloseMobile();
              }}
              className="flex w-full items-center justify-between rounded-xl border border-gold-500/30 bg-midnight-900/75 px-3.5 py-2.5 text-sm font-semibold text-gold-200 transition hover:border-gold-400/60 hover:bg-midnight-900"
            >
              <span className="flex items-center gap-2">
                <span className="text-lg leading-none text-rosegold-300">+</span>
                New Chat
              </span>
              <span className="rounded-md bg-gold-500/15 px-2 py-0.5 text-[11px] font-medium text-gold-300">
                AI
              </span>
            </Link>
          </div>

          {/* Navigation Links */}
          <nav className="space-y-1 px-3">
            <p className="px-2.5 pb-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Workspace
            </p>
            {NAV_LINKS.map((item) => {
              const active =
                item.to === "/"
                  ? isChatRoute
                  : location.pathname.startsWith(item.to);
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={onCloseMobile}
                  className={`flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                    active
                      ? "border border-gold-500/25 bg-midnight-900/80 text-gold-200"
                      : "text-slate-300 hover:bg-obsidian-850 hover:text-slate-100"
                  }`}
                >
                  <span>{item.label}</span>
                  {item.badge && (
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        active
                          ? "bg-gold-500/20 text-gold-300"
                          : "bg-obsidian-800 text-slate-400"
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </NavLink>
              );
            })}
          </nav>

          {/* Recent Questions / History */}
          <div className="mt-5 flex-1 overflow-y-auto px-3">
            <p className="px-2.5 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Recent Queries
            </p>
            {recentHistory.length === 0 ? (
              <div className="rounded-xl border border-dashed border-white/[0.08] bg-obsidian-950/40 p-3.5 text-xs leading-relaxed text-slate-400">
                Your recent legal questions will appear here.
              </div>
            ) : (
              <ul className="space-y-1.5 pb-4">
                {recentHistory.map((item, idx) => (
                  <li key={item.id || idx}>
                    <button
                      type="button"
                      onClick={() => {
                        onSelectHistory(item);
                        onCloseMobile();
                      }}
                      className="group w-full rounded-xl border border-transparent bg-obsidian-850/50 px-3 py-2.5 text-left transition hover:border-white/[0.09] hover:bg-midnight-900/60"
                    >
                      <p className="line-clamp-1 text-[13px] font-medium text-slate-200 group-hover:text-gold-200">
                        {item.query_text}
                      </p>
                      <span className="mt-0.5 block text-[11px] text-slate-400">
                        {item.detected_category || "Legal Inquiry"}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* User Footer */}
          <div className="border-t border-white/[0.07] bg-obsidian-950/60 p-3.5">
            {user ? (
              <div className="flex items-center justify-between gap-2 rounded-xl border border-white/[0.08] bg-obsidian-850 px-3 py-2.5">
                <div className="min-w-0">
                  <p className="truncate text-xs font-semibold text-rosegold-200">
                    {user.full_name}
                  </p>
                  <p className="truncate text-[11px] text-slate-400">{user.email}</p>
                </div>
                <button
                  type="button"
                  onClick={onLogout}
                  className="rounded-lg border border-white/[0.1] px-2.5 py-1 text-xs font-medium text-slate-300 transition hover:border-rosegold-400/50 hover:text-rosegold-200"
                >
                  Logout
                </button>
              </div>
            ) : (
              <Link
                to="/auth"
                onClick={onCloseMobile}
                className="flex w-full items-center justify-center rounded-xl bg-gradient-to-r from-gold-400 via-rosegold-400 to-gold-500 px-3 py-2.5 text-xs font-bold text-obsidian-950 shadow-glow transition hover:brightness-110"
              >
                Sign In / Create Account
              </Link>
            )}
          </div>
        </div>
      </aside>
    </>
  );
}
