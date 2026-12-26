import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ListChecks,
  Copy,
  Download,
  RefreshCw,
  ArrowRight,
  ExternalLink,
  ChevronRight,
} from "lucide-react";
import { api, useData } from "./data";
import { Load } from "./components";

export interface Task {
  reference: string;
  finding: number | null;
  execution: number | null;
  done: boolean;
  priority: "P0" | "P1" | "P2" | "P3" | "Gap";
  scanner: string;
  rule: string | null;
  title?: string;
  severity: string | null;
  component: string;
  impact: string;
  action: string;
  verify: string;
  example: string | null;
  docs: string;
  change: string;
}
export interface Report {
  mode: "Deterministic";
  scan: number;
  assessment: number;
  sha: string;
  profile: string;
  decision: string;
  summary: string;
  explanation: string;
  next_step?: string;
  uncertainty: string;
  tasks: Task[];
  comparison: {
    previous: number;
    tools: string[];
    added: number;
    persistent: number;
    absent: number;
    unknown: number;
  } | null;
}

const groups = {
  P0: "Release blockers",
  Gap: "Coverage gaps",
  P1: "High priority",
  P2: "Improvements",
  P3: "Quality",
};
function reference(t: Task, r: Report) {
  return t.finding
    ? "Finding #" + t.finding
    : t.execution
      ? "Execution #" + t.execution
      : "Assessment #" + r.assessment;
}
export function checklist(r: Report) {
  return [
    "DevGuard X · " + r.mode + " · Scan #" + r.scan,
    "Commit " + r.sha + " · " + r.profile,
    r.decision + " · " + r.explanation,
    r.summary,
    r.uncertainty,
    ...r.tasks.map((t) =>
      [
        "",
        t.done ? "[x] Reviewed · unverified" : "[ ] Open",
        t.priority +
          " · " +
          reference(t, r) +
          " · " +
          t.scanner +
          " " +
          (t.rule ?? "") +
          " · " +
          t.component,
        t.impact,
        t.action,
        "Verify · " + t.verify,
        t.docs,
      ].join("\n"),
    ),
  ].join("\n");
}

export function Intelligence({
  id,
  compact = false,
}: {
  id: number;
  compact?: boolean;
}) {
  const base = "/scans/" + id;
  const state = useData<Report>(base + "/intelligence");
  const [refresh, setRefresh] = useState<Report>();
  const [message, notify] = useState(""),
    [busy, wait] = useState(false),
    [filter, select] = useState("All"),
    [limit, show] = useState(10);
  if (!state.data) return <Load state={state} />;
  const r = state.data,
    c = r.comparison;
  const done = r.tasks.filter((t) => t.done).length;
  const tasks = r.tasks.filter(
    (t) => filter === "All" || t.priority === filter,
  );
  async function mark(t: Task) {
    wait(true);
    notify("");
    try {
      await api(base + "/checklist", "POST", {
        reference: t.reference,
        done: !t.done,
      });
      state.retry();
      notify(
        t.done
          ? "Review reopened."
          : "Reviewed. Scanner evidence is unchanged.",
      );
    } catch (e) {
      notify((e as Error).message);
    } finally {
      wait(false);
    }
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(checklist(r));
      notify("Checklist copied.");
    } catch {
      notify("Clipboard unavailable. Download the checklist instead.");
    }
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([checklist(r)], { type: "text/plain;charset=utf-8" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "devguard-scan-" + id + ".txt";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    notify("Checklist download requested.");
  }
  return (
    <section className="panel intel" aria-label="Release intelligence">
      <header>
        <h2>
          <ListChecks />
          Release intelligence
        </h2>
        <span className="imode">{r.mode}</span>
        <button
          aria-label="Refresh intelligence"
          disabled={busy}
          onClick={() => {
            setRefresh(r);
            state.retry();
            notify("");
          }}
        >
          <RefreshCw />
          {refresh === r ? "Refreshing…" : "Refresh"}
        </button>
      </header>
      <div className="ireason">
        <div>
          <small>
            Scan #{id} · {r.profile} · {r.sha.slice(0, 10)}
          </small>
          <h3>{r.summary}</h3>
          <p>
            <strong>Why {r.decision.toLowerCase()}? </strong>
            {r.explanation}
          </p>
          {!compact && r.next_step && (
            <p>
              <strong>Next step · </strong>
              {r.next_step}
            </p>
          )}
        </div>
        {compact && (
          <Link className="button" to={base}>
            Review plan <ArrowRight />
          </Link>
        )}
      </div>
      {compact ? (
        r.tasks[0] && (
          <p className="inext">
            First step · {r.next_step ?? r.tasks[0].action}
          </p>
        )
      ) : (
        <>
          {c && (
            <p className="inext">
              Compared with{" "}
              <Link to={"/scans/" + c.previous}>scan #{c.previous}</Link> ·{" "}
              {c.tools.length
                ? c.tools.join(", ") +
                  " · " +
                  c.added +
                  " new · " +
                  c.persistent +
                  " persistent · " +
                  c.absent +
                  " no longer observed · " +
                  c.unknown +
                  " outside comparison"
                : "No comparable coverage"}
            </p>
          )}
          <div className="itools">
            <h3>Remediation plan</h3>
            <span>
              {done} of {r.tasks.length} reviewed
            </span>
            <button onClick={copy}>
              <Copy />
              Copy plan
            </button>
            <button onClick={download}>
              <Download />
              Export TXT
            </button>
          </div>
          <p className="inote">Developer review required. {r.uncertainty}</p>
          <p role="status">{message}</p>
          {!!r.tasks.length && (
            <div className="ifilters">
              {["All", ...Object.keys(groups)].map((k) => {
                const count =
                  k === "All"
                    ? r.tasks.length
                    : r.tasks.filter((t) => t.priority === k).length;
                return count ? (
                  <button
                    key={k}
                    aria-pressed={k === filter}
                    onClick={() => {
                      select(k);
                      show(10);
                    }}
                  >
                    {k === "All"
                      ? "All"
                      : (k === "Gap" ? "" : k + " · ") +
                        groups[k as Task["priority"]]}{" "}
                    ({count})
                  </button>
                ) : null;
              })}
            </div>
          )}
          {tasks.slice(0, limit).map((t) => (
            <details className="itask" key={t.reference}>
              <summary>
                <ChevronRight />
                <span className={"ipri " + t.priority}>{t.priority}</span>
                <span>
                  <strong>
                    {t.rule ?? t.scanner + " coverage"}
                    {t.title && " · " + t.title}
                  </strong>{" "}
                  · {reference(t, r)}
                  <small>
                    {t.scanner} · {t.component}
                    {t.severity ? " · " + t.severity : ""}
                    {t.change !== "Uncompared" ? " · " + t.change : ""}
                  </small>
                </span>
                <span>{t.done ? "Reviewed" : "Open"}</span>
              </summary>
              <div className="ibody">
                <h4>Why it matters</h4>
                <p>{t.impact}</p>
                <h4>Suggested action</h4>
                <p>{t.action}</p>
                {t.example && (
                  <>
                    <h4>Illustrative Python · review before use</h4>
                    <pre>{t.example}</pre>
                  </>
                )}
                <h4>How to verify</h4>
                <p>{t.verify}</p>
                <div className="iactions">
                  <button
                    disabled={busy}
                    aria-pressed={t.done}
                    onClick={() => mark(t)}
                  >
                    {t.done ? "Reopen review" : "Mark reviewed"}
                  </button>
                  {t.finding && (
                    <Link to={"/findings/" + t.finding}>
                      Inspect finding #{t.finding}
                    </Link>
                  )}
                  <a href={t.docs} target="_blank" rel="noreferrer">
                    Scanner docs <ExternalLink />
                  </a>
                </div>
              </div>
            </details>
          ))}
          {limit < tasks.length && (
            <button onClick={() => show(limit + 10)}>Show more tasks</button>
          )}
          {!r.tasks.length && (
            <p className="inext">No open scanner tasks for this assessment.</p>
          )}
        </>
      )}
    </section>
  );
}

export function SyntheticPilot({ enabled }: { enabled: boolean }) {
  const [reply, set] = useState<{
      mode: string;
      model: string | null;
      fallback: string | null;
      tokens: number | null;
      focus: string;
      step: string;
      milliseconds: number;
    }>(),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  async function run() {
    wait(true);
    set(undefined);
    fail("");
    try {
      set(await api("/admin/synthetic-review", "POST"));
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <section className="panel prose">
      <h2>Administrator AI pilot</h2>
      <p>
        Bundled sample only. Checks the seeded fixture with Ruff, then sends
        only F401 and Low with a fixed prompt to Groq. The model selects a
        review focus from two approved choices. All workspace reports remain
        deterministic.
      </p>
      {enabled ? (
        <button disabled={busy} onClick={run}>
          {busy ? "Checking sample…" : "Test synthetic guidance"}
        </button>
      ) : (
        <p>External pilot disabled</p>
      )}
      {error && <p role="alert">{error}</p>}
      {reply && (
        <div role="status">
          <strong>
            {reply.mode} · F401 · Low · {reply.focus}
          </strong>
          <p>{reply.step} Developer review required.</p>
          <p>
            {reply.model ?? reply.fallback} · {reply.milliseconds} ms ·{" "}
            {reply.tokens == null
              ? "Token usage unavailable"
              : reply.tokens + " tokens"}
          </p>
        </div>
      )}
    </section>
  );
}
