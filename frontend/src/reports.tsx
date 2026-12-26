import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  FileText,
  Printer,
  Download,
  ShieldCheck,
} from "lucide-react";
import { api } from "./data";
import { Badge, Heading } from "./components";
import type { Task, Report } from "./intelligence";

interface Gate {
  template: string;
  name: string;
  version: string;
  scope: string;
  outcome: string;
  minimum: number;
  maximum: string;
  block_new: boolean;
  require_review: boolean;
  checks: { name: string; reason: string; status: string }[];
}
export interface Snapshot {
  sha256: string;
  report: {
    repository: string;
    branch: string;
    sha: string;
    scan: number;
    profile: string;
    schema_version: string;
    started: string;
    finished: string;
    generated: string;
    environment: string;
    execution_status?: string;
    selected?: number | null;
    excluded?: number | null;
    syntax_files?: number;
    inventory?: {
      manifests: number;
      declarations?: number;
      pins: number;
      unresolved?: number;
      reasons: Record<string, number>;
    } | null;
    next_step?: string;
    limitations: string;
    guidance: string;
    release: {
      decision: string;
      summary: string;
      explanation: string;
      scores: Record<string, number | null>;
      severity: Record<string, number>;
    };
    executions: {
      id: number;
      scanner: string;
      version: string;
      status: string;
      state: string;
      required?: boolean;
      analysed: number | null;
      eligible: number | null;
      units: string | null;
      skipped: number | null;
    }[];
    comparison: Report["comparison"];
    gate: Gate;
    tasks: (Task & { file: string | null; line: number | null })[];
  };
}
const templates = {
  standard: {
    name: "Standard quality",
    minimum: 85,
    maximum: "Medium",
    block_new: false,
    require_review: false,
  },
  strict: {
    name: "Strict security",
    minimum: 95,
    maximum: "Low",
    block_new: true,
    require_review: true,
  },
  quality: {
    name: "Quality only",
    minimum: 85,
    maximum: "Medium",
    block_new: false,
    require_review: false,
  },
};
type Template = keyof typeof templates;
const distribution = (values: Record<string, number | null>) =>
  Object.entries(values)
    .map(([k, v]) => k + " " + (v ?? "Not scored"))
    .join("  ·  ") || "None";
function comparison(c: Report["comparison"]) {
  return c?.tools.length
    ? "Scan #" +
        c.previous +
        " · " +
        c.tools.join(", ") +
        " · " +
        c.added +
        " new · " +
        c.persistent +
        " persistent · " +
        c.absent +
        " no longer observed · " +
        c.unknown +
        " outside comparison. Absence does not verify a fix."
    : "No compatible prior coverage for this repository and profile.";
}
function coverage(e: Snapshot["report"]["executions"][number]) {
  return (
    "#" +
    e.id +
    " · " +
    e.scanner +
    " " +
    e.version +
    " · " +
    e.status +
    " · " +
    e.state +
    (e.required === false ? " · Not required by selected gate" : "") +
    (e.eligible == null
      ? ""
      : " · " +
        e.analysed +
        "/" +
        e.eligible +
        " " +
        e.units +
        " · " +
        e.skipped +
        " skipped")
  );
}
function task(t: Snapshot["report"]["tasks"][number]) {
  return [
    t.priority,
    t.reference,
    t.scanner,
    t.rule,
    t.title,
    t.severity,
    t.file ? t.file + " · line " + t.line : t.component,
    t.execution ? "Execution #" + t.execution : null,
    t.finding ? t.change : null,
    t.done ? "Reviewed (unverified)" : "Open",
  ]
    .filter(Boolean)
    .join(" · ");
}
function context(r: Snapshot["report"]) {
  const v = r.inventory;
  return [
    r.next_step && "Next step · " + r.next_step,
    r.execution_status &&
      "Execution · " +
        r.execution_status +
        (r.selected != null
          ? " · " +
            r.selected +
            " selected · " +
            r.excluded +
            " excluded · " +
            r.syntax_files +
            " files with syntax errors"
          : ""),
    v &&
      "Inventory · " +
        v.manifests +
        " manifests · " +
        (v.declarations ?? "unknown") +
        " declarations · " +
        v.pins +
        " distinct exact numeric pins · " +
        (v.unresolved ?? "unknown") +
        " unresolved. " +
        Object.entries(v.reasons)
          .map(([k, n]) => k + " × " + n)
          .join(" · ") +
        " · Transitive coverage unknown. Only completed advisory checks count toward dependency coverage.",
  ].filter((x): x is string => !!x);
}
function settings(g: Gate) {
  return (
    g.scope +
    " · Minimum " +
    g.minimum +
    " · Maximum " +
    g.maximum +
    " · Block new " +
    (g.block_new ? "yes" : "no") +
    " · Require review " +
    (g.require_review ? "yes" : "no")
  );
}
export function textReport({ report: r, sha256 }: Snapshot) {
  return [
    "DEVGUARD X   /   RELEASE REPORT v" + r.schema_version,
    r.repository + " · " + r.branch,
    r.sha,
    "Scan #" + r.scan + " · " + r.profile,
    r.started + " to " + r.finished,
    r.environment,
    "Generated " + r.generated,
    "",
    r.release.decision,
    r.release.summary,
    r.release.explanation,
    ...context(r),
    distribution(r.release.scores),
    "Severity · " + distribution(r.release.severity),
    r.limitations,
    "",
    "SCANNER COVERAGE",
    ...r.executions.map(coverage),
    comparison(r.comparison),
    "",
    r.gate.name + " v" + r.gate.version + " · " + r.gate.outcome,
    settings(r.gate),
    ...r.gate.checks.map((c) => c.status + " · " + c.name + " · " + c.reason),
    "",
    r.guidance + " recommendations",
    ...r.tasks.flatMap((t) => [
      task(t),
      t.impact,
      t.action,
      "Verify · " + t.verify,
      t.docs,
      "",
    ]),
    "JSON payload SHA-256 · " + sha256,
  ].join("\n");
}
function download(value: Snapshot, ext: "json" | "txt") {
  const url = URL.createObjectURL(
    new Blob(
      [ext === "json" ? JSON.stringify(value, null, 2) : textReport(value)],
      {
        type: ext === "json" ? "application/json" : "text/plain;charset=utf-8",
      },
    ),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "devguard-release-" + value.report.scan + "." + ext;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}
export function ReleaseReport() {
  const { id } = useParams();
  const [template, setTemplate] = useState<Template>("standard");
  const [options, setOptions] = useState({ ...templates.standard });
  const [value, setValue] = useState<Snapshot>();
  const [busy, wait] = useState(false);
  const [error, setError] = useState("");
  async function build() {
    wait(true);
    setError("");
    setValue(undefined);
    try {
      const { minimum, maximum, block_new, require_review } = options;
      setValue(
        await api<Snapshot>("/scans/" + id + "/report", "POST", {
          template,
          minimum,
          maximum,
          block_new,
          require_review,
        }),
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const r = value?.report;
  return (
    <>
      <Heading
        title="Release report"
        sub={
          "Scan #" +
          id +
          " · Read the evidence, apply a gate and export a snapshot."
        }
      >
        <Link className="button" to={"/scans/" + id}>
          <ArrowLeft />
          Back to scan
        </Link>
      </Heading>
      <form
        className="panel policy"
        onSubmit={(e) => {
          e.preventDefault();
          build();
        }}
        onChange={() => {
          setValue(undefined);
          setError("");
        }}
      >
        <fieldset disabled={busy}>
          <legend>
            <ShieldCheck />
            Evaluate a release gate
          </legend>
          <div className="policyFields">
            <label>
              Policy template
              <select
                value={template}
                onChange={(e) => {
                  const k = e.target.value as Template;
                  setTemplate(k);
                  setOptions({ ...templates[k] });
                }}
              >
                {Object.entries(templates).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Minimum quality
              <input
                required
                type="number"
                min="0"
                max="100"
                value={Number.isNaN(options.minimum) ? "" : options.minimum}
                onChange={(e) =>
                  setOptions({ ...options, minimum: e.target.valueAsNumber })
                }
              />
            </label>
            <label>
              Maximum severity
              <select
                value={options.maximum}
                onChange={(e) =>
                  setOptions({ ...options, maximum: e.target.value })
                }
              >
                {["Informational", "Low", "Medium", "High", "Critical"].map(
                  (s) => (
                    <option key={s}>{s}</option>
                  ),
                )}
              </select>
            </label>
          </div>
          <div className="policyActions">
            <label>
              <input
                type="checkbox"
                checked={options.block_new}
                onChange={(e) =>
                  setOptions({ ...options, block_new: e.target.checked })
                }
              />
              Block new findings
            </label>
            <label>
              <input
                type="checkbox"
                checked={options.require_review}
                onChange={(e) =>
                  setOptions({ ...options, require_review: e.target.checked })
                }
              />
              Require manual review
            </label>
            <button className="primary">
              <FileText />
              {busy ? "Preparing report…" : "Generate report"}
            </button>
          </div>
          <p>
            {template === "quality"
              ? "Ruff only. A passing quality gate cannot authorize release."
              : "A full gate also requires the stored release decision to pass."}{" "}
            {options.block_new && "A compatible previous scan is required."}{" "}
            Settings apply to this report only.
          </p>
        </fieldset>
      </form>
      {error && (
        <p role="alert" className="problem">
          {error}
        </p>
      )}
      {value && r && (
        <>
          <div
            className="policyActions exportBar"
            role="region"
            aria-label="Report downloads"
          >
            <strong role="status">Report ready</strong>
            <button onClick={() => download(value, "json")}>
              <Download />
              JSON
            </button>
            <button onClick={() => download(value, "txt")}>
              <Download />
              Text report
            </button>
            <button className="primary" onClick={() => window.print()}>
              <Printer />
              Print / Save PDF
            </button>
          </div>
          <section className="paper panel" aria-label="Generated report">
            <div className="folio">
              <strong>DevGuard X</strong> / RELEASE REPORT v{r.schema_version} ·
              #{r.scan}
            </div>
            <h1>{r.repository}</h1>
            <p>
              {r.branch} · {r.profile} · <code>{r.sha}</code>
            </p>
            <p>
              Started {r.started} · Finished {r.finished}
            </p>

            <div className="verdict">
              <strong>
                Release <Badge value={r.release.decision} />
              </strong>
              <b>{r.release.summary}</b>
            </div>
            <p>{r.release.explanation}</p>
            {context(r).map((line) => (
              <p key={line}>{line}</p>
            ))}
            <p>{distribution(r.release.scores)}</p>
            <p>Severity · {distribution(r.release.severity)}</p>
            <h2>Scanner coverage</h2>
            {r.executions.map((e) => (
              <p key={e.id}>{coverage(e)}</p>
            ))}
            <p>{r.limitations}</p>
            <p>{comparison(r.comparison)}</p>
            <h2>
              {r.gate.name} v{r.gate.version} <Badge value={r.gate.outcome} />
            </h2>
            <p>{settings(r.gate)}</p>
            {r.gate.checks.map((c) => (
              <div className="gateLine" key={c.name}>
                <b>{c.status}</b>
                <span>
                  {c.name} · {c.reason}
                </span>
              </div>
            ))}
            <h2>{r.guidance} recommendations</h2>
            {!r.tasks.length && <p>No findings or coverage gaps recorded.</p>}
            {r.tasks.map((t) => (
              <div className="reportTask" key={t.reference}>
                <strong>{task(t)}</strong>
                <p>
                  {t.impact} {t.action}
                </p>
                <p>Verify · {t.verify}</p>
                <a href={t.docs} target="_blank" rel="noreferrer">
                  {t.docs}
                </a>
              </div>
            ))}
            <div className="reportFooter">
              <strong>Technical appendix</strong> · {r.environment}
              <br />
              Generated {r.generated}
              <br />
              JSON payload SHA-256 · <code>{value.sha256}</code>
            </div>
          </section>
        </>
      )}
    </>
  );
}
