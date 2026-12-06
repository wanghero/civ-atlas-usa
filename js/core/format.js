// Number formatting. null always renders as "no data", never as 0.
import { getLang, t } from './i18n.js';

export function compact(v, digits = 1) {
  if (v === null || v === undefined || Number.isNaN(v)) return null;
  const a = Math.abs(v);
  if (getLang() === 'zh') {
    if (a >= 1e12) return (v / 1e12).toFixed(digits) + '万亿';
    if (a >= 1e8) return (v / 1e8).toFixed(digits) + '亿';
    if (a >= 1e4) return (v / 1e4).toFixed(a >= 1e6 ? 0 : digits) + '万';
    return Math.round(v).toLocaleString('zh-CN');
  }
  if (a >= 1e12) return (v / 1e12).toFixed(digits) + 'T';
  if (a >= 1e9) return (v / 1e9).toFixed(digits) + 'B';
  if (a >= 1e6) return (v / 1e6).toFixed(digits) + 'M';
  if (a >= 1e4) return (v / 1e3).toFixed(0) + 'K';
  return Math.round(v).toLocaleString('en-US');
}

export function fmt(v, format = 'int', opts = {}) {
  if (v === null || v === undefined || (typeof v === 'number' && Number.isNaN(v))) return t('no_data');
  if (typeof v === 'string') return v;
  switch (format) {
    case 'usd': return (getLang() === 'zh' ? '$' : '$') + (opts.full ? Math.round(v).toLocaleString() : compact(v));
    case 'pct': return v.toFixed(Math.abs(v) < 10 ? 1 : 0) + '%';
    case 'float': return v.toFixed(1);
    case 'int': return opts.full ? Math.round(v).toLocaleString() : compact(v);
    default: return String(v);
  }
}

// HTML snippet: value with estimate styling
export function fv(v, format, est = false, opts) {
  const s = fmt(v, format, opts);
  if (v === null || v === undefined) return `<span class="null">${s}</span>`;
  return est ? `<span class="est" title="${t('estimate')}">${s}*</span>` : `<span class="num">${s}</span>`;
}

export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export function km(m) { return (m / 1000).toFixed(0) + ' km'; }
