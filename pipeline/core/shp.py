"""Minimal ESRI shapefile reader (standard library only).

Reads .shp geometry (point / polyline / polygon, incl. Z and M variants; only x, y kept)
and .dbf attributes, either from loose files or straight out of a .zip.
"""
from __future__ import annotations

import io
import struct
import zipfile
from pathlib import Path


def _read_dbf(buf: bytes, encoding="latin-1"):
    nrec, hlen, rlen = struct.unpack("<IHH", buf[4:12])
    fields = []
    pos = 32
    while buf[pos] != 0x0D:
        name = buf[pos:pos + 11].split(b"\0")[0].decode("ascii")
        ftype = chr(buf[pos + 11])
        flen = buf[pos + 16]
        fdec = buf[pos + 17]
        fields.append((name, ftype, flen, fdec))
        pos += 32
    rows = []
    off = hlen
    for _ in range(nrec):
        rec = buf[off:off + rlen]
        off += rlen
        if rec[:1] == b"*":
            rows.append(None)
            continue
        p = 1
        row = {}
        for name, ftype, flen, fdec in fields:
            raw = rec[p:p + flen]
            p += flen
            s = raw.decode(encoding, errors="replace").replace("\x00", "").strip()
            if ftype in "NF":
                if s == "" or set(s) <= {"*"}:
                    v = None
                else:
                    try:
                        v = float(s) if (fdec or "." in s or "e" in s.lower()) else int(s)
                    except ValueError:
                        v = None
            elif ftype == "L":
                v = s.upper() in ("Y", "T")
            else:
                v = s
            row[name] = v
        rows.append(row)
    return rows


def _read_shp(buf: bytes):
    shapes = []
    pos = 100
    n = len(buf)
    while pos + 8 <= n:
        _recno, clen = struct.unpack(">ii", buf[pos:pos + 8])
        pos += 8
        content = buf[pos:pos + clen * 2]
        pos += clen * 2
        if len(content) < 4:
            shapes.append(None)
            continue
        st = struct.unpack("<i", content[:4])[0]
        if st == 0:
            shapes.append(None)
        elif st in (1, 11, 21):
            x, y = struct.unpack("<2d", content[4:20])
            shapes.append({"type": "Point", "coords": (x, y)})
        elif st in (8, 18, 28):
            npts = struct.unpack("<i", content[36:40])[0]
            pts = struct.unpack(f"<{2 * npts}d", content[40:40 + 16 * npts])
            shapes.append({"type": "MultiPoint", "coords": list(zip(pts[0::2], pts[1::2]))})
        elif st in (3, 13, 23, 5, 15, 25):
            nparts, npts = struct.unpack("<ii", content[36:44])
            parts = list(struct.unpack(f"<{nparts}i", content[44:44 + 4 * nparts]))
            ps = 44 + 4 * nparts
            pts = struct.unpack(f"<{2 * npts}d", content[ps:ps + 16 * npts])
            xy = list(zip(pts[0::2], pts[1::2]))
            parts.append(npts)
            rings = [xy[parts[i]:parts[i + 1]] for i in range(nparts)]
            shapes.append({"type": "Polygon" if st in (5, 15, 25) else "LineString", "parts": rings})
        else:
            shapes.append(None)
    return shapes


def read(path: str | Path, member: str | None = None, encoding="latin-1"):
    """Yield (attrs, geometry) pairs. `path` may be a .shp or a .zip containing one."""
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            shp_name = member or next(n for n in names if n.lower().endswith(".shp"))
            base = shp_name[:-4]
            shp = z.read(shp_name)
            dbf = z.read(next(n for n in names if n.lower() == (base + ".dbf").lower()))
            cpg = [n for n in names if n.lower() == (base + ".cpg").lower()]
            if cpg:
                enc = z.read(cpg[0]).decode("ascii", "ignore").strip().lower()
                if "utf" in enc:
                    encoding = "utf-8"
    else:
        shp = path.read_bytes()
        dbf = path.with_suffix(".dbf").read_bytes()
    geoms = _read_shp(shp)
    attrs = _read_dbf(dbf, encoding)
    for a, g in zip(attrs, geoms):
        if a is None:
            continue
        yield a, g


def polygon_rings_to_polys(rings):
    """Group shapefile rings into polygons [[outer, hole, ...], ...].

    Shapefile outer rings are clockwise; holes are counter-clockwise.
    """
    polys = []
    for ring in rings:
        if len(ring) < 3:
            continue
        a = 0.0
        for i in range(len(ring) - 1):
            a += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1]
        if a <= 0 or not polys:  # clockwise => outer
            polys.append([ring])
        else:
            polys[-1].append(ring)
    return polys
