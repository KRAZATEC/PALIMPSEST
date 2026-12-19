# Phase evidence
| Phase | Implementation and verification |
|---|---|
| 0 | Empty repository initialized. Architecture decision in adr/001.md, threat model in research. |
| 1 | Alembic, UUID records, roles, hash and persistence. See tests/test_foundation.py and test_http.py. |
| 2 | Ed25519 envelopes, immutable updates, signed external checkpoint and redacted chain. Offline terminal key revocation. |
| 3 | Version DAG, validated new-child transformations, bounded graph queries. Diamond, cycle and missing-node tests. |
| 4 | Conservative risk union, informational rewrites, structured contextual rules and time injection. |
| 5 | FTS, evidence, confirmation and simulated execution. See test_gate.py and test_hardening.py. |
| 6 | Preview, exact commit, quarantine, tombstones, deterministic rebuild, restoration, stale backup and fault drill. See test_recovery.py. |
| 7 | Python wheel, synchronous HTTP SDK, restart and synthetic demo. |
| 8 | Six golden fixtures, 120-case corpus, 12 controlled comparisons. See test_benchmark.py. |
| 9 | Eight console views, two Vitest helper checks and live Edge smoke script. |
| 10 | Three profiles, race, replay, expiry and tamper cases, local CI commands and Windows workflow. |
| 11 | README, API schema, operational guide, report, recording, wheel and source bundle. |

The phase numbers group delivered capabilities. Several foundations were implemented and tested together. There is no claim of separate reviewed phase commits. The source is hosted at [KRAZATEC/PALIMPSEST](https://github.com/KRAZATEC/PALIMPSEST).

## Acceptance boundaries
The data model is compact. Credentials live on principals. Version rows hold logical identity, transformation, taint and credibility. Signed JSON objects hold actions, approvals, manifests, policy and recoveries under the checkpoint. Immutable dependency edges are operational. Non-causal SUPPORTS and CONTRADICTS editing, rich policy authoring, dynamic capability grants, online principal issuance and signing-key rotation are deferred. The recovery endpoint computes a fresh plan on commit. An invalid checkpoint blocks all reads before individual audit diagnostics. There is no read-only damaged-database UI.

The console uses transient bearer auth, bounded lists and a synchronous experiment. It has no background job queue, automatic redraw of the entire large graph or comprehensive accessibility audit. Browser verification exercised an administrator journey. The backend enforces the other roles. The SDK exposes typed method signatures with dictionary responses. Type checking is partial for unannotated Python internals.

Local tests and fresh-environment details are in the project report. See GitHub Actions for hosted workflow results. No second physical machine, production penetration test or independent evaluation was used for the report. No project license was selected. Dependencies retain their respective licenses. See the npm lockfile and Python package metadata. Do not assume distribution rights.
