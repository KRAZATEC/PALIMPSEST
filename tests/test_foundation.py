import hashlib
import sqlite3

import pytest
from conftest import seed
from fastapi.testclient import TestClient

from backend.app.database import Store
from backend.app.main import create_app


def test_roundtrip(store, login):
    c = login("AGENT")
    v = seed(c)
    assert v["hash"] == hashlib.sha256(v["content"].encode()).hexdigest()
    assert v["state"] == "ACTIVE"
    c2 = TestClient(create_app(Store(store.home)), headers=c.headers)
    assert c2.get("/api/v1/memories/" + v["id"]).json() == v
    assert c.get("memories").json()["items"] == [v]
    assert c2.get("/ready").is_success


def test_scope(login):
    c = login("AGENT")
    assert c.post("sources", json={"label": "x", "role": "ADMIN"}).status_code == 422
    assert c.post("sources", json={"label": "x", "kind": "USER"}).status_code == 403
    assert (
        c.post("memories", json={"source_id": "no", "content": "x"}).status_code == 404
    )
    assert login("VIEWER").post("sources", json={"label": "x"}).status_code == 403
    c.headers.clear()
    assert c.post("sources", json={"label": "x"}).status_code == 401


def test_revision(c):
    v = seed(c)
    path = "memories/" + v["id"]
    edit = dict(content="revised", expected_revision=1)
    assert c.patch(path, json=edit).json()["parents"] == [v["version"]]
    assert c.patch(path, json=edit).status_code == 409
    assert c.get(path + "/history").json()[1]["content"] == v["content"]
    assert c.post(path + "/verify").is_success
    assert c.get("audit/verify").is_success


@pytest.mark.parametrize(
    "sql",
    [
        "delete from audit",
        "update versions set signature='0'",
        "update versions set body='{}'",
        "update versions set state='REVOKED'",
        "update principals set role='AGENT'",
        "delete from sources",
    ],
)
def test_tamper(sql, c, store):
    seed(c)
    with sqlite3.connect(store.db) as db:
        for (name,) in db.execute(
            "select name from sqlite_master where type='trigger'"
        ).fetchall():
            db.execute("drop trigger " + name)
        db.execute(sql)
    assert c.get("memories").status_code == 503
