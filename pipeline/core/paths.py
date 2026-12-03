"""Filesystem layout shared by every stage: source -> interim -> builder -> web/data."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
SOURCE = DATA / "source"      # raw downloads, one folder per source module (cached)
INTERIM = DATA / "interim"    # tidy JSON written by each source's process()
BUILD_STATE = DATA / "build_state.json"
WEB = ROOT / "web"
WEB_DATA = WEB / "data"       # final contract files read by the front end
DOCS = ROOT / "docs"
DIST = ROOT / "dist"

for p in (SOURCE, INTERIM, WEB_DATA):
    p.mkdir(parents=True, exist_ok=True)
