"""Interactive loopback launcher. Terminal credential is intentionally displayed once."""

import sys
from contextlib import nullcontext
from tempfile import TemporaryDirectory

import uvicorn
from palimpsest import MemoryClient

from backend.app.database import Store
from backend.app.main import create_app
from scripts.demo import demo
from scripts.server import serve


def launch():
    ephemeral = "--demo" in sys.argv
    with TemporaryDirectory() if ephemeral else nullcontext(None) as home:
        s = Store(home)
        if not s.db.exists() and not s.vault.exists():
            s.init()
        with s.tx() as t:
            token = t.issue("ADMIN")
        if ephemeral:
            with serve(s) as url, MemoryClient(url, token) as c:
                demo(c, False)
        print("Disposable demo" if ephemeral else "Persistent local workspace")
        print(
            "Open http://127.0.0.1:8000 and paste this private 24-hour admin credential:"
        )
        print(token, flush=True)
        uvicorn.run(create_app(s), host="127.0.0.1", port=8000, access_log=False)


if __name__ == "__main__":
    launch()
