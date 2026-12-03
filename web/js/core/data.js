// Loads web/data/*.json and builds the indexes every extension shares.
import { key } from './hex.js';

export const FILES = ['meta', 'geo', 'hexes', 'counties', 'lenses', 'cities', 'states', 'resources', 'infrastructure',
  'wonders', 'trade', 'military', 'provenance'];
export const OPTIONAL = ['quality'];

function table(t) {
  // columnar {fields, rows} -> array of objects
  const f = t.fields;
  return t.rows.map(r => { const o = {}; for (let i = 0; i < f.length; i++) o[f[i]] = r[i]; return o; });
}

function path(polys) {
  // polys: [[ring flat ints...]...] in 100 m units -> Path2D in metres-space (u = x, v = -y)
  const p = new Path2D();
  for (const poly of polys) for (const ring of poly) {
    if (ring.length < 6) continue;
    p.moveTo(ring[0] * 100, -ring[1] * 100);
    for (let i = 2; i < ring.length; i += 2) p.lineTo(ring[i] * 100, -ring[i + 1] * 100);
    p.closePath();
  }
  return p;
}
function bbox(polys) {
  let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
  for (const poly of polys) for (const ring of poly) for (let i = 0; i < ring.length; i += 2) {
    const x = ring[i] * 100, y = -ring[i + 1] * 100;
    if (x < a) a = x; if (x > c) c = x; if (y < b) b = y; if (y > d) d = y;
  }
  return [a, b, c, d]; // in (u, v) space
}
function linePath(lines) {
  const p = new Path2D();
  for (const ln of lines) {
    p.moveTo(ln[0] * 100, -ln[1] * 100);
    for (let i = 2; i < ln.length; i += 2) p.lineTo(ln[i] * 100, -ln[i + 1] * 100);
  }
  return p;
}

export async function loadAll(onProgress, base = 'data/') {
  const raw = {};
  let done = 0;
  const all = FILES.concat(OPTIONAL);
  await Promise.all(all.map(async name => {
    let res;
    try {
      res = await fetch(`${base}${name}.json`);
      if (!res.ok) throw new Error('HTTP ' + res.status);
      raw[name] = await res.json();
    } catch (e) {
      if (OPTIONAL.includes(name)) { raw[name] = null; return; }
      const err = new Error(String(e.message || e)); err.file = `data/${name}.json`; throw err;
    } finally {
      done++; onProgress && onProgress(done / all.length, name);
    }
  }));
  return index(raw);
}

export function index(raw) {
  const D = { raw, meta: raw.meta, R: raw.meta.grid.R };
  // hexes
  D.hexes = table(raw.hexes);
  D.hexByKey = new Map();
  const R = D.R, S3 = Math.sqrt(3);
  for (const h of D.hexes) {
    h.x = R * S3 * (h.q + h.r / 2); h.y = R * 1.5 * h.r; h.u = h.x; h.v = -h.y;
    D.hexByKey.set(key(h.q, h.r), h);
  }
  // counties
  D.counties = table(raw.counties);
  D.countyByFips = new Map(D.counties.map(c => [c.fips, c]));
  D.countyFields = raw.counties.fields;
  D.countyMeta = raw.counties.meta;
  for (const g of raw.geo.counties) {
    const c = D.countyByFips.get(g.fips);
    const o = c || { fips: g.fips, name: g.name, state: g.state };
    o.path = path(g.polys); o.bbox = bbox(g.polys);
    if (!c) { D.counties.push(o); D.countyByFips.set(g.fips, o); }
  }
  // states
  D.states = table(raw.states);
  D.stateMeta = raw.states.meta;
  D.stateByAbbr = new Map(D.states.map(s => [s.abbr, s]));
  D.stateByFips = new Map(D.states.map(s => [s.fips, s]));
  for (const g of raw.geo.states) {
    const s = D.stateByFips.get(g.fips) || D.stateByAbbr.get(g.abbr);
    if (s) { s.path = path(g.polys); s.bbox = bbox(g.polys); s.polys = g.polys; }
  }
  D.land = new Path2D();
  for (const s of D.states) if (s.path) D.land.addPath(s.path);
  D.neighbors = raw.geo.neighbors.map(n => ({ name: n.name, region: n.region || 'conus', path: path(n.polys), bbox: bbox(n.polys) }));
  D.lakes = raw.geo.lakes.map(l => ({ name: l.name, path: path(l.polys), bbox: bbox(l.polys) }));
  D.rivers = raw.geo.rivers.map(r => ({ name: r.name, rank: r.rank, path: linePath(r.lines) }));
  D.roads = { major: new Path2D(), minor: new Path2D() };
  for (const r of raw.geo.roads) D.roads[r.type === 'Major Highway' ? 'major' : 'minor'].addPath(linePath(r.lines));
  D.rail = new Path2D();
  for (const r of raw.geo.rail) D.rail.addPath(linePath(r.lines));
  // cities
  D.cityDoc = raw.cities;
  D.cities = raw.cities.cities;
  D.cityById = new Map(D.cities.map(c => [c.id, c]));
  for (const c of D.cities) { c.u = c.x; c.v = -c.y; c.hue = hueOf(c.id); }
  // territory hexes per city
  D.cityHexes = new Map();
  for (const h of D.hexes) if (h.city) {
    if (!D.cityHexes.has(h.city)) D.cityHexes.set(h.city, []);
    D.cityHexes.get(h.city).push(h);
  }
  D.lenses = raw.lenses;
  D.lensById = new Map(D.lenses.map(l => [l.id, l]));
  D.resources = {
    plants: table(raw.resources.plants), mines: table(raw.resources.mines), coal: table(raw.resources.coal),
    plays: raw.resources.plays, kinds: raw.resources.kinds,
  };
  D.ports = table(raw.infrastructure.ports);
  D.airports = table(raw.infrastructure.airports);
  D.bases = table(raw.military.bases);
  D.militaryStates = raw.military.states;
  D.wonders = raw.wonders.wonders;
  D.trade = raw.trade;
  D.provenance = raw.provenance;
  D.sourceById = new Map(raw.provenance.sources.map(s => [s.id, s]));
  D.quality = raw.quality;
  for (const arr of [D.resources.plants, D.resources.mines, D.resources.coal, D.ports, D.airports, D.bases, D.wonders])
    for (const o of arr) { o.u = o.x; o.v = -o.y; }
  return D;
}

export function hueOf(id) {
  let h = 2166136261;
  for (const ch of String(id)) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); }
  return (h >>> 0) % 360;
}
