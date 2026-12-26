import { test, expect } from "@playwright/test";
test("production build, demo API and separate sessions", async ({
  page,
  browser,
}) => {
  await page.goto("/repositories");
  await expect(page.getByText("API connected")).toBeVisible();
  await expect(
    page.locator("article").getByText("Public demo", { exact: true }),
  ).toBeVisible();
  await expect(page.getByTitle("API documentation")).toHaveAttribute(
    "href",
    "http://127.0.0.1:18000/docs",
  );
  await page.getByRole("button", { name: "Choose example" }).click();
  await expect(page.getByLabel("GitHub URL")).toHaveCount(0);
  await page.getByText("Seeded scan").click();
  await expect(page.getByText("Scanner coverage")).toBeVisible({
    timeout: 85000,
  });
  const intel = page.getByRole("region", { name: "Release intelligence" });
  await expect(intel.getByText("Deterministic")).toBeVisible();
  await expect(
    intel.getByRole("heading", { name: "Remediation plan" }),
  ).toBeVisible();
  await intel.getByRole("button", { name: /^P0/ }).click();
  await intel.locator("summary").first().click();
  await expect(intel.getByText("How to verify").first()).toBeVisible();
  await intel.getByRole("button", { name: "Mark reviewed" }).click();
  await expect(intel.getByText(/1 of .* reviewed/)).toBeVisible();
  const exported = page.waitForEvent("download");
  await intel.getByRole("button", { name: "Export TXT" }).click();
  expect((await exported).suggestedFilename()).toMatch(
    /^devguard-scan-\d+\.txt$/,
  );
  const link = page.url();
  await page.reload();
  await expect(page.getByText("Scanner coverage")).toBeVisible();
  await expect(intel.getByText(/1 of .* reviewed/)).toBeVisible();
  await intel.locator("summary").filter({ hasText: "B101" }).first().click();
  await expect(
    intel.getByText("Illustrative Python · review before use").first(),
  ).toBeVisible();
  await intel.getByRole("button", { name: "Refresh intelligence" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(intel.getByText(/1 of .* reviewed/)).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.setViewportSize({ width: 1280, height: 800 });
  const other = await browser.newPage();
  await other.goto(link);
  await expect(other.getByText("Record not found.")).toBeVisible();
  await other.close();
  await page.goto("/repositories");
  await expect(page.getByText("synthetic/seeded")).toBeVisible();
  await expect(page.getByRole("button", { name: /Delete/ })).toHaveCount(0);
});

import { verifyReport } from "../check-report.mjs";

test("guest guide, keyboard navigation, gate templates and export parity", async ({
  page,
}) => {
  test.setTimeout(160000);
  await page.goto("/");
  const start = page.getByRole("button", { name: /Try the demo/ });
  await expect(start).toBeVisible({ timeout: 20000 });
  await expect(
    page.getByRole("link", { name: "View GitHub repository" }),
  ).toHaveAttribute("href", "https://github.com/Vineet375/DevGuard-X");
  await expect(page.getByText("Administrator AI pilot")).toHaveCount(0);
  for (const width of [1440, 768, 390]) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
    await page.screenshot({
      path: "test-results-local/guide-" + width + ".png",
      fullPage: true,
    });
  }
  await start.focus();
  await expect(start).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByText("Scanner coverage")).toBeVisible({
    timeout: 90000,
  });
  await page.evaluate(() => {
    const original = URL.createObjectURL.bind(URL);
    URL.createObjectURL = (value) => {
      if (value instanceof Blob)
        document.body.dataset.downloads =
          (document.body.dataset.downloads ?? "") + value.type + "|";
      return original(value);
    };
  });
  const report = await verifyReport(page, "test-results-local/", "Guest");
  expect(await page.locator("body").getAttribute("data-downloads")).toBe(
    "application/json|text/plain;charset=utf-8|",
  );
  expect(report.report.repository).toBe("synthetic/seeded");
  expect(["INCOMPLETE", "BLOCKED"]).toContain(report.report.gate.outcome);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.getByLabel("Policy template").selectOption("quality");
  await expect(page.getByText("Report ready")).toHaveCount(0);
  await page.getByRole("button", { name: "Generate report" }).click();
  await expect(page.locator(".paper")).toContainText("Ruff only");
  await expect(
    page.locator(".paper h2").filter({ hasText: "Quality only" }),
  ).toContainText("PASSED");
  await page.getByLabel("Policy template").selectOption("strict");
  await expect(page.getByLabel("Block new findings")).toBeChecked();
  await page.getByRole("button", { name: "Generate report" }).click();
  await expect(page.locator(".paper")).toContainText("No compatible baseline");
  // Layout stress only. Never publish the simulated page as scan evidence.
  await page
    .locator(".reportTask")
    .first()
    .evaluate((row) => {
      for (let i = 0; i < 40; i++) {
        const copy = row.cloneNode(true) as HTMLElement;
        copy.querySelector("strong")!.textContent =
          "Layout sample " + i + " / " + "deep-path/".repeat(24) + "module.py";
        copy.querySelector("p")!.textContent =
          "Illustrative remediation and verification. ".repeat(14);
        row.parentElement!.insertBefore(copy, row);
      }
    });
  await page.emulateMedia({ media: "print" });
  expect(
    await page
      .locator(".reportTask")
      .evaluateAll((rows) =>
        rows.every((r) => r.scrollWidth <= r.clientWidth + 1),
      ),
  ).toBe(true);
  await page.pdf({
    path: "test-results-local/layout-only.pdf",
    preferCSSPageSize: true,
  });
});

async function fakeAuth(page: import("@playwright/test").Page, suffix = "1") {
  const id = "00000000-0000-4000-8000-00000000000" + suffix;
  const user = {
    id,
    email: "developer@example.invalid",
    app_metadata: {},
    user_metadata:
      suffix === "4" ? { display_name: "New tester", admin: true } : {},
    aud: "authenticated",
    created_at: new Date().toISOString(),
  };
  await page.route(
    "https://jlqgrflhkamrfgcocjpw.supabase.co/auth/v1/**",
    async (r) => {
      const path = new URL(r.request().url()).pathname;
      if (path.endsWith("/logout")) return r.fulfill({ status: 204 });
      if (path.endsWith("/signup")) return r.fulfill({ json: user });
      if (path.endsWith("/resend")) return r.fulfill({ json: {} });
      if (path.endsWith("/recover")) return r.fulfill({ json: {} });
      if (path.endsWith("/user")) return r.fulfill({ json: user });
      return r.fulfill({
        json: {
          user,
          access_token: "test." + id + ".fixture",
          refresh_token: "fixture",
          token_type: "bearer",
          expires_in: 3600,
        },
      });
    },
  );
}
test("registration, verification, recovery and reset forms", async ({
  page,
}) => {
  await fakeAuth(page);
  await page.goto("/register");
  await page.getByLabel("Display name").fill("New tester");
  await page.getByLabel("Email address").fill("developer@example.invalid");
  const pw = page.getByLabel("Password", { exact: true });
  await pw.fill("abcde");
  await expect(pw).toHaveAttribute("minlength", "6");
  expect(
    await pw.evaluate((input: HTMLInputElement) => input.validity.tooShort),
  ).toBe(true);
  await pw.fill("abcdef");
  await expect(page.getByText(/Fair ·/)).toBeVisible();
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByLabel("Email code")).toHaveCount(0);
  await expect(page.getByText(/Click the confirmation link/)).toBeVisible();
  await expect(
    page.getByRole("button", { name: /Resend available/ }),
  ).toBeDisabled();
  await page.goto("/forgot");
  await page.getByLabel("Email address").fill("developer@example.invalid");
  await page.getByRole("button", { name: "Send recovery email" }).click();
  await expect(page.getByText(/check your inbox/)).toBeVisible();
  await page.getByText("Enter recovery code").click();
  await expect(
    page.getByRole("heading", { name: "Choose a new password" }),
  ).toBeVisible();
  await expect(page.getByLabel("Email code")).toBeVisible();
  await page.getByLabel("Email address").fill("developer@example.invalid");
  await page.getByLabel("Email code").fill("123456");
  await expect(page.getByLabel("Email address")).toHaveValue(
    "developer@example.invalid",
  );
  const verified = page.waitForResponse(
    (r) =>
      r.url().endsWith("/auth/v1/verify") && r.request().method() === "POST",
    { timeout: 10000 },
  );
  const account = page.waitForResponse(
    (r) => r.url().endsWith("/api/account") && r.request().method() === "GET",
    { timeout: 12000 },
  );
  await page.getByRole("button", { name: "Verify code" }).click();
  expect((await verified).status()).toBe(200);
  expect((await account).status()).toBe(200);
  await expect(page.getByLabel("Confirm password")).toBeVisible();
  await expect(page.getByLabel("Email code")).toHaveCount(0);
  await page
    .getByLabel("Password", { exact: true })
    .fill("another fixture phrase");
  await page.getByLabel("Confirm password").fill("another fixture phrase");
  await page.getByRole("button", { name: "Update password" }).click();
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
});
test("approved workspace, URL validation and sign-out", async ({ page }) => {
  await fakeAuth(page);
  await page.goto("/");
  await page.getByRole("link", { name: "Sign in" }).click();
  await page.getByLabel("Email address").fill("developer@example.invalid");
  await page
    .getByLabel("Password", { exact: true })
    .fill("only for browser fixtures");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("button", { name: "Add repository" }).click();
  await expect(page.getByText("Seeded scan")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Import pallets/markupsafe" }),
  ).toBeVisible();
  await page.getByLabel("GitHub URL").fill("pallets/markupsafe");
  await page.getByRole("button", { name: "Check eligibility" }).click();
  await expect(page.getByText(/Eligible · Import/)).toBeVisible();
  await page.getByLabel("GitHub URL").fill("https://example.org/org/repo");
  await page.getByRole("button", { name: "Import repository" }).click();
  await expect(page.getByRole("alert")).toContainText("Use https://github.com");
  await page
    .getByLabel("GitHub URL")
    .fill("https://github.com/unapproved/project.git");
  await page.getByRole("button", { name: "Check eligibility" }).click();
  await expect(
    page.getByText(/Metadata only · Import for project/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Import repository" }).click();
  await expect(
    page.getByText("Metadata only · No scan performed"),
  ).toBeVisible();
  await expect(
    page.getByText(/Regular files: 2 · Python files: 1/),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: /Start scan|Scan saved/ }),
  ).toHaveCount(0);
  await page.goto("/repositories");
  await expect(
    page.getByText(/Imported · main .* Metadata only/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Add repository" }).click();
  await page.getByLabel("GitHub URL").fill("example/review");
  await page.getByText("Request a review for source analysis").click();
  await page.getByRole("button", { name: "Request approval" }).click();
  await expect(page.getByText(/example\/review · Pending/)).toBeVisible();
  await page.getByRole("button", { name: "Add repository" }).click();
  if (process.env.DGX_LIVE_QUALITY === "1") {
    await page
      .getByLabel("GitHub URL")
      .fill("https://github.com/pallets/markupsafe");
    await page.getByRole("button", { name: "Import repository" }).click();
    await expect(page.locator("article code").first()).toHaveText(
      /[0-9a-f]{40}/,
      { timeout: 20000 },
    );
    await expect(
      page.getByRole("button", { name: /Scan saved main/ }),
    ).toBeVisible();
    await page.getByLabel("Branch", { exact: true }).fill("main");
    await page.getByLabel("Commit SHA").fill("bad");
    await expect(
      page.getByRole("button", { name: "Start scan" }),
    ).toBeDisabled();
    await page.getByLabel("Commit SHA").clear();
    await page.getByLabel("Source profile").selectOption("application");
    await page.getByRole("button", { name: "Start scan" }).click();
    await expect(page.getByText("Scanner coverage")).toBeVisible({
      timeout: 60000,
    });
    await expect(page.getByText("INCOMPLETE", { exact: true })).toBeVisible();
    await expect(page.getByText(/Profile: application/)).toBeVisible();
    await expect(page.getByText("Execution history")).toBeVisible();
    await expect(
      page.locator(".intel").getByText(/Why incomplete/),
    ).toBeVisible();
    await expect(
      page.locator(".intel").getByRole("button", { name: /Coverage gaps/ }),
    ).toBeVisible();
    await expect(page.getByText("Dependency inventory")).toBeVisible();
    await expect(
      page.getByText("Unsupported", { exact: true }).first(),
    ).toBeVisible();
    await page.getByRole("button", { name: "Repeat scan" }).click();
    await expect(page.getByText(/resolved fingerprints/)).toBeVisible({
      timeout: 40000,
    });
    await expect(page.getByText(/Profile: application/)).toBeVisible();
    await page.getByRole("button", { name: "Repeat scan" }).click();
    await expect(page.getByRole("alert")).toContainText("limit reached");
  } else await page.getByRole("button", { name: "Close", exact: true }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(
    page.getByRole("button", { name: "Choose example" }),
  ).toBeVisible();
  await expect(page.getByText("pallets/markupsafe")).toHaveCount(0);
});

test("expired confirmation, PKCE resend and same-browser verification", async ({
  page,
}) => {
  await fakeAuth(page);
  await page.goto("/verify?error_code=otp_expired#error=access_denied");
  await expect(page.getByRole("alert")).toContainText("already be confirmed");
  await expect(page).toHaveURL(/\/verify$/);
  await page.getByLabel("Email address").fill("developer@example.invalid");
  const request = page.waitForRequest(
    (r) => r.url().includes("/auth/v1/resend") && r.method() === "POST",
  );
  await page.getByRole("button", { name: "Resend verification email" }).click();
  const sent = await request;
  expect(new URL(sent.url()).searchParams.get("redirect_to")).toBe(
    "https://devguard-x.vercel.app/verify",
  );
  expect(sent.postDataJSON().type).toBe("signup");
  expect(sent.postDataJSON().code_challenge_method).toBe("s256");
  await expect(page.getByText(/Request accepted/)).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("button", { name: /Resend available/ }),
  ).toBeDisabled();
  const callback = await page.context().newPage();
  await fakeAuth(callback, "4");
  await callback.goto("/verify?code=fixture&next=https://example.invalid");
  await expect(callback).toHaveURL("http://127.0.0.1:15173/");
  await expect(callback.getByText("Access management")).toHaveCount(0);
  await callback.getByRole("link", { name: "New tester" }).click();
  await expect(callback.getByText("Email verified")).toBeVisible();
  await expect(callback.getByText("Scanning enabled")).toBeVisible();
  await callback.getByLabel("Display name").fill("Updated tester");
  await callback.getByRole("button", { name: "Save profile" }).click();
  await expect(callback).toHaveURL("http://127.0.0.1:15173/");
  await expect(
    callback.getByRole("link", { name: "Updated tester" }),
  ).toBeVisible();
});

test("signup opens the dashboard in a second tab and offers sign-in outside the original browser", async ({
  page,
  browser,
}) => {
  await fakeAuth(page);
  await page.goto("/register");
  await page.getByLabel("Display name").fill("New tester");
  await page.getByLabel("Email address").fill("developer@example.invalid");
  await page.getByLabel("Password", { exact: true }).fill("browser fixture");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText(/Click the confirmation link/)).toBeVisible();
  const callback = await page.context().newPage();
  await fakeAuth(callback, "4");
  await callback.goto("/verify?code=fixture&sb_flow_id=missing-flow");
  await expect(callback.getByRole("alert")).toContainText(
    "already be confirmed",
  );
  await callback.goto("/verify?code=fixture");
  await expect(callback).toHaveURL("http://127.0.0.1:15173/");
  await expect(
    callback.getByRole("button", { name: "Sign out" }),
  ).toBeVisible();

  const other = await browser.newPage({ baseURL: "http://127.0.0.1:15173" });
  await fakeAuth(other);
  await other.goto("/verify?code=fixture");
  await expect(other).toHaveURL("http://127.0.0.1:15173/verify");
  await expect(other.getByRole("alert")).toContainText("already be confirmed");
  await other.getByRole("link", { name: "Sign in with your password" }).click();
  await expect(other.getByRole("button", { name: "Sign in" })).toBeVisible();
  await other.close();
});

test("unconfirmed login guides users to resend and respects provider limits", async ({
  page,
}) => {
  await fakeAuth(page);
  await page.route("**/auth/v1/token?*", (r) =>
    r.fulfill({
      status: 400,
      json: {
        error_code: "email_not_confirmed",
        message: "Email not confirmed",
      },
    }),
  );
  await page.route("**/auth/v1/resend?*", (r) =>
    r.fulfill({ status: 429, json: { message: "Rate limited" } }),
  );
  await page.goto("/login");
  await page.getByLabel("Email address").fill("developer@example.invalid");
  await page
    .getByLabel("Password", { exact: true })
    .fill("only for browser fixtures");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText(/Email not verified/)).toBeVisible();
  await page.getByText("Resend verification email").click();
  await expect(page.getByRole("alert")).toContainText("Too many requests");
  await expect(
    page.getByRole("button", { name: /Resend available/ }),
  ).toBeDisabled();
});

test("access refresh follows admin approval, revocation and suspension", async ({
  page,
  browser,
}) => {
  const admin = await browser.newPage();
  for (const [tab, id] of [
    [page, "3"],
    [admin, "2"],
  ] as const) {
    await fakeAuth(tab, id);
    await tab.goto("/login");
    await tab.getByLabel("Email address").fill("developer@example.invalid");
    await tab
      .getByLabel("Password", { exact: true })
      .fill("only for browser fixtures");
    await tab.getByRole("button", { name: "Sign in" }).click();
    await expect(tab.getByRole("link", { name: "My profile" })).toBeVisible();
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByText("Pending approval", { exact: true }),
  ).toBeVisible();
  await expect(page.getByText("Access management")).toHaveCount(0);
  const check = page.getByRole("button", { name: "Check access" });
  await check.click();
  await expect(page.getByText(/Access refreshed. Pending/)).toBeVisible();
  await admin.getByText("Access management").click();
  await admin.getByRole("button", { name: "Disable public imports" }).click();
  await admin.getByRole("button", { name: "Enable public imports" }).click();
  await expect(
    admin.getByRole("button", { name: "Disable public imports" }),
  ).toBeVisible();
  const row = admin.locator(".identity").filter({ hasText: "000000000003" });
  await row.getByText("Approve scans").click();
  await expect(row.getByText("Revoke scans")).toBeVisible();
  await check.click();
  await expect(page.getByText(/Open repositories/)).toBeVisible();
  await page.getByText(/Open repositories/).click();
  await page.getByRole("button", { name: "Add repository" }).click();
  await page.getByLabel("GitHub URL").fill("example/disposable");
  await page.getByText("Request a review for source analysis").click();
  await page.getByRole("button", { name: "Request approval" }).click();
  await expect(page.getByText(/example\/disposable · Pending/)).toBeVisible();
  await admin.reload();
  await admin
    .locator(".repo")
    .filter({ hasText: "example/disposable" })
    .getByText("Reject request")
    .click();
  await expect(admin.getByText("example/disposable")).toHaveCount(0);
  await page.reload();
  await expect(page.getByText(/example\/disposable · Rejected/)).toBeVisible();
  await page.getByRole("link", { name: "My profile" }).click();
  await row.getByText("Revoke scans").click();
  await expect(row.getByText("Scan access revoked")).toBeVisible();
  await check.click();
  await expect(
    page.getByText("Scan access revoked", { exact: true }),
  ).toBeVisible();
  admin.once("dialog", (d) => d.accept());
  await row.getByText("Suspend workspace").click();
  await expect(row.getByText("Workspace suspended")).toBeVisible();
  await check.click();
  await expect(
    page.getByText("Workspace suspended", { exact: true }),
  ).toBeVisible();
  await admin.getByText("My profile").click();
  await admin.getByText("Change password").click();
  await expect(admin.getByLabel("Password", { exact: true })).toHaveAttribute(
    "minlength",
    "12",
  );
  await admin.close();
});

test("scan reads recover twice without repeating writes or permission failures", async ({
  page,
}) => {
  let reads = 0,
    writes = 0;
  page.on("request", (req) => {
    if (req.method() === "POST" && req.url().includes("/api/")) writes++;
  });
  await page.route("**/api/scans/987654", (route) => {
    if (route.request().method() !== "GET") return route.continue();
    reads++;
    if (reads === 1) return route.abort("connectionreset");
    if (reads === 2)
      return route.fulfill({ status: 503, json: { detail: "Waking up" } });
    return route.fulfill({
      status: 403,
      json: { detail: "Test permission denied." },
    });
  });
  await page.goto("/scans/987654");
  await expect(
    page.getByText("Connection interrupted. Retrying the read…"),
  ).toBeVisible();
  await expect(page.getByText("Test permission denied.")).toBeVisible({
    timeout: 20000,
  });
  expect(reads).toBe(3);
  await page.reload();
  await expect(page.getByText("Test permission denied.")).toBeVisible();
  expect(reads).toBe(4);
  expect(writes).toBe(0);
});
