import { useCallback, useEffect, useState } from "react";
import { api, ApiError, Job, JobPage } from "../api";
import { JobCard } from "../components/JobCard";
import { EmptyState, ErrorBox, Spinner } from "../components/ui";
import { s } from "../strings";

export default function Jobs() {
  const [page, setPage] = useState<JobPage | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [countries, setCountries] = useState<string[]>([]);
  const [filters, setFilters] = useState({
    role: "",
    country: "",
    remote: false,
    visa: false,
    experience: "",
    salary: "",
    realOnly: false,
    page: 1,
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.jobs({
        role: filters.role || undefined,
        country: filters.country || undefined,
        remote: filters.remote ? true : undefined,
        visa: filters.visa ? true : undefined,
        experience: filters.experience || undefined,
        salary: filters.salary || undefined,
        real_only: filters.realOnly ? true : undefined,
        page: filters.page,
        page_size: 12,
      });
      setPage(data);
      setJobs(data.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load jobs.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    api
      .facets()
      .then((data) => setCountries(data.countries))
      .catch(() => setCountries([]));
  }, []);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.jobs.title}</h1>
        <p className="muted mt-1">{s.jobs.subtitle}</p>
      </header>

      <section className="card grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
        <div>
          <label className="label" htmlFor="role">
            {s.jobs.search}
          </label>
          <input
            id="role"
            className="input"
            value={filters.role}
            onChange={(event) => setFilters({ ...filters, role: event.target.value, page: 1 })}
            placeholder="Backend, Data Analyst…"
          />
        </div>
        <div>
          <label className="label" htmlFor="country">
            {s.jobs.country}
          </label>
          <select
            id="country"
            className="input"
            value={filters.country}
            onChange={(event) => setFilters({ ...filters, country: event.target.value, page: 1 })}
          >
            <option value="">{s.matches.all}</option>
            {countries.map((country) => (
              <option key={country} value={country}>
                {country}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="experience">
            {s.jobs.experience}
          </label>
          <input
            id="experience"
            type="number"
            min={0}
            max={50}
            className="input"
            value={filters.experience}
            onChange={(event) => setFilters({ ...filters, experience: event.target.value, page: 1 })}
            placeholder="Any"
          />
        </div>
        <div>
          <label className="label" htmlFor="salary">
            {s.jobs.salary}
          </label>
          <input
            id="salary"
            type="number"
            min={0}
            className="input"
            value={filters.salary}
            onChange={(event) => setFilters({ ...filters, salary: event.target.value, page: 1 })}
            placeholder="Any"
          />
        </div>
        <div className="flex items-end gap-4 sm:col-span-2">
          <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200">
            <input
              type="checkbox"
              className="h-4 w-4 rounded border-slate-300 text-indigo-600"
              checked={filters.remote}
              onChange={(event) => setFilters({ ...filters, remote: event.target.checked, page: 1 })}
            />
            {s.jobs.remote}
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200">
            <input
              type="checkbox"
              className="h-4 w-4 rounded border-slate-300 text-indigo-600"
              checked={filters.visa}
              onChange={(event) => setFilters({ ...filters, visa: event.target.checked, page: 1 })}
            />
            {s.jobs.visa}
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-200">
            <input
              type="checkbox"
              className="h-4 w-4 rounded border-slate-300 text-indigo-600"
              checked={filters.realOnly}
              onChange={(event) => setFilters({ ...filters, realOnly: event.target.checked, page: 1 })}
            />
            {s.jobs.realOnly}
          </label>
        </div>
      </section>

      {error && <ErrorBox message={error} onRetry={load} />}
      {loading ? (
        <Spinner />
      ) : jobs.length === 0 ? (
        <EmptyState title={s.jobs.empty} />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {jobs.map((job) => (
            <JobCard key={job.id} job={job} showMatch={typeof job.match_score === "number"} />
          ))}
        </div>
      )}

      {page && page.pages > 1 && (
        <nav className="flex items-center justify-center gap-3" aria-label="Pagination">
          <button
            type="button"
            className="btn-ghost"
            disabled={filters.page <= 1}
            onClick={() => setFilters({ ...filters, page: filters.page - 1 })}
          >
            {s.jobs.prev}
          </button>
          <span className="text-sm text-slate-600 dark:text-slate-300">
            {s.jobs.page} {page.page} {s.jobs.of} {page.pages} · {page.total} jobs
          </span>
          <button
            type="button"
            className="btn-ghost"
            disabled={filters.page >= page.pages}
            onClick={() => setFilters({ ...filters, page: filters.page + 1 })}
          >
            {s.jobs.next}
          </button>
        </nav>
      )}
    </div>
  );
}
