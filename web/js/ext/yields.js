// Top bar with the five national yields; each opens a leaderboard of cities and states.
const YK = ['gold', 'food', 'production', 'science', 'culture'];

export function register(app) {
  const { D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';
  const top = document.getElementById('topbar');
  const box = document.createElement('div');
  box.className = 'yields';
  box.setAttribute('role', 'toolbar');
  top.appendChild(box);
  function paint() {
    box.innerHTML = YK.map(k => {
      const m = D.meta.yields[k];
      return `<button class="ybtn" data-y="${k}" aria-pressed="false" title="${esc(app.L(m))} · ${esc(m.desc)}">${app.icon('yield', k)}<b>${app.fmt(m.total, m.format)}</b><small>${esc(app.L(m)).replace(/（.*|\(.*/, '')}</small></button>`;
    }).join('');
    box.querySelectorAll('[data-y]').forEach(b => b.onclick = () => app.go('leaders', b.dataset.y));
  }
  paint();
  app.on('lang', paint);

  app.route('leaders', (k) => {
    if (!YK.includes(k)) k = 'gold';
    box.querySelectorAll('[data-y]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.y === k)));
    const m = D.meta.yields[k];
    const cities = D.cities.filter(c => c.yields[k] !== null).sort((a, b) => b.yields[k] - a.yields[k]).slice(0, 25);
    const states = D.states.filter(s => s[k === 'gold' ? 'gdp' : k] !== null).sort((a, b) => b[k === 'gold' ? 'gdp' : k] - a[k === 'gold' ? 'gdp' : k]).slice(0, 15);
    const maxC = cities[0]?.yields[k] || 1, maxS = states[0]?.[k === 'gold' ? 'gdp' : k] || 1;
    const col = `var(--${k})`;
    const html = `
      <div class="row">${app.icon('yield', k, 'yicon', '')}<b class="serif" style="font-size:24px">${app.fmt(m.total, m.format)}</b><span class="muted">${t('nation')} · ${esc(m.year)}</span></div>
      <p class="cap">${esc(m.desc)}${m.naics ? ` NAICS ${m.naics.join(', ')}.` : ''}</p>${app.cite(m.source, m.year)}
      <div class="tabs" role="tablist">${YK.map(y => `<button class="tab" role="tab" aria-selected="${y === k}" data-y="${y}">${esc(app.L(D.meta.yields[y])).replace(/（.*|\(.*/, '')}</button>`).join('')}</div>
      <h3>${t('top_cities')}</h3>
      <div class="bars">${cities.map((c, i) => `<button class="bar" data-city="${c.id}"><span class="lbl">${i + 1}. ${esc(c.short)}, ${esc(c.state)}</span><span class="track"><span class="fill" style="width:${c.yields[k] / maxC * 100}%;background:${col}"></span></span><span class="v">${app.fv(c.yields[k], m.format, c.yields_est.includes(k))}</span></button>`).join('')}</div>
      <h3>${t('top_states')}</h3>
      <div class="bars">${states.map((s, i) => { const v = s[k === 'gold' ? 'gdp' : k]; return `<button class="bar" data-state="${s.abbr}"><span class="lbl">${i + 1}. ${esc(s.name)}</span><span class="track"><span class="fill" style="width:${v / maxS * 100}%;background:${col}"></span></span><span class="v">${app.fv(v, m.format)}</span></button>`; }).join('')}</div>
      <p class="cap">${t('estimated_note')}</p>`;
    const body = app.drawer.open({ title: `${t('leaderboard')}：${esc(app.L(m))}`, html, onClose: () => box.querySelectorAll('[data-y]').forEach(b => b.setAttribute('aria-pressed', 'false')) });
    body.querySelectorAll('.tab[data-y]').forEach(b => b.onclick = () => app.go('leaders', b.dataset.y));
    body.querySelectorAll('[data-city]').forEach(b => b.onclick = () => app.go('city', b.dataset.city));
    body.querySelectorAll('[data-state]').forEach(b => b.onclick = () => {
      const s = D.stateByAbbr.get(b.dataset.state);
      app.select('states', new Set([s.abbr]), 'leaders');
      body.querySelectorAll('[data-state]').forEach(x => x.classList.toggle('sel', x === b));
      if (s.bbox) app.flyToBox(s.bbox);
    });
  });
}
