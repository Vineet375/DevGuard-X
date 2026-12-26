import { Intelligence } from "./intelligence";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  ChevronRight,
  ExternalLink,
  FolderGit2,
  GitBranch,
  History,
  Play,
  Plus,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  Badge,
  Distribution,
  Empty,
  Findings,
  Heading,
  Load,
  ScanTable,
  SearchBox,
} from "./components";
import {
  active,
  timings,
  api,
  date,
  type Finding,
  type Revision,
  type Proposal,
  type Profile,
  type Repo,
  type Scan,
  useData,
} from "./data";

export type Start = (
  id: number,
  repeat?: number,
  profile?: Profile,
  revision?: Revision,
  independent?: boolean,
) => void;
export function Repositories({
  add,
  approved,
  requests,
  start,
  remove,
  owner,
  restricted,
}: {
  restricted: boolean;
  add: () => void;
  approved: string[];
  requests: Proposal[];
  start: Start;
  remove: (r: Repo) => void;
  owner: boolean;
}) {
  const state = useData<Repo[]>("/repositories", (rows) =>
    rows.some((r) => r.latest && active(r.latest)),
  );
  const [q, set] = useState("");
  if (!state.data) return <Load state={state} />;
  const rows = state.data.filter((r) =>
    r.slug.toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <>
      <Heading
        title="Repositories"
        sub={
          restricted
            ? "Choose a bundled example to scan."
            : owner
              ? "Import an approved GitHub repository."
              : "Manage public snapshots and synthetic examples."
        }
      >
        <button className="primary" onClick={add}>
          <Plus />
          {restricted ? "Choose example" : "Add repository"}
        </button>
      </Heading>
      {owner && (
        <section className="panel prose">
          <h3>Reviewed for source analysis</h3>
          <p>
            {approved
              .filter(
                (name) =>
                  !state.data?.some(
                    (r) => r.slug.toLowerCase() === name.toLowerCase(),
                  ),
              )
              .join(" · ") || "No additional approvals"}
          </p>
          {requests.length > 0 && (
            <>
              <h3>Request history</h3>
              {requests.map((r) => (
                <p key={r.id}>
                  {r.slug} · {r.status} · {date(r.decided ?? r.created)}
                </p>
              ))}
            </>
          )}
        </section>
      )}
      <section className="panel">
        <div className="filters">
          <SearchBox placeholder="Search repositories" value={q} set={set} />
        </div>
        {rows.length ? (
          rows.map((r) => (
            <div className="repo" key={r.id}>
              <FolderGit2 />
              <div className="grow">
                <Link to={"/repositories/" + r.id}>
                  {r.slug}
                  <ChevronRight />
                </Link>
                <p>
                  {owner && "Imported · "}
                  {r.branch} · {r.sha.slice(0, 8)} ·{" "}
                  {r.metadata_only
                    ? "Metadata only"
                    : r.latest
                      ? date(r.latest.started)
                      : "Never scanned"}
                </p>
              </div>
              {r.latest?.release && (
                <span>
                  {r.latest.release.scores.Overall != null
                    ? r.latest.release.scores.Overall + "/100"
                    : r.latest.release.scores["Code Quality"] != null
                      ? "Quality " +
                        r.latest.release.scores["Code Quality"] +
                        "/100"
                      : "Not scored"}
                </span>
              )}
              {!r.metadata_only && (
                <>
                  <Badge
                    value={r.latest?.release?.status || r.latest?.status}
                  />
                  <button
                    disabled={!!r.latest && active(r.latest)}
                    onClick={() =>
                      start(
                        r.id,
                        undefined,
                        undefined,
                        r.demo ? undefined : { branch: r.branch },
                      )
                    }
                  >
                    <Play />
                    Start scan
                  </button>
                </>
              )}
              {!restricted && !owner && (
                <button
                  aria-label={"Delete " + r.slug}
                  onClick={() => remove(r)}
                >
                  <Trash2 />
                </button>
              )}
            </div>
          ))
        ) : (
          <Empty
            text={
              q
                ? "No matching repositories"
                : restricted
                  ? "Choose an example to start scanning."
                  : "Add a repository to start scanning."
            }
          />
        )}
      </section>
    </>
  );
}
export function Repository({
  start,
  profiles,
  independent,
}: {
  independent: boolean;
  start: Start;
  profiles: boolean;
}) {
  const [branch, setBranch] = useState(""),
    [commit, setCommit] = useState("");
  const [profile, setProfile] = useState<Profile>("full");
  const { id } = useParams();
  const state = useData<Repo>(
    "/repositories/" + id,
    (r) => !!r.latest && active(r.latest),
  );
  if (!state.data) return <Load state={state} />;
  const r = state.data;
  const meta = r.info?.details;
  const invalid = !!commit && !/^[a-f0-9]{40}$/.test(commit);
  return (
    <>
      <Heading
        title={r.slug}
        sub={
          r.demo
            ? "Synthetic example · SHA-256 content digest"
            : r.metadata_only
              ? "Public GitHub · Metadata only"
              : "Public GitHub · Python source and declared dependencies"
        }
      >
        {!r.demo && !r.metadata_only && profiles && (
          <label>
            Source profile{" "}
            <select
              value={profile}
              onChange={(e) => setProfile(e.target.value as Profile)}
            >
              <option value="full">Full repository</option>
              <option value="application">Application source</option>
              <option value="tests">Test files</option>
              <option value="fixtures">Demo fixtures</option>
            </select>
          </label>
        )}
        {!r.metadata_only && (
          <button
            className="primary"
            disabled={invalid || (!!r.latest && active(r.latest))}
            onClick={() =>
              start(
                r.id,
                undefined,
                !r.demo && profiles ? profile : undefined,
                r.demo
                  ? undefined
                  : {
                      branch: branch || undefined,
                      commit: commit || undefined,
                    },
              )
            }
          >
            <Play />
            Start scan
          </button>
        )}
      </Heading>
      <div className="panel info">
        <code>
          <GitBranch />
          {r.branch} · {r.sha}
        </code>
        {r.url && (
          <a href={r.url} target="_blank" rel="noreferrer">
            GitHub <ExternalLink />
          </a>
        )}
      </div>
      {!r.demo && (
        <section className="panel prose snapshot">
          {meta ? (
            <>
              <h3>
                {meta.language || "Language unknown"} · {meta.visibility} ·
                GitHub #{meta.github_id}
              </h3>
              <p>{meta.description || "No description supplied"}</p>
              <p>
                Default branch {meta.default_branch} · Updated{" "}
                {date(meta.updated)} · Checked {date(meta.refreshed)}
              </p>
              <p>
                Latest commit on {r.branch} · <code>{meta.tip}</code>
              </p>
            </>
          ) : (
            <p>Start a new scan to refresh GitHub metadata.</p>
          )}
          {r.metadata_only ? (
            <section className="pending">
              <h3>Metadata only · No scan performed</h3>
              <p>
                {meta?.discovery
                  ? `Regular files: ${meta.discovery.files} · Python files: ${meta.discovery.python} · Counts from GitHub at this revision.`
                  : "File counts unavailable. The GitHub tree could not be verified within the transfer and entry limits."}
              </p>
              <p>
                {meta?.discovery?.python === 0
                  ? "No .py files were found. Quality scans support Python only."
                  : "Source analysis is unavailable for this unreviewed project. The shared worker accepts reviewed repositories only."}
              </p>
              <p>
                This import does not download source or generate findings,
                scores or a release report. You can request a source review from
                Add repository.
              </p>
            </section>
          ) : (
            <>
              <div className="actions">
                <button
                  disabled={!!r.latest && active(r.latest)}
                  onClick={() =>
                    start(r.id, undefined, profile, {
                      saved: true,
                      branch: r.branch,
                      commit: r.sha,
                    })
                  }
                >
                  Scan saved {r.branch} · {r.sha.slice(0, 8)}
                </button>
                <span>
                  Uses the stored revision and selected profile without
                  refreshing GitHub metadata.
                </span>
              </div>
              <div className="revision">
                <label>
                  Branch
                  <input
                    value={branch}
                    placeholder={meta?.default_branch || "Default branch"}
                    maxLength={250}
                    onChange={(e) => setBranch(e.target.value.trim())}
                  />
                </label>
                <label>
                  Commit SHA (optional)
                  <input
                    value={commit}
                    placeholder="Latest on this branch"
                    maxLength={40}
                    onChange={(e) =>
                      setCommit(e.target.value.trim().toLowerCase())
                    }
                  />
                </label>
              </div>
              {independent && r.slug.toLowerCase() === "pallets/markupsafe" && (
                <div className="actions">
                  <button
                    disabled={invalid || !!(r.latest && active(r.latest))}
                    onClick={() =>
                      start(
                        r.id,
                        undefined,
                        profile,
                        {
                          branch: branch || undefined,
                          commit: commit || undefined,
                        },
                        true,
                      )
                    }
                  >
                    Queue independent scan
                  </button>
                  <span>
                    Administrator pilot · Requires manual GitHub dispatch within
                    15 minutes. Uses the branch and commit above.
                  </span>
                </div>
              )}
              {invalid ? (
                <p role="alert">Enter the full 40-character hexadecimal SHA.</p>
              ) : (
                <p>
                  Leave both fields empty to scan the current default branch.
                  Earlier commits must belong to the selected branch.
                </p>
              )}
            </>
          )}
        </section>
      )}
      {!r.demo && !r.metadata_only && profiles && (
        <p className="footnote">
          Full includes every eligible Python file. Application excludes the
          top-level demo folder and test paths. Test files include test folders
          and conventional test names. Demo fixtures select only demo/.
        </p>
      )}
      {r.latest && (
        <>
          <Link className="panel info" to={"/scans/" + r.latest.id}>
            Latest scan #{r.latest.id} · {r.latest.status}{" "}
            <Badge value={r.latest.release?.status} />
            <ArrowRight />
          </Link>
          {r.latest.finished && <Findings key={r.latest.id} id={r.latest.id} />}
        </>
      )}
      {!r.metadata_only && <HistoryPage repo={id} key={r.latest?.status} />}
    </>
  );
}
export function HistoryPage({
  repo,
  release = false,
}: {
  repo?: string;
  release?: boolean;
}) {
  const [offset, page] = useState(0),
    [q, set] = useState("");
  const state = useData<Scan[]>(
    "/scans?limit=25&offset=" + offset + (repo ? "&repo_id=" + repo : ""),
    (rows) => rows.some(active),
  );
  if (!state.data) return <Load state={state} />;
  const rows = state.data.filter((r) =>
    [r.slug, r.sha, r.status, r.release?.status]
      .join(" ")
      .toLowerCase()
      .includes(q.toLowerCase()),
  );
  return (
    <>
      {!repo && (
        <Heading
          title={release ? "Release readiness" : "Scan history"}
          sub={
            release
              ? "Select a repository scan to inspect its policy checks."
              : "Review snapshots, coverage and previous decisions."
          }
        />
      )}
      <section className="panel">
        <h2>
          <History />
          {release ? "Release assessments" : "Scan history"}
        </h2>
        <div className="filters">
          <SearchBox
            value={q}
            set={set}
            placeholder="Filter this page by repository, commit or status"
          />
        </div>
        <ScanTable rows={rows} release={release} />
        <div className="filters">
          <button disabled={!offset} onClick={() => page(offset - 25)}>
            Previous
          </button>
          <span>Page {offset / 25 + 1}</span>
          <button
            disabled={state.data.length < 25}
            onClick={() => page(offset + 25)}
          >
            Next
          </button>
        </div>
      </section>
      {release && <Method />}
    </>
  );
}
export function Results({
  start,
  release = false,
  next,
}: {
  start: Start;
  release?: boolean;
  next?: () => void;
}) {
  const { id } = useParams();
  const state = useData<Scan>("/scans/" + id, active);
  const [error, setError] = useState("");
  async function cancel() {
    setError("");
    try {
      await api("/scans/" + id + "/cancel", "POST");
      state.retry();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  if (!state.data) return <Load state={state} />;
  const s = state.data,
    r = s.release;
  const quality = s.executions?.find((x) => x.scanner === "Ruff")?.coverage;
  const time = timings(s);
  const exhausted = !!s.remote?.failure && s.remote.attempt >= 2;
  return (
    <>
      <Heading
        title={release ? "Release assessment" : "Scan #" + s.id}
        sub={s.slug + " · " + date(s.started)}
      >
        <Link className="button" to={"/repositories/" + s.repo_id}>
          <FolderGit2 />
          Repository
        </Link>
        {r && (
          <Link className="button reportLink" to={"/reports/" + s.id}>
            <ShieldCheck />
            Report &amp; gate
          </Link>
        )}
        <button
          className="primary"
          disabled={active(s) || exhausted}
          onClick={() => start(s.repo_id, s.id)}
        >
          <RefreshCw />
          {s.remote
            ? exhausted
              ? "Retry limit reached"
              : s.remote.failure
                ? "Retry independently"
                : "Repeat independently"
            : "Repeat scan"}
        </button>
      </Heading>
      {r && (
        <section className="panel outcome" aria-label="Release summary">
          <div>
            <strong>{s.slug}</strong>
            <span>
              {s.branch} · {s.sha.slice(0, 12)} · {s.status}
            </span>
          </div>
          <h2>
            {r.status === "INCOMPLETE"
              ? "Hold release · checks missing"
              : r.status === "BLOCKED"
                ? "Hold release · findings need attention"
                : r.status === "PASSED"
                  ? "Ready under the recorded policy"
                  : "Review quality before release"}
          </h2>
          <p>
            {Object.values(r.counts).reduce((a, b) => a + b, 0)} findings ·{" "}
            {Object.entries(r.counts)
              .map(([k, v]) => k + " " + v)
              .join(" · ") || "No recorded issues"}
          </p>
          {quality && (
            <p>
              Quality · {quality.analysed} of {quality.eligible} {quality.units}{" "}
              analysed · {quality.state}
            </p>
          )}
          {r.status === "INCOMPLETE" && (
            <p>
              Unfinished checks have no score. Keep the findings below.{" "}
              {quality?.state === "Partial"
                ? "Check syntax errors first and repeat the same profile. "
                : ""}
              Review remaining gaps before approving a release.
            </p>
          )}
        </section>
      )}
      <div className="panel info">
        <Badge value={s.status} />
        <code>
          {s.branch} · {s.sha}
        </code>
        {s.selection && (
          <span>
            Profile: {s.selection.profile} ({s.selection.config})
          </span>
        )}
        <span>
          {s.files} Python files
          {s.selection?.excluded != null &&
            " selected, " + s.selection.excluded + " excluded"}
        </span>
      </div>
      {s.trace && (
        <section className="panel prose snapshot">
          <details>
            <summary>Execution history</summary>
            <p>
              {s.trace.environment}
              {s.trace.github_id && " · GitHub #" + s.trace.github_id}
            </p>
            {time.queue && (
              <p>
                Queued for {time.queue}
                {time.processing && " · Processing " + time.processing}
              </p>
            )}
            {s.remote && (
              <>
                <p>
                  Attempt {s.remote.attempt} of 2 · Ruff{" "}
                  {s.remote.scanner_version}{" "}
                  {s.remote.digest && (
                    <>
                      · Result SHA-256{" "}
                      <code title={s.remote.digest}>
                        {s.remote.digest.slice(0, 12)}
                      </code>
                    </>
                  )}
                </p>
                {active(s) && (
                  <>
                    <p>
                      {s.remote.claimed
                        ? "Worker lease ends"
                        : "Run Independent quality on main in GitHub Actions by"}{" "}
                      {new Date(s.remote.expires).toLocaleTimeString()}.
                      Cancellation discards results. Work already underway may
                      finish offline.
                    </p>
                    <button onClick={cancel}>Cancel independent scan</button>
                  </>
                )}
                {error && <p role="alert">{error}</p>}
                {s.remote.failure && !exhausted && (
                  <p>
                    Only the latest failed or cancelled job can be retried once.
                    Each retry requires a new workflow dispatch and counts
                    toward your quota.
                  </p>
                )}
              </>
            )}
            <ol className="timeline">
              {s.trace.events.map((e) => (
                <li key={e.state}>
                  <strong>{e.state}</strong>
                  <time dateTime={e.at} title={e.at}>
                    {new Date(e.at).toLocaleTimeString()}
                  </time>
                </li>
              ))}
            </ol>
            {s.trace.discovery && (
              <p>
                {s.trace.discovery.files} files discovered ·{" "}
                {s.trace.discovery.non_python} outside Python analysis ·{" "}
                {Object.entries(s.trace.discovery.extensions)
                  .map(([k, n]) => k + " × " + n)
                  .join(" · ")}
                {Object.keys(s.trace.discovery.extensions).length === 12 &&
                  " (top 12)"}
              </p>
            )}
          </details>
        </section>
      )}
      {s.selection?.inventory && (
        <section className="panel prose">
          <h3>Dependency inventory</h3>
          <p>
            {s.selection.inventory.manifests} recognised manifests &middot;{" "}
            {s.selection.inventory.pins} unique numeric pins
            {s.selection.inventory.declarations != null &&
              " · " +
                s.selection.inventory.declarations +
                " declarations inspected · " +
                s.selection.inventory.unresolved +
                " unresolved"}
          </p>
          <p>
            Inventory counts declarations. Ranges and unpinned packages need a
            resolved version. Transitive coverage is unknown. See scanner
            coverage for actual advisory checks.
          </p>
          {Object.entries(s.selection.inventory.reasons).map(([reason, n]) => (
            <p key={reason}>
              {n} &middot; {reason}
            </p>
          ))}
          <p>
            Use name==1.2.3 in requirements files or project.dependencies.
            Inventory does not resolve transitive dependencies. Only DevGuard X
            backend pins matching the deployed lock qualify for PyPI checks.
          </p>
        </section>
      )}
      {r && (
        <section className="panel prose">
          <h3>
            {
              Object.entries(r.scores).filter(
                ([key, value]) => key !== "Overall" && value != null,
              ).length
            }{" "}
            of 3 required categories scored
          </h3>
          {r.status === "INCOMPLETE" && (
            <p>
              Coverage is incomplete. Hold release until all required checks
              have evidence. A quality score alone cannot establish readiness.
            </p>
          )}
          {r.status === "PASSED" && (
            <p>
              All required checks met their thresholds for the selected scope.
            </p>
          )}
          {r.checks
            .filter((c) => c.status === "WARNING" || c.status === "BLOCKED")
            .map((c) => (
              <p key={c.category + c.status}>
                {c.category} · {c.reason}
              </p>
            ))}
        </section>
      )}
      {s.error && <p className="problem">{s.error}</p>}
      {active(s) ? (
        <div role="status" className="panel empty">
          <RefreshCw className="animate-spin" />
          <h3>{s.status}</h3>
          <p>This page updates automatically.</p>
        </div>
      ) : (
        r && (
          <>
            <Link
              className="panel info"
              to={(release ? "/scans/" : "/release/") + id}
            >
              <ShieldCheck />
              {release ? "View scan results" : "Release readiness"}
              <Badge value={r.status} />
              <ArrowRight />
            </Link>
            <div className="metrics">
              {["Overall", "Security", "Dependencies", "Code Quality"].map(
                (k) => (
                  <div className="metric panel" key={k}>
                    <div>
                      <span>{k}</span>
                      <b>
                        {r.scores[k] == null ? (
                          <small className="unscored">Not scored</small>
                        ) : (
                          <>
                            {r.scores[k]} <small>/ 100</small>
                          </>
                        )}
                      </b>
                    </div>
                  </div>
                ),
              )}
            </div>
            {next && (
              <div className="panel demoNext">
                <div>
                  <strong>
                    {s.slug === "synthetic/seeded"
                      ? "Review the seeded example"
                      : "Review the separate improved example"}
                  </strong>
                  <p>
                    Expand a task below. Marking it reviewed leaves the scan
                    unchanged. Repeat this scan for a compatible comparison, or
                    open Report &amp; gate to export it.
                  </p>
                </div>
                {s.slug === "synthetic/seeded" && (
                  <button onClick={next}>Run separate improved example</button>
                )}
              </div>
            )}
            <Intelligence key={s.id} id={s.id} />
            {release ? (
              <>
                <section className="panel">
                  <h2>
                    <ShieldCheck />
                    Policy checks
                  </h2>
                  {r.checks.map((c) => (
                    <div className="repo" key={c.category + c.status}>
                      <Badge value={c.status} />
                      <div>
                        <h3>{c.category}</h3>
                        <p>{c.reason}</p>
                      </div>
                    </div>
                  ))}
                </section>
                <Findings id={s.id} blockers />
                <Method />
              </>
            ) : (
              <>
                <div className="split">
                  <section className="panel">
                    <h2>
                      <Activity />
                      Scanner coverage
                    </h2>
                    {s.executions?.map((x) => (
                      <div key={x.scanner} className="repo">
                        <div className="grow">
                          <h3>
                            {x.scanner}{" "}
                            <small>
                              {x.status} &middot; {x.version} · {x.seconds}s
                            </small>
                          </h3>
                          <p>{x.detail}</p>
                          {x.coverage && (
                            <>
                              <p>
                                {x.coverage.analysed} of {x.coverage.eligible}{" "}
                                {x.coverage.units} analysed &middot;{" "}
                                {x.coverage.skipped} skipped &middot;{" "}
                                {x.coverage.findings} findings
                              </p>
                              {x.coverage.source && (
                                <p>
                                  {x.coverage.source}
                                  {x.coverage.checked &&
                                    " checked " + date(x.coverage.checked)}
                                </p>
                              )}
                            </>
                          )}
                        </div>
                        <Badge value={x.coverage?.state ?? x.status} />
                      </div>
                    ))}
                    {!s.executions?.length && (
                      <Empty text="No tools completed" />
                    )}
                  </section>
                  <Distribution counts={r.counts} />
                </div>
                <Comparison id={s.id} />
                <Findings id={s.id} />
                <Method />
              </>
            )}
          </>
        )
      )}
    </>
  );
}

export function Detail({ ai }: { ai: boolean }) {
  const { id } = useParams();
  const path = "/findings/" + id;
  const state = useData<Finding>(path);
  type Help = {
    text: string;
    source: string;
    impact?: string;
    remediation?: string;
    verification?: string;
    limitation?: string;
  };
  const [help, set] = useState<Help>(),
    [busy, wait] = useState(false);
  async function explain(generate: boolean) {
    wait(true);
    try {
      set(await api<Help>(path + "/explanation?generate=" + generate, "POST"));
    } catch {
      set({ source: "Unavailable", text: "Check the backend and retry." });
    } finally {
      wait(false);
    }
  }
  if (!state.data) return <Load state={state} />;
  const f = state.data;
  return (
    <>
      <Heading
        title={f.title}
        sub={f.scanner + " · " + f.rule + " · " + f.category}
      >
        <Link className="button" to={"/scans/" + f.scan_id}>
          Scan #{f.scan_id}
        </Link>
      </Heading>
      <section className="panel prose">
        <Badge value={f.severity} /> Confidence ·{" "}
        {f.confidence || "Not supplied"}
        <h3>Technical description</h3>
        <p>{f.description}</p>
        <h3>
          Evidence · {f.path}:{f.line}
        </h3>
        <pre>{f.evidence}</pre>
        {f.fixes && (
          <p>
            Reported fixed versions · {f.fixes.join(", ") || "None supplied"}
          </p>
        )}
        {f.reference && (
          <a href={f.reference} target="_blank" rel="noreferrer">
            Rule or advisory reference <ExternalLink />
          </a>
        )}
        <p>Fingerprint · {f.fingerprint}</p>
      </section>
      <section className="panel prose">
        <h3>Remediation and verification</h3>
        <div className="actions">
          <button disabled={busy} onClick={() => explain(false)}>
            Show local guidance
          </button>
          {ai && f.scanner !== "PyPI" && (
            <button disabled={busy} onClick={() => explain(true)}>
              <Sparkles />
              Explain with AI
            </button>
          )}
        </div>
        {busy ? (
          <p>Preparing guidance…</p>
        ) : (
          help && (
            <>
              <h3>{help.source}</h3>
              {help.impact ? (
                <>
                  <h3>Potential impact</h3>
                  <p>{help.impact}</p>
                  <h3>Remediation</h3>
                  <p>{help.remediation}</p>
                  <h3>Verification</h3>
                  <p>{help.verification}</p>
                  <h3>Limitations</h3>
                  <p>{help.limitation}</p>
                </>
              ) : (
                <p>{help.text}</p>
              )}
            </>
          )
        )}
      </section>
    </>
  );
}
export function Method() {
  return (
    <section className="panel prose">
      <h3>Scoring and release policy</h3>
      <p>
        Each covered category starts at 100 and stops at zero. Deduct 40 per
        critical, 25 high, 10 medium, 4 low, 1 informational and 8 unknown.
        Bandit supplies severity. Ruff uses medium for undefined names or syntax
        errors and low otherwise. Advisory severity stays unknown.
      </p>
      <p>
        Overall health combines 45% security, 30% dependencies and 25% quality.
        Missing coverage leaves overall health unscored and takes precedence.
        High or critical security findings and any direct advisory block
        release. Quality below 85 triggers a warning.
      </p>
      <p>
        Review identified issues and repeat the scan after changes. Passing
        checks cannot establish complete security.
      </p>
    </section>
  );
}
export function Settings({
  owner,
  ai,
  restricted,
}: {
  ai: boolean;
  owner: boolean;
  restricted: boolean;
}) {
  return (
    <>
      <Heading
        title="Settings"
        sub={
          restricted
            ? "Restricted public demonstration."
            : owner
              ? "Developer workspace limits and methodology."
              : "Local configuration and methodology."
        }
      />
      <section className="panel prose">
        <h3>Analysis scope</h3>
        {owner && (
          <p>
            Two scan starts per minute, ten per day and fifty stored scans. Sign
            out to run synthetic examples.
          </p>
        )}
        {!restricted && (
          <p>
            Public GitHub snapshots · Python only, Ruff E4, E7, E9 and F rules
            with isolated settings. Up to 400 files, 500 KB per file and 12 MB
            downloaded.
          </p>
        )}
        <p>
          Synthetic examples · Bandit, Ruff and pip-audit. Only the direct exact
          pin is checked against PyPI. Network failures leave coverage
          incomplete. No target code or package installation runs.
        </p>
        <h3>Explanations</h3>
        <p>
          {ai
            ? "AI available on request. Only scanner, rule and severity are sent."
            : restricted || owner
              ? "Workspace reports use deterministic guidance. The separate administrator pilot accepts only the bundled sample."
              : "Deterministic guidance enabled. Repository data stays local."}
        </p>
      </section>
      <Method />
    </>
  );
}

function Comparison({ id }: { id: number }) {
  const state = useData<null | {
    previous: number;
    tools: string[];
    added: number;
    persistent: number;
    absent: number;
    compatible?: boolean;
    resolved?: number;
    unknown?: number;
    previous_branch?: string;
    current_branch?: string;
    previous_sha?: string;
    current_sha?: string;
    deltas: Record<string, number>;
    prior: string;
    current: string;
  }>("/scans/" + id + "/comparison");
  if (state.error) return <Load state={state} />;
  const c = state.data;
  if (!c) return null;
  return (
    <section className="panel prose">
      <h3>
        Changes since{" "}
        <Link to={"/scans/" + c.previous}>scan #{c.previous}</Link>
      </h3>
      <p>
        Release · {c.prior} → {c.current}
      </p>
      {c.previous_sha && (
        <p>
          {c.previous_branch} {c.previous_sha.slice(0, 10)} &rarr;{" "}
          {c.current_branch} {c.current_sha?.slice(0, 10)} &middot; {c.unknown}{" "}
          unknown due to coverage or configuration
        </p>
      )}
      {c.compatible === false && (
        <p>
          Repository identity, branch, profile or configuration differs or is
          unavailable.
        </p>
      )}
      {c.tools.length ? (
        <>
          <p>
            {c.tools.join(", ")} · {c.added} new · {c.persistent} persistent ·{" "}
            {c.resolved ?? c.absent} resolved fingerprints
          </p>
          {Object.keys(c.deltas).length > 0 && (
            <p>
              Score changes ·{" "}
              {Object.entries(c.deltas)
                .map(([k, v]) => k + " " + (v > 0 ? "+" : "") + v)
                .join(" · ")}
            </p>
          )}
          <p>
            Only completed runs with matching versions, settings and paths are
            compared. File moves and line changes affect fingerprints. Missing
            findings do not establish a fix.
          </p>
        </>
      ) : (
        <p>No comparable scanner coverage.</p>
      )}
    </section>
  );
}
