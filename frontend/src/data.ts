import { useState, useEffect } from "react";
import { endpoint, visitorKey } from "./config";
export interface Release {
  status: string;
  scores: Record<string, number | null>;
  counts: Record<string, number>;
  checks: { category: string; status: string; reason: string }[];
}
export type Profile = "full" | "application" | "tests" | "fixtures";
export interface Scan {
  selection?: {
    profile: Profile;
    config: string;
    excluded: number | null;
    inventory: {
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
  owner_enabled?: boolean;
  profiles?: boolean;
  mode: "local" | "demo";
  status: "ok";
}
let demoMode = false;
let ownerKey = "";
export function signOut() {
  ownerKey = "";
}
export async function signIn(key: string) {
  if (!demoMode || !/^[a-f0-9]{64}$/.test(key))
    throw Error("Enter a valid owner access key.");
  const { approved } = await api<{ approved: string[] }>(
    "/workspace",
    "GET",
    undefined,
    key,
  );
  ownerKey = key;
  return approved;
}
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
  candidate?: string,
): Promise<T> {
  if (endpoint.error) throw Error(endpoint.error);
  const headers = new Headers();
  if (body) headers.set("Content-Type", "application/json");
  if (demoMode && path !== "/health") {
    const key = candidate || ownerKey;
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
    if ((e as Error).name === "TimeoutError")
      throw Error(
        "API request timed out. The service may be starting. Retry shortly.",
      );
    throw Error(
      "Cannot reach the API. Check the backend address, service status and allowed frontend origin.",
    );
  }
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
export const active = (s: Scan) => ["Pending", "Running"].includes(s.status);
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
  const [state, set] = useState<{ data?: T; error?: string; path: string }>({
    path,
  });
  const [tick, reload] = useState(0);
  useEffect(() => {
    let live = true,
      timer: number;
    const load = () =>
      api<T>(path)
        .then((data) => {
          if (live) {
            set({ data, path });
            if (poll?.(data)) timer = window.setTimeout(load, 1200);
          }
        })
        .catch((e) => live && set({ error: e.message, path }));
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
