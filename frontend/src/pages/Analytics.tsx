import { useEffect, useState } from "react";
import { Bar as RBar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, Analytics as AnalyticsType, ApiError } from "../api";
import { EmptyState, ErrorBox, Spinner, Stat } from "../components/ui";
import { s } from "../strings";

const COLOURS = ["#6366f1", "#0ea5e9", "#f59e0b", "#10b981", "#ef4444"];

export default function Analytics() {
  const [data, setData] = useState<AnalyticsType | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .analytics()
      .then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load analytics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner />;
  if (error) return <ErrorBox message={error} />;
  if (!data) return null;

  const funnel = data.applications.funnel.map((row) => ({ name: row.status, count: row.count }));
  const histogram = data.matches.distribution.map((row) => ({ name: row.range, count: row.count }));

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.analytics.title}</h1>
        <p className="muted mt-1">{s.analytics.subtitle}</p>
      </header>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Applications" value={data.applications.total} />
        <Stat label="Jobs scored" value={data.matches.count} hint={`average ${data.matches.average}%`} />
        <Stat label="Above 70%" value={data.matches.above_70} />
        <Stat label="Latest ATS score" value={`${data.resumes.latest_score}`} hint={`${data.resumes.count} resume(s)`} />
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="section-title">{s.analytics.funnel}</h2>
          {funnel.every((row) => row.count === 0) ? (
            <p className="muted mt-3">{s.analytics.noData}</p>
          ) : (
            <div className="mt-3 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={funnel}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <RBar dataKey="count" radius={[6, 6, 0, 0]}>
                    {funnel.map((row, index) => (
                      <Cell key={row.name} fill={COLOURS[index % COLOURS.length]} />
                    ))}
                  </RBar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card p-5">
          <h2 className="section-title">{s.analytics.distribution}</h2>
          {histogram.length === 0 ? (
            <p className="muted mt-3">{s.analytics.noData}</p>
          ) : (
            <div className="mt-3 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={histogram}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <RBar dataKey="count" fill="#6366f1" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="section-title">{s.analytics.activity}</h2>
          <p className="muted mt-1">
            {s.analytics.last7}: {data.activity.last_7_days} · total {data.activity.feedback_total}
          </p>
          <ul className="mt-3 space-y-2 text-sm">
            {data.activity.by_action.map((row) => (
              <li key={row.action} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800">
                <span className="capitalize">{row.action}</span>
                <span className="font-semibold tabular-nums">{row.count}</span>
              </li>
            ))}
            {data.activity.by_action.length === 0 && <li className="muted">No events yet.</li>}
          </ul>
        </div>

        <div className="card p-5">
          <h2 className="section-title">{s.analytics.missing}</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {data.top_missing_skills.map((row) => (
              <li key={row.skill} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800">
                <span>{row.skill}</span>
                <span className="font-semibold tabular-nums">{row.jobs} jobs</span>
              </li>
            ))}
            {data.top_missing_skills.length === 0 && <li className="muted">{s.analytics.noData}</li>}
          </ul>
        </div>
      </section>

      <section className="card p-5">
        <h2 className="section-title">{s.analytics.atsHistory}</h2>
        {data.resumes.scores.length === 0 ? (
          <EmptyState title="No resumes yet" />
        ) : (
          <ul className="mt-3 space-y-2 text-sm">
            {data.resumes.scores.map((row) => (
              <li key={row.id} className="flex items-center justify-between gap-3 rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800">
                <span className="truncate">{row.filename}</span>
                <span className="font-semibold tabular-nums">{row.score}/100</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
