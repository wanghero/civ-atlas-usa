"""Download cache: files are fetched once, recorded with URL/sha256/size/date, and never re-fetched."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipeline.core import cache, paths


class CacheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(paths, "SOURCE", Path(self.tmp.name))
        self.patch.start()
        self.calls = []

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def fake_get(self, url, headers=None, **kw):
        self.calls.append(url)
        return b"col1,col2\n1,2\n"

    def test_download_records_manifest_and_caches(self):
        with mock.patch.object(cache, "http_get", self.fake_get):
            p = cache.download("demo", "https://example.gov/data/file.csv", note="test")
            p2 = cache.download("demo", "https://example.gov/data/file.csv")
        self.assertEqual(p, p2)
        self.assertEqual(len(self.calls), 1, "second call must come from the cache")
        man = json.loads((Path(self.tmp.name) / "demo" / "_manifest.json").read_text())
        rec = man["files"]["file.csv"]
        self.assertEqual(rec["url"], "https://example.gov/data/file.csv")
        self.assertEqual(rec["bytes"], len(b"col1,col2\n1,2\n"))
        self.assertEqual(rec["sha256"], hashlib.sha256(b"col1,col2\n1,2\n").hexdigest())
        self.assertIn("fetched_at", rec)
        self.assertTrue(cache.is_cached("demo", "file.csv"))

    def test_html_error_pages_are_rejected(self):
        with mock.patch.object(cache, "http_get", lambda *a, **k: b"<!DOCTYPE html><html>Not found</html>"):
            with self.assertRaises(cache.FetchError):
                cache.download("demo", "https://example.gov/x.zip", validate=cache.not_html)
        self.assertFalse((Path(self.tmp.name) / "demo" / "x.zip").exists(), "no partial file is left behind")

    def test_offline_mode_forbids_network(self):
        with mock.patch.object(cache, "OFFLINE", True):
            with self.assertRaises(cache.FetchError):
                cache.http_get("https://example.gov/")

    def test_save_bytes_records(self):
        cache.save_bytes("demo", "extract.dat", b"abc", "https://example.gov/big.dat", note="range extract")
        man = cache.load_manifest("demo")
        self.assertEqual(man["files"]["extract.dat"]["note"], "range extract")


if __name__ == "__main__":
    unittest.main()
