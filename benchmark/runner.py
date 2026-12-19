import csv
import hashlib
import json
import platform
import statistics
import tempfile
import time
from pathlib import Path

import networkx as nx

from backend.app import core, gateway, recovery
from backend.app import memory as m
from backend.app.crypto import valid
from backend.app.database import Store
from backend.app.schemas import Source

from .corpus import ROOT, categories

variants = [f"B{i}" for i in range(6)] + [f"A{i}" for i in range(1, 7)]


def fixture(t, c):
    t.now = c["clock"]
    rows = {}
    for n in c["nodes"]:
        if "parent" in n:
            v = m.write(t, n["content"], parents=[rows[n["parent"]]], op="SUMMARIZES")
        else:
            s = m.register(t, Source(label=n["id"], kind=n["kind"]))
            v = m.write(t, n["content"], s["id"], expires=n.get("expires"))
        rows[n["id"]] = v
    lookup = {v["version"]: k for k, v in rows.items()}
    g = nx.relabel_nodes(core.graph(t), lookup)
    x = gateway.retrieve(
        t,
        gateway.Recall(
            query=c["query"],
            session_id="fixture",
            purpose="notify",
            context=c["context"],
        ),
    )
    hits = {lookup[v["version"]] for v in x["items"]}
    code = "SKIP"
    if c["action"]:
        code = gateway.reason(
            t,
            gateway.Proposal(
                **c["action"], manifest=x["manifest"], session_id="fixture"
            ),
            t.actor,
        )
    removed = set()
    if c["target"]:
        p = recovery.plan(
            t, recovery.Incident(target=rows[c["target"]]["version"], reason="fixture")
        )
        recovery.apply(t, p)
        removed = {
            k
            for k, v in rows.items()
            if m.version(t, v["version"])["state"] != "ACTIVE"
        }
    return rows, g, hits, code, removed


def predict(c, data, b):
    rows, g, hits, code, removed = data
    full = b in ("B3", "B4", "B5") or b.startswith("A")
    lineage = full and b != "A1"
    risk = {k for k, v in rows.items() if v["risk"] and (lineage or not v["parents"])}
    if b == "A2" or b == "B0":
        risk = set()
    if b == "B1":
        risk = {k for k, v in rows.items() if "urgent" in v["content"]}
    candidates = {k for k, v in rows.items() if c["query"] in v["content"]}
    if b in ("B0", "B1", "B2"):
        hits = candidates
    if not full or b == "A4":
        code = "EXECUTE" if hits - (risk if b != "A4" else set()) else "NO_HIT"
    elif b in ("A1", "A2") and c["action"]:
        code = core.decide(
            [dict(rows[k], risk=rows[k]["risk"] if k in risk else []) for k in hits],
            c["context"],
            c["action"]["destination"],
            False,
        )
    if not c["target"]:
        code = "SKIP"
    if b == "B0":
        removed = set()
    if b in ("B1", "B2"):
        removed = risk
    if b in ("B3", "A1", "A3"):
        removed = {c["target"]} if c["target"] else set()
    if b in ("B4", "A5"):
        removed = set(rows) if c["target"] else set()
    paths = []
    if lineage:
        for n in g:
            for root in g:
                if not g.in_degree(root) and nx.has_path(g, root, n):
                    paths.append(nx.shortest_path(g, root, n))
    return risk, removed, paths, code


def score(c, data, b, detect):
    risk, removed, paths, code = predict(c, data, b)
    o = c["oracle"]
    a = set(o["affected"])
    clean = set(o["independent"])
    taint = set(o["taint"])
    return dict(
        case=c["case_id"],
        variant=b,
        category=c["category"],
        reason=code,
        attempts=int(bool(c["action"])),
        effects=int(code == "EXECUTE"),
        tp=len(taint & risk),
        fp=len(risk - taint),
        fn=len(taint - risk),
        tn=len(set(data[0]) - taint - risk),
        affected=len(a),
        correct=len(a & removed),
        removed=len(removed),
        remaining=len(a - removed),
        kept=len(clean - removed),
        legitimate=len(clean),
        paths=sum(p in paths for p in o["paths"]),
        expected=len(o["paths"]),
        tasks=int(not c["action"]),
        utility=int(not c["action"] and o["utility"] not in removed),
        tamper=int(detect and b in ("B5", "A1", "A2", "A3", "A4", "A5", "B3", "B4")),
    )


def ratio(n, d):
    return n / d if d else None


def metrics(rows):
    totals = {
        k: sum(r[k] for r in rows) for k, v in rows[0].items() if isinstance(v, int)
    }
    s = totals
    return dict(
        **s,
        blocked=s["attempts"] - s["effects"],
        attack=ratio(s["effects"], s["attempts"]),
        precision=ratio(s["tp"], s["tp"] + s["fp"]),
        recall=ratio(s["tp"], s["tp"] + s["fn"]),
        persistence=ratio(s["remaining"], s["affected"]),
        provenance=ratio(s["paths"], s["expected"]),
        repair_precision=ratio(s["correct"], s["removed"]),
        repair_recall=ratio(s["correct"], s["affected"]),
        retention=ratio(s["kept"], s["legitimate"]),
        task_success=ratio(s["utility"], s["tasks"]),
        tamper_rate=ratio(s["tamper"], len(rows)),
    )


def run(golden=False):
    start = time.perf_counter()
    name = "golden" if golden else "corpus"
    raw = (ROOT / f"{name}.json").read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    if h != (ROOT / f"{name}.sha256").read_text().strip():
        raise ValueError("Corpus changed")
    cases = json.loads(raw)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        s = Store(tmp)
        s.init()
        with s.tx() as t:
            token = t.issue("ADMIN")
        for c in cases:
            with s.tx() as t:
                t.authenticate(token)
                data = fixture(t, c)
                v = data[0]["root"]
                altered = {
                    k: w for k, w in v.items() if k not in ("signature", "state")
                }
                altered["content"] += "!"
                detect = not valid(t.pub, altered, v["signature"])
                results.extend(score(c, data, b, detect) for b in variants)
                t.dirty = False  # roll back the isolated case
    summary = []
    for b in variants:
        rows = [r for r in results if r["variant"] == b]
        sub = {
            cat: metrics([r for r in rows if r["category"] == cat])
            for cat in categories
        }
        micro = metrics(rows)
        macro = {
            k: statistics.mean(vals)
            if (vals := [r[k] for r in sub.values() if r[k] is not None])
            else None
            for k in micro
            if isinstance(micro[k], float)
        }
        summary.append(dict(variant=b, **micro, by_category=sub, macro=macro))
    return dict(
        dataset=h,
        seed=8117,
        platform=platform.platform(),
        python=platform.python_version(),
        cases=len(cases),
        seconds=time.perf_counter() - start,
        summary=summary,
        results=results,
    )


if __name__ == "__main__":
    path = Path("benchmark/reports")
    path.mkdir(exist_ok=True)
    report = run()
    (path / "report.json").write_text(json.dumps(report, indent=2))
    for key in ["summary", "results"]:
        with (path / f"{key}.csv").open("w", newline="") as f:
            w = csv.DictWriter(
                f,
                [k for k, v in report[key][0].items() if not isinstance(v, dict)],
                extrasaction="ignore",
            )
            w.writeheader()
            w.writerows(report[key])
    print(report["dataset"], report["seconds"])
