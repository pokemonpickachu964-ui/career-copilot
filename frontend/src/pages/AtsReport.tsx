import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, AtsReport as AtsReportType } from "../api";
import { Badge, Bar, ErrorBox, ScoreRing, Spinner } from "../components/ui";
import { s } from "../strings";

const PART_ORDER = ["keywords", "impact", "verbs", "format", "contact"];

export default function AtsReport() {
  const { id } = useParams();
  const resumeId = Number(id);
  const [report, setReport] = useState<AtsReportType | null>(null);
  const [role, setRole] = useState("");
  const [inputRole, setInputRole] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tab, setTab] = useState<"fixes" | "text">("fixes");

  async function load(targetRole?: string) {
    setLoading(true);
    setError("");
    try {
      const data = await api.atsReport(resumeId, targetRole || undefined);
      setReport(data);
      setRole(data.target_role);
      setInputRole(data.target_role);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not build the report.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resumeId]);

  if (loading) return <Spinner label="Scoring your resume…" />;
  if (error) return <ErrorBox message={error} onRetry={() => load()} />;
  if (!report) return null;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.ats.title}</h1>
          <p className="muted mt-1">
            {s.ats.targetRole} <strong>{report.target_role}</strong> · {report.jobs_compared} {s.ats.jobsCompared}
          </p>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <div>
            <label className="label" htmlFor="role">
              Target role
            </label>
            <input
              id="role"
              className="input w-56"
              value={inputRole}
              onChange={(event) => setInputRole(event.target.value)}
              placeholder="Backend Engineer"
            />
          </div>
          <button type="button" className="btn-primary" onClick={() => load(inputRole)} disabled={inputRole.trim() === role}>
            Re-score
          </button>
          <Link className="btn-ghost" to={`/resume/${resumeId}`}>
            {s.common.back}
          </Link>
        </div>
      </header>

      <section className="card grid gap-6 p-6 md:grid-cols-[auto,1fr]">
        <div className="flex flex-col items-center justify-center gap-2">
          <ScoreRing value={report.score} label={s.ats.score} sublabel={s.ats.outOf} size={160} />
          <p className="max-w-[16rem] text-center text-sm text-slate-600 dark:text-slate-300">{report.verdict}</p>
        </div>
        <div className="space-y-3">
          {PART_ORDER.map((key) => {
            const part = report.sub_scores[key];
            if (!part) return null;
            return <Bar key={key} value={part.score} max={part.max} label={part.label} />;
          })}
        </div>
      </section>

      <section className="card p-5">
        <h2 className="section-title">{s.ats.keywords}</h2>
        <div className="mt-3 grid gap-4 md:grid-cols-2">
          <div>
            <p className="label">{s.job.matched}</p>
            <div className="flex flex-wrap gap-2">
              {report.keyword_match.have.map((skill) => (
                <span key={skill} className="chip-have">
                  {skill}
                </span>
              ))}
              {report.keyword_match.have.length === 0 && <span className="muted">None detected</span>}
            </div>
          </div>
          <div>
            <p className="label">{s.ats.missing}</p>
            <div className="flex flex-wrap gap-2">
              {report.keyword_match.missing.slice(0, 14).map((skill) => (
                <span key={skill} className="chip-missing">
                  {skill}
                </span>
              ))}
              {report.keyword_match.missing.length === 0 && <span className="muted">Nothing missing. Great.</span>}
            </div>
          </div>
        </div>
      </section>

      <section className="card p-5">
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" className={tab === "fixes" ? "btn-primary" : "btn-ghost"} onClick={() => setTab("fixes")}>
            {s.ats.fixes}
          </button>
          <button type="button" className={tab === "text" ? "btn-primary" : "btn-ghost"} onClick={() => setTab("text")}>
            {s.ats.textView}
          </button>
        </div>

        {tab === "fixes" ? (
          report.fixes.length === 0 ? (
            <p className="muted mt-4">{s.ats.none}</p>
          ) : (
            <ul className="mt-4 space-y-3">
              {report.fixes.map((fix, index) => (
                <li key={index} className="rounded-xl border border-slate-200 p-3 dark:border-slate-800">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <p className="text-sm font-medium text-slate-800 dark:text-slate-100">{fix.line}</p>
                    <Badge tone={fix.impact <= -4 ? "rose" : "amber"}>
                      {fix.impact} {s.ats.fixImpact}
                    </Badge>
                  </div>
                  <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{fix.fix}</p>
                  <p className="mt-1 text-xs uppercase tracking-wide text-slate-400">{fix.part}</p>
                </li>
              ))}
            </ul>
          )
        ) : (
          <>
            <p className="muted mt-3">{s.ats.textNote}</p>
            <pre className="mt-3 max-h-[28rem] overflow-auto whitespace-pre-wrap rounded-xl bg-slate-100 p-4 font-mono text-xs text-slate-800 dark:bg-slate-950 dark:text-slate-200">
              {report.ats_text}
            </pre>
          </>
        )}
      </section>
    </div>
  );
}
