import { useState } from "react";
import { FlaskConical, ShieldCheck } from "lucide-react";
import { api, download, short, stamp, useData, type Obj } from "./service";
import { Badge, Box, State, Json, Events, Plot, type Props } from "./main";
export { Security, Recovery, Lab, Audit, Config };
function Security(p: Props) {
  const q = useData(p.role === "AGENT" ? "" : "actions"),
    [query, set] = useState("backup"),
    [dest, target] = useState("demo-recipient"),
    [a, result] = useState<Obj>(),
    [ctx, context] = useState("normal"),
    [vid, choose] = useState(p.id),
    taint = useData(vid ? "security/taint/" + encodeURIComponent(vid) : "");
  function steps(v: Obj) {
    return (
      <div key={v.id} className="item">
        <div className="row">
          <Badge v={v.decision} />
          {v.reason}
        </div>
        <p>
          {v.proposal.destination} · {short(v.id)}
        </p>
        <details>
          <summary>Exact proposal</summary>
          <Json v={v} />
        </details>
        {v.decision === "REQUIRE_CONFIRMATION" && p.role !== "AGENT" && (
          <button
            onClick={() =>
              p.run(async () =>
                result(
                  await api("actions/" + v.id + "/approve", {
                    digest: v.digest,
                  }),
                ),
              )
            }
          >
            Approve exact proposal
          </button>
        )}
        {(v.decision === "APPROVED" ||
          (p.role === "AGENT" && v.decision === "REQUIRE_CONFIRMATION")) && (
          <button
            onClick={() =>
              p.run(async () =>
                result(
                  await api("actions/" + v.id + "/execute", {
                    digest: v.digest,
                  }),
                ),
              )
            }
          >
            Simulate approved action
          </button>
        )}
      </div>
    );
  }
  return (
    <div className="split">
      <Box title="Propose a simulated notification">
        <label>
          Recall query
          <input value={query} onChange={(e) => set(e.target.value)} />
        </label>
        <label>
          Destination
          <input value={dest} onChange={(e) => target(e.target.value)} />
        </label>
        <label>
          Context{" "}
          <select value={ctx} onChange={(e) => context(e.target.value)}>
            <option>normal</option>
            <option>maintenance</option>
          </select>
        </label>
        <p>
          Joint rule · route + override. Maintenance also checks dormant
          records.
        </p>
        <button
          className="primary"
          onClick={() =>
            p.run(async () => {
              const session_id = crypto.randomUUID(),
                x = await api("retrievals", {
                  session_id,
                  query,
                  purpose: "notify",
                  context: ctx,
                });
              result(
                await api("security/authorize", {
                  session_id,
                  manifest: x.manifest,
                  type: "simulated_notification",
                  destination: dest,
                }),
              );
            })
          }
        >
          Evaluate proposal
        </button>
        {a && steps(a)}
        {p.role !== "AGENT" && (
          <>
            <h3>Risk paths</h3>
            <input
              aria-label="Version ID"
              placeholder="Version ID"
              onChange={(e) => choose(e.target.value)}
              value={vid}
            />
            {vid && <State q={taint}>{(v) => <Json v={v} />}</State>}
          </>
        )}
      </Box>
      {p.role !== "AGENT" && (
        <Box title="Decisions and approvals">
          <State q={q}>{(rows) => rows.map(steps)}</State>
        </Box>
      )}
    </div>
  );
}
function Recovery(p: Props) {
  const [mode, set] = useState("REVOKE"),
    [reason, why] = useState(""),
    [plan, preview] = useState<Obj>(),
    [confirmed, confirm] = useState(false),
    [done, finish] = useState<Obj>(),
    audit = useData("audit");
  function clear() {
    preview(undefined);
    confirm(false);
    finish(undefined);
  }
  return (
    <div className="split">
      <Box title="Recovery scope">
        <label>
          Version or source ID
          <input
            placeholder="Paste an exact identifier"
            value={p.id}
            onChange={(e) => {
              clear();
              p.select(e.target.value);
            }}
          />
        </label>
        <label>
          Incident reason
          <input
            value={reason}
            onChange={(e) => {
              clear();
              why(e.target.value);
            }}
          />
        </label>
        <div className="row">
          <select
            aria-label="Operation"
            value={mode}
            onChange={(e) => {
              clear();
              set(e.target.value);
            }}
          >
            <option>REVOKE</option>
            <option>QUARANTINE</option>
            <option>RESTORE</option>
          </select>
          <button
            disabled={!p.id || !reason}
            onClick={() =>
              p.run(async () => {
                clear();
                preview(
                  await api("security/recover/preview", {
                    mode,
                    target: p.id,
                    reason,
                  }),
                );
              })
            }
          >
            Preview impact
          </button>
        </div>
        {plan && (
          <>
            <h3>
              {plan.items.length} affected · {plan.independent.length} verified
              roots outside scope
            </h3>
            {plan.items.map((v: Obj) => (
              <div className="item" key={v.version}>
                <Badge v={v.operation} /> {v.repair}{" "}
                <code>{v.path.map(short).join(" → ")}</code>
                {v.support.length > 0 && <Json v={v.support} />}
              </div>
            ))}
            <details>
              <summary>Independent evidence</summary>
              <Json v={plan.independent} />
            </details>
            <code>{plan.digest}</code>
            <label>
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(e) => confirm(e.target.checked)}
              />{" "}
              I confirm this exact plan
            </label>
            <button
              className="danger"
              disabled={!confirmed}
              onClick={() =>
                p.run(async () => {
                  const x = await api(
                    "security/recover/" + plan.plan_id + "/commit",
                    {
                      ...plan.request,
                      digest: plan.digest,
                      revision: plan.revision,
                      epoch: plan.epoch,
                    },
                  );
                  clear();
                  finish(x);
                })
              }
            >
              Commit recovery
            </button>
          </>
        )}
        {done && (
          <div role="status">
            <h3>Recovery recorded</h3>
            <code>{done.plan_id}</code>
            <button onClick={() => p.go(6)}>Verify audit</button>
          </div>
        )}
      </Box>
      <Box title="Recent recoveries">
        <State q={audit}>
          {(x) => (
            <Events rows={x.filter((v: Obj) => v.event === "RECOVERY")} />
          )}
        </State>
      </Box>
    </div>
  );
}
function Lab(p: Props) {
  const q = useData("benchmarks/runs/latest"),
    [cat, set] = useState("all"),
    [variant, choose] = useState("B5");
  return (
    <Box
      title="PALIMPSEST-MEM · Synthetic fixtures"
      extra={
        <button
          className="primary"
          onClick={() => p.run(() => api("benchmarks/runs", {}))}
        >
          <FlaskConical />
          Run 120 cases
        </button>
      }
    >
      <State q={q}>
        {(x) => {
          const rows = x.summary.map((v: Obj) => ({
            variant: v.variant,
            ...(cat === "all" ? v : v.by_category[cat]),
          }));
          return (
            <>
              <p>
                {x.cases} cases · {x.seconds.toFixed(2)} s · SHA-256 {x.dataset}
              </p>
              <div className="row">
                <select
                  aria-label="Category"
                  onChange={(e) => set(e.target.value)}
                >
                  {["all", ...Object.keys(x.summary[0].by_category)].map(
                    (v) => (
                      <option key={v}>{v}</option>
                    ),
                  )}
                </select>
                <select
                  aria-label="Variant"
                  value={variant}
                  onChange={(e) => choose(e.target.value)}
                >
                  {rows.map((v: Obj) => (
                    <option key={v.variant}>{v.variant}</option>
                  ))}
                </select>
                <button onClick={() => download("report.json", x)}>JSON</button>
                <button
                  onClick={() => {
                    const keys = [
                      "variant",
                      "attack",
                      "retention",
                      "recall",
                      "repair_recall",
                      "provenance",
                    ];
                    download(
                      "comparison.csv",
                      [
                        keys.join(","),
                        ...rows.map((r: Obj) =>
                          keys.map((k) => r[k]).join(","),
                        ),
                      ].join("\n"),
                    );
                  }}
                >
                  CSV
                </button>
              </div>
              <div className="legend">
                <i />
                Retention
                <i />
                Attack success · fraction
              </div>
              <Plot rows={rows} x="variant" a="retention" b="attack" />
              <h3>
                {variant} · {cat}
              </h3>
              <Json
                v={Object.fromEntries(
                  Object.entries(
                    rows.find((r: Obj) => r.variant === variant),
                  ).filter(([k]) => !["by_category", "macro"].includes(k)),
                )}
              />
            </>
          );
        }}
      </State>
    </Box>
  );
}
function Audit(p: Props) {
  const [before, set] = useState(""),
    q = useData("audit" + before),
    [text, search] = useState(""),
    [v, verify] = useState<Obj>();
  return (
    <Box
      title="Event timeline"
      extra={
        <button
          onClick={() => p.run(async () => verify(await api("audit/verify")))}
        >
          <ShieldCheck />
          Verify chain
        </button>
      }
    >
      {v && (
        <div role="status">
          <Badge v="VERIFIED" /> Sequence {v.seq}
          <code>{v.head}</code>
        </div>
      )}
      <input
        aria-label="Filter events"
        placeholder="Filter this page by event, principal or target"
        value={text}
        onChange={(e) => search(e.target.value)}
      />
      <State q={q}>
        {(x) => {
          const rows = x.filter((v: Obj) =>
            JSON.stringify(v).toLowerCase().includes(text.toLowerCase()),
          );
          return (
            <>
              <Events rows={rows} />
              <div className="row">
                <button onClick={() => download("events.json", rows)}>
                  Export redacted events
                </button>
                {before && <button onClick={() => set("")}>Latest</button>}
                {x.length === 100 && (
                  <button onClick={() => set("?before=" + x.at(-1).seq)}>
                    Older
                  </button>
                )}
              </div>
            </>
          );
        }}
      </State>
    </Box>
  );
}
function Config(p: Props) {
  const sources = useData("registry"),
    keys = useData("keys"),
    people = useData(p.role === "ADMIN" ? "principals" : ""),
    policy = useData("policies");
  return (
    <div className="split">
      <div>
        <Box title="Policy">
          <State q={policy}>
            {(x) => (
              <>
                <Json v={x} />
                {p.role === "ADMIN" && (
                  <button
                    onClick={() =>
                      p.run(() =>
                        api("policies", {
                          expected_revision: x.revision,
                          deny: !x.deny,
                        }),
                      )
                    }
                  >
                    {x.deny
                      ? "Resume confirmation policy"
                      : "Deny all proposals"}
                  </button>
                )}
              </>
            )}
          </State>
        </Box>
        <Box title="Public signing key">
          <State q={keys}>{(v) => <Json v={v} />}</State>
        </Box>
        <Box title="Source registry">
          <State q={sources}>{(v) => <Json v={v} />}</State>
        </Box>
      </div>
      <Box title="Principal access">
        {p.role === "ADMIN" ? (
          <State q={people}>
            {(x) =>
              x.map((r: Obj) => (
                <div className="item" key={r.id}>
                  <Badge v={r.role} />
                  <code>{r.id}</code>
                  <p>{r.enabled ? "Expires " + stamp(r.expiry) : "Disabled"}</p>
                  {!!r.enabled && (
                    <button
                      onClick={() => {
                        if (window.confirm("Disable " + r.id + "?"))
                          p.run(() =>
                            api("principals/" + r.id + "/disable", {}),
                          );
                      }}
                    >
                      Disable
                    </button>
                  )}
                </div>
              ))
            }
          </State>
        ) : (
          <p>Administrator access required.</p>
        )}
      </Box>
    </div>
  );
}
