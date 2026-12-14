import { FormEvent, useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ApiError, Role, tokens } from "../api";
import { useAuth } from "../auth";
import { s } from "../strings";

export default function Login() {
  const { signIn, signUp, demo, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<Role>("jobseeker");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [expired, setExpired] = useState(false);

  useEffect(() => {
    setExpired(tokens.takeExpiredNotice());
  }, []);

  const from = (location.state as { from?: string } | null)?.from;

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const signedIn = mode === "signin" ? await signIn(email, password) : await signUp(name, email, password, role);
      const fallback = signedIn.role === "recruiter" ? "/recruiter" : signedIn.role === "admin" ? "/jobs" : "/resume";
      navigate(from ?? fallback, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign you in.");
    } finally {
      setBusy(false);
    }
  }

  async function quickDemo(kind: "jobseeker" | "recruiter") {
    setBusy(true);
    setError("");
    try {
      const signedIn = await demo(kind);
      navigate(signedIn.role === "recruiter" ? "/recruiter" : "/matches", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Demo is unavailable right now.");
    } finally {
      setBusy(false);
    }
  }

  if (user) {
    return (
      <div className="card mx-auto max-w-md p-6 text-center">
        <p className="section-title">You are signed in as {user.name}</p>
        <Link className="btn-primary mt-4 inline-flex" to={user.role === "recruiter" ? "/recruiter" : "/matches"}>
          Continue
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto grid max-w-4xl gap-6 md:grid-cols-2">
      <div className="card p-6">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white">
          {mode === "signin" ? s.auth.signIn : s.auth.signUp}
        </h1>
        {expired && (
          <p role="status" className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800 dark:bg-amber-950 dark:text-amber-200">
            Your session ended (the saved sign-in was no longer valid). Sign in again — it takes one click with the demo buttons.
          </p>
        )}
        <form className="mt-4 space-y-3" onSubmit={submit}>
          {mode === "signup" && (
            <div>
              <label className="label" htmlFor="name">
                {s.auth.name}
              </label>
              <input id="name" className="input" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
            </div>
          )}
          <div>
            <label className="label" htmlFor="email">
              {s.auth.email}
            </label>
            <input id="email" type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
          </div>
          <div>
            <label className="label" htmlFor="password">
              {s.auth.password}
            </label>
            <input
              id="password"
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={8}
              autoComplete={mode === "signin" ? "current-password" : "new-password"}
            />
          </div>
          {mode === "signup" && (
            <fieldset>
              <legend className="label">I am</legend>
              <div className="flex gap-2">
                {(
                  [
                    ["jobseeker", s.auth.asJobseeker],
                    ["recruiter", s.auth.asRecruiter],
                  ] as [Role, string][]
                ).map(([value, label]) => (
                  <button
                    key={value}
                    type="button"
                    onClick={() => setRole(value)}
                    aria-pressed={role === value}
                    className={role === value ? "btn-primary flex-1" : "btn-ghost flex-1"}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </fieldset>
          )}
          {error && (
            <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:bg-rose-950 dark:text-rose-200">
              {error}
            </p>
          )}
          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {busy ? s.auth.signingIn : mode === "signin" ? s.auth.signIn : s.auth.signUp}
          </button>
        </form>
        <p className="muted mt-4">
          {mode === "signin" ? s.auth.noAccount : s.auth.haveAccount}{" "}
          <button
            type="button"
            className="font-semibold text-indigo-600 underline dark:text-indigo-400"
            onClick={() => {
              setMode(mode === "signin" ? "signup" : "signin");
              setError("");
            }}
          >
            {mode === "signin" ? s.auth.signUp : s.auth.signIn}
          </button>
        </p>
      </div>

      <div className="card space-y-3 p-6">
        <h2 className="section-title">No account? Use the demo</h2>
        <p className="muted">
          The demo signs you into a seeded account with a resume, ranked jobs, a roadmap and some applications already in the tracker.
        </p>
        <button type="button" className="btn-primary w-full" onClick={() => quickDemo("jobseeker")} disabled={busy}>
          {s.auth.demoSeeker}
        </button>
        <button type="button" className="btn-ghost w-full" onClick={() => quickDemo("recruiter")} disabled={busy}>
          {s.auth.demoRecruiter}
        </button>
        <div className="rounded-xl bg-slate-50 p-3 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
          <p className="font-semibold">Demo credentials (seeded)</p>
          <p className="mt-1 font-mono">demo.jobseeker@careercopilot.dev / Demo1234!</p>
          <p className="font-mono">demo.recruiter@careercopilot.dev / Demo1234!</p>
          <p className="font-mono">demo.admin@careercopilot.dev / Demo1234!</p>
        </div>
      </div>
    </div>
  );
}
