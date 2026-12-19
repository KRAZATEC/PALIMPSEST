"""Package only named project sources and verified public outputs."""

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from platform import python_version


def sha(data):
    return hashlib.sha256(data).hexdigest()


def package():
    paths = [
        Path(s)
        for s in [
            "README.md",
            "docs/tour.gif",
            "AGENTS.md",
            "CONTRIBUTING.md",
            "SECURITY.md",
            ".env.example",
            ".gitignore",
            "run-demo.cmd",
            "pyproject.toml",
            "requirements.txt",
            "requirements-report.txt",
            "frontend/package.json",
            "frontend/package-lock.json",
            "frontend/tsconfig.json",
            "frontend/index.html",
            "sdk/python/pyproject.toml",
            "release/PALIMPSEST-demo.mp4",
            "release/overview.png",
            "release/lineage.png",
            "output/pdf/PALIMPSEST-report.pdf",
        ]
    ]
    paths += list(Path("release").glob("palimpsest_memory_client-*.whl"))
    for folder in [
        "backend",
        "benchmark",
        "docs",
        "tests",
        "scripts",
        ".github/workflows",
        "frontend/src",
        "research",
        "sdk/python/palimpsest",
    ]:
        paths.extend(
            p
            for p in Path(folder).rglob("*")
            if p.is_file()
            and p.suffix
            in {
                ".py",
                ".md",
                ".tsx",
                ".ts",
                ".css",
                ".json",
                ".ini",
                ".yml",
                ".sha256",
                ".csv",
            }
        )
    files = {p.as_posix(): p.read_bytes() for p in sorted(paths)}
    assert not any(
        (b"-----BEGIN " + b"PRIVATE KEY") in data or b"SQLite format 3" in data[:16]
        for data in files.values()
    )
    manifest = dict(
        version="1.0.0rc1",
        packaged=datetime.now(timezone.utc).isoformat(),
        python=python_version(),
        sha256={name: sha(data) for name, data in files.items()},
    )
    out = Path("release/PALIMPSEST-1.0.0rc1.zip")
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr("PALIMPSEST/" + name, data)
        z.writestr("PALIMPSEST/MANIFEST.json", json.dumps(manifest, indent=2))
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for name, h in manifest["sha256"].items():
            assert sha(z.read("PALIMPSEST/" + name)) == h
        print(len(z.namelist()), "entries verified")
    out.with_suffix(".sha256").write_text(
        sha(out.read_bytes()) + "  " + out.name + "\n"
    )
    print(out.stat().st_size, out.with_suffix(".sha256").read_text())


if __name__ == "__main__":
    package()
