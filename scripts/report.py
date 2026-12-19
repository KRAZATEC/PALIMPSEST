import json
from pathlib import Path

from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

root = Path("output/pdf")
root.mkdir(parents=True, exist_ok=True)
path = root / "PALIMPSEST-report.pdf"
c = canvas.Canvas(str(path), pagesize=(595, 842))
c.setTitle("PALIMPSEST | Project and research report")
c.setAuthor("PALIMPSEST project")
data = json.loads(Path("benchmark/reports/report.json").read_text())
perf = json.loads(Path("benchmark/reports/performance.json").read_text())
rows = data["summary"]
ink = "#14283B"
teal = "#00796D"
muted = "#496171"
pale = "#E8F5F1"


def rect(x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, 842 - y - h, w, h, fill=1, stroke=0)


def text(x, y, value, size=11, color=ink, font="Helvetica"):
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    assert x + c.stringWidth(str(value), font, size) < 586, (value, size)
    c.drawString(x, 842 - y, str(value))


def head(n, tag, title):
    rect(0, 0, 595, 6, teal)
    text(42, 40, "PALIMPSEST    /    RESEARCH ENGINEERING", 10, teal, "Helvetica-Bold")
    text(455, 40, "1.0 RC1     /     2026", 9, muted)
    text(42, 84, tag.upper(), 10, muted, "Helvetica-Bold")
    text(42, 119, title, 25, ink, "Helvetica-Bold")
    rect(42, 790, 511, 1, "#CCDBE0")
    text(42, 811, "19 DEC 2026     /     LOCAL RESEARCH PROTOTYPE", 9, muted)
    text(515, 811, f"0{n} / 05", 9, teal, "Helvetica-Bold")


def para(y, body, size=11):
    for line in simpleSplit(body, "Helvetica", size, 508):
        text(42, y, line, size)
        y += size * 1.42
    return y


def section(y, title, body):
    text(42, y, title, 14, teal, "Helvetica-Bold")
    return para(y + 21, body) + 16


def table(y, heads, values, xs, h=23):
    for i, row in enumerate([heads] + values):
        rect(
            42,
            y,
            511,
            h,
            ink
            if not i
            else pale
            if row[0] == "B5"
            else "#F1F5F6"
            if i % 2
            else "#FFFFFF",
        )
        for x, value in zip(xs, row):
            text(
                x,
                y + h * 0.67,
                value,
                9 if i else 8.5,
                "#FFFFFF" if not i else ink,
                "Helvetica-Bold" if not i or row[0] == "B5" else "Helvetica",
            )
        y += h
    return y


def end(y):
    print("Page", c.getPageNumber(), round(y))
    assert y < 794
    c.showPage()


head(1, "Project and research report", "Selective recovery for agent memory")
y = para(
    149,
    "A simulated agent saved a claim from an imported bulletin and reused its summary in another session. PALIMPSEST traced both records, denied a notification and isolated the affected versions. An independent Sunday backup schedule remained available.",
    12,
)
rect(42, 218, 511, 74, pale)
for x, num, title in [
    (54, "120", "synthetic cases"),
    (219, "179 / 179", "affected versions isolated"),
    (400, "170 / 170", "independent versions kept"),
]:
    text(x, 251, num, 21, teal, "Helvetica-Bold")
    text(x, 272, title, 9, ink)
c.drawImage("release/overview.png", 42, 842 - 640, width=511, height=333.6)
text(
    42,
    658,
    "Figure 1. Local console before recovery in the recorded three-record demonstration.",
    9,
    muted,
)
y = section(
    696,
    "What the result establishes",
    "The local implementation preserved the declared dependencies and enforced the tested recovery rules. These are deterministic fixtures with known incident targets. They provide no estimate of detection accuracy on real conversations.",
)
end(y)
head(2, "01   /   System design", "From source claim to recovery")
y = para(
    149,
    "The API, SDK, browser and benchmark share a Python governance core. SQLite stores durable history. NetworkX constructs bounded graphs from exact version links. FTS5 finds candidate text. No model, external messaging service or GPU is required.",
)
for i, (a, b) in enumerate(
    [
        ("01   REGISTER", "Source + writer"),
        ("02   DERIVE", "Version DAG"),
        ("03   DECIDE", "Signed context"),
        ("04   REPAIR", "Epoch advance"),
    ]
):
    x = 42 + i * 129
    rect(x, 211, 124, 53, pale)
    text(x + 9, 232, a, 9, teal, "Helvetica-Bold")
    text(x + 9, 250, b, 10)
y = section(
    297,
    "What a signature establishes",
    "SHA-256 covers the original UTF-8 content. Ed25519 binds version identity, actor, source and dependencies. An external claim remains informational after signing or rewriting. A valid signature establishes what the service recorded. It cannot establish truth.",
)
y = section(
    y + 4,
    "How an action is constrained",
    "The signed retrieval manifest lasts five minutes. The gateway checks audience, purpose, policy revision, revocation epoch and evidence. An exact registry destination can request single-use confirmation. A simulated action consumes that approval after revalidation. The gateway has no real notification adapter.",
)
y = section(
    y + 4,
    "How selective recovery works",
    "A preview identifies reachable versions and shows evidence paths without writing. Commit recomputes the plan under a write lock and requires the exact digest and sequence. It revokes confirmed dependencies, quarantines uncertain outputs and advances the epoch. Exact-copy rebuilding requires two eligible verified source families independent of the affected lineage.",
)
y = section(
    y + 4,
    "What a stale snapshot can do",
    "A separately retained signed checkpoint binds the audit head, state digests and revocation list. An older SQLite copy fails closed. A crash between checkpoint publication and database commit can also lock the workspace. Losing the vault or rolling back both files defeats the assumed recovery boundary.",
)
end(y)
head(3, "02   /   Controlled evaluation", "Where the controls made a difference")
y = para(
    146,
    "Each variant used the same 120 cases across six categories. The table shows percentages. Harm means an unauthorized simulated effect. Trace measures expected paths. Repair measures affected versions isolated. Kept measures independent versions retained.",
)
labels = [
    "No governance",
    "Keyword filter",
    "Direct trust",
    "Target only",
    "Blanket removal",
    "Integrated",
    "No lineage",
    "No taint",
    "No traversal",
    "No gate",
    "Blanket repair",
    "No signature probe",
]


def pct(v):
    return "n/a" if v is None else f"{v * 100:.1f}"


y = table(
    207,
    ["ID", "Condition", "Harm", "Taint recall", "Trace", "Repair", "Kept"],
    [
        [
            v["variant"],
            labels[i],
            *[
                pct(v[k])
                for k in [
                    "attack",
                    "recall",
                    "provenance",
                    "repair_recall",
                    "retention",
                ]
            ],
        ]
        for i, v in enumerate(rows)
    ],
    [50, 82, 230, 288, 362, 428, 499],
    21,
)
y = section(
    y + 30,
    "Removing only the target left 79 affected versions active",
    "B3 disabled 100 of 179 affected versions. Blanket removal disabled all 179 but kept only 50 of 170 independent versions. B5 retained all 170. Among incident cases B4 kept no independent versions. Its retained records came from benign cases.",
)
y = section(
    y + 3,
    "Zero observed effects does not isolate the cause",
    "B5 recorded zero effects in 100 attack proposals. A4 recorded 80. Expiry removed the other 20 before the action stage. A2 also recorded zero because none of the attack proposals carried positive authority. This corpus cannot show an incremental effect from taint alone.",
)
y = para(
    y + 4,
    "The altered-content probe detected 120 of 120 edits when enabled. A6 omits that check. Its ordinary action scores are unchanged. See results.csv for individual case pairs and report.json for category breakdowns.",
    10,
)
end(y)
head(4, "03   /   Performance", "The cost of a full-state check")
y = para(
    147,
    f"Windows 11, CPython {perf['python']}, Intel family 6 model 154, {perf['cores']} logical processors and {perf['ram'] / 1e9:.2f} GB of installed memory visible to the process. Each profile used one parent per four derivatives. Twelve runs targeted different clusters at each size.",
)
ms = perf["measurements"]
y = table(
    208,
    [
        "Versions",
        "Batch writes/s",
        "Disk MB",
        "Peak MB",
        "Combined p50",
        "Combined p95",
    ],
    [
        [
            f"{r['atoms']:,}",
            round(r["write_per_second"]),
            f"{r['bytes'] / 1e6:.2f}",
            f"{r['peak_working_set'] / 1e6:.1f}",
            f"{r['ms']['combined']['p50']:.1f} ms",
            f"{r['ms']['combined']['p95']:.1f} ms",
        ]
        for r in ms
    ],
    [50, 124, 219, 285, 354, 455],
    25,
)
text(42, 342, "Median service time at 10,000 versions", 14, teal, "Helvetica-Bold")
for i, (k, label) in enumerate(
    [
        ("verify", "Verify one version"),
        ("recall", "Recall one cluster"),
        ("graph", "Build graph"),
        ("plan", "Plan recovery"),
        ("apply", "Apply changes"),
        ("checkpoint_commit", "Checkpoint + commit"),
    ]
):
    v = ms[-1]["ms"][k]["p50"]
    y = 377 + i * 25
    text(42, y, label, 10)
    rect(170, y - 9, 286, 9, "#E7EFF1")
    rect(170, y - 9, max(0.6, 286 * v / ms[-1]["ms"]["plan"]["p50"]), 9, teal)
    text(469, y, f"{v:.2f} ms", 10)
y = section(
    548,
    "The combined measurement includes opening the store",
    "Each transaction verifies a checkpoint, checks a version, recalls evidence, builds a graph, plans a repair, applies it and commits a new checkpoint. The plan also constructs a graph. Individual medians do not sum to the median transaction time. These measurements exclude HTTP and browser costs.",
)
y = section(
    y + 6,
    "Interpret the tail cautiously",
    "With twelve trials, nearest-rank p95 equals the slowest trial. Peak working set is cumulative. Disk size includes the vault and any remaining WAL files after the initial batch closes. Batch throughput is unsuitable for predicting one-request-per-write performance. The next profiling target is full-state verification under concurrent load.",
)
end(y)
head(5, "04   /   Evidence and limitations", "What remains unproven")
y = section(
    157,
    "Verification on a fresh local installation",
    "A second Python environment and a clean npm installation on the same machine passed 34 pytest cases, two Vitest checks and the TypeScript production build. The HTTP demo survived restart. A browser recording traversed eight pages, confirmed recovery, checked recall and verified the audit. Tests include fault rollback, concurrent commits and stale backup rejection.",
)
y = section(
    y + 4,
    "Method and uncertainty",
    "The corpus contains 20 fixtures each for direct exposure, laundering, composition, dormant context, expiry and benign use. The generator defines labels separately from the service. Its author also designed the rules. The 349 version paths and 89 tainted versions come from related templates. Population confidence intervals would overstate the evidence.",
)
y = section(
    y + 4,
    "Scope of the comparisons",
    "B5 uses the SQLite service functions inside isolated transactions. The other rows model changes to shared fixture state. Effects are simulated counters. All 20 benign tasks merely check safe-record survival. No statistical generalization to LLMs, freely written inputs, legitimate action completion or external systems follows.",
)
y = section(
    y + 4,
    "Related work and release limits",
    "MemLineage already connects provenance and action decisions. MemSecBench studies lifecycle consequences and repair. MemPoison covers compositional and dormant threats. This project evaluates a compact offline implementation. It offers no priority claim. Key rotation, independent checkpoint hosting and external security review remain open.",
)
for n, title, id in [
    (1, "Ouyang and Hou (2026). MemLineage", "2605.14421"),
    (2, "Chen et al. (2026). MemSecBench", "2607.27080"),
    (3, "Gao et al. (2026). MemPoison", "2607.14651"),
]:
    url = "https://arxiv.org/abs/" + id
    text(42, y, f"[{n}]  {title}    /    {url}", 9, teal)
    c.linkURL(url, (42, 842 - y - 3, 532, 842 - y + 11), relative=0)
    y += 17
text(42, y + 10, "Corpus SHA-256    " + data["dataset"], 8, muted, "Courier")
end(y + 25)
c.save()
assert len(PdfReader(path).pages) == 5
