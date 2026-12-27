#!/usr/bin/env node
// 用法: node scripts/psd-dump.js <file.psd> [outDir]
// 产出: <outDir>/composite.png + <outDir>/tree.txt (全部图层与样式)
const fs = require('fs');
const path = require('path');
const agpsd = require('ag-psd');
const { createCanvas, ImageData } = require('@napi-rs/canvas');

// 关键：必须注入 canvas 工厂，否则 readPsd 抛 Canvas not initialized
agpsd.initializeCanvas((w, h) => createCanvas(w, h), (w, h) => new ImageData(w, h));

const psdPath = process.argv[2];
const outDir = process.argv[3] || './psd-out';
if (!psdPath) { console.error('用法: node psd-dump.js <file.psd> [outDir]'); process.exit(1); }
fs.mkdirSync(outDir, { recursive: true });

// skipThumbnail:false 才会带出 psd.canvas（合成图）
const psd = agpsd.readPsd(fs.readFileSync(psdPath), { skipThumbnail: false });
console.log('画布:', psd.width, 'x', psd.height);

if (psd.canvas) {
  fs.writeFileSync(path.join(outDir, 'composite.png'), psd.canvas.toBuffer('image/png'));
  console.log('composite.png 已写出');
} else {
  console.warn('⚠️ PSD 未带合成图（psd.canvas 为空），需自行逐层合成');
}

const hex = c => '#' + ['r', 'g', 'b'].map(k => ('0' + Math.round(c[k]).toString(16)).slice(-2)).join('');
const enabledStroke = l => {
  const s = ((l.effects || {}).stroke || []).find(x => x.enabled);
  if (!s) return null;
  return { size: s.size && s.size.value, color: s.color ? hex(s.color) : null, opacity: s.opacity };
};

const lines = [];
function walk(list, prefix) {
  for (const l of list || []) {
    const p = prefix.concat(l.name).join(' > ');
    // 注意：ag-psd 图层坐标已是绝对坐标，无需累加父级偏移
    const parts = [];
    parts.push(`${p}`);
    parts.push(`[${l.left},${l.top},${l.right},${l.bottom}]`);
    parts.push(`${l.right - l.left}x${l.bottom - l.top}`);
    if (l.opacity !== undefined && l.opacity !== 1) parts.push('op=' + l.opacity.toFixed(3));
    if (l.hidden === true) parts.push('HIDDEN');
    if (l.blendMode && l.blendMode !== 'normal' && l.blendMode !== 'pass through') parts.push('blend=' + l.blendMode);
    if (l.text) {
      const t = String(l.text.text).replace(/\n/g, '\\n');
      const st = l.text.style || {};
      parts.push(`TEXT="${t}"`);
      if (st.font) parts.push('font=' + st.font.name);
      if (st.fontSize) parts.push('size=' + st.fontSize);
      if (st.fillColor) parts.push('fill=' + hex(st.fillColor));
      // 同一段文字内不同颜色的字符段（品质色等）
      const runs = (l.text.styleRuns || [])
        .filter(r => r.style && r.style.fillColor)
        .map(r => `${r.length}c:${hex(r.style.fillColor)}`);
      if (runs.length) parts.push('runs=[' + runs.join(' ') + ']');
    }
    if (l.vectorFill && l.vectorFill.color) parts.push('vfill=' + hex(l.vectorFill.color));
    const st = enabledStroke(l);
    if (st) parts.push(`stroke=${st.size}px/${st.color}@${st.opacity}`);
    lines.push(parts.join(' | '));
    if (l.children) walk(l.children, prefix.concat(l.name));
  }
}
walk(psd.children, []);

const out = path.join(outDir, 'tree.txt');
fs.writeFileSync(out, lines.join('\n') + '\n');
console.log('tree.txt 已写出，图层条数:', lines.length);
