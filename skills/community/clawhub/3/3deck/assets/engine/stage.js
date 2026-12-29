/* 3deck stage: one three.js world behind the slides and one camera that travels between slide views.
 *
 * A scene file registers itself before this file runs:
 *   window.D3SCENE = function (THREE, api) { ...build into api.scene...; return { view, travel?, tick?, cuts? } }
 * See references/scene-contract.md for the full contract.
 *
 * Camera state: {x, y, z, d, yaw, pitch, fx}
 *   x/y/z  the point the camera looks at (world units)
 *   d      distance from that point
 *   yaw    degrees around +Y (0 = camera on +Z looking toward -Z)
 *   pitch  degrees above the target's horizon (positive = looking down at it)
 *   fx     where the target sits across the screen, 0..1 (0.5 = centre). Lets the scene stand beside the text.
 */
(function () {
  var root = document.documentElement;
  var deck = window.deck;
  var cfg = window.__3DECK__ || {};
  var look = cfg.look || {};
  if (!deck) return;

  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var motion = !reduce;
  var fail = function (why) {
    root.classList.add('no3d');
    window.__3deck = { ok: false, why: why, state: function () { return { moving: false, ok: false }; } };
  };
  if (!window.THREE || typeof window.D3SCENE !== 'function') return fail('no THREE or no scene');
  var THREE = window.THREE;

  // --- renderer: full window, behind the 1280×720 stage ---
  var canvas = document.createElement('canvas');
  canvas.id = 'd3-gl';
  canvas.setAttribute('data-3deck', '');
  canvas.setAttribute('aria-hidden', 'true');
  var renderer;
  // probe first: three.js logs an error of its own when it cannot get a context
  if (!(canvas.getContext('webgl2') || canvas.getContext('webgl'))) return fail('WebGL unavailable');
  try {
    renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  } catch (e) { return fail('WebGL unavailable'); }
  if (!renderer.getContext()) return fail('WebGL unavailable');
  document.body.insertBefore(canvas, document.body.firstChild);
  renderer.outputEncoding = THREE.sRGBEncoding;
  var BG = new THREE.Color(look.bg || '#04060A');
  renderer.setClearColor(BG, 1);

  if (look.bg && !root.style.backgroundColor) root.style.backgroundColor = look.bg;   // what the dissolve fades to
  var scene = new THREE.Scene();
  scene.background = BG;
  if (look.fog !== 0) scene.fog = new THREE.FogExp2(BG.getHex(), look.fog || 0.0016);
  // The stage is the frame. The words are laid out on a 1280x720 stage that runtime.js fits into the window (room left on the
  // sides of a wide window, above and below on a 4:3 one); the camera is fitted the same way: what it sees at FOV0 on a
  // 16:9 frame lands exactly on the stage, and a window of another shape only shows more of the scene around it. So a
  // view composed beside its words (and checked by verify at 16:9) is the same picture on every screen.
  var FOV0 = look.fov || 42, TAN0 = Math.tan(FOV0 * Math.PI / 360);
  var cam = new THREE.PerspectiveCamera(FOV0, 16 / 9, 0.5, 20000);
  var W = 1, H = 1, SW = 1;
  var size = function () {
    W = window.innerWidth; H = window.innerHeight;
    var k = Math.min(W / 1280, H / 720); SW = 1280 * k;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(W, H, false);
    cam.aspect = W / H;
    cam.fov = Math.min(110, 2 * Math.atan(TAN0 * H / (720 * k)) * 180 / Math.PI);
    cam.updateProjectionMatrix();
    // the view offset is in screen pixels: redo it for the new size, or a still camera keeps the old framing
    if (cur) cam.setViewOffset(W, H, (0.5 - cur.fx) * SW, 0, W, H);
    dirty = true;
  };

  // --- helpers handed to the scene ---
  var seeded = function (a) {
    return function () {
      a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  };
  // A soft radial falloff written pixel by pixel: white RGB, only alpha varies.
  // Not a canvas gradient: browsers dither gradients per channel, and un-premultiplying the faint outer ring
  // blows that dither up into pure red/green/blue specks that shimmer on real GPUs.
  var radialTex = function (stops, size) {
    size = size || 128;
    var data = new Uint8Array(size * size * 4), h = size / 2;
    var at = function (u) {
      for (var k = 1; k < stops.length; k++) {
        if (u <= stops[k][0]) { var a = stops[k - 1], b = stops[k], f = (u - a[0]) / (b[0] - a[0]); f = f * f * (3 - 2 * f); return a[1] + (b[1] - a[1]) * f; }
      }
      return stops[stops.length - 1][1];
    };
    for (var y = 0; y < size; y++) for (var x = 0; x < size; x++) {
      var i = (y * size + x) * 4, u = Math.min(1, Math.hypot(x + 0.5 - h, y + 0.5 - h) / h);
      data[i] = data[i + 1] = data[i + 2] = 255; data[i + 3] = Math.round(255 * at(u));
    }
    var t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
    t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
    t.needsUpdate = true; return t;
  };
  var glowTex = radialTex([[0, 1], [0.18, 0.55], [0.5, 0.12], [1, 0]]);
  var additive = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false };
  var api = {
    THREE: THREE, scene: scene, camera: cam, renderer: renderer, cfg: cfg,
    frame: { fov: FOV0, aspect: 16 / 9 },   // the stage's own frame: framing math works in it, whatever the window's shape
    look: { bg: look.bg || '#04060A', accent: look.accent || '#4FD8FF', accent2: look.accent2 || '#3BE0A0', dim: look.dim || '#8FA3B8' },
    // mark: an optional hint from the config for which landmark this zone gets (each scene documents its own marks)
    zones: (cfg.zones || []).map(function (z, k) { return { index: k, label: z.label || (z.chapters || [])[0] || ('Z' + (k + 1)), chapters: z.chapters || [], slots: 0, mark: z.mark || '' }; }),
    rnd: seeded,
    glowTex: glowTex,
    // radialTex([[0, 1], [0.5, 0.2], [1, 0]]): a clean alpha falloff for halos, light pools and soft spots
    radialTex: radialTex,
    // A soft additive halo: the cheap way to make a line or a node read as glowing.
    glow: function (color, sizeU, opacity) {
      var s = new THREE.Sprite(new THREE.SpriteMaterial(Object.assign({ map: glowTex, color: color, opacity: opacity == null ? 1 : opacity, fog: false }, additive)));
      s.scale.set(sizeU, sizeU, 1);
      return s;
    },
    lineMat: function (color, opacity) {
      return new THREE.LineBasicMaterial(Object.assign({ color: color, opacity: opacity == null ? 1 : opacity }, additive));
    },
    // pts: flat array [x0,y0,z0, x1,y1,z1, ...] taken in pairs
    segments: function (pts, mat) {
      var g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
      return new THREE.LineSegments(g, mat);
    },
    // A text label as a sprite; keep text short (a chapter name), it is drawn once.
    label: function (text, opt) {
      opt = opt || {};
      var px = opt.px || 44, pad = px * 0.5;
      var c = document.createElement('canvas'), g = c.getContext('2d');
      var font = (opt.weight || 600) + ' ' + px + 'px system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif';
      g.font = font;
      var w = Math.ceil(g.measureText(text).width + pad * 2), h = Math.ceil(px * 1.6);
      c.width = w; c.height = h;
      g.font = font; g.textBaseline = 'middle';
      if (opt.frame !== false) {
        g.strokeStyle = opt.color || api.look.accent; g.globalAlpha = 0.55; g.lineWidth = 2;
        g.strokeRect(1, 1, w - 2, h - 2); g.globalAlpha = 1;
      }
      g.fillStyle = opt.color || '#EAF6FF';
      g.fillText(text, pad, h / 2 + 1);
      var t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding;
      var s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false, opacity: opt.opacity || 0.9, fog: opt.fog !== false }));
      var hu = opt.height || 6;
      s.scale.set(hu * w / h, hu, 1);
      return s;
    }
  };

  // --- where each slide stands: cover, end, or zone + slot ---
  var zoneOf = {};
  api.zones.forEach(function (z) { z.chapters.forEach(function (c) { zoneOf[c] = z.index; }); });
  var at = deck.info.map(function (it) {
    if (it.kind !== 'page') return { kind: it.kind, index: it.index };
    var z = zoneOf[it.chapter];
    if (z == null) return { kind: 'page', index: it.index, zone: -1, slot: 0, slots: 1 };
    var a = { kind: 'page', index: it.index, zone: z, slot: api.zones[z].slots++, chapter: it.chapter };
    return a;
  });
  at.forEach(function (a) { if (a.zone >= 0) a.slots = api.zones[a.zone].slots; });
  api.at = at;

  // --- a soft shade behind the words of the cover and the end ---
  // They stand on the scene with no card. Over a bright sky, a lawn or a pale wall light letters wash out; a shade that
  // follows the text block, darkest at its heart and gone at its edge, keeps them legible on any scene and is next to
  // invisible on a dark one. verify `contrast` measures what is left.
  // Words that stand on the scene with nothing under them: all of a cover's or an end's, and the own title (h1/h2, not on a
  // carrier) of any other page, e.g. a page of callouts. 'all', 'title' or '' per slide.
  var bareOf = function (i) {
    var sl = deck.slides[i];
    if (!at[i] || !sl) return '';
    if (at[i].kind === 'cover' || at[i].kind === 'end') return 'all';
    return sl.querySelector(':scope > h1, :scope > h2') ? 'title' : '';
  };
  var wordsOf = function (sl, kind) {
    var root = kind === 'title' ? sl.querySelector(':scope > h1, :scope > h2') : sl, out = [], n;
    if (!root) return out;
    var tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while ((n = tw.nextNode())) if (n.nodeValue.trim() && !n.parentElement.closest('[data-3deck], .foot, .glass, .card, [data-on], [data-at]')) out.push(n);
    return out;
  };
  // the box of those words, in stage px (null when there are none)
  var boxOf = function (sl, kind) {
    var st = document.getElementById('stage'); if (!st) return null;
    var sr = st.getBoundingClientRect(), k = sr.width / 1280 || 1;
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, r = document.createRange();
    wordsOf(sl, kind).forEach(function (n) {
      r.selectNodeContents(n);
      [].slice.call(r.getClientRects()).forEach(function (q) {
        if (q.width < 1) return;
        x0 = Math.min(x0, q.left); y0 = Math.min(y0, q.top); x1 = Math.max(x1, q.right); y1 = Math.max(y1, q.bottom);
      });
    });
    if (x1 < x0) return null;
    x0 = (x0 - sr.left) / k; x1 = (x1 - sr.left) / k; y0 = (y0 - sr.top) / k; y1 = (y1 - sr.top) / k;
    return [x0, y0, x1 - x0, y1 - y0];
  };
  // a cover or end gets the soft shade from the start; a bare title gets one only when shadeFit finds it needed
  var shadeAll = function () {
    deck.slides.forEach(function (sl, i) {
      var kind = bareOf(i); if (!kind) return;
      var b = boxOf(sl, kind); if (!b) return;
      var d = sl.querySelector(':scope > .d3-shade');
      if (!d) {
        d = document.createElement('div'); d.className = 'd3-shade'; d.setAttribute('data-3deck', ''); d.setAttribute('aria-hidden', 'true');
        sl.insertBefore(d, sl.firstChild); sl.style.isolation = 'isolate';
      }
      d._box = b; d._kind = kind; paint(d, 0);
    });
    shadeAt = -1;
  };
  // a = 0: the default soft shade. a > 0: a deeper one, a at every word.
  // A graded band, not a blob: it runs out of the nearest screen edge (top for a title, the side for a cover), stays flat
  // behind the words and fades with an eased curve, so on a bright room it reads as a grade on the picture, not a smudge.
  var FADE = [1, .96, .86, .7, .52, .34, .19, .08, .02, 0];
  var ramp = function (rgb, a, p0, p1, flip) {   // eased stops from a (at p0 px) to 0 (at p1 px)
    return FADE.map(function (f, i) { var k = flip ? FADE.length - 1 - i : i; return 'rgba(' + rgb + ',' + (a * FADE[k]).toFixed(3) + ') ' + (p0 + (p1 - p0) * (flip ? i : k) / 9).toFixed(1) + 'px'; });
  };
  var paint = function (d, a) {
    var b = d._box, x0 = b[0], y0 = b[1], w = b[2], h = b[3], x1 = x0 + w, y1 = y0 + h;
    if (d._kind === 'title') {   // a bare title beside callouts: a glass plate in the callouts' own manner, sized to the words
      d.style.cssText = !a ? 'display:none' : 'position:absolute;z-index:-1;pointer-events:none;left:' + (x0 - 24).toFixed(1) + 'px;top:' + (y0 - 14).toFixed(1) +
        'px;width:' + (w + 48).toFixed(1) + 'px;height:' + (h + 28).toFixed(1) + 'px;border-radius:12px;background:rgba(6,10,16,' + Math.max(0.5, a).toFixed(3) +
        ');border:1px solid rgba(255,255,255,.08);box-shadow:0 10px 30px rgba(0,0,0,.16);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)';
      return;
    }
    a = a || 0.5;
    // a band that runs out of a stage edge runs on to the window's edge: on a window of another shape the scene goes on past
    // the stage, and a shade stopping at the stage's edge would draw a hard line down the picture
    var k = Math.min(window.innerWidth / 1280, window.innerHeight / 720) || 1;
    var ex = Math.max(0, (window.innerWidth / k - 1280) / 2) + 2, ey = Math.max(0, (window.innerHeight / k - 720) / 2) + 2;
    var F = Math.max(90, Math.min(220, 0.9 * h + 60)), tE = y0 < 170, bE = 720 - y1 < 170;
    var top = tE ? -ey : y0 - F, bot = bE ? 720 + ey : y1 + F, H = bot - top;
    var v = (tE ? ['rgba(3,6,10,' + a.toFixed(3) + ') 0px'] : ramp('3,6,10', a, 0, y0 - top, true))
      .concat(bE ? ['rgba(3,6,10,' + a.toFixed(3) + ') ' + H + 'px'] : ramp('3,6,10', a, y1 - top, H));
    var G = Math.max(240, Math.min(520, 0.6 * w)), cx = x0 + w / 2, L, R, m;
    if (cx < 560 && x0 < 300) { L = -ex; R = x1 + 60 + G; m = ['#000 0px'].concat(ramp('0,0,0', 1, x1 + 60 - L, R - L)); }
    else if (cx > 720 && x1 > 980) { L = x0 - 60 - G; R = 1280 + ex; m = ramp('0,0,0', 1, 0, G, true).concat(['#000 ' + (R - L) + 'px']); }
    else { L = x0 - 60 - G; R = x1 + 60 + G; m = ramp('0,0,0', 1, 0, G, true).concat(ramp('0,0,0', 1, R - L - G, R - L)); }
    m = 'linear-gradient(to right,' + m.join(',') + ')';
    d.style.cssText = 'position:absolute;z-index:-1;pointer-events:none;left:' + L.toFixed(1) + 'px;top:' + top.toFixed(1) + 'px;width:' + (R - L).toFixed(1) +
      'px;height:' + H.toFixed(1) + 'px;background:linear-gradient(to bottom,' + v.join(',') + ');-webkit-mask-image:' + m + ';mask-image:' + m;
  };
  // Once the camera has arrived on such a slide (and any entrance has finished), shadeFit reads the picture behind
  // each line of its bare words and deepens the shade until the dimmest line reaches SHADE_CR against it. The usual case is a bright
  // day sky behind a small accent-coloured kicker: the soft default cannot carry it, and the author never sees why.
  var SHADE_CR = 3.6, SHADE_MAX = 0.86, SHADE_SOFT = 0.3, shadeAt = -1;
  var lum = function (r, g, b) {
    var f = function (c) { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  var shadeFit = function (k) {
    var sl = deck.slides[k], d = sl && sl.querySelector(':scope > .d3-shade');
    if (!d || job || deck.index() !== k || !renderer) return;
    var b = boxOf(sl, d._kind); if (!b) return;
    d._box = b;     // measured again: an entrance (a leaning crawl) moved the words while shadeAll first measured them
    if (api.beforeRender) for (var j = 0; j < api.beforeRender.length; j++) api.beforeRender[j](renderer, scene, cam);
    present(); opaque();   // read in the same task as the render: no preserveDrawingBuffer needed
    var gl = renderer.getContext(), cr = canvas.getBoundingClientRect(), BW = gl.drawingBufferWidth, BH = gl.drawingBufferHeight;
    var sx = BW / (cr.width || 1), sy = BH / (cr.height || 1), need = 0, r = document.createRange(), ws = wordsOf(sl, d._kind);
    for (var wi = 0; wi < ws.length; wi++) {
      var n = ws[wi], e = n.parentElement;
      var m = (getComputedStyle(e).color.match(/[\d.]+/g) || []).map(Number);
      if (m.length < 3 || (m.length > 3 && m[3] < 0.05)) continue;
      var T = (lum(m[0], m[1], m[2]) + 0.05) / SHADE_CR - 0.05;
      r.selectNodeContents(n);
      var qs = r.getClientRects();
      for (var i = 0; i < qs.length; i++) {
        var q = qs[i];
        if (q.width < 4 || q.height < 4) continue;
        var x = Math.max(0, Math.floor((q.left - cr.left) * sx)), y = Math.max(0, Math.floor(BH - (q.bottom - cr.top) * sy));
        var w = Math.min(BW - x, Math.ceil(q.width * sx)), h = Math.min(BH - y, Math.ceil(q.height * sy));
        if (w < 1 || h < 1) continue;
        var px = new Uint8Array(w * h * 4);
        gl.readPixels(x, y, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
        // judged by its brightest stretch, about two letters wide, not by the mean of the line: half a title over a white
        // machine reads as half a title, however dark the wall under the other half
        var ns = Math.max(1, Math.round(w / (1.6 * h))), S = [], C = [], si, Lb = 0;
        for (si = 0; si < ns; si++) { S.push(0); C.push(0); }
        for (var yy = 0; yy < h; yy += 2) for (var xx = 0; xx < w; xx += 2) {
          var p = 4 * (yy * w + xx); si = Math.min(ns - 1, Math.floor(xx * ns / w)); S[si] += lum(px[p], px[p + 1], px[p + 2]); C[si]++;
        }
        for (si = 0; si < ns; si++) if (C[si]) Lb = Math.max(Lb, S[si] / C[si]);
        if (Lb > T) need = Math.max(need, T <= 0 ? 1 : 1 - T / Lb);
      }
    }
    // a cover's soft default already carries a small need; a bare title has nothing under it, so any need gets a shade
    var bare = d._kind === 'title';
    paint(d, need > (bare ? 0.01 : SHADE_SOFT) ? Math.min(SHADE_MAX, Math.max(bare ? 0.2 : 0.55, need + 0.06)) : 0);
    sl._shade = +need.toFixed(2);
  };
  var shadeArrive = function (k) {
    var sl = deck.slides[k];
    if (!bareOf(k)) return;
    var an = sl.getAnimations ? sl.getAnimations({ subtree: true }).filter(function (a) {
      var t = a.effect && a.effect.getComputedTiming(); return t && isFinite(t.endTime);
    }) : [];
    Promise.all(an.map(function (a) { return a.finished.catch(function () {}); })).then(function () {
      requestAnimationFrame(function () { shadeFit(k); });
    });
  };
  shadeAll();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(shadeAll);
  window.addEventListener('load', shadeAll);
  window.addEventListener('resize', shadeAll);   // its bands run to the window's edge

  var prog = 1;   // travel progress 0..1, for anchors (anchor.js)
  var anchorView = window.D3ANCHOR ? window.D3ANCHOR(api) : null;   // adds api.surface / api.onFrame, marks at[k].surface

  // --- ambient motion owned by the engine: bounded helpers a scene calls once; the stage ticks them ---
  // They freeze when motion is off (M key, reduced motion). The loop does not tick while the page is hidden.
  // A request past a clamp is capped and logged once with console.info (never a warning or error).
  var mot = (function () {
    var items = [], said = {}, mt = 0, was = null, n = 0;
    var cap = function (v, max, what, min) {
      var r = min ? Math.max(v, max) : Math.min(v, max);
      if (r !== v && !said[what]) { said[what] = 1; console.info('[3deck] motion: ' + what + ' ' + v + ' capped to ' + r); }
      return r;
    };
    var num = function (v, d) { return typeof v === 'number' && isFinite(v) ? v : d; };
    var add = function (f, rest) { var it = { f: f, rest: rest }; items.push(it); return { stop: function () { var k = items.indexOf(it); if (k >= 0) items.splice(k, 1); } }; };
    var tag = function (obj, kind) { if (obj) { obj.userData = obj.userData || {}; obj.userData.d3motion = kind; } return obj; };   // verify.mjs: engine-owned motion is not audited
    var axes = function (a) { return (a || 'z').toLowerCase().replace(/[^xyz]/g, '').split(''); };
    var dim = function (obj, opt) {
      if (opt && opt.size > 0) return opt.size;
      var b = new THREE.Box3().setFromObject(obj), v = b.getSize(new THREE.Vector3());
      return Math.max(v.x, v.y, v.z) || 1;
    };
    return {
      holdSpin: false,   // verify.mjs: freeze api.motion.spin and along while it measures ambient motion (purposeful turning and travel are not shaking)
      api: {
        sway: function (obj, o) {
          o = o || {}; tag(obj, 'sway'); var ax = axes(o.axis), amp = cap(num(o.amp, 0.02), 0.03, 'sway amp (rad)'), sp = cap(num(o.speed, 0.35), 0.6, 'sway speed (rad/s)');
          // the rest pose is read on the first frame, so the scene may place the object after calling this
          var ph = num(o.phase, n++ * 1.7), base = null;
          return add(function (dt, t) { base = base || ax.map(function (a) { return obj.rotation[a]; }); ax.forEach(function (a, k) { obj.rotation[a] = base[k] + amp * Math.sin(t * sp + ph + k * 1.3); }); },
            function () { if (base) ax.forEach(function (a, k) { obj.rotation[a] = base[k]; }); });
        },
        bob: function (obj, o) {
          o = o || {}; tag(obj, 'bob'); var size = dim(obj, o), lim = 0.02 * size, amp = cap(num(o.amp, 0.01 * size), lim, 'bob amp (m)'), sp = cap(num(o.speed, 0.35), 0.6, 'bob speed (rad/s)');
          var ph = num(o.phase, n++ * 1.7), y0 = null;
          return add(function (dt, t) { if (y0 === null) y0 = obj.position.y; obj.position.y = y0 + amp * Math.sin(t * sp + ph); },
            function () { if (y0 !== null) obj.position.y = y0; });
        },
        spin: function (obj, o) {
          o = o || {}; tag(obj, 'spin'); var ax = axes(o.axis || 'y')[0], sp = cap(num(o.speed, 0.5), 1.2, 'spin speed (rad/s)');
          return add(function (dt) { if (!mot.holdSpin) obj.rotation[ax] += sp * dt; });
        },
        pulse: function (mat, o) {
          o = o || {}; var amp = cap(num(o.amp, 0.1), 0.15, 'pulse amp'), per = cap(num(o.period, 4), 3, 'pulse period (s)', true);
          var ph = num(o.phase, n++ * 1.7), base = null;
          return add(function (dt, t) { if (base === null) base = mat.opacity; mat.opacity = Math.min(1, base * (1 + amp * Math.sin(t * 2 * Math.PI / per + ph))); },
            function () { if (base !== null) mat.opacity = base; });
        },
        // idle breathing: a scale change of at most 1 %
        breathe: function (obj, o) {
          o = o || {}; tag(obj, 'breathe'); var amp = cap(num(o.amp, 0.008), 0.01, 'breathe amp'), sp = cap(num(o.speed, 0.5), 0.6, 'breathe speed (rad/s)');
          var ph = num(o.phase, n++ * 1.7), b = null;
          return add(function (dt, t) { b = b || obj.scale.clone(); var s = Math.sin(t * sp + ph) * amp; obj.scale.set(b.x * (1 + s * 0.4), b.y * (1 + s), b.z * (1 + s * 0.4)); },
            function () { if (b) obj.scale.copy(b); });
        },
        // travel along a polyline [[x,y,z], ...] in the parent's space (a light pulse running down a trunk, a car on a road).
        // One pass takes at least 6 s; opt.speed is in units/s, opt.loop is 'pingpong' (default) or 'loop'.
        along: function (obj, pts, speed, o) {
          o = o || {}; tag(obj, 'along');
          var P = (pts || []).map(function (q) { return new THREE.Vector3(q[0], q[1], q[2]); }), L = [0], i;
          for (i = 1; i < P.length; i++) L.push(L[i - 1] + P[i].distanceTo(P[i - 1]));
          var len = L[L.length - 1];
          if (!(len > 0)) return add(function () {});
          var sp = cap(num(speed, len / 8), len / 6, 'along speed (units/s)'), loop = o.loop === 'loop', d = num(o.phase, 0) * len, dir = 1;
          return add(function (dt) {
            if (mot.holdSpin) return;
            d += dir * sp * dt;
            if (loop) d = ((d % len) + len) % len;
            else if (d > len) { d = 2 * len - d; dir = -1; } else if (d < 0) { d = -d; dir = 1; }
            var k = 1; while (k < P.length - 1 && L[k] < d) k++;
            var u = (d - L[k - 1]) / ((L[k] - L[k - 1]) || 1);
            obj.position.copy(P[k - 1]).lerp(P[k], Math.max(0, Math.min(1, u)));
          });
        },
        // fn(dt, motionTime) runs every frame while motion is on; rest() runs once when motion goes off
        each: function (fn, rest) { return add(fn, rest); }
      },
      tick: function (dt, on) {
        if (!on) { if (was !== false) { was = false; items.forEach(function (i) { if (i.rest) i.rest(); }); } return; }
        was = true; mt += dt;
        if (mot.holdAll) return;   // advance(): only unmanaged scene motion moves
        items.slice().forEach(function (i) { i.f(dt, mt); });
      }
    };
  })();
  api.motion = mot.api;
  api.kit = window.D3KIT ? window.D3KIT(THREE, api) : null;

  // --- cues: the deck's words drive the scene ---
  // data-cue="name" or "name:value" (several, space-separated; value defaults to 1) on any element of a slide, the section
  // included. While a slide shows, each name takes the value of its shown cue element with the highest step (a tie: the
  // later one); a name the slide does not show goes to 0. The scene says what a name does with api.cue(name, fn, {rate}):
  // the engine moves the level linearly toward the value (rate: units per second, default 1.5; at once with motion off)
  // and calls fn(level, target) on every frame while it changes. A name that is no cue but a point (api.point) lights a
  // beacon on that point: a halo and a ring in the accent colour, level 0..1. A new slide's cues wait for its hold.
  var cues = {}, beacons = {}, cueSaid = {};
  api.cue = function (name, fn, o) {
    o = o || {};
    if (!/^[\w.-]+$/.test(name || '') || typeof fn !== 'function') { console.warn('[3deck] api.cue(name, fn(level, target), {rate}): bad arguments'); return null; }
    if (cues[name]) console.warn('[3deck] cue "' + name + '" registered twice; the later one wins');
    var c = cues[name] = { fn: fn, level: 0, target: 0, rate: o.rate > 0 ? +o.rate : 1.5, done: true };
    return { level: function () { return c.level; }, target: function () { return c.target; } };
  };
  var cueToks = function (el) {
    return (el.getAttribute('data-cue') || '').trim().split(/\s+/).filter(Boolean).map(function (t) {
      var m = /^([\w.-]+)(?::(-?\d*\.?\d+))?$/.exec(t);
      return m ? { name: m[1], v: m[2] == null ? 1 : parseFloat(m[2]) } : { bad: t };
    });
  };
  var cueMap = function (k, all) {
    var sl = deck.slides[k], out = {}, best = {};
    if (!sl) return out;
    var els = (sl.hasAttribute('data-cue') ? [sl] : []).concat([].slice.call(sl.querySelectorAll('[data-cue]')));
    els.forEach(function (el) {
      var r = 0, shown = true;
      for (var e = el; e && e !== sl.parentNode; e = e.parentElement) {
        if (e.hasAttribute('data-step')) { r = Math.max(r, e._step || 0); if (!e.classList.contains('shown')) shown = false; }
      }
      if (!shown && !all) return;
      cueToks(el).forEach(function (t) { if (!t.bad && (!(t.name in best) || r >= best[t.name])) { best[t.name] = r; out[t.name] = t.v; } });
    });
    return out;
  };
  var RING = null, BV = new THREE.Vector3();
  var beacon = function (p) {
    RING = RING || radialTex([[0, 0], [0.7, 0], [0.8, 1], [0.9, 0], [1, 0]]);
    var col = new THREE.Color(api.look.accent);
    var halo = api.glow(col, 1, 0), ring = new THREE.Sprite(new THREE.SpriteMaterial({ map: RING, color: col, transparent: true, opacity: 0, depthTest: false, depthWrite: false, fog: false, toneMapped: false }));
    [halo, ring].forEach(function (s) { s.material.depthTest = false; s.renderOrder = 50; s.visible = false; s.userData.d3motion = 'cue'; scene.add(s); });
    return { p: p, halo: halo, ring: ring, level: 0, target: 0 };
  };
  // keep: names in map keep their target and the rest go to 0 (a slide is leaving; the next one waits for its hold)
  var cueSet = function (map, keep) {
    var pts = api.points || {};
    Object.keys(map).forEach(function (n) { if (!cues[n] && pts[n] && !beacons[n]) beacons[n] = beacon(pts[n]); });
    var put = function (c, n, v) { var t = n in map ? v(map[n]) : 0; if (keep && n in map) return; if (c.target !== t) { c.target = t; c.done = false; } };
    Object.keys(cues).forEach(function (n) { put(cues[n], n, function (v) { return v; }); });
    Object.keys(beacons).forEach(function (n) { put(beacons[n], n, function (v) { return Math.max(0, Math.min(1, v)); }); });
    dirty = true;
  };
  var toward = function (c, rate, dt) {
    var s = motion ? rate * dt : Infinity, d = c.target - c.level;
    c.level = Math.abs(d) <= s ? c.target : c.level + (d > 0 ? s : -s);
    c.done = c.level === c.target;
  };
  var cueTick = function (dt) {
    var busy = false;
    Object.keys(cues).forEach(function (n) {
      var c = cues[n];
      if (c.done) return;
      toward(c, c.rate, dt);
      try { c.fn(c.level, c.target); } catch (e) { if (!cueSaid[n]) { cueSaid[n] = 1; console.error('[3deck] cue "' + n + '" failed', e); } c.done = true; }
      busy = true;
    });
    Object.keys(beacons).forEach(function (n) {
      var b = beacons[n];
      if (!b.done) { toward(b, 2.5, dt); busy = true; }
      var on = b.level > 0.002;
      b.halo.visible = b.ring.visible = on;
      if (!on) return;
      var p = b.p;
      if (p.obj) { p.obj.updateWorldMatrix(true, false); BV.copy(p.local || BV.set(0, 0, 0)).applyMatrix4(p.obj.matrixWorld); } else BV.copy(p.v);
      // a steady size on screen at any distance, never smaller than the thing it marks
      var s = Math.max(p.r * 2.6, BV.distanceTo(cam.position) * 0.06);
      b.halo.position.copy(BV); b.ring.position.copy(BV);
      b.halo.scale.set(s * 1.7, s * 1.7, 1); b.ring.scale.set(s, s, 1);
      b.halo.material.opacity = 0.5 * b.level; b.ring.material.opacity = 0.95 * b.level;
    });
    return busy;
  };

  var S;
  try { S = window.D3SCENE(THREE, api) || {}; } catch (e) { console.error('[3deck] scene failed', e); canvas.remove(); return fail('scene error'); }
  // every texture the scene made gets anisotropic filtering and mipmaps: a stripe, a road marking or a window grid seen at a
  // slant otherwise shimmers along its edges as soon as anything moves
  (function () {
    var an = Math.min(8, renderer.capabilities.getMaxAnisotropy ? renderer.capabilities.getMaxAnisotropy() : 1);
    var KEYS = ['map', 'emissiveMap', 'alphaMap', 'roughnessMap', 'metalnessMap', 'bumpMap', 'normalMap', 'aoMap', 'lightMap', 'specularMap'];
    scene.traverse(function (o) {
      var ms = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
      ms.forEach(function (m) { KEYS.forEach(function (k) {
        var t = m[k]; if (!t || !t.isTexture || t.isDataTexture && t.magFilter === THREE.NearestFilter) return;
        if (t.minFilter === THREE.NearestFilter || t.magFilter === THREE.NearestFilter) return;    // a deliberate pixel look (toon ramps)
        if (t.anisotropy < an) { t.anisotropy = an; t.needsUpdate = true; }
        if (t.generateMipmaps === false && t.minFilter === THREE.LinearFilter && !t.isDataTexture) { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; }
      }); });
    });
  })();
  if (typeof S.view !== 'function') { canvas.remove(); return fail('scene has no view()'); }
  if (anchorView) { var sceneView = S.view; S.view = function (a) { return anchorView(a, sceneView); }; }

  // --- camera maths ---
  var cl = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  var ease = function (x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  var norm = function (s) {
    return { x: s.x || 0, y: s.y || 0, z: s.z || 0, d: s.d || 100, yaw: s.yaw || 0, pitch: s.pitch || 0, fx: s.fx == null ? (look.frame || 0.5) : s.fx,
      subject: s.subject || null };
  };
  // Distance moves on a log scale, so a far-to-near move does not rush the last metres.
  var mix = function (a, b, t) {
    var yb = b.yaw;
    while (yb - a.yaw > 180) yb -= 360;
    while (yb - a.yaw < -180) yb += 360;
    return { x: lerp(a.x, b.x, t), y: lerp(a.y, b.y, t), z: lerp(a.z, b.z, t), d: Math.exp(lerp(Math.log(a.d), Math.log(b.d), t)),
      yaw: lerp(a.yaw, yb, t), pitch: lerp(a.pitch, b.pitch, t), fx: lerp(a.fx, b.fx, t) };
  };
  var gap = function (a, b) { return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z); };
  // Default travel: a plain move for short hops; for long hops pull back so both ends stay in frame
  // (the look-at point moves at the same rate as the distance, never ahead of it).
  var travel = function (a, b, t) {
    var e = ease(t), g = gap(a, b), near = Math.min(a.d, b.d);
    if (g < near * 0.6) return mix(a, b, e);
    var s = mix(a, b, e);
    var lift = Math.log(Math.max(a.d, b.d, g * 1.15)) - Math.log(Math.max(a.d, b.d));
    s.d *= Math.exp(Math.max(0, lift) * Math.sin(Math.PI * e));
    return s;
  };
  var durFor = function (a, b) {
    var g = gap(a, b), base = Math.min(a.d, b.d);
    var ang = Math.abs(a.yaw - b.yaw) % 360;
    var k = Math.log2(1 + g / base) + Math.min(ang, 360 - ang) / 120 + Math.abs(Math.log(a.d / b.d)) * 0.35;
    return Math.round(Math.min(2800, Math.max(700, 650 + 520 * k)));
  };

  // --- comfort: how hard a move is on the eye, measured on the path itself (also a scene's own travel()) ---
  // Peak angular speed of the view direction and peak screen flow of the target (screen widths) per unit of eased time;
  // dividing by the duration gives per-second numbers. See references/scene-contract.md ("Travel limits").
  // look.camera picks the pace: 'gentle' (default; for people prone to motion sickness, and so the camera never pulls the
  // eye away from the words) or 'lively'. A move that can't fly within the pace's limits dissolves instead.
  var PACE = { gentle: { ang: 50, tr: 2.5, maxDur: 3600 }, lively: { ang: 60, tr: 3, maxDur: 3200 } }, pace = PACE[look.camera] || PACE.gentle;
  if (look.camera && !PACE[look.camera]) console.warn('[3deck] look.camera must be "gentle" or "lively", not ' + JSON.stringify(look.camera));
  var CMF = { ang: pace.ang, tr: pace.tr, fx: 0.6, maxDur: pace.maxDur, dissolveMs: 600 };   // deg/s, target distances/s, screen widths/s, ms, ms
  var camOf = function (s) {
    var yr = s.yaw * Math.PI / 180, pr = s.pitch * Math.PI / 180;
    return [s.x + s.d * Math.cos(pr) * Math.sin(yr), s.y + s.d * Math.sin(pr), s.z + s.d * Math.cos(pr) * Math.cos(yr)];
  };
  var profile = function (a, b, path) {
    var N = 60, prev = null, o = { ang: 0, tr: 0, fx: 0, pitch: 0 };
    for (var i = 0; i <= N; i++) {
      var s = norm(path(a, b, i / N)), p = camOf(s), dx = s.x - p[0], dy = s.y - p[1], dz = s.z - p[2], dl = Math.hypot(dx, dy, dz) || 1;
      var dir = [dx / dl, dy / dl, dz / dl];
      o.pitch = Math.max(o.pitch, Math.abs(s.pitch));
      if (prev) {
        var dot = Math.max(-1, Math.min(1, dir[0] * prev.dir[0] + dir[1] * prev.dir[1] + dir[2] * prev.dir[2]));
        o.ang = Math.max(o.ang, Math.acos(dot) * 180 / Math.PI * N);
        var df = Math.abs(s.fx - prev.s.fx);
        o.tr = Math.max(o.tr, Math.hypot(p[0] - prev.p[0], p[1] - prev.p[1], p[2] - prev.p[2]) / Math.max(1, Math.min(s.d, prev.s.d)) * N);
        o.fx = Math.max(o.fx, df * N);
      }
      prev = { s: s, dir: dir, p: p };
    }
    return o;
  };
  // A scene's travel must start on one view and end exactly on the next. If it does not (a clamp inside it, say), the
  // camera would snap at the end of the move; so near both ends the gap is blended away, and the scene is told once.
  var endWarned = {};
  var pathOf = function () {
    if (!S.travel) return travel;
    return function (x, y, t) {
      var p = S.travel(x, y, t, travel) || travel(x, y, t);
      var end = t < 0.5 ? x : y, u = t < 0.5 ? 1 - t / 0.15 : (t - 0.85) / 0.15;
      u = u < 0 ? 0 : u > 1 ? 1 : u; u = u * u * (3 - 2 * u);
      if (!u) return p;
      var gap = Math.abs(p.d - end.d) / Math.max(end.d, 0.01) + Math.hypot(p.x - end.x, p.y - end.y, p.z - end.z) / Math.max(end.d, 0.01);
      if ((t === 0 || t === 1) && gap > 0.02) {
        var key = [end.x, end.y, end.z, end.d].map(function (v) { return v.toFixed(2); }).join();
        if (!endWarned[key]) { endWarned[key] = 1; console.warn('[3deck] travel(a, b, ' + t + ') is not on the view it should ' + (t ? 'end' : 'start') + ' on (d ' + p.d.toFixed(2) + ' vs ' + end.d.toFixed(2) + '); the engine blends the gap away near the ends, but fix travel() (a clamp on d or a lift that does not return to 0)'); }
      }
      var dy = end.yaw - p.yaw; while (dy > 180) dy -= 360; while (dy < -180) dy += 360;
      var r = Object.assign({}, p);
      ['x', 'y', 'z', 'd', 'pitch', 'fx'].forEach(function (k) { if (p[k] != null && end[k] != null) r[k] = p[k] + (end[k] - p[k]) * u; });
      r.yaw = p.yaw + dy * u;
      return r;
    };
  };
  // the duration of a move: the old distance-based one, stretched until both comfort limits hold; null = too far to fly (dissolve)
  var moveDur = function (a, b, path) {
    var base = durFor(a, b), pr = profile(a, b, path || pathOf());
    var need = Math.max(pr.ang / CMF.ang, pr.tr / CMF.tr, pr.fx / CMF.fx) * 1000;
    var dur = Math.round(Math.max(base, need));
    return { dur: dur > CMF.maxDur ? null : dur, base: base, need: Math.round(need), prof: pr };
  };

  var PV = new THREE.Vector3();
  var cur = norm(S.view(at[deck.index()] || at[0]));
  var apply = function (s) {
    var yr = s.yaw * Math.PI / 180, pr = s.pitch * Math.PI / 180;
    cam.position.set(s.x + s.d * Math.cos(pr) * Math.sin(yr), s.y + s.d * Math.sin(pr), s.z + s.d * Math.cos(pr) * Math.cos(yr));
    PV.set(s.x, s.y, s.z);
    cam.lookAt(PV);
    // shift the picture so the target lands at fx across the stage
    cam.setViewOffset(W, H, (0.5 - s.fx) * SW, 0, W, H);
    cur = s;
  };

  // --- the loop: render while something moves, idle otherwise ---
  var job = null, frozen = null, dirty = true, clock = 0, last = 0, raf = 0, driftOn = true;
  var drift = function (s) {
    // only the lively camera drifts at rest. A drift of a fraction of a degree moves every edge about a pixel a second, and
    // fine edges (wires, window grids, stripes) visibly crawl; the gentle camera stands still once it has arrived
    if (!motion || !driftOn || job || frozen || pace !== PACE.lively) return Object.assign({}, s);
    var o = Object.assign({}, s);
    o.yaw += Math.sin(clock * 0.11) * 0.6;
    o.pitch += Math.sin(clock * 0.07 + 1) * 0.25;
    return o;
  };
  var frames = [];
  var tick = function (now) {
    raf = requestAnimationFrame(tick);
    if (document.hidden) { last = 0; return; }
    var dt = last ? Math.min(0.1, (now - last) / 1000) : 0;
    last = now; clock += dt;
    frames.push(now);
    if (frames.length > 240) frames.shift();
    var moving = false;
    if (frozen) apply(frozen);
    else if (job) {
      var t = prog = cl((now - job.t0) / job.dur);
      apply(norm(job.path(job.a, job.b, t)));
      if (job.dis) canvas.style.opacity = t < DIS ? 1 - t / DIS : (t - DIS) / (1 - DIS);   // fade out, jump, fade in
      if (t >= 1) { var done = job.b; job = null; apply(done); canvas.style.opacity = ''; }
      moving = true;
    }
    mot.tick(dt, motion);
    var anim = S.tick ? S.tick(dt, clock, cur, !!job) : false;
    if (!frozen && !job && motion) {
      var s = drift(cur.base || cur);
      s.base = cur.base || cur;
      apply(s); moving = true;
    }
    if (cueTick(dt)) anim = true;
    if (api.onFrame) for (var f = 0; f < api.onFrame.length; f++) if (api.onFrame[f](dt, cur, !!job, prog)) anim = true;
    if (moving || anim || dirty) {
      if (api.beforeRender) for (var r = 0; r < api.beforeRender.length; r++) api.beforeRender[r](renderer, scene, cam);
      present(); opaque(); dirty = false;
    }
    if (job) shadeAt = -1;
    else if (shadeAt !== deck.index()) { shadeAt = deck.index(); shadeArrive(shadeAt); }
  };
  // --- bloom: in the glow style on a dark background (or when a scene sets api.bloom = { strength, threshold }) bright coloured lines and lights
  // bleed a soft halo, as they do to the eye in the dark. The scene is drawn to the screen as always; a copy of that picture
  // is blurred down a chain of half-size targets and back up (dual filter), and only the halo is added on top, so nothing
  // else in the picture changes. api.bloom = null turns it off. WebGL 2 only.
  var BL = null, V0 = new THREE.Vector2(), QS = new THREE.Scene(), QC = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), QM = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  QM.frustumCulled = false; QS.add(QM);
  var fx = function (body, o) {
    return new THREE.ShaderMaterial(Object.assign({ uniforms: { t: { value: null }, h: { value: new THREE.Vector2() }, th: { value: 0.5 }, k: { value: 0.45 } },
      depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: 'uniform sampler2D t; uniform vec2 h; uniform float th, k; varying vec2 vUv; vec3 s(vec2 d){ return texture2D(t, vUv + d * h).rgb; }\n' + body }, o));
  };
  var bloomOf = function () {
    var c = scene.background && scene.background.isColor ? scene.background : BG;
    var b = api.bloom === undefined ? (api.kit && api.kit.style === 'glow' && c.r + c.g + c.b < 0.3 ? {} : null) : api.bloom;
    return b && renderer.capabilities.isWebGL2 ? b : null;
  };
  var present = function () {
    renderer.render(scene, cam);
    var b = bloomOf(), i;
    if (!b) return;
    var w = renderer.domElement.width, h = renderer.domElement.height, N = 4, X = '(s(vec2(-1.)) + s(vec2(1.)) + s(vec2(-1., 1.)) + s(vec2(1., -1.)))';
    if (!BL) BL = { m: {
      // what glows is bright and coloured: an accent line or a lamp, more than a white figure or a grey moon in sunlight
      hi: fx('void main(){ vec3 c = ' + X + ' * 0.25; float m = max(c.r, max(c.g, c.b)), n = min(c.r, min(c.g, c.b));' +
        ' gl_FragColor = vec4(c * smoothstep(th, th + 0.3, m) * (0.1 + 0.9 * (m - n) / max(m, 1e-4)), 1.0); }'),
      dn: fx('void main(){ gl_FragColor = vec4((s(vec2(0.)) * 4.0 + ' + X + ') / 8.0, 1.0); }'),
      up: fx('void main(){ gl_FragColor = vec4((s(vec2(-2., 0.)) + s(vec2(2., 0.)) + s(vec2(0., -2.)) + s(vec2(0., 2.)) + 2.0 * ' + X + ') / 12.0, 1.0); }',
        { transparent: true, blending: THREE.AdditiveBlending }),
      out: fx('void main(){ gl_FragColor = vec4(k * texture2D(t, vUv).rgb, 1.0); }', { transparent: true, blending: THREE.AdditiveBlending })
    } };
    if (BL.w !== w || BL.h !== h) {
      (BL.all || []).forEach(function (t) { t.dispose(); });
      BL.w = w; BL.h = h; BL.mip = [];
      for (i = 0; i < N; i++) BL.mip.push(new THREE.WebGLRenderTarget(Math.max(1, w >> (i + 1)), Math.max(1, h >> (i + 1)), { type: THREE.HalfFloatType }));
      BL.all = [BL.fb = new THREE.FramebufferTexture(w, h, THREE.RGBAFormat)].concat(BL.mip);
    }
    var M = BL.m, run = function (m, tex, tw, th, dst) { m.uniforms.t.value = tex; m.uniforms.h.value.set(0.5 / tw, 0.5 / th); QM.material = m; renderer.setRenderTarget(dst); renderer.render(QS, QC); };
    renderer.copyFramebufferToTexture(V0, BL.fb);
    M.hi.uniforms.th.value = b.threshold == null ? 0.55 : b.threshold;
    run(M.hi, BL.fb, w, h, BL.mip[0]);
    for (i = 1; i < N; i++) run(M.dn, BL.mip[i - 1].texture, BL.mip[i - 1].width, BL.mip[i - 1].height, BL.mip[i]);
    var ac = renderer.autoClear; renderer.autoClear = false;
    for (i = N - 2; i >= 0; i--) run(M.up, BL.mip[i + 1].texture, BL.mip[i + 1].width, BL.mip[i + 1].height, BL.mip[i]);
    M.out.uniforms.k.value = b.strength == null ? 0.5 : b.strength;
    run(M.out, BL.mip[0].texture, BL.mip[0].width, BL.mip[0].height, null);
    renderer.autoClear = ac;
  };
  // The context has alpha only so the occlusion pass (anchor.js) can leave holes; the picture itself is opaque everywhere.
  var CC = new THREE.Color();
  var opaque = function () {
    var gl = renderer.getContext();
    gl.colorMask(false, false, false, true); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.colorMask(true, true, true, true);
    renderer.getClearColor(CC); gl.clearColor(CC.r, CC.g, CC.b, renderer.getClearAlpha());
  };

  // A move that would need more than CMF.maxDur at the comfort limits does not fly: the picture fades to the background
  // (250 ms), jumps, and fades in (350 ms) with a small push-in.
  var DIS = 250 / CMF.dissolveMs;
  var disPath = function (x, y, t) {
    if (t < DIS) return x;
    var r = Object.assign({}, y), u = (t - DIS) / (1 - DIS);
    r.d = y.d * (1 + 0.04 * (1 - u) * (1 - u));
    return r;
  };
  var goTo = function (k, dur, dis) {
    var b = norm(S.view(at[k]));
    var a = cur.base || cur;
    canvas.style.opacity = '';
    if (!motion || !dur) { job = null; prog = 1; apply(b); dirty = true; return 0; }
    var path = dis ? disPath : pathOf();
    job = { a: a, b: b, t0: performance.now(), dur: dur, path: path, dis: !!dis }; prog = 0;
    return dur;
  };

  document.addEventListener('deck:before', function (e) {
    var d = e.detail;
    if (frozen) return;
    var b = norm(S.view(at[d.to]));
    var mv = d.from === d.to ? { dur: 0 } : moveDur(cur.base || cur, b), dis = mv.dur == null, dur = dis ? CMF.dissolveMs : mv.dur;
    goTo(d.to, dur, dis);
    // the slide's text waits until the camera has mostly arrived, so the eye is not pulled two ways
    if (dur) d.hold = Math.max(d.hold || 0, Math.round(dur * (dis ? 0.6 : 0.75)));
    hud(d.to);
  });
  // cues (after the listener above, which sets the hold): names the next slide does not use fade now, its own wait for the hold
  var cueTok = 0;
  document.addEventListener('deck:before', function (e) {
    var d = e.detail, tok = ++cueTok;
    unfocus();
    cueSet(cueMap(d.to, true), true);
    setTimeout(function () { if (tok === cueTok) cueSet(withFocus(cueMap(deck.index(), false))); }, reduce ? 0 : d.hold || 0);
  });
  document.addEventListener('deck:step', function () { unfocus(); ++cueTok; cueSet(cueMap(deck.index(), false)); });
  // a press while the page was still arriving (runtime.js deck:land): the camera cuts to the end of the move and the cues come on now
  document.addEventListener('deck:land', function () {
    if (frozen) return;
    if (job) { var b = job.b; job = null; prog = 1; canvas.style.opacity = ''; apply(b); }
    ++cueTok;
    cueSet(withFocus(cueMap(deck.index(), false)));
    dirty = true;
  });

  // --- focus: the words and the scene answer each other ---
  // Linked: a page element with a data-cue the scene knows (a cue or a point), and every data row of a chart (its mark in the
  // chart is where the pointer goes). Hovering a linked element, or the scene near its point (its data-at point, else the first
  // of its cue names that is a point), focuses it: its cues take its values, the names of the slide's other cue elements go to
  // 0 (those on its ancestors keep theirs), a chart row becomes the current row, and the slide's other linked elements step
  // back (.d3-focusing on the slide, .d3-focus on the element). A click pins the focus; a click on nothing, a page turn or a
  // step lets it go. Touch: a tap pins. Only what is shown on the active slide takes part.
  var focus = { hover: null, pin: null, el: null }, linkDone = false;
  var shownIn = function (el, sl) {
    for (var e = el; e && e !== sl.parentNode; e = e.parentElement) if (e.hasAttribute('data-step') && !e.classList.contains('shown')) return false;
    return true;
  };
  var markLinked = function () {
    linkDone = true;
    var pts = api.points || {};
    deck.slides.forEach(function (sl) {
      [].slice.call(sl.querySelectorAll('[data-cue]')).forEach(function (el) {
        if (cueToks(el).some(function (t) { return !t.bad && (cues[t.name] || pts[t.name]); })) el.classList.add('d3-linked');
      });
      [].slice.call(sl.querySelectorAll('.d3-chart-on table[data-chart] tr')).forEach(function (tr) { if (tr.querySelector('td')) tr.classList.add('d3-linked'); });
    });
  };
  var linkedEls = function (k) {
    var sl = deck.slides[k];
    if (!sl) return [];
    if (!linkDone) markLinked();
    return [].slice.call(sl.querySelectorAll('.d3-linked')).filter(function (el) { return shownIn(el, sl); });
  };
  var pickPt = function (el) {
    var pts = api.points || {}, a = el.getAttribute('data-at');
    if (a && pts[a]) return pts[a];
    var t = cueToks(el).filter(function (t) { return !t.bad && pts[t.name]; })[0];
    return t ? pts[t.name] : null;
  };
  // the cue map with the focus applied: the focused element's names over its ancestors', every other name 0
  var withFocus = function (map) {
    var f = focus.el, sl = deck.slides[deck.index()];
    if (!f || !sl || !sl.contains(f) || !f.hasAttribute('data-cue')) return map;
    var chain = [], out = {};
    for (var e = f; e && e !== sl.parentNode; e = e.parentElement) if (e.hasAttribute('data-cue')) chain.unshift(e);
    chain.forEach(function (e) { cueToks(e).forEach(function (t) { if (!t.bad) out[t.name] = t.v; }); });
    return out;
  };
  var showFocus = function () {
    var el = focus.hover || focus.pin;
    if (el === focus.el) return false;
    if (focus.el) focus.el.classList.remove('d3-focus');
    focus.el = el;
    deck.slides.forEach(function (s) { s.classList.toggle('d3-focusing', !!el && s.contains(el)); });
    if (el) el.classList.add('d3-focus');
    return true;
  };
  var applyFocus = function () { if (showFocus()) { ++cueTok; cueSet(withFocus(cueMap(deck.index(), false))); } };
  function unfocus() { focus.hover = focus.pin = null; showFocus(); root.classList.remove('d3-pick'); }
  var pageTarget = function (t) {
    var sl = deck.slides[deck.index()];
    if (!t || !t.closest || !sl || !sl.contains(t)) return null;
    var mk = t.closest('.d3-mk'), el = mk && mk._tr ? mk._tr : t.closest('[data-cue]');
    return el && el !== sl && el.classList.contains('d3-linked') && shownIn(el, sl) ? el : null;
  };
  // the pointer is on the scene: on the slide's empty space, the page around the stage or the canvas
  var bare = function (t) { return t === deck.slides[deck.index()] || t === document.body || t === root || t === canvas || (t && t.id === 'stage'); };
  var PV = new THREE.Vector3();
  var where = function (p) {
    if (p.obj) { p.obj.updateWorldMatrix(true, false); PV.copy(p.local || PV.set(0, 0, 0)).applyMatrix4(p.obj.matrixWorld); } else PV.copy(p.v);
    var dist = PV.distanceTo(cam.position);
    PV.project(cam);
    if (PV.z > 1 || PV.z < -1) return null;
    // the pick radius: the pinned thing's size on screen, at least a finger's width
    var rpx = p.r / (dist * Math.tan(cam.fov * Math.PI / 360)) * H / 2;
    return { x: (PV.x + 1) / 2 * W, y: (1 - PV.y) / 2 * H, r: Math.max(28, Math.min(120, rpx * 1.2)) };
  };
  var scenePick = function (x, y) {
    if (job) return null;
    var best = null, bd = Infinity;
    linkedEls(deck.index()).forEach(function (el) {
      var p = pickPt(el), s = p && where(p);
      if (!s) return;
      var d = Math.hypot(x - s.x, y - s.y);
      if (d < s.r && d < bd) { bd = d; best = el; }
    });
    return best;
  };
  var hoverAt = function (t, x, y) {
    var el = pageTarget(t), sc = null;
    if (!el && bare(t)) el = sc = scenePick(x, y);
    root.classList.toggle('d3-pick', !!sc);
    if (el !== focus.hover) { focus.hover = el; applyFocus(); }
  };
  var lastMove = null, moveRaf = 0;
  document.addEventListener('pointermove', function (e) {
    if (e.pointerType === 'touch') return;
    lastMove = e;
    if (!moveRaf) moveRaf = requestAnimationFrame(function () { moveRaf = 0; hoverAt(lastMove.target, lastMove.clientX, lastMove.clientY); });
  }, { passive: true });
  root.addEventListener('mouseleave', function () { focus.hover = null; root.classList.remove('d3-pick'); applyFocus(); });
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (t && t.closest && t.closest('button, a, input, select, textarea, label, img, #d3-ui, #d3-toc, #d3-lb')) return;
    var el = pageTarget(t);
    if (!el && bare(t)) el = scenePick(e.clientX, e.clientY);
    focus.pin = el && el !== focus.pin ? el : null;
    applyFocus();
  });

  // --- HUD: which zone we are in ---
  var rail = document.createElement('div');
  rail.id = 'd3-rail';
  rail.setAttribute('data-3deck', '');
  rail.setAttribute('aria-hidden', 'true');
  rail.innerHTML = api.zones.slice().reverse().map(function (z) {
    return '<i data-z="' + z.index + '"><b></b><span></span></i>';
  }).join('');
  [].slice.call(rail.querySelectorAll('span')).forEach(function (sp, k) { sp.textContent = api.zones[api.zones.length - 1 - k].label; });
  if (api.zones.length && cfg.rail !== false) document.body.appendChild(rail);
  var hud = function (k) {
    var a = at[k];
    rail.classList.toggle('off', !a || a.kind !== 'page' || a.zone < 0);
    [].slice.call(rail.children).forEach(function (el) { el.classList.toggle('on', a && +el.getAttribute('data-z') === a.zone); });
  };

  // --- M: motion on/off ---
  document.addEventListener('keydown', function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === 'm' || e.key === 'M') {
      motion = !motion;
      if (!motion && job) { var b = job.b; job = null; apply(b); }
      root.classList.toggle('d3-still', !motion);
      dirty = true;
      deck.toast(motion ? deck.t.on : deck.t.off);
    }
  });

  window.addEventListener('resize', size);
  size();
  apply(cur);
  root.classList.add('has3d');
  raf = requestAnimationFrame(tick);

  // --- hooks for verify.mjs and for screenshots ---
  window.__3deck = {
    ok: true,
    v: 8,   // engine hook level; verify.mjs refuses a build whose engine is older than it expects (bump with every new hook it uses)
    at: at,
    zones: api.zones,
    cuts: !!S.cuts,   // the scene hops between separate places on purpose (verify.mjs comfort does not count its dissolves against it)
    // verify.mjs cue: the names a scene registered, the points it pinned, and every cue's level now
    cues: function () { var lv = {}, tg = {}; Object.keys(cues).forEach(function (n) { lv[n] = cues[n].level; tg[n] = cues[n].target; }); Object.keys(beacons).forEach(function (n) { lv[n] = beacons[n].level; tg[n] = beacons[n].target; }); return { cues: Object.keys(cues), points: Object.keys(api.points || {}), level: lv, target: tg }; },
    // verify.mjs focus: the active slide's linked elements (shown ones), where each is picked in the scene, and the focused one
    links: function () {
      return linkedEls(deck.index()).map(function (el, i) {
        var p = pickPt(el), s = p && !job ? where(p) : null, mk = null;
        if (el.tagName === 'TR') [].slice.call(document.querySelectorAll('.d3-mk')).forEach(function (m) { if (m._tr === el) mk = m; });
        var r = (mk ? mk.querySelector('.d3-hit') || mk : el).getBoundingClientRect(), hitAt = null, sc = null;
        // where the pointer reaches it: the first point of a 5x5 grid over its box that lands on it
        for (var gy = 0; gy < 5 && !hitAt; gy++) for (var gx = 0; gx < 5 && !hitAt; gx++) {
          var x = r.left + r.width * (gx * 2 + 1) / 10, y = r.top + r.height * [2, 1, 3, 0, 4][gy] * 2 / 10 + r.height / 10;
          if (pageTarget(document.elementFromPoint(x, y)) === el) hitAt = [Math.round(x), Math.round(y)];
        }
        if (s) { var under = document.elementFromPoint(s.x, s.y); sc = bare(under) ? 'scene' : pageTarget(under) === el ? 'self' : 'covered'; }
        return { i: i, tag: el.tagName.toLowerCase(), cue: el.getAttribute('data-cue') || '', text: (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40),
          box: [r.left, r.top, r.width, r.height], hit: hitAt, pick: s ? [Math.round(s.x), Math.round(s.y), Math.round(s.r)] : null, under: sc, focus: el === focus.el };
      });
    },
    state: function () { return { ok: true, moving: !!job, frozen: !!frozen, index: deck.index(), cam: cur.base || cur }; },
    view: function (k) { return norm(S.view(at[k])); },
    // freeze the camera part-way between two slides' views (t: 0..1), for filmstrips
    seek: function (from, to, t) {
      var a = norm(S.view(at[from])), b = norm(S.view(at[to]));
      // the same path a page turn plays (pathOf: a scene's travel, its ends blended onto the views), so a check sees what plays
      var path = pathOf();
      // a move too far to fly dissolves when played (see goTo): the camera jumps and never shows the space between, so the
      // frozen frame jumps too; a check that sampled the flight would judge a path nobody sees
      if (from !== to && moveDur(a, b).dur == null) path = disPath;
      job = null; prog = t; frozen = norm(path(a, b, t)); dirty = true; shadeAt = -1;
      return durFor(a, b);
    },
    // verify.mjs depth: faces that fight for the same depth (z-fighting) flicker as the camera moves. Render the current view
    // twice with different near planes (x/y projection unchanged, only the depth mapping moves) and compare: a pixel that
    // changes was decided by depth rounding. Returns the changed share, the biggest patch, its centre on screen and the
    // objects under that centre (the two that overlap).
    zfight: function (withGrid) {
      var gl = renderer.getContext(), W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, n0 = cam.near;
      var read = function (nr) { cam.near = nr; cam.updateProjectionMatrix(); renderer.render(scene, cam); var px = new Uint8Array(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; };
      var A = read(n0), B = read(n0 * 1.05);
      cam.near = n0; cam.updateProjectionMatrix(); dirty = true;
      var C = 8, gw = Math.ceil(W / C), gh = Math.ceil(H / C), g = new Uint16Array(gw * gh), changed = 0;
      for (var y = 0; y < H; y++) for (var x = 0; x < W; x++) {
        var i = (y * W + x) * 4, d = Math.abs(A[i] - B[i]) + Math.abs(A[i + 1] - B[i + 1]) + Math.abs(A[i + 2] - B[i + 2]);
        if (d > 24) { changed++; g[((H - 1 - y) / C | 0) * gw + (x / C | 0)]++; }
      }
      // patches: 4-connected 8x8 cells with at least 12 changed pixels. Where two faces simply cross (a post in water) the
      // crossing line is 1 px wide and stays under that; a face on a face, or a shallow crossing that crawls, goes over it
      var seen = new Uint8Array(g.length), patches = [];
      for (var c0 = 0; c0 < g.length; c0++) {
        if (g[c0] < 12 || seen[c0]) continue;
        var st = [c0], n = 0, sx = 0, sy = 0; seen[c0] = 1;
        while (st.length) { var j = st.pop(), cx = j % gw, cy = j / gw | 0; n += g[j]; sx += cx * g[j]; sy += cy * g[j];
          [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(function (dd) { var xx = cx + dd[0], yy = cy + dd[1]; if (xx < 0 || yy < 0 || xx >= gw || yy >= gh) return; var q = yy * gw + xx; if (g[q] >= 12 && !seen[q]) { seen[q] = 1; st.push(q); } }); }
        patches.push({ px: n, x: (sx / n + 0.5) * C / W, y: (sy / n + 0.5) * C / H });
      }
      patches.sort(function (a, b) { return b.px - a.px; });
      var rc = new THREE.Raycaster();
      patches = patches.slice(0, 4).map(function (p) {
        rc.setFromCamera(new THREE.Vector2(p.x * 2 - 1, 1 - p.y * 2), cam);
        var hs = rc.intersectObjects(scene.children, true).filter(function (h) { return h.object.visible && h.object.isMesh; });
        var near = hs.filter(function (h) { return h.distance - hs[0].distance < 0.05; }).slice(0, 3);
        return { share: p.px / (W * H), x: +p.x.toFixed(3), y: +p.y.toFixed(3), hits: near.map(function (h) { var m = h.object.material; return { name: h.object.name || (h.object.parent && h.object.parent.name) || h.object.type, color: m && m.color ? '#' + m.color.getHexString() : '', at: [h.point.x, h.point.y, h.point.z].map(function (v) { return +v.toFixed(2); }) }; }) };
      });
      return { share: changed / (W * H), patches: patches, grid: withGrid ? { w: gw, h: gh, g: Array.from(g) } : undefined };
    },
    // verify.mjs contrast: signs of the scene whose lettering shows behind these words. boxes: [{x0, y0, x1, y1}], 0..1 of the
    // screen. Returns, per box, null or { text, share }: the sign seen behind most of its sample points, and their share.
    signsBehind: function (boxes) {
      var rc = new THREE.Raycaster(), signs = [], solid = [], NX = 32, NY = 3;
      var textOf = function (o) { var m = o.material; return m && m.map && m.map.userData && m.map.userData.sign; };
      scene.updateMatrixWorld();
      (function walk(o) {
        if (!o.visible) return;
        if (o.isMesh) { var m = o.material; if (textOf(o)) signs.push(o); if (Array.isArray(m) || !m.transparent || m.opacity > 0.6 && m.depthWrite) solid.push(o); }
        o.children.forEach(walk);
      })(scene);
      return boxes.map(function (b) {
        var n = {}, top = null;
        for (var j = 0; j < NY; j++) for (var i = 0; i < NX; i++) {
          rc.setFromCamera(new THREE.Vector2((b.x0 + (b.x1 - b.x0) * (i + 0.5) / NX) * 2 - 1, 1 - (b.y0 + (b.y1 - b.y0) * (j + 0.5) / NY) * 2), cam);
          rc.far = cam.far;
          var h = rc.intersectObjects(signs, false)[0]; if (!h) continue;
          rc.far = h.distance - 0.02;   // anything solid in front of the sign hides it
          if (rc.intersectObjects(solid, false).length) continue;
          var t = textOf(h.object); n[t] = (n[t] || 0) + 1;
        }
        Object.keys(n).forEach(function (t) { if (!top || n[t] > n[top]) top = t; });
        return top && { text: top, share: n[top] / (NX * NY) };
      });
    },
    // idle camera drift on/off (the scene's tick keeps running); verify.mjs turns it off to measure ambient motion
    // verify.mjs calm: watch every visible object's own transform for `ms` and report the ones that move on screen.
    // Objects under api.motion / kit.walkPath (userData.d3motion) are skipped. Resolves to [{id, name, kind, px, share, cx, cy, deg, move, size}].
    audit: function (ms, n) {
      n = n || 11; ms = ms || 2400;
      var items = [];
      var walk = function (o, mg) {
        if (!o.visible) return;
        if (o.userData && o.userData.d3motion) mg = true;
        if (!mg && o !== scene) items.push({ o: o, loc: [], wm: [] });
        for (var i = 0; i < o.children.length; i++) walk(o.children[i], mg);
      };
      walk(scene, false);
      return new Promise(function (resolve) {
        var k = 0;
        var take = function () {
          scene.updateMatrixWorld();
          items.forEach(function (it) {
            var o = it.o;
            it.loc.push([o.position.x, o.position.y, o.position.z, o.rotation.x, o.rotation.y, o.rotation.z, o.scale.x, o.scale.y, o.scale.z]);
            it.wm.push(o.matrixWorld.toArray());
          });
          if (++k < n) setTimeout(take, ms / (n - 1) * (0.7 + 0.6 * ((k * 7) % 5) / 4)); else resolve(finish());
        };
        var range = function (it, c) { var lo = 1e9, hi = -1e9; it.loc.forEach(function (l) { lo = Math.min(lo, l[c]); hi = Math.max(hi, l[c]); }); return hi - lo; };
        var mono = function (it, c) { var up = 0, dn = 0; for (var i = 1; i < it.loc.length; i++) { var d = it.loc[i][c] - it.loc[i - 1][c]; if (d > 1e-6) up++; else if (d < -1e-6) dn++; } return up === 0 || dn === 0; };
        var nameOf = function (o) {
          if (o.name) return o.name;
          var g = null; o.traverse(function (c) { if (!g && c.geometry) g = c.geometry.type.replace('BufferGeometry', '') || 'geometry'; });
          var p = o.parent; while (p && !p.name && p.parent) p = p.parent;
          return (g || o.type) + (p && p.name ? ' in ' + p.name : (o.parent && o.parent !== scene ? ' in a group' : ''));
        };
        var finish = function () {
          cam.updateMatrixWorld();
          var out = [], Mi = new THREE.Matrix4(), V = new THREE.Vector3(), Wv = new THREE.Vector3();
          items.forEach(function (it) {
            var rot = Math.max(range(it, 3), range(it, 4), range(it, 5)), pos = Math.max(range(it, 0), range(it, 1), range(it, 2)), sc = Math.max(range(it, 6), range(it, 7), range(it, 8));
            if (rot < 5e-4 && pos < 2e-3 && sc < 5e-4) return;
            var box = new THREE.Box3().setFromObject(it.o);
            if (box.isEmpty()) return;
            var size = box.getSize(new THREE.Vector3()).length() || 1;
            Mi.fromArray(it.wm[it.wm.length - 1]).invert();
            var cs = [], q;
            for (q = 0; q < 8; q++) cs.push(new THREE.Vector3(q & 1 ? box.max.x : box.min.x, q & 2 ? box.max.y : box.min.y, q & 4 ? box.max.z : box.min.z));
            var lo = cs.map(function () { return [1e9, 1e9]; }), hi = cs.map(function () { return [-1e9, -1e9]; });
            var bx0 = 1e9, by0 = 1e9, bx1 = -1e9, by1 = -1e9, behind = false;
            it.wm.forEach(function (wm, i) {
              var T = new THREE.Matrix4().fromArray(wm).multiply(Mi);
              cs.forEach(function (c, j) {
                Wv.copy(c).applyMatrix4(T);
                if (V.copy(Wv).applyMatrix4(cam.matrixWorldInverse).z >= 0) { behind = true; return; }
                V.copy(Wv).project(cam);
                var x = (V.x + 1) / 2 * W, y = (1 - V.y) / 2 * H;
                lo[j][0] = Math.min(lo[j][0], x); hi[j][0] = Math.max(hi[j][0], x); lo[j][1] = Math.min(lo[j][1], y); hi[j][1] = Math.max(hi[j][1], y);
                if (i === it.wm.length - 1) { bx0 = Math.min(bx0, x); bx1 = Math.max(bx1, x); by0 = Math.min(by0, y); by1 = Math.max(by1, y); }
              });
            });
            if (behind || bx1 < 0 || by1 < 0 || bx0 > W || by0 > H) return;
            var px = 0;
            lo.forEach(function (l, j) { px = Math.max(px, Math.hypot(hi[j][0] - l[0], hi[j][1] - l[1])); });
            var vis = Math.max(0, Math.min(W, bx1) - Math.max(0, bx0)) * Math.max(0, Math.min(H, by1) - Math.max(0, by0));
            var kind;
            if (sc * size > Math.max(pos, rot * size / 2)) kind = 'breathe';
            else if (pos >= rot * size / 2) kind = (range(it, 1) > 3 * Math.max(range(it, 0), range(it, 2)) ? 'bob' : 'travel');
            else kind = (rot > 0.3 && mono(it, 3) && mono(it, 4) && mono(it, 5)) ? 'turn' : 'sway';   // 'turn': one direction over the window, which may be half a swing
            var ctr = box.getCenter(new THREE.Vector3()), r1 = function (v) { return Math.round(v * 10) / 10; };
            out.push({ id: it.o.uuid, name: nameOf(it.o), at: [r1(ctr.x), r1(ctr.y), r1(ctr.z)], kind: kind, px: Math.round(px * 10) / 10, share: vis / (W * H), cx: (bx0 + bx1) / 2 / W, cy: (by0 + by1) / 2 / H,
              deg: Math.round(rot * 180 / Math.PI * 10) / 10, move: Math.round(pos * 100) / 100, size: Math.round(size * 10) / 10 });
          });
          out.sort(function (a, b) { return b.px - a.px; });
          return out;
        };
        take();
      });
    },
    // verify.mjs comfort: what the engine would do for the move from slide `from` to slide `to`
    comfort: function (from, to) {
      var a = norm(S.view(at[from])), b = norm(S.view(at[to])), m = moveDur(a, b);
      var p = m.prof, d = m.dur == null ? CMF.dissolveMs : m.dur;
      return { dissolve: m.dur == null, dur: d, base: m.base, need: m.need, ang: Math.round(p.ang / (d / 1000) * 10) / 10, tr: Math.round(p.tr / (d / 1000) * 100) / 100,
        fx: Math.round(p.fx / (d / 1000) * 100) / 100, pitch: Math.round(p.pitch), limits: { ang: CMF.ang, tr: CMF.tr, fx: CMF.fx, maxDur: CMF.maxDur },
        rawAng: Math.round(p.ang), rawTr: Math.round(p.tr * 100) / 100 };
    },
    // verify.mjs calm part C: move the scene clock on by `sec` at once, in 0.25 s steps (scene ticks integrate dt), with all
    // api.motion frozen and every object's own transform put back after each step (calm part A audits transforms), so only
    // shader / uniform motion advances. The camera does not move. Returns the clock.
    advance: function (sec) {
      var n = Math.max(1, Math.ceil(sec / 0.25)), dt = sec / n, keep = [];
      scene.traverse(function (o) { if (o.matrixAutoUpdate) keep.push([o, o.position.x, o.position.y, o.position.z, o.rotation.x, o.rotation.y, o.rotation.z, o.scale.x, o.scale.y, o.scale.z]); });
      mot.holdAll = true;
      try {
        for (var i = 0; i < n; i++) {
          clock += dt; if (S.tick) S.tick(dt, clock, cur, false);
          for (var k = 0; k < keep.length; k++) { var q = keep[k], o = q[0]; o.position.set(q[1], q[2], q[3]); o.rotation.set(q[4], q[5], q[6]); o.scale.set(q[7], q[8], q[9]); }
        }
      }
      finally { mot.holdAll = false; }
      dirty = true;
      return clock;
    },
    // freeze (true) or release (false) every api.motion.spin and along; sway, bob, pulse, shader motion keep running
    freezeSpin: function (on) { mot.holdSpin = !!on; dirty = true; return mot.holdSpin; },
    drift: function (on) { driftOn = !!on; dirty = true; return driftOn; },
    // the active view's subject as a screen rect in CSS px {x,y,w,h}, or null (no subject, or behind the camera)
    subject: function () {
      var sb = (cur.base || cur).subject || cur.subject || norm(S.view(at[deck.index()])).subject;
      if (!sb) return null;
      cam.updateMatrixWorld();
      var c = new THREE.Vector3(sb.x || 0, sb.y || 0, sb.z || 0), r = sb.r || 0;
      var side = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0).multiplyScalar(r).add(c);
      var v = c.clone().applyMatrix4(cam.matrixWorldInverse);
      if (v.z >= 0) return null;
      var a = c.clone().project(cam), b = side.project(cam);
      var cx = (a.x + 1) / 2 * W, cy = (1 - a.y) / 2 * H, rad = Math.hypot((b.x - a.x) / 2 * W, (b.y - a.y) / 2 * H);
      return { x: cx - rad, y: cy - rad, w: rad * 2, h: rad * 2 };
    },
    release: function () { frozen = null; prog = 1; apply(norm(S.view(at[deck.index()]))); dirty = true; shadeAt = -1; },
    fps: function (ms) {
      frames = [];
      return new Promise(function (r) {
        setTimeout(function () {
          var f = frames.slice(), n = f.length - 1;
          r(n > 0 ? Math.round(n / ((f[n] - f[0]) / 1000) * 10) / 10 : 0);
        }, ms || 2000);
      });
    }
  };
})();
