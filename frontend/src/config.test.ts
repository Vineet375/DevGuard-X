import { describe, test, expect, vi, afterEach } from "vitest";
import { resolveApi, endpoint } from "./config";
import { api } from "./data";
const production = "devguard-x.vercel.app";
describe("API configuration", () => {
  test("only local pages default to the local API", () => {
    expect(resolveApi("", "127.0.0.1").base).toBe("http://127.0.0.1:8000");
    expect(resolveApi(undefined, production).error).toMatch(
      /VITE_API_BASE_URL/,
    );
  });
  test.each([
    "https://example.onrender.com/",
    "https://example.onrender.com/api/",
  ])("normalizes %s", (url) => {
    expect(resolveApi(url, production).base).toBe(
      "https://example.onrender.com",
    );
  });
  test.each([
    "http://localhost:8000",
    "http://example.org",
    "https://user@example.com",
    "https://example.com/?x",
    "/api",
    "https://example.net/docs",
  ])("rejects %s on Vercel", (url) => {
    expect(resolveApi(url, production).base).toBe("");
  });
});
const original = { ...endpoint };
afterEach(() => {
  vi.unstubAllGlobals();
  Object.assign(endpoint, original);
});
test("missing public configuration makes no requests", async () => {
  Object.assign(endpoint, resolveApi(undefined, production));
  const spy = vi.fn();
  vi.stubGlobal("fetch", spy);
  await expect(api("/dashboard")).rejects.toThrow(/Backend not configured/);
  expect(spy).not.toHaveBeenCalled();
});
test("network and proxy errors are explicit", async () => {
  Object.assign(endpoint, resolveApi("https://example.org", production));
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockResolvedValueOnce(new Response("<html/>")),
  );
  await expect(api("/health")).rejects.toThrow(/Cannot reach/);
  await expect(api("/health")).rejects.toThrow(/unexpected response/);
});
