import networkx as nx
import pytest
from conftest import post, seed
from fastapi import HTTPException
from hypothesis import given
from hypothesis import strategies as st

from backend.app.core import decide, validate


def recall(c, q="backup", **kw):
    return dict(
        manifest=post(c, "retrievals", session_id="s", purpose="notify", query=q, **kw)[
            "manifest"
        ],
        session_id="s",
    )


def proposal(c, q="backup"):
    return dict(**recall(c, q), type="simulated_notification", destination=q)


def derive(c, content="backup summary"):
    return post(c, "graph/edges", **recall(c), content=content)


def test_diamond(c):
    v = seed(c, "backup")
    a = derive(c)
    b = derive(c)
    assert set(b["parents"]) == {v["version"], a["version"]}
    assert b["authority"] == "INFORM" and "TAINTED" in b["risk"]
    assert len(c.get("graph/" + b["version"] + "/origin").json()["edges"]) == 3
    assert c.get("graph/no/parents").status_code == 404
    assert (
        c.post("graph/edges", json=dict(**recall(c, "absent"), content="x")).status_code
        == 409
    )
    with pytest.raises(HTTPException):
        validate(nx.DiGraph([(1, 2), (2, 1)]))


def test_context(c):
    seed(c, "backup route", kind="USER")
    seed(c, "backup override", kind="USER")
    assert post(c, "security/authorize", **proposal(c))["reason"] == "CONTEXT_RISK"


def test_gate(c, login, store):
    seed(c, "backup", kind="SYSTEM_REGISTRY")
    agent = login("AGENT")
    x = proposal(agent)
    assert post(c, "security/authorize", **x)["reason"] == "AUDIENCE"
    assert (
        post(agent, "security/authorize", **(x | dict(destination="other")))["reason"]
        == "NO_CAPABILITY"
    )
    a = post(agent, "security/authorize", **x)
    path = "actions/" + a["id"]
    d = dict(digest=a["digest"])
    assert agent.post(path + "/approve", json=d).status_code == 403
    post(c, path + "/approve", **d)
    assert post(agent, path + "/execute", **d)["decision"] == "SIMULATED"
    assert agent.post(path + "/execute", json=d).status_code == 409
    store.clock = lambda: x["manifest"]["data"]["expires"]
    assert post(agent, "security/authorize", **x)["reason"] == "EXPIRED"
    x["manifest"]["data"]["actor"] = "fake"
    assert post(agent, "security/authorize", **x)["reason"] == "INVALID_MANIFEST"


@given(st.text())
def test_no_promotion(s):
    assert (
        decide([dict(content=s, authority="INFORM", risk=[])], "normal", s, False)
        != "CONFIRMATION_REQUIRED"
    )
