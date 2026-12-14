import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError, Roadmap, Simulation } from "../api";
import { useAuth } from "../auth";
import { EmptyState, ErrorBox, Progress, Spinner, Stat } from "../components/ui";
import { s } from "../strings";

export default function Gap() {
  const { user } = useAuth();
  const [role, setRole] = useState(user?.target_roles?.[0] ?? "Backend Engineer");
  const [roadmap, setRoadmap] = useState<Roadmap | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [sim, setSim] = useState<Simulation | null>(null);
  const [simLoading, setSimLoading] = useState(false);
  const [simError, setSimError] = useState("");
  const [extraSkills, setExtraSkills] = useState<string[]>([]);
  const [count, setCount] = useState(3);

  const suggested = useMemo(
    () => (roadmap?.top_missing_skills ?? []).map((item) => item.skill),
    [roadmap],
  );

  async function analyse(target: string) {
    setLoading(true);
    setError("");
    setSim(null);
    try {
      const data = await api.roadmap(target);
      setRoadmap(data);
      setCount(Math.min(3, data.top_missing_skills.length));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not build a roadmap.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void analyse(role);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function runSimulation(skills: string[]) {
    setSimLoading(true);
    setSimError("");
    try {
      setSim(await api.simulate(skills));
    } catch (err) {
      setSimError(err instanceof ApiError ? err.message : "Could not run the simulation.");
    } finally {
      setSimLoading(false);
    }
  }

  const selectedForSlider = suggested.slice(0, count);
  const allSkills = Array.from(new Set([...selectedForSlider, ...extraSkills]));

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.gap.title}</h1>
          <p className="muted mt-1">{s.gap.subtitle}</p>
        </div>
        <form
          className="flex items-end gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            void analyse(role);
          }}
        >
          <div>
            <label className="label" htmlFor="target-role">
              {s.gap.role}
            </label>
            <input id="target-role" className="input w-56" value={role} onChange={(event) => setRole(event.target.value)} />
          </div>
          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? "Analysing…" : s.gap.analyse}
          </button>
        </form>
      </header>

      {error && <ErrorBox message={error} onRetry={() => analyse(role)} />}
      {loading && <Spinner label="Reading the top job ads…" />}

      {!loading && roadmap && roadmap.top_missing_skills.length === 0 && (
        <EmptyState
          title="No gaps found for this role"
          body={`You already cover the common skills in the top ${roadmap.jobs_analysed} ads for ${roadmap.target_role}. Try another role.`}
        />
      )}

      {roadmap && roadmap.top_missing_skills.length > 0 && (
        <>
          <section className="grid gap-3 sm:grid-cols-3">
            <Stat label={s.gap.analysed} value={roadmap.jobs_analysed} hint={roadmap.target_role} />
            <Stat label="Skills to add" value={roadmap.top_missing_skills.length} />
            <Stat
              label={s.gap.estimate}
              value={`+${roadmap.score_delta_estimate.avg_gain}%`}
              hint="average match on the top jobs"
            />
          </section>

          <section className="card p-5">
            <h2 className="section-title">{s.gap.roadmap}</h2>
            <ol className="mt-4 space-y-3">
              {roadmap.timeline.map((phase) => (
                <li key={phase.phase} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-semibold text-slate-900 dark:text-slate-50">{phase.label}</p>
                    <span className="chip-neutral">
                      {phase.weeks} {s.gap.weeks}
                    </span>
                  </div>
                  <div className="mt-3 grid gap-3 md:grid-cols-2">
                    {roadmap.top_missing_skills
                      .filter((item) => phase.skills.includes(item.skill))
                      .map((item) => (
                        <article key={item.skill} className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                          <div className="flex items-center justify-between gap-2">
                            <p className="font-semibold text-slate-900 dark:text-slate-50">{item.skill}</p>
                            <span className="text-xs text-slate-500 dark:text-slate-400">
                              {Math.round(item.prevalence * 100)}% {s.gap.prevalence}
                            </span>
                          </div>
                          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{item.why}</p>
                          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                            {s.gap.project}: {item.project_idea}
                          </p>
                          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
                            {item.course_url ? (
                              <a className="font-semibold text-indigo-600 underline dark:text-indigo-400" href={item.course_url} target="_blank" rel="noreferrer noopener">
                                {s.gap.course}
                              </a>
                            ) : (
                              <span className="text-slate-500 dark:text-slate-400">{s.gap.noCourse}</span>
                            )}
                            <span className="text-slate-400">·</span>
                            <span className="text-slate-500 dark:text-slate-400">
                              {item.eta_weeks} {s.gap.weeks}
                            </span>
                          </div>
                        </article>
                      ))}
                  </div>
                </li>
              ))}
            </ol>
            <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
              Wording source: {roadmap.llm_provider === "llm" ? "LLM (validated JSON)" : "built-in templates"} ·
              course links come from a curated list of official documentation only.
            </p>
          </section>

          <section className="card p-5">
            <h2 className="section-title">{s.gap.simulator}</h2>
            <p className="muted mt-1">{s.gap.simSub}</p>

            <div className="mt-4">
              <label className="label" htmlFor="skill-count">
                {s.gap.slider}: {count}
              </label>
              <input
                id="skill-count"
                type="range"
                min={0}
                max={suggested.length}
                value={count}
                onChange={(event) => setCount(Number(event.target.value))}
                className="w-full accent-indigo-600"
              />
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              {suggested.map((skill, index) => {
                const active = index < count;
                return (
                  <button
                    key={skill}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setCount(index + 1 === count ? index : index + 1)}
                    className={active ? "chip-have" : "chip-neutral"}
                  >
                    {skill}
                  </button>
                );
              })}
            </div>

            <form
              className="mt-3 flex gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                const input = (event.currentTarget.elements.namedItem("extra") as HTMLInputElement) ?? null;
                const value = input?.value.trim();
                if (value && !extraSkills.includes(value)) setExtraSkills([...extraSkills, value]);
                if (input) input.value = "";
              }}
            >
              <input name="extra" className="input" placeholder="Add another skill (e.g. Kubernetes)" aria-label={s.gap.addSkill} />
              <button type="submit" className="btn-ghost">
                {s.gap.addSkill}
              </button>
            </form>

            {extraSkills.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-2">
                {extraSkills.map((skill) => (
                  <span key={skill} className="chip-have">
                    {skill}
                    <button
                      type="button"
                      className="ml-1 font-bold"
                      onClick={() => setExtraSkills(extraSkills.filter((item) => item !== skill))}
                      aria-label={`Remove ${skill}`}
                    >
                      ×
                    </button>
                  </span>
                ))}
              </div>
            )}

            <button
              type="button"
              className="btn-primary mt-3"
              onClick={() => runSimulation(allSkills)}
              disabled={simLoading || allSkills.length === 0}
            >
              {simLoading ? "Simulating…" : "Run simulation"}
            </button>

            {simError && <div className="mt-3"><ErrorBox message={simError} /></div>}

            {sim && (
              <div className="mt-4 space-y-4 rounded-xl bg-slate-50 p-4 dark:bg-slate-800">
                <div className="grid gap-3 sm:grid-cols-3">
                  <div>
                    <p className="label">{s.gap.baseline}</p>
                    <p className="text-xl font-bold tabular-nums">{sim.baseline_avg}%</p>
                  </div>
                  <div>
                    <p className="label">{s.gap.simulated}</p>
                    <p className="text-xl font-bold tabular-nums text-emerald-600 dark:text-emerald-400">{sim.simulated_avg}%</p>
                  </div>
                  <div>
                    <p className="label">Change</p>
                    <p className="text-xl font-bold tabular-nums">{sim.delta >= 0 ? "+" : ""}{sim.delta}%</p>
                  </div>
                </div>
                <Progress value={sim.simulated_avg} label={`${s.gap.above70}: ${sim.baseline_above_70} → ${sim.simulated_above_70}`} />
                {sim.unknown_skills.length > 0 && (
                  <p className="text-xs text-amber-700 dark:text-amber-400">
                    {s.gap.unknown}: {sim.unknown_skills.join(", ")}
                  </p>
                )}
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Skills applied: {sim.added_skills.join(", ") || "none"} · computed on your top {sim.per_job.length} jobs.
                </p>
              </div>
            )}
          </section>

          <Link className="btn-ghost" to="/matches">
            ← {s.matches.title}
          </Link>
        </>
      )}
    </div>
  );
}
