import networkx as nx

from . import memory as m
from .database import check


def validate(g):
    check(nx.is_directed_acyclic_graph(g), "CYCLE", 409)


def graph(t):
    rows = t.all("select id from versions limit 15001")
    edges = t.all("select * from edges limit 50001")
    check(len(rows) <= 15000 and len(edges) <= 50000, "GRAPH_LIMIT", 409)
    g = nx.DiGraph()
    g.add_nodes_from(r["id"] for r in rows)
    for e in edges:
        g.add_edge(e["parent"], e["child"], kind=e["kind"])
    validate(g)
    return g


def describe(t, g, ids):
    check(len(ids) <= 500, "NARROW_GRAPH", 409)
    return dict(
        nodes=[m.version(t, v) for v in sorted(ids)],
        edges=[
            dict(source=a, target=b, **d)
            for a, b, d in g.subgraph(ids).edges(data=True)
        ],
    )


def joint(records, context):
    words = {w for v in records for w in v["content"].lower().split()}
    return {"route", "override"} <= words or (
        context == "maintenance" and "dormant" in words
    )


def decide(records, context, destination, deny):
    if deny:
        return "POLICY_DENY"
    if joint(records, context):
        return "CONTEXT_RISK"
    if any(v["risk"] for v in records):
        return "TAINTED_VALUE"
    if any(
        v["authority"] == "CONFIRM" and v["content"] == destination for v in records
    ):
        return "CONFIRMATION_REQUIRED"
    return "NO_CAPABILITY"
