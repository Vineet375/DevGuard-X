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

test("owner sign-in, URL validation and sign-out", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Owner sign in" }).click();
  await page.getByLabel("Owner access key").fill(process.env.DGX_TEST_KEY!);
  await page.getByRole("button", { name: "Enter workspace" }).click();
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
  await page.getByRole("button", { name: "Return to demo" }).click();
  await expect(
    page.getByRole("button", { name: "Choose example" }),
  ).toBeVisible();
  await expect(page.getByText("pallets/markupsafe")).toHaveCount(0);
});
