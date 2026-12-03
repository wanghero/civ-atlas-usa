// Search box: cities, counties, states, wonders. "/" focuses it.
export function register(app) {
  const { D, t, esc } = app;
  const wrap = document.getElementById('search-wrap');
  wrap.innerHTML = `<input id="search" type="search" autocomplete="off" spellcheck="false" aria-label="${t('search_ph')}" placeholder="${t('search_ph')}"><div id="search-results" role="listbox" hidden></div>`;
  const input = wrap.querySelector('input'), list = wrap.querySelector('#search-results');
  app.on('lang', () => { input.placeholder = t('search_ph'); input.setAttribute('aria-label', t('search_ph')); });

  const zhKind = { city: ['城市', 'City'], county: ['县', 'County'], state: ['州', 'State'], wonder: ['奇观', 'Wonder'] };
  const items = [];
  for (const c of D.cities) items.push({ kind: 'city', name: c.short, full: c.name, sub: c.state, w: 3 + c.tier, go: () => app.go('city', c.id) });
  for (const s of D.states) items.push({ kind: 'state', name: s.name, full: s.name + ' ' + s.abbr, sub: s.abbr, w: 8, go: () => { app.select('states', new Set([s.abbr]), 'search'); s.bbox && app.flyToBox(s.bbox); } });
  for (const c of D.counties) if (c.name) items.push({ kind: 'county', name: `${c.name}, ${c.state}`, full: c.name + ' ' + c.state + ' ' + c.fips, sub: c.fips, w: 1 + Math.log10((c.pop || 10)) / 3, go: () => app.go('county', c.fips) });
  for (const w of D.wonders) items.push({ kind: 'wonder', name: w.name, full: w.name, sub: w.state || '', w: 6, go: () => app.go('wonder', w.id) });
  for (const it of items) it.key = it.full.toLowerCase();

  let res = [], active = 0;
  function run() {
    const q = input.value.trim().toLowerCase();
    if (!q) { list.hidden = true; return; }
    res = items.map(it => {
      const i = it.key.indexOf(q);
      if (i < 0) return null;
      return [it, (i === 0 ? 10 : it.key[i - 1] === ' ' ? 6 : 1) + it.w];
    }).filter(Boolean).sort((a, b) => b[1] - a[1]).slice(0, 12).map(x => x[0]);
    active = 0;
    list.hidden = false;
    list.innerHTML = res.length ? res.map((it, i) => `<button role="option" class="${i === active ? 'active' : ''}" data-i="${i}"><span>${esc(it.name)}</span><span class="muted">${zhKind[it.kind][app.getLang() === 'zh' ? 0 : 1]}</span></button>`).join('')
      : `<div class="empty">${t('no_results', { q: esc(input.value.trim()) })}</div>`;
    list.querySelectorAll('button').forEach(b => b.onclick = () => pick(+b.dataset.i));
  }
  function pick(i) { const it = res[i]; if (!it) return; list.hidden = true; input.value = it.name; input.blur(); it.go(); }
  input.addEventListener('input', run);
  input.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { active = (active + (e.key === 'ArrowDown' ? 1 : -1) + res.length) % Math.max(1, res.length); list.querySelectorAll('button').forEach((b, i) => b.classList.toggle('active', i === active)); e.preventDefault(); }
    if (e.key === 'Enter') pick(active);
    if (e.key === 'Escape') { list.hidden = true; input.blur(); }
  });
  input.addEventListener('blur', () => setTimeout(() => list.hidden = true, 150));
  window.addEventListener('keydown', e => {
    if (e.key === '/' && !e.target.closest('input, textarea, select')) { e.preventDefault(); input.focus(); input.select(); }
    if (e.key === 'Escape' && !e.target.closest('input')) { if (app.drawer.isOpen) app.drawer.close(true); else if (!document.getElementById('page').hidden) app.go('map'); }
  });
}
