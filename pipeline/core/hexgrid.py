"""Pointy-top hexagon grid on the equal-area plane (axial q, r coordinates).

Hex "radius" R = centre-to-corner distance = 25 km, so a hex covers
3*sqrt(3)/2 * R^2 = 1 623.8 km^2 and neighbouring centres are sqrt(3)*R = 43.3 km apart.
"""
from __future__ import annotations

import math

R = 25_000.0
SQRT3 = math.sqrt(3.0)
AREA_KM2 = 3 * SQRT3 / 2 * (R / 1000) ** 2
NEIGHBORS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))


def center(q: int, r: int, size: float = R) -> tuple[float, float]:
    return size * SQRT3 * (q + r / 2.0), size * 1.5 * r


def cube_round(fq: float, fr: float) -> tuple[int, int]:
    fs = -fq - fr
    q, r, s = round(fq), round(fr), round(fs)
    dq, dr, ds = abs(q - fq), abs(r - fr), abs(s - fs)
    if dq > dr and dq > ds:
        q = -r - s
    elif dr > ds:
        r = -q - s
    return int(q), int(r)


def locate(x: float, y: float, size: float = R) -> tuple[int, int]:
    fq = (SQRT3 / 3 * x - y / 3) / size
    fr = (2 / 3 * y) / size
    return cube_round(fq, fr)


def corners(q: int, r: int, size: float = R) -> list[tuple[float, float]]:
    cx, cy = center(q, r, size)
    out = []
    for i in range(6):
        a = math.radians(60 * i - 30)
        out.append((cx + size * math.cos(a), cy + size * math.sin(a)))
    return out


def neighbors(q: int, r: int):
    return [(q + dq, r + dr) for dq, dr in NEIGHBORS]


def distance(a: tuple[int, int], b: tuple[int, int]) -> int:
    dq, dr = a[0] - b[0], a[1] - b[1]
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


def ring(q: int, r: int, k: int):
    if k == 0:
        return [(q, r)]
    out = []
    cq, cr = q + NEIGHBORS[4][0] * k, r + NEIGHBORS[4][1] * k
    for i in range(6):
        for _ in range(k):
            out.append((cq, cr))
            cq, cr = cq + NEIGHBORS[i][0], cr + NEIGHBORS[i][1]
    return out


def key(q: int, r: int) -> str:
    return f"{q},{r}"


def snap_to(cells: dict | set, q: int, r: int, max_ring: int = 2):
    """Return (q, r) itself if present in cells, else the nearest member within max_ring, else None."""
    if (q, r) in cells:
        return q, r
    for k in range(1, max_ring + 1):
        for c in ring(q, r, k):
            if c in cells:
                return c
    return None
