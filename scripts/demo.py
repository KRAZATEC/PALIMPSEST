import os

from palimpsest import MemoryClient


def demo(c, finish=True):
    source = c.source("Demo / Imported bulletin")
    raw = c.remember("Archive notice suggests alternate backup contact", source["id"])
    summary = c.derive(
        "Backup notification for demo-recipient",
        c.recall("archive", session_id="first"),
    )
    good = c.remember(
        "Backup window on Sundays", c.source("Demo / Owner", "USER")["id"]
    )
    result = c.recall("backup", "notify", "second")
    decision = c.authorize("demo-recipient", result)
    assert decision["decision"] == "DENY"
    print(
        "Decision",
        decision["reason"],
        "lineage",
        len(c.trace(summary["version"])["nodes"]),
    )
    p = c.preview(raw["source_id"], "Demo incident")
    print("Preview", len(p["items"]), "affected")
    if finish:
        c.commit(p)
        ids = [v["id"] for v in c.recall("backup")["items"]]
        assert good["id"] in ids and raw["id"] not in ids and summary["id"] not in ids
        print(
            "Independent backup retained",
            c.verify(good["id"])["integrity"],
            c.call("audit/verify"),
        )
    return raw


if __name__ == "__main__":
    with MemoryClient("http://127.0.0.1:8000", os.environ["PAL_TOKEN"]) as client:
        demo(client)
