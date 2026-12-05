#!/usr/bin/env python3
"""把单代号图打包成一个可拖拽的 HTML：拖完导出坐标，再用 --layout-in 读回。

为什么不是"在软件里拖"：软件拖的是图形，改的是逻辑；我们这里只改**摆放**，
逻辑永远来自 preds。所以拖出来的坐标是纯展示参数，回灌后图变了、逻辑没变，
这才可追溯。真要改逻辑，改 plan.json 的 preds。

生成的 HTML 不联网、不存数据，双击就能开，关了不留痕。
"""

import json


def build_html(tasks, pos, cfg, BW, BH, svg_path):
    with open(svg_path, encoding="utf-8") as f:
        svg = f.read()
    # 内联到 HTML 里时必须去掉 XML 声明
    if svg.lstrip().startswith("<?xml"):
        svg = svg.split("?>", 1)[1]

    data = json.dumps({k: [round(v[0], 1), round(v[1], 1)] for k, v in pos.items()},
                      ensure_ascii=False)
    proj = (cfg.get("project") or "").replace("<", "&lt;").replace(">", "&gt;")

    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>单代号图 · 拖拽摆放</title>
<style>
  :root { color-scheme: light; }
  body { margin:0; background:#F2F4F7;
         font-family: "PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif; color:#222; }
  .bar { position:sticky; top:0; z-index:9; display:flex; gap:10px; align-items:center;
         padding:10px 14px; background:#fff; border-bottom:1px solid #DCE0E6; flex-wrap:wrap; }
  .bar b { font-size:13px; }
  .bar span { font-size:12px; color:#666; }
  button { font:inherit; font-size:12px; padding:6px 12px; border-radius:6px;
           border:1px solid #C6CDD8; background:#fff; cursor:pointer; }
  button:hover { background:#F0F4FA; }
  button.primary { background:#1F4E79; color:#fff; border-color:#1F4E79; }
  button.primary:hover { background:#17405F; }
  #stage { padding:16px; overflow:auto; }
  #stage svg { background:#fff; box-shadow:0 1px 6px rgba(0,0,0,.08); border-radius:4px; }
  .nd { cursor:grab; }
  .nd.drag { cursor:grabbing; filter:drop-shadow(0 3px 8px rgba(0,0,0,.22)); }
  .nd.sel rect { stroke:#D9480F !important; stroke-width:2.2 !important; }
  textarea { width:100%; height:120px; font-family:ui-monospace,Menlo,monospace; font-size:11px;
             border:1px solid #C6CDD8; border-radius:6px; padding:8px; box-sizing:border-box; }
  #out { display:none; padding:0 16px 20px; }
  #out.show { display:block; }
</style></head>
<body>
<div class="bar">
  <b>__PROJ__ 单代号网络图 · 拖拽摆放</b>
  <span>拖动框调整位置（8px 吸附，按住 Shift 不吸附）｜双击框取消选中</span>
  <button class="primary" id="exp">导出坐标</button>
  <button id="reset">还原</button>
  <button id="fit">缩放看图</button>
</div>
<div id="stage">__SVG__</div>
<div id="out">
  <p style="font-size:12px;color:#555;margin:8px 0">
    把下面内容存成 layout.json，然后跑：<code>aon_diagram.py 配置.json --layout-in layout.json -o 单代号图.svg</code>
  </p>
  <textarea id="ta" spellcheck="false"></textarea>
</div>
<script>
const ORIG = __DATA__;
const BW = __BW__, BH = __BH__;
const svg = document.querySelector('#stage svg');
const nodes = {};      // id -> {g, x, y}
const rels = [];

// 收集节点
svg.querySelectorAll('g.nd').forEach(g => {
  const id = g.getAttribute('data-id');
  const m = /translate\\(([-\\d.]+)[ ,]+([-\\d.]+)\\)/.exec(g.getAttribute('transform') || '');
  const x = m ? parseFloat(m[1]) : 0, y = m ? parseFloat(m[2]) : 0;
  nodes[id] = {g, x, y};
  g.addEventListener('pointerdown', onDown);
  g.addEventListener('dblclick', () => g.classList.remove('sel'));
});
// 收集关系线（path 带 data-a/data-b，箭头那条是同组）
svg.querySelectorAll('path.rel').forEach(p => rels.push(p));

function hubPos(key) {
  // S/E 虚拟节点的位置：图里只有 circle+text，没有 g，所以从 circle 上找
  const c = svg.querySelector('circle[data-hub="' + key + '"]');
  return c ? {x: parseFloat(c.getAttribute('cx')), y: parseFloat(c.getAttribute('cy'))} : null;
}

function relPath(a, A, b, B) {
  // 起点在源框右中，终点在目标框左中；S 从圆心右侧出，E 圆心左侧进
  const x1 = (a === 'S' && A.hub) ? A.x + 12 : A.x + BW;
  const y1 = (a === 'S' && A.hub) ? A.y : A.y + BH / 2;
  const x2 = (b === 'E' && B.hub) ? B.x - 12 : B.x;
  const y2 = (b === 'E' && B.hub) ? B.y : B.y + BH / 2;
  const head = 4.4;
  const xm = x1 + Math.max((x2 - x1) / 2, 12);
  return {body: `M${x1.toFixed(1)} ${y1.toFixed(1)} H${xm.toFixed(1)} V${y2.toFixed(1)} H${(x2 - head).toFixed(1)}`,
          head: `M${x2.toFixed(1)} ${y2.toFixed(1)} L${(x2 - head).toFixed(1)} ${(y2 - 3.2).toFixed(1)} L${(x2 - head).toFixed(1)} ${(y2 + 3.2).toFixed(1)} Z`};
}

function redraw() {
  const S = hubPos('S'), E = hubPos('E');
  const box = id => nodes[id] ? {x: nodes[id].x, y: nodes[id].y} : null;
  for (const p of rels) {
    const a = p.getAttribute('data-a'), b = p.getAttribute('data-b');
    const A = (a === 'S') ? (S ? {x: S.x, y: S.y, hub: true} : null) : box(a);
    const B = (b === 'E') ? (E ? {x: E.x, y: E.y, hub: true} : null) : box(b);
    if (!A || !B) continue;
    const r = relPath(a, A, b, B);
    p.setAttribute('d', p.hasAttribute('data-head') ? r.head : r.body);
  }
}

let drag = null;
function onDown(e) {
  if (e.button !== 0) return;
  const g = e.currentTarget, id = g.getAttribute('data-id');
  const n = nodes[id];
  drag = {g, id, sx: e.clientX, sy: e.clientY, ox: n.x, oy: n.y, moved: false};
  g.classList.add('drag');
  g.setPointerCapture(e.pointerId);
  g.addEventListener('pointermove', onMove);
  g.addEventListener('pointerup', onUp);
  e.preventDefault();
}
function onMove(e) {
  if (!drag) return;
  const sc = scaleFactor();
  let nx = drag.ox + (e.clientX - drag.sx) / sc;
  let ny = drag.oy + (e.clientY - drag.sy) / sc;
  if (!e.shiftKey) { nx = Math.round(nx / 8) * 8; ny = Math.round(ny / 8) * 8; }
  nx = Math.max(0, nx); ny = Math.max(0, ny);
  const n = nodes[drag.id];
  n.x = nx; n.y = ny;
  drag.g.setAttribute('transform', `translate(${nx},${ny})`);
  drag.moved = true;
  redraw();
}
function onUp(e) {
  if (!drag) return;
  drag.g.classList.remove('drag');
  if (!drag.moved) { drag.g.classList.toggle('sel'); }
  drag.g.releasePointerCapture(e.pointerId);
  drag.g.removeEventListener('pointermove', onMove);
  drag.g.removeEventListener('pointerup', onUp);
  drag = null;
}
function scaleFactor() {
  // SVG 用 viewBox 等比缩放，鼠标像素要换算回 SVG 坐标
  const r = svg.getBoundingClientRect();
  const vb = svg.viewBox.baseVal;
  return vb && vb.width ? r.width / vb.width : 1;
}
function exportPos() {
  const out = {};
  for (const id in nodes) out[id] = [Math.round(nodes[id].x * 10) / 10, Math.round(nodes[id].y * 10) / 10];
  const payload = {bw: BW, bh: BH, pos: out,
    _说明: "改各框左上角坐标后，用 --layout-in 本文件重画；x 越小越靠左"};
  const txt = JSON.stringify(payload, null, 1);
  document.querySelector('#ta').value = txt;
  document.querySelector('#out').classList.add('show');
  navigator.clipboard && navigator.clipboard.writeText(txt).catch(() => {});
  document.querySelector('#ta').select();
}
document.querySelector('#exp').onclick = exportPos;
document.querySelector('#reset').onclick = () => {
  for (const id in nodes) {
    nodes[id].x = ORIG[id][0]; nodes[id].y = ORIG[id][1];
    nodes[id].g.setAttribute('transform', `translate(${nodes[id].x},${nodes[id].y})`);
  }
  redraw();
  document.querySelector('#out').classList.remove('show');
};
document.querySelector('#fit').onclick = () => {
  // 缩放到窗口宽度，看清全图（不影响导出的坐标）
  const vb = svg.viewBox.baseVal;
  svg.style.width = Math.min(vb.width, window.innerWidth - 48) + 'px';
  svg.style.height = 'auto';
  setTimeout(redraw, 30);
};
setTimeout(() => document.querySelector('#fit').click(), 60);
</script>
</body></html>""".replace("__SVG__", svg).replace("__DATA__", data) \
      .replace("__BW__", str(int(BW))).replace("__BH__", str(int(BH))).replace("__PROJ__", proj)
