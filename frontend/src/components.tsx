import { Link } from "react-router-dom";
import { useState, type ReactNode } from "react";
import {
  ArrowRight,
  GitBranch,
  GitCommitHorizontal,
  Inbox,
  Search,
  ScanLine,
  ShieldCheck,
  ChevronRight,
  RefreshCw,
} from "lucide-react";
import { PieChart, Pie, Cell } from "recharts";
import {
  type Scan,
  type Finding,
  date,
  filter,
  severity,
  blocking,
  priority,
  api,
  total,
  useData,
} from "./data";

export function Load({
  state,
}: {
  state: { error?: string; retrying?: boolean; retry: () => void };
}) {
  if (state.retrying)
    return <p role="status">Connection interrupted. Retrying the read…</p>;
  return state.error ? (
    <div className="panel empty">
      <h3>Couldn’t load data</h3>
      <p>{state.error}</p>
      <button onClick={state.retry}>
        <RefreshCw />
        Retry
      </button>
    </div>
  ) : (
    <div role="status" aria-label="Loading" className="skeleton animate-pulse">
      <span className="sr-only">Loading</span>
    </div>
  );
}
export function Heading({
  title,
  sub,
  children,
}: {
  title: string;
  sub: string;
  children?: ReactNode;
}) {
  return (
    <div className="heading">
      <div>
        <h1>{title}</h1>
        <p>{sub}</p>
      </div>
      <div className="actions">{children}</div>
    </div>
  );
}
export function Badge({ value }: { value?: string }) {
  return value ? (
    <span className={"badge " + value.toLowerCase().split(" ")[0]}>
      <i />
      {value}
    </span>
  ) : (
    <span className="muted">—</span>
  );
}
export function Empty({
  text,
  children,
}: {
  text: string;
  children?: ReactNode;
}) {
  return (
    <div className="empty">
      <Inbox size={26} />
      <p>{text}</p>
      {children}
    </div>
  );
}
export function SearchBox({
  value,
  set,
  placeholder,
}: {
  value: string;
  set: (v: string) => void;
  placeholder: string;
}) {
  return (
    <label className="search">
      <Search />
      <input
        aria-label={placeholder}
        placeholder={placeholder}
        type="search"
        value={value}
        onChange={(e) => set(e.target.value)}
      />
    </label>
  );
}
export function ScanTable({
  rows,
  release = false,
}: {
  rows: Scan[];
  release?: boolean;
}) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {[
              "Repository",
              "Commit",
              "Scan status",
              "Health",
              "Release",
              "Started",
              "",
            ].map((x) => (
              <th key={x}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((s) => (
            <tr key={s.id}>
              <td>
                <Link to={(release ? "/release/" : "/scans/") + s.id}>
                  <GitBranch />
                  {s.slug}
                </Link>
              </td>
              <td>
                <code>
                  <GitCommitHorizontal />
                  {s.sha.slice(0, 7)} {s.selection?.profile}
                </code>
              </td>
              <td>
                <Badge value={s.status} />
              </td>
              <td>{s.release?.scores.Overall ?? "Not scored"}</td>
              <td>
                <Badge value={s.release?.status} />
              </td>
              <td title={s.started}>{date(s.started)}</td>
              <td>
                <Link aria-label={"Scan " + s.id} to={"/scans/" + s.id}>
                  <ChevronRight />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <Empty text="No scans to show" />}
    </div>
  );
}
const colors = [
  "#fa6279",
  "#ff9669",
  "#f7c65b",
  "#569afc",
  "#51d9cf",
  "#909bae",
];
export function Distribution({ counts }: { counts: Record<string, number> }) {
  const n = total(counts);
  return (
    <section className="panel">
      <h2>
        <ShieldCheck />
        Findings by severity
      </h2>
      <div className="dist">
        <div className="chart">
          <PieChart width={166} height={166}>
            <Pie
              data={
                n
                  ? severity.map((name) => ({ name, n: counts[name] || 0 }))
                  : [{ n: 1 }]
              }
              dataKey="n"
              innerRadius={61}
              outerRadius={78}
              stroke="none"
              paddingAngle={n ? 2 : 0}
              isAnimationActive={false}
            >
              {(n ? colors : ["#263143"]).map((c) => (
                <Cell key={c} fill={c} />
              ))}
            </Pie>
          </PieChart>
          <div>
            <b>{n}</b>
            <span>Total findings</span>
          </div>
        </div>
        <div className="legend">
          {severity.map((s, i) => (
            <div key={s}>
              <i style={{ background: colors[i] }} />
              {s}
              <strong>{counts[s] || 0}</strong>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
export function Findings({
  id,
  blockers = false,
}: {
  id: number;
  blockers?: boolean;
}) {
  const state = useData<Finding[]>("/scans/" + id + "/findings");
  const [limit, more] = useState(50);
  const [q, set] = useState(""),
    [filters, change] = useState<Record<string, string>>({});
  if (!state.data) return <Load state={state} />;
  const all = state.data
    .filter((f) => !blockers || blocking(f))
    .sort((a, b) => priority(a) - priority(b));
  const rows = filter(all, q, filters);
  return (
    <section className="panel">
      <h2>
        <ScanLine />
        {blockers ? "Release blockers" : "Findings"} ({rows.length})
      </h2>
      {all.length > 0 && (
        <div className="prose summary">
          <p>
            {[...new Set(all.map((f) => f.category))]
              .map(
                (c) => c + " · " + all.filter((f) => f.category === c).length,
              )
              .join("  /  ")}
          </p>
          <p>
            Recommended order · Review release blockers first, then address
            remaining findings by severity. Expand a finding for local guidance.
          </p>
        </div>
      )}
      {!blockers && (
        <div className="filters">
          <SearchBox placeholder="Search findings" value={q} set={set} />
          {(["scanner", "severity", "category"] as const).map((k) => (
            <select
              aria-label={k}
              key={k}
              onChange={(e) => change({ ...filters, [k]: e.target.value })}
            >
              <option value="">Any {k}</option>
              {[...new Set(all.map((f) => f[k]))].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          ))}
        </div>
      )}
      {rows.length ? (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {["Severity", "Finding", "Scanner", "Location", ""].map((n) => (
                  <th key={n}>{n}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.slice(0, limit).map((f) => (
                <tr key={f.id}>
                  <td>
                    <Badge value={f.severity} />
                  </td>
                  <td>
                    <Link className="truncateLink" to={"/findings/" + f.id}>
                      {f.rule} · {f.title}
                    </Link>
                    <Recommendation finding={f} />
                  </td>
                  <td>{f.scanner}</td>
                  <td>
                    <code>
                      {f.path}:{f.line}
                    </code>
                  </td>
                  <td>
                    <Link to={"/findings/" + f.id} aria-label="View finding">
                      <ArrowRight />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Empty
          text={
            all.length
              ? "No matches. Clear the search or change a filter."
              : "No matching findings in the available results"
          }
        />
      )}
      {limit < rows.length && (
        <button className="moreRows" onClick={() => more(limit + 50)}>
          Show more findings ({limit} of {rows.length})
        </button>
      )}
    </section>
  );
}

function Recommendation({ finding: f }: { finding: Finding }) {
  const [tip, set] = useState("");
  return (
    <details
      className="advice"
      onToggle={(e) => {
        if (e.currentTarget.open && !tip) {
          set("Loading guidance…");
          api<{ remediation: string }>(
            "/findings/" + f.id + "/explanation",
            "POST",
          )
            .then((v) => set(v.remediation))
            .catch(() =>
              set("Guidance unavailable. Open the finding to retry."),
            );
        }
      }}
    >
      <summary>{blocking(f) ? "Release blocker · " : ""}Review steps</summary>
      <p>{f.description}</p>
      <p>{tip}</p>
    </details>
  );
}
