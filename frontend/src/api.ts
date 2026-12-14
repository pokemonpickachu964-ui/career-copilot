/* Every network call lives here. Only relative "/api/..." URLs. */

/* Storage rules:
   - memory is the source of truth for this page load (always the freshest value);
   - localStorage only bootstraps the session once and keeps it across reloads.
   Some embedded/third-party frames can read an old value but silently refuse writes. If we read
   localStorage first, those frames keep sending a dead access token forever, so the API returns
   401 and the refresh loop never fixes it. Memory first removes that whole failure mode. */
const memoryStore = new Map<string, string>();
let hydrated = false;

function hydrate(): void {
  if (hydrated) return;
  hydrated = true;
  try {
    for (const key of ["cc.access", "cc.refresh", "cc.session"]) {
      const value = window.localStorage.getItem(key);
      if (value) memoryStore.set(key, value);
    }
  } catch {
    /* storage unavailable: the in-memory session still works for this tab */
  }
}

export const storage = {
  get(key: string): string | null {
    hydrate();
    return memoryStore.get(key) ?? null;
  },
  set(key: string, value: string): void {
    hydrate();
    memoryStore.set(key, value);
    try {
      window.localStorage.setItem(key, value);
    } catch {
      /* private mode or partitioned storage: memory keeps this tab working */
    }
  },
  remove(key: string): void {
    hydrate();
    memoryStore.delete(key);
    try {
      window.localStorage.removeItem(key);
    } catch {
      /* ignore */
    }
  },
};

const ACCESS = "cc.access";
const REFRESH = "cc.refresh";

export type Role = "jobseeker" | "recruiter" | "admin";

export interface User {
  id: number;
  name: string;
  email: string;
  role: Role;
  locale: string;
  target_countries: string[];
  target_roles: string[];
  exp_years: number;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

const SESSION = "cc.session";

export const tokens = {
  access: () => storage.get(ACCESS),
  refresh: () => storage.get(REFRESH),
  save(access: string, refresh: string) {
    storage.set(ACCESS, access);
    storage.set(REFRESH, refresh);
    storage.remove(SESSION);
  },
  clear() {
    storage.remove(ACCESS);
    storage.remove(REFRESH);
  },
  markExpired() {
    storage.set(SESSION, "expired");
  },
  takeExpiredNotice(): boolean {
    const expired = storage.get(SESSION) === "expired";
    storage.remove(SESSION);
    return expired;
  },
};

let refreshing: Promise<boolean> | null = null;

async function tryRefresh(): Promise<boolean> {
  const refresh_token = tokens.refresh();
  if (!refresh_token) return false;
  if (!refreshing) {
    refreshing = fetch("/api/v1/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token }),
    })
      .then(async (res) => {
        if (!res.ok) return false;
        const data = await res.json();
        tokens.save(data.access_token, data.refresh_token);
        return true;
      })
      .catch(() => false)
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

async function raw<T>(path: string, init: RequestInit, retry = true): Promise<T> {
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const access = tokens.access();
  if (access) {
    headers.set("Authorization", `Bearer ${access}`);
    // Some preview proxies/iframes drop unknown request headers; a second carrier costs 40 bytes.
    headers.set("X-Access-Token", access);
  }
  const response = await fetch(`/api${path}`, { ...init, headers });
  if (response.status === 401) {
    if (retry && tokens.refresh() && (await tryRefresh())) return raw<T>(path, init, false);
    // Either there is no refresh token, or the retried request was still rejected: end the session
    // once and send the user to the sign-in page instead of looping on 401s.
    tokens.clear();
    tokens.markExpired();
    window.dispatchEvent(new Event("cc:signed-out"));
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = body.detail || body.title || detail;
    } catch {
      /* non-JSON error */
    }
    throw new ApiError(response.status, detail);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

function get<T>(path: string) {
  return raw<T>(path, { method: "GET" });
}
function post<T>(path: string, body?: unknown) {
  return raw<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });
}
function patch<T>(path: string, body: unknown) {
  return raw<T>(path, { method: "PATCH", body: JSON.stringify(body) });
}
function del<T>(path: string) {
  return raw<T>(path, { method: "DELETE" });
}

/* ------------------------------ types ------------------------------ */
export interface ParsedResume {
  contact: { name: string; email: string; phone: string; links: string[]; location: string };
  summary: string;
  experience: { title: string; company: string; months: number; bullets: string[]; period?: string }[];
  education: { degree: string; line: string; year: string }[];
  skills: string[];
  projects: { name: string; detail: string[] }[];
  certifications: string[];
  achievements: string[];
  total_months_experience: number;
  total_years_experience: number;
  sections_found: string[];
  confidence: Record<string, number>;
  word_count: number;
}

export interface ResumeSummary {
  id: number;
  filename: string;
  ats_score: number;
  uploaded_at: string | null;
}

export interface SubScore {
  label: string;
  score: number;
  max: number;
  findings: { line: string; impact: number; fix: string; part: string }[];
}

export interface AtsReport {
  score: number;
  verdict: string;
  sub_scores: Record<string, SubScore>;
  fixes: { line: string; impact: number; fix: string; part: string }[];
  ats_text: string;
  keyword_match: { have: string[]; missing: string[] };
  target_role: string;
  jobs_compared: number;
}

export interface Job {
  id: number;
  source: string;
  title: string;
  company: string;
  location: string;
  country: string;
  is_remote: boolean;
  visa_sponsorship: boolean;
  salary_min: number | null;
  salary_max: number | null;
  currency: string;
  jd_text: string;
  skills: string[];
  min_exp_years: number;
  education: string;
  url: string;
  posted_at: string | null;
  is_sample: boolean;
  is_live: boolean;
  host?: string;
  detail_level: "full" | "title";
  match_score?: number;
  matched_skills?: string[];
  missing_skills?: string[];
  breakdown?: Record<string, number>;
  rank_score?: number;
  rank_parts?: Record<string, number>;
  explain?: Explain;
}

export interface Explain {
  job_id: number;
  match_score: number;
  weights: Record<string, number>;
  points: Record<string, number>;
  reasons: string[];
  gaps: string[];
  matched_skills: string[];
  missing_skills: string[];
}

export interface JobPage {
  items: Job[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface MatchPage {
  items: Job[];
  count: number;
  needs_resume: boolean;
  message?: string;
}

export interface MatchSummary {
  count: number;
  live_count?: number;
  sample_count?: number;
  average: number;
  above_70: number;
  above_50: number;
  best: { job_id: number; title: string; score: number } | null;
}

export interface RoadmapItem {
  skill: string;
  prevalence: number;
  why: string;
  course_url: string;
  eta_weeks: number;
  project_idea: string;
}

export interface Roadmap {
  roadmap_id?: number;
  target_role: string;
  jobs_analysed: number;
  have_skills: string[];
  top_missing_skills: RoadmapItem[];
  score_delta_estimate: { avg_gain: number; jobs_above_70_gain: number };
  timeline: { phase: number; label: string; skills: string[]; weeks: number }[];
  llm_provider: string;
}

export interface Simulation {
  baseline_avg: number;
  simulated_avg: number;
  delta: number;
  baseline_above_70: number;
  simulated_above_70: number;
  added_skills: string[];
  known_skills: string[];
  unknown_skills: string[];
  per_job: { job_id: number; before: number; after: number }[];
}

export interface Application {
  id: number;
  job_id: number;
  status: "saved" | "applied" | "interview" | "offer" | "rejected";
  created_at: string | null;
  updated_at: string | null;
  job: Job | null;
}

export interface Analytics {
  applications: { total: number; funnel: { status: string; count: number }[] };
  resumes: { count: number; latest_score: number; scores: { id: number; filename: string; score: number; uploaded_at: string | null }[] };
  matches: { count: number; average: number; best: number; above_70: number; distribution: { range: string; count: number }[] };
  activity: { feedback_total: number; last_7_days: number; by_action: { action: string; count: number }[] };
  top_missing_skills: { skill: string; jobs: number }[];
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Meta {
  app: string;
  version: string;
  demo_mode: boolean;
  llm_enabled: boolean;
  embedding_provider: string;
  ranker?: {
    active: string;
    fallback: string;
    metrics?: { ndcg_at_10?: number; weighted_baseline_ndcg_at_10?: number; synthetic?: boolean };
  };
  demo_accounts: { role: string; email: string }[];
}

export interface Candidate {
  candidate_id: number;
  name: string;
  email: string;
  years_experience: number;
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  ats_score: number | null;
  resume_id: number | null;
  location: string;
}

/* ---------------------------- endpoints ---------------------------- */
export const api = {
  health: () => get<{ app: string; status: string; pid: number }>("/health"),
  meta: () => get<Meta>("/meta"),
  metrics: () => get<Record<string, unknown>>("/metrics"),

  demo: (role: Role) => post<AuthResponse>("/v1/auth/demo", { role }),
  login: (email: string, password: string) => post<AuthResponse>("/v1/auth/login", { email, password }),
  register: (name: string, email: string, password: string, role: Role) =>
    post<AuthResponse>("/v1/auth/register", { name, email, password, role }),
  me: () => get<User>("/v1/auth/me"),
  updateProfile: (patchBody: Partial<Pick<User, "name" | "locale" | "target_countries" | "target_roles" | "exp_years">>) =>
    patch<User>("/v1/auth/me", patchBody),
  deleteAccount: () => del<{ deleted: boolean }>("/v1/auth/account"),

  resumes: () => get<ResumeSummary[]>("/v1/resumes"),
  uploadResume: (file: File, consent: boolean) => {
    const form = new FormData();
    form.append("file", file);
    form.append("consent", String(consent));
    return raw<{ resume_id: number; filename: string; parsed: ParsedResume; ats_score: number }>(
      "/v1/resumes/upload",
      { method: "POST", body: form },
    );
  },
  loadSample: (name: string) =>
    post<{ resume_id: number; filename: string; ats_score: number; parsed: ParsedResume }>(
      `/v1/resumes/sample?name=${encodeURIComponent(name)}`,
    ),
  samples: () => get<{ samples: string[] }>("/v1/resumes/samples"),
  parsed: (id: number) =>
    get<{ resume_id: number; filename: string; parsed: ParsedResume; ats_score: number; word_count: number }>(
      `/v1/resumes/${id}/parsed`,
    ),
  saveParsed: (id: number, parsed: Record<string, unknown>) =>
    patch<{ saved: boolean }>(`/v1/resumes/${id}/parsed`, { parsed }),
  atsReport: (id: number, role?: string) =>
    get<AtsReport>(`/v1/resumes/${id}/ats-report${role ? `?role=${encodeURIComponent(role)}` : ""}`),

  jobs: (params: Record<string, string | number | boolean | undefined>) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "" && value !== null) query.set(key, String(value));
    });
    return get<JobPage>(`/v1/jobs?${query.toString()}`);
  },
  facets: () => get<{ countries: string[]; sources: string[]; total: number; remote: number; visa: number }>("/v1/jobs/facets"),
  job: (id: number) => get<Job>(`/v1/jobs/${id}`),
  explain: (id: number) => get<Explain>(`/v1/jobs/${id}/explain`),
  syncJobs: () => post<{ report: Record<string, { status: string; added: number; updated: number }> }>("/v1/jobs/sync"),

  matches: (params: Record<string, string | number | boolean | undefined> = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "" && value !== null) query.set(key, String(value));
    });
    return get<MatchPage>(`/v1/matches?${query.toString()}`);
  },
  matchSummary: () => get<MatchSummary>("/v1/matches/summary"),
  marketInfo: () =>
    get<{ source: string; feed: string | null; commit: string; fetched_at: string | null; count: number; licence?: string; license?: string; note: string; active_in_db: number }>(
      "/v1/jobs/market/info",
    ),
  refreshMarket: () =>
    post<{ ok: boolean; reason?: string; added?: number; count?: number; fetched_at?: string | null; active_in_db?: number }>(
      "/v1/jobs/market/refresh",
    ),
  recompute: () => post<{ recomputed: number }>("/v1/matches/recompute"),

  roadmap: (target_role: string) => post<Roadmap>("/v1/gap/roadmap", { target_role }),
  simulate: (skills: string[]) => post<Simulation>("/v1/gap/simulate", { skills }),
  suggestions: (role?: string) =>
    get<{ target_role: string; skills: { skill: string; prevalence: number; have: boolean }[]; have: string[] }>(
      `/v1/gap/suggestions${role ? `?role=${encodeURIComponent(role)}` : ""}`,
    ),

  applications: () => get<{ items: Application[]; statuses: string[] }>("/v1/applications"),
  saveApplication: (job_id: number, status = "saved") => post<Application>("/v1/applications", { job_id, status }),
  updateApplication: (id: number, status: string) => patch<Application>(`/v1/applications/${id}`, { status }),
  deleteApplication: (id: number) => del<{ deleted: boolean }>(`/v1/applications/${id}`),
  feedback: (job_id: number, action: "view" | "save" | "apply" | "dismiss") =>
    post<{ saved: boolean }>("/v1/feedback", { job_id, action }),

  analytics: () => get<Analytics>("/v1/analytics/me"),

  recruiterJobs: () => get<{ items: Job[]; count: number }>("/v1/recruiter/jobs"),
  createJob: (body: Record<string, unknown>) => post<{ job: Job; rematched: number }>("/v1/recruiter/jobs", body),
  candidates: (jobId: number) =>
    get<{ job: Job; items: Candidate[]; count: number }>(`/v1/recruiter/jobs/${jobId}/candidates`),
};
