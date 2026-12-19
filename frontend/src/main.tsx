import { useState, useEffect, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClientProvider } from "@tanstack/react-query";
import {
  Layers3,
  LayoutDashboard,
  Database,
  Network as LinkIcon,
  ShieldCheck,
  History,
  FlaskConical,
  ScrollText,
  Settings2,
  LogOut,
  RefreshCw,
  ArrowUpRight,
  ChevronRight,
  CircleAlert,
  Fingerprint,
  GitBranch,
  Activity,
  LockKeyhole,
  CheckCircle2,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import {
  api,
  cache,
  credential,
  download,
  short,
  stamp,
  useData,
  type Obj,
} from "./service";
import { Network } from "./Graph";
import "./style.css";
const names = [
  "Command Center",
  "Memory Explorer",
  "Provenance Visualizer",
  "Security Operations",
  "Recovery Center",
  "Research Lab",
  "Audit Explorer",
  "Configuration",
];
const icons = [
  LayoutDashboard,
  Database,
  LinkIcon,
  ShieldCheck,
  History,
  FlaskConical,
  ScrollText,
  Settings2,
];
const subtitles = [
  "Operational health and recent decisions",
  "Inspect exact versions and their authority",
  "Trace the inputs behind a memory",
  "Evaluate proposals and review confirmations",
  "Preview the impact before committing a repair",
  "Compare controlled synthetic experiments",
  "Review recorded activity and verify the chain",
  "Workspace identity and policy",
];
function Brand() {
  return (
    <div className="brand">
      <Layers3 size={27} />
      PALIMPSEST
    </div>
  );
}
function Gate({ enter }: { enter: () => void }) {
  const [error, set] = useState("");
  return (
    <main className="gate">
      <form
        className="panel"
        onSubmit={async (e) => {
          e.preventDefault();
          credential(String(new FormData(e.currentTarget).get("key")).trim());
          try {
            await api("me");
            enter();
          } catch (err) {
            credential("");
            set(String(err));
          }
        }}
      >
        <Brand />
        <h1>Open workspace</h1>
        <p>Use a local credential issued by the bootstrap command.</p>
        <label>
          Access token
          <input autoComplete="off" required name="key" type="password" />
        </label>
        <button className="primary">
          <LockKeyhole />
          Connect
        </button>
        <p role="alert">{error}</p>
      </form>
    </main>
  );
}
function App() {
  const [logged, login] = useState(false);
  return logged ? (
    <Workspace
      logout={() => {
        credential("");
        login(false);
      }}
    />
  ) : (
    <Gate enter={() => login(true)} />
  );
}
function Badge({ v }: { v: string }) {
  return (
    <span
      className={
        "badge " +
        (/DENY|REVOK|INVALID|DISABLE/.test(v)
          ? "red"
          : /RISK|UNTRUSTED|TAINT|QUARANT|REQUIRE|EXPIRED/.test(v)
            ? "amber"
            : /ACTIVE|VERIFIED|APPROVED|CLEAN/.test(v)
              ? "green"
              : "")
      }
    >
      {v.replaceAll("_", " ")}
    </span>
  );
}
function Box({
  title,
  extra,
  children,
}: {
  title: string;
  extra?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="panel">
      <header>
        <h2>{title}</h2>
        {extra}
      </header>
      {children}
    </section>
  );
}
function State({ q, children }: { q: any; children: (x: any) => ReactNode }) {
  return q.isLoading ? (
    <p role="status">Loading…</p>
  ) : q.error ? (
    <p role="alert">{q.error.message}</p>
  ) : q.data == null || q.data.length === 0 ? (
    <p>No records yet.</p>
  ) : (
    children(q.data)
  );
}
function Json({ v }: { v: any }) {
  return <pre>{JSON.stringify(v, null, 2)}</pre>;
}
function Events({ rows }: { rows: Obj[] }) {
  return rows.length ? (
    <div className="table">
      <table>
        <thead>
          <tr>
            <th>Sequence</th>
            <th>Event</th>
            <th>Target</th>
            <th>Decision / detail</th>
            <th>Local time</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((e) => (
            <tr key={e.seq}>
              <td>#{e.seq}</td>
              <td>
                <Badge v={e.event} />
              </td>
              <td title={e.target}>{short(e.target)}</td>
              <td>{e.reason || e.origin || e.role || e.decision || "—"}</td>
              <td>{stamp(e.at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <p>No matching events.</p>
  );
}
function Workspace({ logout }: { logout: () => void }) {
  const me = useData("me"),
    role = me.data?.role;
  const allowed: Record<string, number[]> = {
    ADMIN: [0, 1, 2, 3, 4, 5, 6, 7],
    AGENT: [1, 2, 3],
    VIEWER: [0, 6],
    OPERATOR: [0, 1, 2, 3, 4, 6, 7],
    RESEARCHER: [5],
  };
  const [page, go] = useState(0),
    [id, select] = useState(""),
    [msg, say] = useState(""),
    [busy, wait] = useState(false);
  useEffect(() => {
    if (role) go(allowed[role][0]);
  }, [role]);
  async function run(f: () => Promise<any>) {
    wait(true);
    say("");
    try {
      await f();
      await cache.invalidateQueries();
    } catch (e) {
      say(String(e));
    } finally {
      wait(false);
    }
  }
  const props = { go, select, id, run, role };
  const pages = [Home, Explorer, Graph, Security, Recovery, Lab, Audit, Config];
  const Page = pages[page];
  return (
    <div className="shell">
      <aside>
        <Brand />
        <div className="caption">Workspace</div>
        <nav>
          {names.map((n, i) => {
            const Icon = icons[i];
            return (
              allowed[role]?.includes(i) && (
                <button
                  key={n}
                  aria-current={page === i ? "page" : undefined}
                  onClick={() => {
                    go(i);
                    say("");
                  }}
                >
                  <Icon />
                  {n}
                </button>
              )
            );
          })}
        </nav>
        <footer>
          <div>
            <Fingerprint />
            {role} · {short(me.data?.id)}
          </div>
          <button onClick={logout}>
            <LogOut />
            Disconnect
          </button>
        </footer>
      </aside>
      <main>
        <div className="top">
          <span>
            Local workspace <ChevronRight /> {names[page]}
          </span>
          <span>
            <span className="dot" /> {me.isSuccess ? "Connected" : "Checking"}{" "}
            <button
              aria-label="Refresh data"
              onClick={() => cache.invalidateQueries()}
            >
              <RefreshCw />
            </button>
          </span>
        </div>
        <article>
          <div className="heading">
            <div>
              <h1>{names[page]}</h1>
              <p>{subtitles[page]}</p>
            </div>
            <div className="mono">
              POLICY {me.data?.revision}　/　EPOCH {me.data?.epoch}
            </div>
          </div>
          {msg && <p role="alert">{msg}</p>}
          {busy && <p role="status">Processing request…</p>}
          {me.error ? (
            <p role="alert">{me.error.message}</p>
          ) : (
            allowed[role]?.includes(page) && (
              <fieldset disabled={busy}>
                <Page {...props} />
              </fieldset>
            )
          )}
        </article>
      </main>
    </div>
  );
}
type Props = {
  go: (n: number) => void;
  select: (s: string) => void;
  id: string;
  run: (f: () => Promise<any>) => Promise<void>;
  role: string;
};
function Home({ go, role }: Props) {
  const [hours, set] = useState("24"),
    q = useData("overview?hours=" + hours),
    audit = useData("audit/verify");
  return (
    <State q={q}>
      {(x) => {
        const events: Obj[] = x.events;
        const stats = [
          ["Active versions", x.counts.ACTIVE || 0, Database],
          ["Risk labels", x.risk, CircleAlert],
          ["Lineage edges", x.edges, GitBranch],
          [
            "Denied proposals",
            events.filter((e) => e.decision === "DENY").length,
            ShieldCheck,
          ],
        ] as const;
        const series = Array.from({ length: 12 }, (_, i) => {
          const start = Date.now() / 1000 - (12 - i) * Number(hours) * 300;
          const rows = events.filter(
            (e) => e.at >= start && e.at < start + Number(hours) * 300,
          );
          return {
            time: new Date(start * 1000).toLocaleTimeString("en-GB", {
              hour: "2-digit",
              minute: "2-digit",
            }),
            Events: rows.length,
            Denied: rows.filter((e) => e.decision === "DENY").length,
          };
        });
        return (
          <>
            <div className="cards">
              {stats.map(([label, value, I]) => (
                <section className="panel" key={label}>
                  <div className="pair">
                    <span>{label}</span>
                    <I />
                  </div>
                  <strong>{value}</strong>
                </section>
              ))}
            </div>
            <div className="split">
              <Box
                title="Workspace activity"
                extra={
                  <select
                    aria-label="Time range"
                    value={hours}
                    onChange={(e) => set(e.target.value)}
                  >
                    <option value="1">Last hour</option>
                    <option value="24">Last 24 hours</option>
                    <option value="168">Last 7 days</option>
                  </select>
                }
              >
                <div className="legend">
                  <i /> Events <i /> Denied · latest 500 events
                </div>
                <Plot rows={series} x="time" a="Events" b="Denied" />
              </Box>
              <Box title="Audit integrity" extra={<Fingerprint />}>
                <State q={audit}>
                  {(v) => (
                    <>
                      <div className="verified">
                        <CheckCircle2 />
                        Checkpoint verified
                      </div>
                      <p>Sequence {v.seq} · SHA-256</p>
                      <code>{v.head}</code>
                      <button onClick={() => go(6)}>
                        Inspect audit <ArrowUpRight />
                      </button>
                    </>
                  )}
                </State>
              </Box>
            </div>
            <Box
              title="Recent events"
              extra={
                <button onClick={() => go(role === "VIEWER" ? 6 : 2)}>
                  {role === "VIEWER" ? "View audit" : "Trace lineage"}
                  <ArrowUpRight />
                </button>
              }
            >
              <Events rows={events.slice(0, 7)} />
            </Box>
          </>
        );
      }}
    </State>
  );
}
function Plot({
  rows,
  x,
  a,
  b,
}: {
  rows: any[];
  x: string;
  a: string;
  b: string;
}) {
  return (
    <div style={{ height: 210 }}>
      <ResponsiveContainer>
        <BarChart data={rows}>
          <CartesianGrid vertical={false} stroke="#26323d" />
          <XAxis dataKey={x} tick={{ fill: "#9dadbd", fontSize: 10 }} />
          <YAxis width={32} tick={{ fill: "#9dadbd", fontSize: 10 }} />
          <Tooltip
            contentStyle={{
              background: "#14202c",
              border: "1px solid #334150",
            }}
          />
          <Bar
            dataKey={a}
            fill="#52d9c4"
            radius={[3, 3, 0, 0]}
            isAnimationActive={false}
          />
          <Bar
            dataKey={b}
            fill="#f1a66a"
            radius={[3, 3, 0, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
function Inspect({ v, p }: { v: Obj; p: Props }) {
  const hist = useData(
      p.role !== "AGENT" ? "memories/" + v.id + "/history" : "",
    ),
    source = useData(v.source_id ? "sources/" + v.source_id : ""),
    [result, set] = useState("");
  return (
    <>
      <div className="row">
        <Badge v={v.state} />
        <Badge v={v.trust} />
        <Badge v={v.authority} />
        {(v.risk.length ? v.risk : ["CLEAN"]).map((r: string) => (
          <Badge key={r} v={r} />
        ))}
      </div>
      <h3>{v.content}</h3>
      <p>
        {v.operation} · {v.memory_type} · v{v.revision}
      </p>
      <code>{v.version}</code>
      <p>
        {source.data?.label || v.origin} · {stamp(v.created)}
      </p>
      <div className="row">
        <button
          onClick={() => {
            p.select(v.version);
            p.go(2);
          }}
        >
          Trace
        </button>
        {p.role !== "AGENT" && (
          <button
            onClick={() => {
              p.select(v.version);
              p.go(4);
            }}
          >
            Recover
          </button>
        )}
        <button
          onClick={() =>
            p.run(async () =>
              set((await api("memories/" + v.id + "/verify", {})).integrity),
            )
          }
        >
          Verify current
        </button>
        {result && <Badge v={result} />}
      </div>
      <details>
        <summary>Signed envelope</summary>
        <Json v={v} />
      </details>
      {hist.data && (
        <details>
          <summary>Version timeline</summary>
          {hist.data.map((r: Obj) => (
            <p key={r.version}>
              v{r.revision} · {r.state} · {r.content}
            </p>
          ))}
        </details>
      )}
    </>
  );
}
function Choices({ rows, p }: { rows: Obj[]; p: Props }) {
  return (
    <div className="choices">
      {rows.map((v) => (
        <button
          key={v.version}
          aria-pressed={p.id === v.version}
          onClick={() => p.select(v.version)}
        >
          <span>{v.content}</span>
          <Badge v={v.state} />
        </button>
      ))}
    </div>
  );
}
function Explorer(p: Props) {
  const [q, set] = useState(""),
    [cursor, next] = useState(0),
    data = useData("memories?q=" + encodeURIComponent(q) + "&cursor=" + cursor);
  return (
    <>
      <input
        placeholder="Search memory content"
        aria-label="Search memories"
        value={q}
        onChange={(e) => {
          set(e.target.value);
          next(0);
        }}
      />
      <State q={data}>
        {(x) => {
          const v = x.items.find((r: Obj) => r.version === p.id) || x.items[0];
          return (
            <div className="split">
              <Box title="Current records">
                <Choices rows={x.items} p={p} />
                {!v && <p>No matches.</p>}
                <div className="row">
                  {cursor > 0 && (
                    <button onClick={() => next(0)}>First page</button>
                  )}
                  {x.cursor && (
                    <button onClick={() => next(x.cursor)}>Next page</button>
                  )}
                </div>
              </Box>
              <Box title="Version inspector">
                {v && <Inspect key={v.version} v={v} p={p} />}
              </Box>
            </div>
          );
        }}
      </State>
    </>
  );
}
function Graph(p: Props) {
  const [depth, set] = useState("3"),
    q = useData(
      "graph?depth=" + depth + (p.id ? "&id=" + encodeURIComponent(p.id) : ""),
    );
  return (
    <>
      <State q={q}>
        {(x) => {
          const v = x.nodes.find((v: Obj) => v.version === p.id) || x.nodes[0];
          return (
            <div className="split">
              <Box
                title="Version lineage"
                extra={
                  <div className="row">
                    <button onClick={() => p.select("")}>All</button>
                    <select
                      aria-label="Trace depth"
                      onChange={(e) => set(e.target.value)}
                      value={depth}
                    >
                      {[1, 2, 3, 5, 10].map((n) => (
                        <option key={n} value={n}>
                          {n} hops
                        </option>
                      ))}
                    </select>
                  </div>
                }
              >
                {v ? (
                  <>
                    <Network
                      data={x}
                      selected={p.id}
                      pick={(v) => p.select(v.version)}
                    />
                    <p>
                      Rectangle · source record　 Diamond · transform　 Dashed ·
                      potential context
                    </p>
                    <Choices rows={x.nodes} p={p} />
                  </>
                ) : (
                  <p>No versions recorded.</p>
                )}
              </Box>
              <Box title="Version inspector">
                {v && <Inspect v={v} key={v.version} p={p} />}
              </Box>
            </div>
          );
        }}
      </State>
    </>
  );
}
import { Security, Recovery, Lab, Audit, Config } from "./pages";
export { Badge, Box, State, Json, Events, Plot, type Props };
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <App />
  </QueryClientProvider>,
);
