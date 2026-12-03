"""Hex grid and projection."""
import math
import random
import unittest

from pipeline.core import hexgrid, proj


class HexGridTest(unittest.TestCase):
    def test_area_and_radius(self):
        self.assertEqual(hexgrid.R, 25_000)
        self.assertAlmostEqual(hexgrid.AREA_KM2, 3 * math.sqrt(3) / 2 * 25 ** 2, places=3)

    def test_center_locate_roundtrip(self):
        rnd = random.Random(1)
        for _ in range(500):
            q, r = rnd.randint(-300, 300), rnd.randint(-300, 300)
            self.assertEqual(hexgrid.locate(*hexgrid.center(q, r)), (q, r))

    def test_points_inside_hex_locate_to_it(self):
        rnd = random.Random(2)
        cx, cy = hexgrid.center(5, -7)
        for _ in range(300):
            a, d = rnd.random() * 2 * math.pi, rnd.random() * hexgrid.R * math.sqrt(3) / 2 * 0.99  # inscribed circle
            self.assertEqual(hexgrid.locate(cx + d * math.cos(a), cy + d * math.sin(a)), (5, -7))

    def test_neighbors_distance_ring(self):
        for n in hexgrid.neighbors(0, 0):
            self.assertEqual(hexgrid.distance((0, 0), n), 1)
            cx, cy = hexgrid.center(*n)
            self.assertAlmostEqual(math.hypot(cx, cy), hexgrid.R * math.sqrt(3), delta=1e-6)
        self.assertEqual(len(list(hexgrid.ring(3, 4, 2))), 12)
        self.assertEqual(hexgrid.distance((0, 0), (3, -1)), 3)

    def test_snap_to(self):
        cells = {(2, 0)}
        self.assertEqual(hexgrid.snap_to(cells, 0, 0, max_ring=2), (2, 0))
        self.assertIsNone(hexgrid.snap_to(cells, 0, 0, max_ring=1))


class ProjectionTest(unittest.TestCase):
    def test_conus_origin(self):
        x, y = proj.REGIONS["conus"].forward(-96, 23)
        self.assertAlmostEqual(x, 0, delta=1e-6)
        self.assertAlmostEqual(y, 0, delta=1e-6)

    def test_conus_matches_snyder_example(self):
        # Snyder (1987) numerical example: lat0 23, lon0 -96, parallels 29.5/45.5, point (35N, 75W)
        # -> x = 1,885,472.7 m, y = 1,535,925.0 m on Clarke 1866; GRS80 differs by well under 1 km.
        x, y = proj.REGIONS["conus"].forward(-75, 35)
        self.assertAlmostEqual(x, 1_885_472.7, delta=100)
        self.assertAlmostEqual(y, 1_535_925.0, delta=100)

    def test_region_of_point(self):
        self.assertIsNone(proj.region_of_point(-149.9, 61.2))  # Alaska is out of scope
        self.assertEqual(proj.region_of_point(-157.8, 21.3), "hi")
        self.assertEqual(proj.region_of_point(-66.1, 18.4), "pr")
        self.assertEqual(proj.region_of_point(-87.6, 41.9), "conus")
        self.assertIsNone(proj.region_of_point(2.35, 48.85))

    def test_equal_area(self):
        # a 1 x 1 degree cell's projected area matches the spherical-ish expectation within 1%
        A = proj.REGIONS["conus"]
        pts = [A.forward(-100, 40), A.forward(-99, 40), A.forward(-99, 41), A.forward(-100, 41)]
        area = 0.5 * abs(sum(pts[i][0] * pts[(i + 1) % 4][1] - pts[(i + 1) % 4][0] * pts[i][1] for i in range(4)))
        self.assertAlmostEqual(area / 1e6, 9415, delta=95)  # km² of a 1°x1° cell at 40.5°N on GRS80


if __name__ == "__main__":
    unittest.main()
