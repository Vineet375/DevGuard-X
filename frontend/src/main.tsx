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
  signIn,
  signOut,
  type Health,
  type Profile,
  type Repo,
  type Scan,
  useData,
} from "./data";
import { Overview } from "./overview";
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
  const [modal, show] = useState<"add" | "login" | Repo | null>(null),
    [error, problem] = useState(""),
    [busy, wait] = useState(false);
  const [rev, refresh] = useState(0);
  const health = useData<Health>("/health");
  const [approved, setApproved] = useState<string[]>([]);
  const owner = approved.length > 0;
  const cloud = health.data?.mode === "demo";
  const restricted = cloud && !owner;
  function leave() {
    signOut();
    setApproved([]);
    show(null);
    go("/");
    reload();
  }
  const dialog = useRef<HTMLDialogElement>(null);
  const go = useNavigate(),
    location = useLocation();
  const title =
    nav.find((n) => n[0] === "/" + location.pathname.split("/")[1])?.[1] ||
    (location.pathname.startsWith("/findings")
      ? "Finding details"
      : "Scan results");
  useEffect(() => {
    open(false);
    problem("");
    window.scrollTo(0, 0);
  }, [location]);
  useEffect(() => {
    problem("");
    if (modal) dialog.current?.showModal();
    else dialog.current?.close();
  }, [modal]);
  function reload() {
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
  async function scan(id: number, repeat?: number, profile?: Profile) {
    const query = repeat
      ? "?repeat=" + repeat
      : profile
        ? "?profile=" + profile
        : "";
    const s = await api<Scan>("/repositories/" + id + "/scans" + query, "POST");
    go("/scans/" + s.id);
  }
  function start(id: number, repeat?: number, profile?: Profile) {
    if (!busy) action(() => scan(id, repeat, profile));
  }
  function add() {
    show("add");
  }
  function demo(name: string) {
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
      <aside>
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
              <NavLink title={label} to={to}>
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
                  ? "Owner workspace"
                  : restricted
                    ? "Public demo"
                    : health.data
                      ? "Local workspace"
                      : "Workspace"}
              </strong>
              <p>
                {owner
                  ? "Approved repositories"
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
        <article aria-busy={busy}>
          {owner && (
            <div className="panel info">
              <strong>Owner workspace</strong> Approved GitHub repositories
              only. Refresh requires sign-in.
              <button disabled={busy} onClick={leave}>
                Return to demo
              </button>
            </div>
          )}
          {restricted && (
            <p className="panel info" role="status">
              <strong>Public demo</strong> Synthetic examples only. History is
              scoped to this browser session. Imports, deletion and external AI
              are disabled.
              {health.data?.owner_enabled && (
                <button disabled={busy} onClick={() => show("login")}>
                  Owner sign in
                </button>
              )}
            </p>
          )}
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
          ) : (
            <Routes key={location.pathname + rev}>
              <Route
                path="/"
                element={
                  <Overview
                    restricted={restricted}
                    add={add}
                    owner={owner}
                    demo={() => demo("seeded")}
                  />
                }
              />
              <Route
                path="/repositories"
                element={
                  <Repositories
                    restricted={restricted}
                    add={add}
                    start={start}
                    owner={owner}
                    remove={show}
                  />
                }
              />
              <Route
                path="/repositories/:id"
                element={
                  <Repository start={start} profiles={!!health.data.profiles} />
                }
              />
              <Route path="/scans/:id" element={<Results start={start} />} />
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
        {modal === "login" ? (
          <>
            <h1 id="modalTitle">Owner sign in</h1>
            <p>
              Use your private key on a trusted device. It stays in memory until
              you leave or refresh.
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const key = String(
                  new FormData(e.currentTarget).get("key") || "",
                );
                e.currentTarget.reset();
                action(async () => {
                  setApproved(await signIn(key));
                  go("/");
                });
              }}
            >
              <label>
                Owner access key
                <input
                  name="key"
                  type="password"
                  autoComplete="off"
                  required
                  maxLength={64}
                />
              </label>
              <button className="primary" disabled={busy}>
                Enter workspace
              </button>
            </form>
          </>
        ) : modal === "add" ? (
          <>
            <h1 id="modalTitle">
              {restricted ? "Run demo scan" : "Add repository"}
            </h1>
            {!restricted && (
              <>
                <p>
                  Enter a public GitHub repository with Python source. Scans use
                  the default branch and include at most 400 Python files.
                  Imported code receives Ruff checks and dependency inventory.
                  Bandit runs only on bundled examples.
                  {health.data?.profiles &&
                    " PyPI checks are limited to DevGuard X's own backend lock."}
                </p>
                {owner && (
                  <p>Approved repositories · {approved.join(" or ")}</p>
                )}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const url = String(
                      new FormData(e.currentTarget).get("url") || "",
                    ).trim();
                    if (
                      !/^https:\/\/github\.com\/[a-z0-9-]+\/[a-z0-9_.-]+\/?$/i.test(
                        url,
                      )
                    ) {
                      problem(
                        "Use https://github.com/owner/repository without credentials or query parameters.",
                      );
                      return;
                    }
                    action(async () => {
                      const repo = await api<Repo>("/repositories", "POST", {
                        url,
                      });
                      go("/repositories/" + repo.id);
                    });
                  }}
                >
                  <label>
                    GitHub URL
                    <input
                      required
                      type="url"
                      name="url"
                      placeholder="https://github.com/owner/repository"
                    />
                  </label>
                  <button disabled={busy} className="primary">
                    <Plus />
                    {busy ? "Importing..." : "Import repository"}
                  </button>
                </form>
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
