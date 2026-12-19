import json
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import memory as m
from .crypto import digest, uid
from .database import Store, check
from .schemas import Edit, Memory, Source


def create_app(store=None):
    store = store or Store()
    app = FastAPI(title="PALIMPSEST", version="1.0.0rc1")

    def error(status, code):
        return JSONResponse(
            dict(code=code, message=code.replace("_", " ").title(), request_id=uid()),
            status_code=status,
        )

    @app.exception_handler(HTTPException)
    async def fail(request, exc):
        return error(exc.status_code, exc.detail)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return error(422, "INVALID_INPUT")

    @app.middleware("http")
    async def size(request, call_next):
        if request.method in ("POST", "PATCH"):
            n = request.headers.get("content-length", "")
            if not n.isdigit() or len(n) > 7 or int(n) > 65536:
                return error(413, "BODY_LIMIT")
        elif (
            request.headers.get("transfer-encoding")
            or request.headers.get("content-length", "0") != "0"
        ):
            return error(413, "BODY_LIMIT")
        request.state.raw = await request.body()
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health():
        return {"live": True}

    @app.get("/ready")
    def ready():
        with store.tx():
            return {"ready": True}

    def context(request: Request):
        h = request.headers.get("authorization", "")
        check(h.startswith("Bearer "), "UNAUTHORIZED", 401)
        body = request.state.raw
        with store.tx() as t:
            t.authenticate(h[7:])
            t.request = request
            t.payload = body.hex()
            yield t

    D = Depends(context, scope="function")
    r = APIRouter(prefix="/api/v1")

    @r.get("/me")
    def who(t=D):
        return dict(
            id=t.actor, role=t.role, seq=t.seq, key=t.kid, **t.get("policy", "local")
        )

    @r.post("/sources", status_code=201)
    def register(x: Source, t=D):
        t.allow("AGENT")
        return once(t, lambda: m.register(t, x))

    @r.get("/sources/{id}")
    def source(id: str, t=D):
        t.allow("AGENT", "OPERATOR")
        return m.source(t, id)

    @r.post("/memories", status_code=201)
    def create(x: Memory, t=D):
        t.allow("AGENT")
        return once(
            t,
            lambda: m.write(
                t, x.content, x.source_id, memory_type=x.memory_type, expires=x.expires
            ),
        )

    @r.get("/memories")
    def memories(
        cursor: int = Query(0, ge=0),
        limit: int = Query(50, ge=1, le=100),
        q: str = Query("", max_length=100),
        t=D,
    ):
        t.allow("AGENT", "OPERATOR")
        rows = t.all(
            "select rowid as pos,* from versions where rowid>? and state!='SUPERSEDED' and instr(lower(json_extract(body,'$.content')),lower(?))>0 order by rowid limit ?",
            cursor,
            q,
            limit + 1,
        )
        return dict(
            items=[
                m.unpack(t, v)
                for v in rows[:limit]
                if t.role != "AGENT" or m.eligible(t, m.unpack(t, v))
            ],
            cursor=rows[limit - 1]["pos"] if len(rows) > limit else None,
        )

    @r.get("/memories/{id}")
    def read(id: str, t=D):
        t.allow("AGENT", "OPERATOR")
        v = m.current(t, id)
        check(t.role != "AGENT" or m.eligible(t, v))
        return v

    @r.get("/memories/{id}/history")
    def history(id: str, t=D):
        t.allow("OPERATOR")
        return [
            m.unpack(t, v)
            for v in t.all(
                "select * from versions where memory=? order by number desc limit 100",
                id,
            )
        ]

    @r.patch("/memories/{id}")
    def edit(id: str, x: Edit, t=D):
        t.allow("AGENT")

        def run():
            v = m.current(t, id)
            check(t.actor == v["writer"] or t.role == "ADMIN", "FORBIDDEN", 403)
            check(
                x.expected_revision == v["revision"] and m.eligible(t, v),
                "STALE_VERSION",
                409,
            )
            return m.write(
                t,
                x.content,
                parents=[v],
                op="UPDATED_FROM",
                memory_type=v["memory_type"],
                previous=v,
            )

        return once(t, run)

    @r.post("/memories/{id}/verify")
    def verify(id: str, t=D):
        v = read(id, t)
        return dict(integrity="VERIFIED", version=v["version"], hash=v["hash"])

    @r.get("/audit/verify")
    def audit_verify(t=D):
        t.allow("OPERATOR", "VIEWER")
        prev = ""
        for i, row in enumerate(t.sql("select * from audit order by seq"), 1):
            d = json.loads(row["body"])
            check(
                d["seq"] == i and d["previous"] == prev and row["hash"] == digest(d),
                f"AUDIT_FAILURE_{i}",
                503,
            )
            prev = row["hash"]
        return dict(verified=True, seq=t.seq, head=prev)

    @r.get("/audit")
    def audit(before: int = 2**62, limit: int = Query(100, ge=1, le=200), t=D):
        t.allow("OPERATOR", "VIEWER")
        return [
            json.loads(v["body"])
            for v in t.all(
                "select * from audit where seq<? order by seq desc limit ?",
                before,
                limit,
            )
        ]

    @r.get("/audit/{seq}")
    def event(seq: int, t=D):
        t.allow("OPERATOR", "VIEWER")
        return json.loads(t.one("select body from audit where seq=?", seq)["body"])

    from . import gateway

    gateway.routes(r, D, once)
    from . import recovery

    recovery.routes(r, D, once)
    from . import research

    research.routes(r, D, once)
    app.include_router(r)
    if Path("frontend/dist/index.html").exists():
        app.mount("/", StaticFiles(directory="frontend/dist", html=True))
    return app


def once(t, run):
    key = t.request.headers.get("Idempotency-Key")
    if not key:
        return run()
    check(len(key) <= 128, "INVALID_KEY", 422)
    id = digest([t.actor, key])
    stamp = digest([t.request.method, t.request.url.path, t.payload])
    if t.all("select id from objects where kind='retry' and id=?", id):
        v = t.get("retry", id)
        check(v["stamp"] == stamp, "KEY_REUSE", 409)
        if not t.request.url.path.endswith("/commit"):
            check(t.seq == v["seq"], "STALE_RETRY", 409)
            if t.request.url.path.endswith("/retrievals"):
                manifest = v["result"]["manifest"]
                check(
                    manifest["data"]["expires"] > t.now
                    and all(
                        m.eligible(t, m.version(t, k))
                        for k in manifest["data"]["evidence"]
                    ),
                    "STALE_RETRY",
                    409,
                )
        return v["result"]
    result = run()
    t.put("retry", id, dict(stamp=stamp, result=result, seq=t.seq))
    return result


app = create_app()
