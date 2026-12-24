import { test, expect } from "vitest";
import { checklist, type Report } from "./intelligence";
const common = {
  example: null,
  change: "Uncompared",
  docs: "https://example.invalid",
  impact: "Check coverage",
  severity: null,
};
const r: Report = {
  assessment: 1,
  profile: "full",
  summary: "Fixture",
  explanation: "Missing check",
  uncertainty: "Review required",
  comparison: null,
  scan: 17,
  sha: "abc",
  mode: "Deterministic",
  decision: "INCOMPLETE",
  tasks: [
    {
      ...common,
      execution: null,
      reference: "F-1",
      done: true,
      priority: "P0",
      finding: 1,
      scanner: "Bandit",
      rule: "B324",
      component: "checksum.py",
      action: "Review usage",
      verify: "Repeat",
    },
    {
      ...common,
      finding: null,
      rule: null,
      reference: "C-Ruff",
      action: "Check skipped files",
      done: false,
      priority: "Gap",
      execution: 9,
      scanner: "Ruff",
      component: "Code Quality",
      verify: "Check coverage",
    },
  ],
};
test("review export preserves decision and referenced evidence", () => {
  const text = checklist(r);
  expect(text).toContain("INCOMPLETE");
  expect(text).toContain("Reviewed · unverified");
  expect(text).toContain("Finding #1");
  expect(text).toContain("Execution #9");
  expect(text).toContain("Check coverage");
  expect(text).not.toContain("PASSED");
});
test("export avoids extra source fields and secret-like descriptions", () => {
  const task = {
    ...r.tasks[0],
    description: "untrusted text",
    path: "private path",
  };
  const text = checklist({ ...r, tasks: [task] });
  expect(text).not.toContain("untrusted text");
  expect(text).not.toContain("private path");
});
