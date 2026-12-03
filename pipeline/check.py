"""`civ check`: validate web/data against the contracts and print a data-quality report.

Every line is PASS / NOTE / WARN / FAIL. Any FAIL -> exit code 1.
The report is also written to data/quality_report.txt and web/data/quality.json (shown in the Almanac).
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path

from . import contracts as K
from .core import cache, hexgrid, paths, util


class Report:
    def __init__(self):
        self.lines = []

    def add(self, level, check, msg):
        self.lines.append({"level": level, "check": check, "msg": msg})

    def ok(self, check, msg):
        self.add("PASS", check, msg)

    def note(self, check, msg):
        self.add("NOTE", check, msg)

    def warn(self, check, msg):
        self.add("WARN", check, msg)

    def fail(self, check, msg):
        self.add("FAIL", check, msg)

    def summary(self):
        s = {"PASS": 0, "NOTE": 0, "WARN": 0, "FAIL": 0}
        for l in self.lines:
            s[l["level"]] += 1
        return s


def _bad_numbers(obj, path="$", out=None, limit=5):
    """Find NaN/Infinity (JSON forbids them; our writer refuses them too)."""
    if out is None:
        out = []
    if len(out) >= limit:
        return out
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        out.append(path)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _bad_numbers(v, f"{path}.{k}", out, limit)
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:20000]):
            _bad_numbers(v, f"{path}[{i}]", out, limit)
    return out


def check_schema(R: Report, D: dict):
    for name, spec in K.FILES.items():
        p = util.web(name)
        if not p.exists():
            R.fail(f"{name}.exists", f"web/data/{name}.json is missing")
            continue
        try:
            obj = json.loads(p.read_text())
        except Exception as e:
            R.fail(f"{name}.json", f"does not parse: {e}")
            continue
        D[name] = obj
        if not isinstance(obj, spec["type"]):
            R.fail(f"{name}.type", f"top level should be {spec['type'].__name__}")
            continue
        missing = [k for k in spec.get("keys", []) if k not in obj]
        if missing:
            R.fail(f"{name}.keys", f"missing keys {missing}")
        if "table" in spec:
            if obj.get("fields") != spec["table"]:
                R.fail(f"{name}.fields", f"fields differ from contract: {obj.get('fields')}")
        if "table_prefix" in spec:
            if obj.get("fields", [])[:len(spec["table_prefix"])] != spec["table_prefix"]:
                R.fail(f"{name}.fields", "table does not start with the contract prefix")
        if "fields" in obj and "rows" in obj:
            n = len(obj["fields"])
            bad = sum(1 for r in obj["rows"] if len(r) != n)
            if bad:
                R.fail(f"{name}.rows", f"{bad} rows have the wrong length")
        bad = _bad_numbers(obj)
        if bad:
            R.fail(f"{name}.numbers", f"NaN/Infinity at {bad}")
        if not any(l["check"].startswith(name + ".") and l["level"] == "FAIL" for l in R.lines):
            R.ok(f"{name}.schema", f"{p.stat().st_size / 1e6:.2f} MB, structure matches contract")
    for (f, k), fields in K.SUBTABLES.items():
        t = D.get(f, {}).get(k)
        if t is None:
            continue
        if t.get("fields") != fields:
            R.fail(f"{f}.{k}.fields", f"fields differ from contract: {t.get('fields')}")
        elif any(len(r) != len(fields) for r in t["rows"]):
            R.fail(f"{f}.{k}.rows", "row length mismatch")
        else:
            R.ok(f"{f}.{k}.schema", f"{len(t['rows'])} rows")


def check_hexes(R: Report, D: dict):
    H = D.get("hexes")
    if not H:
        return
    F = H["fields"]
    ix = {f: i for i, f in enumerate(F)}
    rows = H["rows"]
    keys = set()
    dup = 0
    errs = []
    for r in rows:
        k = (r[ix["q"]], r[ix["r"]])
        if k in keys:
            dup += 1
        keys.add(k)
        if not isinstance(r[ix["q"]], int) or not isinstance(r[ix["r"]], int):
            errs.append("non-integer q/r")
        if r[ix["region"]] not in K.REGIONS:
            errs.append(f"region {r[ix['region']]}")
        if r[ix["terrain"]] not in K.TERRAINS:
            errs.append(f"terrain {r[ix['terrain']]}")
        if r[ix["relief_class"]] not in K.RELIEF:
            errs.append(f"relief {r[ix['relief_class']]}")
        if r[ix["feature"]] not in K.FEATURES:
            errs.append(f"feature {r[ix['feature']]}")
        if r[ix["improvement"]] not in K.IMPROVEMENTS:
            errs.append(f"improvement {r[ix['improvement']]}")
        land = r[ix["land"]]
        if not (isinstance(land, (int, float)) and 0 < land <= 1):
            errs.append(f"land {land}")
    if dup:
        R.fail("hexes.unique", f"{dup} duplicate (q, r)")
    else:
        R.ok("hexes.unique", f"{len(rows)} hexes, all (q, r) unique")
    if errs:
        R.fail("hexes.enums", f"{len(errs)} invalid values, e.g. {sorted(set(errs))[:5]}")
    else:
        R.ok("hexes.enums", "region / terrain / relief / feature / improvement values within contract")
    meta = D.get("meta", {})
    if meta and meta.get("grid", {}).get("hex_count") != len(rows):
        R.fail("hexes.count", f"meta.grid.hex_count {meta['grid'].get('hex_count')} != {len(rows)}")
    by_region = {}
    for r in rows:
        by_region[r[ix["region"]]] = by_region.get(r[ix["region"]], 0) + 1
    R.note("hexes.coverage", "hexes by region: " + ", ".join(f"{k} {v}" for k, v in sorted(by_region.items())))
    no_elev = sum(1 for r in rows if r[ix["elev"]] is None)
    no_lc = sum(1 for r in rows if r[ix["lc"]] is None)
    (R.warn if no_elev > 10 else R.note)("hexes.elevation", f"{no_elev} hexes without ETOPO samples (terrain falls back to defaults)")
    (R.warn if no_lc > 60 else R.note)("hexes.landcover", f"{no_lc} hexes without enough NLCD pixels (land cover null)")
    nat = meta.get("national", {})
    hp = sum(r[ix["pop"]] or 0 for r in rows)
    cp = sum((r[D["counties"]["fields"].index("pop")] or 0) for r in D.get("counties", {}).get("rows", []))
    if cp:
        diff = abs(hp - cp) / cp
        (R.ok if diff < 0.005 else R.warn)("hexes.pop_conservation", f"hex population sum {hp:,} vs county sum {cp:,} ({diff:.3%} difference)")
    if nat.get("pop") and cp:
        (R.ok if nat["pop"] == cp else R.warn)("national.pop_matches_map", f"top-bar population {nat['pop']:,} = sum of mapped counties {cp:,} (incl. Puerto Rico ACS 5-yr; Alaska excluded)")
    for y in ("gold", "food", "production", "science", "culture"):
        hs = sum(r[ix[y]] or 0 for r in rows)
        cs = sum((r[D["counties"]["fields"].index(y if y != "gold" else "gdp")] or 0) for r in D["counties"]["rows"])
        if cs:
            d = abs(hs - cs) / cs
            (R.ok if d < 0.005 else R.warn)(f"hexes.{y}_conservation", f"hex sum vs county sum differ by {d:.3%}")


def check_surround(R: Report, D: dict):
    S = D.get("surround")
    if not S:
        return
    f = S["fields"]
    iq, ir, ik, ireg = f.index("q"), f.index("r"), f.index("kind"), f.index("region")
    us = {(r[0], r[1]) for r in D["hexes"]["rows"]}
    seen, overlap, bad = set(), 0, []
    kinds = {}
    for row in S["rows"]:
        k = (row[iq], row[ir])
        if k in us or k in seen:
            overlap += 1
        seen.add(k)
        if row[ik] not in K.SURROUND_KINDS or row[ireg] not in K.REGIONS:
            bad.append((row[ik], row[ireg]))
        kinds[row[ik]] = kinds.get(row[ik], 0) + 1
    (R.fail if overlap else R.ok)("surround.disjoint", f"{len(seen)} surrounding hexes; {overlap} overlap U.S. land hexes or repeat")
    (R.fail if bad else R.ok)("surround.enums", f"kinds {kinds}" if not bad else f"invalid kind/region {bad[:5]}")
    # every U.S. hex on the edge of the board would leave a hole: each neighbour must be U.S. or surround
    holes = sum(1 for (q, r) in us for nb in hexgrid.neighbors(q, r) if nb not in us and nb not in seen)
    (R.warn if holes else R.ok)("surround.no_holes", f"{holes} U.S.-hex neighbours missing from the board")


def check_references(R: Report, D: dict):
    prov = D.get("provenance", {})
    ids = {s["id"] for s in prov.get("sources", [])}
    used = set()
    bad = []

    def need(where, srcs):
        for s in srcs or []:
            used.add(s)
            if s not in ids:
                bad.append(f"{where}:{s}")
    for name in ("counties", "states"):
        for f, m in (D.get(name, {}).get("meta") or {}).items():
            missing = [k for k in K.FIELDMETA_KEYS if k not in m]
            if missing:
                R.fail(f"{name}.meta.{f}", f"FieldMeta missing {missing}")
            need(f"{name}.{f}", m.get("source"))
    for L in D.get("lenses", []):
        missing = [k for k in K.LENS_KEYS if k not in L]
        if missing:
            R.fail(f"lenses.{L.get('id')}", f"missing {missing}")
        need(f"lens.{L.get('id')}", L.get("source"))
        if L.get("field") not in D.get("counties", {}).get("fields", []):
            R.fail(f"lenses.{L.get('id')}.field", f"field {L.get('field')} not in counties.json")
    for k, y in D.get("meta", {}).get("yields", {}).items():
        need(f"yield.{k}", y.get("source"))
    for k, l in D.get("meta", {}).get("layers", {}).items():
        need(f"layer.{k}", l.get("sources"))
        if not l.get("caveat") or not l.get("caveat_zh"):
            R.fail(f"meta.layers.{k}", "layer without a stated limitation (caveat)")
    for w in D.get("wonders", {}).get("wonders", []):
        missing = [k for k in K.WONDER_KEYS if k not in w]
        if missing:
            R.fail(f"wonders.{w.get('id')}", f"missing {missing}")
        need(f"wonder.{w.get('id')}", w.get("source"))
    if bad:
        R.fail("refs.sources", f"{len(bad)} references to unknown source ids: {bad[:6]}")
    else:
        R.ok("refs.sources", f"every field, lens, yield, layer and wonder cites known sources ({len(used)} distinct ids)")
    unused = ids - used - {"census_cbsa", "census_gazetteer", "census_cenpop", "census_boundaries", "ne_50m", "ne_10m",
                           "faf5", "eia_860m", "eia_coal", "msha_mines", "eia_shale", "usace_ports", "faa_airports", "dod_mirta"}
    if unused:
        R.note("refs.unused", f"sources not cited by a field/lens/layer: {sorted(unused)}")
    rules = D.get("meta", {}).get("rules", {})
    bad_rules = [k for k, v in rules.items() if not isinstance(v, dict) or "value" not in v or not v.get("desc")]
    if bad_rules:
        R.fail("meta.rules", f"rules without value/desc: {bad_rules}")
    else:
        R.ok("meta.rules", f"{len(rules)} selection rules, each with a value and a description")
    for c in D.get("cities", {}).get("cities", [])[:5000]:
        missing = [k for k in K.CITY_KEYS if k not in c]
        if missing:
            R.fail(f"cities.{c.get('id')}", f"missing {missing}")
            break
    for rt in D.get("trade", {}).get("routes", []):
        missing = [k for k in K.ROUTE_KEYS if k not in rt]
        if missing:
            R.fail("trade.route", f"missing {missing}")
            break


def check_provenance(R: Report, D: dict, verify_hash=True):
    prov = D.get("provenance", {})
    n_files = 0
    official = 0
    for s in prov.get("sources", []):
        missing = [k for k in K.PROV_KEYS if k not in s]
        if missing:
            R.fail(f"provenance.{s.get('id')}", f"missing {missing}")
        if not s.get("files"):
            R.fail(f"provenance.{s.get('id')}.files", "no cached files recorded")
            continue
        official += 1 if s.get("official", True) else 0
        for f in s["files"]:
            n_files += 1
            if any(k not in f for k in K.FILE_KEYS) or len(f.get("sha256", "")) != 64:
                R.fail(f"provenance.{s['id']}.{f.get('file')}", "incomplete file record")
                continue
            p = cache.source_dir(s["id"]) / f["file"]
            if not p.exists():
                R.warn(f"provenance.{s['id']}.{f['file']}", "cached file not on disk (fresh checkout?)")
                continue
            if p.stat().st_size != f["bytes"]:
                R.fail(f"provenance.{s['id']}.{f['file']}", "size differs from manifest")
            elif verify_hash and cache.sha256_file(p) != f["sha256"]:
                R.fail(f"provenance.{s['id']}.{f['file']}", "sha256 differs from manifest")
    k = len(prov.get("sources", []))
    (R.ok if 25 <= k else R.warn)("provenance.count", f"{k} sources ({official} official government, {k - official} non-government), {n_files} files, sha256 verified")
    for s in prov.get("sources", []):
        if not s.get("official", True):
            R.note(f"provenance.{s['id']}", f"non-government source: {s['publisher']} — used for: {s['use']}")


def check_quality(R: Report, D: dict):
    C = D.get("counties")
    if C:
        F = C["fields"]
        rows = C["rows"]
        meta = C.get("meta", {})
        for f in F[5:-1]:
            if f == "cbsa":
                n = sum(1 for r in rows if r[F.index(f)] is None)
                R.note("counties.cbsa", f"{n} counties belong to no metro/micro area (rural; null is the true answer)")
                continue
            i = F.index(f)
            nulls = sum(1 for r in rows if r[i] is None)
            if nulls == 0:
                continue
            share = nulls / len(rows)
            lvl = R.warn if share > 0.1 else R.note
            lvl(f"counties.{f}.nulls", f"{nulls} of {len(rows)} counties null ({share:.1%}) — {meta.get(f, {}).get('source')}")
        ie = F.index("est")
        est_counts = {}
        for r in rows:
            for e in r[ie] or []:
                est_counts[e] = est_counts.get(e, 0) + 1
        if est_counts:
            R.note("counties.estimates", "counties with estimated values (flagged in data): " +
                   ", ".join(f"{k} {v}" for k, v in sorted(est_counts.items(), key=lambda kv: -kv[1])))
        zeros_jobs = sum(1 for r in rows if r[F.index("jobs_total")] == 0)
        if zeros_jobs:
            R.warn("counties.jobs_zero", f"{zeros_jobs} counties with 0 total jobs")
    Ci = D.get("cities", {}).get("cities", [])
    if Ci:
        no_cit = sum(1 for c in Ci if not c.get("citizens"))
        acs5 = sum(1 for c in Ci if c.get("citizens") and c["citizens"]["source"] == "acs5")
        R.note("cities.citizens", f"{len(Ci)} cities; citizens from ACS 1-yr for {len(Ci) - acs5 - no_cit}, ACS 5-yr for {acs5}, none for {no_cit}")
        titled = sum(1 for c in Ci if c["title"]["id"] != "diversified")
        R.note("cities.titles", f"{titled} cities earned a specialty title; {len(Ci) - titled} are 'Diversified'")
        partial = sum(1 for c in Ci if c.get("lq_partial_codes"))
        R.note("cities.qcew_partial", f"{partial} cities have at least one industry used for districts/titles that is a lower bound or an estimate (QCEW suppression; 2025 MSA industry detail is unpublished, so member-county sums are used)")
        nogdp = sum(1 for c in Ci if c["yields"]["gold"] is None)
        (R.warn if nogdp > 20 else R.note)("cities.gdp_null", f"{nogdp} cities without GDP (Puerto Rico: no BEA county GDP)")
    R.note("coverage.territories", "Out of scope: Alaska (by design, see DECISIONS.md), Guam, U.S. Virgin Islands, American Samoa, Northern Mariana Islands (not in the 1:20M boundary file or most sources).")
    W = D.get("wonders", {}).get("wonders", [])
    kinds = {}
    for w in W:
        kinds[w["kind"]] = kinds.get(w["kind"], 0) + 1
    R.note("wonders.count", ", ".join(f"{k} {v}" for k, v in kinds.items()))
    res = D.get("resources", {})
    if res.get("dropped"):
        R.note("resources.dropped", f"points that fell outside every land hex (beyond 2 rings): {res['dropped']}")


def run(verbose=False) -> int:
    R = Report()
    D = {}
    check_schema(R, D)
    if "hexes" in D and "counties" in D:
        check_hexes(R, D)
        check_surround(R, D)
    check_references(R, D)
    check_provenance(R, D)
    check_quality(R, D)
    s = R.summary()
    width = max(len(l["check"]) for l in R.lines) if R.lines else 10
    out_lines = [f"{l['level']:<5} {l['check']:<{width}}  {l['msg']}" for l in R.lines]
    text = "\n".join(out_lines) + f"\n\nPASS {s['PASS']}  NOTE {s['NOTE']}  WARN {s['WARN']}  FAIL {s['FAIL']}\n"
    print(text)
    (paths.DATA / "quality_report.txt").write_text(text)
    util.write_json(util.web("quality"), {"generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                          "summary": s, "lines": R.lines})
    return 1 if s["FAIL"] else 0
