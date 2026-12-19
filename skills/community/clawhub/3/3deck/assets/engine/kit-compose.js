/* 3deck kit pack: a thing put together from parts, for what the kit and the space catalog do not have (an analyser, a
 * scanner, a kiosk, a tank). The description says what it is made of; this file does the 3D: sizes, faces, where each part
 * sits on the body, the nameplate, and the points a deck pins callouts to. build.mjs bundles it only into a deck that uses it.
 *
 *   kit.compose({ name, body, w, h, d, color, parts: [...], plate, position, yaw, style })  -> THREE.Group
 *     registers api.point(name), api.point(name + '.' + part.name) for each named part, api.point(name + '.plate')
 *
 * body: box | cabinet | console | cylinder | drum | ring | dome | frame | table   (stands on y = 0, front faces +Z)
 * part: { type | kit, face: front | back | left | right | top, at: [u, v], name, out, ...options }
 *   u runs left to right as you face that side, v bottom to top (on top: back to front); both 0-1.
 * See references/compose.md.
 */
(window.D3KIT_PACKS = window.D3KIT_PACKS || []).push(function (E, kit, api) {
  var V3 = THREE.Vector3, Q = THREE.Quaternion, PI = Math.PI, L = api.look;
  var DARK = '#24282d', TRIM = '#3b424a', STEEL = '#9aa2a9';
  var G = {};
  var geo = function (k, f) { return G[k] || (G[k] = f()); };
  var BOX = function () { return geo('box', function () { return new THREE.BoxGeometry(1, 1, 1); }); };
  var CYL = function () { return geo('cyl', function () { return new THREE.CylinderGeometry(1, 1, 1, 20); }); };
  var SPH = function () { return geo('sph', function () { return new THREE.SphereGeometry(1, 18, 12); }); };
  var DOME = function () { return geo('dome', function () { return new THREE.SphereGeometry(1, 28, 10, 0, 2 * PI, 0, PI / 2); }); };
  var PLANE = function () { return geo('plane', function () { return new THREE.PlaneGeometry(1, 1); }); };
  // a flat ring standing in the x-y plane: outer radius 1, inner k, depth 1 along z
  var RING = function (k) {
    return geo('ring' + k, function () {
      var pr = [[k, -0.5], [1, -0.5], [1, 0.5], [k, 0.5], [k, -0.5]].map(function (a) { return new THREE.Vector2(a[0], a[1]); });
      return new THREE.LatheGeometry(pr, 44).rotateX(PI / 2);
    });
  };
  // a right-angled wedge: x -0.5..0.5, the right angle at y = 0, z = 0; it rises to y = 1 at z = 0 and runs to z = 1 at y = 0
  var WEDGE = function () {
    return geo('wedge', function () {
      var s = new THREE.Shape(); s.moveTo(0, 0); s.lineTo(1, 0); s.lineTo(0, 1); s.lineTo(0, 0);
      return new THREE.ExtrudeGeometry(s, { depth: 1, bevelEnabled: false }).rotateY(-PI / 2).translate(0.5, 0, 0);
    });
  };
  var shade = function (hex, k) { return '#' + new THREE.Color(hex).multiplyScalar(k).getHexString(); };
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  var QX = new Q().setFromAxisAngle(new V3(1, 0, 0), PI / 2), QZ = new Q().setFromAxisAngle(new V3(0, 0, 1), PI / 2);
  var bad = function (m) { throw new Error('3deck kit.compose: ' + m + ' (see references/compose.md)'); };

  // ---------- bodies: sizes, the surface at a face point, and the drawing ----------
  var SIZE = { box: [0.8, 1.0, 0.6], cabinet: [0.8, 1.8, 0.6], console: [1.4, 1.1, 0.8], cylinder: [0.8, 1.6, 0.8], drum: [1.8, 1.1, 1.0],
               ring: [2.0, 2.0, 0.8], dome: [1.6, 1.6, 1.6], frame: [1.2, 2.0, 0.6], table: [1.4, 0.9, 0.7] };
  var bodyOf = function (o) {
    if (o.body && !SIZE[o.body]) bad('body "' + o.body + '" is not one of ' + Object.keys(SIZE).join(', '));
    var s = o.body || 'box', z = SIZE[s], B = { shape: s, w: +o.w || z[0], h: +o.h || z[1], d: +o.d || z[2] };
    if (s === 'drum') { B.R = B.h * 0.46; B.ya = B.h - B.R; B.d = 2 * B.R; }
    if (s === 'ring') { B.R = B.h / 2 * 0.94; B.yc = B.h - B.R; B.w = 2 * B.R; B.base = B.yc - B.R * 0.6 - 0.02; }
    if (s === 'dome') { B.R = B.w / 2; B.hb = Math.max(0.12, B.h - B.R); }
    if (s === 'cylinder') B.d = +o.d || B.w;
    if (s === 'console') { B.hb = B.h * 0.78; B.back = B.d * 0.32; B.run = B.d - B.back; B.rise = B.h - B.hb; }
    return B;
  };
  // how far the surface stands out from the centre plane at height y: fb for the front / back (across = x), else the sides (across = z)
  var reach = function (B, fb, across, y) {
    var half = fb ? B.w / 2 : B.d / 2, deep = fb ? B.d / 2 : B.w / 2, t = across / half, r;
    switch (B.shape) {
      case 'cylinder': return deep * Math.sqrt(Math.max(0, 1 - t * t));
      case 'drum': return fb ? Math.sqrt(Math.max(0.0001, B.R * B.R - (y - B.ya) * (y - B.ya))) : deep;
      case 'ring': return fb ? deep : Math.sqrt(Math.max(0.0001, B.R * B.R - (y - B.yc) * (y - B.yc)));
      case 'dome': r = y <= B.hb ? 1 : Math.sqrt(Math.max(0, 1 - (y - B.hb) * (y - B.hb) / (B.R * B.R)));
        return deep * Math.sqrt(Math.max(0, r * r - t * t));
      case 'console': return fb && y > B.hb ? B.d / 2 - (y - B.hb) / B.rise * B.run : deep;
      default: return deep;
    }
  };
  var topAt = function (B, x, z) {
    switch (B.shape) {
      case 'console': var zb = -B.d / 2 + B.back; return z <= zb ? B.h : B.h - (z - zb) / B.run * B.rise;
      case 'drum': return B.ya + Math.sqrt(Math.max(0, B.R * B.R - z * z));
      case 'ring': return B.yc + Math.sqrt(Math.max(0, B.R * B.R - x * x));
      case 'dome': var tx = 2 * x / B.w, tz = 2 * z / B.d; return B.hb + B.R * Math.sqrt(Math.max(0, 1 - tx * tx - tz * tz));
      default: return B.h;
    }
  };
  var FACES = { front: 0, right: PI / 2, back: PI, left: -PI / 2, top: 0 };
  // the point on a face for (u, v), and the turn that faces a part out of it. e: the part's half width (hw), half height (hh),
  // half depth on a top (hd) and thickness (t). On a round side the part turns to face straight out and is set in until its
  // edges touch (never deeper than half its thickness); on a drum's front it tips with the curve; on a top it sits on the lowest corner
  var YQ = function (a) { return new Q().setFromAxisAngle(new V3(0, 1, 0), a); };
  var spot = function (B, face, u, v, e) {
    if (!(face in FACES)) bad('face "' + face + '" is not one of front, back, left, right, top');
    u = clamp(+u || 0, 0, 1); v = clamp(+v || 0, 0, 1); e = e || {};
    var hw = e.hw || 0, hd = e.hd || 0, q = YQ(FACES[face]), x, y = v * B.h, z, k, n, sink = 0, R;
    if (face === 'top') {
      x = -B.w / 2 + u * B.w; z = -B.d / 2 + v * B.d; y = topAt(B, x, z);
      if (hw || hd) [[-1, -1], [-1, 1], [1, -1], [1, 1]].forEach(function (c) { y = Math.min(y, topAt(B, clamp(x + c[0] * hw, -B.w / 2, B.w / 2), clamp(z + c[1] * hd, -B.d / 2, B.d / 2))); });
      return { p: new V3(x, y, z), q: q, top: true };
    }
    var fb = face === 'front' || face === 'back';
    if (B.shape === 'cylinder' || B.shape === 'dome') {
      var r = B.shape === 'dome' && y > B.hb ? Math.sqrt(Math.max(0.01, 1 - (y - B.hb) * (y - B.hb) / (B.R * B.R))) : 1, a = B.w / 2 * r, b = B.d / 2 * r;
      if (fb) { k = face === 'front' ? 1 : -1; x = -k * (B.w / 2 - u * B.w) * r; z = k * b * Math.sqrt(Math.max(0, 1 - x * x / (a * a))); }
      else { k = face === 'left' ? -1 : 1; z = -k * (B.d / 2 - u * B.d) * r; x = k * a * Math.sqrt(Math.max(0, 1 - z * z / (b * b))); }
      n = new V3(x / (a * a), 0, z / (b * b)).normalize(); q = YQ(Math.atan2(n.x, n.z)); R = (a + b) / 2;
      sink = Math.min(Math.sqrt(R * R + hw * hw) - R, (e.t || 0) / 2);
      return { p: new V3(x, y, z).addScaledVector(n, -sink), q: q, top: false, round: { a: a, b: b, t: Math.atan2(x / a, z / b) } };
    }
    if (B.shape === 'drum' && fb) {
      k = face === 'front' ? 1 : -1; y = clamp(y, B.ya - B.R * 0.9, B.ya + B.R * 0.9);
      x = -k * (B.w / 2 - u * B.w); z = k * Math.sqrt(B.R * B.R - (y - B.ya) * (y - B.ya));
      q.multiply(new Q().setFromAxisAngle(new V3(1, 0, 0), -Math.asin((y - B.ya) / B.R)));
      n = new V3(0, 0, 1).applyQuaternion(q); sink = Math.min(Math.sqrt(B.R * B.R + (e.hh || 0) * (e.hh || 0)) - B.R, (e.t || 0) / 2);
      return { p: new V3(x, y, z).addScaledVector(n, -sink), q: q, top: false };
    }
    var reachAt = function (c) { return Math.min(reach(B, fb, c, y), hw ? Math.min(reach(B, fb, c - hw, y), reach(B, fb, c + hw, y)) : 1e9); };
    if (fb) { k = face === 'front' ? 1 : -1; x = -k * (B.w / 2 - u * B.w); z = k * reachAt(x); }
    else { k = face === 'left' ? -1 : 1; z = -k * (B.d / 2 - u * B.d); x = k * reachAt(z); }
    return { p: new V3(x, y, z), q: q, top: false };
  };
  // an arc of a round side, for a nameplate or a stripe that bends with it (unit radius and height, centred on y = 0)
  var ARC = function (t0, tl) {
    t0 = Math.round(t0 * 100) / 100; tl = Math.round(tl * 100) / 100;
    return geo('arc' + t0 + '/' + tl, function () { return new THREE.CylinderGeometry(1, 1, 1, Math.max(6, Math.round(tl * 12)), 1, true, t0, tl); });
  };

  var BODY = {
    box: function (c, B, col) { c.box('body', 0, B.h / 2, 0, B.w, B.h, B.d, { color: col }); },
    cabinet: function (c, B, col) {
      c.box('dark', 0, 0.04, 0, B.w - 0.05, 0.08, B.d - 0.05, { color: DARK });
      c.box('body', 0, 0.08 + (B.h - 0.11) / 2, 0, B.w, B.h - 0.11, B.d, { color: col });
      c.box('frame', 0, B.h - 0.015, 0, B.w + 0.02, 0.03, B.d + 0.02, { color: shade(col, 0.8) });
      var n = Math.max(1, Math.round(B.w / 0.6));
      for (var i = 1; i < n; i++) c.box('dark', -B.w / 2 + i * B.w / n, 0.08 + (B.h - 0.14) / 2, B.d / 2 + 0.002, 0.008, B.h - 0.2, 0.004, { color: shade(col, 0.55) });
    },
    console: function (c, B, col) {
      var zb = -B.d / 2 + B.back, L2 = Math.sqrt(B.run * B.run + B.rise * B.rise), a = Math.atan2(B.rise, B.run);
      c.box('dark', 0, 0.05, 0.02, B.w - 0.04, 0.1, B.d - 0.06, { color: DARK });
      c.box('body', 0, 0.1 + (B.hb - 0.1) / 2, 0, B.w, B.hb - 0.1, B.d, { color: col });
      c.box('body', 0, B.hb + B.rise / 2, zb - B.back / 2, B.w, B.rise, B.back, { color: col });
      c.put(WEDGE(), 'body', [0, B.hb, zb], [B.w, B.rise, B.run], null, { color: col });
      c.box('dark', 0, B.hb + B.rise / 2 + 0.004, zb + B.run / 2 + 0.003, B.w - 0.1, 0.006, L2 - 0.08, { color: TRIM, rx: a });
    },
    cylinder: function (c, B, col) {
      var r = B.w / 2, zf = B.d / B.w;
      c.cyl('dark', 0, 0, 0, r * 1.02, r * 1.02, 0.08, { color: DARK, zf: zf, seg: 24 });
      c.cyl('body', 0, 0.08, 0, r, r, B.h - 0.12, { color: col, zf: zf, seg: 24 });
      c.cyl('frame', 0, B.h - 0.04, 0, r * 0.96, r, 0.04, { color: shade(col, 0.78), zf: zf, seg: 24 });
      [0.22, 0.78].forEach(function (t) { c.cyl('frame', 0, B.h * t, 0, r * 1.012, r * 1.012, 0.035, { color: shade(col, 0.82), zf: zf, seg: 24 }); });
    },
    drum: function (c, B, col) {
      c.put(CYL(), 'body', [0, B.ya, 0], [B.R, B.w - 0.12, B.R], null, { q: QZ.clone(), color: col });
      [-1, 1].forEach(function (s) {
        c.put(CYL(), 'frame', [s * (B.w / 2 - 0.04), B.ya, 0], [B.R * 0.97, 0.08, B.R * 0.97], null, { q: QZ.clone(), color: shade(col, 0.78) });
        c.box('dark', s * B.w * 0.3, (B.ya - B.R * 0.6) / 2, 0, 0.12, B.ya - B.R * 0.6, B.R * 1.5, { color: TRIM });
        c.box('dark', s * B.w * 0.3, 0.02, 0, 0.2, 0.04, B.R * 1.7, { color: DARK });
      });
      c.put(CYL(), 'frame', [0, B.ya, 0], [B.R * 1.015, 0.05, B.R * 1.015], null, { q: QZ.clone(), color: shade(col, 0.82) });
    },
    ring: function (c, B, col) {
      c.box('dark', 0, B.base / 2, 0, B.w * 0.62, B.base, B.d * 0.9, { color: TRIM });
      c.put(RING(0.6), 'body', [0, B.yc, 0], [B.R, B.R, B.d], null, { color: col });
      c.put(RING(0.9), 'frame', [0, B.yc, 0], [B.R * 0.61, B.R * 0.61, B.d * 1.02], null, { color: shade(col, 0.75) });
      c.put(RING(0.93), 'emit', [0, B.yc, B.d / 2 + 0.006], [B.R * 0.67, B.R * 0.67, 0.01], null, { color: '#bfe6ff' });
    },
    dome: function (c, B, col) {
      c.cyl('body', 0, 0, 0, B.R, B.R, B.hb, { color: col, zf: B.d / B.w, seg: 28 });
      c.put(DOME(), 'body', [0, B.hb, 0], [B.R, B.R, B.R * B.d / B.w], null, { color: col });
      c.cyl('frame', 0, B.hb - 0.02, 0, B.R * 1.01, B.R * 1.01, 0.04, { color: shade(col, 0.78), zf: B.d / B.w, seg: 28 });
    },
    frame: function (c, B, col, o) {
      var t = 0.05, n = o.shelves == null ? 3 : o.shelves, k;
      [-1, 1].forEach(function (sx) { [-1, 1].forEach(function (sz) { c.box('frame', sx * (B.w / 2 - t / 2), B.h / 2, sz * (B.d / 2 - t / 2), t, B.h, t, { color: col }); }); });
      [0.05, B.h - t / 2].forEach(function (y) { [-1, 1].forEach(function (sz) { c.box('frame', 0, y, sz * (B.d / 2 - t / 2), B.w, t, t, { color: col }); }); });
      for (k = 1; k <= n; k++) c.box('body', 0, k * B.h / (n + 1), 0, B.w - 0.02, 0.025, B.d - 0.02, { color: shade(col, 0.9) });
    },
    table: function (c, B, col) {
      c.box('body', 0, B.h - 0.02, 0, B.w, 0.04, B.d, { color: col });
      c.box('dark', 0, B.h - 0.07, B.d / 2 - 0.03, B.w - 0.1, 0.06, 0.02, { color: TRIM });
      [-1, 1].forEach(function (sx) { [-1, 1].forEach(function (sz) { c.box('frame', sx * (B.w / 2 - 0.05), (B.h - 0.04) / 2, sz * (B.d / 2 - 0.05), 0.045, B.h - 0.04, 0.045, { color: TRIM }); }); });
      c.box('frame', 0, 0.18, 0, B.w - 0.1, 0.025, B.d - 0.1, { color: shade(col, 0.85) });
    }
  };

  // ---------- parts: [w, h, d] and a drawing in the part's own frame (x right, y up, z out of the face, back at z = 0) ----------
  var BAND = function (B, face) { return face === 'left' || face === 'right' ? B.d : B.w; };
  var STATUS = { run: 0, wait: 1, stop: 2 };
  var PART = {
    screen: { size: function (p, B, face) { var w = p.w || clamp(BAND(B, face) * 0.4, 0.25, 0.9); return [w, p.h || w * 0.6, 0.045]; },
      draw: function (m, s, p) {
        m.box('dark', 0, 0, 0.02, s[0], s[1], 0.04, '#16191d');
        m.plane('emit', 0, 0, 0.0425, s[0] - 0.03, s[1] - 0.03, '#ffffff', kit.tex.screen(p.content || 'dashboard', p.color || L.accent, p.color2 || L.accent2));
        m.halo(0, 0, 0.08, 0.3 + s[0] * s[1], p.color || L.accent, 0.14);
      } },
    window: { size: function (p, B, face) { var w = p.w || BAND(B, face) * 0.42; return [w, p.h || w * 0.62, 0.03]; },
      draw: function (m, s) {
        m.box('dark', 0, 0, 0.004, s[0], s[1], 0.008, '#18202a');
        m.box('emit', 0, s[1] / 2 - 0.05, 0.01, s[0] - 0.1, 0.012, 0.004, '#cfe8ff');
        m.box('glass', 0, 0, 0.02, s[0] - 0.04, s[1] - 0.04, 0.006, '#9fc4e0');
        [-1, 1].forEach(function (k) { m.box('frame', k * (s[0] / 2 - 0.015), 0, 0.02, 0.03, s[1], 0.03, '#c3c9ce'); m.box('frame', 0, k * (s[1] / 2 - 0.015), 0.02, s[0], 0.03, 0.03, '#c3c9ce'); });
      } },
    door: { size: function (p, B, face) { return [p.w || Math.min(0.9, BAND(B, face) * 0.45), p.h || Math.min(2.0, B.h * 0.8), 0.01]; },
      draw: function (m, s) {
        [-1, 1].forEach(function (k) { m.box('dark', k * s[0] / 2, 0, 0.003, 0.012, s[1], 0.006, '#30353b'); m.box('dark', 0, k * s[1] / 2, 0.003, s[0], 0.012, 0.006, '#30353b'); });
        m.box('frame', s[0] / 2 - 0.08, 0, 0.03, 0.025, Math.min(0.3, s[1] * 0.3), 0.025, STEEL);
        [-1, 1].forEach(function (k) { m.box('frame', s[0] / 2 - 0.08, k * Math.min(0.12, s[1] * 0.12), 0.012, 0.02, 0.02, 0.025, STEEL); });
      } },
    panel: { size: function (p) { return [p.w || 0.32, p.h || 0.24, 0.04]; },
      draw: function (m, s) {
        m.box('dark', 0, 0, 0.02, s[0], s[1], 0.04, DARK);
        m.box('emit', 0, s[1] * 0.18, 0.042, s[0] * 0.8, s[1] * 0.42, 0.002, '#4fb6e0');
        ['#3fcf7a', '#ffb340', '#ff4a3a'].forEach(function (col, i) { m.cyl(i === 2 ? 'accent' : 'emit', -s[0] * 0.26 + i * s[0] * 0.26, -s[1] * 0.27, 0.05, Math.min(0.025, s[1] * 0.1), 0.02, col, 'z'); });
      } },
    lights: { size: function () { return [0.1, 0.44, 0.1]; },
      draw: function (m, s, p) {
        var lit = STATUS[p.status] || 0, y0 = -s[1] / 2;
        m.cyl('dark', 0, y0 + 0.1, 0.05, 0.016, 0.2, DARK);
        [['#3fcf7a', '#1d3a2a'], ['#ffb340', '#4a3a1c'], ['#ff4a3a', '#4a1f1c']].forEach(function (cc, i) {
          m.cyl(i === lit ? 'emit' : 'body', 0, y0 + 0.24 + i * 0.065, 0.05, 0.04, 0.06, i === lit ? cc[0] : cc[1]);
          if (i === lit) m.halo(0, y0 + 0.24 + i * 0.065, 0.12, 0.12, cc[0], 0.28);
        });
        m.cyl('dark', 0, y0 + 0.43, 0.05, 0.042, 0.02, DARK);
      } },
    lamp: { size: function (p) { var r = p.w || 0.05; return [r, r, 0.03]; },
      draw: function (m, s, p) { m.cyl('emit', 0, 0, 0.015, s[0] / 2, 0.03, p.color || '#3fcf7a', 'z'); m.halo(0, 0, 0.08, 0.1, p.color || '#3fcf7a', 0.28); } },
    vent: { size: function (p, B, face) { return [p.w || BAND(B, face) * 0.3, p.h || 0.2, 0.015]; },
      draw: function (m, s) { var n = Math.max(3, Math.round(s[1] / 0.035)); for (var i = 0; i < n; i++) m.box('dark', 0, -s[1] / 2 + (i + 0.5) * s[1] / n, 0.006, s[0], s[1] / n * 0.45, 0.012, '#3a4047'); } },
    handle: { size: function (p) { return [0.04, p.h || 0.3, 0.05]; },
      draw: function (m, s) { m.box('frame', 0, 0, 0.04, 0.025, s[1], 0.022, STEEL); [-1, 1].forEach(function (k) { m.box('frame', 0, k * s[1] * 0.4, 0.015, 0.02, 0.02, 0.03, STEEL); }); } },
    slot: { size: function (p) { return [p.w || 0.3, p.h || 0.05, 0.01]; },
      draw: function (m, s) { m.box('dark', 0, 0, 0.003, s[0], s[1], 0.006, '#0e1114'); m.box('frame', 0, -s[1] / 2 - 0.006, 0.006, s[0] + 0.02, 0.012, 0.012, STEEL); } },
    tray: { size: function (p) { return [p.w || 0.4, 0.04, p.d || 0.3]; },
      draw: function (m, s) { m.box('frame', 0, -0.01, s[2] / 2, s[0], 0.02, s[2], '#c9ced3'); m.box('frame', 0, 0.01, s[2] - 0.01, s[0], 0.03, 0.02, '#c9ced3'); } },
    stripe: { size: function (p, B, face) { return [BAND(B, face) + 0.004, p.h || 0.06, 0.004]; }, full: true,
      draw: function (m, s, p) { m.box('accent', 0, 0, 0.002, s[0], s[1], 0.004, p.color || L.accent2); } },
    label: { size: function (p) { return [p.w || 0.14, p.h || 0.09, 0.004]; },
      draw: function (m, s, p) { m.box('frame', 0, 0, 0.002, s[0], s[1], 0.004, p.color || '#f2f2ee'); } },
    box: { size: function (p) { return [p.w || 0.2, p.h || 0.2, p.d || 0.2]; },
      draw: function (m, s, p) { m.box('body', 0, 0, s[2] / 2, s[0], s[1], s[2], p.color || '#c9ced3'); } },
    cylinder: { size: function (p) { var w = p.w || 0.2; return p.up ? [w, p.h || w, w] : [w, w, p.d || 0.2]; },
      draw: function (m, s, p) { if (p.up) m.cyl('body', 0, 0, s[2] / 2, s[0] / 2, s[1], p.color || '#c9ced3'); else m.cyl('body', 0, 0, s[2] / 2, s[0] / 2, s[2], p.color || '#c9ced3', 'z'); } },
    sphere: { size: function (p) { var w = p.w || 0.2; return [w, w, w]; },
      draw: function (m, s, p) { m.put(SPH(), 'body', 0, 0, s[2] / 2, s[0] / 2, s[0] / 2, s[0] / 2, p.color || '#c9ced3'); } }
  };
  var TYPES = Object.keys(PART).concat(['pipe', 'wheels']);

  // a part's drawing hand: its own frame placed at the face point, turned out of the face
  var hand = function (c, at, q) {
    var put = function (g, role, x, y, z, sx, sy, sz, color, lq, map) {
      var v = new V3(x, y, z).applyQuaternion(q).add(at);
      c.put(g, role, [v.x, v.y, v.z], [sx, sy, sz], null, { q: lq ? q.clone().multiply(lq) : q.clone(), color: color, map: map });
    };
    return {
      put: put,
      box: function (role, x, y, z, w, h, d, color) { put(BOX(), role, x, y, z, w, h, d, color); },
      plane: function (role, x, y, z, w, h, color, map) { put(PLANE(), role, x, y, z, w, h, 1, color, null, map); },
      cyl: function (role, x, y, z, r, len, color, axis) { put(CYL(), role, x, y, z, r, len, r, color, axis === 'z' ? QX : axis === 'x' ? QZ : null); },
      halo: function (x, y, z, power, color, op) { var v = new V3(x, y, z).applyQuaternion(q).add(at); c.halo(v.x, v.y, v.z, power, color, { op: op }); }
    };
  };

  // a kit element as a part: its pieces copied in at the face point, facing out; on a side its back touches the face, on top it
  // stands centred on the point
  var SKIP = { kit: 1, face: 1, at: 1, name: 1, out: 1, yaw: 1, type: 1 };
  var kitPart = function (c, p, at, q, st, top) {
    var opts = { style: st, light: false }; Object.keys(p).forEach(function (k) { if (!SKIP[k]) opts[k] = p[k]; });
    var sub = kit.parts(p.kit, opts), yq = new Q().setFromAxisAngle(new V3(0, 1, 0), (p.yaw || 0) * PI / 180);
    var bb = new THREE.Box3(), tb = new THREE.Box3(), pos = new V3(), qq = new Q(), sc = new V3(), m = new THREE.Matrix4();
    var turn = new THREE.Matrix4().makeRotationFromQuaternion(yq);
    sub.forEach(function (s) { if (!s.geometry.boundingBox) s.geometry.computeBoundingBox(); bb.union(tb.copy(s.geometry.boundingBox).applyMatrix4(m.multiplyMatrices(turn, s.matrix))); });
    var back = top ? 0 : -bb.min.z; bb.makeEmpty();
    var base = new THREE.Matrix4().compose(at.clone().addScaledVector(new V3(0, 0, 1).applyQuaternion(q), back), q.clone().multiply(yq), new V3(1, 1, 1));
    sub.forEach(function (s) {
      m.multiplyMatrices(base, s.matrix); m.decompose(pos, qq, sc);
      c.put(s.geometry, s.role, [pos.x, pos.y, pos.z], [sc.x, sc.y, sc.z], null, { q: qq.clone(), color: s.color, map: s.map });
      bb.union(tb.copy(s.geometry.boundingBox).applyMatrix4(m));
    });
    (sub.fx || []).forEach(function (f) { if (f.type === 'halo') { var v = new V3().fromArray(f.pos).applyMatrix4(base); c.halo(v.x, v.y, v.z, f.power, f.color, { op: f.op }); } });
    var sz = bb.getSize(new V3());
    return { at: bb.getCenter(new V3()), r: Math.max(0.2, Math.max(sz.x, sz.y, sz.z) * 0.5) };
  };

  // where a part goes when the description gives no "at": its face and the spots to try, in order; the first one clear of
  // the parts already placed wins. v -1: the bottom edge just above the floor (a door)
  var AUTO = {
    screen: ['front', [[0.5, 0.64], [0.3, 0.64], [0.7, 0.64], [0.5, 0.42]]],
    window: ['front', [[0.5, 0.55], [0.3, 0.55], [0.7, 0.55]]],
    door: ['front', [[0.5, -1], [0.3, -1], [0.7, -1]]],
    panel: ['front', [[0.82, 0.5], [0.18, 0.5], [0.82, 0.3], [0.18, 0.3], [0.5, 0.3]]],
    slot: ['front', [[0.5, 0.42], [0.3, 0.42], [0.7, 0.42], [0.5, 0.25]]],
    tray: ['front', [[0.5, 0.33], [0.3, 0.33], [0.7, 0.33]]],
    vent: ['front', [[0.5, 0.12], [0.25, 0.12], [0.75, 0.12]]],
    handle: ['front', [[0.92, 0.5], [0.08, 0.5]]],
    lamp: ['front', [[0.9, 0.94], [0.1, 0.94], [0.8, 0.94], [0.2, 0.94]]],
    label: ['front', [[0.15, 0.8], [0.85, 0.8], [0.15, 0.3], [0.85, 0.3]]],
    stripe: ['front', [[0.5, 0.06]]],
    lights: ['top', [[0.88, 0.22], [0.12, 0.22], [0.88, 0.78]]],
    box: ['top', [[0.5, 0.5], [0.25, 0.5], [0.75, 0.5]]],
    cylinder: ['top', [[0.5, 0.5], [0.25, 0.5], [0.75, 0.5]]],
    sphere: ['top', [[0.5, 0.5], [0.25, 0.5], [0.75, 0.5]]],
    pipe: ['right', [[0.5, 0.75], [0.5, 0.5], [0.3, 0.75]]]
  };
  // a console's screens stand on its back shelf and its controls lie on the slope; on a table everything goes on the top
  var AUTO_BODY = {
    console: { screen: ['top', [[0.5, 0.16], [0.25, 0.16], [0.75, 0.16]]], panel: ['top', [[0.5, 0.66], [0.22, 0.66], [0.78, 0.66]]],
      slot: ['top', [[0.78, 0.66], [0.22, 0.66]]], lamp: ['top', [[0.9, 0.16], [0.1, 0.16]]] },
    ring: { screen: ['front', [[0.9, 0.66], [0.1, 0.66]]], panel: ['front', [[0.9, 0.5], [0.1, 0.5], [0.9, 0.36]]], slot: ['front', [[0.12, 0.5], [0.88, 0.36]]],
      lamp: ['front', [[0.5, 0.98]]], label: ['front', [[0.12, 0.4], [0.88, 0.4]]] },
    table: { screen: ['top', [[0.5, 0.3], [0.25, 0.3], [0.75, 0.3]]], panel: ['top', [[0.25, 0.65], [0.75, 0.65]]], slot: ['top', [[0.75, 0.6], [0.25, 0.6]]],
      lamp: ['top', [[0.9, 0.2], [0.1, 0.2]]], lights: ['top', [[0.92, 0.15], [0.08, 0.15]]] }
  };
  // parts that lie flat on a top (or on a console's slope) instead of standing on it
  var FLAT = { panel: 1, slot: 1, vent: 1, label: 1, lamp: 1, handle: 1, tray: 1, stripe: 1 };
  // flat paint, under or on the face: no clash with what sits on it
  var PAINT = { door: 1, stripe: 1, label: 1 };

  var placeOn = function (B, face, uv, s, flat) {
    var top = face === 'top', band = top ? B.w : BAND(B, face), tall = top ? B.d : B.h;
    var fw = s[0], fh = top ? (flat ? s[1] : s[2]) : s[1];
    var u = uv[0] * band, v = uv[1] === -1 ? fh / 2 + 0.1 : uv[1] * tall;
    if (fw < band) u = clamp(u, fw / 2, band - fw / 2);
    if (fh < tall) v = clamp(v, fh / 2, tall - fh / 2);
    return { face: face, u: u / band, v: v / tall, rect: [u - fw / 2, u + fw / 2, v - fh / 2, v + fh / 2], band: band, tall: tall };
  };
  var clash = function (a, b) { return a[0] < b[1] - 0.01 && b[0] < a[1] - 0.01 && a[2] < b[3] - 0.01 && b[2] < a[3] - 0.01; };

  // the nameplate's lettering and size
  var plateOf = function (B, pl, st) {
    if (typeof pl === 'string') pl = { text: pl };
    if (!pl || !pl.text) return null;
    var fg = pl.fg || (st === 'glow' ? L.accent : st === 'toon' ? '#232846' : '#f4f1e8');
    var bg = pl.bg || (st === 'glow' ? '#071019' : st === 'toon' ? '#f3e6c4' : '#1d3a5f');
    var t = kit.tex.sign(String(pl.text), fg, bg, fg), ph = pl.h || clamp(B.h * 0.09, 0.1, 0.2), pw = ph * t.aspect;
    var band = B.shape === 'ring' ? B.w * 0.6 : BAND(B, pl.face || 'front');
    if (pw > band * 0.92) { pw = band * 0.92; ph = pw / t.aspect; }
    return { pl: pl, tex: t.tex, s: [pw + 0.02, ph + 0.02, 0.013] };
  };
  // the nameplate goes high on the front, or lower where parts already took that band
  var plateV = function (B) {
    return { box: [0.88, 0.96, 0.3, 0.12], cabinet: [0.9, 0.96, 0.3, 0.14], console: [0.6, 0.3, 0.15], cylinder: [0.7, 0.88, 0.35],
      drum: [B.ya / B.h, (B.ya + B.R * 0.5) / B.h], ring: [(B.yc + B.R * 0.8) / B.h, B.base * 0.5 / B.h], dome: [B.hb * 0.55 / B.h, B.hb * 0.25 / B.h],
      frame: [(B.h - 0.12) / B.h, 0.06], table: [(B.h - 0.07) / B.h] }[B.shape];
  };

  var notes = {};
  var note = function (m) { if (!notes[m]) { notes[m] = 1; console.warn('[3deck] kit.compose: ' + m); } };

  // thing: a body, parts on its faces, a nameplate. c.points: the thing itself, each named part, the plate
  E.thing = function (c, o) {
    var B = bodyOf(o), col = o.color || '#d9dcdf', pts = [], taken = { front: [], back: [], left: [], right: [], top: [] }, avoid = {};
    var who = (o.label ? '"' + o.label + '"' : 'a thing') + ' ', n0 = c.items.length;
    BODY[B.shape](c, B, col, o);
    // on wheels the body rides 12 cm up: everything on it moves up with it
    var lift = (o.parts || []).some(function (p) { return p && p.type === 'wheels'; }) ? 0.12 : 0;
    c.items.slice(n0).forEach(function (it) { it.p = [it.p[0], it.p[1] + lift, it.p[2]]; });
    var spotUp = function () { var r = spot.apply(null, arguments); r.p.y += lift; return r; };
    // a ring's bore: parts spread for you keep out of it (one placed there on purpose, a scanner's bed, may go in)
    if (B.shape === 'ring') avoid.front = avoid.back = [[B.w / 2 - B.R * 0.6, B.w / 2 + B.R * 0.6, B.yc - B.R * 0.6, B.yc + B.R * 0.6]];
    var front = spotUp(B, 'front', 0.5, B.shape === 'ring' ? (B.yc + B.R * 0.8) / B.h : Math.min(0.6, 1.2 / B.h));
    pts.push({ part: null, at: [front.p.x, front.p.y, front.p.z], r: Math.max(B.w, B.h) * 0.5 });
    var parts = (o.parts || []), count = {}, group = {}, seen = {};
    parts.forEach(function (p) {
      if (!p || typeof p !== 'object') return;
      if (!p.name) { var k = p.kit || p.type; count[k] = (count[k] || 0) + 1; }
      if (!p.at && !p.face && !p.kit && AUTO[p.type] && !PAINT[p.type] && p.type !== 'pipe') group[p.type] = (group[p.type] || 0) + 1;
    });
    parts.forEach(function (p, i) {
      var label = 'part ' + (i + 1) + (p && (p.name || p.type || p.kit) ? ' (' + (p.name || p.type || p.kit) + ')' : '');
      if (!p || typeof p !== 'object') bad(label + ' is not an object');
      if (p.type === 'wheels') {
        [-1, 1].forEach(function (sx) { [-1, 1].forEach(function (sz) {
          var x = sx * (B.w / 2 - 0.08), z = sz * (B.d / 2 - 0.08);
          c.put(CYL(), 'dark', [x, 0.045, z], [0.045, 0.03, 0.045], null, { q: QZ.clone(), color: '#15181c' });
          c.box('dark', x, 0.1, z, 0.03, 0.04, 0.03, { color: TRIM });
        }); });
        return;
      }
      if (p.kit && p.type) bad(label + ' gives both type and kit; a part is one or the other');
      if (!p.kit && !PART[p.type] && p.type !== 'pipe') bad(label + ' has type "' + p.type + '"; types are ' + TYPES.join(', ') + ', or give kit: "<element>"');
      var auto = p.kit ? ['front', [[0.5, 0]]] : (AUTO_BODY[B.shape] || {})[p.type] || AUTO[p.type];
      var face = p.face || auto[0], flat = face === 'top' && FLAT[p.type], mark, pick, spots = auto[1];
      if (!(face in FACES)) bad(label + ' has face "' + face + '"; faces are front, back, left, right, top');
      if (p.at && !(p.at.length === 2 && p.at.every(function (v) { return v >= 0 && v <= 1; }))) bad(label + ' has at ' + JSON.stringify(p.at) + '; at is [u, v], two numbers from 0 to 1');
      // several of one kind spread for you share the face: side by side, each narrow enough to fit
      var gn = !p.at && !p.face && group[p.type] > 1 ? group[p.type] : 0, gk = gn ? (seen[p.type] = (seen[p.type] || 0) + 1) - 1 : 0;
      if (gn) {
        var gw = (face === 'top' ? B.w : BAND(B, face)) * 0.9 / gn - 0.06;
        if (!p.w && PART[p.type].size(p, B, face)[0] > gw) p = Object.assign({}, p, { w: gw });
        spots = [[(gk + 0.5) / gn, auto[1][0][1]]].concat(auto[1]);
      }
      var s = p.type === 'pipe' ? [(p.w || 0.08), (p.w || 0.08), 0.1] : p.kit ? [0, 0, 0] : PART[p.type].size(p, B, face);
      if (p.at) {
        pick = placeOn(B, face, p.at, s, flat);
        if (!p.kit && !PAINT[p.type]) taken[face].forEach(function (r) { if (clash(r, pick.rect)) note(who + label + ' overlaps another part on the ' + face + '; move it with at: [u, v], or leave at out and the parts are spread for you'); });
      } else {
        var tries = (p.face && p.face !== auto[0] ? [[0.5, 0.5], [0.3, 0.5], [0.7, 0.5], [0.5, 0.25], [0.5, 0.75]] : spots).map(function (uv) { return placeOn(B, face, uv, s, flat); });
        // past the usual spots: anywhere on that face, nearest the first one
        var u0 = tries[0].u, v0 = tries[0].v, grid = [];
        for (var gu = 1; gu < 10; gu++) for (var gv = 1; gv < 20; gv++) grid.push([gu / 10, gv / 20]);
        grid.sort(function (a, b) { return Math.hypot(a[0] - u0, a[1] - v0) - Math.hypot(b[0] - u0, b[1] - v0); });
        tries = tries.concat(grid.map(function (uv) { return placeOn(B, face, uv, s, flat); }));
        pick = tries.filter(function (t) { return PAINT[p.type] || !taken[face].concat(avoid[face] || []).some(function (r) { return clash(r, t.rect); }); })[0];
        if (!pick) { pick = tries[0]; if (!p.kit) note(who + label + ' found no clear spot on the ' + face + '; give it a face with room, or at: [u, v]'); }
      }
      if (!p.kit && p.type !== 'stripe' && (pick.rect[0] < -0.02 || pick.rect[1] > pick.band + 0.02 || pick.rect[3] > pick.tall + 0.02))
        note(who + label + ' (' + (pick.rect[1] - pick.rect[0]).toFixed(2) + ' x ' + (pick.rect[3] - pick.rect[2]).toFixed(2) + ' m) is bigger than the ' + face + ' face (' + pick.band.toFixed(2) + ' x ' + pick.tall.toFixed(2) + ' m) and hangs over its edge; make it smaller (w, h) or the body bigger');
      if (!p.kit && !PAINT[p.type]) taken[face].push(pick.rect);
      var sp = spotUp(B, face, pick.u, pick.v, { hw: s[0] / 2, hh: s[1] / 2, hd: face === 'top' ? (flat ? s[1] / 2 : s[2] / 2) : 0, t: s[2] });
      var q = sp.q;
      if (flat) {
        var tilt = B.shape === 'console' && sp.p.z > -B.d / 2 + B.back + 0.01 ? Math.atan2(B.rise, B.run) : 0;
        q = q.clone().multiply(new Q().setFromAxisAngle(new V3(1, 0, 0), tilt - PI / 2));
      }
      var n = new V3(0, 0, 1).applyQuaternion(q), at = sp.p.clone().addScaledVector(n, +p.out || 0);
      if (p.kit && !sp.top && pick.v === 0) at.y = 0;   // a kit element against a side stands on the floor, wheels or not
      if (p.kit) mark = kitPart(c, p, at, q, o.style, sp.top);
      else if (p.type === 'pipe') {
        var len = +p.len || 0.3, r = s[0] / 2, end = sp.p.clone().addScaledVector(n, len);
        c.limb('frame', sp.p.toArray(), end.toArray(), r, r, { color: p.color || STEEL });
        if (!sp.top && p.down !== false) c.limb('frame', end.toArray(), [end.x, 0, end.z], r, r, { color: p.color || STEEL });
        c.sph('frame', end.x, end.y, end.z, r * 1.15, r * 1.15, r * 1.15, { color: p.color || STEEL });
        mark = { at: end, r: Math.max(0.15, len * 0.6) };
      } else if (p.type === 'stripe' && sp.round) {
        // round all the way, at that height
        c.cyl('accent', 0, sp.p.y - s[1] / 2, 0, sp.round.a + 0.004, sp.round.a + 0.004, s[1], { color: p.color || L.accent2, zf: (sp.round.b + 0.004) / (sp.round.a + 0.004), seg: 32 });
        mark = { at: new V3(0, sp.p.y, sp.round.b), r: sp.round.a };
      } else {
        var lift = sp.top && !flat ? new V3(0, s[1] / 2, -s[2] / 2).applyQuaternion(q) : new V3();
        var base = at.clone().add(lift);
        PART[p.type].draw(hand(c, base, q), s, p);
        mark = { at: base.clone().addScaledVector(n, s[2] / 2), r: Math.max(0.15, Math.max(s[0], s[1]) * 0.6) };
      }
      // a point for a named part, and for an unnamed one whose kind is the only one of its kind (thing.screen)
      var pn = p.name || (count[p.kit || p.type] === 1 ? p.kit || p.type : null);
      if (pn) pts.push({ part: pn, at: [mark.at.x, mark.at.y, mark.at.z], r: mark.r });
    });
    // the nameplate
    var P = plateOf(B, o.plate, o.style);
    if (P) {
      var pface = P.pl.face || 'front', ptry = P.pl.at ? [P.pl.at] : plateV(B).map(function (v) { return [0.5, v]; });
      var cand = ptry.map(function (uv) { return placeOn(B, pface, uv, P.s, false); });
      var pp = P.pl.at ? cand[0] : cand.filter(function (t) { return !taken[pface].concat(avoid[pface] || []).some(function (r) { return clash(r, t.rect); }); })[0];
      if (!pp) { pp = cand[0]; note(who + 'the nameplate has no clear band on the ' + pface + '; give plate: { text, at: [u, v] } or fewer parts there'); }
      var ps = spotUp(B, pface, pp.u, pp.v, { hw: P.s[0] / 2, hh: P.s[1] / 2, t: P.s[2] }), pv;
      if (ps.round) {
        // on a round side the plate bends with it: its lettering on an arc just off the surface (the sign art carries its own border)
        var rr = ps.round, ra = rr.a + 0.008, rb = rr.b + 0.008, tl = Math.min(2.4, (P.s[0] - 0.02) / ((ra + rb) / 2));
        c.put(ARC(rr.t - tl / 2, tl), 'accent', [0, ps.p.y, 0], [ra, P.s[1] - 0.02, rb], null, { color: '#ffffff', map: P.tex });
        pv = new V3(ra * Math.sin(rr.t), ps.p.y, rb * Math.cos(rr.t));
      } else {
        var m = hand(c, ps.p, ps.q);
        m.box('dark', 0, 0, 0.006, P.s[0], P.s[1], 0.012, '#15181c');
        m.plane('accent', 0, 0, 0.0125, P.s[0] - 0.02, P.s[1] - 0.02, '#ffffff', P.tex);
        pv = new V3(0, 0, 0.0125).applyQuaternion(ps.q).add(ps.p);
      }
      pts.push({ part: 'plate', at: [pv.x, pv.y, pv.z], r: Math.max(0.3, P.s[0] * 0.6) });
    }
    c.points = pts;
  };

  // kit.compose: build the thing and register its points (name, name.<part>, name.plate) when it has a name
  kit.compose = function (spec) {
    spec = spec || {};
    var g = kit.build('thing', Object.assign({}, spec, { label: spec.name }));
    if (spec.name && api.point) kit.compose.points(g).forEach(function (p) {
      api.point(p.part ? spec.name + '.' + p.part : spec.name, g, { at: p.at, r: p.r });
    });
    return g;
  };
  // the points a thing marked on itself, in its group's space (scaled with it): [{ part, at, r }], part null for the thing
  kit.compose.points = function (g) {
    var S = g.userData.scale || 1;
    return (g.userData.points || []).map(function (p) { return { part: p.part, at: [p.at[0] * S, p.at[1] * S, p.at[2] * S], r: p.r * S }; });
  };
});
