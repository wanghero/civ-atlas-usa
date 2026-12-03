"""Discovery of source modules and builders, plus dependency-ordered, incremental building."""
from __future__ import annotations

import importlib
import pkgutil
import time
from pathlib import Path

from .core import paths, util

CORE_FILES = [Path(__file__).parent / "core" / f for f in ("hexgrid.py", "proj.py", "geo.py", "util.py")]


def sources():
    from . import sources as pkg
    mods = []
    for m in pkgutil.iter_modules(pkg.__path__):
        if m.name.startswith("_"):
            continue
        mod = importlib.import_module(f"{pkg.__name__}.{m.name}")
        if hasattr(mod, "META"):
            mods.append(mod)
    mods.sort(key=lambda m: m.META.get("order", 50))
    return mods


def source(sid: str):
    for m in sources():
        if m.META["id"] == sid:
            return m
    raise KeyError(f"unknown source {sid!r}")


def builders():
    from . import builders as pkg
    mods = []
    for m in pkgutil.iter_modules(pkg.__path__):
        if m.name.startswith("_"):
            continue
        mod = importlib.import_module(f"{pkg.__name__}.{m.name}")
        if hasattr(mod, "NAME"):
            mods.append(mod)
    return toposort(mods)


def _resolve(spec: str) -> Path:
    """'interim:x' -> data/interim/x.json ; 'web:x' -> web/data/x.json"""
    kind, name = spec.split(":", 1)
    if kind == "interim":
        return util.interim(name)
    if kind == "web":
        return util.web(name)
    raise ValueError(spec)


def toposort(mods):
    produced = {}
    for m in mods:
        for o in m.OUTPUTS:
            produced[o] = m
    order, seen, temp = [], set(), set()

    def visit(m):
        if m.NAME in seen:
            return
        if m.NAME in temp:
            raise RuntimeError(f"dependency cycle at builder {m.NAME}")
        temp.add(m.NAME)
        for i in m.INPUTS:
            if i in produced:
                visit(produced[i])
        temp.discard(m.NAME)
        seen.add(m.NAME)
        order.append(m)

    for m in sorted(mods, key=lambda m: m.NAME):
        visit(m)
    return order


def is_fresh(b) -> tuple[bool, str]:
    outs = [_resolve(o) for o in b.OUTPUTS]
    if not all(p.exists() for p in outs):
        return False, "output missing"
    oldest_out = min(p.stat().st_mtime for p in outs)
    deps = [_resolve(i) for i in b.INPUTS] + [Path(b.__file__)] + CORE_FILES
    for d in deps:
        if not d.exists():
            return False, f"input missing: {d.name}"
        if d.stat().st_mtime > oldest_out:
            return False, f"input newer: {d.name}"
    return True, "up to date"


def run_builders(only=None, force=False, log=print):
    ran = []
    for b in builders():
        if only and b.NAME not in only:
            continue
        fresh, why = is_fresh(b)
        if fresh and not force:
            log(f"  skip  {b.NAME:<14} ({why})")
            continue
        missing = [i for i in b.INPUTS if not _resolve(i).exists()]
        if missing:
            log(f"  FAIL  {b.NAME:<14} missing inputs: {', '.join(missing)}")
            raise SystemExit(1)
        t = time.time()
        log(f"  build {b.NAME:<14} ({why})")
        b.build()
        ran.append(b.NAME)
        log(f"        done in {time.time() - t:.1f}s -> {', '.join(b.OUTPUTS)}")
    return ran
