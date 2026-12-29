/* 3deck element kit: standard 3D elements every scene can reuse (lamps, windows, panels, trees, signs, people ...).
 *
 *   window.D3KIT = function (THREE, api) { return kit; }      stage.js attaches the result as api.kit
 *
 *   kit.build(name, opts)            -> THREE.Group, ready to add to a scene
 *   kit.parts(name, opts)            -> [{ geometry, role, matrix, color, map, joint }]  for scenes that merge their own meshes
 *   kit.instanced(name, opts, list)  -> Group of InstancedMesh (placements [{x,y,z,ry,s}] or Matrix4); kit.matrices(list)
 *   kit.walkPath(person, points, speed, opt)
 *
 * Units are metres; opts.scale multiplies everything. opts.style is 'glow' | 'real' | 'toon' (default kit.style).
 * Elements stand on y = 0 (wall items: window and sign start at their bottom edge, frame, board and plaque are centred),
 * face +Z, and are placed with opts.position [x,y,z] and opts.yaw (degrees), or by moving the returned group.
 * See references/scene-contract.md ("Kit") for the full option list.
 */
window.D3KIT = function (THREE, api) {
  var V3 = THREE.Vector3, M4 = THREE.Matrix4, Q = THREE.Quaternion, Eul = THREE.Euler, Col = THREE.Color;
  var FONT = 'system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif';
  var UP = new V3(0, 1, 0);
  var PI = Math.PI;
  var kit = { style: 'glow' };
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  var note = (function () { var seen = {}; return function (t) { if (!seen[t]) { seen[t] = 1; console.info('[3deck] kit: ' + t); } }; })();

  // ---------- colour ----------
  // Hex colours are written as seen on screen. With sRGB output (the stage default, r149 legacy colour) lit and
  // textured colours are converted to linear; glow colours are used as written, like api.glow and api.lineMat.
  var srgbOut = function () { return api.renderer.outputEncoding === THREE.sRGBEncoding; };
  var C = function (hex, style) { var c = new Col(hex); if (style !== 'glow' && srgbOut()) c.convertSRGBToLinear(); return c; };
  var emitC = function (hex, style) { var c = C(hex, style), m = Math.max(c.r, c.g, c.b); if (m > 1) c.multiplyScalar(1 / m); return c; };
  var L = api.look;
  var RC = { body: '#9aa3ab', frame: '#c8d0d6', glass: '#1d3350', emit: '#ffd29a', dark: '#262b31', accent: '#c68a52' };
  var glowRole = function (role) {
    return { body: L.dim, frame: L.accent, glass: L.accent, dark: L.dim, accent: L.accent2, emit: L.accent }[role] || L.dim;
  };
  var WARM = '#ffd29a', COOL = '#a9cfff';

  // ---------- shared geometry ----------
  var GC = {};
  var geo = function (k, f) { return GC[k] || (GC[k] = f()); };
  var gBox = function () { return geo('box', function () { return new THREE.BoxGeometry(1, 1, 1); }); };
  var gCyl = function (ratio, seg) { ratio = Math.round(ratio * 100) / 100; seg = seg || 10; return geo('cyl' + ratio + '/' + seg, function () { return new THREE.CylinderGeometry(ratio, 1, 1, seg); }); };
  var gSph = function () { return geo('sph', function () { return new THREE.IcosahedronGeometry(1, 1); }); };
  var gPlane = function () { return geo('plane', function () { return new THREE.PlaneGeometry(1, 1); }); };
  var EC = {};
  var edgesOf = function (g) { return EC[g.uuid] || (EC[g.uuid] = new THREE.EdgesGeometry(g, 1)); };

  // ---------- collector: primitives in metres, turned into parts at the end ----------
  var _q = new Q(), _e = new Eul(0, 0, 0, 'YXZ'), _v = new V3(), _s = new V3(), _d = new V3();
  function Coll() { this.items = []; this.fx = []; this.surfaces = []; this.pivots = {}; }
  Coll.prototype.put = function (g, role, p, sc, rot, o) {
    o = o || {};
    this.items.push({ g: g, role: role, p: p, sc: sc, rot: rot, q: o.q, color: o.color, map: o.map, joint: o.joint });
    return this;
  };
  var rotOf = function (o) { return o && (o.rx || o.ry || o.rz) ? [o.rx || 0, o.ry || 0, o.rz || 0] : null; };
  // centre (x,y,z), size (w,h,d)
  Coll.prototype.box = function (role, x, y, z, w, h, d, o) { return this.put(gBox(), role, [x, y, z], [w, h, d], rotOf(o), o); };
  // base at y; radii top / bottom; o.zf squashes z
  Coll.prototype.cyl = function (role, x, y, z, rt, rb, h, o) {
    o = o || {}; var zf = o.zf || 1;
    return this.put(gCyl(rt / rb, o.seg), role, [x, y + h / 2, z], [rb, h, rb * zf], rotOf(o), o);
  };
  Coll.prototype.cone = function (role, x, y, z, r, h, o) { return this.cyl(role, x, y, z, 0, r, h, o); };
  Coll.prototype.sph = function (role, x, y, z, rx, ry, rz, o) { return this.put(gSph(), role, [x, y, z], [rx, ry == null ? rx : ry, rz == null ? rx : rz], rotOf(o), o); };
  Coll.prototype.plane = function (role, x, y, z, w, h, o) { return this.put(gPlane(), role, [x, y, z], [w, h, 1], rotOf(o), o); };
  // a square bar between two points
  Coll.prototype.beam = function (role, a, b, t, o) {
    _d.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]); var len = _d.length() || 1e-4;
    var q = new Q().setFromUnitVectors(UP, _d.normalize());
    var oo = Object.assign({}, o, { q: q });
    return this.put(gBox(), role, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2], [t, len, t], null, oo);
  };
  // a tapered round limb from a (radius r0) to b (radius r1)
  Coll.prototype.limb = function (role, a, b, r0, r1, o) {
    _d.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]); var len = _d.length() || 1e-4;
    var q = new Q().setFromUnitVectors(UP, _d.normalize());
    var oo = Object.assign({}, o, { q: q });
    return this.put(gCyl(r1 / r0, 8), role, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2], [r0, len, r0], null, oo);
  };
  Coll.prototype.halo = function (x, y, z, power, color, o) { this.fx.push(Object.assign({ type: 'halo', pos: [x, y, z], power: power, color: color }, o)); };
  Coll.prototype.pool = function (x, z, h, power, color, o) { this.fx.push(Object.assign({ type: 'pool', pos: [x, 0, z], h: h, power: power, color: color }, o)); };
  Coll.prototype.light = function (x, y, z, power, color) { this.fx.push({ type: 'light', pos: [x, y, z], power: power, color: color }); };
  // a rectangle the slide text can be mapped onto (see api.surface); centred at (x,y,z), faces +Z unless rotated
  Coll.prototype.surface = function (name, x, y, z, w, h, kind, o) { this.surfaces.push(Object.assign({ name: name, pos: [x, y, z], w: w, h: h, kind: kind }, o)); };

  var finish = function (c, S) {
    var out = [];
    c.items.forEach(function (it) {
      var q = it.q || (it.rot ? _q.setFromEuler(_e.set(it.rot[0], it.rot[1], it.rot[2], 'YXZ')).clone() : new Q());
      var m = new M4().compose(new V3(it.p[0] * S, it.p[1] * S, it.p[2] * S), q, new V3(it.sc[0] * S, it.sc[1] * S, it.sc[2] * S));
      out.push({ geometry: it.g, role: it.role, matrix: m, color: it.color || RC[it.role], map: it.map || null, joint: it.joint || null });
    });
    return out;
  };

  // ---------- the one lighting model ----------
  var light = kit.light = {
    haloSize: function (power, S) { return 1.4 * Math.sqrt(power) * (S || 1); },
    haloOpacity: function (power) { return clamp(0.28 + 0.07 * power, 0.3, 0.55); },
    poolRadius: function (power, h, S) { return 0.9 * Math.sqrt(power) * (0.6 + 0.35 * h) * (S || 1); },
    poolOpacity: function (power, h) { return clamp(0.32 * Math.sqrt(power) / (1 + 0.18 * h), 0.08, 0.5); },
    intensity: function (power) { return 0.9 * Math.sqrt(power); },
    distance: function (power, S) { return 9 * Math.sqrt(power) * (S || 1); }
  };
  kit.lightBudget = {
    max: 6, used: 0,
    take: function () { if (this.used >= this.max) return false; this.used++; return true; },
    reset: function () { this.used = 0; }
  };

  // ---------- textures (canvas, drawn once per kind) ----------
  var ANISO = Math.min(8, api.renderer.capabilities.getMaxAnisotropy ? api.renderer.capabilities.getMaxAnisotropy() : 1);
  var canvas = function (w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
  var mkTex = function (c) {
    var t = new THREE.CanvasTexture(c);
    t.encoding = srgbOut() ? THREE.sRGBEncoding : THREE.LinearEncoding; t.anisotropy = ANISO; return t;
  };
  var TC = {};
  var cached = function (k, f) { k += srgbOut() ? '|s' : '|l'; return TC[k] || (TC[k] = f()); };
  // soft round falloff, smooth to zero at the rim: no hard edge, no banding ring
  var falloff = function (name, pw) {
    return cached(name, function () {
      var c = canvas(256, 256), g = c.getContext('2d'), r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
      for (var i = 0; i <= 16; i++) { var u = i / 16, a = Math.pow(1 - u, pw); r.addColorStop(u, 'rgba(255,255,255,' + a.toFixed(4) + ')'); }
      g.fillStyle = r; g.fillRect(0, 0, 256, 256); return mkTex(c);
    });
  };
  var cellsTex = function () {
    return cached('cells', function () {
      var c = canvas(512, 320), g = c.getContext('2d'), i;
      var gr = g.createLinearGradient(0, 0, 512, 320); gr.addColorStop(0, '#0b2760'); gr.addColorStop(1, '#16418a');
      g.fillStyle = gr; g.fillRect(0, 0, 512, 320);
      var cw = 512 / 10, ch = 320 / 6;
      g.strokeStyle = 'rgba(150,185,230,0.28)'; g.lineWidth = 1.5;
      for (i = 0; i < 10; i++) { g.beginPath(); g.moveTo(i * cw + cw / 3, 0); g.lineTo(i * cw + cw / 3, 320); g.moveTo(i * cw + 2 * cw / 3, 0); g.lineTo(i * cw + 2 * cw / 3, 320); g.stroke(); }
      g.strokeStyle = 'rgba(170,200,238,0.62)'; g.lineWidth = 4;
      for (i = 0; i <= 10; i++) { g.beginPath(); g.moveTo(i * cw, 0); g.lineTo(i * cw, 320); g.stroke(); }
      for (i = 0; i <= 6; i++) { g.beginPath(); g.moveTo(0, i * ch); g.lineTo(512, i * ch); g.stroke(); }
      return mkTex(c);
    });
  };
  var screenTex = function (kind, a1, a2) {
    return cached('screen' + kind + a1 + a2, function () {
      var c = canvas(512, 288), g = c.getContext('2d'), i;
      var rect = function (x, y, w, h, f, al) { g.globalAlpha = al == null ? 1 : al; g.fillStyle = f; g.fillRect(x, y, w, h); g.globalAlpha = 1; };
      rect(0, 0, 512, 288, '#07111b');
      rect(0, 0, 512, 28, '#0e2132');
      for (i = 0; i < 3; i++) rect(12 + i * 18, 9, 10, 10, i ? '#35506a' : a1);
      if (kind === 'blank') { rect(0, 28, 512, 260, '#0a1621'); return mkTex(c); }
      if (kind === 'doc') {
        rect(60, 48, 392, 20, a1, 0.9);
        for (i = 0; i < 9; i++) rect(60, 92 + i * 22, i % 4 === 3 ? 240 : 392, 10, '#6f879c', 0.7);
        rect(60, 300 - 40, 0, 0, a2); return mkTex(c);
      }
      if (kind === 'chart') {
        rect(40, 56, 432, 200, '#0c1a28');
        g.strokeStyle = a1; g.lineWidth = 7; g.lineJoin = 'round'; g.beginPath();
        [0.2, 0.45, 0.35, 0.6, 0.5, 0.78, 0.7, 0.9].forEach(function (v, k) { g[k ? 'lineTo' : 'moveTo'](60 + k * 55, 240 - v * 160); });
        g.stroke();
        g.strokeStyle = a2; g.lineWidth = 6; g.beginPath();
        [0.1, 0.2, 0.3, 0.28, 0.4, 0.38, 0.5, 0.55].forEach(function (v, k) { g[k ? 'lineTo' : 'moveTo'](60 + k * 55, 240 - v * 160); });
        g.stroke(); return mkTex(c);
      }
      rect(0, 28, 84, 260, '#0b1a28');
      for (i = 0; i < 5; i++) rect(16, 52 + i * 34, 52, 12, i === 1 ? a1 : '#5f7a92', 0.8);
      for (i = 0; i < 3; i++) { rect(104 + i * 134, 48, 124, 64, '#102a3d'); rect(114 + i * 134, 60, 60, 16, i === 0 ? a1 : a2, 0.95); rect(114 + i * 134, 88, 90, 9, '#6f879c', 0.8); }
      [0.4, 0.6, 0.5, 0.8, 0.7, 0.9, 0.65, 0.85].forEach(function (v, k) { rect(108 + k * 28, 268 - v * 118, 18, v * 118, a1, 0.85); });
      g.strokeStyle = a2; g.lineWidth = 5; g.lineJoin = 'round'; g.beginPath();
      [0.3, 0.5, 0.4, 0.7, 0.55, 0.85].forEach(function (v, k) { g[k ? 'lineTo' : 'moveTo'](360 + k * 27, 262 - v * 110); });
      g.stroke();
      return mkTex(c);
    });
  };
  var signTex = function (text, fg, bg, edge) {
    return cached('sign' + text + fg + bg + edge, function () {
      var px = 96, g0 = canvas(8, 8).getContext('2d'), font = '700 ' + px + 'px ' + FONT;
      g0.font = font;
      var tw = Math.ceil(g0.measureText(text).width), pad = px * 0.55, w = Math.min(2048, tw + pad * 2), h = Math.round(px * 1.75);
      var c = canvas(w, h), g = c.getContext('2d');
      g.fillStyle = bg; g.fillRect(0, 0, w, h);
      g.strokeStyle = edge; g.lineWidth = 6; g.strokeRect(10, 10, w - 20, h - 20);
      g.font = font; g.fillStyle = fg; g.textBaseline = 'middle'; g.textAlign = 'center';
      g.fillText(text, w / 2, h / 2 + px * 0.04);
      var t = mkTex(c); t.userData = { sign: text };   // verify.mjs contrast: which words are written here
      return { tex: t, aspect: w / h };
    });
  };
  var artTex = function (seed) {
    return cached('art' + seed, function () {
      var c = canvas(384, 288), g = c.getContext('2d'), r = api.rnd(seed || 7);
      var pal = ['#d9c7a6', '#b8573f', '#2f5d6b', '#e0b04a', '#6c8f7a', '#27324a', '#c98b9b'];
      g.fillStyle = pal[(r() * 3) | 0]; g.fillRect(0, 0, 384, 288);
      for (var i = 0; i < 6; i++) {
        g.fillStyle = pal[(r() * pal.length) | 0]; g.globalAlpha = 0.85;
        if (i % 2) { g.beginPath(); g.arc(40 + r() * 300, 40 + r() * 200, 30 + r() * 60, 0, PI * 2); g.fill(); }
        else g.fillRect(r() * 250, r() * 180, 60 + r() * 130, 40 + r() * 100);
      }
      g.globalAlpha = 1; g.strokeStyle = '#1c2230'; g.lineWidth = 6; g.beginPath();
      g.moveTo(0, 60 + r() * 160); g.bezierCurveTo(120, r() * 288, 260, r() * 288, 384, 60 + r() * 160); g.stroke();
      return mkTex(c);
    });
  };

  // ---------- materials: one shared instance per style and class ----------
  var ramp = null;
  var toonRamp = function () {
    if (ramp) return ramp;
    ramp = new THREE.DataTexture(new Uint8Array([96, 94, 118, 255, 150, 146, 168, 255, 205, 200, 214, 255, 255, 255, 255, 255]), 4, 1, THREE.RGBAFormat);
    ramp.minFilter = ramp.magFilter = THREE.NearestFilter; ramp.generateMipmaps = false; ramp.needsUpdate = true; return ramp;
  };
  var MC = {};
  var classMat = function (style, cls, map) {
    var key = style + '|' + cls + '|' + (map ? map.uuid : '');
    if (MC[key]) return MC[key];
    var m, base = { vertexColors: true };
    if (map) base.map = map;
    if (cls === 'emit') m = new THREE.MeshBasicMaterial(Object.assign(base, { toneMapped: false }));
    else if (style === 'glow') {
      if (cls === 'glass') m = new THREE.MeshBasicMaterial(Object.assign(base, { transparent: true, opacity: 0.22, depthWrite: false }));
      else m = new THREE.MeshBasicMaterial(Object.assign(base, map ? {} : { transparent: true, opacity: 0.58, depthWrite: false }));
    } else if (style === 'toon') {
      m = new THREE.MeshToonMaterial(Object.assign(base, { gradientMap: toonRamp() }, cls === 'glass' && !map ? { transparent: true, opacity: 0.55, depthWrite: false } : {}));   // a glass face with a texture (solar cells) is opaque
    } else {
      m = new THREE.MeshStandardMaterial(Object.assign(base, { envMap: kit.env(), envMapIntensity: kit.envLevel }, cls === 'glass' && !map ? { transparent: true, opacity: 0.42, depthWrite: false } : {}));
      m.onBeforeCompile = pbr; m.customProgramCacheKey = function () { return 'd3rm'; };
    }
    return (MC[key] = m);
  };
  // real style. Each part's roughness and metalness ride in a vertex attribute (rm, from its role), so a whole element
  // stays one draw call. The light probe gives reflections only, no diffuse light: the scene's own lights set how bright
  // things are, and a probe that also lit them would flatten every scene the same way.
  var RM = { body: [0.4, 0.05], frame: [0.3, 0.7], dark: [0.55, 0.15], accent: [0.35, 0.1], glass: [0.06, 0], emit: [1, 0], map: [0.28, 0] };
  var irr = function (s) {
    s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometry.normal );', ''));
  };
  var pbr = function (s) {
    irr(s);
    s.vertexShader = 'attribute vec2 rm;\nvarying vec2 vRM;\n' + s.vertexShader.replace('#include <color_vertex>', '#include <color_vertex>\nvRM = rm;');
    s.fragmentShader = 'varying vec2 vRM;\n' + s.fragmentShader
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vRM.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vRM.y;');
  };
  // the same probe on any standard material of the scene's own (space.js: floors, walls, furniture)
  kit.probe = function (m, k) {
    m.envMap = kit.env(); m.envMapIntensity = kit.envLevel * (k == null ? 1 : k); m.onBeforeCompile = irr; m.customProgramCacheKey = function () { return 'd3irr'; };
    return m;
  };
  // a studio light probe drawn once: a dim room, a broad soft panel overhead, two tall strips at the sides and a low
  // warm bounce, so paint, metal, glass and screens catch clean highlights in every scene
  var ENV = null;
  kit.envLevel = 1;
  kit.env = function () {
    if (ENV) return ENV;
    var s = new THREE.Scene(), g = new THREE.SphereGeometry(10, 24, 12), c = [], p = g.attributes.position;
    for (var i = 0; i < p.count; i++) { var y = p.getY(i) / 10, v = y > 0 ? 0.22 + 0.2 * y : 0.22 + 0.16 * y; c.push(v, v, v * 1.04); }
    g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
    s.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
    var panel = function (w, h, x, y, z, k, col) {
      var m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new Col(col || '#ffffff').multiplyScalar(k), side: THREE.DoubleSide }));
      m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
    };
    panel(9, 6, 0, 8.5, 1, 4.5); panel(2, 9, -8.5, 2, 2, 2.6); panel(2, 9, 8.5, 2.5, -1, 2.2); panel(12, 2.5, 0, -3, -8.5, 0.6, '#ffe2c0');
    var pm = new THREE.PMREMGenerator(api.renderer);
    ENV = pm.fromScene(s, 0.02).texture; pm.dispose();
    return ENV;
  };
  var edgeMat = null;
  var lineMaterial = function () {
    return edgeMat || (edgeMat = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.9, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
  };
  var outU = { uRes: { value: new THREE.Vector2(1280, 720) }, uPx: { value: 1.7 }, uCol: { value: new Col('#232846') } };
  var outMat = null;
  var outlineMaterial = function () {
    if (outMat) return outMat;
    var sz = function () { outU.uRes.value.set(window.innerWidth || 1280, window.innerHeight || 720); };
    sz(); window.addEventListener('resize', sz);
    outMat = new THREE.ShaderMaterial({
      uniforms: outU, side: THREE.BackSide,
      vertexShader: [
        'attribute vec3 onrm; uniform vec2 uRes; uniform float uPx;',
        'void main(){ vec4 q = vec4(position, 1.0); vec3 n = onrm;',
        '#ifdef USE_INSTANCING',
        ' q = instanceMatrix * q; n = mat3(instanceMatrix) * n;',
        '#endif',
        ' vec4 p = projectionMatrix * modelViewMatrix * q;',
        ' vec2 d = normalize((normalMatrix * n).xy + vec2(1e-5));',
        ' float k = clamp(150.0 / max(p.w, 1.0), 0.4, 1.0);',
        ' p.xy += d * (uPx * k) * 2.0 / uRes * p.w;',
        ' gl_Position = p; }'].join('\n'),
      fragmentShader: 'uniform vec3 uCol; void main(){ gl_FragColor = vec4(uCol, 1.0); }'
    });
    return outMat;
  };

  // ---------- merging parts into a few meshes ----------
  var _m3 = new THREE.Matrix3(), _p = new V3(), _n = new V3();
  var mergeGeo = function (list, withUV) {
    var count = 0;
    list.forEach(function (p) { var g = p.geometry; count += g.index ? g.index.count : g.attributes.position.count; });
    var pos = new Float32Array(count * 3), nor = new Float32Array(count * 3), uv = new Float32Array(count * 2), col = new Float32Array(count * 3), rm = new Float32Array(count * 2), o = 0;
    list.forEach(function (p) {
      var g = p.geometry, pa = g.attributes.position, na = g.attributes.normal, ua = g.attributes.uv, ix = g.index, r = p.rm || RM.body;
      var n = ix ? ix.count : pa.count; _m3.getNormalMatrix(p.matrix);
      for (var k = 0; k < n; k++, o++) {
        var i = ix ? ix.getX(k) : k;
        _p.fromBufferAttribute(pa, i).applyMatrix4(p.matrix); _n.fromBufferAttribute(na, i).applyMatrix3(_m3).normalize();
        pos[o * 3] = _p.x; pos[o * 3 + 1] = _p.y; pos[o * 3 + 2] = _p.z;
        nor[o * 3] = _n.x; nor[o * 3 + 1] = _n.y; nor[o * 3 + 2] = _n.z;
        if (ua) { uv[o * 2] = ua.getX(i); uv[o * 2 + 1] = ua.getY(i); }
        col[o * 3] = p.rgb.r; col[o * 3 + 1] = p.rgb.g; col[o * 3 + 2] = p.rgb.b;
        rm[o * 2] = r[0]; rm[o * 2 + 1] = r[1];
      }
    });
    var bg = new THREE.BufferGeometry();
    bg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); bg.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    bg.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); bg.setAttribute('color', new THREE.BufferAttribute(col, 3)); bg.setAttribute('rm', new THREE.BufferAttribute(rm, 2));
    return bg;
  };
  // A box with rounded edges (one bevel step, smooth normals) at its real size: the edges catch the light the way a made
  // thing's do, where a sharp box reads as a toy block. Indexed, so space.js can share it.
  var CH = {};
  var chamfer = kit.chamfer = function (w, h, d, r) {
    var key = [w, h, d, r].map(function (v) { return Math.round(v * 4000); }).join();
    if (CH[key]) return CH[key];
    var H = [w / 2, h / 2, d / 2], A = [H[0] - r, H[1] - r, H[2] - r], P = [], N = [], s = [0, 0, 0];
    var V = function (ax) { var p = [s[0] * A[0], s[1] * A[1], s[2] * A[2]], n = [0, 0, 0]; p[ax] = s[ax] * H[ax]; n[ax] = s[ax]; return [p, n]; };
    var tri = function (a, b, c) {
      var u = [0, 1, 2].map(function (i) { return b[0][i] - a[0][i]; }), v = [0, 1, 2].map(function (i) { return c[0][i] - a[0][i]; });
      var x = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      if ([0, 1, 2].reduce(function (t, i) { return t + x[i] * (a[1][i] + b[1][i] + c[1][i]); }, 0) < 0) { var t = b; b = c; c = t; }
      [a, b, c].forEach(function (q) { P.push(q[0][0], q[0][1], q[0][2]); N.push(q[1][0], q[1][1], q[1][2]); });
    };
    var quad = function (a, b, c, d) { tri(a, b, c); tri(a, c, d); };
    var at = function (ax, va, u, vu, v, vv) { s[ax] = va; s[u] = vu; s[v] = vv; };
    var SQ = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
    for (var ax = 0; ax < 3; ax++) {
      var u = (ax + 1) % 3, v = (ax + 2) % 3;
      [-1, 1].forEach(function (g) {   // the flat face across ax, then the edge running along ax
        quad.apply(null, SQ.map(function (q) { at(ax, g, u, q[0], v, q[1]); return V(ax); }));
        [-1, 1].forEach(function (g2) {
          at(ax, -1, u, g, v, g2); var a = V(u), d = V(v); at(ax, 1, u, g, v, g2); quad(a, V(u), V(v), d);
        });
      });
    }
    [-1, 1].forEach(function (x) { [-1, 1].forEach(function (y) { [-1, 1].forEach(function (z) { s = [x, y, z]; tri(V(0), V(1), V(2)); }); }); });
    var bg = new THREE.BufferGeometry();
    bg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); bg.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
    bg.setIndex(P.map(function (_, i) { return i; }).slice(0, P.length / 3));
    return (CH[key] = bg);
  };
  var _bq = new Q(), _bp = new V3(), _bs = new V3();
  var bevel = function (q, S) {   // a scaled unit box -> a chamfered box at its size, for solid parts in real and toon
    q.matrix.decompose(_bp, _bq, _bs);
    var w = Math.abs(_bs.x), h = Math.abs(_bs.y), d = Math.abs(_bs.z), r = Math.min(0.25 * Math.min(w, h, d), 0.02 * S);
    if (r < 0.0025 * S) return;
    q.geometry = chamfer(w, h, d, r); q.matrix = new M4().compose(_bp, _bq, new V3(1, 1, 1));
  };
  // smoothed copy of the normals for the outline hull: vertices at the same place share one direction
  var smoothNormals = function (bg) {
    var P = bg.attributes.position.array, N = bg.attributes.normal.array, acc = {}, keys = [], i;
    for (i = 0; i < P.length / 3; i++) {
      var k = Math.round(P[i * 3] * 400) + ',' + Math.round(P[i * 3 + 1] * 400) + ',' + Math.round(P[i * 3 + 2] * 400);
      keys.push(k); var a = acc[k] || (acc[k] = [0, 0, 0]); a[0] += N[i * 3]; a[1] += N[i * 3 + 1]; a[2] += N[i * 3 + 2];
    }
    var out = new Float32Array(P.length);
    for (i = 0; i < keys.length; i++) { var s = acc[keys[i]], l = Math.hypot(s[0], s[1], s[2]) || 1; out[i * 3] = s[0] / l; out[i * 3 + 1] = s[1] / l; out[i * 3 + 2] = s[2] / l; }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', bg.attributes.position); g.setAttribute('onrm', new THREE.BufferAttribute(out, 3));
    return g;
  };

  // one group of parts -> meshes in `target`. inst: matrices for InstancedMesh, or null
  var fill = function (list, o, style, target, off, inst) {
    var buckets = {}, order = [], lines = [];
    list.forEach(function (p) {
      var q = { geometry: p.geometry, role: p.role, matrix: off ? new M4().multiplyMatrices(off, p.matrix) : p.matrix, map: p.map };
      q.rgb = p.role === 'emit' ? emitC(p.color, style) : p.map ? new Col(1, 1, 1) : style === 'glow' ? C(glowRole(p.role), style).multiplyScalar(0.16) : C(p.color, style);
      if (p.map && p.color && p.role !== 'emit' && style !== 'glow') q.rgb = new Col(1, 1, 1);
      q.rm = p.map ? RM.map : RM[p.role];
      if (style !== 'glow' && p.geometry === GC.box && !p.map && p.role !== 'glass' && p.role !== 'emit') bevel(q, o.S || 1);
      var ov = o.materials && o.materials[p.role];
      var key = ov ? 'o:' + p.role : p.map ? 'm:' + p.map.uuid + p.role : p.role === 'emit' ? 'emit' : p.role === 'glass' ? 'glass' : 'solid';
      var b = buckets[key]; if (!b) { b = buckets[key] = { list: [], mat: ov || null, cls: p.role === 'emit' ? 'emit' : p.role === 'glass' ? 'glass' : 'solid', map: p.map, key: key }; order.push(b); }
      b.list.push(q);
      if (style === 'glow' && !inst && p.role !== 'emit' && !p.map) lines.push(q);
    });
    order.forEach(function (b) {
      var bg = mergeGeo(b.list), mat = b.mat || classMat(style, b.cls, b.map), mesh;
      if (inst) { mesh = new THREE.InstancedMesh(bg, mat, inst.length); inst.forEach(function (m, k) { mesh.setMatrixAt(k, m); }); mesh.frustumCulled = false; }
      else mesh = new THREE.Mesh(bg, mat);
      mesh.userData.kitBucket = b.key;
      target.add(mesh);
      if (style === 'toon' && b.cls !== 'emit' && b.cls !== 'glass' && o.outline !== false && !b.mat) {
        var oh = smoothNormals(bg), hull;
        if (inst) { hull = new THREE.InstancedMesh(oh, outlineMaterial(), inst.length); inst.forEach(function (m, k) { hull.setMatrixAt(k, m); }); hull.frustumCulled = false; }
        else hull = new THREE.Mesh(oh, outlineMaterial());
        hull.renderOrder = -1; target.add(hull);
      }
    });
    if (lines.length) {
      var pts = [], cols = [];
      lines.forEach(function (q) {
        var e = edgesOf(q.geometry).attributes.position, c = C(glowRole(q.role), 'glow').multiplyScalar(q.role === 'dark' ? 0.55 : 0.9);
        for (var i = 0; i < e.count; i++) { _p.fromBufferAttribute(e, i).applyMatrix4(q.matrix); pts.push(_p.x, _p.y, _p.z); cols.push(c.r, c.g, c.b); }
      });
      var lg = new THREE.BufferGeometry();
      lg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); lg.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
      var ls = new THREE.LineSegments(lg, lineMaterial()); target.add(ls);
    }
  };

  var haloMats = {}, poolMats = {}, unitPlane = null;
  var haloMat = function (color, opacity) {
    var k = color + '|' + opacity.toFixed(3);
    return haloMats[k] || (haloMats[k] = new THREE.SpriteMaterial({ map: falloff('halo', 2.6), color: emitC(color, 'glow'), opacity: opacity, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false }));
  };
  var poolMat = function (color, opacity) {
    var k = color + '|' + opacity.toFixed(3);
    return poolMats[k] || (poolMats[k] = new THREE.MeshBasicMaterial({ map: falloff('pool', 2.0), color: emitC(color, 'glow'), opacity: opacity, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
  };

  // ---------- elements ----------
  var E = {};
  var pick = function (r, a) { return a[Math.min(a.length - 1, (r() * a.length) | 0)]; };

  E.lamp = function (c, o) {
    var v = o.variant || 'street', on = o.on !== false, col = o.color || WARM, lens = on ? 'emit' : 'glass';
    var P = o.power;
    if (v === 'street') {
      var H = 6, A = 1.7, ya = H + 0.1, lx = A + 0.2; P = P || 6;
      c.cyl('body', 0, 0, 0, 0.16, 0.2, 0.35, { color: '#3b424a' });
      c.cyl('body', 0, 0.35, 0, 0.055, 0.09, H - 0.3, { color: '#3b424a' });
      c.cyl('frame', 0, H - 0.2, 0, 0.1, 0.1, 0.1, { color: '#59616a' });
      c.beam('body', [0, H - 0.2, 0], [0.5, ya + 0.22, 0], 0.075, { color: '#3b424a' });
      c.beam('body', [0.5, ya + 0.22, 0], [A, ya + 0.04, 0], 0.07, { color: '#3b424a' });
      c.box('frame', lx, ya, 0, 1.15, 0.15, 0.44, { color: '#2a3036' });
      c.box('frame', lx + 0.55, ya - 0.01, 0, 0.2, 0.12, 0.34, { color: '#2a3036' });
      c.box('dark', lx - 0.05, ya + 0.1, 0, 0.9, 0.06, 0.34, { color: '#1c2024' });
      c.box(lens, lx, ya - 0.1, 0, 0.92, 0.06, 0.34, { color: col });
      var by = ya - 0.14;
      if (on) { c.halo(lx, by - 0.05, 0, P, col); if (o.pool !== false) c.pool(lx, 0, by, P, col); c.light(lx, by - 0.3, 0, P, col); }
    } else if (v === 'wall') {
      P = P || 1.4;
      c.box('dark', 0, 0.12, 0.015, 0.14, 0.26, 0.03, { color: '#2a3036' });
      c.beam('frame', [0, 0.14, 0.03], [0, 0.1, 0.2], 0.03, { color: '#59616a' });
      c.cyl('accent', 0, -0.14, 0.22, 0.09, 0.15, 0.24, { color: '#e8dcc0' });
      c.cyl('frame', 0, 0.1, 0.22, 0.03, 0.03, 0.04, { color: '#59616a' });
      c.sph(lens, 0, -0.13, 0.22, 0.075, 0.075, 0.075, { color: col });
      if (on) { c.halo(0, -0.18, 0.22, P, col, { lift: 0.4 }); c.light(0, -0.35, 0.3, P, col); if (o.pool) c.pool(0, 0.3, 1.5, P, col); }
    } else if (v === 'desk') {
      P = P || 0.18;
      c.cyl('dark', 0, 0, 0, 0.085, 0.1, 0.025, { color: '#262b31' });
      c.beam('frame', [0, 0.025, 0], [0, 0.27, -0.1], 0.016, { color: '#c8d0d6' });
      c.beam('frame', [0, 0.27, -0.1], [0, 0.4, 0.08], 0.016, { color: '#c8d0d6' });
      c.sph('frame', 0, 0.27, -0.1, 0.022);
      c.cyl('accent', 0, 0.3, 0.1, 0.05, 0.125, 0.15, { rx: -0.45, color: '#2f6f62' });
      c.sph(lens, 0, 0.33, 0.12, 0.04, 0.04, 0.04, { color: col });
      if (on) { c.halo(0, 0.32, 0.14, P, col); if (o.pool !== false) c.pool(0, 0.26, 0.3, P, col); c.light(0, 0.3, 0.16, P, col); }
    } else if (v === 'floor') {
      // standing lamp: weighted base, thin pole, lit drum shade. o.height (default 1.6)
      var Hf = o.height || 1.6; P = P || 1.0;
      c.cyl('dark', 0, 0, 0, 0.16, 0.16, 0.02, { color: '#1d1d1d', seg: 20 });
      c.cyl('dark', 0, 0.02, 0, 0.012, 0.012, Hf - 0.2, { color: '#262626', seg: 8 });
      c.cyl(lens, 0, Hf - 0.28, 0, 0.13, 0.2, 0.3, { color: col, seg: 24 });
      if (on) { c.halo(0, Hf - 0.13, 0, P, col); if (o.pool !== false) c.pool(0, 0, Hf, P, col); c.light(0, Hf - 0.2, 0, P, col); }
    } else if (v === 'pendant') {
      // linear pendant hung from the ceiling: o.height (ceiling, default 3.7), o.drop (cable length, 1.1), o.length (bar, 1.9)
      var Hc = o.height || 3.7, dr = o.drop || 1.1, Lw = o.length || 1.9, by = Hc - dr; P = P || 0.8;
      [-1, 1].forEach(function (s) { c.cyl('dark', s * Lw * 0.37, by, 0, 0.004, 0.004, dr, { color: '#1d1d1d', seg: 4 }); });
      c.box('dark', 0, by, 0, Lw, 0.06, 0.16, { color: '#242424' });
      c.box(lens, 0, by - 0.035, 0, Lw * 0.95, 0.012, 0.1, { color: col });
      if (on) { c.halo(0, by - 0.15, 0, P, col); c.light(0, by - 0.3, 0, P, col); }
    } else {
      P = P || 0.8;
      c.cyl('body', 0, 0, 0, 0.1, 0.11, 0.06, { color: '#4a525a' });
      c.cyl('body', 0, 0.06, 0, 0.09, 0.09, 0.5, { color: '#4a525a', seg: 12 });
      c.cyl(lens, 0, 0.56, 0, 0.097, 0.097, 0.13, { color: col, seg: 12 });
      c.cyl('frame', 0, 0.69, 0, 0.1, 0.1, 0.06, { color: '#b8c0c8', seg: 12 });
      c.cone('frame', 0, 0.75, 0, 0.09, 0.07, { color: '#b8c0c8', seg: 12 });
      if (on) { c.halo(0, 0.62, 0, P, col); if (o.pool !== false) c.pool(0, 0, 0.62, P, col); c.light(0, 0.7, 0, P, col); }
    }
  };

  E.window = function (c, o) {
    var w = o.w || 1.2, h = o.h || 1.5, lit = o.lit !== false, tone = o.tone === 'cool' ? COOL : WARM, col = o.color || tone;
    var cols = o.cols || 2, rows = o.rows || 3, bar = 0.06, mw = 0.028;
    // the pane sits just proud of the wall plane (z = 0) so the two never share a depth
    if (o.view) lit = false;   // a view: only clear glass in the frame, so what is behind the wall shows through
    if (!o.view) c.box('dark', 0, h / 2, 0.006, w, h, 0.004, { color: '#10151b' });
    if (lit) c.box('emit', 0, h / 2, 0.014, w, h, 0.008, { color: col });
    else c.box('glass', 0, h / 2, 0.014, w, h, 0.008, { color: '#3a5578' });
    if (o.figure) {
      var fx = w * 0.12, fb = h * 0.34;
      c.cyl('dark', fx, fb, 0.02, 0.16, 0.24, h * 0.34, { color: '#1b1f27', zf: 0.5 });
      c.sph('dark', fx, fb + h * 0.34 + 0.15, 0.02, 0.1, 0.12, 0.1, { color: '#1b1f27' });
    }
    if (o.curtains) {
      var cw = w * 0.3, cc = o.curtains === true ? '#b8654f' : o.curtains;
      [-1, 1].forEach(function (s) {
        for (var i = 0; i < 3; i++) c.box('accent', s * (w / 2 - cw / 2 - 0.02 + (i - 1) * cw * 0.3), h / 2 - 0.04, 0.035 + (i % 2) * 0.025, cw * 0.38, h - 0.14, 0.03, { color: cc });
      });
      c.cyl('frame', 0, h - 0.06, 0.05, 0.016, 0.016, w + 0.04, { rz: PI / 2, color: '#59616a' });
    }
    c.box('frame', 0, h - bar / 2, 0.03, w + 0.04, bar, 0.1, { color: '#d8d2c4' });
    c.box('frame', 0, bar / 2, 0.03, w + 0.04, bar, 0.1, { color: '#d8d2c4' });
    c.box('frame', -w / 2 + bar / 2 - 0.01, h / 2, 0.03, bar, h, 0.1, { color: '#d8d2c4' });
    c.box('frame', w / 2 - bar / 2 + 0.01, h / 2, 0.03, bar, h, 0.1, { color: '#d8d2c4' });
    var i;
    for (i = 1; i < cols; i++) c.box('frame', -w / 2 + w * i / cols, h / 2, 0.04, mw, h - bar, 0.05, { color: '#d8d2c4' });
    for (i = 1; i < rows; i++) c.box('frame', 0, h * i / rows, 0.04, w - bar, mw, 0.05, { color: '#d8d2c4' });
    c.box('body', 0, -0.03, 0.09, w + 0.28, 0.05, 0.22, { color: '#a9a396' });
    c.box('body', 0, h + 0.05, 0.05, w + 0.2, 0.08, 0.12, { color: '#a9a396' });
    if (lit) c.halo(0, h / 2, 0.1, o.power || 1.2 * w * h, col, { lift: 0.45 });
  };

  E.screen = function (c, o) {
    var w = o.w || 1.6, h = w * 9 / 16, stand = o.stand !== false, y0 = stand ? 0.26 : 0, ft = 0.035;
    var a1 = o.color || L.accent, a2 = o.color2 || L.accent2, kind = o.content || (o.surface ? 'blank' : 'dashboard');
    var map = screenTex(kind, a1, a2), cy = y0 + h / 2 + ft;
    c.box('dark', 0, cy, 0, w + ft * 2, h + ft * 2, 0.045, { color: '#16191d' });
    // the face stands 1 cm proud of the bezel (front at 0.0225): seen from far off, or scaled up, a closer face fights it for depth
    c.plane('emit', 0, cy, 0.0325, w, h, { color: '#ffffff', map: map });
    if (stand) {
      c.box('dark', 0, y0 / 2 + 0.02, -0.04, 0.07, y0 + 0.04, 0.03, { color: '#2a2f35' });
      c.box('dark', 0, 0.01, -0.02, 0.42, 0.02, 0.24, { color: '#2a2f35' });
    }
    c.halo(0, cy, -0.06, o.power || 0.45 * w * h + 0.2, a1, { op: 0.16 });
    if (o.surface) c.surface(o.surface, 0, cy, 0.035, w, h, 'screen');
  };

  // billboard: a large digital screen, the carrier for a page of words outdoors (a street, a square, a station). variant
  // 'wall' (default: on a facade, its back at z = 0) or 'pole' (on posts; o.base = height of the face's bottom edge, default 3).
  // w (default 6 m), h (default w * 9 / 16), face (the face colour, dark by default so light text reads), color (the light it
  // throws on the ground), power. surface: the face (kind 'screen'). No halo in front of the face: it would wash over the words.
  E.billboard = function (c, o) {
    var w = o.w || 6, h = o.h || w * 9 / 16, v = o.variant || 'wall', b = clamp(w * 0.025, 0.08, 0.22);
    var base = o.base != null ? o.base : v === 'pole' ? 3 : 0, cy = base + h / 2, z = v === 'wall' ? 0.16 : 0;
    var col = o.color || L.accent2, face = o.face || '#0c1722';
    c.box('dark', 0, cy, z - 0.08, w + 2 * b, h + 2 * b, 0.16, { color: '#15181c' });
    c.box('frame', 0, cy + h / 2 + b * 0.8, z, w + 2 * b, b * 0.45, 0.08, { color: '#2c3239' });
    c.box('frame', 0, cy - h / 2 - b * 0.8, z, w + 2 * b, b * 0.45, 0.08, { color: '#2c3239' });
    c.plane('emit', 0, cy, z + 0.002, w, h, { color: face });
    if (v === 'pole') {
      (w > 4 ? [-w * 0.3, w * 0.3] : [0]).forEach(function (x) {
        c.box('dark', x, (base - b) / 2, z - 0.3, 0.24, base - b, 0.24, { color: '#2a2f35' });
        c.box('dark', x, 0.04, z - 0.3, 0.6, 0.08, 0.6, { color: '#2a2f35' });
      });
      c.box('frame', 0, base - b - 0.05, z - 0.2, w * 0.9, 0.08, 0.3, { color: '#3a4149' });
    } else {
      [-1, 1].forEach(function (sx) { c.box('dark', sx * w * 0.36, cy, z / 2 - 0.08, 0.1, h * 0.7, z, { color: '#2a2f35' }); });
    }
    var pw = o.power || clamp(0.08 * w * h, 0.6, 3);
    c.pool(0, z + Math.min(3, 0.4 * cy + 0.8), cy, pw, col, { aspect: w / Math.max(2, h) });
    c.light(0, cy - h * 0.2, z + 2.2, pw, col);
    if (o.surface) c.surface(o.surface, 0, cy, z + 0.004, w, h, 'screen');
  };

  E.solarArray = function (c, o) {
    var rows = o.rows || 2, cols = o.cols || 4, t = clamp(o.tilt || 32, 30, 35) * PI / 180, pw = 1.7, ph = 1.0, th = 0.04, clear = 0.5;
    var cs = Math.cos(t), sn = Math.sin(t), pitch = ph * cs + 1.7 * ph * sn, W = cols * pw + (cols - 1) * 0.02, map = cellsTex();
    var surf = function (y, z) { return [y, z]; };
    for (var r = 0; r < rows; r++) {
      var z0 = -r * pitch, lowY = clear, lowZ = z0 + ph * cs / 2, hiY = clear + ph * sn, hiZ = z0 - ph * cs / 2;
      // face normal points up and toward +Z: rotate a +Z-facing plane about X by -(90 - tilt)
      var rx = -(PI / 2 - t);
      for (var k = 0; k < cols; k++) {
        var x = -W / 2 + pw / 2 + k * (pw + 0.02), my = (lowY + hiY) / 2, mz = (lowZ + hiZ) / 2;
        c.box('frame', x, my, mz, pw, th, ph, { rx: -t, color: '#cfd5da' });
        var n = [0, cs, sn];
        c.plane('glass', x + 0, my + n[1] * (th / 2 + 0.002), mz + n[2] * (th / 2 + 0.002), pw - 0.1, ph - 0.1, { rx: rx, map: map });
      }
      // A-frame racks at every column edge: front leg, rear leg, brace, ground rail
      for (var j = 0; j <= cols; j++) {
        var xr = -W / 2 + j * (pw + 0.02) - (j ? 0.01 : 0) - (j === cols ? 0 : 0);
        xr = clamp(xr, -W / 2 + 0.05, W / 2 - 0.05);
        var low = [xr, lowY - 0.02, lowZ + 0.02], hi = [xr, hiY - 0.03, hiZ];
        var fl = [xr, 0, lowZ + 0.02], rl = [xr, 0, hiZ - ph * 0.45];
        c.beam('frame', low, hi, 0.04, { color: '#cfd5da' });
        c.beam('frame', fl, low, 0.035, { color: '#b4bcc3' });
        c.beam('frame', rl, [hi[0], hi[1] - 0.04, hi[2]], 0.035, { color: '#b4bcc3' });
        c.box('dark', xr, 0.03, lowZ + 0.02, 0.1, 0.06, 0.12, { color: '#6b727a' });
        c.box('dark', xr, 0.03, rl[2], 0.1, 0.06, 0.12, { color: '#6b727a' });
      }
    }
    if (o.inverter !== false) {
      var ix = W / 2 + 0.9, iz = -(rows - 1) * pitch / 2;
      c.box('dark', ix - 0.2, 0.22, iz, 0.06, 0.44, 0.06, { color: '#5b626a' });
      c.box('dark', ix + 0.2, 0.22, iz, 0.06, 0.44, 0.06, { color: '#5b626a' });
      c.box('body', ix, 0.78, iz, 0.62, 0.74, 0.24, { color: '#d6dadd' });
      c.box('frame', ix, 0.96, iz + 0.125, 0.4, 0.18, 0.012, { color: '#2a3036' });
      c.box('accent', ix, 0.66, iz + 0.125, 0.12, 0.05, 0.012, { color: '#3f8f6d' });
      // cable: a shallow sag from the array edge to the inverter, as short straight runs
      var ax = W / 2 - 0.1, az = iz, pts = [], s;
      for (s = 0; s <= 6; s++) { var u = s / 6; pts.push([ax + (ix - 0.1 - ax) * u, 0.03 + 0.08 * Math.sin(PI * u) * 0, az + 0.05 + 0.3 * Math.sin(PI * u) * 0.5]); }
      c.beam('dark', [ax, 0.12, az], [ax, 0.03, az + 0.2], 0.03, { color: '#1b1e22' });
      for (s = 0; s < pts.length - 1; s++) c.beam('dark', pts[s], pts[s + 1], 0.03, { color: '#1b1e22' });
      c.beam('dark', pts[pts.length - 1], [ix - 0.1, 0.44, iz + 0.12], 0.03, { color: '#1b1e22' });
    }
  };

  E.tree = function (c, o) {
    var k = o.kind || 'round', H = o.height || 5, leaf = o.leaf || '#5f9a52', leaf2 = o.leaf2 || '#7db862', trunk = '#7b573a';
    if (k === 'cone') {
      var pine = o.leaf || '#3e7a58', pine2 = o.leaf2 || '#528f68';
      c.cyl('body', 0, 0, 0, 0.07 * H / 5, 0.12 * H / 5, 0.25 * H, { color: trunk });
      [[0.14, 0.34, 0.36, pine], [0.34, 0.3, 0.3, pine2], [0.52, 0.26, 0.22, pine]].forEach(function (s, i) {
        c.cone('accent', 0, s[0] * H, 0, s[2] * H, s[1] * H + 0.1 * H * (i ? 0 : 0.3), { color: s[3], seg: 9 });
      });
      c.cone('accent', 0, 0.78 * H, 0, 0.14 * H, 0.22 * H, { color: pine2, seg: 9 });
    } else if (k === 'broad') {
      c.cyl('body', 0, 0, 0, 0.06 * H / 5, 0.11 * H / 5, 0.32 * H, { color: trunk });
      c.beam('body', [0, 0.28 * H, 0], [-0.2 * H, 0.46 * H, 0.02 * H], 0.05 * H / 5, { color: trunk });
      c.beam('body', [0, 0.28 * H, 0], [0.2 * H, 0.48 * H, -0.02 * H], 0.05 * H / 5, { color: trunk });
      [[0, 0.58, 0, 0.3, leaf], [-0.24, 0.52, 0.04, 0.22, leaf2], [0.26, 0.55, -0.04, 0.23, leaf], [-0.08, 0.5, 0.22, 0.2, leaf2], [0.1, 0.52, -0.2, 0.2, leaf2]].forEach(function (b) {
        c.sph('accent', b[0] * H, b[1] * H, b[2] * H, b[3] * H, b[3] * H * 0.68, b[3] * H, { color: b[4] });
      });
    } else {
      c.cyl('body', 0, 0, 0, 0.05 * H / 5, 0.1 * H / 5, 0.4 * H, { color: trunk });
      [[0, 0.64, 0, 0.3, leaf], [-0.15, 0.55, 0.08, 0.2, leaf2], [0.16, 0.57, -0.06, 0.21, leaf2], [0.02, 0.8, 0.02, 0.18, leaf]].forEach(function (b) {
        c.sph('accent', b[0] * H, b[1] * H, b[2] * H, b[3] * H, b[3] * H * 0.95, b[3] * H, { color: b[4] });
      });
    }
  };

  E.sign = function (c, o) {
    var text = o.text == null ? (o.surface ? '' : 'SIGN') : o.text, lit = !!o.lit, v = o.variant || 'post';
    var st = o.style, fg = o.fg || (st === 'glow' ? L.accent : st === 'toon' ? '#232846' : '#f4f1e8');
    var bg = o.bg || (st === 'glow' ? '#071019' : st === 'toon' ? '#f3e6c4' : '#1d3a5f');
    var h = o.h || 0.5, w, face, map = null;
    if (st === 'glow' && o.glow != null) {   // o.glow 0..1: plate and lettering brightness (default 1); a low value is a quiet outline plate
      var gk = clamp(o.glow, 0, 1), dimHex = function (hx, k) { var c = new Col(hx); return '#' + c.multiplyScalar(k).getHexString(); };
      fg = dimHex(fg, gk); bg = dimHex(bg, gk);
    }
    if (text) { var t = signTex(text, fg, bg, fg); map = t.tex; w = h * t.aspect; } else w = o.w || h * 2.6;
    var base = o.base != null ? o.base : v === 'post' ? 1.9 : 0;   // o.base: height of the face's bottom edge on a post
    var role = lit ? 'emit' : 'accent';
    c.box('body', 0, base + h / 2, 0, w + 0.06, h + 0.06, 0.05, { color: '#4a525a' });
    c.plane(role, 0, base + h / 2, 0.0265, w, h, map ? { map: map, color: '#ffffff' } : { color: bg });
    if (v === 'post') {
      [-1, 1].forEach(function (s) { c.cyl('dark', s * (w / 2 - 0.08), 0, -0.02, 0.035, 0.04, base + 0.05, { color: '#3b424a' }); });
      c.box('frame', 0, base + 0.02, -0.025, w * 0.9, 0.04, 0.03, { color: '#59616a' });
    } else {
      [-1, 1].forEach(function (s) { c.cyl('frame', s * (w / 2 - 0.1), h / 2, -0.04, 0.02, 0.02, 0.06, { rx: PI / 2, color: '#59616a' }); });
    }
    if (lit) c.halo(0, base + h / 2, 0.1, o.power || 0.9 * w * h + 0.3, fg, { op: 0.2, lift: 0.4 });
    if (o.surface) c.surface(o.surface, 0, base + h / 2, 0.028, w, h, 'board');
    c.sizeW = w;
  };

  E.bench = function (c, o) {
    var Lg = o.length || 1.6, wood = '#a8774a', met = '#2b3036';
    for (var i = 0; i < 3; i++) c.box('body', 0, 0.45, -0.14 + i * 0.14, Lg, 0.04, 0.11, { color: wood });
    for (i = 0; i < 3; i++) c.box('body', 0, 0.62 + i * 0.13, -0.27 - i * 0.03, Lg, 0.1, 0.03, { rx: -0.2, color: wood });
    [-1, 1].forEach(function (s) {
      var x = s * (Lg / 2 - 0.12);
      c.box('dark', x, 0.22, 0.2, 0.05, 0.44, 0.05, { color: met });
      c.beam('dark', [x, 0.44, -0.2], [x, 0, -0.3], 0.05, { color: met });
      c.beam('dark', [x, 0.44, -0.2], [x, 0.9, -0.34], 0.045, { color: met });
      c.box('dark', x, 0.64, 0.0, 0.06, 0.04, 0.5, { color: met });
      c.box('dark', x, 0.44, 0.0, 0.05, 0.04, 0.5, { color: met });
      c.box('dark', x, 0.54, 0.24, 0.04, 0.2, 0.04, { color: met });
    });
    c.box('dark', 0, 0.3, -0.2, Lg - 0.2, 0.04, 0.04, { color: met });
  };

  // a cluster of sticky notes on a wall or glass: o.n notes in o.cols columns, o.size each (m), slightly crooked
  E.sticky = function (c, o) {
    var n = o.n || 12, cols = o.cols || 4, sz = o.size || 0.1, r = api.rnd(o.seed || 3), pal = o.colors || ['#e8c84a', '#e08a8a', '#86b894', '#7fa6cf', '#e8c84a', '#e6a45a'];
    for (var i = 0; i < n; i++) {
      var cx = (i % cols - (cols - 1) / 2) * sz * 1.18 + (r() - 0.5) * sz * 0.12, cy = -((i / cols | 0) - (Math.ceil(n / cols) - 1) / 2) * sz * 1.18 + (r() - 0.5) * sz * 0.12;
      c.plane('body', cx, cy, 0.002 + (i % 3) * 0.0004, sz, sz, { rz: (r() - 0.5) * 0.14, color: pal[(r() * pal.length) | 0] });
    }
  };

  E.frame = function (c, o) {
    var w = o.w || 1.0, h = o.h || 0.75, b = 0.05, d = 0.04, wood = o.frameColor || '#4a3626', mat = 0.09;
    c.box('frame', 0, h / 2 - b / 2, d / 2, w, b, d, { color: wood }); c.box('frame', 0, -h / 2 + b / 2, d / 2, w, b, d, { color: wood });
    c.box('frame', -w / 2 + b / 2, 0, d / 2, b, h - 2 * b, d, { color: wood }); c.box('frame', w / 2 - b / 2, 0, d / 2, b, h - 2 * b, d, { color: wood });
    c.box('dark', 0, 0, 0.005, w - b, h - b, 0.01, { color: '#1b1a18' });
    c.plane('body', 0, 0, 0.014, w - 2 * b, h - 2 * b, { color: '#f0eadc' });
    var aw = w - 2 * (b + mat), ah = h - 2 * (b + mat), blank = o.art ? o.art === 'blank' : !!o.surface;
    if (!blank) c.plane('accent', 0, 0, 0.0155, aw, ah, { map: artTex(o.seed || 7), color: '#ffffff' });
    if (o.surface) c.surface(o.surface, 0, 0, 0.02, aw, ah, 'frame');
  };

  E.board = function (c, o) {
    var w = o.w || 2.0, h = o.h || 1.2, b = 0.035;
    c.box('frame', 0, h / 2 - b / 2, 0.015, w, b, 0.03, { color: '#c8d0d6' }); c.box('frame', 0, -h / 2 + b / 2, 0.015, w, b, 0.03, { color: '#c8d0d6' });
    c.box('frame', -w / 2 + b / 2, 0, 0.015, b, h - 2 * b, 0.03, { color: '#c8d0d6' }); c.box('frame', w / 2 - b / 2, 0, 0.015, b, h - 2 * b, 0.03, { color: '#c8d0d6' });
    c.plane('body', 0, 0, 0.012, w - 2 * b, h - 2 * b, { color: '#f4f4ef' });
    c.box('frame', 0, -h / 2 - 0.02, 0.05, w * 0.7, 0.025, 0.1, { color: '#b4bcc3' });
    [['#c0453b', -0.3], ['#2f63b0', -0.2], ['#222', -0.1]].forEach(function (m) { c.cyl('accent', m[1] * w / 2 * 2 * 0.5, -h / 2 - 0.0, 0.07, 0.009, 0.009, 0.13, { rz: PI / 2, color: m[0], seg: 8 }); });
    c.box('dark', 0.25 * w, -h / 2 - 0.0, 0.07, 0.1, 0.03, 0.05, { color: '#4b5058' });
    if (o.surface) c.surface(o.surface, 0, 0, 0.016, w - 2 * b, h - 2 * b, 'board');
  };

  E.plaque = function (c, o) {
    var w = o.w || 0.4, h = o.h || 0.22;
    c.box('body', 0, 0, 0.006, w, h, 0.012, { color: '#b9bfc5' });
    c.box('frame', 0, h / 2 - 0.009, 0.013, w, 0.018, 0.008, { color: '#dde1e4' }); c.box('frame', 0, -h / 2 + 0.009, 0.013, w, 0.018, 0.008, { color: '#dde1e4' });
    c.box('frame', -w / 2 + 0.009, 0, 0.013, 0.018, h - 0.036, 0.008, { color: '#dde1e4' }); c.box('frame', w / 2 - 0.009, 0, 0.013, 0.018, h - 0.036, 0.008, { color: '#dde1e4' });
    c.plane('dark', 0, 0, 0.0125, w - 0.04, h - 0.04, { color: '#2a2f35' });
    [-1, 1].forEach(function (sx) { [-1, 1].forEach(function (sy) { c.cyl('frame', sx * (w / 2 - 0.027), sy * (h / 2 - 0.027), 0.017, 0.011, 0.011, 0.008, { rx: PI / 2, color: '#c9ced3', seg: 8 }); }); });
    if (o.surface) c.surface(o.surface, 0, 0, 0.0135, w - 0.04, h - 0.04, 'plaque');
  };

  // wind turbine: tapered tower with a door, nacelle, hub with a spinner and three blades on the joint 'rotor'
  // (turn it with api.motion.spin(g.rotor, { axis: 'z', speed: -0.8 }), or pass opts.spin), and a free-standing nameplate
  // on two legs in front of the tower. opts: height (hub height, default 12), blade (length, default 0.4 * height),
  // plate: false to leave the nameplate out, plateW / plateH / plateZ / plateY (raise it to this height; hung on the tower) / plateX (move it sideways, on legs), surface (name of the plaque surface, light metal face).
  E.turbine = function (c, o) {
    var H = o.height || 12, Lb = o.blade || 0.4 * H, white = '#f1f2f0', rb = 0.05 * H, rt = 0.03 * H, hy = H, hz = 0.1 * H, fb = 0.035 * H, i;
    var rAt = function (y) { return rb + (rt - rb) * (y - fb) / (H - fb); };
    c.cyl('dark', 0, 0, 0, rb * 1.3, rb * 1.45, fb, { color: '#8a9096', seg: 16 });
    c.cyl('body', 0, fb, 0, rt, rb, H - fb, { color: white, seg: 16 });
    c.cyl('accent', 0, 0.1 * H, 0, rAt(0.15 * H) * 1.04, rAt(0.1 * H) * 1.04, 0.05 * H, { color: o.stripe || '#d0614f', seg: 16 });
    c.box('dark', 0, fb + 0.045 * H, rAt(0.08 * H) * 0.97, 0.04 * H, 0.09 * H, 0.012 * H, { color: '#6b513d' });
    c.box('body', 0, hy, -0.015 * H, 0.07 * H, 0.065 * H, 0.17 * H, { color: white });
    c.box('frame', 0, hy + 0.0375 * H, -0.01 * H, 0.05 * H, 0.012 * H, 0.14 * H, { color: '#c9ced3' });
    c.pivots.rotor = [0, hy, hz];
    c.sph('frame', 0, hy, hz, 0.034 * H, 0.034 * H, 0.034 * H, { color: '#c9ced3', joint: 'rotor' });
    c.cyl('accent', 0, hy - 0.035 * H, hz + 0.035 * H, 0.002 * H, 0.036 * H, 0.07 * H, { rx: PI / 2, color: o.stripe || '#d0614f', seg: 12, joint: 'rotor' });
    for (i = 0; i < 3; i++) {
      var a = i * 2 * PI / 3 + 0.35, dx = -Math.sin(a), dy = Math.cos(a), r0 = 0.03 * H, mid = r0 + Lb / 2;
      c.put(gCyl(0.28, 6), 'body', [dx * mid, hy + dy * mid, hz + 0.004 * H], [0.03 * H, Lb, 0.011 * H], [0, 0, a], { color: white, joint: 'rotor' });
    }
    if (o.plate !== false) {
      var pw = o.plateW || 0.36 * H, ph = o.plateH || 0.15 * H, pz = o.plateZ != null ? o.plateZ : 0.2 * H, d = 0.02 * H, b = 0.012 * H;
      var py = 0.045 * H + ph / 2 + 0.03 * H;
      var px = o.plateX || 0;   // plateX moves the board sideways, off the tower (always on legs)
      if (o.plateY != null) {   // raised to this height (metres, centre); hung on the tower unless plateX is set
        py = o.plateY; if (o.plateZ == null) pz = rb * 1.05 + d / 2 + 0.05 * H * 0.5;
        if (!px) [-1, 1].forEach(function (s) { c.box('dark', s * pw * 0.3, py, rb * 1.0 + 0.02 * H, 0.014 * H, ph * 0.5, 0.05 * H, { color: '#5b626a' }); });
      }
      if (o.plateY == null || px) [-1, 1].forEach(function (s) { c.cyl('dark', px + s * pw * 0.38, 0, pz, 0.008 * H, 0.009 * H, py, { color: '#5b626a', seg: 8 }); });
      c.box('frame', px, py, pz, pw, ph, d, { color: '#6b727a' });
      c.plane('body', px, py, pz + d / 2 + 0.0015, pw - 2 * b, ph - 2 * b, { color: '#d3d8dc' });
      if (o.surface) c.surface(o.surface, px, py, pz + d / 2 + 0.003, pw - 2 * b, ph - 2 * b, 'plaque');
    }
  };

  // storage and backup, for pages about keeping power: a battery cabinet, a water tank on legs with its pipe, a generator.
  // battery: w, h, d (default 3.2 x 2 x 1.4), level (0-1, how many charge bars are lit). Doors, vents, a status strip, a conduit.
  E.battery = function (c, o) {
    var w = o.w || 3.2, h = o.h || 2.0, d = o.d || 1.4, lv = o.level == null ? 0.7 : o.level, i;
    c.box('dark', 0, 0.09, 0, w + 0.1, 0.18, d + 0.1, { color: '#4a525a' });
    c.box('body', 0, 0.18 + (h - 0.18) / 2, 0, w, h - 0.18, d, { color: '#dfe3e6' });
    c.box('frame', 0, h + 0.06, 0, w + 0.24, 0.12, d + 0.24, { color: '#aeb6bd' });
    for (i = 0; i < 2; i++) {
      var dx = (i ? 1 : -1) * w * 0.25;
      c.box('frame', dx, 0.18 + (h - 0.5) / 2 + 0.1, d / 2 + 0.01, w * 0.46, h - 0.62, 0.03, { color: '#c3cad0' });
      c.box('dark', dx + (i ? -1 : 1) * w * 0.19, 0.95, d / 2 + 0.04, 0.05, 0.3, 0.03, { color: '#3b424a' });
      for (var k = 0; k < 4; k++) c.box('dark', dx, 0.5 + k * 0.12, d / 2 + 0.03, w * 0.3, 0.035, 0.02, { color: '#8a929a' });
    }
    c.box('dark', 0, h - 0.18, d / 2 + 0.02, w * 0.9, 0.2, 0.03, { color: '#2a3036' });
    for (i = 0; i < 5; i++) c.box(i / 5 < lv ? 'emit' : 'dark', -w * 0.34 + i * w * 0.17, h - 0.18, d / 2 + 0.045, w * 0.12, 0.09, 0.02, { color: i / 5 < lv ? '#7be3a5' : '#3a4650' });
    c.cyl('dark', w / 2 + 0.1, 0.18, 0, 0.07, 0.07, h - 0.1, { color: '#3b424a', seg: 8 });
    c.halo(w * 0.3, h - 0.18, d / 2 + 0.2, 0.25, '#7be3a5', { op: 0.3 });
  };
  // tank: radius (1.3), height (tank body, 2.6), legs (leg height, 2.4). A water tank on four legs, a ladder, a level gauge and
  // a pipe that runs down to the ground and away (pipe: false to leave it out).
  E.tank = function (c, o) {
    var r = o.radius || 1.3, th = o.height || 2.6, lg = o.legs || 2.4, i;
    [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(function (q) {
      c.beam('dark', [q[0] * r * 0.82, 0, q[1] * r * 0.82], [q[0] * r * 0.68, lg, q[1] * r * 0.68], 0.12, { color: '#5b626a' });
    });
    c.beam('dark', [-r * 0.78, lg * 0.45, -r * 0.78], [r * 0.78, lg * 0.45, r * 0.78], 0.06, { color: '#6b727a' });
    c.beam('dark', [r * 0.78, lg * 0.45, -r * 0.78], [-r * 0.78, lg * 0.45, r * 0.78], 0.06, { color: '#6b727a' });
    c.cyl('frame', 0, lg, 0, r * 1.02, r * 1.02, 0.1, { color: '#8a929a', seg: 18 });
    c.cyl('body', 0, lg + 0.1, 0, r, r, th, { color: '#bcd3e0', seg: 18 });
    for (i = 0; i < 2; i++) c.cyl('frame', 0, lg + 0.1 + th * (0.28 + 0.44 * i), 0, r * 1.03, r * 1.03, 0.09, { color: '#8fa5b3', seg: 18 });
    c.cone('accent', 0, lg + 0.1 + th, 0, r * 1.02, r * 0.5, { color: '#8fa5b3', seg: 18 });
    c.cyl('dark', 0, lg + 0.1 + th + r * 0.5, 0, 0.06, 0.06, 0.2, { color: '#5b626a', seg: 6 });
    c.box('glass', 0, lg + 0.1 + th * 0.5, r * 1.0, 0.16, th * 0.6, 0.05, { color: '#3a5578' });
    c.box('emit', 0, lg + 0.1 + th * 0.36, r * 1.0 + 0.03, 0.1, th * 0.34, 0.03, { color: '#6fc7f0' });
    for (i = 0; i < 2; i++) c.box('dark', (i ? 1 : -1) * 0.22, lg * 0.5 + th * 0.5, -r * 1.02, 0.05, lg + th, 0.04, { color: '#6b727a' });
    for (i = 0; i < 8; i++) c.box('dark', 0, 0.3 + i * (lg + th - 0.4) / 8, -r * 1.02, 0.44, 0.04, 0.04, { color: '#6b727a' });
    if (o.pipe !== false) {
      c.cyl('dark', 0.45, 0, 0.1, 0.1, 0.1, lg, { color: '#4a525a', seg: 8 });
      c.box('dark', 0.45 + 0.9, 0.1, 0.1, 1.9, 0.2, 0.2, { color: '#4a525a' });
      c.cyl('dark', 0.45, lg, 0.1, 0.1, 0.1, 0.01, { color: '#4a525a', seg: 8 });
    }
  };
  // generator: a backup generator in a tube frame with an exhaust, a fuel cap and a control panel. w (1.6).
  E.generator = function (c, o) {
    var w = o.w || 1.6, h = w * 0.7, d = w * 0.62;
    c.box('dark', 0, 0.1, 0, w, 0.12, d + 0.06, { color: '#3b424a' });
    c.box('accent', 0, 0.16 + h * 0.5, 0, w * 0.92, h, d * 0.9, { color: o.color || '#d98a3d' });
    c.box('dark', w * 0.18, 0.16 + h * 0.62, d * 0.46, w * 0.5, h * 0.5, 0.03, { color: '#2a3036' });
    for (var i = 0; i < 4; i++) c.box('dark', w * 0.18, 0.16 + h * 0.42 + i * 0.1, d * 0.47, w * 0.4, 0.03, 0.02, { color: '#6b727a' });
    c.box('dark', -w * 0.3, 0.16 + h * 0.7, d * 0.46, w * 0.22, h * 0.42, 0.03, { color: '#2a3036' });
    c.box('emit', -w * 0.34, 0.16 + h * 0.8, d * 0.475, 0.07, 0.07, 0.02, { color: '#7be3a5' });
    c.box('emit', -w * 0.24, 0.16 + h * 0.8, d * 0.475, 0.07, 0.07, 0.02, { color: '#ffb35a' });
    [-1, 1].forEach(function (s) { [-1, 1].forEach(function (t) { c.beam('frame', [s * w * 0.5, 0.12, t * d * 0.5], [s * w * 0.5, 0.2 + h + 0.04, t * d * 0.5], 0.05, { color: '#c9ced3' }); }); });
    [-1, 1].forEach(function (t) { c.beam('frame', [-w * 0.5, 0.24 + h, t * d * 0.5], [w * 0.5, 0.24 + h, t * d * 0.5], 0.05, { color: '#c9ced3' }); });
    c.beam('frame', [-w * 0.5, 0.24 + h, -d * 0.5], [-w * 0.5, 0.24 + h, d * 0.5], 0.05, { color: '#c9ced3' });
    c.beam('frame', [w * 0.5, 0.24 + h, -d * 0.5], [w * 0.5, 0.24 + h, d * 0.5], 0.05, { color: '#c9ced3' });
    c.cyl('dark', -w * 0.3, 0.16 + h, -d * 0.2, 0.09, 0.09, 0.3, { color: '#2a3036', seg: 8 });
    c.cyl('dark', w * 0.32, 0.16 + h, -d * 0.2, 0.07, 0.07, 0.07, { color: '#2a3036', seg: 8 });
    c.cyl('dark', w * 0.5 + 0.1, 0.16, -d * 0.2, 0.06, 0.06, h * 0.6, { color: '#6b727a', seg: 6 });
  };

  E.book = function (c, o) {
    var W = o.w || 0.3, H = o.h || 0.42, tb = 0.03, tc = 0.008, cover = o.coverColor || '#9a4a3c', paper = '#f2ecdc';
    c.box('body', W / 2, tc / 2, 0, W, tc, H, { color: cover });
    c.box('body', W / 2 - 0.002, tc + tb / 2, 0, W - 0.012, tb, H - 0.012, { color: paper });
    c.box('body', 0.004, tc + tb / 2, 0, 0.012, tb + tc, H, { color: cover });
    c.plane('body', W / 2 - 0.002, tc + tb + 0.0006, 0, W - 0.012, H - 0.012, { rx: -PI / 2, color: paper });
    // the front cover swings about the spine; its inside carries the left page
    var py = tc + tb + tc / 2;
    c.pivots.cover = [0, py, 0];
    c.box('body', W / 2, py, 0, W, tc, H, { color: cover, joint: 'cover' });
    c.plane('body', W / 2 - 0.002, py - tc / 2 - 0.0006, 0, W - 0.012, H - 0.012, { rx: PI / 2, color: paper, joint: 'cover' });
    c.pivots.stack = [0, tc, 0];
    c.box('body', -W / 2, tb / 2, 0, W - 0.012, tb, H - 0.012, { color: paper, joint: 'stack' });
    if (o.surface) {
      c.surface(o.surface + '.R', W / 2 - 0.002, tc + tb + 0.001, 0, W - 0.04, H - 0.04, 'paper', { rx: -PI / 2 });
      c.surface(o.surface + '.L', W / 2 - 0.002, py - tc / 2 - 0.001, 0, W - 0.04, H - 0.04, 'paper', { rx: PI / 2, joint: 'cover' });
    }
  };

  // ---------- people: stylized, never realistic ----------
  var SHIRTS = ['#5b7c99', '#a65e4f', '#6b8f71', '#c9a24f', '#7a6a9a', '#4f5b66', '#b0707a', '#8d9a6a'];
  var PANTS = ['#2f3a48', '#4a4036', '#3a3f45', '#55504a'];
  var SKIN = ['#e0b18d', '#c68b64', '#8d5a3b', '#f0cfae'];
  var HAIR = ['#2a2420', '#5a3d2a', '#8a6a3f', '#b9b3a8', '#1d1d22'];
  E.person = function (c, o) {
    var r = api.rnd(o.seed || 1), pose = o.pose || 'stand', astro = o.variant === 'astronaut';
    var shirt = o.shirt || (astro ? '#e9edf2' : pick(r, SHIRTS)), pants = o.pants || (astro ? '#e2e6ec' : pick(r, PANTS));
    var skin = o.skin || pick(r, SKIN), hair = o.hair || pick(r, HAIR), shoe = astro ? '#4b525c' : '#2b2b2f';
    var k = astro ? 1.2 : 1, hipY = pose === 'sit' ? (o.seat || 0.45) + 0.1 : 0.92, dy = hipY - 0.92, walk = pose === 'walk' || (pose === 'umbrella' && !!o.walk);   // o.walk on an umbrella: the legs swing under kit.walkPath
    var xs = 0.17 * k + 0.045, sy = 1.43 + dy;
    // torso, pelvis, neck, head
    c.cyl('body', 0, hipY - 0.02, 0, 0.18 * k, 0.15 * k, 0.53, { color: shirt, zf: 0.62 });
    c.sph('body', 0, hipY, 0, 0.16 * k, 0.1, 0.1 * k, { color: pants });
    c.sph('body', -0.17 * k, sy - 0.01, 0, 0.055 * k, 0.055 * k, 0.055 * k, { color: shirt });
    c.sph('body', 0.17 * k, sy - 0.01, 0, 0.055 * k, 0.055 * k, 0.055 * k, { color: shirt });
    if (astro) {
      c.sph('frame', 0, 1.65 + dy, 0, 0.17, 0.175, 0.17, { color: '#f1f4f8' });
      c.sph('glass', 0, 1.655 + dy, 0.075, 0.125, 0.1, 0.1, { color: '#3a4a66' });
      c.box('frame', 0, 1.2 + dy, -0.2, 0.36, 0.5, 0.18, { color: '#c9ced6' });
      c.box('accent', 0, 1.3 + dy, 0.115, 0.15, 0.1, 0.04, { color: '#d06a4f' });
      c.cyl('dark', 0, 1.47 + dy, 0, 0.09, 0.09, 0.05, { color: '#4b525c' });
    } else {
      c.cyl('body', 0, 1.46 + dy, 0, 0.04, 0.045, 0.08, { color: skin });
      c.sph('body', 0, 1.635 + dy, 0, 0.1, 0.112, 0.105, { color: skin });
      c.sph('dark', 0, 1.655 + dy, -0.022, 0.108, 0.108, 0.1, { color: hair });
    }
    var slv = astro ? shirt : shirt, fore = astro ? '#e2e6ec' : skin, hand = astro ? '#9aa2ad' : skin;
    var arm = function (s, el, hd, joint) {
      var sh = [s * xs, sy, 0], oo = { joint: joint };
      c.limb('body', sh, el, 0.05 * k, 0.042 * k, Object.assign({ color: slv }, oo));
      c.limb('body', el, hd, 0.042 * k, 0.034 * k, Object.assign({ color: fore }, oo));
      c.sph('body', hd[0], hd[1], hd[2], 0.04 * k, 0.04 * k, 0.04 * k, { color: hand, joint: joint });
    };
    var hang = function (s, joint) { arm(s, [s * (xs + 0.03), 1.17 + dy, 0.02], [s * (xs + 0.03), 0.92 + dy, 0.06], joint); };
    if (walk) { c.pivots.armL = [-xs, sy, 0]; c.pivots.armR = [xs, sy, 0]; }
    if (pose === 'point') {
      hang(-1);
      var sh = new V3(xs, sy, 0), t = new V3().fromArray(o.target || [2, 1.7, 3]).sub(sh).normalize();
      var hd = sh.clone().addScaledVector(t, 0.62), el = sh.clone().addScaledVector(t, 0.31); el.y -= 0.025;
      arm(1, el.toArray(), hd.toArray());
    } else if (pose === 'umbrella') {
      hang(-1);
      var hx = xs + 0.12, hz = 0.2, uc = o.umbrella || pick(r, ['#b8573f', '#2f5d6b', '#c9a24f', '#6a5f8a']);
      arm(1, [xs + 0.09, 1.17 + dy, 0.12], [hx, 1.28 + dy, hz]);
      c.cyl('dark', hx, 1.2 + dy, hz, 0.011, 0.011, 1.0, { color: '#2a2f35', seg: 6 });
      c.cone('accent', hx, 2.0 + dy, hz, 0.62, 0.24, { color: uc, seg: 12 });
      c.cone('dark', hx, 2.24 + dy, hz, 0.012, 0.07, { color: '#2a2f35', seg: 6 });
    } else if (pose === 'sit') {
      [-1, 1].forEach(function (s) {
        arm(s, [s * (xs + 0.04), 1.17 + dy, 0.08], [s * 0.15, hipY + 0.14, 0.34]);
      });
    } else {
      hang(-1, walk ? 'armL' : null); hang(1, walk ? 'armR' : null);
    }
    // legs: thigh + shin, shoe
    [-1, 1].forEach(function (s) {
      var x = s * 0.09, joint = walk ? (s < 0 ? 'legL' : 'legR') : null;
      if (walk) c.pivots[joint] = [x, hipY, 0];
      var knee, ank, sz;
      if (pose === 'sit') { knee = [x, hipY - 0.03, 0.43]; ank = [x, 0.09, 0.5]; sz = 0.55; }
      else { knee = [x, hipY - 0.45, 0.0]; ank = [x, 0.08, 0]; sz = 0.05; }
      c.limb('body', [x, hipY, 0], knee, 0.082 * k, 0.065 * k, { color: pants, joint: joint });
      c.limb('body', knee, ank, 0.065 * k, 0.048 * k, { color: pants, joint: joint });
      c.sph('body', knee[0], knee[1], knee[2], 0.066 * k, 0.066 * k, 0.066 * k, { color: pants, joint: joint });
      c.box('dark', x, 0.04, sz, 0.1, 0.08, 0.26, { color: shoe, joint: joint });
    });
  };

  // ---------- assembling ----------
  var normOpts = function (name, opts) {
    var o = Object.assign({}, opts || {});
    o.style = o.style || kit.style; o.S = o.scale || 1; o.name = name; return o;
  };
  var solve = function (name, opts) {
    var el = E[name]; if (!el) throw new Error('3deck kit: unknown element ' + name + ' (this deck has ' + Object.keys(E).join(', ') + '). A pack element (conveyor, robot, rack, truck ...) is bundled only when the scene writes its name in the call: kit.build(\'' + name + '\', ...)');
    var o = normOpts(name, opts), c = new Coll();
    el(c, o);
    var parts = finish(c, o.S);
    parts.fx = c.fx; parts.surfaces = c.surfaces; parts.pivots = c.pivots; parts.opts = o; parts.coll = c;
    return parts;
  };
  var vec = function (a, S) { return new V3(a[0] * S, a[1] * S, a[2] * S); };

  // element packs (kit-*.js): build.mjs bundles one only into a deck that uses its elements; each adds them to E
  kit.tex = { screen: screenTex, sign: signTex };
  (window.D3KIT_PACKS || []).forEach(function (pack) { pack(E, kit, api); });
  kit.names = Object.keys(E);
  // where an element stands on its own y = 0: the footprint [x0, z0, x1, z1] of each part that reaches the ground
  var _fb = new THREE.Box3();
  var feet = function (parts, S) {
    var out = [];
    parts.forEach(function (p) {
      if (p.role === 'emit' || p.role === 'glass' || p.joint && p.joint !== 'legL' && p.joint !== 'legR') return;
      var g = p.geometry; if (!g.boundingBox) g.computeBoundingBox();
      _fb.copy(g.boundingBox).applyMatrix4(p.matrix);
      if (_fb.min.y < 0.03 * S && _fb.max.y - _fb.min.y > 0.04 * S) out.push([_fb.min.x, _fb.min.z, _fb.max.x, _fb.max.z, _fb.max.y - _fb.min.y]);
    });
    return out;
  };
  // Contact shadows: a soft dark patch where each footprint meets the ground, darkest at the foot and eased out over a
  // border that grows with the thing (a chair leg: a few cm; a cabinet: a hand's width; a wall: a soft corner).
  // list: [{ x, z, w, d, h, yaw, y }] in world metres; one merged mesh, no texture.
  kit.contact = function (list, k) {
    var P = [], Cc = [], I = [], RING = [[0, 1], [0.35, 0.42], [1, 0]];
    list.forEach(function (b) {
      var e = Math.max(0.04, Math.min(0.35, 0.3 * Math.min(Math.max(b.w, b.d), b.h))), a = (b.w > 3 || b.d > 3 ? 0.3 : 0.45) * (k || 1);
      var c = Math.cos(b.yaw || 0), sn = Math.sin(b.yaw || 0), base = P.length / 3;
      RING.forEach(function (r) {
        var hx = b.w / 2 + r[0] * e, hz = b.d / 2 + r[0] * e;
        [[-hx, -hz], [hx, -hz], [hx, hz], [-hx, hz]].forEach(function (q) { P.push(b.x + q[0] * c + q[1] * sn, b.y || 0.012, b.z - q[0] * sn + q[1] * c); Cc.push(0, 0, 0, a * r[1]); });
      });
      I.push(base, base + 2, base + 1, base, base + 3, base + 2);
      for (var r = 0; r < 2; r++) for (var j = 0; j < 4; j++) {
        var a0 = base + r * 4 + j, a1 = base + r * 4 + (j + 1) % 4, b0 = a0 + 4, b1 = a1 + 4;
        I.push(a0, b1, b0, a0, a1, b1);
      }
    });
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(Cc, 4)); g.setIndex(I);
    var m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
    m.renderOrder = -1; m.userData.kitContact = true;
    return m;
  };
  kit.parts = function (name, opts) { return solve(name, opts); };

  kit.build = function (name, opts) {
    var parts = solve(name, opts), o = parts.opts, S = o.S, style = o.style, g = new THREE.Group();
    g.name = 'kit:' + name + (o.variant ? ':' + o.variant : '');
    g.userData = { kit: name, variant: o.variant || null, style: style, scale: S, joints: {}, surfaces: {}, halo: null, pool: null, light: null };
    g.userData.feet = feet(parts, S);
    // pieces that move on their own (arms, legs, the book cover) get a pivot group each
    var by = {};
    parts.forEach(function (p) { var k = p.joint || ''; (by[k] || (by[k] = [])).push(p); });
    Object.keys(by).forEach(function (k) {
      var tgt = g, off = null;
      if (k) {
        var pv = vec(parts.pivots[k], S); tgt = new THREE.Group(); tgt.name = k; tgt.position.copy(pv); g.add(tgt);
        g.userData.joints[k] = tgt; off = new M4().makeTranslation(-pv.x, -pv.y, -pv.z);
      }
      fill(by[k], o, style, tgt, off, null);
    });
    // lights: halo, ground pool, real point light (rationed)
    parts.fx.forEach(function (f) {
      var col = f.color || WARM, pos = vec(f.pos, S);
      if (f.type === 'halo') {
        var sp = new THREE.Sprite(haloMat(col, f.op != null ? f.op : light.haloOpacity(f.power) * (style === 'toon' ? 0.8 : 1)));
        var sz = light.haloSize(f.power, S); sp.position.copy(pos); sp.position.z += (f.lift || 0) * sz; sp.scale.set(sz, sz, 1);
        sp.userData.kitHalo = true; g.add(sp); if (!g.userData.halo) g.userData.halo = sp;
      } else if (f.type === 'pool') {
        var rad = light.poolRadius(f.power, f.h, S);
        var pm = new THREE.Mesh(unitPlane || (unitPlane = new THREE.PlaneGeometry(1, 1)), poolMat(col, light.poolOpacity(f.power, f.h) * (style === 'toon' ? 0.8 : 1)));
        pm.rotation.x = -PI / 2; pm.position.set(pos.x, 0.02 * S, pos.z); pm.scale.set(rad * 2 * (f.aspect || 1), rad * 2, 1);
        pm.renderOrder = -2; pm.userData.kitPool = true; g.add(pm); g.userData.pool = pm;
      } else if (f.type === 'light') {
        var want = o.light === true || (o.light !== false && style === 'real');
        if (want && kit.lightBudget.take()) {
          var pl = new THREE.PointLight(emitC(col, style), light.intensity(f.power), light.distance(f.power, S), 2);
          pl.position.copy(pos); g.add(pl); g.userData.light = pl;
        }
      }
    });
    parts.surfaces.forEach(function (s) {
      var ob = new THREE.Object3D(), host = s.joint ? g.userData.joints[s.joint] : g;
      ob.name = 'surface:' + s.name;
      var p = vec(s.pos, S); if (s.joint) p.sub(host.position);
      ob.position.copy(p); if (s.rx) ob.rotation.x = s.rx;
      host.add(ob); g.userData.surfaces[s.name] = ob;
    });
    if (name === 'book') {
      var cv = g.userData.joints.cover, st = g.userData.joints.stack, tcS = 0.008 * S;
      g.userData.openT = 0;
      g.open = function (t) {
        t = clamp(t, 0, 1); g.userData.openT = t; var e = t * t * (3 - 2 * t);
        cv.rotation.z = PI * e; st.scale.y = Math.max(0.001, e); st.visible = e > 0.002;
      };
      g.open(o.open || 0);
    }
    if (o.surface && api.surface) {
      var ks = parts.surfaces;
      ks.forEach(function (s) {
        var cfg = { w: s.w * S, h: s.h * S, kind: s.kind };
        if (o.shot) cfg.shot = o.shot;     // how the engine frames this carrier (api.surface opts.shot)
        if (o.tone) cfg.tone = o.tone;     // 'light' or 'dark' face, when the engine cannot read it
        if (name === 'book') cfg.reveal = function (t) { g.open(t); };
        api.surface(s.name, g.userData.surfaces[s.name], cfg);
      });
    }
    if (name === 'turbine') {
      g.rotor = g.userData.rotor = g.userData.joints.rotor;
      if (o.spin && api.motion && api.motion.spin) api.motion.spin(g.rotor, { axis: 'z', speed: o.spin });
    }
    if (name === 'person') {
      g.userData.pose = o.pose || 'stand';
      if (o.pose === 'walk' && o.animate !== false) kit.gait(g, { speed: o.speed || 0.7 });
      else if (o.idle !== false && api.motion && api.motion.breathe) api.motion.breathe(g, { amp: 0.008, speed: 0.5 });
    }
    g.userData.points = parts.coll.points;
    if (o.position) g.position.fromArray(o.position);
    if (o.yaw) g.rotation.y = o.yaw * PI / 180;
    return g;
  };

  kit.matrices = function (list) {
    var out = [], q = new Q(), e = new Eul();
    list.forEach(function (it) {
      if (it.isMatrix4) { out.push(it); return; }
      var s = it.s == null ? 1 : it.s;
      out.push(new M4().compose(new V3(it.x || 0, it.y || 0, it.z || 0), q.setFromEuler(e.set(it.rx || 0, it.ry || 0, it.rz || 0, 'YXZ')).clone(), new V3(s, it.sy == null ? s : it.sy, s)));
    });
    return out;
  };
  // many copies of one element: one InstancedMesh per material bucket (glow style: faces only, no edge lines)
  kit.instanced = function (name, opts, list) {
    var parts = solve(name, opts), o = parts.opts, g = new THREE.Group();
    fill(parts, o, o.style, g, null, kit.matrices(list));
    g.userData = { kit: name, count: list.length };
    return g;
  };

  // ---------- walking people ----------
  // Limbs swing about the hip and shoulder with a gentle fixed amplitude; the cadence follows the speed. Clamps: swing <= 0.35 rad,
  // speed <= 1 m/s (times the figure's scale). Driven by api.motion.each, so it freezes with the M key and with the hidden page.
  var GAIT = { amp: 0.35, step: 0.58, maxSpeed: 1.0 };
  kit.gait = function (person, opt) {
    opt = opt || {}; var j = person.userData.joints, S = person.userData.scale || 1;
    var h = { speed: 0, phase: 0, active: true, stop: function () { h.active = false; rest(); } };
    var rest = function () { ['legL', 'legR', 'armL', 'armR'].forEach(function (k) { if (j[k]) j[k].rotation.x = 0; }); };
    h.set = function (v) {
      if (v > GAIT.maxSpeed * S) { note('gait speed ' + v.toFixed(2) + ' capped to ' + GAIT.maxSpeed * S); v = GAIT.maxSpeed * S; }
      h.speed = v;
    };
    h.set(opt.speed == null ? 0.7 * S : opt.speed);
    h.rest = rest;
    var each = api.motion && api.motion.each;
    if (each) h.handle = each(function (dt) {
      if (!h.active || h.speed <= 0) return;
      h.phase += (h.speed / (GAIT.step * S)) * PI * dt;
      var a = Math.sin(h.phase) * GAIT.amp;
      if (j.legL) { j.legL.rotation.x = a; j.legR.rotation.x = -a; }
      if (j.armL) { j.armL.rotation.x = -a * 0.8; j.armR.rotation.x = a * 0.8; }
    }, rest);
    person.userData.gait = h; person.userData.d3motion = 'gait';   // verify.mjs: not audited
    return h;
  };
  // Walk a person along a polyline [[x,y,z], ...] in its parent's space. opt.loop: 'pingpong' (default) | 'loop' | false (stop at the end)
  kit.walkPath = function (person, pts, speed, opt) {
    opt = opt || {}; var S = person.userData.scale || 1, gait = person.userData.gait || kit.gait(person, { speed: 0 });
    var P = pts.map(function (p) { return new V3(p[0], p[1], p[2]); }), seg = 0, dir = 1, pos = P[0].clone(), yaw = person.rotation.y;
    var mode = opt.loop === undefined ? 'pingpong' : opt.loop, done = false;
    gait.set(speed == null ? 0.7 * S : speed);
    var v = gait.speed;
    person.position.copy(pos);
    var face = function (a, b) { return Math.atan2(b.x - a.x, b.z - a.z); };
    if (P.length > 1) { yaw = face(P[0], P[1]); person.rotation.y = yaw; }
    var rest = function () { gait.rest(); };
    var handle = api.motion && api.motion.each ? api.motion.each(function (dt) {
      if (done || P.length < 2) return;
      var to = P[seg + dir], left = v * dt;
      while (left > 0) {
        var d = pos.distanceTo(to);
        if (d > left) { pos.addScaledVector(to.clone().sub(pos).normalize(), left); left = 0; }
        else {
          pos.copy(to); left -= d; seg += dir;
          if (seg + dir < 0 || seg + dir >= P.length) {
            if (mode === 'pingpong') dir = -dir;
            else if (mode === 'loop') { seg = 0; pos.copy(P[0]); dir = 1; }
            else { done = true; gait.active = false; gait.rest(); if (opt.onEnd) opt.onEnd(person); break; }
          }
          to = P[seg + dir];
        }
      }
      var want = face(pos, to), df = Math.atan2(Math.sin(want - yaw), Math.cos(want - yaw));
      yaw += df * Math.min(1, dt * 4); person.rotation.y = yaw; person.position.copy(pos);
    }, rest) : null;
    return { stop: function () { done = true; gait.active = false; gait.rest(); if (handle) handle.stop(); } };
  };

  return kit;
};
