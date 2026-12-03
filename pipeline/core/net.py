"""Network helpers built on the cache: ArcGIS REST paging and HTTP range extraction."""
from __future__ import annotations

import json
import urllib.parse

from . import cache


def arcgis_query_all(source_id: str, layer_url: str, stem: str, *, where="1=1", out_fields="*",
                     geometry=True, max_offset=None, precision=None, page=2000, extra=None) -> list[dict]:
    """Download every feature of an ArcGIS FeatureServer/MapServer layer as GeoJSON pages.

    Each page is cached as <stem>_pNNN.json and recorded in the manifest, so the
    exact request URL of every byte is on record. Returns the list of features.
    """
    feats = []
    offset = 0
    i = 0
    oid = _oid_field(source_id, layer_url, stem)
    while True:
        params = {
            "where": where, "outFields": out_fields, "returnGeometry": "true" if geometry else "false",
            "outSR": "4326", "f": "geojson", "resultOffset": str(offset), "resultRecordCount": str(page),
            "orderByFields": oid,
        }
        if max_offset:
            params["maxAllowableOffset"] = str(max_offset)
        if precision:
            params["geometryPrecision"] = str(precision)
        if extra:
            params.update(extra)
        url = layer_url.rstrip("/") + "/query?" + urllib.parse.urlencode(params)
        name = f"{stem}_p{i:03d}.json"

        def _val(b):
            j = json.loads(b)
            if "error" in j:
                raise cache.FetchError(f"ArcGIS error: {j['error']}")
        p = cache.download(source_id, url, name, validate=_val)
        j = json.loads(p.read_text())
        fs = j.get("features", [])
        feats.extend(fs)
        more = j.get("exceededTransferLimit") or (j.get("properties") or {}).get("exceededTransferLimit")
        if not fs or (len(fs) < page and not more):
            break
        offset += len(fs)
        i += 1
        if i > 500:
            raise cache.FetchError("too many pages")
    return feats


def _oid_field(source_id, layer_url, stem):
    p = cache.download(source_id, layer_url.rstrip("/") + "?f=json", f"{stem}_layerinfo.json")
    info = json.loads(p.read_text())
    if info.get("objectIdField"):
        return info["objectIdField"]
    for f in info.get("fields", []):
        if f.get("type") == "esriFieldTypeOID":
            return f["name"]
    return "OBJECTID"


def _range(url: str, start: int, end: int) -> bytes:
    return cache.http_get(url, headers={"Range": f"bytes={start}-{end}"})


def _line_at(url: str, offset: int, window: int = 8192):
    """Return (line_start, line_text) of the first full line starting at or after offset."""
    if offset == 0:
        chunk = _range(url, 0, window)
        nl = chunk.index(b"\n")
        return 0, chunk[:nl].decode("latin-1")
    chunk = _range(url, offset - 1, offset - 1 + window)
    nl = chunk.find(b"\n")
    if nl < 0:
        return None, None
    start = offset - 1 + nl + 1
    rest = chunk[nl + 1:]
    nl2 = rest.find(b"\n")
    if nl2 < 0:
        if not rest:
            return None, None
        rest = _range(url, start, start + 4 * window)
        nl2 = rest.find(b"\n")
        if nl2 < 0:
            nl2 = len(rest)
    return start, rest[:nl2].decode("latin-1")


def content_length(url: str) -> int:
    import urllib.request
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": cache.USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers["Content-Length"])


def sorted_prefix_extract(url: str, prefixes: list[str], key_sep="|") -> bytes:
    """From a large sorted text file (first column = key), fetch the header plus all lines whose key
    starts with one of `prefixes`, using HTTP Range requests and binary search on byte offsets.

    Used for the ACS table-based summary files, which are sorted by GEO_ID: we need the
    county (0500000US...) and state (0400000US...) rows, not the 100 MB of tracts/block groups.
    """
    size = content_length(url)
    _, header = _line_at(url, 0)
    out = [header]

    def first_ge(target: str) -> int:
        lo, hi = 1, size  # byte offsets; invariant: line starting at/after lo..hi
        best = size
        while lo < hi:
            mid = (lo + hi) // 2
            start, line = _line_at(url, mid)
            if start is None:
                hi = mid
                continue
            k = line.split(key_sep, 1)[0]
            if k >= target:
                best = min(best, start)
                hi = mid
            else:
                lo = mid + 1
        # lo now points into the region; resolve exact line start
        start, _line = _line_at(url, lo)
        return start if start is not None else size

    a = first_ge(min(prefixes))
    b = first_ge(max(prefixes) + "\x7f")
    if b > a:
        data = _range(url, a, b - 1).decode("latin-1")
        out.extend(l for l in data.split("\n") if l.startswith(tuple(prefixes)))
    return ("\n".join(out) + "\n").encode("latin-1")
