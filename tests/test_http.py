from palimpsest import MemoryClient

from scripts.demo import demo
from scripts.server import serve


def test_http(store):
    with store.tx() as t:
        token = t.issue("ADMIN")
    with serve(store) as url, MemoryClient(url, token) as c:
        demo(c)
        s = c.source("test")
        v = c.remember("stored", s["id"], key="same")
        assert c.remember("stored", s["id"], key="same") == v
    with serve(store) as url, MemoryClient(url, token) as c:
        assert c.call("memories/" + v["id"]) == v
