"""Command line: list / fetch / process / build / check / all / serve / package."""
from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

from . import registry
from .core import cache, paths, util

PORT = 8060  # registered in ~/.claude/ports.md


def cmd_list(args):
    print(f"{'id':<20} {'publisher':<34} {'year':<10} use")
    for m in registry.sources():
        M = m.META
        st = "cached" if cache.manifest_path(M["id"]).exists() else "      "
        print(f"{M['id']:<20} {M['publisher'][:33]:<34} {str(M['year'])[:9]:<10} {M['use'][:60]}  [{st}]")
    print(f"\n{len(registry.sources())} sources")
    print("\nbuilders (dependency order):")
    for b in registry.builders():
        fresh, why = registry.is_fresh(b)
        print(f"  {b.NAME:<14} {'fresh' if fresh else 'stale':<6} {why:<28} -> {', '.join(b.OUTPUTS)}")


def _pick(ids):
    mods = registry.sources()
    if not ids:
        return mods
    want = set(ids)
    out = [m for m in mods if m.META["id"] in want]
    unknown = want - {m.META["id"] for m in out}
    if unknown:
        sys.exit(f"unknown source(s): {', '.join(sorted(unknown))}")
    return out


def cmd_fetch(args):
    failed = []
    for m in _pick(args.ids):
        t = time.time()
        print(f"fetch {m.META['id']} ...", flush=True)
        try:
            m.fetch()
            man = cache.load_manifest(m.META["id"])
            tot = sum(f["bytes"] for f in man["files"].values())
            print(f"  ok  {len(man['files'])} file(s), {tot / 1e6:.1f} MB, {time.time() - t:.1f}s")
        except Exception as e:  # keep going; report at the end
            failed.append(m.META["id"])
            print(f"  FAILED: {e}")
            if args.verbose:
                traceback.print_exc()
    if failed:
        print(f"\nfetch failed for: {', '.join(failed)}")
        sys.exit(1)


def _interim_fresh(m) -> bool:
    out = util.interim(m.META["id"])
    if not out.exists():
        return False
    man = cache.manifest_path(m.META["id"])
    deps = [Path(m.__file__)] + ([man] if man.exists() else [])
    return all(d.stat().st_mtime <= out.stat().st_mtime for d in deps)


def cmd_process(args):
    failed = []
    for m in _pick(args.ids):
        if not args.force and _interim_fresh(m):
            print(f"process {m.META['id']:<20} skip (up to date)")
            continue
        t = time.time()
        print(f"process {m.META['id']:<20}", end=" ", flush=True)
        try:
            m.process()
            print(f"ok {time.time() - t:.1f}s")
        except Exception as e:
            failed.append(m.META["id"])
            print(f"FAILED: {e}")
            if args.verbose:
                traceback.print_exc()
    if failed:
        print(f"\nprocess failed for: {', '.join(failed)}")
        sys.exit(1)


def cmd_build(args):
    registry.run_builders(only=set(args.names) if args.names else None, force=args.force)


def cmd_check(args):
    from . import check
    sys.exit(check.run(verbose=args.verbose))


def cmd_all(args):
    args.ids = []
    cmd_fetch(args)
    cmd_process(args)
    args.names = []
    cmd_build(args)
    cmd_check(args)


def cmd_serve(args):
    import functools
    import http.server
    class NoCache(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        def log_message(self, *a):
            pass
    handler = functools.partial(NoCache, directory=str(paths.WEB))
    handler.func.extensions_map[".js"] = "text/javascript"
    with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as srv:
        print(f"serving web/ at http://127.0.0.1:{args.port}/  (Ctrl-C to stop)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


def cmd_package(args):
    from . import package
    package.run()


def main(argv=None):
    p = argparse.ArgumentParser(prog="civ", description="Civ-style hex atlas of the United States — data pipeline")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list sources and builders").set_defaults(fn=cmd_list)
    f = sub.add_parser("fetch", help="download raw files (cached)")
    f.add_argument("ids", nargs="*")
    f.set_defaults(fn=cmd_fetch)
    pr = sub.add_parser("process", help="raw -> data/interim tidy JSON")
    pr.add_argument("ids", nargs="*")
    pr.add_argument("--force", action="store_true")
    pr.set_defaults(fn=cmd_process)
    b = sub.add_parser("build", help="run builders in dependency order -> web/data")
    b.add_argument("names", nargs="*")
    b.add_argument("--force", action="store_true")
    b.set_defaults(fn=cmd_build)
    sub.add_parser("check", help="validate contracts + data quality report").set_defaults(fn=cmd_check)
    a = sub.add_parser("all", help="fetch + process + build + check")
    a.add_argument("--force", action="store_true")
    a.set_defaults(fn=cmd_all)
    s = sub.add_parser("serve", help="serve the static site")
    s.add_argument("--port", type=int, default=PORT)
    s.set_defaults(fn=cmd_serve)
    sub.add_parser("package", help="zip the static site + source bundle into dist/").set_defaults(fn=cmd_package)
    args = p.parse_args(argv)
    if not hasattr(args, "force"):
        args.force = False
    args.fn(args)


if __name__ == "__main__":
    main()
