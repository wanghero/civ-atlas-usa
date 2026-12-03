"""Cached downloads with a provenance manifest.

Every file a source fetches goes through `download()`. The file is stored under
data/source/<source_id>/ and an entry {url, file, sha256, bytes, fetched_at, note}
is written to that folder's _manifest.json. A second call with the same target
file returns the cached copy without touching the network.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import paths

USER_AGENT = "Mozilla/5.0 (compatible; civ-atlas-usa/1.0; open-data research)"
OFFLINE = False  # tests flip this to forbid network access


class FetchError(RuntimeError):
    pass


def source_dir(source_id: str) -> Path:
    d = paths.SOURCE / source_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def manifest_path(source_id: str) -> Path:
    return source_dir(source_id) / "_manifest.json"


def load_manifest(source_id: str) -> dict:
    p = manifest_path(source_id)
    if p.exists():
        return json.loads(p.read_text())
    return {"source": source_id, "files": {}}


def save_manifest(source_id: str, man: dict) -> None:
    manifest_path(source_id).write_text(json.dumps(man, indent=1, sort_keys=True))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(source_id: str, filename: str, url: str, note: str = "") -> dict:
    """Write/refresh the manifest entry for a file already on disk."""
    path = source_dir(source_id) / filename
    man = load_manifest(source_id)
    entry = {
        "file": filename,
        "url": url,
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if note:
        entry["note"] = note
    man["files"][filename] = entry
    save_manifest(source_id, man)
    return entry


def http_get(url: str, headers: dict | None = None, retries: int = 4, timeout: int = 180) -> bytes:
    if OFFLINE:
        raise FetchError(f"network disabled (offline mode): {url}")
    h = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        h.update(headers)
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                # Some federal servers omit an intermediate certificate. The system curl
                # (macOS keychain / AIA fetching) can still verify the chain properly.
                return _curl_get(url, h, timeout)
            code = getattr(e, "code", None)
            if code in (400, 401, 403, 404, 410):
                break
            time.sleep(1.5 * (attempt + 1) ** 2)
    raise FetchError(f"GET failed {url}: {last}")


def _curl_get(url, headers, timeout):
    import shutil
    import subprocess
    if not shutil.which("curl"):
        raise FetchError(f"TLS verification failed and curl is unavailable: {url}")
    cmd = ["curl", "-sSfL", "--max-time", str(timeout)]
    for k, v in headers.items():
        cmd += ["-H", f"{k}: {v}"]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise FetchError(f"curl failed {url}: {r.stderr.decode(errors='replace')[:200]}")
    return r.stdout


def download(source_id: str, url: str, filename: str | None = None, *, note: str = "",
             headers: dict | None = None, min_bytes: int = 1, validate=None) -> Path:
    """Download url into data/source/<id>/<filename>, cached. Returns the path."""
    if filename is None:
        filename = Path(urllib.parse.urlparse(url).path).name or "download.bin"
    path = source_dir(source_id) / filename
    man = load_manifest(source_id)
    if path.exists() and filename in man["files"]:
        return path
    if path.exists() and filename not in man["files"]:
        record(source_id, filename, url, note)
        return path
    data = http_get(url, headers=headers)
    if len(data) < min_bytes:
        raise FetchError(f"{url}: only {len(data)} bytes")
    if validate is not None:
        validate(data)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(path)
    record(source_id, filename, url, note)
    return path


def save_bytes(source_id: str, filename: str, data: bytes, url: str, note: str = "") -> Path:
    """Store bytes obtained by a custom fetch (range reads, paged APIs) and record them."""
    path = source_dir(source_id) / filename
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(path)
    record(source_id, filename, url, note)
    return path


def is_cached(source_id: str, filename: str) -> bool:
    return (source_dir(source_id) / filename).exists() and filename in load_manifest(source_id)["files"]


def not_html(data: bytes) -> None:
    head = data[:300].lstrip().lower()
    if head.startswith(b"<!doctype html") or head.startswith(b"<html"):
        raise FetchError("server returned an HTML page instead of data")
