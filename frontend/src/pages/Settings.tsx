import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import { Badge, ErrorBox, Modal } from "../components/ui";
import { s } from "../strings";

export default function Settings() {
  const { user, setUser, signOut, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState(user?.name ?? "");
  const [countries, setCountries] = useState((user?.target_countries ?? []).join(", "));
  const [roles, setRoles] = useState((user?.target_roles ?? []).join(", "));
  const [years, setYears] = useState(String(user?.exp_years ?? 0));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [market, setMarket] = useState<{
    feed: string | null; commit: string; fetched_at: string | null; count: number; active_in_db?: number; note: string;
  } | null>(null);
  const [marketBusy, setMarketBusy] = useState(false);
  const [marketMsg, setMarketMsg] = useState("");
  const [confirmText, setConfirmText] = useState("");
  const [meta, setMeta] = useState<{
    llm_enabled: boolean;
    embedding_provider: string;
    version: string;
    ranker?: { active: string; metrics?: { ndcg_at_10?: number; synthetic?: boolean } };
  } | null>(null);

  useEffect(() => {
    api
      .meta()
      .then((data) =>
        setMeta({
          llm_enabled: data.llm_enabled,
          embedding_provider: data.embedding_provider,
          version: data.version,
          ranker: data.ranker,
        }),
      )
      .catch(() => setMeta(null));
    api.marketInfo().then(setMarket).catch(() => setMarket(null));
  }, []);

  async function refreshFeed() {
    setMarketBusy(true);
    setMarketMsg("");
    try {
      const result = await api.refreshMarket();
      setMarketMsg(result.ok ? `Refreshed: ${result.count} live postings.` : `Feed unreachable (${result.reason}). Keeping the bundled snapshot.`);
      setMarket(await api.marketInfo());
    } catch (err) {
      setMarketMsg(err instanceof ApiError ? err.message : "Refresh failed.");
    } finally {
      setMarketBusy(false);
    }
  }

  useEffect(() => {
    if (user) {
      setName(user.name);
      setCountries(user.target_countries.join(", "));
      setRoles(user.target_roles.join(", "));
      setYears(String(user.exp_years));
    }
  }, [user]);

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const updated = await api.updateProfile({
        name,
        target_countries: countries.split(",").map((item) => item.trim()).filter(Boolean),
        target_roles: roles.split(",").map((item) => item.trim()).filter(Boolean),
        exp_years: Number(years || 0),
      });
      setUser(updated);
      setNotice(s.settings.saved);
      await refreshUser();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save your profile.");
    } finally {
      setBusy(false);
    }
  }

  async function deleteAccount() {
    setBusy(true);
    setError("");
    try {
      await api.deleteAccount();
      signOut();
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete your data.");
      setBusy(false);
    }
  }

  if (!user) return null;

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{s.settings.title}</h1>
        <p className="muted mt-1">{s.settings.subtitle}</p>
      </header>

      {error && <ErrorBox message={error} />}
      {notice && (
        <p className="rounded-xl bg-emerald-50 px-4 py-2 text-sm text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200">{notice}</p>
      )}

      <section className="card p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="section-title">{s.settings.profile}</h2>
          <div className="flex gap-2">
            <Badge tone="indigo">{user.role}</Badge>
            <Badge>{user.email}</Badge>
          </div>
        </div>
        <form className="mt-4 grid gap-3 sm:grid-cols-2" onSubmit={save}>
          <div>
            <label className="label" htmlFor="name">
              {s.auth.name}
            </label>
            <input id="name" className="input" value={name} onChange={(event) => setName(event.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="years">
              {s.settings.years}
            </label>
            <input
              id="years"
              type="number"
              min={0}
              max={60}
              step={0.5}
              className="input"
              value={years}
              onChange={(event) => setYears(event.target.value)}
            />
          </div>
          <div>
            <label className="label" htmlFor="countries">
              {s.settings.countries}
            </label>
            <input id="countries" className="input" value={countries} onChange={(event) => setCountries(event.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="roles">
              {s.settings.roles}
            </label>
            <input id="roles" className="input" value={roles} onChange={(event) => setRoles(event.target.value)} />
          </div>
          <div className="sm:col-span-2">
            <button type="submit" className="btn-primary" disabled={busy}>
              {busy ? "Saving…" : s.settings.save}
            </button>
          </div>
        </form>
      </section>

      <section className="card p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="section-title">Real postings feed</h2>
          <button type="button" className="btn-ghost text-xs" onClick={refreshFeed} disabled={marketBusy}>
            {marketBusy ? "Refreshing…" : "Refresh from source"}
          </button>
        </div>
        <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
          <div>
            <dt className="label">Source</dt>
            <dd className="break-all">{market?.feed ?? "—"}</dd>
          </div>
          <div>
            <dt className="label">Live postings</dt>
            <dd>
              {market?.active_in_db ?? market?.count ?? 0} open roles{" "}
              <Badge tone="green">real apply links</Badge>
            </dd>
          </div>
          <div>
            <dt className="label">Snapshot</dt>
            <dd>
              {market?.fetched_at ? new Date(market.fetched_at).toLocaleString() : "—"}{" "}
              <span className="text-xs text-slate-500 dark:text-slate-400">commit {market?.commit || "—"}</span>
            </dd>
          </div>
          <div>
            <dt className="label">How it is used</dt>
            <dd className="text-xs">{market?.note ?? "Each row keeps the employer's own apply URL."}</dd>
          </div>
        </dl>
        {marketMsg && (
          <p className="mt-3 rounded-lg bg-slate-100 px-3 py-2 text-xs text-slate-700 dark:bg-slate-800 dark:text-slate-200">
            {marketMsg}
          </p>
        )}
      </section>

      <section className="card p-5">
        <h2 className="section-title">About this build</h2>
        <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
          <div>
            <dt className="label">Version</dt>
            <dd>{meta?.version ?? "—"}</dd>
          </div>
          <div>
            <dt className="label">Matching</dt>
            <dd>TF-IDF + weighted rules (0.35 semantic, 0.25 skills, 0.15 experience, 0.15 education, 0.10 location)</dd>
          </div>
          <div>
            <dt className="label">Embeddings</dt>
            <dd>{meta?.embedding_provider ?? "tfidf"}</dd>
          </div>
          <div>
            <dt className="label">LLM wording</dt>
            <dd>{meta?.llm_enabled ? "enabled" : "off — templates used"}</dd>
          </div>
          <div>
            <dt className="label">Ranker</dt>
            <dd>
              {meta?.ranker?.active === "xgboost"
                ? `XGBoost rank:pairwise (NDCG@10 ${meta.ranker.metrics?.ndcg_at_10 ?? "—"}, synthetic labels)`
                : "weighted rules (0.85 match + 0.07 recency + 0.05 salary + 0.03 trust)"}
            </dd>
          </div>
        </dl>
      </section>

      <section className="card border-rose-200 p-5 dark:border-rose-900">
        <h2 className="section-title text-rose-700 dark:text-rose-300">{s.settings.danger}</h2>
        <p className="muted mt-1">{s.settings.dangerBody}</p>
        <button type="button" className="btn-danger mt-3" onClick={() => setConfirmOpen(true)}>
          {s.settings.deleteAccount}
        </button>
      </section>

      <Modal open={confirmOpen} title={s.settings.danger} onClose={() => setConfirmOpen(false)}>
        <p className="text-sm text-slate-600 dark:text-slate-300">{s.settings.confirmDelete}</p>
        <input
          className="input mt-3"
          value={confirmText}
          onChange={(event) => setConfirmText(event.target.value)}
          aria-label={s.settings.confirmDelete}
          placeholder="DELETE"
        />
        <div className="mt-4 flex gap-2">
          <button type="button" className="btn-ghost" onClick={() => setConfirmOpen(false)}>
            Cancel
          </button>
          <button
            type="button"
            className="btn-danger"
            disabled={confirmText !== "DELETE" || busy}
            onClick={() => void deleteAccount()}
          >
            {busy ? "Deleting…" : s.settings.deleteAccount}
          </button>
        </div>
      </Modal>
    </div>
  );
}
