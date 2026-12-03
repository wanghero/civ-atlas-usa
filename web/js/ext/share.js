// Share: copy the current URL (it encodes view, lens, layers and route) or download a 1200×630 image.
import { drawYield } from '../art/icons.js';

export function register(app) {
  const { map, D, t, esc } = app;
  const zh = () => app.getLang() === 'zh';
  const svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="m8.2 10.8 7.6-4.4M8.2 13.2l7.6 4.4"/></svg>';
  app.rail.add({ order: 60, id: 'share', label: 'share', svg, onClick: () => openShare() });

  function openShare() {
    app.replace();
    const body = app.drawer.open({ title: t('share'), html: `
      <p class="cap">${zh() ? '链接记录了当前的视角、透镜、图层和打开的面板，别人打开会看到同样的画面。' : 'The link records the current view, lens, layers and open panel, so others see the same thing.'}</p>
      <input type="text" readonly value="${esc(location.href)}" style="width:100%" data-url>
      <div class="row" style="margin-top:10px"><button class="btn primary" data-copy>${t('share_link')}</button><button class="btn" data-img>${t('share_image')}</button></div>
      <div data-prev style="margin-top:14px"></div>` });
    body.querySelector('[data-copy]').onclick = async () => {
      const u = body.querySelector('[data-url]');
      try { await navigator.clipboard.writeText(u.value); } catch { u.select(); document.execCommand('copy'); }
      app.toast(t('copied'));
    };
    body.querySelector('[data-img]').onclick = () => {
      const c = shareImage();
      const img = new Image(); img.src = c.toDataURL('image/png'); img.style.cssText = 'width:100%;border-radius:8px';
      img.alt = 'Share image preview';
      body.querySelector('[data-prev]').replaceChildren(img);
      c.toBlob(b => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'civ-atlas-usa.png'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); app.toast(t('image_saved')); });
    };
  }

  function shareImage() {
    const W = 1200, H = 630;
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const ctx = c.getContext('2d');
    // keep the same centre, scale so the visible width matches
    const cam = { u: map.cam.u, v: map.cam.v, s: map.cam.s * Math.min(W / map.W, H / map.H) };
    map.renderTo(ctx, W, H, cam, 1);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    const g = ctx.createLinearGradient(0, 0, 0, 120);
    g.addColorStop(0, 'rgba(22,36,47,.92)'); g.addColorStop(1, 'rgba(22,36,47,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, 120);
    ctx.fillStyle = '#efe4c8'; ctx.font = '600 30px "Iowan Old Style", Palatino, "Songti SC", serif'; ctx.textBaseline = 'top';
    const lens = app.state.lens ? app.lensFor(app.state.lens) : null;
    ctx.fillText(lens ? app.L(lens, 'title') : t('brand'), 28, 22);
    ctx.font = '15px "Avenir Next", system-ui, sans-serif'; ctx.fillStyle = '#c9bea3';
    ctx.fillText(lens ? `${lens.year || ''} · ${(lens.source || []).map(s => D.sourceById.get(s)?.publisher.replace(/\s*\(.*$/, '') || s).join(', ')}` : t('brand'), 28, 62);
    // yields strip
    const YK = ['gold', 'food', 'production', 'science', 'culture'];
    ctx.fillStyle = 'rgba(22,36,47,.9)'; ctx.beginPath(); ctx.roundRect(W - 560, H - 58, 540, 42, 21); ctx.fill();
    let x = W - 550;
    ctx.font = '600 15px "Avenir Next", system-ui, sans-serif'; ctx.textBaseline = 'middle';
    for (const k of YK) { drawYield(ctx, k, x + 14, H - 37, 26); ctx.fillStyle = '#efe4c8'; ctx.fillText(app.fmt(D.meta.yields[k].total, D.meta.yields[k].format), x + 32, H - 36); x += 106; }
    ctx.font = '12px "Avenir Next", system-ui, sans-serif'; ctx.fillStyle = '#c9bea3'; ctx.textBaseline = 'alphabetic';
    ctx.fillText(zh() ? '数据：美国政府开放数据等 32 个来源 · 地图美术全部由代码绘制' : 'Data: 32 open sources, mostly U.S. Government · all map art drawn in code', 28, H - 20);
    return c;
  }
  app.shareImage = shareImage;
}
