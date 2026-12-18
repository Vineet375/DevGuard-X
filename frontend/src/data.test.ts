import { expect, test } from "vitest";
import { type Finding, filter, total, active, type Scan } from "./data";
test("combines case insensitive search with exact filters", () => {
  const rows = [
    {
      title: "Unused name",
      rule: "F401",
      scanner: "Ruff",
      severity: "Low",
      category: "Code Quality",
      path: "demo.py",
    },
  ] as Finding[];
  expect(
    filter(rows, "DEMO", {
      scanner: "Ruff",
      severity: "Low",
      category: "Code Quality",
    }),
  ).toEqual(rows);
  expect(filter(rows, "F401", { scanner: "Bandit" })).toEqual([]);
});
test("empty distributions stay zero", () => {
  expect(total({})).toBe(0);
  expect(total({ High: 1, Unknown: 3 })).toBe(4);
});
test("only active jobs poll", () => {
  for (const status of [
    "Pending",
    "Queued",
    "Preparing",
    "Running",
    "Partially completed",
    "Failed",
    "Completed",
  ])
    expect(active({ status } as Scan)).toBe(
      ["Pending", "Queued", "Preparing", "Running"].includes(status),
    );
});
