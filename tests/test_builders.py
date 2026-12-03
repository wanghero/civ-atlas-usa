"""Builder registry rules (dependency order, freshness) and the mapping rules themselves."""
import os
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

from pipeline import registry
from pipeline.builders import cities, terrain
from pipeline.core import paths, util


def fake(name, inputs, outputs):
    m = types.SimpleNamespace(NAME=name, INPUTS=inputs, OUTPUTS=outputs, __file__=__file__)
    return m


class RegistryTest(unittest.TestCase):
    def test_toposort_puts_producers_first(self):
        a = fake("a", ["interim:src"], ["interim:_a"])
        b = fake("b", ["interim:_a"], ["web:b"])
        c = fake("c", ["web:b", "interim:_a"], ["web:c"])
        order = [m.NAME for m in registry.toposort([c, b, a])]
        self.assertEqual(order, ["a", "b", "c"])

    def test_cycle_is_an_error(self):
        a = fake("a", ["web:b"], ["web:a"])
        b = fake("b", ["web:a"], ["web:b"])
        with self.assertRaises(RuntimeError):
            registry.toposort([a, b])

    def test_real_builders_are_ordered(self):
        order = [m.NAME for m in registry.builders()]
        self.assertLess(order.index("grid"), order.index("terrain"))
        self.assertLess(order.index("cities"), order.index("hexes"))
        self.assertEqual(order[-1], "meta")

    def test_freshness(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(paths, "INTERIM", Path(d)), mock.patch.object(registry, "CORE_FILES", []):
                b = fake("x", ["interim:in"], ["interim:out"])
                self.assertEqual(registry.is_fresh(b), (False, "output missing"))
                util.write_json(util.interim("in"), {"a": 1})
                time.sleep(0.01)
                util.write_json(util.interim("out"), {"b": 1})
                old = time.time() - 100
                os.utime(__file__, (old, old)) if False else None
                with mock.patch.object(b, "__file__", util.interim("in")):
                    self.assertTrue(registry.is_fresh(b)[0])
                    later = time.time() + 5
                    os.utime(util.interim("in"), (later, later))
                    fresh, why = registry.is_fresh(b)
                    self.assertFalse(fresh)
                    self.assertIn("input newer", why)


class RuleTest(unittest.TestCase):
    def test_missing_is_none_never_zero(self):
        for v in ("(D)", "(NA)", "", None, "N/A", float("nan"), "*"):
            self.assertIsNone(util.num(v))
        self.assertEqual(util.num("1,234"), 1234)
        self.assertEqual(util.num("0"), 0)

    def test_terrain_classify(self):
        lc = lambda **kw: {**{k: 0.0 for k in ("forest", "crop", "pasture", "grass", "tundra", "shrub", "wetland", "developed", "barren", "water", "ice")}, **kw}
        self.assertEqual(terrain.classify(lc(shrub=0.7), 1200, 100, 1500, "conus")[0], "desert")
        self.assertEqual(terrain.classify(lc(forest=0.6), 300, 50, 400, "conus")[2], "forest")
        t, rc, f, snow = terrain.classify(lc(forest=0.5), 2800, 1500, 4000, "conus")
        self.assertEqual((rc, snow), ("mountains", True))
        self.assertEqual(terrain.classify(lc(forest=0.5), 800, 1000, 1200, "conus")[3], False)
        self.assertEqual(terrain.classify(lc(tundra=0.5), 200, 100, 300, "ak")[0], "tundra")
        self.assertEqual(terrain.classify(lc(developed=0.3, crop=0.3), 100, 20, 120, "conus")[2], "suburb")
        self.assertEqual(terrain.classify(None, None, None, None, "conus"), ("grassland", "flat", None, False))

    def test_city_tiers(self):
        self.assertEqual(cities.tier_of(10_000), 1)
        self.assertEqual(cities.tier_of(150_000), 3)
        self.assertEqual(cities.tier_of(20_000_000), 6)
        self.assertEqual(cities.short_name("Dallas-Fort Worth-Arlington, TX"), "Dallas")


if __name__ == "__main__":
    unittest.main()
