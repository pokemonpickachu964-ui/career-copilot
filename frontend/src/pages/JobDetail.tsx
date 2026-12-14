import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, Job, ParsedResume } from "../api";
import { applyHref, copyText } from "../applyLink";
import { daysAgo, salaryText } from "../components/JobCard";
import { Badge, ErrorBox, ScoreRing, Spinner } from "../components/ui";
import { s } from "../strings";

export default function JobDetail() {
  const { id } = useParams();
  const jobId = Number(id);
  const [job, setJob] = useState<Job | null>(null);
  const [resume, setResume] = useState<{ id: number; parsed: ParsedResume } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    async function load() {
      try {
        const data = await api.job(jobId);
        setJob(data);
        try {
          const list = await api.resumes();
          if (list.length > 0) {
            const parsed = await api.parsed(list[0].id);
            setResume({ id: list[0].id, parsed: parsed.parsed });
          }
        } catch {
          setResume(null);
        }
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Could not load this job.");
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [jobId]);

  async function copyApplyLink() {
    if (!job?.url) return;
    setCopied(await copyText(job.url));
    window.setTimeout(() => setCopied(false), 2000);
  }

  async function track(status: "saved" | "applied") {
    setBusy(true);
    setNotice("");
    try {
      await api.saveApplication(jobId, status);
      setNotice(status === "applied"
        ? "Recorded in your tracker as Applied."
        : "Saved to your tracker.");
    } catch (err) {
      setNotice(err instanceof ApiError ? err.message : "Could not update the tracker.");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <Spinner />;
  if (error) return <ErrorBox message={error} />;
  if (!job) return null;

  const breakdown = job.breakdown;
  const explain = job.explain;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <Link className="text-xs font-semibold uppercase tracking-wide text-indigo-600 dark:text-indigo-400" to="/jobs">
            ← {s.job.close}
          </Link>
          <h1 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">{job.title}</h1>
          <p className="muted">
            {job.company} · {job.location} · {salaryText(job)} · {daysAgo(job.posted_at)}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {job.is_sample && <Badge tone="amber">{s.jobs.sample}</Badge>}
            {job.is_remote && <Badge tone="green">Remote</Badge>}
            {job.visa_sponsorship && <Badge tone="indigo">Visa sponsorship</Badge>}
            <Badge tone={job.is_live ? "green" : "neutral"}>{job.is_sample ? "Sample data" : `Live · ${job.source}`}</Badge>
            <Badge>{job.min_exp_years} yrs+</Badge>
            {job.education && <Badge>{job.education}</Badge>}
          </div>
        </div>
        <div className="flex flex-col items-end gap-2">
          {typeof job.match_score === "number" && <ScoreRing value={job.match_score} size={104} label="Match" />}
          <div className="flex flex-wrap justify-end gap-2">
            <button type="button" className="btn-ghost text-xs" onClick={() => track("saved")} disabled={busy}>
              {s.job.saveToTracker}
            </button>
            {/^https?:\/\//i.test(job.url) && (
              <a
                className="btn-primary text-xs"
                href={applyHref(job.id)}
                target="_blank"
                rel="noreferrer noopener"
                onClick={() => void track("applied")}
                title={`${s.job.applyHint} (${job.host || "employer site"})`}
              >
                {s.job.applyOnSite} ↗
              </a>
            )}
          </div>
          {/^https?:\/\//i.test(job.url) ? (
            <div className="max-w-[18rem] text-right">
              <a
                className="break-all text-xs font-semibold text-indigo-600 underline dark:text-indigo-400"
                href={job.url}
                target="_blank"
                rel="noreferrer noopener"
              >
                {s.job.original} ↗
              </a>
              <p className="mt-0.5 break-all text-[11px] text-slate-500 dark:text-slate-400">{job.url}</p>
              <button type="button" className="mt-1 text-[11px] font-semibold text-slate-600 underline dark:text-slate-300" onClick={copyApplyLink}>
                {copied ? s.job.copied : s.job.copyLink}
              </button>
            </div>
          ) : (
            <p className="max-w-[15rem] text-right text-xs text-slate-500 dark:text-slate-400">{s.job.sampleOnly}</p>
          )}
        </div>
      </header>

      {job.detail_level === "title" && (
        <p className="rounded-xl bg-sky-50 px-4 py-2 text-xs text-sky-900 dark:bg-sky-950 dark:text-sky-100">
          {s.job.titleLevel}
        </p>
      )}

      {notice && (
        <p className="rounded-xl bg-indigo-50 px-4 py-2 text-sm text-indigo-800 dark:bg-indigo-950 dark:text-indigo-200">{notice}</p>
      )}

      {breakdown && (
        <section className="card p-5">
          <h2 className="section-title">{s.job.breakdown}</h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {Object.entries(breakdown).map(([key, weight]) => (
              <div key={key} className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800">
                <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">{key}</p>
                <p className="text-lg font-bold tabular-nums text-slate-900 dark:text-slate-50">{weight.toFixed(2)}</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">points {explain?.points[key] ?? "—"}</p>
              </div>
            ))}
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            {job.matched_skills?.map((skill) => (
              <span key={skill} className="chip-have">
                ✓ {skill}
              </span>
            ))}
            {job.missing_skills?.map((skill) => (
              <span key={skill} className="chip-missing">
                ✗ {skill}
              </span>
            ))}
          </div>
          <Link className="btn-ghost mt-3 text-xs" to="/gap">
            {s.gap.title} →
          </Link>
        </section>
      )}

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="section-title">{resume ? s.job.yourResume : s.common.noResume}</h2>
          {resume ? (
            <div className="mt-3 max-h-[32rem] space-y-3 overflow-auto text-sm text-slate-700 dark:text-slate-300">
              <p className="font-semibold text-slate-900 dark:text-slate-50">{resume.parsed.contact.name}</p>
              <p>{resume.parsed.summary}</p>
              <div className="flex flex-wrap gap-1.5">
                {resume.parsed.skills.map((skill) => (
                  <span key={skill} className={job.matched_skills?.includes(skill) ? "chip-have" : "chip-neutral"}>
                    {skill}
                  </span>
                ))}
              </div>
              {resume.parsed.experience.map((item, index) => (
                <div key={index}>
                  <p className="font-medium text-slate-900 dark:text-slate-100">
                    {item.title}
                    {item.company ? ` · ${item.company}` : ""}
                  </p>
                  <ul className="mt-1 list-disc pl-5">
                    {item.bullets.map((bullet, bulletIndex) => (
                      <li key={bulletIndex}>{bullet}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          ) : (
            <Link className="btn-primary mt-3" to="/resume">
              {s.upload.title}
            </Link>
          )}
        </div>

        <div className="card p-5">
          <h2 className="section-title">{s.job.jd}</h2>
          <div className="mt-3 max-h-[32rem] overflow-auto whitespace-pre-wrap text-sm text-slate-700 dark:text-slate-300">
            {job.jd_text}
          </div>
        </div>
      </section>
    </div>
  );
}
