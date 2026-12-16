import { useState, useEffect } from "react";
export interface Release {
  status: string;
  scores: Record<string, number | null>;
  counts: Record<string, number>;
  checks: { category: string; status: string; reason: string }[];
}
export interface Scan {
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
export const base = "http://127.0.0.1:8000";
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const res = await fetch(base + "/api" + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: JSON.stringify(body),
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json();
  if (!res.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check your input and retry.",
    );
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
