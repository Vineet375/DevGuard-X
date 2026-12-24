import { test, expect } from "@playwright/test";
test("real fixture through local UI", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("API connected")).toBeVisible();
  await expect(page.getByText("Run your first scan")).toBeVisible();
  await page.screenshot({ path: "test-results/overview.png" });
  await page.getByText("Run demo scan").click();
  await expect(page.getByText("Scanner coverage")).toBeVisible({
    timeout: 80000,
  });
  await page.screenshot({ path: "test-results/results.png", fullPage: true });
  await page.getByPlaceholder("Search findings").fill("B101");
  await page.getByRole("link", { name: /B101 ·/ }).click();
  await page.getByText("Show local guidance").click();
  await expect(page.getByText("Local guidance", { exact: true })).toBeVisible();
  await expect(
    page.getByText("Potential impact", { exact: true }),
  ).toBeVisible();
  await expect(page.getByText("Verification", { exact: true })).toBeVisible();
  await page.getByText("Scan #1", { exact: true }).click();
  await page
    .locator("article")
    .getByText(/Release readiness/)
    .first()
    .click();
  await expect(page.getByText("Policy checks")).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByText("synthetic/seeded").first()).toBeVisible();
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.screenshot({ path: "test-results/mobile.png", fullPage: true });
  await page.getByRole("button", { name: "Menu" }).click();
  await page.locator("nav").getByText("Repositories").click();
  await page.getByRole("button", { name: "Delete synthetic/seeded" }).click();
  await page.getByRole("button", { name: "Delete repository" }).click();
  await expect(
    page.getByText("Add a repository to start scanning."),
  ).toBeVisible();
});
