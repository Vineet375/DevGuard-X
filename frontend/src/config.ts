/// <reference types="vite/client" />

const local = (host: string) => ["localhost", "127.0.0.1"].includes(host);
export function resolveApi(raw: string | undefined, hostname: string) {
  const input = raw?.trim();
  const isLocal = local(hostname);
  if (!input) {
    if (isLocal) return { base: "http://" + hostname + ":8000", error: "" };
    return {
      base: "",
      error:
        "Backend not configured. Set VITE_API_BASE_URL to the HTTPS API origin and redeploy the frontend.",
    };
  }
  try {
    const url = new URL(input);
    const loopback = isLocal && local(url.hostname);
    if (
      (url.protocol === "https:" || (loopback && url.protocol === "http:")) &&
      (loopback || !local(url.hostname)) &&
      !url.username &&
      !url.password &&
      !url.search &&
      !url.hash &&
      ["/", "/api", "/api/"].includes(url.pathname)
    )
      return { base: url.origin, error: "" };
  } catch {
    /* Never reflect configuration text back to the browser. */
  }
  return {
    base: "",
    error:
      "Invalid VITE_API_BASE_URL. Use the HTTPS API origin without credentials, paths or queries, then redeploy.",
  };
}

export const endpoint = resolveApi(
  import.meta.env.VITE_API_BASE_URL,
  globalThis.location?.hostname ?? "",
);
export const docsUrl = endpoint.base ? endpoint.base + "/docs" : undefined;

let memoryKey: string | undefined;
export function visitorKey() {
  if (memoryKey) return memoryKey;
  const name = "devguard.demo.session";
  try {
    const saved = sessionStorage.getItem(name);
    if (saved && /^[a-f0-9]{64}$/.test(saved)) return (memoryKey = saved);
  } catch {
    /* Storage can be disabled. Keep an in-memory session. */
  }
  memoryKey = Array.from(crypto.getRandomValues(new Uint8Array(32)), (v) =>
    v.toString(16).padStart(2, "0"),
  ).join("");
  try {
    sessionStorage.setItem(name, memoryKey);
  } catch {
    /* Scoped to the page. */
  }
  return memoryKey;
}
