import { ReactNode, useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { storage } from "../api";
import { useAuth } from "../auth";
import { s } from "../strings";

const THEME_KEY = "cc.theme";

export function useTheme() {
  const [dark, setDark] = useState<boolean>(() => storage.get(THEME_KEY) === "dark");

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    storage.set(THEME_KEY, dark ? "dark" : "light");
  }, [dark]);

  return { dark, toggle: () => setDark((value) => !value) };
}

function navFor(role?: string) {
  if (role === "recruiter") {
    return [
      { to: "/recruiter", label: s.nav.recruiter },
      { to: "/jobs", label: s.nav.jobs },
      { to: "/settings", label: s.nav.settings },
    ];
  }
  if (role === "admin") {
    return [
      { to: "/jobs", label: s.nav.jobs },
      { to: "/analytics", label: s.nav.analytics },
      { to: "/settings", label: s.nav.settings },
    ];
  }
  return [
    { to: "/matches", label: s.nav.matches },
    { to: "/jobs", label: s.nav.jobs },
    { to: "/resume", label: s.nav.resume },
    { to: "/gap", label: s.nav.gap },
    { to: "/tracker", label: s.nav.tracker },
    { to: "/analytics", label: s.nav.analytics },
    { to: "/settings", label: s.nav.settings },
  ];
}

export function Layout({ children }: { children: ReactNode }) {
  const { user, signOut } = useAuth();
  const { dark, toggle } = useTheme();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const items = navFor(user?.role);

  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3">
          <Link to="/" className="flex items-center gap-2 font-bold text-slate-900 dark:text-white">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-indigo-600 text-sm font-black text-white">C</span>
            <span className="hidden sm:inline">{s.appName}</span>
          </Link>

          {user && (
            <nav aria-label="Main" className="ml-2 hidden items-center gap-1 md:flex">
              {items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                      isActive
                        ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300"
                        : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
          )}

          <div className="ml-auto flex items-center gap-2">
            <button type="button" className="btn-ghost px-2 py-1.5" onClick={toggle} aria-label={s.nav.theme}>
              <span aria-hidden>{dark ? "☀" : "☾"}</span>
            </button>
            {user ? (
              <>
                <span className="hidden text-sm text-slate-600 dark:text-slate-300 sm:inline">{user.name}</span>
                <button type="button" className="btn-ghost" onClick={signOut}>
                  {s.nav.signOut}
                </button>
                <button
                  type="button"
                  className="btn-ghost px-2 py-1.5 md:hidden"
                  onClick={() => setOpen((value) => !value)}
                  aria-expanded={open}
                  aria-controls="mobile-nav"
                >
                  <span aria-hidden>☰</span>
                  <span className="sr-only">{s.nav.menu}</span>
                </button>
              </>
            ) : (
              <Link className="btn-primary" to="/login">
                {s.nav.signIn}
              </Link>
            )}
          </div>
        </div>

        {user && open && (
          <nav id="mobile-nav" aria-label="Main" className="border-t border-slate-200 px-4 py-2 md:hidden dark:border-slate-800">
            <ul className="grid grid-cols-2 gap-1">
              {items.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    className={({ isActive }) =>
                      `block rounded-lg px-3 py-2 text-sm font-medium ${
                        isActive
                          ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300"
                          : "text-slate-600 dark:text-slate-300"
                      }`
                    }
                  >
                    {item.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        )}
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">{children}</main>

      <footer className="border-t border-slate-200 py-6 dark:border-slate-800">
        <div className="mx-auto flex max-w-6xl flex-col gap-1 px-4 text-xs text-slate-500 dark:text-slate-400">
          <p>{s.appName} · sample data, no accounts required · built for a university submission</p>
          <p>{s.landing.trust}</p>
        </div>
      </footer>
    </div>
  );
}
