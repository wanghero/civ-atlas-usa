"""NOAA ETOPO1 global relief (1 arc-minute), sampled via NOAA CoastWatch ERDDAP as CSV."""
from ..core import cache, util

META = {
    "id": "noaa_etopo", "order": 30,
    "title": "ETOPO1 1 Arc-Minute Global Relief Model (bedrock), served by NOAA ERDDAP dataset etopo180",
    "publisher": "NOAA National Centers for Environmental Information", "year": 2009,
    "use": "高程与海深：丘陵、山地、雪山判定；海洋深浅色",
    "license": "Public domain (U.S. Government work)",
    "homepage": "https://www.ncei.noaa.gov/products/etopo-global-relief-model",
}
ERDDAP = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.csv?altitude%5B({la0}):{s}:({la1})%5D%5B({lo0}):{s}:({lo1})%5D"
# stride 4 => every 4th arc-minute (~7 km); land hexes get ~30 samples each
BOXES = {
    "conus": (22.0, 50.5, -127.0, -64.0, 4),
    "ak_w": (50.5, 72.0, -180.0, -128.0, 4),
    "ak_e": (50.5, 56.0, 170.0, 180.0, 4),
    "hi": (18.5, 22.5, -160.6, -154.5, 2),
    "pr": (17.6, 18.7, -67.5, -65.1, 2),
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
