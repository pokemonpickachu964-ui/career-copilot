import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError, Application } from "../api";
import { ErrorBox, Spinner } from "../components/ui";
import { s } from "../strings";

const COLUMNS: { key: Application["status"]; label: string }[] = [
  { key: "saved", label: s.tracker.columns.saved },
  { key: "applied", label: s.tracker.columns.applied },
  { key: "interview", label: s.tracker.columns.interview },
  { key: "offer", label: s.tracker.columns.offer },
  { key: "rejected", label: s.tracker.columns.rejected },
];

export default function Tracker() {
  const [items, setItems] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [dragId, setDragId] = useState<number | null>(null);
  const [overColumn, setOverColumn] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.applications();
      setItems(data.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your applications.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function move(id: number, status: string) {
    setItems((current) => current.map((item) => (item.id === id ? { ...item, status: status as Application["status"] } : item)));
    try {
      await api.updateApplication(id, status);
      setNotice(s.tracker.updated);
      window.setTimeout(() => setNotice(""), 2000);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not move that card.");
      void load();
    }
  }

  async function remove(id: number) {
    setItems((current) => current.filter((item) => item.id !== id));
    try {
      await api.deleteApplication(id);
    } catch {
      void load();
    }
  }

  if (loading) return <Spinner />;
  if (error) return <ErrorBox message={error} onRetry={load} />;

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.tracker.title}</h1>
        <p className="muted mt-1">{s.tracker.subtitle}</p>
      </header>

      {notice && (
        <p className="rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200">{notice}</p>
      )}

      <div className="-mx-1 flex snap-x gap-3 overflow-x-auto px-1 pb-3 lg:grid lg:grid-cols-5 lg:overflow-visible">
        {COLUMNS.map((column) => {
          const cards = items.filter((item) => item.status === column.key);
          return (
            <section
              key={column.key}
              onDragOver={(event) => {
                event.preventDefault();
                setOverColumn(column.key);
              }}
              onDragLeave={() => setOverColumn(null)}
              onDrop={() => {
                if (dragId !== null) void move(dragId, column.key);
                setDragId(null);
                setOverColumn(null);
              }}
              className={`min-w-[81%] snap-start rounded-2xl border p-3 transition sm:min-w-[45%] lg:min-w-0 ${
                overColumn === column.key
                  ? "border-indigo-400 bg-indigo-50/60 dark:bg-indigo-950/40"
                  : "border-slate-200 bg-slate-100/60 dark:border-slate-800 dark:bg-slate-900/60"
              }`}
              aria-label={column.label}
            >
              <div className="flex items-center justify-between px-1">
                <h2 className="text-sm font-bold uppercase tracking-wide text-slate-600 dark:text-slate-300">{column.label}</h2>
                <span className="chip-neutral">{cards.length}</span>
              </div>

              <ul className="mt-3 space-y-2">
                {cards.length === 0 && (
                  <li className="rounded-xl border border-dashed border-slate-300 p-3 text-center text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400">
                    {s.tracker.dropHint}
                  </li>
                )}
                {cards.map((item) => (
                  <li
                    key={item.id}
                    draggable
                    onDragStart={() => setDragId(item.id)}
                    onDragEnd={() => {
                      setDragId(null);
                      setOverColumn(null);
                    }}
                    className="card cursor-grab p-3 active:cursor-grabbing"
                  >
                    <Link to={`/jobs/${item.job_id}`} className="text-sm font-semibold text-slate-900 hover:underline dark:text-slate-50">
                      {item.job?.title ?? `Job #${item.job_id}`}
                    </Link>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {item.job?.company} · {item.job?.country}
                    </p>
                    <div className="mt-2">
                      <label className="sr-only" htmlFor={`status-${item.id}`}>
                        {s.tracker.moveTo}
                      </label>
                      <select
                        id={`status-${item.id}`}
                        className="input py-1 text-xs"
                        value={item.status}
                        onChange={(event) => void move(item.id, event.target.value)}
                      >
                        {COLUMNS.map((option) => (
                          <option key={option.key} value={option.key}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <button
                      type="button"
                      className="mt-2 text-xs font-semibold text-rose-600 hover:underline dark:text-rose-400"
                      onClick={() => void remove(item.id)}
                    >
                      {s.tracker.remove}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </div>

      <p className="text-xs text-slate-500 dark:text-slate-400">
        Drag and drop works with a mouse. On a phone or with a keyboard, use the dropdown on each card — it is the same action.
      </p>
    </div>
  );
}
