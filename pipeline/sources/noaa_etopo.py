"""NOAA ETOPO1 global relief (1 arc-minute), sampled via NOAA CoastWatch ERDDAP as CSV."""
from ..core import cache, util

META = {
    "id": "noaa_etopo", "order": 30,
    "title": "ETOPO1 1 Arc-Minute Global Relief Model (bedrock), served by NOAA ERDDAP dataset etopo180",
    "publisher": "NOAA National Centers for Environmental Information", "year": 2009,
    "use": "高程与海深：丘陵、山地、雪山判定；近海/海洋/深海分级；邻国陆地起伏",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.ncei.noaa.gov/products/etopo-global-relief-model",
}
ERDDAP = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.csv?altitude%5B({la0}):{s}:({la1})%5D%5B({lo0}):{s}:({lo1})%5D"
# stride 4 => every 4th arc-minute (~7 km); hexes get ~30 samples each. The boxes cover the whole drawn
# rectangle (Lower 48 + 200 km of sea and neighbouring land; the Hawaii and Puerto Rico inset frames), because
# sea depth and neighbour relief are drawn too.
BOXES = {
    "wide": (18.0, 55.0, -134.0, -56.0, 4),
    "hi_wide": (17.2, 23.8, -161.8, -153.3, 2),
    "pr_wide": (16.5, 20.0, -69.4, -63.6, 2),
}


def fetch():
    for k, (la0, la1, lo0, lo1, s) in BOXES.items():
        cache.download(META["id"], ERDDAP.format(la0=la0, la1=la1, lo0=lo0, lo1=lo1, s=s), f"etopo_{k}.csv",
                       validate=cache.not_html)


def process():
    """Interim keeps compact arrays: [lon, lat, metres] rows per box (land and sea)."""
    out = {}
    for k in BOXES:
        p = cache.source_dir(META["id"]) / f"etopo_{k}.csv"
        rows = []
        with open(p) as f:
            next(f)
            next(f)  # units row
            for line in f:
                la, lo, z = line.rstrip().split(",")
                if z in ("NaN", ""):
                    continue
                rows.append([round(float(lo), 4), round(float(la), 4), int(float(z))])
        out[k] = rows
    util.write_json(util.interim(META["id"]), {"fields": ["lon", "lat", "z"], "boxes": out})
