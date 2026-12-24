import { expect, test } from "vitest";
import {
  priority,
  type Finding,
  filter,
  total,
  active,
  timings,
  type Scan,
} from "./data";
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
    "Claimed",
    "Preparing",
    "Running",
    "Analyzing",
    "Downloading",
    "Assessing",
    "Cancelled",
    "Interrupted",
    "Partially completed",
    "Failed",
    "Completed",
  ])
    expect(active({ status } as Scan)).toBe(
      [
        "Pending",
        "Queued",
        "Claimed",
        "Preparing",
        "Running",
        "Analyzing",
        "Downloading",
        "Assessing",
      ].includes(status),
    );
});
test("prioritizes release blockers even when advisory severity is unknown", () => {
  const items = [
    { scanner: "Ruff", severity: "Medium" },
    { scanner: "PyPI", severity: "Unknown" },
    { scanner: "Bandit", severity: "Critical" },
  ] as Finding[];
  expect(
    items.sort((a, b) => priority(a) - priority(b)).map((f) => f.scanner),
  ).toEqual(["Bandit", "PyPI", "Ruff"]);
});
test("measures from the actual claim and never estimates a finish", () => {
  const s = {
    started: "2026-01-01T00:00:00Z",
    trace: {
      events: [
        { state: "Claimed", at: "2026-01-01T00:00:12Z" },
        { state: "Preparing", at: "2026-01-01T00:00:13Z" },
      ],
    },
  } as Scan;
  expect(timings(s)).toEqual({ queue: "12.0 s", processing: null });
  expect(timings({ ...s, finished: "2026-01-01T00:00:17Z" }).processing).toBe(
    "5.0 s",
  );
});
test("cancelled queues have no processing duration", () => {
  expect(
    timings({
      started: "2026-01-01T00:00:00Z",
      finished: "2026-01-01T00:00:01Z",
    } as Scan),
  ).toEqual({ queue: "1.0 s", processing: null });
});
