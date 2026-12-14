import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError, Explain, Job, MatchSummary } from "../api";
import { applyHref } from "../applyLink";
import { JobCard } from "../components/JobCard";
import { EmptyState, ErrorBox, Modal, ScoreRing, Spinner, Stat } from "../components/ui";
import { s } from "../strings";

export default function Matches() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [summary, setSummary] = useState<MatchSummary | null>(null);
  const [needsResume, setNeedsResume] = useState(false);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [explain, setExplain] = useState<{ job: Job; data: Explain } | null>(null);
  const [explainError, setExplainError] = useState("");
  const [ranker, setRanker] = useState<string>("weighted");
  const [scope, setScope] = useState<"live" | "sample" | "all">("live");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [page, stats] = await Promise.all([
        api.matches({
          limit: 40,
          min_score: minScore,
          real_only: scope === "live" ? true : undefined,
          sample_only: scope === "sample" ? true : undefined,
        }),
        api.matchSummary(),
      ]);
      setJobs(page.items);
      setNeedsResume(page.needs_resume);
      setMessage(page.message ?? "");
      setSummary(stats);
      if (scope === "live" && (stats.live_count ?? 0) === 0) setScope("all");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load matches.");
    } finally {
      setLoading(false);
    }
  }, [minScore, scope]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    api
      .meta()
      .then((data) => setRanker(data.ranker?.active ?? "weighted"))
      .catch(() => setRanker("weighted"));
  }, []);

  async function openWhy(job: Job) {
    setExplainError("");
    setExplain({ job, data: null as unknown as Explain });
    try {
      const data = await api.explain(job.id);
      setExplain({ job, data });
    } catch (err) {
      setExplainError(err instanceof ApiError ? err.message : "Could not explain this match.");
      setExplain(null);
    }
  }

  if (loading && jobs.length === 0) return <Spinner label="Ranking jobs for you…" />;
  if (error) return <ErrorBox message={error} onRetry={load} />;
  if (needsResume) {
    return (
      <EmptyState
        title={s.matches.empty}
        body={message}
        action={
          <Link className="btn-primary" to="/resume">
            {s.upload.title}
          </Link>
        }
      />
    );
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.matches.title}</h1>
          <p className="muted mt-1">{s.matches.subtitle}</p>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            {ranker === "xgboost"
              ? "Ordered by an XGBoost rank:pairwise model (trained on synthetic feedback), so a 92% job can sit above a 100% one when it is fresher, better paid or closer to you."
              : "Ordered by 0.85 × match + 0.07 × recency + 0.05 × salary fit + 0.03 × source trust."}
          </p>
        </div>
        <div>
          <label className="label" htmlFor="min-score">
            Minimum match: {minScore}%
          </label>
          <input
            id="min-score"
            type="range"
            min={0}
            max={90}
            step={10}
            value={minScore}
            onChange={(event) => setMinScore(Number(event.target.value))}
            className="w-48 accent-indigo-600"
          />
        </div>
      </header>

      <div className="flex flex-wrap items-center gap-2">
        {([
          ["live", `Real postings${summary?.live_count ? ` (${summary.live_count})` : ""}`],
          ["sample", `Sample data${summary?.sample_count ? ` (${summary.sample_count})` : ""}`],
          ["all", "Everything"],
        ] as const).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setScope(key)}
            className={scope === key ? "btn-primary text-xs" : "btn-ghost text-xs"}
            aria-pressed={scope === key}
          >
            {label}
          </button>
        ))}
        <span className="text-xs text-slate-500 dark:text-slate-400">
          {scope === "live"
            ? "Open postings pulled from a live public feed, ranked against your resume."
            : scope === "sample"
              ? "The 60 synthetic postings used for the scripted demo."
              : "Both sources together."}
        </span>
      </div>

      {summary && (
        <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Stat label={s.matches.count} value={summary.count} hint={`${summary.above_50} above 50%`} />
          <Stat label={s.matches.average} value={`${summary.average}%`} />
          <Stat label={s.matches.above70} value={summary.above_70} hint="Strong applications first" />
          <Stat label={s.matches.best} value={summary.best ? `${summary.best.score}%` : "—"} hint={summary.best?.title} />
        </section>
      )}

      {explainError && <ErrorBox message={explainError} />}

      <div className="grid gap-4 md:grid-cols-2">
        {jobs.map((job) => (
          <div key={job.id} className="space-y-2">
            <JobCard job={job} />
            <div className="flex flex-wrap gap-2 px-1">
              <button type="button" className="btn-ghost text-xs" onClick={() => openWhy(job)}>
                {s.matches.why}
              </button>
              <Link className="btn-ghost text-xs" to={`/jobs/${job.id}`}>
                {s.job.sideBySide}
              </Link>
              {job.url && (
                <a className="btn-primary text-xs" href={applyHref(job.id)} target="_blank" rel="noreferrer noopener">
                  {s.job.applyOnSite} ↗
                </a>
              )}
              {typeof job.rank_score === "number" && (
                <span className="chip-neutral">{s.matches.rank} {job.rank_score}</span>
              )}
            </div>
          </div>
        ))}
      </div>

      {jobs.length === 0 && <EmptyState title="No jobs above that filter" body="Lower the minimum match to see more." />}

      <Modal open={Boolean(explain)} title={explain ? `${s.matches.why}: ${explain.job.title}` : ""} onClose={() => setExplain(null)}>
        {!explain?.data ? (
          <Spinner />
        ) : (
          <div className="space-y-4">
            <div className="flex items-center gap-4">
              <ScoreRing value={explain.data.match_score} size={96} />
              <div className="text-sm text-slate-600 dark:text-slate-300">
                <p className="font-semibold text-slate-900 dark:text-slate-50">
                  {explain.job.company} · {explain.job.location}
                </p>
                {Object.entries(explain.data.weights).map(([key, weight]) => (
                  <p key={key}>
                    {key}: weight {(weight * 100).toFixed(0)}% → <strong>{explain.data.points[key]}</strong> points
                  </p>
                ))}
              </div>
            </div>
            <div>
              <p className="label">Why</p>
              <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700 dark:text-slate-300">
                {explain.data.reasons.map((reason, index) => (
                  <li key={index}>{reason}</li>
                ))}
              </ul>
            </div>
            {explain.data.gaps.length > 0 && (
              <div>
                <p className="label">Gaps</p>
                <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700 dark:text-slate-300">
                  {explain.data.gaps.map((gap, index) => (
                    <li key={index}>{gap}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
