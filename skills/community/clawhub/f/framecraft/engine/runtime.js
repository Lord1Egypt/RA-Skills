/* framecraft runtime: injected into every composition before its own scripts.
 * It replaces the page's clocks with a virtual one, so the renderer can ask for any
 * moment ("show me t = 3.2 s") and get the same picture every time.
 * Public API lives on window.fc. Internal hooks used by the renderer start with fc.__ */
(function () {
  'use strict';
  if (window.fc && window.fc.__runtime) return;

  // ---------------------------------------------------------------- virtual clock
  const realSetTimeout = window.setTimeout.bind(window);
  const BASE_EPOCH = Date.UTC(2026, 0, 1, 9, 0, 0);
  let nowMs = 0;
  let timerSeq = 1;
  const timers = new Map(); // id -> { at, fn, args, every }
  let rafSeq = 1;
  let rafQueue = new Map();

  const RealDate = Date;
  function VDate(...a) {
    if (!(this instanceof VDate)) return new RealDate(BASE_EPOCH + nowMs).toString();
    return a.length ? new RealDate(...a) : new RealDate(BASE_EPOCH + nowMs);
  }
  VDate.prototype = RealDate.prototype;
  VDate.now = () => BASE_EPOCH + Math.floor(nowMs);
  VDate.UTC = RealDate.UTC;
  VDate.parse = RealDate.parse;
  window.Date = VDate;

  try {
    Object.defineProperty(window.performance, 'now', { value: () => nowMs, configurable: true });
  } catch (e) { /* ignore */ }

  window.setTimeout = function (fn, ms, ...args) {
    const id = timerSeq++;
    timers.set(id, { at: nowMs + Math.max(0, Number(ms) || 0), fn, args, every: 0 });
    return id;
  };
  window.setInterval = function (fn, ms, ...args) {
    const id = timerSeq++;
    const every = Math.max(1, Number(ms) || 0);
    timers.set(id, { at: nowMs + every, fn, args, every });
    return id;
  };
  window.clearTimeout = window.clearInterval = (id) => { timers.delete(id); };
  window.requestAnimationFrame = (fn) => { const id = rafSeq++; rafQueue.set(id, fn); return id; };
  window.cancelAnimationFrame = (id) => { rafQueue.delete(id); };

  function runTimersUntil(targetMs) {
    for (let guard = 0; guard < 100000; guard++) {
      let nextId = null, next = null;
      for (const [id, t] of timers) if (t.at <= targetMs && (!next || t.at < next.at)) { next = t; nextId = id; }
      if (!next) break;
      nowMs = Math.max(nowMs, next.at);
      if (next.every) next.at += next.every; else timers.delete(nextId);
      try { typeof next.fn === 'function' ? next.fn(...next.args) : (0, eval)(String(next.fn)); }
      catch (e) { console.error('[framecraft] timer error:', e); }
    }
    nowMs = Math.max(nowMs, targetMs);
  }
  function runRaf() {
    const q = rafQueue; rafQueue = new Map();
    for (const fn of q.values()) { try { fn(nowMs); } catch (e) { console.error('[framecraft] requestAnimationFrame error:', e); } }
  }

  // ---------------------------------------------------------------- seeded random + noise
  function mulberry(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  // The runtime runs before the page exists, so anything that reads <html> waits until first use.
  let seedCache = null;
  const getSeed = () => {
    if (seedCache == null) { const r = document.documentElement; seedCache = (r && Number(r.getAttribute('data-seed'))) || 7; }
    return seedCache;
  };
  let pageRandom = null;
  Math.random = function () { if (!pageRandom) pageRandom = mulberry(getSeed()); return pageRandom(); };
  function noise1(x) {
    const seed = getSeed(); // smooth value noise in [-1, 1]
    const i = Math.floor(x), f = x - i;
    const h = (n) => { const s = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453; return (s - Math.floor(s)) * 2 - 1; };
    const u = f * f * (3 - 2 * f);
    return h(i) * (1 - u) + h(i + 1) * u;
  }

  // ---------------------------------------------------------------- settings + time parsing
  function settings() {
    const rootEl = document.documentElement;
    const g = (n, d) => { const v = rootEl.getAttribute('data-' + n); return v == null || v === '' ? d : v; };
    return {
      width: Number(g('width', 1920)),
      height: Number(g('height', 1080)),
      fps: Number(g('fps', 30)),
      durationAttr: g('duration', null),
      background: g('background', null),
    };
  }
  function parseTime(v, fallback) {
    if (v == null || v === '') return fallback;
    if (typeof v === 'number') return v;
    const s = String(v).trim();
    let m;
    if ((m = s.match(/^(\d+):(\d+(?:\.\d+)?)$/))) return Number(m[1]) * 60 + Number(m[2]);
    if ((m = s.match(/^(-?\d*\.?\d+)\s*ms$/))) return Number(m[1]) / 1000;
    if ((m = s.match(/^(-?\d*\.?\d+)\s*f$/))) return Number(m[1]) / settings().fps;
    if ((m = s.match(/^(-?\d*\.?\d+)\s*s?$/))) return Number(m[1]);
    return fallback;
  }

  // ---------------------------------------------------------------- easing
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const pows = { quad: 2, cubic: 3, quart: 4, quint: 5 };
  function makeEase(name) {
    if (typeof name === 'function') return name;
    if (!name) return null;
    const s = String(name).trim();
    let m = s.match(/^cubic-bezier\(([^)]+)\)$/);
    if (m) { const [a, b, c, d] = m[1].split(',').map(Number); return bezier(a, b, c, d); }
    m = s.match(/^(in|out|inOut)([A-Z][a-z]+)(?:\(([\d.]+)\))?$/);
    if (s === 'linear') return (p) => p;
    if (s === 'spring' || s.startsWith('spring(')) {
      const k = Number((s.match(/\(([\d.]+)\)/) || [])[1]) || 1;
      return (p) => p >= 1 ? 1 : 1 - Math.exp(-6.5 * p) * Math.cos(p * Math.PI * 2.6 * k);
    }
    if (!m) { console.warn('[framecraft] unknown ease "' + s + '", using outCubic'); return makeEase('outCubic'); }
    const dir = m[1], kind = m[2].toLowerCase(), arg = m[3] ? Number(m[3]) : undefined;
    let fin;
    if (pows[kind]) { const k = pows[kind]; fin = (p) => Math.pow(p, k); }
    else if (kind === 'sine') fin = (p) => 1 - Math.cos((p * Math.PI) / 2);
    else if (kind === 'expo') fin = (p) => (p === 0 ? 0 : Math.pow(2, 10 * p - 10));
    else if (kind === 'circ') fin = (p) => 1 - Math.sqrt(1 - p * p);
    else if (kind === 'back') { const c = arg ?? 1.7; fin = (p) => (c + 1) * p * p * p - c * p * p; }
    else if (kind === 'elastic') { const c = (2 * Math.PI) / ((arg ?? 0.3) * 10); fin = (p) => (p === 0 || p === 1 ? p : -Math.pow(2, 10 * p - 10) * Math.sin((p * 10 - 10.75) * c)); }
    else if (kind === 'bounce') { const out = bounceOut; fin = (p) => 1 - out(1 - p); }
    else { console.warn('[framecraft] unknown ease "' + s + '", using outCubic'); return makeEase('outCubic'); }
    if (dir === 'in') return fin;
    if (dir === 'out') return (p) => 1 - fin(1 - p);
    return (p) => (p < 0.5 ? fin(2 * p) / 2 : 1 - fin(2 - 2 * p) / 2);
  }
  function bounceOut(p) {
    const n = 7.5625, d = 2.75;
    if (p < 1 / d) return n * p * p;
    if (p < 2 / d) return n * (p -= 1.5 / d) * p + 0.75;
    if (p < 2.5 / d) return n * (p -= 2.25 / d) * p + 0.9375;
    return n * (p -= 2.625 / d) * p + 0.984375;
  }
  function bezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sx = (t) => ((ax * t + bx) * t + cx) * t;
    const sy = (t) => ((ay * t + by) * t + cy) * t;
    return (x) => {
      let lo = 0, hi = 1, t = x;
      for (let i = 0; i < 30; i++) { const v = sx(t); if (Math.abs(v - x) < 1e-6) break; if (v < x) lo = t; else hi = t; t = (lo + hi) / 2; }
      return sy(t);
    };
  }

  // ---------------------------------------------------------------- base CSS
  function injectBaseCss() {
    if (document.getElementById('fc-base-css')) return;
    const st = settings();
    const css = document.createElement('style');
    css.id = 'fc-base-css';
    css.textContent =
      `html,body{margin:0;padding:0;width:${st.width}px;height:${st.height}px;overflow:hidden}` +
      `body{position:relative}` +
      `[data-fc-off]{display:none!important}` +
      `.scene{position:absolute;inset:0;overflow:hidden}` +
      `.fc-word,.fc-char{display:inline-block;white-space:pre}` +
      `.fc-caret{display:inline-block;width:.08em;margin-left:.04em;background:currentColor;height:1em;vertical-align:-.12em}`;
    (document.head || document.documentElement).prepend(css);
    if (st.background) document.documentElement.style.background = st.background;
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', injectBaseCss);
  else injectBaseCss();

  // ---------------------------------------------------------------- clips + scenes
  // Every element with data-start / data-dur / data-end is a clip: it exists only inside
  // its window. Times are relative to the nearest clip above it. A container with
  // data-scenes plays its children one after another.
  let layoutDone = false;
  const clipInfo = new WeakMap(); // el -> { start, end }
  let clipEls = [];
  let sceneGroups = []; // { scenes: [{ el, start, end, trans: {name, dur, ease} }] }

  function parseTransition(v) {
    if (!v) return null;
    const parts = String(v).trim().split(/\s+/);
    if (parts[0] === 'none' || parts[0] === 'cut') return null;
    return { name: parts[0], dur: parseTime(parts[1], 0.6), ease: parts[2] || 'inOutCubic' };
  }

  function ancestorClipStart(el) {
    let p = el.parentElement;
    while (p) { const ci = clipInfo.get(p); if (ci) return ci.start; p = p.parentElement; }
    return 0;
  }
  function ancestorClipEnd(el) {
    let p = el.parentElement;
    while (p) { const ci = clipInfo.get(p); if (ci) return ci.end; p = p.parentElement; }
    return Infinity;
  }

  function layout() {
    layoutDone = true;
    clipEls = [];
    sceneGroups = [];
    const all = Array.from(document.querySelectorAll('body *'));
    for (const el of all) {
      if (el.closest('[data-fc-skip]')) continue;
      const parent = el.parentElement;
      let start, end;
      if (parent && parent.hasAttribute('data-scenes')) continue; // handled with its group
      const hasClip = el.hasAttribute('data-start') || el.hasAttribute('data-dur') || el.hasAttribute('data-end');
      if (el.hasAttribute('data-scenes')) {
        const base = ancestorClipStart(el) + parseTime(el.getAttribute('data-start'), 0);
        const groupTrans = parseTransition(el.getAttribute('data-transition'));
        const kids = Array.from(el.children).filter((k) => k.tagName !== 'SCRIPT' && k.tagName !== 'TEMPLATE');
        let cursor = base;
        const group = { el, scenes: [] };
        kids.forEach((k, i) => {
          const dur = parseTime(k.getAttribute('data-dur'), NaN);
          const own = k.hasAttribute('data-transition') ? parseTransition(k.getAttribute('data-transition')) : groupTrans;
          const trans = i === 0 ? null : own;
          const s = i === 0 ? cursor : cursor - (trans ? trans.dur : 0);
          const d = isNaN(dur) ? 3 : dur;
          if (isNaN(dur)) console.warn('[framecraft] scene ' + (k.id ? '#' + k.id : i + 1) + ' has no data-dur, using 3 s');
          const e = s + d;
          clipInfo.set(k, { start: s, end: e });
          clipEls.push(k);
          group.scenes.push({ el: k, start: s, end: e, trans });
          cursor = e;
        });
        clipInfo.set(el, { start: base, end: cursor });
        clipEls.push(el);
        sceneGroups.push(group);
        continue;
      }
      if (!hasClip) continue;
      const pStart = ancestorClipStart(el), pEnd = ancestorClipEnd(el);
      start = pStart + parseTime(el.getAttribute('data-start'), 0);
      const dur = parseTime(el.getAttribute('data-dur'), NaN);
      const endRel = parseTime(el.getAttribute('data-end'), NaN);
      end = !isNaN(dur) ? start + dur : !isNaN(endRel) ? pStart + endRel : pEnd;
      clipInfo.set(el, { start, end });
      clipEls.push(el);
    }
    setupPresets();
  }

  function clipOf(el) { // nearest clip window that governs this element
    let p = el;
    while (p && p !== document.documentElement) { const ci = clipInfo.get(p); if (ci) return ci; p = p.parentElement; }
    return { start: 0, end: Infinity };
  }

  function totalDuration() {
    if (!layoutDone) layout();
    const st = settings();
    if (st.durationAttr != null) return parseTime(st.durationAttr, 5);
    // the video ends with its last clip; with no clips at all, with its last tween
    let max = 0;
    for (const el of clipEls) { const ci = clipInfo.get(el); if (isFinite(ci.end)) max = Math.max(max, ci.end); }
    if (max === 0) for (const tw of tweens) { const r = resolveTween(tw); if (r) max = Math.max(max, r.start + r.dur * (r.repeat + 1)); }
    return max > 0 ? max : 5;
  }

  // ---------------------------------------------------------------- property model
  const TRANSFORM = ['x', 'y', 'z', 'scale', 'scaleX', 'scaleY', 'rotate'];
  const EXTRA_TRANSFORM = ['rotateX', 'rotateY', 'skewX', 'skewY'];
  const FILTERS = { blur: 'px', brightness: '', saturate: '', grayscale: '', hue: 'deg' };
  const DEFAULTS = { x: 0, y: 0, z: 0, scale: 1, scaleX: 1, scaleY: 1, rotate: 0, rotateX: 0, rotateY: 0, skewX: 0, skewY: 0,
    blur: 0, brightness: 1, saturate: 1, grayscale: 0, hue: 0, wipe: 1, wipeLeft: 1, wipeUp: 1, wipeDown: 1, iris: 1, draw: 1 };
  const UNIT = { x: 'px', y: 'px', z: 'px', rotate: 'deg', rotateX: 'deg', rotateY: 'deg', skewX: 'deg', skewY: 'deg' };

  const isBase = (v) => v != null && typeof v === 'object' && !!v.__base;
  function parseValue(v) {
    if (isBase(v)) return null;
    if (typeof v === 'number') return { n: v, u: '' };
    if (typeof v !== 'string') return null;
    const c = parseColor(v);
    if (c) return { color: c };
    const m = v.trim().match(/^(-?\d*\.?\d+(?:e-?\d+)?)([a-z%]*)$/i);
    return m ? { n: Number(m[1]), u: m[2] } : { raw: v };
  }
  let colorProbe = null;
  function parseColor(s) {
    s = String(s).trim();
    let m = s.match(/^#([0-9a-f]{3,8})$/i);
    if (m) {
      let h = m[1];
      if (h.length <= 4) h = h.split('').map((c) => c + c).join('');
      const n = (i) => parseInt(h.slice(i, i + 2), 16);
      return [n(0), n(2), n(4), h.length === 8 ? n(6) / 255 : 1];
    }
    m = s.match(/^rgba?\(([^)]+)\)$/i);
    if (m) { const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p[3] == null ? 1 : p[3]]; }
    if (/^(hsla?|hwb|lab|lch|oklch|oklab|color)\(/i.test(s) || /^[a-z]+$/i.test(s) && !/^(auto|none|inherit|initial)$/i.test(s)) {
      if (!colorProbe) { colorProbe = document.createElement('i'); colorProbe.style.display = 'none'; (document.body || document.documentElement).appendChild(colorProbe); }
      colorProbe.style.color = ''; colorProbe.style.color = s;
      if (!colorProbe.style.color) return null;
      const out = getComputedStyle(colorProbe).color;
      const mm = out && out.match(/^rgba?\(([^)]+)\)$/i);
      if (mm) { const p = mm[1].split(/[\s,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p[3] == null ? 1 : p[3]]; }
    }
    return null;
  }
  function mix(a, b, p) {
    if (a && b && a.color && b.color) {
      const c = a.color.map((v, i) => v + (b.color[i] - v) * p);
      return `rgba(${Math.round(c[0])},${Math.round(c[1])},${Math.round(c[2])},${+c[3].toFixed(3)})`;
    }
    if (a && b && a.n != null && b.n != null) {
      const u = b.u || a.u;
      return { n: a.n + (b.n - a.n) * p, u };
    }
    return p < 1 ? (a && a.raw != null ? a.raw : b && b.raw) : (b && b.raw);
  }

  // per-element state: base values captured once, current values written each frame
  const elState = new Map(); // el -> { base: {}, cur: {}, touched: Set, text }
  function stateOf(el) {
    let s = elState.get(el);
    if (!s) { s = { base: {}, cur: {}, touched: new Set(), text: null }; elState.set(el, s); }
    return s;
  }
  function baseValue(el, prop) {
    const s = stateOf(el);
    if (prop in s.base) return s.base[prop];
    let v;
    if (prop in DEFAULTS) v = { n: DEFAULTS[prop], u: UNIT[prop] || '' };
    else if (prop === 'opacity') { const o = parseFloat(getComputedStyle(el).opacity); v = { n: isNaN(o) ? 1 : o, u: '' }; }
    else if (prop === 'count') v = { n: Number(String(el.textContent).replace(/[^\d.-]/g, '')) || 0, u: '' };
    else if (prop === 'text') v = { raw: el.textContent };
    else { const cs = getComputedStyle(el).getPropertyValue(cssName(prop)); v = parseValue(cs) || { raw: cs }; }
    s.base[prop] = v;
    return v;
  }
  const cssName = (p) => p.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());

  function writeState(el, s, opts) {
    const c = s.cur;
    const num = (p) => (c[p] != null ? (c[p].n != null ? c[p].n : DEFAULTS[p]) : DEFAULTS[p]);
    const unit = (p, d) => (c[p] && c[p].u) || d;
    const st = el.style;
    if (['x', 'y', 'z'].some((p) => s.touched.has(p))) {
      st.setProperty('translate', `${num('x')}${unit('x', 'px')} ${num('y')}${unit('y', 'px')}` + (s.touched.has('z') ? ` ${num('z')}${unit('z', 'px')}` : ''));
    }
    if (['scale', 'scaleX', 'scaleY'].some((p) => s.touched.has(p))) {
      const k = num('scale');
      st.setProperty('scale', `${+(k * num('scaleX')).toFixed(5)} ${+(k * num('scaleY')).toFixed(5)}`);
    }
    if (s.touched.has('rotate')) st.setProperty('rotate', `${num('rotate')}${unit('rotate', 'deg')}`);
    if (EXTRA_TRANSFORM.some((p) => s.touched.has(p))) {
      if (s.baseTransform == null) s.baseTransform = st.transform || '';
      st.transform = `${s.baseTransform} perspective(1200px) rotateX(${num('rotateX')}deg) rotateY(${num('rotateY')}deg) skew(${num('skewX')}deg, ${num('skewY')}deg)`.trim();
    }
    const fkeys = Object.keys(FILTERS).filter((p) => s.touched.has(p));
    if (fkeys.length) {
      if (s.baseFilter == null) s.baseFilter = st.filter || '';
      st.filter = (s.baseFilter + ' ' + fkeys.map((p) => `${p === 'hue' ? 'hue-rotate' : p}(${+num(p).toFixed(4)}${FILTERS[p]})`).join(' ')).trim();
    }
    const wipes = ['wipe', 'wipeLeft', 'wipeUp', 'wipeDown', 'iris'].filter((p) => s.touched.has(p));
    if (wipes.length) {
      const p = clamp(num(wipes[wipes.length - 1]), 0, 1), w = wipes[wipes.length - 1];
      const q = ((1 - p) * 100).toFixed(3) + '%';
      st.clipPath = w === 'wipe' ? `inset(0 ${q} 0 0)` : w === 'wipeLeft' ? `inset(0 0 0 ${q})` : w === 'wipeUp' ? `inset(${q} 0 0 0)` : w === 'wipeDown' ? `inset(0 0 ${q} 0)` : `circle(${(p * 75).toFixed(3)}% at 50% 50%)`;
    }
    if (s.touched.has('draw') && typeof el.getTotalLength === 'function') {
      const len = el.getTotalLength();
      st.strokeDasharray = `${len} ${len}`;
      st.strokeDashoffset = String(len * (1 - clamp(num('draw'), 0, 1)));
    }
    if (s.touched.has('count')) {
      const f = opts.count || {};
      const v = num('count');
      const dec = f.decimals != null ? f.decimals : 0;
      let txt = Math.abs(v).toFixed(dec);
      if (f.separator !== '') txt = txt.replace(/\B(?=(\d{3})+(?!\d))/g, f.separator || ',');
      el.textContent = (v < 0 ? '-' : '') + (f.prefix || '') + txt + (f.suffix || '');
    }
    for (const p of s.touched) {
      if (TRANSFORM.includes(p) || EXTRA_TRANSFORM.includes(p) || p in FILTERS || p in DEFAULTS || p === 'count') continue;
      const v = c[p];
      if (v == null) continue;
      const val = typeof v === 'string' ? v : v.raw != null ? v.raw : v.n + (v.u || '');
      if (p === 'opacity') st.opacity = String(+Number(val).toFixed(4));
      else st.setProperty(cssName(p), val);
    }
  }

  // ---------------------------------------------------------------- tweens
  // fc.tween(targets, { prop: to | [from, to] }, { at, dur, ease, stagger, repeat, yoyo, scope })
  const tweens = [];
  let order = 0;
  function toList(targets, scopeEl) {
    if (!targets) return [];
    if (typeof targets === 'string') return Array.from((scopeEl || document).querySelectorAll(targets));
    if (targets instanceof Element) return [targets];
    return Array.from(targets).flatMap((t) => (typeof t === 'string' ? Array.from((scopeEl || document).querySelectorAll(t)) : [t]));
  }
  function staggerDelays(n, st) {
    if (!st) return new Array(n).fill(0);
    const o = typeof st === 'number' ? { each: st } : st;
    const each = o.each != null ? o.each : o.total != null ? o.total / Math.max(1, n - 1) : 0.05;
    const from = o.from || 'start';
    const rnd = mulberry(o.seed || 11);
    return Array.from({ length: n }, (_, i) => {
      const k = from === 'end' ? n - 1 - i : from === 'center' ? Math.abs(i - (n - 1) / 2) : from === 'random' ? rnd() * (n - 1) : typeof from === 'number' ? Math.abs(i - from) : i;
      return k * each;
    });
  }

  function addTween(targets, props, opts) {
    opts = opts || {};
    const scopeEl = opts.scope ? (typeof opts.scope === 'string' ? document.querySelector(opts.scope) : opts.scope) : null;
    const els = toList(targets, scopeEl);
    if (!els.length) console.warn('[framecraft] tween target not found: ' + targets);
    const delays = staggerDelays(els.length, opts.stagger);
    const ease = opts.ease;
    const created = [];
    els.forEach((el, i) => {
      for (const prop of Object.keys(props)) {
        const raw = props[prop];
        const pair = Array.isArray(raw) ? raw : [undefined, raw];
        const tw = {
          id: order++, el, prop, from: pair[0], to: pair[1], scopeEl, at: opts.at, delay: delays[i],
          dur: parseTime(opts.dur, 0.6), ease, repeat: opts.repeat || 0, yoyo: !!opts.yoyo, count: opts.format || opts.count,
          relTo: opts.__relTo,
        };
        tweens.push(tw);
        created.push(tw);
        stateOf(el).touched.add(prop);
      }
    });
    return created;
  }

  function resolveTween(tw) {
    if (tw.resolved) return tw.resolved;
    if (!layoutDone) return null;
    const base = tw.relTo != null ? tw.relTo : tw.scopeEl ? clipOf(tw.scopeEl).start : clipOf(tw.el).start;
    const at = typeof tw.at === 'number' ? tw.at : parseTime(tw.at, 0);
    tw.resolved = { start: base + at + tw.delay, dur: Math.max(1e-6, tw.dur), repeat: tw.repeat };
    return tw.resolved;
  }

  function defaultEase(tw) {
    if (tw.ease) return makeEase(tw.ease);
    if (tw.prop === 'opacity' && tw.from != null && !isBase(tw.to)) { const a = parseValue(tw.from), b = parseValue(tw.to); if (a && b && a.n > b.n) return makeEase('inCubic'); }
    return makeEase(tw.from !== undefined ? 'outExpo' : 'inOutCubic');
  }

  function applyTweens(t) {
    const byKey = new Map();
    for (const tw of tweens) {
      const k = tw.el; let m = byKey.get(k); if (!m) { m = new Map(); byKey.set(k, m); }
      let l = m.get(tw.prop); if (!l) { l = []; m.set(tw.prop, l); } l.push(tw);
    }
    for (const [el, props] of byKey) {
      const s = stateOf(el);
      let countOpts = null;
      for (const [prop, list] of props) {
        list.sort((a, b) => resolveTween(a).start - resolveTween(b).start || a.id - b.id);
        let active = -1;
        for (let i = 0; i < list.length; i++) if (resolveTween(list[i]).start <= t + 1e-9) active = i;
        const valueAtEnd = (i) => {
          if (i < 0) return baseValue(el, prop);
          const tw = list[i];
          const endV = isBase(tw.to) ? baseValue(el, prop) : parseValue(tw.to);
          if (tw.yoyo && tw.repeat % 2 === 1) return tw.from !== undefined ? parseValue(tw.from) : valueAtEnd(i - 1);
          return endV;
        };
        let v;
        if (active < 0) {
          const first = list[0];
          v = first.from !== undefined && !isBase(first.from) ? parseValue(first.from) : baseValue(el, prop);
        } else {
          const tw = list[active];
          const r = resolveTween(tw);
          const from = tw.from !== undefined ? (isBase(tw.from) ? baseValue(el, prop) : parseValue(tw.from)) : valueAtEnd(active - 1);
          const to = isBase(tw.to) ? baseValue(el, prop) : parseValue(tw.to);
          let local = (t - r.start) / r.dur;
          const total = r.repeat + 1;
          let lap = Math.min(Math.floor(local), total - 1);
          let p = local >= total ? 1 : local - lap;
          if (local >= total) lap = total - 1;
          if (tw.yoyo && lap % 2 === 1) p = 1 - p;
          v = mix(from, to, defaultEase(tw)(clamp(p)));
        }
        s.cur[prop] = v;
        if (prop === 'count') countOpts = list[Math.max(0, active)].count;
      }
      writeState(el, s, { count: countOpts });
    }
  }

  // Builder for choreography inside one scope: relative positions like '+=0.2' and '<'.
  function timeline(scope) {
    const scopeEl = scope ? (typeof scope === 'string' ? document.querySelector(scope) : scope) : null;
    if (scope && !scopeEl) console.warn('[framecraft] timeline scope not found: ' + scope);
    let lastStart = 0, lastEnd = 0;
    const api = {
      tween(targets, props, opts) {
        opts = Object.assign({}, opts || {});
        const dur = parseTime(opts.dur, 0.6);
        let at = opts.at;
        if (at == null) at = lastEnd;
        else if (typeof at === 'string') {
          const m = at.match(/^(<|>)?\s*([+-]=)?\s*(-?[\d.]+[a-z]*)?$/);
          if (m && (m[1] || m[2])) {
            const anchor = m[1] === '<' ? lastStart : lastEnd;
            const off = m[3] ? parseTime(m[3], 0) : 0;
            at = anchor + (m[2] === '-=' ? -off : off);
          } else at = parseTime(at, lastEnd);
        }
        const n = toList(targets, scopeEl).length;
        const span = Math.max(0, ...staggerDelays(n, opts.stagger));
        lastStart = at; lastEnd = at + dur * ((opts.repeat || 0) + 1) + span;
        addTween(targets, props, Object.assign(opts, { at, scope: scopeEl }));
        return api;
      },
      from(targets, props, opts) { // props are start values; end values are the element's own
        const p = {}; for (const k of Object.keys(props)) p[k] = [props[k], null];
        return api.tween(targets, fillBase(targets, p), opts);
      },
      set(targets, props, at) { return api.tween(targets, props, { at, dur: 0.0001, ease: 'linear' }); },
      call(fn, at) { onFrameAt.push({ fn, at: typeof at === 'number' ? at : lastEnd, scopeEl, fired: false }); return api; },
      get end() { return lastEnd; },
    };
    function fillBase(targets, p) {
      // resolved lazily: null means "the value the element already has"
      const out = {};
      for (const k of Object.keys(p)) out[k] = [p[k][0], { __base: k }];
      return out;
    }
    return api;
  }


  // ---------------------------------------------------------------- presets (data-in / data-out)
  const PRESETS = {
    fade: { opacity: 0 },
    rise: { opacity: 0, y: 60 },
    drop: { opacity: 0, y: -60 },
    'slide-left': { opacity: 0, x: 140 },
    'slide-right': { opacity: 0, x: -140 },
    pop: { opacity: 0, scale: 0.6 },
    zoom: { opacity: 0, scale: 1.25 },
    blur: { opacity: 0, blur: 18 },
    focus: { opacity: 0, blur: 14, scale: 1.08 },
    wipe: { wipe: 0 },
    'wipe-up': { wipeUp: 0 },
    iris: { iris: 0 },
    flip: { opacity: 0, rotateX: 80 },
    swing: { opacity: 0, rotate: -14, y: 40 },
    stamp: { opacity: 0, scale: 2.2, blur: 8 },
    draw: { draw: 0 },
  };
  const PRESET_EASE = { pop: 'outBack(1.7)', stamp: 'outBack(1.3)', swing: 'outBack(1.4)', draw: 'inOutCubic', wipe: 'inOutQuart', 'wipe-up': 'inOutQuart', iris: 'inOutQuart' };

  function splitText(el, mode) {
    // wraps the text in words or letters; other markup (<br>, <b>, <span class>) stays where it is
    if (el.__fcSplit) return el.__fcSplit;
    const parts = [];
    const walk = (node) => {
      for (const child of Array.from(node.childNodes)) {
        if (child.nodeType === 1) { if (!/^(SCRIPT|STYLE|SVG)$/i.test(child.tagName)) walk(child); continue; }
        if (child.nodeType !== 3 || !child.textContent) continue;
        const frag = document.createDocumentFragment();
        for (const tok of child.textContent.split(/(\s+)/)) {
          if (!tok) continue;
          if (/^\s+$/.test(tok)) { frag.appendChild(document.createTextNode(' ')); continue; }
          const w = document.createElement('span');
          w.className = 'fc-word';
          if (mode === 'chars') {
            for (const ch of Array.from(tok)) { const c = document.createElement('span'); c.className = 'fc-char'; c.textContent = ch; w.appendChild(c); parts.push(c); }
          } else { w.textContent = tok; parts.push(w); }
          frag.appendChild(w);
        }
        node.replaceChild(frag, child);
      }
    };
    walk(el);
    el.__fcSplit = parts;
    return parts;
  }

  function parsePreset(v) {
    const p = String(v).trim().split(/\s+/);
    return { name: p[0], dur: parseTime(p[1], 0.7), at: parseTime(p[2], NaN), ease: p[3] };
  }

  function setupPresets() {
    for (const el of document.querySelectorAll('[data-split]')) splitText(el, el.getAttribute('data-split') || 'words');
    for (const el of document.querySelectorAll('[data-in]')) {
      const pr = parsePreset(el.getAttribute('data-in'));
      const def = PRESETS[pr.name];
      if (!def) { console.warn('[framecraft] unknown data-in preset "' + pr.name + '"'); continue; }
      const parts = el.hasAttribute('data-split') ? splitText(el, el.getAttribute('data-split') || 'words') : [el];
      const stag = el.hasAttribute('data-stagger') ? parseTime(el.getAttribute('data-stagger'), 0.05) : parts.length > 1 ? 0.05 : 0;
      const props = {};
      for (const k of Object.keys(def)) props[k] = [def[k], { __base: k }];
      addTween(parts, props, { at: isNaN(pr.at) ? 0 : pr.at, dur: pr.dur, ease: pr.ease || PRESET_EASE[pr.name] || 'outExpo', stagger: stag, __relTo: clipOf(el).start });
    }
    for (const el of document.querySelectorAll('[data-out]')) {
      const pr = parsePreset(el.getAttribute('data-out'));
      const def = PRESETS[pr.name];
      if (!def) { console.warn('[framecraft] unknown data-out preset "' + pr.name + '"'); continue; }
      const ci = clipOf(el);
      let at = pr.at;
      if (isNaN(at)) {
        if (!isFinite(ci.end)) { console.warn('[framecraft] data-out on an element with no end: give it data-dur or a time, e.g. data-out="fade 0.4 5"'); continue; }
        at = ci.end - ci.start - pr.dur;
      }
      const props = {};
      for (const k of Object.keys(def)) props[k] = def[k];
      addTween([el], props, { at, dur: pr.dur, ease: pr.ease || 'inCubic', __relTo: ci.start });
    }
    for (const el of document.querySelectorAll('[data-count]')) {
      const to = Number(el.getAttribute('data-count'));
      const from = Number(el.getAttribute('data-count-from') || 0);
      addTween([el], { count: [from, to] }, {
        at: parseTime(el.getAttribute('data-count-at'), 0), dur: parseTime(el.getAttribute('data-count-dur'), 1.4), ease: 'outCubic',
        format: { decimals: Number(el.getAttribute('data-decimals') || 0), prefix: el.getAttribute('data-prefix') || '', suffix: el.getAttribute('data-suffix') || '', separator: el.getAttribute('data-separator') ?? ',' },
        __relTo: clipOf(el).start,
      });
    }
    for (const el of document.querySelectorAll('[data-type]')) {
      const full = el.textContent;
      const rate = parseTime(el.getAttribute('data-type'), 0) || 0.045; // seconds per character
      const at = parseTime(el.getAttribute('data-type-at'), 0);
      const caret = el.hasAttribute('data-caret');
      typers.push({ el, full, rate, at, caret });
    }
    for (const el of document.querySelectorAll('[data-push]')) ambient.push({ el, kind: 'push', amt: Number(el.getAttribute('data-push')) || 1.06 });
    for (const el of document.querySelectorAll('[data-float]')) ambient.push({ el, kind: 'float', amt: Number(el.getAttribute('data-float')) || 10 });
  }
  const typers = [];
  const ambient = [];

  function applyTypers(t) {
    for (const ty of typers) {
      const ci = clipOf(ty.el);
      const local = t - ci.start - ty.at;
      const n = Math.max(0, Math.min(ty.full.length, Math.floor(local / ty.rate + 1e-6)));
      const shown = ty.full.slice(0, n);
      if (ty.el.__fcShown !== shown || ty.caret) {
        ty.el.textContent = shown;
        if (ty.caret) {
          const c = document.createElement('span'); c.className = 'fc-caret';
          const blinkOn = n < ty.full.length || Math.floor(local / 0.53) % 2 === 0;
          c.style.opacity = blinkOn ? '1' : '0';
          ty.el.appendChild(c);
        }
        ty.el.__fcShown = shown;
      }
    }
  }
  function applyAmbient(t) {
    for (const a of ambient) {
      const ci = clipOf(a.el);
      const local = Math.max(0, t - ci.start);
      const span = isFinite(ci.end) ? ci.end - ci.start : totalDuration();
      const p = clamp(local / Math.max(0.01, span));
      if (a.kind === 'push') a.el.style.setProperty('scale', String(1 + (a.amt - 1) * makeEase('inOutSine')(p)));
      else a.el.style.setProperty('translate', `0px ${(Math.sin(local * 1.3) * a.amt).toFixed(3)}px`);
    }
  }

  // ---------------------------------------------------------------- scene transitions
  let inTransition = [];
  function applyTransitions(t) {
    inTransition = [];
    for (const g of sceneGroups) {
      g.scenes.forEach((sc, i) => {
        const st = sc.el.style;
        st.opacity = ''; st.removeProperty('translate'); st.removeProperty('scale'); st.clipPath = ''; st.filter = ''; st.zIndex = '';
        const next = g.scenes[i + 1];
        if (sc.trans && t >= sc.start && t < sc.start + sc.trans.dur) {
          const p = makeEase(sc.trans.ease)(clamp((t - sc.start) / sc.trans.dur));
          paintTransition(sc.trans.name, p, sc.el, g.scenes[i - 1] && g.scenes[i - 1].el, 'in');
          inTransition.push(sc.el);
        }
        if (next && next.trans && t >= next.start && t < next.start + next.trans.dur) {
          const p = makeEase(next.trans.ease)(clamp((t - next.start) / next.trans.dur));
          paintTransition(next.trans.name, p, next.el, sc.el, 'out');
          inTransition.push(sc.el);
        }
      });
    }
  }
  function paintTransition(name, p, inEl, outEl, which) {
    const el = which === 'in' ? inEl : outEl;
    if (!el) return;
    const st = el.style;
    const W = settings().width, H = settings().height;
    const dir = name.split('-')[1];
    const vec = { left: [-1, 0], right: [1, 0], up: [0, -1], down: [0, 1] }[dir] || [-1, 0];
    const kind = name.split('-')[0];
    if (which === 'in') st.zIndex = '2'; else st.zIndex = '1';
    if (kind === 'fade') { if (which === 'in') st.opacity = String(p); }
    else if (kind === 'dip') { st.opacity = which === 'in' ? String(clamp(p * 2 - 1)) : String(clamp(1 - p * 2)); }
    else if (kind === 'push') {
      const off = which === 'in' ? 1 - p : -p;
      st.setProperty('translate', `${-vec[0] * W * off}px ${-vec[1] * H * off}px`);
    }
    else if (kind === 'slide' || kind === 'cover') {
      if (which === 'in') st.setProperty('translate', `${-vec[0] * W * (1 - p)}px ${-vec[1] * H * (1 - p)}px`);
      else if (kind === 'slide') st.filter = `brightness(${1 - 0.35 * p})`;
    }
    else if (kind === 'wipe') {
      if (which === 'in') { const q = ((1 - p) * 100).toFixed(3) + '%'; st.clipPath = dir === 'left' ? `inset(0 0 0 ${q})` : dir === 'up' ? `inset(${q} 0 0 0)` : dir === 'down' ? `inset(0 0 ${q} 0)` : `inset(0 ${q} 0 0)`; }  // the edge travels toward dir
    }
    else if (kind === 'iris') { if (which === 'in') st.clipPath = `circle(${(p * 75).toFixed(3)}% at 50% 50%)`; }
    else if (kind === 'zoom') {
      if (which === 'in') { st.opacity = String(p); st.setProperty('scale', String(0.85 + 0.15 * p)); }
      else { st.setProperty('scale', String(1 + 0.25 * p)); st.opacity = String(1 - p); }
    }
    else if (kind === 'blur') {
      if (which === 'in') { st.opacity = String(p); st.filter = `blur(${(1 - p) * 24}px)`; } else st.filter = `blur(${p * 24}px)`;
    }
    else if (kind === 'whip') {
      const off = which === 'in' ? 1 - p : -p;
      st.setProperty('translate', `${-vec[0] * W * off}px ${-vec[1] * H * off}px`);
      st.filter = `blur(${(Math.sin(p * Math.PI) * 26).toFixed(2)}px)`;
    }
    else if (which === 'in') st.opacity = String(p);
  }

  // ---------------------------------------------------------------- CSS + Web Animations on clip time
  const born = new WeakMap();
  const realAnimate = Element.prototype.animate;
  if (realAnimate) {
    Element.prototype.animate = function (...a) { const anim = realAnimate.apply(this, a); born.set(anim, nowMs / 1000); return anim; };
  }
  function applyCssAnimations(t) {
    if (!document.getAnimations) return;
    for (const anim of document.getAnimations()) {
      const target = anim.effect && anim.effect.target;
      if (!target) continue;
      const start = born.has(anim) ? born.get(anim) : clipOf(target).start;
      try { anim.pause(); anim.currentTime = Math.max(0, (t - start) * 1000); } catch (e) { /* ignore */ }
    }
  }

  // ---------------------------------------------------------------- media (video elements)
  function syncVideos(t) {
    const waits = [];
    for (const v of document.querySelectorAll('video')) {
      v.muted = true;
      v.pause();
      const ci = clipOf(v);
      if (t < ci.start || t >= ci.end) continue;
      const trim = parseTime(v.getAttribute('data-trim'), 0);
      const rate = Number(v.getAttribute('data-rate') || 1);
      let target = (t - ci.start) * rate + trim;
      if (v.hasAttribute('data-loop') && v.duration) target = target % v.duration;
      if (v.duration) target = Math.min(target, v.duration - 0.001);
      if (Math.abs(v.currentTime - target) < 0.5 / settings().fps && v.readyState >= 2) continue;
      waits.push(new Promise((res) => {
        const done = () => { v.removeEventListener('seeked', done); res(); };
        v.addEventListener('seeked', done);
        realTimeout(done, 3000);
        v.currentTime = target;
      }));
    }
    return Promise.all(waits);
  }
  const realTimeout = (fn, ms) => realSetTimeout(fn, ms);

  // ---------------------------------------------------------------- frame hooks
  const onFrameFns = [];
  const onFrameAt = [];
  function onFrame(a, b) {
    if (typeof a === 'function') onFrameFns.push({ fn: a, scopeEl: null });
    else onFrameFns.push({ fn: b, scopeEl: typeof a === 'string' ? document.querySelector(a) : a });
  }

  // ---------------------------------------------------------------- seek
  let currentT = 0;
  async function seek(t) {
    if (!layoutDone) layout();
    const ms = t * 1000;
    if (ms >= nowMs) runTimersUntil(ms); else nowMs = ms;
    runRaf();
    currentT = t;
    // capture each tweened property's own value before anything writes to it
    for (const tw of tweens) if (!tw.based) { tw.based = true; baseValue(tw.el, tw.prop); }
    for (const el of clipEls) {
      const ci = clipInfo.get(el);
      const on = t >= ci.start - 1e-9 && t < ci.end - 1e-9;
      if (on) el.removeAttribute('data-fc-off'); else el.setAttribute('data-fc-off', '');
    }
    applyCssAnimations(t);
    applyTransitions(t);
    applyAmbient(t);
    applyTweens(t);
    applyTypers(t);
    for (const h of onFrameFns) {
      const local = h.scopeEl ? t - clipOf(h.scopeEl).start : t;
      try { h.fn(local, { t, fps: settings().fps, duration: totalDuration() }, h.scopeEl); } catch (e) { console.error('[framecraft] onFrame error:', e); }
    }
    for (const c of onFrameAt) {
      const base = c.scopeEl ? clipOf(c.scopeEl).start : 0;
      if (!c.fired && t >= base + c.at) { c.fired = true; try { c.fn(); } catch (e) { console.error(e); } }
    }
    await syncVideos(t);
  }

  async function ready() {
    injectBaseCss();
    if (document.fonts && document.fonts.ready) { try { await document.fonts.ready; } catch (e) { /* ignore */ } }
    const imgs = Array.from(document.images || []);
    await Promise.all(imgs.map((im) => (im.decode ? im.decode().catch(() => null) : null)));
    await Promise.all(Array.from(document.querySelectorAll('video')).map((v) => v.readyState >= 2 ? null : new Promise((res) => {
      v.preload = 'auto'; v.addEventListener('loadeddata', res, { once: true }); v.addEventListener('error', res, { once: true }); realTimeout(res, 8000);
    })));
    layout();
    await seek(0);
    const st = settings();
    return { width: st.width, height: st.height, fps: st.fps, duration: totalDuration(), background: st.background };
  }

  function media() { // audio the renderer should mix
    return Array.from(document.querySelectorAll('audio[src], video[data-audio][src]')).map((a) => {
      const ci = layoutDone ? clipOf(a) : { start: 0, end: Infinity };
      return {
        src: a.currentSrc || a.src, start: ci.start, end: isFinite(ci.end) ? ci.end : null,
        trim: parseTime(a.getAttribute('data-trim'), 0), volume: Number(a.getAttribute('data-volume') || 1),
        fadeIn: parseTime(a.getAttribute('data-fade-in'), 0), fadeOut: parseTime(a.getAttribute('data-fade-out'), 0),
        loop: a.hasAttribute('loop') || a.hasAttribute('data-loop'),
      };
    });
  }

  // what a viewer sees at time t: used by `framecraft check`
  function inspect() {
    const st = settings();
    const out = { texts: [], images: [], overflow: [] };
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const seen = new Set();
    let n;
    while ((n = walker.nextNode())) {
      const el = n.parentElement;
      if (!el || seen.has(el) || !n.textContent.trim()) continue;
      seen.add(el);
      const cs = getComputedStyle(el);
      if (cs.visibility === 'hidden') continue;
      let op = 1, p = el;
      while (p && p !== document.documentElement) { op *= Number(getComputedStyle(p).opacity); p = p.parentElement; }
      const b = el.getBoundingClientRect();
      // what is actually visible: cut by every ancestor that hides its overflow
      const r = { left: b.left, top: b.top, right: b.right, bottom: b.bottom };
      for (let a = el.parentElement; a && a !== document.documentElement; a = a.parentElement) {
        const ov = getComputedStyle(a).overflow;
        if (ov === 'visible') continue;
        const ar = a.getBoundingClientRect();
        r.left = Math.max(r.left, ar.left); r.top = Math.max(r.top, ar.top); r.right = Math.min(r.right, ar.right); r.bottom = Math.min(r.bottom, ar.bottom);
      }
      r.width = r.right - r.left; r.height = r.bottom - r.top;
      if (r.width <= 0 || r.height <= 0 || op < 0.05) continue;
      const item = { text: n.textContent.trim().slice(0, 60), fontSize: parseFloat(cs.fontSize), rect: [r.left, r.top, r.right, r.bottom], opacity: op,
        moving: inTransition.some((sc) => sc.contains(el)) || (cs.clipPath && cs.clipPath !== 'none'),
        sel: el.id ? '#' + el.id : el.className && typeof el.className === 'string' ? el.tagName.toLowerCase() + '.' + el.className.trim().split(/\s+/)[0] : el.tagName.toLowerCase() };
      out.texts.push(item);
      if (!item.moving && (r.left < -2 || r.top < -2 || r.right > st.width + 2 || r.bottom > st.height + 2)) out.overflow.push(item);
    }
    for (const im of document.images) if (im.complete && im.naturalWidth === 0) out.images.push(im.getAttribute('src'));
    return out;
  }

  window.fc = {
    __runtime: true,
    version: '0.1.0',
    tween: (targets, props, opts) => { addTween(targets, props, opts); return window.fc; },
    timeline,
    onFrame,
    ease: makeEase,
    random: (s) => mulberry(s == null ? getSeed() : s),
    noise: noise1,
    split: splitText,
    time: () => currentT,
    clip: (el) => { if (!layoutDone) layout(); return clipOf(typeof el === 'string' ? document.querySelector(el) : el); },
    parseTime,
    __ready: ready,
    __seek: seek,
    __media: media,
    __inspect: inspect,
    __duration: totalDuration,
  };
})();
