"""Minimal .xlsx reader (standard library only): returns rows of cell values per sheet."""
from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _col_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def sheet_names(path: str | Path) -> list[str]:
    with zipfile.ZipFile(path) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        return [s.get("name") for s in wb.find("m:sheets", NS)]


def read_rows(path: str | Path, sheet: str | int = 0) -> list[list]:
    """Return a list of rows (lists). Numbers come back as float/int, text as str, empty as None."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            sst = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sst.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        sheets = wb.find("m:sheets", NS)
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        relmap = {r.get("Id"): r.get("Target") for r in rels}
        chosen = None
        for i, s in enumerate(sheets):
            if (isinstance(sheet, int) and i == sheet) or s.get("name") == sheet:
                chosen = s
                break
        if chosen is None:
            raise KeyError(f"sheet {sheet!r} not found; have {[s.get('name') for s in sheets]}")
        target = relmap[chosen.get(_REL)].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        root = ET.fromstring(z.read(target))
    rows = []
    for row in root.iter("{%s}row" % NS["m"]):
        vals = []
        for c in row.findall("m:c", NS):
            idx = _col_index(c.get("r")) if c.get("r") else len(vals)
            while len(vals) < idx:
                vals.append(None)
            t = c.get("t")
            v = c.find("m:v", NS)
            if t == "s" and v is not None:
                val = shared[int(v.text)]
            elif t == "inlineStr":
                is_ = c.find("m:is", NS)
                val = "".join(x.text or "" for x in is_.iter("{%s}t" % NS["m"])) if is_ is not None else None
            elif t in ("str", "e"):
                val = v.text if v is not None else None
            elif t == "b":
                val = bool(int(v.text)) if v is not None else None
            elif v is not None and v.text is not None:
                txt = v.text
                try:
                    f = float(txt)
                    val = int(f) if f.is_integer() and "." not in txt and "E" not in txt.upper() else f
                except ValueError:
                    val = txt
            else:
                val = None
            vals.append(val)
        rows.append(vals)
    return rows


def records(rows: list[list], header_row: int | None = None, must_have: tuple = ()) -> list[dict]:
    """Turn rows into dicts. If header_row is None, find the first row containing all `must_have` labels."""
    if header_row is None:
        for i, r in enumerate(rows):
            cells = [str(c).strip() for c in r if c is not None]
            if all(any(m.lower() == c.lower() for c in cells) for m in must_have):
                header_row = i
                break
        else:
            raise ValueError(f"header with {must_have} not found")
    header = [str(c).strip() if c is not None else f"col{j}" for j, c in enumerate(rows[header_row])]
    out = []
    for r in rows[header_row + 1:]:
        if not any(c not in (None, "") for c in r):
            continue
        out.append({header[j]: (r[j] if j < len(r) else None) for j in range(len(header))})
    return out
