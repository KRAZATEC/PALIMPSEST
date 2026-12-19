import sqlite3

import pytest
from conftest import post, seed
from test_gate import derive, proposal

from backend.app import memory


def preview(c, v, mode="REVOKE"):
    return post(c, "security/recover/preview", target=v, reason="incident", mode=mode)


def commit(c, p, **kwargs):
    return c.post(
        "security/recover/" + p["plan_id"] + "/commit",
        json={**p["request"], **{k: p[k] for k in ("digest", "epoch", "revision")}},
        **kwargs,
    )


def test_recovery(c, store, tmp_path):
    bad = seed(c, "backup")
    derive(c)
    good = seed(c, "backup verified", kind="USER")
    x = proposal(c)
    old = tmp_path / "backup.sqlite"
    with sqlite3.connect(store.db) as db, sqlite3.connect(old) as dest:
        db.backup(dest)
    db.close()
    dest.close()
    p = preview(c, bad["source_id"])
    assert len(p["items"]) == 2 and p["independent"] == [good["version"]]
    assert preview(c, bad["source_id"]) == p
    h = {"Idempotency-Key": "one"}
    assert commit(c, p, headers=h).is_success
    assert commit(c, p, headers=h).is_success
    assert commit(c, p).status_code == 409
    assert post(c, "security/authorize", **x)["reason"] == "STALE_EPOCH"
    assert post(c, "retrievals", query="backup", session_id="s")["items"] == [good]
    assert (
        c.post(
            "memories", json=dict(content="replay", source_id=bad["source_id"])
        ).status_code
        == 409
    )
    assert c.get("audit/verify").is_success
    with sqlite3.connect(old) as src, sqlite3.connect(store.db) as dst:
        src.backup(dst)
    src.close()
    dst.close()
    assert c.get("me").status_code == 503


def test_fault(c, monkeypatch):
    v = seed(c)
    p = preview(c, v["version"])
    orig = memory.state

    def fault(*args):
        orig(*args)
        raise RuntimeError()

    monkeypatch.setattr(memory, "state", fault)
    with pytest.raises(RuntimeError):
        commit(c, p)
    assert p == preview(c, v["version"])
    seed(c)
    assert commit(c, p).status_code == 409


def test_proof(c):
    v = seed(c, "backup")
    derive(c, "identical")
    for f in ["east", "east"]:
        seed(c, "identical", kind="USER", family=f)
    assert not preview(c, v["version"])["items"][-1]["repair"]
    seed(c, "identical", kind="USER", family="west")
    p = preview(c, v["version"])
    r = commit(c, p).json()["items"][-1]
    assert r["repair"] == "RECOMPUTE"
    assert len(c.get("graph/" + r["replacement"] + "/parents").json()["nodes"]) == 3


def test_missing_checkpoint(store, c):
    store.pin.unlink()
    assert c.get("me").status_code == 503
