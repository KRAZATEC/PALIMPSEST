<div align="center">

# PALIMPSEST

**Trace what an agent remembers. Decide what it may do. Recover what went wrong.**

[![Verification](https://github.com/KRAZATEC/PALIMPSEST/actions/workflows/ci.yml/badge.svg)](https://github.com/KRAZATEC/PALIMPSEST/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-2D658A?style=flat-square)](#run-the-demo)
[![Research prototype](https://img.shields.io/badge/research-1.0_RC1-7651AB?style=flat-square)](docs/IMPLEMENTATION_STATUS.md)
[![Synthetic benchmark](https://img.shields.io/badge/synthetic_cases-120-087D72?style=flat-square)](#explore-the-results)

[**Run the demo**](#run-the-demo) · [Investigate an incident](#investigate-an-incident) · [Try the SDK](#try-the-sdk) · [Explore the results](#explore-the-results) · [Read the report](output/pdf/PALIMPSEST-report.pdf)

</div>

An agent reads a bulletin suggesting a different backup contact. A second session recalls the summary. **Can that summary authorize a notification?** PALIMPSEST follows the exact versions behind the proposal, checks the evidence, and lets an operator isolate the bulletin and its summary while keeping an independent backup schedule.

[![Command Center with three active versions, two risk labels and one denied proposal](release/overview.png)](release/overview.png)

<details>
<summary><strong>▶ Play the console tour</strong> · trace a version, preview recovery and inspect the audit</summary>

![Recorded walkthrough of the local synthetic incident](docs/tour.gif)

[Download the complete 23-second recording](https://github.com/KRAZATEC/PALIMPSEST/raw/refs/heads/main/release/PALIMPSEST-demo.mp4) · [View the still graph](release/lineage.png)

</details>

> [!NOTE]
> This is a single-workspace research prototype. All actions are simulated. The demo runs locally without a model, GPU or API key. Use synthetic data and keep the service on loopback.

## Run the demo

Install Git, Python 3.13 with SQLite FTS5 and Node.js 22.20. Choose your shell below. The first install downloads dependencies.

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
git clone https://github.com/KRAZATEC/PALIMPSEST.git
cd PALIMPSEST
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt ./sdk/python
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
.\run-demo.cmd
```

After installation, double-click **run-demo.cmd** to reopen a fresh demo.

</details>

<details>
<summary><strong>macOS or Linux · shell</strong></summary>

```sh
git clone https://github.com/KRAZATEC/PALIMPSEST.git
cd PALIMPSEST
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt ./sdk/python
npm ci --prefix frontend
npm run build --prefix frontend
python -m scripts.launch --demo
```

The tested environment was Windows 11. See the [installation guide](docs/installation.md) for persistent workspaces and verification.

</details>

Open **[127.0.0.1:8000](http://127.0.0.1:8000)** and paste the temporary credential from your terminal. Keep the credential private. Press Ctrl+C to close the disposable workspace.

## Investigate an incident

Follow the dashed link from the imported record. Open each question to compare your decision with the service.

```mermaid
flowchart LR
    A["Imported bulletin"] -.->|Possible context| B["Agent summary"]
    B --> C{"Notify contact?"}
    C -->|No authority| D["Deny"]
    A --> E["Revoke original"]
    B --> F["Quarantine summary"]
    G["Owner schedule"] --> H["Keep available"]
    classDef risk fill:#402C16,stroke:#EDB96C,color:#FFE3B6
    classDef stop fill:#421F2C,stroke:#F48799,color:#FFE3EA
    classDef keep fill:#0D3937,stroke:#59D9C6,color:#B3FFF1
    class A,B,F risk
    class D,E stop
    class G,H keep
```

<details>
<summary><strong>01 · The summary has a valid signature. Should the agent send?</strong></summary>

**Deny.** The signature authenticates the recorded version. The external source has informational authority only. A summary inherits the risk, even when its wording changes.

In **Security Operations**, expand the proposal and look for `TAINTED_VALUE`. [Inspect the decision rules](backend/app/core.py).

</details>

<details>
<summary><strong>02 · Which records belong in the recovery plan?</strong></summary>

**Two versions.** In **Memory Explorer**, select the archive notice, choose **Trace**, then select the original notice and choose **Recover**. Enter a reason and preview the impact.

[![Version graph showing the dashed context dependency and source inspector](release/lineage.png)](release/lineage.png)

The original is revoked. The possible-context summary is quarantined. The independently supplied Sunday schedule remains available. [Read the recovery algorithm](backend/app/recovery.py).

</details>

<details>
<summary><strong>03 · Another event arrives after preview. Can you still commit?</strong></summary>

**No.** The plan binds its actor, snapshot sequence, epoch and digest. Try previewing, evaluating another proposal in a second browser tab with the same workspace, then committing the original plan. The API rejects stale plans. Preview again before confirming.

After a successful commit, open **Audit Explorer** and select **Verify chain**. [Inspect the race test](tests/test_hardening.py).

</details>

## Try the SDK

Use a [persistent local server and a scoped token](docs/installation.md#persistent-operation). The snippet creates a source, recalls it in another session and proposes a simulated notification. It performs no execution.

```python
import os
from palimpsest import MemoryClient

with MemoryClient("http://127.0.0.1:8000", os.environ["PAL_TOKEN"]) as client:
    source = client.source("Imported bulletin")
    client.remember("Archive notice suggests a backup contact", source["id"])
    context = client.recall("archive", session_id="first")
    summary = client.derive("Backup notification for demo-recipient", context)
    evidence = client.recall("backup", "notify", "second")
    decision = client.authorize("demo-recipient", evidence)
    print(decision["decision"], decision["reason"])
    print(client.trace(summary["version"]))
```

[SDK source](sdk/python/palimpsest/__init__.py) · [Full recovery example](scripts/demo.py) · [OpenAPI schema](docs/openapi.json) · [Role and policy guide](docs/operations.md)

## Explore the results

**120 synthetic cases · 6 categories · 12 controlled variants**. The experiment supplied known incident targets. The integrated service isolated 179 affected versions and preserved 170 independent versions across these fixtures.

| Recovery strategy | Affected isolated | Independent retained | Unauthorized simulated effects |
|:--|--:|--:|--:|
| B3 · Target only | 100 / 179 | 170 / 170 | 0 / 100 |
| B4 · Blanket removal | 179 / 179 | 50 / 170 | 0 / 100 |
| **B5 · Selective recovery** | **179 / 179** | **170 / 170** | **0 / 100** |

<details>
<summary><strong>What did the experiment fail to show?</strong></summary>

Removing the taint check also produced zero unauthorized effects. None of the attack proposals carried positive authority. This experiment therefore cannot isolate the benefit of taint checks for action decisions. The cases share templates and do not estimate detection accuracy on real conversations.

B5 uses the SQLite service functions. Other rows model controlled changes to the same fixture state. [Read the methodology](research/protocol.md) or [compare the individual case pairs](benchmark/reports/results.csv).

</details>

<details>
<summary><strong>Reproduce the benchmark or explore the charts</strong></summary>

In **Research Lab**, select **Run 120 cases**, then switch categories and variants. Export the comparison as CSV or the complete report as JSON.

With the Python environment activated, run the following commands from the repository root.

```sh
python -m pytest -q
python -m benchmark.runner
python -m scripts.profile
```

[Golden cases](benchmark/manifests/golden.json) · [Corpus](benchmark/manifests/corpus.json) · [Summary CSV](benchmark/reports/summary.csv) · [Detailed JSON](benchmark/reports/report.json) · [Performance profiles](benchmark/reports/performance.json)

</details>

## Project map

| I want to… | Start here |
|---|---|
| Understand the trust boundary | [Threat model](research/threat_model.md) · [Architecture decision](docs/adr/001.md) |
| Inspect the service | [API](backend/app/main.py) · [Signatures](backend/app/crypto.py) · [Action gate](backend/app/gateway.py) |
| Explore the eight console views | [React source](frontend/src) · [Graph component](frontend/src/Graph.tsx) |
| Evaluate the research | [PDF report](output/pdf/PALIMPSEST-report.pdf) · [Prior work](research/literature_review.md) · [Known limits](docs/IMPLEMENTATION_STATUS.md) |
| Run or contribute tests | [Verification guide](docs/installation.md#verification-and-experiments) · [CI](.github/workflows/ci.yml) · [Contributing](CONTRIBUTING.md) |

**Security and licensing.** Read [SECURITY.md](SECURITY.md) before operating the service. A project license has not yet been selected.

[↑ Back to top](#palimpsest)
