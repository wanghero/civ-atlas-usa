// Changelog page (#/changelog), linked from the version number in the rail.
import { CHANGELOG } from '../changelog-data.js';

export function register(app) {
  const { t, esc } = app;
  app.route('changelog', () => {
    const zh = app.getLang() === 'zh';
    const fmtDate = d => { const [y, m, dd] = d.split('-').map(Number); return zh ? `${y}年${m}月${dd}日` : new Date(y, m - 1, dd).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }); };
    app.page.open(`<h1>${t('changelog')}</h1>` + CHANGELOG.map((v, i) => `
      <section class="cl-card"><div class="cl-head"><code>v${esc(v.version)}</code>${i === 0 ? `<span class="cl-cur">${t('current')}</span>` : ''}<span class="date">${fmtDate(v.date)}</span></div>
      <ul>${(zh ? v.zh : v.en).map(s => `<li>${esc(s)}</li>`).join('')}</ul></section>`).join(''));
  });
}
