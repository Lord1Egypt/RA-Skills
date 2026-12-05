#!/usr/bin/env node
// 用最小 DOM stub 真跑 aon_edit 产出的拖拽页 JS：位移计算、8px 吸附、Shift 自由拖、
// 连线重算、导出坐标、重置回位。
//
// 这不是浏览器：只 stub 了 JS 实际用到的 API，验证的是逻辑不是渲染。
// 真浏览器里的观感（字体、缩放手感）仍需人工看一次。
//
// 用法：node test_drag_html.js 单代号-可拖拽.html
const fs = require('fs');
const target = process.argv[2];
if (!target) { console.error('用法：node test_drag_html.js 单代号-可拖拽.html'); process.exit(2); }
const html = fs.readFileSync(target, 'utf8');
const js = html.match(/<script[^>]*>([\s\S]*?)<\/script>/)[1];

// ---------- 从 HTML 里抠出真实节点和连线 ----------
const gs = [...html.matchAll(/<g class="nd[^"]*"[^>]*data-id="([^"]+)"[^>]*transform="translate\(([-\d.]+)[ ,]+([-\d.]+)\)"/g)];
const paths = [...html.matchAll(/<path class="rel[^"]*"[^>]*data-a="([^"]*)"[^>]*data-b="([^"]*)"/g)];

class El {
  constructor(tag, attrs = {}) {
    this.tag = tag; this.attrs = { ...attrs }; this.style = {}; this._cls = new Set();
    this._lis = {}; this.captured = null;
    this.classList = {
      add: c => this._cls.add(c), remove: c => this._cls.delete(c),
      toggle: c => this._cls.has(c) ? this._cls.delete(c) : this._cls.add(c),
      contains: c => this._cls.has(c),
    };
  }
  getAttribute(k) { return this.attrs[k] ?? null; }
  hasAttribute(k) { return k in this.attrs; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  addEventListener(t, f) { (this._lis[t] = this._lis[t] || []).push(f); }
  removeEventListener(t, f) { this._lis[t] = (this._lis[t] || []).filter(x => x !== f); }
  fire(t, ev) { (this._lis[t] || []).slice().forEach(f => f(ev)); }
  setPointerCapture(id) { this.captured = id; }
  releasePointerCapture() { this.captured = null; }
  getBoundingClientRect() { return { width: 1200, height: 800 }; }
  select() { this.selected = true; }
  click() { if (this.onclick) this.onclick(); }
}

const nodeEls = gs.map(([, id, x, y]) => new El('g', { 'data-id': id, transform: `translate(${x},${y})`, class: 'nd' }));
const relEls = paths.map(([, a, b]) => new El('path', { 'data-a': a, 'data-b': b, d: '' }));

const svg = new El('svg', {});
svg.viewBox = { baseVal: { width: 3702, height: 672 } };
svg.querySelectorAll = sel => sel === 'g.nd' ? nodeEls : sel === 'path.rel' ? relEls : [];
svg.querySelector = sel => {
  const m = /circle\[data-hub="(\w+)"\]/.exec(sel);
  if (m) return new El('circle', { 'data-hub': m[1], cx: m[1] === 'S' ? '40' : '3600', cy: '313' });
  return null;
};

const ta = new El('#ta'), out = new El('#out'), exp = new El('#exp'), reset = new El('#reset'), fit = new El('#fit');
const byId = { '#stage svg': svg, '#ta': ta, '#out': out, '#exp': exp, '#reset': reset, '#fit': fit };

global.document = { querySelector: s => byId[s] || null };
global.window = { innerWidth: 1440 };
global.navigator = { clipboard: { writeText: () => Promise.resolve() } };
global.setTimeout = (f) => f();          // #fit 的延时直接执行

eval(js);

// ---------- 断言 ----------
let pass = 0, fail = 0;
const t = (name, cond, detail = '') => {
  if (cond) { pass++; console.log('  ✓', name, detail); }
  else { fail++; console.log('  ✗', name, detail); }
};

console.log('拖拽页 JS 实跑（最小 DOM stub）');
console.log('  解析到节点', nodeEls.length, '个，连线', relEls.length, '条');

const g0 = nodeEls[0];
const before = g0.getAttribute('transform');
const bm = /translate\(([-\d.]+)[ ,]+([-\d.]+)\)/.exec(before) || [0, '0', '0'];
const ox = parseFloat(bm[1]), oy = parseFloat(bm[2]);

// 1) 普通拖拽：dx=+21, dy=+13 → 吸附到 8 的倍数
const evDown = { button: 0, clientX: 100, clientY: 100, pointerId: 7, currentTarget: g0, preventDefault() {} };
// 初始 D01 在 (44,282)，viewBox 宽 3702，client 宽 1200 → sc≈0.324
g0.fire('pointerdown', evDown);
const sc = 1200 / 3702;
g0.fire('pointermove', { clientX: 100 + 21 * sc, clientY: 100 + 13 * sc, shiftKey: false, pointerId: 7 });
const m1 = /translate\(([-\d.]+),([-\d.]+)\)/.exec(g0.getAttribute('transform'));
const nx1 = parseFloat(m1[1]), ny1 = parseFloat(m1[2]);
t('拖拽后坐标生效', g0.getAttribute('transform') !== before, `${before} → ${g0.getAttribute('transform')}`);
t('未按 Shift 吸附到 8px 网格', nx1 % 8 === 0 && ny1 % 8 === 0, `x=${nx1} y=${ny1}`);
const ex = Math.round((ox + 21) / 8) * 8, ey = Math.round((oy + 13) / 8) * 8;
t('位移量正确（+21,+13 后取整 8px）', Math.abs(nx1 - ex) < 1e-6 && Math.abs(ny1 - ey) < 1e-6, `期望 (${ex},${ey}) 实得 (${nx1},${ny1})`);
g0.fire('pointerup', { pointerId: 7 });
t('松手后释放指针捕获', g0.captured === null);

// 2) 按 Shift 自由拖：不吸附
const evDown2 = { button: 0, clientX: 200, clientY: 200, pointerId: 8, currentTarget: g0, preventDefault() {} };
g0.fire('pointerdown', evDown2);
g0.fire('pointermove', { clientX: 200 + 5 * sc, clientY: 200 + 3 * sc, shiftKey: true, pointerId: 8 });
const m2 = /translate\(([-\d.]+),([-\d.]+)\)/.exec(g0.getAttribute('transform'));
const nx2 = parseFloat(m2[1]), ny2 = parseFloat(m2[2]);
t('Shift 自由拖不吸附', nx2 % 8 !== 0 || ny2 % 8 !== 0, `x=${nx2} y=${ny2}`);
g0.fire('pointerup', { pointerId: 8 });

// 3) 连线随节点重算
const rel = relEls[0];
t('连线 d 属性被重算', !!rel && rel.getAttribute('d').startsWith('M'), rel ? rel.getAttribute('d').slice(0, 32) : '没有连线');

// 4) 导出坐标
exp.click();
let payload = null;
try { payload = JSON.parse(ta.value); } catch (e) { }
t('导出 JSON 可解析', !!payload, payload ? `节点 ${Object.keys(payload.pos).length} 个` : '解析失败');
const firstId = g0.getAttribute('data-id');
t('导出坐标 = 当前拖后位置', payload && Math.abs(payload.pos[firstId][0] - Math.round(nx2)) < 1e-6, payload ? `${firstId}=${payload.pos[firstId]}` : '');
t('导出面板显示', out.classList.contains('show'));

// 5) 重置回原位
reset.click();
const afterReset = /translate\(([-\d.]+),([-\d.]+)\)/.exec(g0.getAttribute('transform'));
t('重置回原始坐标', Math.abs(parseFloat(afterReset[1]) - ox) < 1e-6 && Math.abs(parseFloat(afterReset[2]) - oy) < 1e-6, g0.getAttribute('transform'));

console.log(`\n通过 ${pass} ｜ 失败 ${fail}`);
process.exit(fail ? 1 : 0);
