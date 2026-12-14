import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import { s } from "../strings";

interface Health {
  app: string;
  status: string;
  pid: number;
}

export default function Landing() {
  const { user, demo } = useAuth();
  const navigate = useNavigate();
  const [health, setHealth] = useState<Health | null>(null);
  const [metrics, setMetrics] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch(() => setHealth(null));
    api
      .metrics()
      .then(setMetrics)
      .catch(() => setMetrics(null));
  }, []);

  async function startDemo(role: "jobseeker" | "recruiter") {
    setBusy(true);
    setError("");
    try {
      await demo(role);
      navigate(role === "recruiter" ? "/recruiter" : "/matches");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start the demo.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-14">
      <section className="grid items-center gap-8 pt-4 md:grid-cols-2">
        <div className="space-y-4">
          <p className="text-xs font-bold uppercase tracking-widest text-indigo-600 dark:text-indigo-400">{s.landing.eyebrow}</p>
          <h1 className="text-3xl font-black leading-tight text-slate-900 dark:text-white sm:text-4xl">
            {s.landing.heroTitle}
          </h1>
          <p className="text-base text-slate-600 dark:text-slate-300">{s.landing.heroSub}</p>
          <div className="flex flex-wrap gap-2">
            {user ? (
              <>
                <Link className="btn-primary" to={user.role === "recruiter" ? "/recruiter" : "/matches"}>
                  Continue as {user.name.split(" ")[0]}
                </Link>
                <Link className="btn-ghost" to="/jobs">
                  {s.landing.browseJobs}
                </Link>
              </>
            ) : (
              <>
                <button type="button" className="btn-primary" onClick={() => startDemo("jobseeker")} disabled={busy}>
                  {busy ? "Opening…" : s.landing.tryDemo}
                </button>
                <button type="button" className="btn-ghost" onClick={() => startDemo("recruiter")} disabled={busy}>
                  {s.auth.demoRecruiter}
                </button>
                <Link className="btn-ghost" to="/login">
                  {s.auth.signUp}
                </Link>
              </>
            )}
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">{s.landing.demoNote}</p>
          {error && (
            <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:bg-rose-950 dark:text-rose-200">
              {error}
            </p>
          )}
        </div>

        <div className="card space-y-4 p-6">
          <div className="flex items-center justify-between">
            <p className="text-sm font-semibold text-slate-700 dark:text-slate-200">Live status</p>
            <span
              className={`chip ${health ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300" : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"}`}
            >
              {health ? "API healthy" : "API unreachable"}
            </span>
          </div>
          <dl className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">Jobs</dt>
              <dd className="text-xl font-bold tabular-nums">{String(metrics?.jobs ?? "—")}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">Skills in dictionary</dt>
              <dd className="text-xl font-bold tabular-nums">151</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">Resumes parsed</dt>
              <dd className="text-xl font-bold tabular-nums">{String(metrics?.resumes ?? "—")}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">Sample jobs</dt>
              <dd className="text-xl font-bold tabular-nums">{String(metrics?.sample_jobs ?? "—")}</dd>
            </div>
          </dl>
          <p className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-500 dark:bg-slate-800 dark:text-slate-300">
            {health ? `app: ${health.app} · status: ${health.status} · pid: ${health.pid}` : "Start the server with python run.py"}
          </p>
        </div>
      </section>

      <section>
        <h2 className="text-xl font-bold text-slate-900 dark:text-white">Three products, one resume</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          {s.landing.products.map((product, index) => (
            <article key={product.title} className="card p-5">
              <span className="grid h-8 w-8 place-items-center rounded-lg bg-indigo-600/10 text-sm font-bold text-indigo-700 dark:text-indigo-300">
                {index + 1}
              </span>
              <h3 className="mt-3 font-semibold text-slate-900 dark:text-slate-50">{product.title}</h3>
              <p className="muted mt-1">{product.body}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="card p-6">
        <h2 className="text-xl font-bold text-slate-900 dark:text-white">How it works</h2>
        <ol className="mt-4 grid gap-4 md:grid-cols-3">
          {s.landing.how.map((item) => (
            <li key={item.step} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
              <p className="text-xs font-bold uppercase tracking-widest text-indigo-600 dark:text-indigo-400">Step {item.step}</p>
              <p className="mt-1 font-semibold text-slate-900 dark:text-slate-50">{item.title}</p>
              <p className="muted mt-1">{item.body}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="grid gap-4 sm:grid-cols-2">
        <div className="card p-5">
          <h3 className="section-title">For job seekers</h3>
          <p className="muted mt-1">
            Freshers and experienced candidates: the ATS score, the fix list and the ranked matches all work from one upload.
          </p>
          <Link className="btn-ghost mt-3" to="/login">
            {s.nav.getStarted}
          </Link>
        </div>
        <div className="card p-5">
          <h3 className="section-title">For recruiters</h3>
          <p className="muted mt-1">
            Post a role, then see candidates ranked against it with matched and missing skills — same engine, other side of the desk.
          </p>
          <button type="button" className="btn-ghost mt-3" onClick={() => startDemo("recruiter")} disabled={busy}>
            {s.auth.demoRecruiter}
          </button>
        </div>
      </section>
    </div>
  );
}
