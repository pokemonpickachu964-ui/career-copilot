import { Link } from "react-router-dom";
import { Job } from "../api";
import { applyHref } from "../applyLink";
import { s } from "../strings";
import { Badge } from "./ui";

export function salaryText(job: Job): string {
  if (!job.salary_min && !job.salary_max) return "Salary not disclosed";
  const fmt = (value: number) => (value >= 1000 ? `${Math.round(value / 1000)}k` : String(value));
  const low = job.salary_min ? fmt(job.salary_min) : "?";
  const high = job.salary_max ? fmt(job.salary_max) : "?";
  return `${job.currency || ""} ${low}–${high}`.trim();
}

export function daysAgo(iso: string | null): string {
  if (!iso) return "";
  const days = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 86400000));
  if (days === 0) return "today";
  if (days === 1) return "1 day ago";
  return `${days} days ago`;
}

export function JobCard({ job, showMatch = true }: { job: Job; showMatch?: boolean }) {
  const score = job.match_score ?? 0;
  const tone = score >= 70 ? "#059669" : score >= 50 ? "#4f46e5" : "#64748b";
  return (
    <article className="card flex flex-col gap-3 p-4 transition hover:shadow-md">
      <div className="flex items-start gap-3">
        {showMatch && typeof job.match_score === "number" && (
          <div
            className="grid h-14 w-14 shrink-0 place-items-center rounded-full text-sm font-bold text-white"
            style={{ backgroundColor: tone }}
            aria-label={`Match ${Math.round(score)} percent`}
          >
            {Math.round(score)}%
          </div>
        )}
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <Link to={`/jobs/${job.id}`} className="truncate font-semibold text-slate-900 hover:underline dark:text-slate-50">
              {job.title}
            </Link>
            {job.is_sample ? <Badge tone="amber">{s.jobs.sample}</Badge> : <Badge tone="green">Live</Badge>}
            {job.url && (
              <a
                className="text-xs font-semibold text-indigo-600 underline dark:text-indigo-400"
                href={applyHref(job.id)}
                target="_blank"
                rel="noreferrer noopener"
                title={job.url}
              >
                {s.job.original} ↗
              </a>
            )}
            {job.is_remote && <Badge tone="green">Remote</Badge>}
            {job.visa_sponsorship && <Badge tone="indigo">Visa</Badge>}
          </div>
          <p className="muted truncate">
            {job.company} · {job.location}
          </p>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            {salaryText(job)} · {job.min_exp_years} yrs+ · {daysAgo(job.posted_at)} ·{" "}
            {job.is_sample ? "sample data" : "live posting"}
          </p>
        </div>
      </div>

      {job.matched_skills && job.matched_skills.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {job.matched_skills.slice(0, 6).map((skill) => (
            <span key={skill} className="chip-have">
              {skill}
            </span>
          ))}
          {job.missing_skills?.slice(0, 4).map((skill) => (
            <span key={skill} className="chip-missing">
              {skill}
            </span>
          ))}
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        <Link className="btn-ghost text-xs" to={`/jobs/${job.id}`}>
          {s.jobs.open}
        </Link>
        {job.url && (
          <a className="btn-ghost text-xs" href={job.url} target="_blank" rel="noreferrer noopener">
            {s.job.original}
          </a>
        )}
      </div>
    </article>
  );
}
