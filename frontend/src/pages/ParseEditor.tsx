import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, ParsedResume } from "../api";
import { Badge, ErrorBox, Progress, Spinner } from "../components/ui";
import { s } from "../strings";

export default function ParseEditor() {
  const { id } = useParams();
  const resumeId = Number(id);
  const [parsed, setParsed] = useState<ParsedResume | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [newSkill, setNewSkill] = useState("");

  useEffect(() => {
    api
      .parsed(resumeId)
      .then((data) => setParsed(data.parsed))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the parse."))
      .finally(() => setLoading(false));
  }, [resumeId]);

  function update(patch: Partial<ParsedResume>) {
    setParsed((current) => (current ? { ...current, ...patch } : current));
  }

  async function save() {
    if (!parsed) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      await api.saveParsed(resumeId, {
        contact: parsed.contact,
        summary: parsed.summary,
        skills: parsed.skills,
        experience: parsed.experience,
        education: parsed.education,
        projects: parsed.projects,
      });
      setNotice(s.parse.saved);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <Spinner />;
  if (error && !parsed) return <ErrorBox message={error} />;
  if (!parsed) return null;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.parse.title}</h1>
          <p className="muted mt-1">{s.parse.subtitle}</p>
        </div>
        <div className="flex gap-2">
          <Link className="btn-ghost" to={`/resume/${resumeId}/ats`}>
            {s.ats.title}
          </Link>
          <button type="button" className="btn-primary" onClick={save} disabled={saving}>
            {saving ? "Saving…" : s.parse.save}
          </button>
        </div>
      </header>

      {error && <ErrorBox message={error} />}
      {notice && (
        <p className="rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200">{notice}</p>
      )}

      <section className="card p-5">
        <h2 className="section-title">{s.parse.confidence}</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(parsed.confidence).map(([field, value]) => (
            <Progress key={field} value={value * 100} label={`${field}: ${Math.round(value * 100)}%`} />
          ))}
        </div>
      </section>

      <section className="card p-5">
        <h2 className="section-title">{s.parse.contact}</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {(["name", "email", "phone", "location"] as const).map((field) => (
            <div key={field}>
              <label className="label" htmlFor={`contact-${field}`}>
                {field}
              </label>
              <input
                id={`contact-${field}`}
                className="input"
                value={parsed.contact[field] ?? ""}
                onChange={(event) => update({ contact: { ...parsed.contact, [field]: event.target.value } })}
              />
            </div>
          ))}
        </div>
        <div className="mt-3">
          <p className="label">Links</p>
          <div className="flex flex-wrap gap-2">
            {parsed.contact.links.length === 0 && <span className="muted">None found</span>}
            {parsed.contact.links.map((link) => (
              <Badge key={link} tone="indigo">
                {link}
              </Badge>
            ))}
          </div>
        </div>
      </section>

      <section className="card p-5">
        <h2 className="section-title">{s.parse.summary}</h2>
        <textarea
          className="input mt-3 min-h-[96px]"
          value={parsed.summary}
          onChange={(event) => update({ summary: event.target.value })}
          aria-label={s.parse.summary}
        />
      </section>

      <section className="card p-5">
        <div className="flex items-center justify-between">
          <h2 className="section-title">{s.parse.skills}</h2>
          <span className="muted">{parsed.skills.length} found</span>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {parsed.skills.map((skill) => (
            <span key={skill} className="chip-have">
              {skill}
              <button
                type="button"
                className="ml-1 font-bold text-emerald-700/70 hover:text-emerald-900 dark:text-emerald-300/70"
                onClick={() => update({ skills: parsed.skills.filter((item) => item !== skill) })}
                aria-label={`${s.parse.removeSkill} ${skill}`}
              >
                ×
              </button>
            </span>
          ))}
          {parsed.skills.length === 0 && <span className="muted">No skills detected</span>}
        </div>
        <form
          className="mt-3 flex gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            const value = newSkill.trim();
            if (value && !parsed.skills.includes(value)) update({ skills: [...parsed.skills, value] });
            setNewSkill("");
          }}
        >
          <input
            className="input"
            placeholder={s.parse.addSkill}
            value={newSkill}
            onChange={(event) => setNewSkill(event.target.value)}
            aria-label={s.parse.addSkill}
          />
          <button type="submit" className="btn-ghost">
            Add
          </button>
        </form>
      </section>

      <section className="card p-5">
        <h2 className="section-title">{s.parse.experience}</h2>
        {parsed.experience.length === 0 && <p className="muted mt-2">{s.parse.noExperience}</p>}
        <ul className="mt-3 space-y-4">
          {parsed.experience.map((job, index) => (
            <li key={`${job.title}-${index}`} className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
              <div className="grid gap-2 sm:grid-cols-2">
                <div>
                  <label className="label" htmlFor={`title-${index}`}>
                    Title
                  </label>
                  <input
                    id={`title-${index}`}
                    className="input"
                    value={job.title}
                    onChange={(event) => {
                      const next = [...parsed.experience];
                      next[index] = { ...job, title: event.target.value };
                      update({ experience: next });
                    }}
                  />
                </div>
                <div>
                  <label className="label" htmlFor={`company-${index}`}>
                    Company
                  </label>
                  <input
                    id={`company-${index}`}
                    className="input"
                    value={job.company}
                    onChange={(event) => {
                      const next = [...parsed.experience];
                      next[index] = { ...job, company: event.target.value };
                      update({ experience: next });
                    }}
                  />
                </div>
              </div>
              <p className="muted mt-2">
                {job.months} {s.parse.months}
                {job.period ? ` · ${job.period}` : ""}
              </p>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700 dark:text-slate-300">
                {job.bullets.map((bullet, bulletIndex) => (
                  <li key={bulletIndex}>{bullet}</li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="section-title">{s.parse.education}</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {parsed.education.length === 0 && <li className="muted">None found</li>}
            {parsed.education.map((item, index) => (
              <li key={index} className="rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800">
                {item.line} {item.year && <span className="muted">({item.year})</span>}
              </li>
            ))}
          </ul>
        </div>
        <div className="card p-5">
          <h2 className="section-title">{s.parse.projects}</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {parsed.projects.length === 0 && <li className="muted">None found</li>}
            {parsed.projects.map((project, index) => (
              <li key={index} className="rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800">
                <p className="font-medium">{project.name}</p>
                <ul className="mt-1 list-disc pl-4 text-slate-600 dark:text-slate-300">
                  {project.detail.map((line, lineIndex) => (
                    <li key={lineIndex}>{line}</li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
