// Boot: load data, start the map, then load every extension independently (one failing never stops the rest).
import { loadAll } from './core/data.js';
import { MapView } from './core/map.js';
import { createApp } from './core/app.js';
import { t, getLang, onLang } from './core/i18n.js';

const EXTENSIONS = ['basemap', 'selection', 'cities', 'assets', 'trade', 'lenses', 'yields', 'search', 'advisors',
  'explorer', 'almanac', 'share', 'changelog', 'hud', 'states'];

const boot = document.getElementById('boot');
const bootMsg = document.getElementById('boot-msg');
const bar = boot.querySelector('#boot-bar span');

async function start() {
  bootMsg.textContent = t('loading');
  let D;
  try {
    D = await loadAll((p, name) => { bar.style.width = (p * 100).toFixed(0) + '%'; bootMsg.textContent = t('loading_file', { f: name }); });
  } catch (e) {
    boot.classList.add('error');
    bootMsg.textContent = t('load_failed');
    const p = document.createElement('p');
    p.className = 'err';
    p.innerHTML = t('load_failed_help', { f: e.file || 'data', e: String(e.message).replace(/[<>]/g, '') });
    const b = document.createElement('button');
    b.className = 'btn primary'; b.textContent = t('retry'); b.onclick = () => location.reload();
    boot.append(p, b);
    return;
  }
  const map = new MapView(document.getElementById('map'), D);
  const app = createApp(D, map);
  window.civ = app; // handy for the console and the dev pages

  // initial view: whole country (lower 48 + insets)
  const e = D.meta.extent;
  const f = map.fitBox(e[0], -e[3], e[2], -e[1], 30, innerWidth > 760 ? 70 : 0);
  map.setCam(f.u, f.v, f.s);
  map.minS = f.s * 0.6;
  app.home = () => { const g = map.fitBox(e[0], -e[3], e[2], -e[1], 30, innerWidth > 760 ? 70 : 0); map.flyTo(g.u, g.v, g.s); };

  // hit testing shared by extensions: highest priority first
  app.hit = [];
  app.addHit = (h) => { app.hit.push(h); app.hit.sort((a, b) => (b.priority || 0) - (a.priority || 0)); };
  map.on('click', ({ x, y }) => {
    for (const h of app.hit) { const r = h.test(x, y); if (r) { r.activate && r.activate(); return; } }
  });
  map.on('hover', (p) => {
    if (!p) { app.tooltip(); return; }
    for (const h of app.hit) { const r = h.test(p.x, p.y, true); if (r && r.tip) { app.tooltip(p.x, p.y, r.tip()); map.canvas.style.cursor = r.activate ? 'pointer' : ''; return; } }
    map.canvas.style.cursor = '';
    app.tooltip();
  });

  // top bar brand
  const top = document.getElementById('topbar');
  top.innerHTML = `<div class="brand serif"></div>`;
  const brand = () => { top.querySelector('.brand').textContent = t('brand'); document.title = t('brand'); };
  brand(); onLang(brand);

  const results = await Promise.allSettled(EXTENSIONS.map(async name => {
    const mod = await import(`./ext/${name}.js`);
    await mod.register(app);
    return name;
  }));
  results.forEach((r, i) => {
    if (r.status === 'rejected') { console.error('[extension]', EXTENSIONS[i], r.reason); app.toast(t('ext_failed', { n: EXTENSIONS[i] }), 5000); }
  });

  // rail footer: language + version link
  const langBtn = document.createElement('button');
  langBtn.className = 'rbtn lang';
  const paintLang = () => { langBtn.textContent = t('lang'); langBtn.setAttribute('aria-label', t('lang_label')); };
  paintLang(); onLang(paintLang);
  langBtn.onclick = () => app.setLang(getLang() === 'zh' ? 'en' : 'zh');
  const ver = document.createElement('a');
  ver.className = 'ver'; ver.href = '#/changelog'; ver.textContent = 'v' + app.version;
  ver.title = t('changelog');
  app.rail.foot.append(langBtn, ver);

  app.applyHash(true);
  boot.classList.add('done');
  setTimeout(() => boot.remove(), 600);
  app.emit('ready');
}

start();
