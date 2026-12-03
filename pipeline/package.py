"""`civ package`: zip the static site (uploadable to any static host) plus a source bundle.

dist/civ-atlas-usa-<version>-site.zip    web/ as-is (index.html at the zip root) + source bundle inside /source/
dist/civ-atlas-usa-<version>-source.zip  code, docs, tests (no downloaded data, no caches)
"""
import json
import zipfile
from pathlib import Path

from .core import paths

SOURCE_INCLUDE = ["pipeline", "tests", "docs", "web/js", "web/css", "web/dev", "web/index.html", "civ.py", "pyproject.toml",
                  "README.md", "DECISIONS.md", "LICENSE", "CLAUDE.md", ".gitignore"]
SKIP_PARTS = {"__pycache__", ".DS_Store", ".venv"}


def _files(rel):
    p = paths.ROOT / rel
    if p.is_file():
        yield p
    elif p.is_dir():
        for f in sorted(p.rglob("*")):
            if f.is_file() and not (set(f.relative_to(paths.ROOT).parts) & SKIP_PARTS) and f.suffix not in (".pyc",):
                yield f


def run():
    version = json.loads((paths.WEB_DATA / "meta.json").read_text())["version"]
    paths.DIST.mkdir(exist_ok=True)
    src_zip = paths.DIST / f"civ-atlas-usa-{version}-source.zip"
    with zipfile.ZipFile(src_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in SOURCE_INCLUDE:
            for f in _files(rel):
                z.write(f, f"civ-atlas-usa-{version}/{f.relative_to(paths.ROOT)}")
    site_zip = paths.DIST / f"civ-atlas-usa-{version}-site.zip"
    n = 0
    with zipfile.ZipFile(site_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(paths.WEB.rglob("*")):
            if f.is_file() and not (set(f.parts) & SKIP_PARTS):
                z.write(f, str(f.relative_to(paths.WEB)))
                n += 1
        z.write(src_zip, f"source/{src_zip.name}")
    for p in (site_zip, src_zip):
        print(f"  {p.relative_to(paths.ROOT)}  {p.stat().st_size / 1e6:.1f} MB")
    print(f"  site: {n} files; upload the contents of the site zip to any static host (index.html at the root).")
