"""MRLC National Land Cover Database via the official WMS (rendered class colours decoded back to classes)."""
import urllib.parse

from ..core import cache, geo, util

META = {
    "id": "mrlc_nlcd", "order": 31,
    "title": "National Land Cover Database (NLCD): Annual NLCD 2024 Lower 48 (Collection 1.1), 2001 Hawaii and Puerto Rico",
    "publisher": "U.S. Geological Survey / Multi-Resolution Land Characteristics Consortium", "year": 2024,
    "use": "土地覆盖：森林、农田、草地、荒漠灌丛、湿地、城郊（每格各类占比）",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.mrlc.gov/",
}
WMS = "https://www.mrlc.gov/geoserver/mrlc_display/wms"
# (layer, srs, bbox, width, height). Pixel size ~2 km for L48; finer for islands.
REQUESTS = {
    # Annual NLCD 2024 is published on the MRLC WMS under a layer name ending in "-wmstest"; its class colours
    # are the standard NLCD legend (verified on decode).
    "l48": ("Annual_NLCD_LndCov_2024_CU_C1V1-wmstest", "EPSG:5070", (-2400000, 250000, 2300000, 3200000), 2350, 1475),
    "hi": ("NLCD_2001_Land_Cover_HI", "EPSG:4326", (-160.6, 18.5, -154.5, 22.5), 1220, 800),
    "pr": ("NLCD_2001_Land_Cover_PR", "EPSG:4326", (-67.5, 17.6, -65.1, 18.7), 960, 440),
}
# NLCD legend colours (official palette) -> class code
LEGEND = {
    (70, 107, 159): 11, (209, 222, 248): 12, (222, 197, 197): 21, (217, 146, 130): 22, (235, 0, 0): 23,
    (171, 0, 0): 24, (179, 172, 159): 31, (104, 171, 95): 41, (28, 95, 44): 42, (181, 197, 143): 43,
    (166, 140, 48): 51, (204, 184, 121): 52, (223, 223, 194): 71, (209, 209, 130): 72, (164, 204, 81): 73,
    (130, 186, 157): 74, (220, 217, 57): 81, (171, 108, 40): 82, (184, 217, 235): 90, (108, 159, 184): 95,
}
CLASS_NAMES = {11: "Open water", 12: "Perennial ice/snow", 21: "Developed, open space", 22: "Developed, low",
               23: "Developed, medium", 24: "Developed, high", 31: "Barren", 41: "Deciduous forest",
               42: "Evergreen forest", 43: "Mixed forest", 51: "Dwarf scrub", 52: "Shrub/scrub",
               71: "Grassland/herbaceous", 72: "Sedge/herbaceous", 73: "Lichens", 74: "Moss",
               81: "Pasture/hay", 82: "Cultivated crops", 90: "Woody wetlands", 95: "Emergent herbaceous wetlands"}


def _url(layer, srs, bbox, w, h):
    q = {"service": "WMS", "version": "1.1.1", "request": "GetMap", "layers": layer, "styles": "",
         "srs": srs, "bbox": ",".join(str(v) for v in bbox), "width": str(w), "height": str(h),
         "format": "image/png"}
    return WMS + "?" + urllib.parse.urlencode(q)


def fetch():
    def is_png(b):
        if not b.startswith(b"\x89PNG"):
            raise cache.FetchError("WMS did not return a PNG: " + b[:200].decode("latin-1", "replace"))
    for k, req in REQUESTS.items():
        cache.download(META["id"], _url(*req), f"nlcd_{k}.png", validate=is_png)


def _nearest(rgb):
    best, bd = None, 1e9
    for c, code in LEGEND.items():
        d = sum((a - b) ** 2 for a, b in zip(c, rgb))
        if d < bd:
            best, bd = code, d
    return best if bd < 2500 else 0  # older AK/PR legends use slightly different RGB values


def process():
    """Interim: per request, a run-length row encoding of class codes + the georeferencing."""
    out = {}
    for k, (layer, srs, bbox, w, h) in REQUESTS.items():
        data = (cache.source_dir(META["id"]) / f"nlcd_{k}.png").read_bytes()
        W, H, ch, px, pal = geo.decode_png(data)
        if pal is not None:
            lut = [_nearest(c) for c in pal]
            # transparent palette entries (tRNS) are background -> treat white as 0 via _nearest
        rows = []
        cache_rgb = {}
        for y in range(H):
            line = px[y * W * ch:(y + 1) * W * ch]
            runs = []
            prev, n = None, 0
            for x in range(W):
                if ch == 1:
                    c = lut[line[x]]
                else:
                    t = tuple(line[x * ch:x * ch + 3])
                    if ch == 4 and line[x * ch + 3] == 0:
                        c = 0
                    else:
                        c = cache_rgb.get(t)
                        if c is None:
                            c = cache_rgb[t] = _nearest(t)
                if c == prev:
                    n += 1
                else:
                    if prev is not None:
                        runs += [prev, n]
                    prev, n = c, 1
            runs += [prev, n]
            rows.append(runs)
        out[k] = {"layer": layer, "srs": srs, "bbox": bbox, "width": W, "height": H, "rle_rows": rows}
    util.write_json(util.interim(META["id"]), {"classes": CLASS_NAMES, "rasters": out})
