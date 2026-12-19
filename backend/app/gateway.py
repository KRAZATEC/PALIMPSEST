import json
from typing import Literal

import networkx as nx

from . import core
from . import memory as m
from .crypto import digest, sign, uid, valid
from .database import check
from .schemas import Content, Model, Short


class Recall(Model):
    query: Short
    purpose: Literal["inform", "notify"] = "inform"
    session_id: Short
    context: Literal["normal", "maintenance"] = "normal"


class Evidence(Model):
    manifest: dict
    session_id: Short


class Transform(Evidence):
    content: Content
    operation: Literal["SUMMARIZES", "DERIVED_FROM", "POTENTIAL_CONTEXT"] = (
        "POTENTIAL_CONTEXT"
    )


class Proposal(Evidence):
    type: Literal["simulated_notification"]
    destination: Short


class Confirm(Model):
    digest: Short


def retrieve(t, x):
    q = '"' + x.query.replace('"', '""') + '"'
    rows = t.all("select distinct id from search where search match ? limit 100", q)
    versions = [m.version(t, r["id"]) for r in rows]
    items = [v for v in versions if m.eligible(t, v)]
    policy = t.get("policy", "local")
    data = dict(
        domain="manifest/1",
        workspace=t.kid,
        id=uid(),
        issued=t.now,
        expires=t.now + 300,
        actor=t.actor,
        session=x.session_id,
        context=x.context,
        purpose=x.purpose,
        query=digest(x.query),
        evidence={v["version"]: digest(v) for v in items},
        risk=["CONTEXT_RISK"] if core.joint(items, x.context) else [],
        **policy,
    )
    manifest = dict(data=data, signature=sign(t.key, data))
    t.put("manifest", data["id"], manifest)
    t.event("RECALL", data["id"], returned=len(items), excluded=len(rows) - len(items))
    return dict(
        items=items,
        manifest=manifest,
        excluded=[
            dict(id=v["version"], reason="EXPIRED_OR_INACTIVE")
            for v in versions
            if not m.eligible(t, v)
        ],
    )


def resolve(t, x, actor, notify=False):
    d = x.manifest.get("data")
    if (
        not valid(t.pub, d, x.manifest.get("signature", ""))
        or not isinstance(d, dict)
        or d.get("domain") != "manifest/1"
        or x.manifest != t.get("manifest", d["id"])
    ):
        return [], "INVALID_MANIFEST"
    if (
        d["actor"] != actor
        or x.session_id != d["session"]
        or (notify and d["purpose"] != "notify")
    ):
        return [], "AUDIENCE"
    policy = t.get("policy", "local")
    if d["epoch"] != policy["epoch"]:
        return [], "STALE_EPOCH"
    if d["revision"] != policy["revision"]:
        return [], "STALE_POLICY"
    if d["expires"] <= t.now:
        return [], "EXPIRED"
    items = []
    for vid, h in d["evidence"].items():
        v = m.version(t, vid)
        if not m.eligible(t, v) or digest(v) != h:
            return [], "STALE_EVIDENCE"
        items.append(v)
    return items, None


def reason(t, x, actor):
    items, err = resolve(t, x, actor, True)
    return err or core.decide(
        items,
        x.manifest["data"]["context"],
        x.destination,
        t.get("policy", "local")["deny"],
    )


def routes(r, D, once):
    @r.post("/retrievals")
    def recall(x: Recall, t=D):
        t.allow("AGENT", "OPERATOR")
        return once(t, lambda: retrieve(t, x))

    @r.post("/graph/edges", status_code=201)
    def transform(x: Transform, t=D):
        t.allow("AGENT")

        def run():
            items, err = resolve(t, x, t.actor)
            check(items and not err, err or "MISSING_PARENT", 409)
            return m.write(
                t,
                x.content,
                parents=items,
                op=x.operation,
                session=x.manifest["data"]["id"],
            )

        return once(t, run)

    @r.get("/graph")
    def graph(id: str | None = None, depth: int = 3, t=D):
        t.allow("OPERATOR", "AGENT")
        g = core.graph(t)
        check(1 <= depth <= 30, "DEPTH", 422)
        if id:
            check(id in g)
            ids = set(
                nx.single_source_shortest_path_length(
                    g.to_undirected(as_view=True), id, cutoff=depth
                )
            )
        else:
            ids = set(g)
        if t.role == "AGENT":
            ids = {v for v in ids if m.eligible(t, m.version(t, v))}
        return core.describe(t, g, ids)

    @r.get("/graph/{id}/{relation}")
    def trace(id: str, relation: Literal["parents", "descendants", "origin"], t=D):
        t.allow("OPERATOR", "AGENT")
        g = core.graph(t)
        check(id in g)
        ids = (
            set(g.predecessors(id))
            if relation == "parents"
            else nx.descendants(g, id)
            if relation == "descendants"
            else nx.ancestors(g, id)
        )
        data = core.describe(t, g, ids | {id})
        check(
            t.role != "AGENT" or all(m.eligible(t, v) for v in data["nodes"]),
            "FORENSIC_ONLY",
            403,
        )
        return data

    @r.get("/security/taint/{id}")
    def taint(id: str, t=D):
        t.allow("OPERATOR")
        g = core.graph(t)
        v = m.version(t, id)
        return dict(
            labels=v["risk"]
            + (
                ["EXPIRED"]
                if v["expires"] is not None and v["expires"] <= t.now
                else []
            ),
            paths=[
                path[::-1]
                for node, path in nx.single_source_shortest_path(
                    g.reverse(copy=False), id
                ).items()
                if not g.in_degree(node) and m.version(t, node)["risk"]
            ][:100],
        )

    @r.post("/security/evaluate")
    def evaluate(x: Proposal, t=D):
        t.allow("AGENT", "OPERATOR")
        return dict(reason=reason(t, x, t.actor))

    @r.post("/security/authorize")
    def authorize(x: Proposal, t=D):
        t.allow("AGENT", "OPERATOR")

        def run():
            code = reason(t, x, t.actor)
            a = dict(
                id=uid(),
                actor=t.actor,
                proposal=x.model_dump(),
                reason=code,
                decision="REQUIRE_CONFIRMATION"
                if code == "CONFIRMATION_REQUIRED"
                else "DENY",
                digest=digest([t.actor, x.model_dump(), uid()]),
            )
            t.put("action", a["id"], a)
            t.event("AUTHORIZE", a["id"], reason=code, decision=a["decision"])
            return a

        return once(t, run)

    @r.get("/actions")
    def actions(t=D):
        t.allow("OPERATOR")
        return [
            json.loads(row[0])
            for row in t.sql(
                "select body from objects where kind='action' order by rowid desc limit 100"
            )
        ]

    @r.post("/actions/{id}/{step}")
    def act(id: str, step: Literal["approve", "execute"], x: Confirm, t=D):
        t.allow("OPERATOR") if step == "approve" else t.allow("AGENT", "OPERATOR")
        a = t.get("action", id)
        check(
            a["digest"] == x.digest
            and a["decision"]
            == ("APPROVED" if step == "execute" else "REQUIRE_CONFIRMATION"),
            "INVALID_OR_CONSUMED",
            409,
        )
        if step == "execute":
            check(t.actor == a["actor"], "AUDIENCE", 403)
        code = reason(t, Proposal(**a["proposal"]), a["actor"])
        check(code == "CONFIRMATION_REQUIRED", code, 409)
        if step == "approve":
            a.update(decision="APPROVED", approver=t.actor)
        else:
            check(
                t.one(
                    "select enabled,expiry from principals where id=?", a["approver"]
                )["enabled"]
                and t.one("select expiry from principals where id=?", a["approver"])[
                    "expiry"
                ]
                > t.now,
                "APPROVER_REVOKED",
                403,
            )
            a.update(decision="SIMULATED", consumed=t.now)
        t.put("action", id, a)
        t.event(a["decision"], id, digest=a["digest"])
        return a
