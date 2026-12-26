import { expect } from "@playwright/test";
import { readFileSync, mkdirSync } from "node:fs";

export async function verifyReport(page, folder, label) {
  mkdirSync(folder, { recursive: true });
  await page.getByRole("link", { name: "Report & gate" }).click();
  const request = page.waitForResponse(
    (r) => r.url().endsWith("/report") && r.request().method() === "POST",
    { timeout: 60000 },
  );
  await page.getByRole("button", { name: "Generate report" }).click();
  const response = await request;
  expect(response.status()).toBe(200);
  const snapshot = await response.json();
  const r = snapshot.report;
  const paper = page.getByRole("region", { name: "Generated report" });
  await expect(paper).toContainText(r.sha);
  await expect(paper).toContainText(r.gate.name);
  await expect(paper).toContainText(snapshot.sha256);
  for (const [name, ext] of [
    ["JSON", "json"],
    ["Text report", "txt"],
  ]) {
    const dl = page.waitForEvent("download");
    await page.getByRole("button", { name, exact: true }).click();
    const file = folder + label + "." + ext;
    const downloaded = await dl;
    expect(downloaded.suggestedFilename()).toBe(
      "devguard-release-" + r.scan + "." + ext,
    );
    await downloaded.saveAs(file);
    const raw = readFileSync(file, "utf8");
    if (ext === "json") expect(JSON.parse(raw)).toEqual(snapshot);
    else
      for (const item of [
        r.sha,
        r.release.decision,
        r.repository,
        r.next_step,
        r.execution_status,
        snapshot.sha256,
        ...r.tasks.map((t) => t.reference),
      ])
        expect(raw).toContain(item);
  }
  await page.emulateMedia({ media: "print" });
  await expect(page.locator("aside")).toBeHidden();
  await expect(paper).toBeVisible();
  const pdf = await page.pdf({
    path: folder + label + ".pdf",
    preferCSSPageSize: true,
    printBackground: true,
  });
  expect(pdf.toString("ascii", 0, 4)).toBe("%PDF");
  await page.emulateMedia({ media: "screen" });
  return snapshot;
}
