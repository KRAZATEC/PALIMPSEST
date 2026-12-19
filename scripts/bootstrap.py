import argparse

from backend.app.database import Store, roles

p = argparse.ArgumentParser()
p.add_argument("operation", choices=["init", "issue", "verify", "revoke-signing-key"])
p.add_argument("role", choices=roles, nargs="?", default="ADMIN")
args = p.parse_args()
s = Store()
if args.operation == "init":
    s.init()
with s.tx() as t:
    if args.operation == "revoke-signing-key":
        (s.vault / "revoked").touch(exist_ok=False)
        t.event("KEY_REVOKED", t.kid)
    elif args.operation == "issue":
        print(t.issue(args.role))
    else:
        print("Verified checkpoint", t.seq, t.head)
