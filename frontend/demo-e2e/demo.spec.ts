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
  const link = page.url();
  await page.reload();
  await expect(page.getByText("Scanner coverage")).toBeVisible();
  const other = await browser.newPage();
  await other.goto(link);
  await expect(other.getByText("Record not found.")).toBeVisible();
  await other.close();
  await page.goto("/repositories");
  await expect(page.getByText("synthetic/seeded")).toBeVisible();
  await expect(page.getByRole("button", { name: /Delete/ })).toHaveCount(0);
});

async function fakeAuth(page: import("@playwright/test").Page) {
  const id = "00000000-0000-4000-8000-000000000001";
  const user = {
    id,
    email: "developer@example.invalid",
    app_metadata: {},
    user_metadata: {},
    aud: "authenticated",
    created_at: new Date().toISOString(),
  };
  await page.route(
    "https://jlqgrflhkamrfgcocjpw.supabase.co/auth/v1/**",
    async (r) => {
      const path = new URL(r.request().url()).pathname;
      if (path.endsWith("/logout")) return r.fulfill({ status: 204 });
      if (path.endsWith("/signup")) return r.fulfill({ json: user });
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
  await page.getByLabel("Email address").fill("developer@example.invalid");
  await page
    .getByLabel("Password", { exact: true })
    .fill("only for browser fixtures");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByLabel("Email code")).toBeVisible();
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
  await page.getByLabel("GitHub URL").fill("https://example.org/org/repo");
  await page.getByRole("button", { name: "Import repository" }).click();
  await expect(page.getByRole("alert")).toContainText("Use https://github.com");
  await page
    .getByLabel("GitHub URL")
    .fill("https://github.com/unapproved/project");
  await page.getByRole("button", { name: "Import repository" }).click();
  await expect(page.getByRole("alert")).toContainText("approved list");
  if (process.env.DGX_LIVE_QUALITY === "1") {
    await page
      .getByLabel("GitHub URL")
      .fill("https://github.com/pallets/markupsafe");
    await page.getByRole("button", { name: "Import repository" }).click();
    await expect(page.locator("article code").first()).toHaveText(
      /[0-9a-f]{40}/,
      { timeout: 20000 },
    );
    await page.getByLabel("Source profile").selectOption("application");
    await page.getByRole("button", { name: "Start scan" }).click();
    await expect(page.getByText("Scanner coverage")).toBeVisible({
      timeout: 60000,
    });
    await expect(page.getByText("INCOMPLETE", { exact: true })).toBeVisible();
    await expect(page.getByText(/Profile: application/)).toBeVisible();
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
