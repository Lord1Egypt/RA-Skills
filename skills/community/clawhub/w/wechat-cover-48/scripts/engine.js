// Loads the 8 style category modules and renders cover HTML for a chosen style.
const path = require('path');
const fs = require('fs');
const kit = require('./kit');

const dir = path.join(__dirname, 'styles');
const files = fs.readdirSync(dir).filter((f) => f.endsWith('.js')).sort();
const categories = files.map((f) => require(path.join(dir, f)));
const styles = categories.flatMap((cat) =>
  cat.styles.map((s) => ({ ...s, category: cat.category }))
);

function getStyle(key) {
  if (key == null || key === '') return styles[0];
  const k = String(key).trim();
  const norm = k.padStart(2, '0');
  let st = styles.find((s) => s.id === norm);
  if (!st) st = styles.find((s) => s.name === k || (k.length > 1 && s.name.includes(k)));
  if (!st) {
    const n = Number(k);
    if (Number.isInteger(n) && n >= 1 && n <= styles.length) st = styles[n - 1];
  }
  if (!st) {
    throw new Error(`未找到风格 "${key}"。可用 01–${String(styles.length).padStart(2, '0')} 或风格名，例如 --style 19`);
  }
  return st;
}

function renderCoverHTML(styleOrKey, content, opts = {}) {
  const style = typeof styleOrKey === 'object' && styleOrKey.render ? styleOrKey : getStyle(styleOrKey);
  const format = String(opts.format) === '11' ? '11' : '235';
  const sq = format === '11';
  const o = sq ? { w: 600, h: 600, sq: true } : { w: 900, h: 383, sq: false };
  const c = kit.normalize(content);
  return { html: style.render(c, o), w: o.w, h: o.h, style };
}

module.exports = { styles, categories, getStyle, renderCoverHTML, normalize: kit.normalize };
