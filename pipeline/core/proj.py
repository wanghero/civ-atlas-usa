"""Equal-area projection with insets.

Every region uses an ellipsoidal Albers Equal-Area Conic on GRS80, so a hexagon
covers the same ground area everywhere. Alaska, Hawaii and Puerto Rico are
projected with their own standard Albers parameters and then *translated*
(never scaled) into inset positions; translation keeps areas exact.

  conus  = EPSG:5070  (lat0 23, lon0 -96, parallels 29.5 / 45.5)
  ak     = EPSG:3338  (lat0 50, lon0 -154, parallels 55 / 65)
  hi     = ESRI:102007 (lat0 3, lon0 -157, parallels 8 / 18)
  pr     = custom      (lat0 17, lon0 -66.5, parallels 17.5 / 18.5)
"""
from __future__ import annotations

import math

A = 6378137.0
F = 1 / 298.257222101
E2 = 2 * F - F * F
E = math.sqrt(E2)


class Albers:
    def __init__(self, lat0, lon0, p1, p2, dx=0.0, dy=0.0):
        self.params = dict(lat0=lat0, lon0=lon0, p1=p1, p2=p2, dx=dx, dy=dy)
        self.lon0 = math.radians(lon0)
        self.dx, self.dy = dx, dy
        f0, f1, f2 = map(math.radians, (lat0, p1, p2))
        m1, m2 = self._m(f1), self._m(f2)
        q0, q1, q2 = self._q(f0), self._q(f1), self._q(f2)
        self.n = (m1 * m1 - m2 * m2) / (q2 - q1) if p1 != p2 else math.sin(f1)
        self.C = m1 * m1 + self.n * q1
        self.rho0 = A * math.sqrt(self.C - self.n * q0) / self.n

    @staticmethod
    def _m(phi):
        s = math.sin(phi)
        return math.cos(phi) / math.sqrt(1 - E2 * s * s)

    @staticmethod
    def _q(phi):
        s = math.sin(phi)
        return (1 - E2) * (s / (1 - E2 * s * s) - (1 / (2 * E)) * math.log((1 - E * s) / (1 + E * s)))

    def forward(self, lon, lat):
        lam = math.radians(lon)
        d = lam - self.lon0
        if d > math.pi:
            d -= 2 * math.pi
        elif d < -math.pi:
            d += 2 * math.pi
        rho = A * math.sqrt(max(self.C - self.n * self._q(math.radians(lat)), 0.0)) / self.n
        th = self.n * d
        return rho * math.sin(th) + self.dx, self.rho0 - rho * math.cos(th) + self.dy

    def raw(self, lon, lat):
        """Projected coordinates without the inset translation (true EPSG coords)."""
        x, y = self.forward(lon, lat)
        return x - self.dx, y - self.dy


# Inset translations in metres (documented in DECISIONS.md).
REGIONS = {
    "conus": Albers(23, -96, 29.5, 45.5),
    "ak": Albers(50, -154, 55, 65, dx=-4_200_000, dy=1_100_000),
    "hi": Albers(3, -157, 8, 18, dx=-2_250_000, dy=-1_450_000),
    "pr": Albers(17, -66.5, 17.5, 18.5, dx=2_600_000, dy=105_000),
}
REGION_LABEL = {"conus": "Lower 48 + DC", "ak": "Alaska (inset)", "hi": "Hawaii (inset)", "pr": "Puerto Rico (inset)"}
STATE_REGION = {"02": "ak", "15": "hi", "72": "pr"}


def region_of_state(statefp: str) -> str | None:
    if statefp in STATE_REGION:
        return STATE_REGION[statefp]
    try:
        n = int(statefp)
    except ValueError:
        return None
    if n <= 56:
        return "conus"
    return None  # other territories are out of scope


def region_of_point(lon: float, lat: float) -> str | None:
    if lat > 50.5 and (lon < -129.5 or lon > 170):
        return "ak"
    if 18.5 <= lat <= 22.5 and -160.6 <= lon <= -154.5:
        return "hi"
    if 17.6 <= lat <= 18.7 and -67.5 <= lon <= -65.1:
        return "pr"
    if 24.0 <= lat <= 49.6 and -125.0 <= lon <= -66.5:
        return "conus"
    return None


def project(lon, lat, region: str | None = None):
    """Project lon/lat to the shared plane; returns (x, y) or None if out of scope."""
    if region is None:
        region = region_of_point(lon, lat)
        if region is None:
            return None
    return REGIONS[region].forward(lon, lat)
