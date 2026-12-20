// Explicit, low-volume production acceptance. Never run in CI or as a keep-alive.
import { chromium, expect } from "@playwright/test";
import { randomBytes } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

if (process.argv[2] !== "--production-demo")
  throw Error("Opt in with --production-demo to run three synthetic scans.");
const site = "https://devguard-x.vercel.app";
const api = "https://devguard-x-api.onrender.com/api";
const browser = await chromium.launch({ channel: "chrome" });
const output = fileURLToPath(
  new URL(`./test-results-local/online-${Date.now()}/`, import.meta.url),
);
mkdirSync(output, { recursive: true });
console.log("Public acceptance directory", output);
const report = { site, api, started: new Date(), scans: [], pageErrors: 0 };
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 980 },
  });
  page.on("pageerror", () => report.pageErrors++);
  // Only idempotent reads retry a reset TCP connection. Never replay a scan.
  const read = (path) =>
    page.request.get(api + path, { maxRetries: 2, timeout: 100000 });
  const health = await read("/health");
  expect(health.status()).toBe(200);
  const { status, mode, ai, revision, accounts, profiles } =
    await health.json();
  report.health = { status, mode, ai, revision, accounts, profiles };
  expect(mode).toBe("demo");
  expect(ai).toBe(false);
  expect(revision).toMatch(/^[0-9a-f]{40}$/);
  report.home = (await page.goto(site)).status();
  expect(report.home).toBe(200);
  await page.getByText("API connected").waitFor({ timeout: 90000 });
  const choose = page.getByRole("button", { name: "Choose example" });
  await choose.waitFor();
  expect(accounts).toBe(true);
  report.legacyRoute = (await read("/workspace")).status();
  expect(report.legacyRoute).toBe(404);
  report.legacyCredential = (
    await page.request.get(api + "/account", {
      maxRetries: 2,
      headers: { Authorization: "Bearer " + randomBytes(32).toString("hex") },
    })
  ).status();
  expect(report.legacyCredential).toBe(401);
  await expect(page.getByText("Owner sign in")).toHaveCount(0);
  await page.getByRole("link", { name: "Create account" }).click();
  await page.getByLabel("Email address").waitFor();
  await page.screenshot({ path: output + "Register.png", fullPage: true });
  const password = page.getByLabel("Password", { exact: true });
  await expect(password).toHaveAttribute("minlength", "6");
  await password.fill("abcde");
  expect(await password.evaluate((el) => el.validity.tooShort)).toBe(true);
  await password.fill("abcdef");
  expect(await password.evaluate((el) => el.validity.valid)).toBe(true);
  report.passwordBoundary = [5, 6];
  await password.fill("");
  report.registrationForm = true;
  await page.getByRole("link", { name: "Sign in" }).click();
  const config = await (await read("/auth/config")).json();
  expect(config.url).toBe("https://jlqgrflhkamrfgcocjpw.supabase.co");
  // Playwright request exceptions print headers, including the publishable key.
  const settings = await fetch(config.url + "/auth/v1/settings", {
    headers: { apikey: config.key },
    redirect: "error",
    signal: AbortSignal.timeout(20000),
  });
  expect(settings.status).toBe(200);
  const info = await settings.json();
  report.emailProvider = info.external?.email;
  report.emailAutoConfirm = info.mailer_autoconfirm;
  report.signupDisabled = info.disable_signup;
  expect(report.emailProvider).toBe(true);
  expect(report.emailAutoConfirm).toBe(false);
  expect(report.signupDisabled).toBe(false);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByLabel("Email address").waitFor();
  await page.screenshot({ path: output + "Login.png", fullPage: true });
  await page
    .getByLabel("Email address")
    .fill("dgx-invalid-" + randomBytes(8).toString("hex") + "@example.invalid");
  await page
    .getByLabel("Password", { exact: true })
    .fill(randomBytes(24).toString("hex"));
  const login = page.waitForResponse(
    (r) =>
      r.url().startsWith(config.url + "/auth/v1/token") &&
      r.request().method() === "POST",
    { timeout: 30000 },
  );
  await page.getByRole("button", { name: "Sign in" }).click();
  report.invalidLogin = (await login).status();
  expect([400, 401, 422]).toContain(report.invalidLogin);
  await page.getByRole("alert").waitFor();
  await page.getByText("Forgot password?").click();
  await page.getByRole("button", { name: "Send recovery email" }).waitFor();
  report.recoveryForm = true;
  await page.screenshot({ path: output + "Recovery.png", fullPage: true });
  await page.goto(site + "/verify?error_code=otp_expired#error=access_denied");
  await expect(page.getByRole("alert")).toContainText("invalid, expired");
  await expect(page).toHaveURL(site + "/verify");
  await expect(
    page.getByRole("button", { name: "Resend verification email" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({ path: output + "Verify.png", fullPage: true });
  report.expiredCallback =
    "simulated error URL stripped, resend action visible";
  for (const path of ["/account", "/admin"]) {
    const response = await page.request.get(api + path, {
      maxRetries: 2,
      headers: { "X-DevGuard-Session": randomBytes(32).toString("hex") },
    });
    expect(response.status()).toBe(403);
    report[path] = response.status();
  }
  await page.setViewportSize({ width: 1440, height: 980 });
  await page.goto(site);
  await choose.waitFor();
  const denied = await page.request.post(api + "/repositories", {
    headers: { "X-DevGuard-Session": randomBytes(32).toString("hex") },
    data: { url: "https://github.com/pallets/markupsafe" },
  });
  report.anonymousImport = denied.status();
  expect(report.anonymousImport).toBe(403);
  for (const label of ["Seeded", "Improved"]) {
    await choose.click();
    await expect(page.getByLabel("GitHub URL")).toHaveCount(0);
    const started = page.waitForResponse(
      (r) =>
        r.url().startsWith(api + "/repositories/") &&
        r.request().method() === "POST" &&
        r.status() === 202,
    );
    const finished = page.waitForResponse(
      async (r) =>
        r.url().startsWith(api + "/scans/") &&
        /\/scans\/\d+$/.test(r.url()) &&
        r.status() === 200 &&
        !!(await r.json()).finished,
      { timeout: 90000 },
    );
    await page.getByRole("button", { name: label + " scan" }).click();
    const initial = (await (await started).json()).status;
    const result = await (await finished).json();
    const { slug, sha, files, status, executions, release } = result;
    report.scans.push({
      initial,
      slug,
      sha,
      files,
      status,
      executions,
      release,
      selection: result.selection,
      trace: result.trace,
    });
    expect(result.trace.events.map((e) => e.state)).toEqual([
      "Queued",
      "Preparing",
      "Analyzing",
      "Assessing",
      status,
    ]);
    await page.getByText("Scanner coverage").waitFor();
    await expect(
      page.getByText(release.status, { exact: true }).first(),
    ).toBeVisible();
    expect(executions).toHaveLength(3);
    for (const x of executions) expect(x.coverage).toBeTruthy();
    await page.locator("article table, article .empty").first().waitFor();
    await page.screenshot({ path: output + label + ".png", fullPage: true });
    const link = page.url();
    await page.reload();
    await page.getByText("Scanner coverage").waitFor();
    if (label === "Seeded") {
      const other = await browser.newPage();
      await other.goto(link);
      await other.getByText("Record not found.").waitFor();
      report.sessionIsolation = true;
      await other.close();
      await page.getByPlaceholder("Search findings").fill("B101");
      await page
        .locator("summary")
        .filter({ hasText: "Review steps" })
        .first()
        .click();
      await expect(page.getByText(/Use explicit validation/)).toBeVisible();
      report.inlineGuidance = true;
      await page
        .getByText(/B101 ·/)
        .first()
        .click();
      await page.getByText("Show local guidance").click();
      await page.getByText("Local guidance", { exact: true }).waitFor();
      report.localGuidance = true;
      await page.goto(link);
      const comparison = page.waitForResponse(
        async (r) =>
          r.url().startsWith(api + "/scans/") &&
          r.url().endsWith("/comparison") &&
          r.status() === 200 &&
          !!(await r.json()),
        { timeout: 90000 },
      );
      await page.getByRole("button", { name: "Repeat scan" }).click();
      report.comparison = await (await comparison).json();
      await page.getByText(/resolved fingerprints/).waitFor();
      expect(report.comparison.current_sha).toBe(sha);
      expect(report.comparison.previous_sha).toBe(sha);
      expect(report.comparison.persistent).toBeGreaterThan(0);
      await page.screenshot({
        path: output + "Comparison.png",
        fullPage: true,
      });
    }
    await page.goto(site + "/history");
    await page.getByText(slug, { exact: true }).first().waitFor();
    await page.goto(site);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByText("synthetic/improved").first().waitFor();
  report.mobileWidth = await page.evaluate(() => document.body.scrollWidth);
  expect(report.mobileWidth).toBeLessThanOrEqual(390);
  await page.screenshot({ path: output + "Mobile.png", fullPage: true });
  await page.getByRole("button", { name: "Menu" }).click();
  await page.locator("nav").getByText("Release readiness").click();
  await page.getByText("synthetic/improved").first().waitFor();
  report.mobileNavigation = true;
  expect(report.pageErrors).toBe(0);
  report.finished = new Date();
  console.log(
    "Production demo passed",
    report.scans.map((s) => [
      s.slug,
      s.status,
      s.release.status,
      s.release.scores.Overall,
    ]),
  );
} catch (error) {
  // Do not print request headers, form contents or provider error payloads.
  const line = error.stack?.match(/online-check\.mjs:\d+/)?.[0];
  const reason = error.cause?.code ?? error.code ?? error.name;
  console.error("Production check failed", reason, line);
  process.exitCode = 1;
} finally {
  writeFileSync(output + "online.json", JSON.stringify(report, null, 2) + "\n");
  await browser.close();
}
