#!/usr/bin/env node
// 用法: node scripts/annot-render.js <labels.json> [out.png]
// 读 labels.json -> 合成底图 + 红色标注 + 45° 引出线，并打印 overflow 自检
const fs = require('fs');
const path = require('path');
const { createCanvas, loadImage, GlobalFonts } = require('@napi-rs/canvas');

const cfgPath = process.argv[2];
if (!cfgPath) { console.error('用法: node annot-render.js <labels.json> [out.png]'); process.exit(1); }
const cfg = JSON.parse(fs.readFileSync(cfgPath, 'utf8'));
const outPath = process.argv[3] || cfg.output || 'annot.png';

// ---- 中文字体兜底（容器内常无系统字体）----
const fontDirs = cfg.fontDirs || ['node_modules/noto-sans-sc/noto_sans_sc_regular'];
let registered = 0;
for (const d of fontDirs) {
  if (!fs.existsSync(d)) continue;
  for (const f of fs.readdirSync(d)) {
    if (!/\.(woff2?|ttf|otf|ttc)$/.test(f)) continue;
    try { if (GlobalFonts.registerFromPath(path.join(d, f))) registered++; } catch (e) { /* ignore */ }
  }
}
if (!registered) console.warn('⚠️ 未注册到任何字体，中文会变豆腐块。先 npm i noto-sans-sc');
const FONT = cfg.fontFamily || '"Noto Sans SC Thin"';

const SX = cfg.offsetX || 0;                 // PSD 截图在画布中的横向偏移
const [W, H] = cfg.size || [1440, 1624];
const RED = cfg.color || '#ff0000';
const FS = cfg.fontSize || 18;
const LH = cfg.lineHeight || 27;
const SW = cfg.swatchSize || 11;
const ANCHOR_L = cfg.anchorL !== undefined ? cfg.anchorL : SX - 12;
const ANCHOR_R = cfg.anchorR !== undefined ? cfg.anchorR : SX + (cfg.screenWidth || 750) + 18;

const LABELS = (cfg.labels || []).map(a => ({ ...a, target: [a.target[0] + SX, a.target[1]] }));

// ---- 纵向排版：贴着自己的目标 y，冲突时顺次下推 ----
function layout() {
  const rows = LABELS.map(a => ({ a, ty: a.target[1] }));
  const place = list => {
    let cursor = 24;
    for (const r of list.sort((p, q) => p.ty - q.ty)) {
      const h = r.a.lines.length * LH;
      let y = Math.max(cursor, r.ty - FS / 2);
      if (y + h > H - 20) y = H - 20 - h;
      r.a.y = y;
      cursor = y + h + 14;
    }
  };
  place(rows.filter(r => r.a.side === 'L'));
  place(rows.filter(r => r.a.side === 'R'));
}
layout();

// ---- 引出线：水平出线 + 45° 折线指向目标 ----
function leader(g, side, anchorX, ay, tx, ty) {
  const ad = Math.abs(ty - ay);
  g.beginPath();
  if (side === 'R') {
    const knee = tx + ad;
    g.moveTo(anchorX, ay);
    if (knee < anchorX) { g.lineTo(knee, ay); g.lineTo(tx, ty); } else { g.lineTo(tx, ty); }
  } else {
    const knee = tx - ad;
    g.moveTo(anchorX, ay);
    if (knee > anchorX) { g.lineTo(knee, ay); g.lineTo(tx, ty); } else { g.lineTo(tx, ty); }
  }
  g.stroke();
}

(async () => {
  const c = createCanvas(W, H);
  const g = c.getContext('2d');
  g.fillStyle = cfg.background || '#212226';
  g.fillRect(0, 0, W, H);

  if (cfg.composite) {
    const comp = await loadImage(cfg.composite);
    g.drawImage(comp, SX, 0, comp.width, comp.height);
  } else {
    console.warn('⚠️ 未配置 composite，只有底板没有界面截图');
  }

  g.textBaseline = 'top';
  let overflow = 0;

  for (const a of LABELS) {
    const anchorX = a.side === 'L' ? ANCHOR_L : ANCHOR_R;
    const [tx, ty] = a.target;
    const ay = a.y + FS / 2;

    g.strokeStyle = RED;
    g.lineWidth = 1;
    leader(g, a.side, anchorX, ay, tx, ty);
    g.strokeRect(tx - 4, ty - 4, 8, 8);   // 目标点定位小方框

    g.font = `${FS}px ${FONT}`;
    a.lines.forEach((ln, i) => {
      const y = a.y + i * LH;
      if (ln.swatch) {
        const lbl = ln.t, note = ln.note || '';
        const wLbl = g.measureText(lbl).width;
        const wNote = note ? g.measureText('  ' + note).width : 0;
        const total = SW + 5 + wLbl + wNote;
        const x = a.side === 'R' ? ANCHOR_R : ANCHOR_L - total;
        if (x < 4) { overflow++; console.log('左侧溢出:', lbl, note); }
        g.fillStyle = ln.swatch;
        g.fillRect(x, y + 5, SW, SW);
        g.strokeStyle = 'rgba(255,255,255,.6)';
        g.lineWidth = 1;
        g.strokeRect(x + .5, y + 5.5, SW - 1, SW - 1);
        g.fillStyle = RED;
        g.font = `${FS}px ${FONT}`;
        g.fillText(lbl, x + SW + 5, y);
        if (note) g.fillText('  ' + note, x + SW + 5 + wLbl, y);
      } else {
        const w = g.measureText(ln.t).width;
        const x = a.side === 'R' ? ANCHOR_R : ANCHOR_L - w;
        if (x < 4) { overflow++; console.log('左侧溢出:', ln.t); }
        if (x + w > W - 4) { overflow++; console.log('右侧溢出:', ln.t); }
        g.fillStyle = RED;
        g.fillText(ln.t, x, y);
      }
    });
  }

  fs.writeFileSync(outPath, c.toBuffer('image/png'));
  console.log('已输出', outPath, `${W}x${H}`, 'overflow=' + overflow);
  if (overflow) process.exitCode = 2;   // 有溢出 = 需调整画布宽度或换行
})();
