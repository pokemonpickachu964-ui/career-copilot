import { DragEvent, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, ApiError, ResumeSummary } from "../api";
import { Badge, EmptyState, ErrorBox, ScoreRing, Spinner } from "../components/ui";
import { s } from "../strings";

const SAMPLE_LABELS: Record<string, string> = {
  "aarav_sharma_backend.pdf": "Backend engineer, 2 years (strong)",
  "priya_nair_data.pdf": "Data analyst, 4 years (strong)",
  "rohan_mehta_junior.pdf": "Fresher, weak formatting (low score)",
};

export default function ResumePage() {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [samples, setSamples] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [consent, setConsent] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [notice, setNotice] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      setResumes(await api.resumes());
      try {
        setSamples((await api.samples()).samples);
      } catch {
        setSamples([]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your resumes.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function upload(file: File) {
    if (!consent) {
      setError(s.upload.consentRequired);
      return;
    }
    setBusy(file.name);
    setError("");
    setNotice("");
    try {
      const result = await api.uploadResume(file, consent);
      setNotice(`Parsed ${result.filename}: ATS ${result.ats_score}/100. Review what we read.`);
      navigate(`/resume/${result.resume_id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed.");
    } finally {
      setBusy("");
      setDragging(false);
    }
  }

  async function loadSample(name: string) {
    setBusy(name);
    setError("");
    try {
      const result = await api.loadSample(name);
      setNotice(`Loaded ${result.filename}: ATS ${result.ats_score}/100.`);
      navigate(`/resume/${result.resume_id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load that sample.");
    } finally {
      setBusy("");
    }
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    const file = event.dataTransfer.files?.[0];
    if (file) void upload(file);
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.upload.title}</h1>
        <p className="muted mt-1">{s.upload.subtitle}</p>
      </header>

      {error && <ErrorBox message={error} />}
      {notice && (
        <p className="rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200">{notice}</p>
      )}

      <section className="card p-5">
        <div
          onDragOver={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`rounded-2xl border-2 border-dashed p-8 text-center transition ${
            dragging ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-950/40" : "border-slate-300 dark:border-slate-700"
          }`}
        >
          <p className="text-sm font-semibold text-slate-700 dark:text-slate-200">{s.upload.drop}</p>
          <p className="muted mt-1">PDF, DOCX or TXT · max 5 MB</p>
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.docx,.doc,.txt,.md"
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void upload(file);
              event.target.value = "";
            }}
          />
          <button type="button" className="btn-primary mt-4" onClick={() => inputRef.current?.click()} disabled={Boolean(busy)}>
            {busy ? s.upload.uploading : s.upload.choose}
          </button>
        </div>

        <label className="mt-4 flex items-start gap-3 text-sm text-slate-600 dark:text-slate-300">
          <input
            type="checkbox"
            className="mt-1 h-4 w-4 rounded border-slate-300 text-indigo-600"
            checked={consent}
            onChange={(event) => setConsent(event.target.checked)}
          />
          <span>{s.upload.consent}</span>
        </label>

        {samples.length > 0 && (
          <div className="mt-4 border-t border-slate-200 pt-4 dark:border-slate-800">
            <p className="label">{s.upload.sample}</p>
            <div className="flex flex-wrap gap-2">
              {samples.map((name) => (
                <button key={name} type="button" className="btn-ghost text-xs" onClick={() => loadSample(name)} disabled={Boolean(busy)}>
                  {SAMPLE_LABELS[name] ?? name}
                </button>
              ))}
            </div>
          </div>
        )}
      </section>

      <section>
        <h2 className="section-title">{s.upload.existing}</h2>
        {loading ? (
          <div className="mt-3">
            <Spinner />
          </div>
        ) : resumes.length === 0 ? (
          <div className="mt-3">
            <EmptyState title="No resume yet" body={s.common.noResume} />
          </div>
        ) : (
          <ul className="mt-3 space-y-3">
            {resumes.map((resume) => (
              <li key={resume.id} className="card flex flex-wrap items-center gap-4 p-4">
                <ScoreRing value={resume.ats_score} size={72} />
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold text-slate-900 dark:text-slate-50">{resume.filename}</p>
                  <p className="muted">
                    {s.upload.ats} {resume.ats_score}/100
                    {resume.uploaded_at ? ` · ${new Date(resume.uploaded_at).toLocaleDateString()}` : ""}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link className="btn-ghost text-xs" to={`/resume/${resume.id}`}>
                    {s.upload.openEditor}
                  </Link>
                  <Link className="btn-primary text-xs" to={`/resume/${resume.id}/ats`}>
                    {s.ats.title}
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
        <Badge tone="indigo">In-process parsing</Badge>
        <Badge>No OCR</Badge>
        <span>Image-only PDFs are rejected with a clear message: upload a text-based file instead.</span>
      </div>
    </div>
  );
}
