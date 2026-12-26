import { useState, useEffect } from "react";
import { endpoint, visitorKey } from "./config";
export interface Release {
  status: string;
  scores: Record<string, number | null>;
  counts: Record<string, number>;
  checks: { category: string; status: string; reason: string }[];
}
export type Profile = "full" | "application" | "tests" | "fixtures";
export type Revision = { saved?: boolean; branch?: string; commit?: string };
export interface Proposal {
  id: number;
  slug: string;
  status: string;
  created: string;
  decided: string | null;
}
export interface Scan {
  remote?: {
    attempt: number;
    scanner_version: string;
    expires: string;
    claimed: string | null;
    failure: string | null;
    digest: string | null;
    revision: string;
  } | null;
  trace?: {
    github_id: string | null;
    environment: string;
    events: { state: string; at: string }[];
    discovery: {
      files: number;
      non_python: number;
      extensions: Record<string, number>;
    } | null;
  } | null;
  selection?: {
    profile: Profile;
    config: string;
    excluded: number | null;
    inventory: {
      declarations?: number;
      unresolved?: number;
      manifests: number;
      pins: number;
      reasons: Record<string, number>;
    } | null;
  } | null;
  id: number;
  repo_id: number;
  slug: string;
  sha: string;
  branch: string;
  started: string;
  finished: string | null;
  status: string;
  error: string | null;
  files: number;
  release: Release | null;
  executions?: {
    scanner: string;
    version: string;
    seconds: number;
    status: string;
    detail: string;
    coverage?: {
      state: string;
      eligible: number;
      analysed: number;
      skipped: number;
      findings: number;
      units: string;
      source: string | null;
      checked: string | null;
    } | null;
  }[];
}
export interface Repo {
  metadata_only?: boolean;
  info?: {
    details: {
      description: string;
      default_branch: string;
      tip: string;
      github_id: string;
      discovery?: { files: number; python: number } | null;
      updated: string;
      visibility: string;
      language: string | null;
      refreshed: string;
    };
  } | null;
  id: number;
  slug: string;
  sha: string;
  branch: string;
  demo: string | null;
  url: string | null;
  latest: Scan | null;
}
export interface Finding {
  id: number;
  scan_id: number;
  title: string;
  rule: string;
  description: string;
  severity: string;
  confidence: string | null;
  scanner: string;
  category: string;
  path: string;
  line: number;
  reference: string | null;
  fixes: string[] | null;
  evidence: string;
  fingerprint: string;
}
export interface Dashboard {
  repositories: number;
  scans: number;
  recent: Scan[];
  latest: Scan[];
  counts: Record<string, number>;
  releases: Record<string, number>;
}
export interface Health {
  ai: boolean;
  accounts?: boolean;
  profiles?: boolean;
  independent?: boolean;
  mode: "local" | "demo";
  status: "ok";
}
class TemporaryReadFailure extends Error {}

export function retryDelay(path: string, attempt: number, error: unknown) {
  return error instanceof TemporaryReadFailure &&
    /^\/(?:repositories|scans)(?:[/?]|$)/.test(path) &&
    attempt < 2
    ? 2000 * 2 ** attempt
    : null;
}

let demoMode = false;
let accessToken = "";
export function bindSession(token: string) {
  accessToken = token;
}
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  if (endpoint.error) throw Error(endpoint.error);
  const headers = new Headers();
  if (body) headers.set("Content-Type", "application/json");
  if (demoMode && path !== "/health") {
    const key = accessToken;
    if (key) headers.set("Authorization", "Bearer " + key);
    else headers.set("X-DevGuard-Session", visitorKey());
  }
  let res: Response;
  try {
    res = await fetch(endpoint.base + "/api" + path, {
      method,
      headers,
      redirect: "error",
      credentials: "omit",
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(path === "/health" ? 90000 : 60000),
    });
  } catch (e) {
    const Failure = method === "GET" ? TemporaryReadFailure : Error;
    if ((e as Error).name === "TimeoutError")
      throw new Failure(
        "API request timed out. The service may be starting. Retry shortly.",
      );
    throw new Failure(
      "Cannot reach the API. Check the backend address, service status and allowed frontend origin.",
    );
  }
  if (
    res.status === 401 &&
    headers.has("Authorization") &&
    accessToken &&
    headers.get("Authorization") === "Bearer " + accessToken
  )
    window.dispatchEvent(new Event("account-expired"));
  if (method === "GET" && [502, 503, 504].includes(res.status))
    throw new TemporaryReadFailure(
      "The service is temporarily unavailable. Retry shortly.",
    );
  if (res.status === 204) return undefined as T;
  let data;
  try {
    data = await res.json();
  } catch {
    throw Error(
      "The API returned an unexpected response (HTTP " +
        res.status +
        "). Check the backend address and service health.",
    );
  }
  if (!res.ok)
    throw Error(
      typeof data?.detail === "string"
        ? data.detail
        : "API request failed (HTTP " +
            res.status +
            "). Check your input and retry.",
    );
  if (path === "/health") {
    if (data?.status !== "ok" || !["demo", "local"].includes(data.mode))
      throw Error(
        "Unexpected API health response. Verify the backend deployment.",
      );
    demoMode = data.mode === "demo";
  }
  return data;
}
export const active = (s: Scan) =>
  [
    "Pending",
    "Queued",
    "Claimed",
    "Preparing",
    "Running",
    "Analyzing",
    "Downloading",
    "Assessing",
  ].includes(s.status);
export const date = (s: string) =>
  new Date(s).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
export const total = (obj: Record<string, number>) =>
  Object.values(obj).reduce((a, b) => a + b, 0);
export const severity = [
  "Critical",
  "High",
  "Medium",
  "Low",
  "Informational",
  "Unknown",
];
export function blocking(f: Finding) {
  return (
    ["pip-audit", "PyPI"].includes(f.scanner) ||
    (f.scanner === "Bandit" && ["High", "Critical"].includes(f.severity))
  );
}
export function priority(f: Finding) {
  return (blocking(f) ? 0 : severity.length) + severity.indexOf(f.severity);
}
export function filter(
  rows: Finding[],
  q: string,
  filters: Record<string, string>,
) {
  return rows.filter(
    (r) =>
      Object.entries(filters).every(
        ([key, v]) => !v || r[key as keyof Finding] === v,
      ) &&
      [r.title, r.path, r.rule, r.description]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
}
export function useData<T>(path: string, poll?: (data: T) => boolean) {
  const [state, set] = useState<{
    data?: T;
    error?: string;
    retrying?: boolean;
    path: string;
  }>({
    path,
  });
  const [tick, reload] = useState(0);
  useEffect(() => {
    let live = true,
      timer: number,
      failures = 0;
    const load = () => {
      const session = accessToken;
      api<T>(path)
        .then((data) => {
          if (live) {
            failures = 0;
            set({ data, path });
            if (poll?.(data))
              timer = window.setTimeout(
                load,
                path.startsWith("/scans/") &&
                  (data as Scan)?.status === "Queued"
                  ? 4000
                  : 1200,
              );
          }
        })
        .catch((e) => {
          if (!live) return;
          const delay = retryDelay(path, failures, e);
          if (delay === null || session !== accessToken) {
            set({ error: e.message, path });
            return;
          }
          failures++;
          set({ path, retrying: true });
          timer = window.setTimeout(() => {
            if (session === accessToken) load();
            else
              set({
                path,
                error: "Session changed. Refresh to load this view.",
              });
          }, delay);
        });
    };
    load();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [path, tick]);
  return {
    ...(state.path === path ? state : {}),
    retry: () => reload((x) => x + 1),
  };
}

export function timings(s: Scan) {
  const began = s.trace?.events.find((e) =>
    ["Claimed", "Preparing"].includes(e.state),
  )?.at;
  const elapsed = (start: string, end: string) =>
    ((Date.parse(end) - Date.parse(start)) / 1000).toFixed(1) + " s";
  const until = began || s.finished;
  return {
    queue: until ? elapsed(s.started, until) : null,
    processing: began && s.finished ? elapsed(began, s.finished) : null,
  };
}
