import { Link, NavLink } from "react-router-dom";

const navItems = [
  { to: "/", label: "Home" },
  { to: "/chat", label: "AI Chat" },
  { to: "/traffic", label: "Traffic Laws" },
  { to: "/laws", label: "Indian Laws" },
  { to: "/about", label: "About" },
];

export default function Navbar({ user, onLogout }) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-navy-950 text-white shadow-sm">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-saffron-500 font-bold text-white">
            LZ
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight">LowZAI</span>
            <p className="text-[11px] text-slate-300">Indian Legal Intelligence</p>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `rounded-md px-3 py-1.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-white/15 text-white"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          {user ? (
            <div className="flex items-center gap-2.5">
              <span className="hidden text-xs text-slate-300 sm:inline">
                {user.full_name}
              </span>
              <button
                onClick={onLogout}
                className="rounded-md border border-slate-600 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10"
              >
                Logout
              </button>
            </div>
          ) : (
            <Link
              to="/auth"
              className="rounded-md bg-saffron-500 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-saffron-600"
            >
              Login / Signup
            </Link>
          )}
        </div>
      </div>

      <div className="flex gap-2 overflow-x-auto border-t border-white/10 px-4 py-2 md:hidden">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `whitespace-nowrap rounded px-2.5 py-1 text-xs font-medium ${
                isActive ? "bg-white/20 text-white" : "text-slate-300"
              }`
            }
          >
            {item.label}
          </NavLink>
        ))}
      </div>
    </header>
  );
}
