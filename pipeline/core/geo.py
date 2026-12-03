"""Geometry utilities: projection of rings, simplification, scanline rasterisation, PNG decoding."""
from __future__ import annotations

import math
import struct
import zlib
from array import array


def ring_area(ring) -> float:
    a = 0.0
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return a / 2.0


def point_in_ring(x, y, ring) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-300) + xi:
            inside = not inside
        j = i
    return inside


def point_in_poly(x, y, poly) -> bool:
    """poly = [outer, hole, ...]"""
    if not point_in_ring(x, y, poly[0]):
        return False
    return not any(point_in_ring(x, y, h) for h in poly[1:])


def simplify(pts, tol):
    """Douglas-Peucker (iterative). Keeps endpoints."""
    n = len(pts)
    if n < 3 or tol <= 0:
        return list(pts)
    keep = bytearray(n)
    keep[0] = keep[-1] = 1
    stack = [(0, n - 1)]
    t2 = tol * tol
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]
        bx, by = pts[b]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        best, bi = -1.0, -1
        for i in range(a + 1, b):
            px, py = pts[i]
            if L2 == 0:
                d = (px - ax) ** 2 + (py - ay) ** 2
            else:
                t = ((px - ax) * dx + (py - ay) * dy) / L2
                t = 0 if t < 0 else 1 if t > 1 else t
                d = (px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2
            if d > best:
                best, bi = d, i
        if best > t2:
            keep[bi] = 1
            stack.append((a, bi))
            stack.append((bi, b))
    return [p for p, k in zip(pts, keep) if k]


def chaikin(pts, rounds=2, closed=False):
    for _ in range(rounds):
        out = []
        n = len(pts)
        rng = range(n) if closed else range(n - 1)
        if not closed:
            out.append(pts[0])
        for i in rng:
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            out.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            out.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        if not closed:
            out.append(pts[-1])
        pts = out
    return pts


class Raster:
    """Integer label raster on the projected plane, filled by even-odd scanline per polygon."""

    def __init__(self, x0, y0, x1, y1, cell):
        self.x0, self.y0, self.cell = x0, y0, cell
        self.w = int(math.ceil((x1 - x0) / cell))
        self.h = int(math.ceil((y1 - y0) / cell))
        self.data = array("i", bytes(4 * self.w * self.h))

    def fill_polygon(self, rings, label):
        """rings: list of rings in plane coords (outer + holes); even-odd rule."""
        rows = {}
        c = self.cell
        for ring in rings:
            n = len(ring)
            for i in range(n):
                x1, y1 = ring[i]
                x2, y2 = ring[(i + 1) % n]
                if y1 == y2:
                    continue
                if y1 > y2:
                    x1, y1, x2, y2 = x2, y2, x1, y1
                # rows whose centre y lies in [y1, y2)
                r0 = int(math.ceil((y1 - self.y0) / c - 0.5))
                r1 = int(math.ceil((y2 - self.y0) / c - 0.5)) - 1
                if r1 < r0:
                    continue
                r0 = max(r0, 0)
                r1 = min(r1, self.h - 1)
                slope = (x2 - x1) / (y2 - y1)
                for r in range(r0, r1 + 1):
                    yc = self.y0 + (r + 0.5) * c
                    rows.setdefault(r, []).append(x1 + (yc - y1) * slope)
        d = self.data
        w = self.w
        for r, xs in rows.items():
            xs.sort()
            base = r * w
            for k in range(0, len(xs) - 1, 2):
                a = int(math.ceil((xs[k] - self.x0) / c - 0.5))
                b = int(math.ceil((xs[k + 1] - self.x0) / c - 0.5)) - 1
                a = max(a, 0)
                b = min(b, w - 1)
                for col in range(a, b + 1):
                    d[base + col] = label

    def cell_center(self, col, row):
        return self.x0 + (col + 0.5) * self.cell, self.y0 + (row + 0.5) * self.cell


def decode_png(data: bytes):
    """Decode a non-interlaced 8-bit PNG (palette, gray, RGB or RGBA). Returns (w, h, channels, bytes, palette)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    idat = []
    palette = None
    w = h = ctype = depth = None
    while pos < len(data):
        n = struct.unpack(">I", data[pos:pos + 4])[0]
        t = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if t == b"IHDR":
            w, h, depth, ctype, _c, _f, inter = struct.unpack(">IIBBBBB", body)
            if depth != 8 or inter != 0:
                raise ValueError("only 8-bit non-interlaced PNG supported")
        elif t == b"PLTE":
            palette = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif t == b"IDAT":
            idat.append(body)
        elif t == b"IEND":
            break
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(b"".join(idat))
    stride = w * ch
    out = bytearray(h * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        if f == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                left = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return w, h, ch, bytes(out), palette
