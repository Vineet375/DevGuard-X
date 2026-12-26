import { Intelligence } from "./intelligence";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  FolderGit2,
  ScanLine,
  ShieldAlert,
  ShieldCheck,
  Activity,
  History,
  Plus,
  FlaskConical,
  GitBranch,
} from "lucide-react";
import { type Dashboard, useData, total, active } from "./data";
import { Load, Heading, ScanTable, Distribution, Badge } from "./components";

function StackArt() {
  return (
    <svg className="stack" aria-hidden="true" viewBox="0 0 220 170" fill="none">
      <defs>
        <linearGradient id="layer" x1="0" x2="1" y1="0" y2="1">
          <stop stopColor="#244796" />
          <stop offset="1" stopColor="#103468" />
        </linearGradient>
        <linearGradient id="edge">
          <stop stopColor="#4078fe" />
          <stop offset="1" stopColor="#65ddff" />
        </linearGradient>
      </defs>
      <g stroke="#28446d" strokeDasharray="3 4">
        <path d="M4 89L110 36 216 89 110 142Z" />
        <path d="M40 47L180 117M40 117L180 47M110 16V156" />
      </g>
      {[42, 21, 0].map((v, i) => (
        <g
          key={v}
          transform={"translate(0 " + v + ")"}
          stroke="url(#edge)"
          strokeWidth="1.4"
          opacity={0.45 + i * 0.275}
        >
          <path
            d="M49 57V65Q49 69 55 72L103 96Q110 100 117 96L165 72Q171 69 171 65V57"
            fill="#11265a"
          />
          <path
            d="M54 51L103 27Q110 23 117 27L166 51Q177 57 166 63L117 87Q110 91 103 87L54 63Q43 57 54 51Z"
            fill="url(#layer)"
          />
        </g>
      ))}
      <path
        d="M97 50L82 57 97 64M123 50L138 57 123 64M118 46L102 68"
        stroke="#cbeaff"
        strokeWidth="3.3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <g fill="#64bfff">
        <circle cx="40" cy="47" r="2.4" />
        <circle cx="180" cy="117" r="2.6" />
        <circle cx="192" cy="77" r="2" />
      </g>
    </svg>
  );
}
export function Overview({
  add,
  demo,
  busy,
  owner,
  restricted,
}: {
  restricted: boolean;
  add: () => void;
  demo: (fixture: string) => void;
  busy: boolean;
  owner: boolean;
}) {
  const state = useData<Dashboard>("/dashboard", (d) => d.latest.some(active));
  if (!state.data) return <Load state={state} />;
  const d = state.data;
  const latest = d.recent.find((s) => s.finished && s.release);
  const guide = restricted && (
    <section className="panel launch">
      <div className="intro">
        <div>
          <strong>DEVGUARD X &nbsp; / &nbsp; PUBLIC DEMO</strong>
          <h1>
            Is this release <em>ready?</em>
          </h1>
          <p>
            Explore the live demo. Run three checks on a Python example. See
            what blocks release, review a fix and export the evidence. No
            sign-in required.
          </p>
          <div className="actions">
            <button
              className="primary"
              disabled={busy}
              onClick={() => demo("seeded")}
            >
              <FlaskConical />
              Try the demo · Run seeded
            </button>
            <button disabled={busy} onClick={() => demo("improved")}>
              Run improved <ArrowRight />
            </button>
          </div>
          <a
            href="https://github.com/Vineet375/DevGuard-X"
            rel="noreferrer"
            target="_blank"
          >
            <GitBranch />
            View GitHub repository
          </a>
        </div>
        <StackArt />
      </div>
      <ol>
        <li>
          <b>01</b>
          <strong>Detect blockers</strong>
          <p>
            Start with Seeded. Check the release decision and open a finding.
          </p>
        </li>
        <li>
          <b>02</b>
          <strong>Review a correction</strong>
          <p>Track a review. Repeat Seeded to compare the same revision.</p>
        </li>
        <li>
          <b>03</b>
          <strong>Verify and export</strong>
          <p>
            Run Improved, then open Report &amp; gate. These are separate
            examples, so a pass cannot verify a fix in Seeded.
          </p>
        </li>
      </ol>
      <details>
        <summary>How DevGuard X works</summary>
        <p>
          Ruff checks Python quality, Bandit checks bundled code patterns and
          pip-audit checks bundled pins using PyPI. Missing checks keep the
          release incomplete. Each session has its own history. Approved
          developers can import approved public projects for scoped analysis.
          Administrators manage approvals.
        </p>
      </details>
    </section>
  );
  return (
    <>
      {!d.scans ? guide : null}
      {!restricted || d.scans > 0 ? (
        <>
          <Heading
            title="Overview"
            sub="Repository health and release readiness at a glance."
          >
            <button className="primary" onClick={add}>
              <Plus />
              {restricted ? "Choose example" : "Add repository"}
            </button>
          </Heading>
          {guide && (
            <details className="panel returnGuide">
              <summary>Guided demo · Run another example</summary>
              {guide}
            </details>
          )}
          <div className="metrics">
            {[
              {
                label: "Repositories",
                value: d.repositories,
                Icon: FolderGit2,
                tone: "blue",
                to: "/repositories",
              },
              {
                label: "Total scans",
                value: d.scans,
                Icon: ScanLine,
                tone: "violet",
                to: "/history",
              },
              {
                label: "Open findings",
                value: total(d.counts),
                Icon: ShieldAlert,
                tone: "orange",
                to: "/history",
              },
              {
                label: "Release ready",
                value: d.releases.PASSED || 0,
                Icon: ShieldCheck,
                tone: "green",
                to: "/release",
              },
            ].map(({ label, value, Icon, tone, to }) => (
              <Link key={label} className="panel metric" to={to}>
                <div className={"tile " + tone}>
                  <Icon />
                </div>
                <div>
                  <span>{label}</span>
                  <b>{value}</b>
                </div>
              </Link>
            ))}
          </div>
          {latest && <Intelligence compact id={latest.id} key={latest.id} />}
          <div className="split">
            <section className="panel health">
              <h2>
                <Activity />
                Repository health
                <Link to="/repositories">
                  View all <ArrowRight />
                </Link>
              </h2>
              {!d.latest.length ? (
                <div className="welcome">
                  <StackArt />
                  <div>
                    <h3>Run your first scan</h3>
                    {owner ? (
                      <p>
                        Import public metadata or select a reviewed project to
                        scan Python quality.
                      </p>
                    ) : (
                      <>
                        <p>
                          Explore real scanner results with a synthetic Python
                          repository.
                        </p>
                        <button onClick={() => demo("seeded")}>
                          <FlaskConical />
                          Run demo scan
                        </button>
                      </>
                    )}
                  </div>
                </div>
              ) : (
                <div className="healthList">
                  {d.latest.map((s) => (
                    <Link key={s.id} to={"/scans/" + s.id}>
                      <GitBranch />
                      <span>{s.slug}</span>
                      <b>
                        {s.release?.scores.Overall == null
                          ? "Not scored"
                          : s.release.scores.Overall + " / 100"}
                      </b>
                      <Badge value={s.release?.status || s.status} />
                    </Link>
                  ))}
                </div>
              )}
            </section>
            <Distribution counts={d.counts} />
          </div>
          <section className="panel">
            <h2>
              <History />
              Recent scans
              <Link to="/history">
                View history <ArrowRight />
              </Link>
            </h2>
            {d.recent.length ? (
              <ScanTable rows={d.recent} />
            ) : (
              <div className="empty">
                <ScanLine size={30} />
                <h3>No scans yet</h3>
                <p>Your latest scans will appear here.</p>
              </div>
            )}
          </section>
          <p className="footnote">
            Findings and readiness reflect the latest scan of each repository.
            Missing coverage is marked incomplete.
          </p>
        </>
      ) : (
        <div className="panel demoNext">
          <div>
            <strong>Choose your own starting point</strong>
            <p>
              Each scan uses the bundled files. Advisory lookup requires PyPI.
            </p>
          </div>
          <button disabled={busy} onClick={add}>
            <Plus />
            Choose example
          </button>
        </div>
      )}
    </>
  );
}
