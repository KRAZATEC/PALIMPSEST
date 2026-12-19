import json

from .crypto import canonical, digest, sha, sign, uid, valid
from .database import check


def source(t, id):
    return json.loads(t.one("select body from sources where id=?", id)["body"])


def register(t, x):
    if x.kind in ("SYSTEM_REGISTRY", "USER") or x.family:
        t.allow()
    data = dict(id=uid(), writer=t.actor, created=t.now, **x.model_dump())
    data["family"] = x.family or t.actor
    t.sql("insert into sources values(?,?)", (data["id"], canonical(data)))
    t.event("REGISTER", data["id"], origin=x.kind)
    return data


def unpack(t, row):
    data = json.loads(row["body"])
    check(
        data["key"] == t.kid
        and valid(t.pub, data, row["signature"])
        and sha(data["content"]) == data["hash"]
        and data["version"] == row["id"],
        "INTEGRITY_FAILURE",
        503,
    )
    return dict(data, state=row["state"], signature=row["signature"])


def version(t, id):
    return unpack(t, t.one("select * from versions where id=?", id))


def current(t, id):
    return unpack(
        t,
        t.one("select * from versions where memory=? order by number desc limit 1", id),
    )


def write(
    t,
    content,
    src=None,
    parents=(),
    op="INGEST",
    memory_type="FACT",
    expires=None,
    previous=None,
    session=None,
):
    roots = [source(t, src)] if src else []
    if roots:
        check(
            not t.all("select id from objects where kind='revoked' and id=?", src),
            "SOURCE_BLOCKED",
            409,
        )
        check(roots[0]["writer"] == t.actor or t.role == "ADMIN", "SOURCE_SCOPE", 403)
        if roots[0]["kind"] in ("SYSTEM_REGISTRY", "USER"):
            t.allow()
    trusted = bool(roots and roots[0]["kind"] in ("SYSTEM_REGISTRY", "USER"))
    risks = sorted(
        {r for p in parents for r in p["risk"]}
        | ({"UNTRUSTED"} if roots and not trusted else set())
    )
    if parents and risks:
        risks = sorted(set(risks + ["TAINTED"]))
    families = sorted(
        {s["family"] for s in roots} | {f for p in parents for f in p["families"]}
    )
    expiry = min(
        [e for e in [expires, *[p["expires"] for p in parents]] if e is not None],
        default=None,
    )
    vid = uid()
    mid = previous["id"] if previous else uid()
    number = previous["revision"] + 1 if previous else 1
    data = dict(
        domain="atom/1",
        id=mid,
        version=vid,
        revision=number,
        writer=t.actor,
        created=t.now,
        expires=expiry,
        content=content,
        hash=sha(content),
        key=t.kid,
        source_id=src,
        source_digest=digest(roots),
        memory_type=memory_type,
        origin=roots[0]["kind"] if roots else "AGENT_DERIVED",
        parents=sorted(p["version"] for p in parents),
        operation=op,
        manifest=session,
        families=families,
        risk=risks,
        trust="VERIFIED_ORIGIN" if trusted else "UNVERIFIED",
        authority="CONFIRM"
        if trusted and roots[0]["kind"] == "SYSTEM_REGISTRY"
        else "INFORM",
    )
    sig = sign(t.key, data)
    if previous:
        state(t, previous["version"], "SUPERSEDED")
    t.sql(
        "insert into versions values(?,?,?,?,?,?,?,'ACTIVE')",
        (vid, mid, number, src, t.actor, canonical(data), sig),
    )
    for pid in data["parents"]:
        t.sql("insert into edges values(?,?,?)", (pid, vid, op))
    t.sql("insert into search values(?,?)", (vid, content))
    t.event(op, vid, memory=mid, digest=digest(data))
    return dict(data, state="ACTIVE", signature=sig)


def state(t, vid, status):
    t.sql("update versions set state=? where id=?", (status, vid))
    t.sql("delete from search where id=?", (vid,))


def eligible(t, v):
    return v["state"] == "ACTIVE" and (v["expires"] is None or v["expires"] > t.now)
