import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import post, seed
from test_gate import derive, proposal
from test_recovery import commit, preview

from backend.app.crypto import canonical, sha


def test_utf8():
    assert sha("e\u0301") != sha("é")
    assert canonical({"z": 1, "a": 2}) == '{"a":2,"z":1}'


def test_paging(c):
    a = seed(c)
    b = seed(c)
    first = c.get("memories?limit=1").json()
    assert first["items"] == [a]
    assert c.get("memories?cursor=" + str(first["cursor"])).json()["items"] == [b]
    assert c.get("memories?limit=101").status_code == 422


def test_race(c):
    v = seed(c)
    plan = preview(c, v["version"])
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: commit(c, plan).status_code, range(2)))
    assert sorted(results) == [200, 409]


def test_restore(c):
    v = seed(c, "notice")
    assert commit(c, preview(c, v["version"])).is_success
    for f in ("a", "b"):
        seed(c, "notice", kind="USER", family=f)
    result = commit(c, preview(c, v["version"], "RESTORE")).json()["items"][0]
    assert result["replacement"] != v["version"]
    assert c.get("memories/" + v["id"]).json()["state"] == "REVOKED"


def test_deny_and_expiry(c, store):
    v = seed(c, "recipient", kind="SYSTEM_REGISTRY")
    x = proposal(c, "recipient")
    post(c, "policies", expected_revision=1, deny=True)
    assert post(c, "security/authorize", **x)["reason"] == "STALE_POLICY"
    assert (
        post(c, "security/authorize", **proposal(c, "recipient"))["reason"]
        == "POLICY_DENY"
    )
    post(c, "memories", source_id=v["source_id"], content="expired", expires=1)
    assert post(c, "retrievals", query="expired", session_id="x")["items"] == []


def test_recall_retry(c):
    v = seed(c)
    args = dict(
        json={"query": "Backups", "session_id": "s"},
        headers={"Idempotency-Key": "recall"},
    )
    assert c.post("retrievals", **args).json()["items"]
    assert commit(c, preview(c, v["version"])).is_success
    assert c.post("retrievals", **args).status_code == 409


def test_revoke_principal(login, c):
    a = login("AGENT")
    post(c, "principals/" + a.get("me").json()["id"] + "/disable")
    assert a.get("me").status_code == 401


def test_expired_credential(c, store):
    store.clock = lambda: 10**10
    assert c.get("me").status_code == 401


@pytest.mark.parametrize("mode", ["unknown", "revoked", "edges", "audit", "index"])
def test_key_edge_audit(c, store, mode):
    seed(c, "backup")
    derive(c)
    if mode == "revoked":
        (store.vault / "revoked").touch()
    elif mode == "unknown":
        store.secret.write_bytes(bytes(32))
    else:
        with sqlite3.connect(store.db) as db:
            if mode == "edges":
                db.execute("drop trigger lock_edges_DELETE")
                db.execute("delete from edges")
            elif mode == "index":
                db.execute("delete from search")
            else:
                db.execute("drop trigger lock_audit_DELETE")
                db.execute("delete from audit where seq=(select max(seq) from audit)")
        db.close()
    assert c.get("me").status_code == 503


def test_researcher(login):
    c = login("RESEARCHER")
    assert c.get("memories").status_code == 403
    assert c.get("audit").status_code == 403
    assert c.get("benchmarks/runs/latest").json() is None
