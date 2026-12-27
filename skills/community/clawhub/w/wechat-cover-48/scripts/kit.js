// Shared helpers for the 48 cover styles.
// A style render(c, o) returns a complete HTML document via doc(o, css, inner).
// c: normalized content object; o: { w, h, sq } canvas info (sq = 1:1 square mode).

const SANS = '"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif';
const SERIF = '"Songti SC","STSong","SimSun",serif';
const KAI = '"Kaiti SC","STKaiti","Kaiti TC",serif';
const MONO = '"SF Mono",Menlo,Consolas,"Courier New",monospace';

const BASE = `*{box-sizing:border-box;margin:0;padding:0}html,body{margin:0;padding:0}body{font-family:${SANS};-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}.canvas{position:relative;overflow:hidden}.serif{font-family:${SERIF}}.kai{font-family:${KAI}}.mono{font-family:${MONO}}.hl{color:var(--hl,var(--accent,inherit))}`;

function esc(v) {
  return String(v == null ? '' : v).replace(/[&<>"']/g, (ch) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]
  ));
}

// Escape text, then wrap the first occurrence of `highlight` in a .hl span.
function hl(text, highlight) {
  const t = esc(text);
  if (!highlight) return t;
  const h = esc(highlight);
  const i = t.indexOf(h);
  if (i < 0) return t;
  return `${t.slice(0, i)}<span class="hl">${h}</span>${t.slice(i + h.length)}`;
}

function doc(o, css, inner) {
  return `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>${BASE}.canvas{width:${o.w}px;height:${o.h}px}${css}</style></head><body><div class="canvas">${inner}</div></body></html>`;
}

function firstNumber(text) {
  const m = String(text || '').match(/\d[\d,.]*\s*%?/);
  return m ? m[0].replace(/\s+/g, '') : '';
}

function normalize(raw) {
  const c = raw || {};
  const s = (v) => (v == null ? '' : String(v).trim());
  const title = s(c.title) || '公众号文章标题';
  const highlight = s(c.highlight);
  const subtitle = s(c.subtitle);
  const statValue = s(c.statValue) || highlight || firstNumber(title + ' ' + subtitle) || '01';
  let bars = c.bars;
  if (typeof bars === 'string') bars = bars.split(/[,\s]+/).map(Number).filter((n) => Number.isFinite(n));
  if (!Array.isArray(bars) || !bars.length) {
    const nums = (s(c.note) + ' ' + statValue).match(/\d[\d,.]*/g) || [];
    const parsed = nums.map((x) => Number(x.replace(/,/g, ''))).filter((n) => Number.isFinite(n) && n > 0);
    bars = parsed.length >= 3 ? parsed.slice(0, 6) : [809, 1784, 4203, 5648, 10926];
  }
  return {
    eyebrow: s(c.eyebrow) || 'AI 工程观察',
    meta: s(c.meta) || '',
    title,
    highlight,
    subtitle,
    statLabel: s(c.statLabel) || '关键数字',
    statValue,
    note: s(c.note) || '',
    footer: s(c.footer) || '',
    bars,
  };
}

// Split note / footer into short chunks for data cards and lists.
function chunks(text) {
  return String(text || '')
    .split(/\s*[·•|｜]\s*/)
    .map((x) => x.trim())
    .filter(Boolean);
}

// Bar heights as percentages of the tallest bar (minimum 12% so small bars stay visible).
function barHeights(c) {
  const nums = c.bars.map((n) => Math.abs(Number(n))).filter(Number.isFinite);
  const max = Math.max(...nums, 1);
  return nums.map((n) => Math.max(12, Math.round((n / max) * 100)));
}

module.exports = { SANS, SERIF, KAI, MONO, esc, hl, doc, normalize, chunks, barHeights };
