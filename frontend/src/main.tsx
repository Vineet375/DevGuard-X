import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  LayoutDashboard,
  FolderGit2,
  History,
  ShieldCheck,
  Settings2,
  PanelLeft,
  ChevronRight,
  BookOpen,
  Plus,
  FlaskConical,
  X,
  RefreshCw,
  Monitor,
  Menu,
  Trash2,
} from "lucide-react";
import { docsUrl, endpoint } from "./config";
import { Load } from "./components";
import {
  api,
  type Health,
  type Revision,
  type Profile,
  type Repo,
  type Scan,
  useData,
} from "./data";
import { AccountPage, AccountMenu, useAccount } from "./account";
import { Overview } from "./overview";
import { ReleaseReport } from "./reports";
import {
  Detail,
  HistoryPage,
  Repositories,
  Repository,
  Results,
  Settings,
} from "./pages";
import "@fontsource-variable/inter";
import "./style.css";

const nav = [
  ["/", "Overview", LayoutDashboard],
  ["/repositories", "Repositories", FolderGit2],
  ["/history", "Scan history", History],
  ["/release", "Release readiness", ShieldCheck],
  ["/settings", "Settings", Settings2],
] as const;
function App() {
  const [collapsed, toggle] = useState(false),
    [menu, open] = useState(false);
  const [modal, show] = useState<"add" | Repo | null>(null),
    [error, problem] = useState(""),
    [busy, wait] = useState(false);
  const [eligibility, eligibilityStatus] = useState("");
  const [quota, setQuota] = useState("");
  async function checkQuota() {
    wait(true);
    try {
      const q = await api<{ remaining: number; limit: number; reset: string }>(
        "/admin/github-quota",
      );
      setQuota(
        q.remaining +
          " of " +
          q.limit +
          " GitHub core requests remaining. Reset " +
          new Date(q.reset).toLocaleString() +
          ". Shared network availability can vary.",
      );
    } catch (e) {
      setQuota((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const [rev, refresh] = useState(0);
  const health = useData<Health>("/health");
  const cloud = health.data?.mode === "demo";
  const session = useAccount(health.data);
  const owner = !!session.user;
  const approved = session.user?.repositories ?? [];
  const restricted = cloud && !owner;
  const dialog = useRef<HTMLDialogElement>(null);
  const go = useNavigate(),
    location = useLocation();
  const accountTitles: Record<string, string> = {
    "/login": "Sign in",
    "/register": "Registration",
    "/verify": "Verification",
    "/forgot": "Account recovery",
    "/reset": "Password reset",
    "/account": "Profile",
    "/admin": "Administration",
  };
  const title =
    (location.pathname.startsWith("/reports/") ? "Release report" : null) ||
    (location.pathname.startsWith("/repositories/")
      ? "Repository details"
      : null) ||
    (location.pathname.startsWith("/release/") ? "Release assessment" : null) ||
    accountTitles[location.pathname] ||
    nav.find((n) => n[0] === "/" + location.pathname.split("/")[1])?.[1] ||
    (location.pathname.startsWith("/findings")
      ? "Finding details"
      : "Scan results");
  useEffect(() => {
    document.title = "DevGuard X · " + title;
    open(false);
    problem("");
    window.scrollTo(0, 0);
  }, [location]);
  useEffect(() => {
    problem("");
    eligibilityStatus("");
    if (modal) dialog.current?.showModal();
    else dialog.current?.close();
  }, [modal]);
  useEffect(() => {
    show(null);
  }, [session.user?.uid]);
  function reload() {
    session.reload();
    refresh((v) => v + 1);
    health.retry();
  }
  async function action(fn: () => Promise<void>) {
    wait(true);
    problem("");
    try {
      await fn();
      show(null);
      reload();
    } catch (e) {
      problem((e as Error).message);
    } finally {
      wait(false);
    }
  }
  async function scan(
    id: number,
    repeat?: number,
    profile?: Profile,
    revision?: Revision,
    independent = false,
  ) {
    const query = repeat
      ? "?repeat=" + repeat
      : profile
        ? "?profile=" + profile + (independent ? "&independent=true" : "")
        : "";
    const s = await api<Scan>(
      "/repositories/" + id + "/scans" + query,
      "POST",
      revision,
    );
    go("/scans/" + s.id);
  }
  function start(
    id: number,
    repeat?: number,
    profile?: Profile,
    revision?: Revision,
    independent = false,
  ) {
    if (!busy) action(() => scan(id, repeat, profile, revision, independent));
  }
  function add() {
    setQuota("");
    show("add");
  }
  function demo(name: string) {
    if (busy) return;
    action(async () => {
      const repos = await api<Repo[]>("/repositories");
      const repo =
        repos.find((r) => r.demo === name) ||
        (await api<Repo>("/repositories", "POST", { demo: name }));
      await scan(repo.id);
    });
  }
  const ai = !!health.data?.ai;
  return (
    <div
      className={
        "shell " + (collapsed ? "collapsed " : "") + (menu ? "open" : "")
      }
    >
      {menu && (
        <button
          className="shade"
          aria-label="Close menu"
          onClick={() => open(false)}
        />
      )}
      <a className="skip" href="#content">
        Skip to content
      </a>
      <aside
        id="navigation"
        onKeyDown={(e) => {
          if (e.key === "Escape" && menu) {
            open(false);
            document
              .querySelector<HTMLButtonElement>(
                'button[aria-controls="navigation"]',
              )
              ?.focus();
          }
        }}
      >
        <Link to="/" className="brand" title="DevGuard X">
          <svg width="34" height="38" viewBox="0 0 34 38" fill="none">
            <path
              d="M17 2L31 7V17C31 26 25 32 17 36C9 32 3 26 3 17V7Z"
              stroke="#629bff"
              strokeWidth="3"
            />
            <path
              d="M10 18L15 23L25 12"
              stroke="#69daff"
              strokeWidth="3.4"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          <span>
            DevGuard <b>X</b>
          </span>
        </Link>
        <nav>
          {nav.map(([to, label, Icon], i) => (
            <div key={to}>
              {(i === 0 || i === 4) && (
                <small>{i ? "System" : "Workspace"}</small>
              )}
              <NavLink
                title={label}
                to={to}
                className={({ isActive }) =>
                  isActive ||
                  (to === "/history" &&
                    /^\/(scans|findings)\//.test(location.pathname)) ||
                  (to === "/release" &&
                    location.pathname.startsWith("/reports/"))
                    ? "active"
                    : ""
                }
              >
                <Icon />
                <span>{label}</span>
              </NavLink>
            </div>
          ))}
        </nav>
        <div className="sideEnd">
          {docsUrl && (
            <a
              href={docsUrl}
              target="_blank"
              rel="noreferrer"
              title="API documentation"
            >
              <BookOpen />
              <span>API docs</span>
            </a>
          )}
          <div className="machine">
            <Monitor />
            <div>
              <strong>
                {owner
                  ? "My workspace"
                  : restricted
                    ? "Public demo"
                    : health.data
                      ? "Local workspace"
                      : "Workspace"}
              </strong>
              <p>
                {owner
                  ? session.user?.admin
                    ? "Administrator"
                    : "Developer"
                  : restricted
                    ? "Synthetic examples"
                    : health.data
                      ? "Single user"
                      : "Awaiting API"}
              </p>
            </div>
          </div>
        </div>
      </aside>
      <main>
        <header>
          <button
            aria-label="Toggle sidebar"
            className="icon desktop"
            onClick={() => toggle(!collapsed)}
          >
            <PanelLeft />
          </button>
          <button
            aria-label="Menu"
            aria-controls="navigation"
            aria-expanded={menu}
            className="icon mobile"
            onClick={() => open(!menu)}
          >
            <Menu />
          </button>
          <span className="crumb">Workspace</span>
          <ChevronRight className="crumb" />
          <strong>{title}</strong>
          <span className={"connection " + (health.data ? "connected" : "")}>
            <i />
            {health.data
              ? "API connected"
              : health.error
                ? endpoint.error
                  ? "API not configured"
                  : "API offline"
                : "Connecting"}
          </span>
          <button aria-label="Refresh data" onClick={reload} className="icon">
            <RefreshCw />
          </button>
        </header>
        <article id="content" tabIndex={-1} aria-busy={busy}>
          {cloud && <AccountMenu session={session} />}
          {busy && (
            <div className="working" role="status">
              {modal === "add" && !restricted
                ? "Checking repository metadata..."
                : "Working..."}
            </div>
          )}
          {!modal && error && (
            <p role="alert" className="problem">
              {error}
            </p>
          )}
          {!health.data ? (
            <>
              <Load state={health} />
              {!health.error && (
                <p role="status">The free API may take a moment to wake up.</p>
              )}
            </>
          ) : cloud &&
            (session.busy ||
              session.error ||
              (session.user && !session.user.approved) ||
              [
                "/login",
                "/register",
                "/forgot",
                "/reset",
                "/verify",
                "/account",
                "/admin",
              ].includes(location.pathname)) ? (
            <AccountPage key={location.pathname} session={session} />
          ) : (
            <Routes
              key={location.pathname + rev + (session.user?.uid || "guest")}
            >
              <Route
                path="/"
                element={
                  <Overview
                    restricted={restricted}
                    add={add}
                    owner={owner}
                    demo={demo}
                    busy={busy}
                  />
                }
              />
              <Route
                path="/repositories"
                element={
                  <Repositories
                    restricted={restricted}
                    add={add}
                    approved={approved}
                    requests={session.user?.requests ?? []}
                    start={start}
                    owner={owner}
                    remove={show}
                  />
                }
              />
              <Route
                path="/repositories/:id"
                element={
                  <Repository
                    independent={
                      !!(
                        session.user?.admin &&
                        session.user.approved &&
                        health.data.independent
                      )
                    }
                    start={start}
                    profiles={!!health.data.profiles}
                  />
                }
              />
              <Route
                path="/scans/:id"
                element={
                  <Results
                    start={start}
                    next={restricted ? () => demo("improved") : undefined}
                  />
                }
              />
              <Route path="/reports/:id" element={<ReleaseReport />} />
              <Route path="/findings/:id" element={<Detail ai={ai} />} />
              <Route path="/history" element={<HistoryPage />} />
              <Route path="/release" element={<HistoryPage release />} />
              <Route
                path="/release/:id"
                element={<Results start={start} release />}
              />
              <Route
                path="/settings"
                element={
                  <Settings owner={owner} restricted={restricted} ai={ai} />
                }
              />
              <Route
                path="*"
                element={<Link to="/">Return to overview</Link>}
              />
            </Routes>
          )}
        </article>
      </main>
      <dialog
        ref={dialog}
        aria-labelledby="modalTitle"
        onCancel={() => show(null)}
      >
        <button
          className="icon close"
          aria-label="Close"
          onClick={() => show(null)}
        >
          <X />
        </button>
        {modal === "add" ? (
          <>
            <h1 id="modalTitle">
              {restricted ? "Run demo scan" : "Add repository"}
            </h1>
            {!restricted && (
              <>
                {owner ? (
                  <p>
                    {session.user?.public_imports
                      ? "Import a public GitHub project to see its revision, language and available file counts. Reviewed projects also support Python quality scans and dependency inventory."
                      : "Public metadata imports are disabled. Choose a reviewed repository for Python quality scans."}
                  </p>
                ) : (
                  <p>
                    Import a public GitHub repository with Python source. Select
                    a branch or commit after import. Scans include at most 400
                    Python files.
                  </p>
                )}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const url = String(
                      new FormData(e.currentTarget).get("url") || "",
                    ).trim();
                    if (
                      !/^(?:https:\/\/github\.com\/)?[a-z0-9-]+\/[a-z0-9_.-]+\/?$/i.test(
                        url,
                      )
                    ) {
                      problem(
                        "Use https://github.com/owner/repository without credentials or query parameters.",
                      );
                      return;
                    }
                    if (
                      (e.nativeEvent as SubmitEvent).submitter?.getAttribute(
                        "value",
                      ) === "check"
                    ) {
                      wait(true);
                      problem("");
                      eligibilityStatus("Checking repository policy…");
                      void api<{ status: string; repository?: number }>(
                        "/eligibility",
                        "POST",
                        { url },
                      )
                        .then((result) => {
                          eligibilityStatus(
                            result.status +
                              (result.status === "Eligible"
                                ? " · Import to verify public visibility and size. Python files are validated at scan time."
                                : result.repository
                                  ? " · Open it in Repositories."
                                  : result.status === "Repository blocked"
                                    ? " · Choose another project."
                                    : result.status === "Metadata only"
                                      ? " · Import for project details and file counts. Source analysis is unavailable."
                                      : " · Choose a reviewed project."),
                          );
                        })
                        .catch((e) => {
                          problem((e as Error).message);
                          eligibilityStatus("");
                        })
                        .finally(() => wait(false));
                      return;
                    }
                    const request =
                      (e.nativeEvent as SubmitEvent).submitter?.getAttribute(
                        "value",
                      ) === "request";
                    action(async () => {
                      if (request) {
                        await api("/repository-requests", "POST", { url });
                        go("/repositories");
                        return;
                      }
                      const repo = await api<Repo>("/repositories", "POST", {
                        url,
                      });
                      go("/repositories/" + repo.id);
                    });
                  }}
                >
                  <label>
                    GitHub URL or owner/repository
                    <input
                      required
                      type="text"
                      maxLength={200}
                      name="url"
                      readOnly={busy}
                      onChange={() => {
                        eligibilityStatus("");
                        problem("");
                      }}
                      placeholder="https://github.com/owner/repository"
                    />
                  </label>
                  <button disabled={busy} className="primary">
                    <Plus />
                    {busy ? "Please wait…" : "Import repository"}
                  </button>
                  {owner && (
                    <button value="check" disabled={busy}>
                      Check eligibility
                    </button>
                  )}
                  {eligibility && <p role="status">{eligibility}</p>}
                  {owner && (
                    <details>
                      <summary>Request a review for source analysis</summary>
                      <p>
                        Only reviewed repositories can run on the shared worker.
                        Bandit is limited to bundled examples. Imported advisory
                        checks cover only the DevGuard X backend lock.
                      </p>
                      <button value="request" disabled={busy}>
                        Request approval
                      </button>
                    </details>
                  )}
                </form>
                {owner && (
                  <div className="quickImport">
                    <strong>Reviewed projects · import directly</strong>
                    {approved.map((slug) => (
                      <button
                        key={slug}
                        type="button"
                        disabled={busy}
                        onClick={() =>
                          action(async () => {
                            const repo = await api<Repo>(
                              "/repositories",
                              "POST",
                              { url: slug },
                            );
                            go("/repositories/" + repo.id);
                          })
                        }
                      >
                        Import {slug}
                      </button>
                    ))}
                  </div>
                )}
                {session.user?.admin && (
                  <>
                    <button disabled={busy} type="button" onClick={checkQuota}>
                      Check GitHub quota
                    </button>
                    {quota && <p role="status">{quota}</p>}
                  </>
                )}
                {!owner && <hr />}
              </>
            )}
            {!owner && (
              <>
                <h3>Synthetic examples</h3>
                <p>
                  Run all three tools on bundled fixtures. Advisory lookup
                  requires PyPI access.
                </p>
                <div className="actions">
                  <button disabled={busy} onClick={() => demo("seeded")}>
                    <FlaskConical />
                    Seeded scan
                  </button>
                  <button disabled={busy} onClick={() => demo("improved")}>
                    <ShieldCheck />
                    Improved scan
                  </button>
                </div>
              </>
            )}
          </>
        ) : (
          modal && (
            <>
              <h1 id="modalTitle">Delete repository?</h1>
              <p>
                This permanently deletes {modal.slug} and all associated local
                scan records.
              </p>
              <button
                className="danger"
                disabled={busy}
                onClick={() =>
                  action(async () => {
                    await api("/repositories/" + modal.id, "DELETE");
                  })
                }
              >
                <Trash2 />
                Delete repository
              </button>
            </>
          )
        )}
        {error && (
          <p className="problem" role="alert">
            {error}
          </p>
        )}
      </dialog>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
