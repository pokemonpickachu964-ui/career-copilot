import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, ApiError, Candidate, Job } from "../api";
import { useAuth } from "../auth";
import { Badge, EmptyState, ErrorBox, Modal, ScoreRing, Spinner } from "../components/ui";
import { s } from "../strings";

interface JobForm {
  title: string;
  company: string;
  location: string;
  country: string;
  jd_text: string;
  skills: string;
  min_exp_years: string;
  education: string;
  salary_min: string;
  salary_max: string;
  currency: string;
  is_remote: boolean;
  visa_sponsorship: boolean;
}

const EMPTY: JobForm = {
  title: "",
  company: "",
  location: "Bengaluru, India",
  country: "India",
  jd_text: "",
  skills: "",
  min_exp_years: "2",
  education: "Bachelor",
  salary_min: "",
  salary_max: "",
  currency: "INR",
  is_remote: false,
  visa_sponsorship: false,
};

export default function Recruiter() {
  const { user } = useAuth();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState<JobForm>({ ...EMPTY, company: user?.name ?? "" });
  const [publishing, setPublishing] = useState(false);
  const [candidates, setCandidates] = useState<{ job: Job; items: Candidate[] } | null>(null);
  const [candidateLoading, setCandidateLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.recruiterJobs();
      setJobs(data.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your jobs.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function publish(event: FormEvent) {
    event.preventDefault();
    setPublishing(true);
    setError("");
    setNotice("");
    try {
      const payload = {
        title: form.title,
        company: form.company,
        location: form.location,
        country: form.country,
        jd_text: form.jd_text,
        skills: form.skills.split(",").map((item) => item.trim()).filter(Boolean),
        min_exp_years: Number(form.min_exp_years || 0),
        education: form.education,
        salary_min: form.salary_min ? Number(form.salary_min) : null,
        salary_max: form.salary_max ? Number(form.salary_max) : null,
        currency: form.currency,
        is_remote: form.is_remote,
        visa_sponsorship: form.visa_sponsorship,
      };
      const result = await api.createJob(payload);
      setNotice(`${s.recruiter.published} Matches re-scored: ${result.rematched}.`);
      setForm({ ...EMPTY, company: user?.name ?? "" });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not publish the job.");
    } finally {
      setPublishing(false);
    }
  }

  async function openCandidates(job: Job) {
    setCandidateLoading(true);
    setCandidates({ job, items: [] });
    try {
      const data = await api.candidates(job.id);
      setCandidates({ job: data.job, items: data.items });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load candidates.");
      setCandidates(null);
    } finally {
      setCandidateLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.recruiter.title}</h1>
        <p className="muted mt-1">{s.recruiter.subtitle}</p>
      </header>

      {error && <ErrorBox message={error} />}
      {notice && (
        <p className="rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200">{notice}</p>
      )}

      <section className="card p-5">
        <h2 className="section-title">{s.recruiter.newJob}</h2>
        <form className="mt-3 grid gap-3 sm:grid-cols-2" onSubmit={publish}>
          {([
            ["title", s.recruiter.title2, true],
            ["company", s.recruiter.company, true],
            ["location", s.recruiter.location, false],
            ["country", s.recruiter.country, false],
          ] as [keyof JobForm, string, boolean][]).map(([field, label, required]) => (
            <div key={field}>
              <label className="label" htmlFor={field}>
                {label}
              </label>
              <input
                id={field}
                className="input"
                value={String(form[field])}
                required={required}
                onChange={(event) => setForm({ ...form, [field]: event.target.value })}
              />
            </div>
          ))}
          <div className="sm:col-span-2">
            <label className="label" htmlFor="jd_text">
              {s.recruiter.jd}
            </label>
            <textarea
              id="jd_text"
              className="input min-h-[120px]"
              value={form.jd_text}
              required
              minLength={20}
              onChange={(event) => setForm({ ...form, jd_text: event.target.value })}
              placeholder="Responsibilities, requirements, tech stack…"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="label" htmlFor="skills">
              {s.recruiter.skills}
            </label>
            <input
              id="skills"
              className="input"
              value={form.skills}
              onChange={(event) => setForm({ ...form, skills: event.target.value })}
              placeholder="Python, FastAPI, PostgreSQL"
            />
          </div>
          {([
            ["min_exp_years", s.recruiter.exp],
            ["education", s.recruiter.education],
            ["salary_min", s.recruiter.salaryMin],
            ["salary_max", s.recruiter.salaryMax],
            ["currency", s.recruiter.currency],
          ] as [keyof JobForm, string][]).map(([field, label]) => (
            <div key={field}>
              <label className="label" htmlFor={field}>
                {label}
              </label>
              <input
                id={field}
                className="input"
                value={String(form[field])}
                onChange={(event) => setForm({ ...form, [field]: event.target.value })}
              />
            </div>
          ))}
          <div className="flex items-end gap-4">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                className="h-4 w-4 rounded border-slate-300 text-indigo-600"
                checked={form.is_remote}
                onChange={(event) => setForm({ ...form, is_remote: event.target.checked })}
              />
              {s.recruiter.remote}
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                className="h-4 w-4 rounded border-slate-300 text-indigo-600"
                checked={form.visa_sponsorship}
                onChange={(event) => setForm({ ...form, visa_sponsorship: event.target.checked })}
              />
              {s.recruiter.visa}
            </label>
          </div>
          <div className="sm:col-span-2">
            <button type="submit" className="btn-primary" disabled={publishing}>
              {publishing ? "Publishing…" : s.recruiter.publish}
            </button>
          </div>
        </form>
      </section>

      <section>
        <h2 className="section-title">{s.recruiter.myJobs}</h2>
        {loading ? (
          <Spinner />
        ) : jobs.length === 0 ? (
          <div className="mt-3">
            <EmptyState title={s.recruiter.noJobs} />
          </div>
        ) : (
          <ul className="mt-3 space-y-3">
            {jobs.map((job) => (
              <li key={job.id} className="card flex flex-wrap items-center justify-between gap-3 p-4">
                <div className="min-w-0">
                  <p className="truncate font-semibold text-slate-900 dark:text-slate-50">{job.title}</p>
                  <p className="muted truncate">
                    {job.company} · {job.location} · {job.min_exp_years} yrs+
                  </p>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {job.skills.slice(0, 8).map((skill) => (
                      <span key={skill} className="chip-neutral">
                        {skill}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge tone={job.source === "recruiter" ? "indigo" : "neutral"}>{job.source}</Badge>
                  <button type="button" className="btn-primary text-xs" onClick={() => openCandidates(job)}>
                    {s.recruiter.viewCandidates}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <Modal
        open={Boolean(candidates)}
        title={candidates ? `${s.recruiter.candidates}: ${candidates.job.title}` : ""}
        onClose={() => setCandidates(null)}
      >
        {candidateLoading ? (
          <Spinner />
        ) : candidates && candidates.items.length === 0 ? (
          <EmptyState title="No candidates yet" body="Candidates appear once job seekers have been scored against this role." />
        ) : (
          <ul className="space-y-3">
            {candidates?.items.map((candidate) => (
              <li key={candidate.candidate_id} className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 p-3 dark:border-slate-800">
                <ScoreRing value={candidate.match_score} size={72} />
                <div className="min-w-0 flex-1">
                  <p className="font-semibold text-slate-900 dark:text-slate-50">{candidate.name}</p>
                  <p className="muted truncate">
                    {candidate.location || "Location not set"} · {candidate.years_experience} yrs · ATS{" "}
                    {candidate.ats_score ?? "—"}
                  </p>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {candidate.matched_skills.slice(0, 6).map((skill) => (
                      <span key={skill} className="chip-have">
                        {skill}
                      </span>
                    ))}
                    {candidate.missing_skills.slice(0, 3).map((skill) => (
                      <span key={skill} className="chip-missing">
                        {skill}
                      </span>
                    ))}
                  </div>
                </div>
                <a className="btn-ghost text-xs" href={`mailto:${candidate.email}`}>
                  Email
                </a>
              </li>
            ))}
          </ul>
        )}
        <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">{s.recruiter.profile}</p>
      </Modal>
    </div>
  );
}
