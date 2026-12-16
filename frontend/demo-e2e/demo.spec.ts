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
