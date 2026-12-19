import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import HTTPException

from .crypto import canonical, digest, sha, sign, uid, valid

roles = ("ADMIN", "OPERATOR", "AGENT", "VIEWER", "RESEARCHER")


def check(ok, code="NOT_FOUND", status=404):
    if not ok:
        raise HTTPException(status, code)


class Store:
    def __init__(self, home=None, clock=time.time):
        self.home = Path(home or os.getenv("PAL_HOME", ".local"))
        self.clock = clock
        self.vault = self.home / "vault"
        self.pin = self.vault / "checkpoint.json"
        self.secret = self.vault / "private"
        self.db = self.home / "memory.db"

    def init(self):
        c = Config("backend/alembic.ini")
        c.attributes["home"] = self.home
        command.upgrade(c, "head")
        self.vault.mkdir(mode=0o700, exist_ok=True)
        with self.tx(initial=True) as t:
            check(
                not self.pin.exists()
                and not t.seq
                and not t.all("select * from principals"),
                "EXISTING",
                409,
            )
            with self.secret.open("xb") as f:
                self.secret.chmod(0o600)
                f.write(Ed25519PrivateKey.generate().private_bytes_raw())
            t.load()
            t.put("policy", "local", dict(epoch=0, revision=1, deny=False))
            t.event("INIT", t.kid)

    @contextmanager
    def tx(self, initial=False):
        check(self.db.is_file(), "INITIALIZE_OR_RECONCILE", 503)
        db = sqlite3.connect(self.db, timeout=10, check_same_thread=False)
        db.row_factory = sqlite3.Row
        try:
            db.execute("pragma foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            t = Transaction(self, db)
            if not initial:
                try:
                    check(not (self.vault / "revoked").exists(), "KEY_REVOKED", 503)
                    t.load()
                    anchor = json.loads(self.pin.read_text())
                    check(
                        valid(t.pub, anchor["data"], anchor["sig"])
                        and anchor["data"] == t.snapshot(),
                        "CHECKPOINT_MISMATCH",
                        503,
                    )
                except (OSError, KeyError, ValueError, TypeError):
                    raise HTTPException(503, "VAULT_UNAVAILABLE")
            yield t
            if t.dirty:
                snap = t.snapshot()
                tmp = self.pin.with_suffix(".pending")
                with tmp.open("w") as f:
                    f.write(canonical(dict(data=snap, sig=sign(t.key, snap))))
                    f.flush()
                    os.fsync(f.fileno())
                tmp.replace(self.pin)
                db.commit()
            else:
                db.rollback()
        finally:
            db.close()


class Transaction:
    def __init__(self, store, db):
        self.store = store
        self.sql = db.execute
        self.actor = "LOCAL"
        self.role = "ADMIN"
        self.now = int(store.clock())
        self.dirty = False
        self.seq, self.head = self.sql(
            "select coalesce(max(seq),0),coalesce(hash,'') from audit"
        ).fetchone()

    def load(self):
        self.key = Ed25519PrivateKey.from_private_bytes(self.store.secret.read_bytes())
        self.pub = self.key.public_key()
        self.kid = sha(self.pub.public_bytes_raw().hex())

    def all(self, q, *args):
        return [dict(r) for r in self.sql(q, args)]

    def one(self, q, *args):
        r = self.sql(q, args).fetchone()
        check(r)
        return dict(r)

    def get(self, kind, id):
        return json.loads(
            self.one("select body from objects where kind=? and id=?", kind, id)["body"]
        )

    def put(self, kind, id, data):
        self.sql(
            "insert or replace into objects values(?,?,?)", (kind, id, canonical(data))
        )

    def snapshot(self):
        tables = [
            "principals",
            "sources",
            "versions",
            "edges",
            "objects",
            "audit",
            "sqlite_master",
            "search_content",
        ]
        return dict(
            domain="checkpoint/1",
            key=self.kid,
            seq=self.seq,
            head=self.head,
            state={
                name: digest(
                    [
                        tuple(row)
                        for row in self.sql(f"select * from {name} order by rowid")
                    ]
                )
                for name in tables
            },
            revoked=[
                r[0]
                for r in self.sql(
                    "select id from objects where kind='revoked' order by id"
                )
            ],
            policy=self.get("policy", "local"),
        )

    def event(self, kind, target, **details):
        self.seq += 1
        data = dict(
            seq=self.seq,
            at=self.now,
            actor=self.actor,
            event=kind,
            target=target,
            previous=self.head,
            **details,
        )
        self.head = digest(data)
        self.sql(
            "insert into audit values(?,?,?)", (self.seq, canonical(data), self.head)
        )
        self.dirty = True

    def issue(self, role):
        check(role in roles, "UNKNOWN_ROLE", 422)
        token = secrets.token_urlsafe(32)
        id = uid()
        self.sql(
            "insert into principals values(?,?,?,?,1)",
            (id, role, sha(token), self.now + 86400),
        )
        self.event("ISSUE", id, role=role)
        return token

    def authenticate(self, token):
        row = self.sql(
            "select * from principals where token=? and expiry>? and enabled=1",
            (sha(token), self.now),
        ).fetchone()
        check(row, "UNAUTHORIZED", 401)
        self.actor, self.role = row["id"], row["role"]

    def allow(self, *roles):
        check(self.role == "ADMIN" or self.role in roles, "FORBIDDEN", 403)
