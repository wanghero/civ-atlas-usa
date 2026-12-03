"""Small shared helpers: JSON IO, number parsing, CSV reading."""
from __future__ import annotations

import csv
import io
import json
import math
import zipfile
from pathlib import Path

from . import paths


def write_json(path: Path, obj, compact=True) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w") as f:
        if compact:
            json.dump(obj, f, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        else:
            json.dump(obj, f, indent=1, ensure_ascii=False, allow_nan=False)
    tmp.replace(path)
    return path


def read_json(path: Path):
    with open(path) as f:
        return json.load(f)


def interim(name: str) -> Path:
    return paths.INTERIM / f"{name}.json"


def web(name: str) -> Path:
    return paths.WEB_DATA / f"{name}.json"


def num(v):
    """Parse a published number; return None for blanks and suppression codes (never 0)."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            return None
        return v
    s = str(v).strip().replace(",", "").replace("$", "")
    if s in ("", "(D)", "(NA)", "(NM)", "(L)", "(X)", "(S)", "(Z)", "NA", "N/A", "-", "--", "null", "None", "*", "**", "***"):
        return None
    if s.endswith("%"):
        s = s[:-1]
    try:
        f = float(s)
    except ValueError:
        return None
    if math.isnan(f):
        return None
    return int(f) if f.is_integer() and "." not in s and "e" not in s.lower() else f


def rnd(v, nd=3):
    if v is None:
        return None
    if isinstance(v, int):
        return v
    r = round(v, nd)
    return int(r) if nd <= 0 else r


def read_csv_text(text: str, delimiter=","):
    return list(csv.DictReader(io.StringIO(text), delimiter=delimiter))


def read_csv(path: Path, encoding="utf-8-sig", delimiter=","):
    with open(path, encoding=encoding, errors="replace", newline="") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


def zip_member_text(path: Path, pattern: str, encoding="utf-8-sig") -> str:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if pattern.lower() in n.lower())
        return z.read(name).decode(encoding, errors="replace")


def zip_member_names(path: Path):
    with zipfile.ZipFile(path) as z:
        return z.namelist()


def columnar(rows: list[dict], fields: list[str]) -> dict:
    """Store a list of records as {fields, rows:[[...]]} (the contract's table form)."""
    return {"fields": fields, "rows": [[r.get(f) for f in fields] for r in rows]}


def quantile(sorted_vals, q):
    if not sorted_vals:
        return None
    i = (len(sorted_vals) - 1) * q
    lo = int(math.floor(i))
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)
