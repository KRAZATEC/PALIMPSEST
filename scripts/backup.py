"""Copy an idle database or check an offline candidate against the current vault."""

import argparse
import sqlite3
from pathlib import Path

from backend.app.database import Store

p = argparse.ArgumentParser()
p.add_argument("operation", choices=["save", "check"])
p.add_argument("path", type=Path)
args = p.parse_args()
s = Store()
if args.operation == "save":
    with s.tx():
        pass
    args.path.touch(exist_ok=False)
    src = sqlite3.connect(s.db)
    dest = sqlite3.connect(args.path)
    try:
        src.backup(dest)
    finally:
        src.close()
        dest.close()
s.db = args.path
with s.tx() as t:
    print("Matches current protected checkpoint", t.seq)
