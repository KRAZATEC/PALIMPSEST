import json
from typing import Literal

import networkx as nx

from . import core
from . import memory as m
from .crypto import digest
from .database import check
from .schemas import Model, Short


class Incident(Model):
    target: Short
    reason: Short
    mode: Literal["REVOKE", "QUARANTINE", "RESTORE"] = "REVOKE"


class Commit(Incident):
    digest: Short
    revision: int
    epoch: int


def plan(t, x):
    g = core.graph(t)
    by_source = x.target not in g
    if by_source:
        m.source(t, x.target)
        roots = [
            r[0] for r in t.sql("select id from versions where source=?", (x.target,))
        ]
    else:
        roots = [x.target]
    check(roots, "EMPTY_TARGET", 409)
    paths = nx.multi_source_dijkstra_path(g, roots)
    check(len(paths) <= 1000, "RECOVERY_LIMIT", 409)
    affected = set(paths)
    support: dict = {}
    independent = []
    for row in t.sql(
        "select * from versions where state='ACTIVE' and source is not null"
    ):
        if row["id"] in affected:
            continue
        v = m.unpack(t, row)
        if v["trust"] == "VERIFIED_ORIGIN" and m.eligible(t, v):
            support.setdefault((v["hash"], v["memory_type"]), {})[v["families"][0]] = v[
                "version"
            ]
            independent.append(v["version"])
    items = []
    for id in nx.topological_sort(g.subgraph(affected)):
        v = m.version(t, id)
        if v["state"] == "REVOKED" and x.mode != "RESTORE":
            continue
        if x.mode == "RESTORE" and (
            id not in roots or v["state"] not in ("REVOKED", "QUARANTINED")
        ):
            continue
        op = (
            "QUARANTINE"
            if x.mode == "QUARANTINE"
            or (id not in roots and v["operation"] == "POTENTIAL_CONTEXT")
            else "REVOKE"
        )
        proofs = [
            vid
            for family, vid in support.get((v["hash"], v["memory_type"]), {}).items()
            if family not in v["families"]
        ][:2]
        repair = None
        if x.mode == "RESTORE":
            check(len(proofs) == 2, "INSUFFICIENT_SUPPORT", 409)
            repair = "RESTORE"
            op = "PRESERVE_TOMBSTONE"
        elif id not in roots and x.mode == "REVOKE" and len(proofs) == 2:
            repair = "RECOMPUTE"
        items.append(
            dict(
                version=id,
                operation=op,
                path=paths[id],
                repair=repair,
                support=proofs if repair else [],
            )
        )
    check(items, "NO_CHANGES", 409)
    body = dict(
        actor=t.actor,
        request=x.model_dump(),
        revision=t.seq,
        epoch=t.get("policy", "local")["epoch"],
        items=items,
        independent=sorted(independent),
        source=by_source,
    )
    return dict(body, plan_id=digest(body)[:32], digest=digest(body))


def apply(t, p):
    policy = t.get("policy", "local")
    policy["epoch"] += 1
    t.put("policy", "local", policy)
    if p["source"] and p["request"]["mode"] != "RESTORE":
        t.put("revoked", p["request"]["target"], policy["epoch"])
    for item in p["items"]:
        vid = item["version"]
        if item["operation"] != "PRESERVE_TOMBSTONE":
            m.state(
                t, vid, "REVOKED" if item["operation"] == "REVOKE" else "QUARANTINED"
            )
            if item["operation"] == "REVOKE":
                t.put("revoked", vid, policy["epoch"])
        if item["repair"]:
            parents = [m.version(t, i) for i in item["support"]]
            item["replacement"] = m.write(
                t,
                parents[0]["content"],
                parents=parents,
                op=item["repair"],
                memory_type=parents[0]["memory_type"],
            )["version"]
    t.put("recovery", p["plan_id"], p)
    t.event(
        "RECOVERY",
        p["plan_id"],
        count=len(p["items"]),
        epoch=policy["epoch"],
        digest=p["digest"],
    )
    return p


def routes(r, D, once):
    @r.post("/security/recover/preview")
    def preview(x: Incident, t=D):
        t.allow("OPERATOR")
        return plan(t, x)

    @r.post("/security/quarantine/{id}")
    def quarantine(id: str, t=D):
        return preview(
            Incident(target=id, reason="Operator quarantine", mode="QUARANTINE"), t
        )

    @r.post("/security/recover/{id}/commit")
    def commit(id: str, x: Commit, t=D):
        t.allow("OPERATOR")

        def run():
            check(
                x.revision == t.seq and x.epoch == t.get("policy", "local")["epoch"],
                "STALE_PLAN",
                409,
            )
            p = plan(t, Incident(**x.model_dump(include=set(Incident.model_fields))))
            check(p["plan_id"] == id and p["digest"] == x.digest, "PLAN_MISMATCH", 409)
            return apply(t, p)

        return once(t, run)

    @r.get("/security/recover/{id}")
    def history(id: str, t=D):
        t.allow("OPERATOR")
        return t.get("recovery", id)

    @r.get("/registry")
    def registry(t=D):
        t.allow("OPERATOR")
        return [
            json.loads(row[0])
            for row in t.sql("select body from sources order by rowid desc limit 100")
        ]

    @r.get("/principals")
    def principals(t=D):
        t.allow()
        return t.all(
            "select id,role,enabled,expiry from principals order by rowid desc limit 100"
        )

    @r.post("/principals/{id}/disable")
    def disable(id: str, t=D):
        t.allow()
        check(id != t.actor, "SELF_DISABLE", 409)
        check(t.sql("update principals set enabled=0 where id=?", (id,)).rowcount)
        t.event("DISABLE", id)
        return dict(disabled=id)

    @r.get("/keys")
    def keys(t=D):
        t.allow("OPERATOR")
        return dict(
            id=t.kid, public=t.pub.public_bytes_raw().hex(), algorithm="Ed25519"
        )

    @r.get("/policies")
    def policies(t=D):
        t.allow("OPERATOR")
        return t.get("policy", "local")

    @r.post("/policies")
    def policy(x: Policy, t=D):
        t.allow()
        p = policies(t)
        check(p["revision"] == x.expected_revision, "STALE_POLICY", 409)
        p.update(deny=x.deny, revision=p["revision"] + 1)
        t.put("policy", "local", p)
        t.event("POLICY", "local", **p)
        return p


class Policy(Model):
    deny: bool
    expected_revision: int
