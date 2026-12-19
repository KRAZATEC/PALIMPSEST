# Service and SDK operations
## How a request moves
The frontend and SDK call the same FastAPI router. A request enters a scoped transaction, verifies the external checkpoint and resolves the bearer hash to an enabled, unexpired principal. SQLAlchemy runs the Alembic migration. The runtime uses parameterized sqlite3 transactions with foreign keys and a ten-second lock timeout. One directory is one shared workspace. There is no online registration.

An atom has a logical id and an exact version. Immutable body fields include SHA-256 of the original UTF-8, source digest, creation and expiry seconds, writer, type, parent IDs, operation, manifest reference, risk, families, authority and key fingerprint. Compact JSON uses sorted keys and ASCII escaping. Ed25519 authenticates the service envelope. The service can sign a false claim. Status is a separate projection covered by the signed state checkpoint. SQL triggers reject ordinary history changes. FTS5 supplies candidates, with eligibility checked from the authoritative version. NetworkX materializes up to 15,000 vertices and 50,000 edges. The visual graph returns at most 500 vertices. Use a selected version and depth for larger sets. Recovery rejects more than 1,000 affected vertices.

## Access
| Role | Operations |
|---|---|
| ADMIN | All routes, registry claims, policy and credential disabling |
| OPERATOR | Shared investigation, forensic reads, confirmations and recovery |
| AGENT | External/tool ingest, own edits, transformations, shared operational reads, proposals and own simulated execution |
| VIEWER | Redacted overview, events and audit check |
| RESEARCHER | Isolated corpus execution and reports |

All roles can read their own context. Issue credentials offline with `python -m scripts.bootstrap issue ROLE`. Tokens last 24 hours. Disable other principals in Configuration. The web client keeps its token in memory. Reloading disconnects it. Avoid shared browser profiles. The memory listing is a workspace inventory. Use POST /retrievals for evidence and GET /memories/{id}/history for forensic versions. UTC seconds are displayed in local browser time. Fields in braces in API paths are identifiers. A 409 requires a fresh review, a 503 requires investigation. Use the generated OpenAPI JSON for exact request schemas.

## SDK sequence
```python
import os
from palimpsest import MemoryClient
with MemoryClient("http://127.0.0.1:8000", os.environ["PAL_TOKEN"]) as client:
    origin = client.source("Imported schedule")
    atom = client.remember("Backups occur on Sundays", origin["id"])
    result = client.recall("Backups", "inform", "session-1")
    summary = client.derive("Sunday backup window", result)
    paths = client.trace(summary["version"])
    data = client.recall("backup", "notify", "session-2")
    decision = client.authorize("demo-recipient", data)
    assert decision["decision"] == "DENY"
```
Supply a stable key to remember for a repeat of identical bytes. Retries of supported mutations reject changed payloads. Retried results become stale on subsequent events except for completed recovery receipts. The SDK has a timeout and no automatic retries. HTTP failures raise MemoryErrorResponse. See scripts/demo.py for the operator workflow.

## Allowlisted simulation
Only an administrator may originate a SYSTEM_REGISTRY value. Its entire content must equal the proposed destination. An eligible registry value only enables REQUIRE_CONFIRMATION. Untrusted evidence, route plus override together, dormant during maintenance, or a policy-wide deny take precedence. A manifest binds the authenticated actor, purpose, context, session, version digests, policy, epoch and five-minute deadline. Every transform consumes the whole returned set. Derived values are informational. Raw source claims by agents remain unverified.

Use an OPERATOR or ADMIN credential for `approve(action)`, then the original proposer for `simulate_execute(action)`. Review the destination, evidence and digest first. Both transitions recheck the proposal, and execution consumes stored approval. An ADMIN can also hold both permissions. An audit event is the only simulated effect. No arbitrary tools are registered.

## Recovery and backups
Preview from an exact version or source. The plan binds actor, reason, mode, sequence, epoch, paths and support. Confirmed dependencies are revoked. Potential-context outputs are quarantined. Source-level actions block future ingest against that source. RESTORE preserves the old tombstone and creates a new identity. RECOMPUTE makes an exact copy supported by two eligible direct verified roots of the same hash and type from distinct families outside the old lineage. No generative repair is attempted. Families are administrator assertions. The independent list shows verified roots outside the affected set. It does not certify the semantic truth of unaffected claims. To review a committed plan, request GET /security/recover/{plan_id}.

Stop writers. Run `python -m scripts.backup save memory.bak` to use SQLite online backup into a fresh path. Keep the live vault protected separately from the database backup. Run `python -m scripts.backup check memory.bak` against that vault. Any later event invalidates the old backup. For a matching snapshot, stop the service, preserve the original database and sidecars for forensics, place the verified copy in a clean database location as memory.db with the current protected vault and run `python -m scripts.bootstrap verify` before restart. Never copy a stale vault over a newer one. A mismatch blocks service. There is no automatic ledger merge or emergency bypass.

If the signing key is compromised, stop service. The offline command `python -m scripts.bootstrap revoke-signing-key` permanently locks that workspace. Preserve evidence and start a separate trusted workspace. Key rotation in place is unsupported.
