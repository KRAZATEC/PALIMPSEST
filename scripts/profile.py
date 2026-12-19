import json
import math
import os
import platform
import statistics
import tempfile
import time
from pathlib import Path

import psutil

from backend.app import core, gateway, recovery
from backend.app import memory as m
from backend.app.database import Store
from backend.app.schemas import Source


def timed(samples, name, fn):
    start = time.perf_counter()
    result = fn()
    samples.setdefault(name, []).append((time.perf_counter() - start) * 1000)
    return result


def measure(n):
    with tempfile.TemporaryDirectory() as tmp:
        s = Store(tmp)
        s.init()
        samples = {}
        roots = []
        with s.tx() as t:
            token = t.issue("ADMIN")
        start = time.perf_counter()
        with s.tx() as t:
            t.authenticate(token)
            src = m.register(t, Source(label="profile"))
            for i in range(n):
                if i % 5 == 0:
                    root = timed(
                        samples, "write", lambda: m.write(t, f"cluster{i}", src["id"])
                    )
                    roots.append(root["version"])
                else:
                    timed(
                        samples,
                        "write",
                        lambda: m.write(
                            t,
                            f"cluster{i - i % 5} child {i}",
                            parents=[root],
                            op="SUMMARIZES",
                        ),
                    )
        throughput = n / (time.perf_counter() - start)
        size = sum(f.stat().st_size for f in Path(tmp).rglob("*") if f.is_file())
        for j in range(12):
            start = time.perf_counter()
            with s.tx() as t:
                t.authenticate(token)
                timed(samples, "verify", lambda: m.version(t, roots[j]))
                timed(
                    samples,
                    "recall",
                    lambda: gateway.retrieve(
                        t, gateway.Recall(query=f"cluster{5 * j}", session_id="profile")
                    ),
                )
                timed(samples, "graph", lambda: core.graph(t))
                p = timed(
                    samples,
                    "plan",
                    lambda: recovery.plan(
                        t, recovery.Incident(target=roots[j], reason="profile")
                    ),
                )
                timed(samples, "apply", lambda: recovery.apply(t, p))
                before = time.perf_counter()
            samples.setdefault("checkpoint_commit", []).append(
                (time.perf_counter() - before) * 1000
            )
            samples.setdefault("combined", []).append(
                (time.perf_counter() - start) * 1000
            )
        proc = psutil.Process().memory_info()
        return dict(
            atoms=n,
            bytes=size,
            write_per_second=throughput,
            peak_working_set=getattr(proc, "peak_wset", None),
            rss=proc.rss,
            ms={
                k: dict(
                    n=len(v),
                    p50=statistics.median(v),
                    p95=sorted(v)[math.ceil(0.95 * len(v)) - 1],
                )
                for k, v in samples.items()
            },
        )


if __name__ == "__main__":
    out = dict(
        platform=platform.platform(),
        processor=platform.processor(),
        python=platform.python_version(),
        ram=psutil.virtual_memory().total,
        cores=os.cpu_count(),
        measurements=[],
    )
    for n in [100, 1000, 10000]:
        row = measure(n)
        print(row, flush=True)
        out["measurements"].append(row)
        Path("benchmark/reports/performance.json").write_text(json.dumps(out, indent=2))
