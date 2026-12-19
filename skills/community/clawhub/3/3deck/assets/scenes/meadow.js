/* 3deck scene: the meadow.
 *
 * A footpath winds across a golden-hour meadow. Each zone is a landmark beside the path: a standing stone,
 * an old tree, a field gate, a lookout, and (always last) a windmill on the rising ground at the end.
 * Grass and flowers are instanced and sway in a shader; the sky is a gradient dome with a low sun.
 * The camera stands on the path at eye height; the cover looks down the path, the end looks back over the whole walk.
 *
 * Marks: a zone may carry `mark` = stone | tree | gate | lookout | windmill to choose its landmark;
 * empty or unknown falls back to the default cycle (stone, tree, gate, lookout, ..., windmill last).
 *
 * Kit (api.kit, style 'real'): path signposts (sign), the lit wall lamps on the gate and the lookout, the benches with
 * their sitters, the walkers on the path (kit.walkPath), the distant trees (kit.instanced) and the trail panels.
 * Motion: the windmill's sails turn through api.motion.spin, the lamps breathe through api.motion.pulse; grass, wings
 * and drifting motes move in shaders at calm speeds. Nothing is animated by hand in tick except the shader clock.
 *
 * Text in the world ("text": "world"): nature-trail panels stand beside the path, one per page that the deck anchors
 * with data-on. Surfaces: panel.why, panel.visit (stone), panel.day, panel.night (tree), panel.signals, panel.shapes
 * (gate), panel.trouble (lookout), panel.meadow (windmill). A panel is built only when the deck asks for its name, and
 * is placed from the page's own camera so it lands on the left of the frame at a size that reads, with the landmark
 * (the subject) on the right. Likely callout points are registered through api.point when the engine has it:
 * meadow.<mark> (the landmark), meadow.patch.<k> (a flower patch beside it), meadow.walker.<k>, meadow.sitter.<k>.
 *
 * Colours are written as sRGB hex and converted to linear, because the stage outputs sRGB without colour management.
 */
window.D3SCENE = function (THREE, api) {
  var S = api.scene, L = api.look;
  var Z = Math.max(1, api.zones.length);
  var rnd = api.rnd(20261209);
  var kit = api.kit, motion = api.motion;
  var world = new THREE.Group();
  S.add(world);

  var col = function (hex) { return new THREE.Color(hex).convertSRGBToLinear(); };
  var scl = function (c, k) { return c.clone().multiplyScalar(k); };
  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  var smooth = function (a, b, x) { var t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  var deg = 180 / Math.PI;

  // ---------------------------------------------------------------- palette and light
  var FOG = col('#8a6e76');                       // haze colour = horizon colour
  var SUN = new THREE.Vector3(0.8, 0.27, -0.54).normalize();
  var SUNC = scl(col('#ffb877'), 2.0);
  var AMBS = scl(col('#a09cb4'), 0.78);
  var AMBG = scl(col('#8a6c54'), 0.7);
  var FOGD = 0.0019;
  S.background = FOG;
  S.fog = new THREE.FogExp2(FOG.getHex(), FOGD);
  S.fog.color.copy(FOG);
  S.background = FOG;
  var sunL = new THREE.DirectionalLight(0xffffff, 1);
  sunL.color.copy(SUNC); sunL.position.copy(SUN).multiplyScalar(100);
  var fillL = new THREE.DirectionalLight(0xffffff, 1);
  fillL.color.copy(scl(col('#8ea2d0'), 0.32)); fillL.position.set(-0.5, 0.35, 0.8).multiplyScalar(100);
  var hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 1);
  hemi.color.copy(AMBS); hemi.groundColor.copy(AMBG);
  S.add(sunL, fillL, hemi);

  var U = {
    uTime: { value: 0 }, uWind: { value: new THREE.Vector2(0.82, 0.57) },
    uSunDir: { value: SUN }, uSunCol: { value: SUNC }, uAmbSky: { value: AMBS }, uAmbGrd: { value: AMBG },
    uFogCol: { value: FOG }, uFogDen: { value: FOGD }
  };
  var shared = function (extra) { return Object.assign({}, U, extra || {}); };
  var FOGGLSL = 'col = mix(col, uFogCol, 1.0 - exp(-uFogDen * uFogDen * vFogD * vFogD));';
  var NOISE = [
    'float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }',
    'float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);',
    '  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }'
  ].join('\n');

  // ---------------------------------------------------------------- path and terrain
  var PX = function (z) { return 16 * Math.sin(z * 0.014 + 0.4) + 7 * Math.sin(z * 0.037 + 2.0); };
  var dPX = function (z) { return 16 * 0.014 * Math.cos(z * 0.014 + 0.4) + 7 * 0.037 * Math.cos(z * 0.037 + 2.0); };
  var YP = function (z) { return -z * 0.017 + 2.5 * Math.sin(z * 0.011); };       // the path climbs as it goes
  var SPACING = 90;
  var Zs = [];
  for (var zi = 0; zi < Z; zi++) Zs.push(-zi * SPACING);
  var zStart = 150, zEnd = Zs[Z - 1] - 170;

  var hills = function (x, z) {
    return 5.5 * Math.sin(x * 0.021 + 1.3) * Math.cos(z * 0.017 + 0.4) + 3.2 * Math.sin(x * 0.047 + z * 0.031 + 2.0) +
      1.8 * Math.sin(x * 0.09 - z * 0.07) + 4;
  };
  var H0 = function (x, z) {
    var d = Math.abs(x - PX(z));
    var c = smooth(7, 80, d);
    var far = smooth(110, 460, d) * (26 + 18 * Math.sin(x * 0.0085 + 1.1) * Math.cos(z * 0.0071) + 8 * Math.sin(x * 0.02 + z * 0.016));
    return YP(z) + c * hills(x, z) + far;
  };

  // which landmark where
  var TYPES = ['stone', 'tree', 'gate', 'lookout', 'windmill'];
  var typeFor = function (k) {
    var mk = api.zones[k] && api.zones[k].mark;
    if (mk && TYPES.indexOf(mk) >= 0) return mk;
    if (Z === 1) return 'stone';
    if (k === Z - 1) return 'windmill';
    if (Z === 2) return 'stone';
    if (Z === 3) return ['stone', 'gate'][k];
    if (Z === 4) return ['stone', 'tree', 'gate'][k];
    return ['stone', 'tree', 'gate', 'lookout'][k % 4];
  };
  var LM = Zs.map(function (z, k) {
    var type = typeFor(k);
    var off = type === 'gate' ? 0 : 11;
    var x = PX(z) + off;
    var ry = Math.atan(dPX(z)) * (type === 'gate' ? 1 : 0.4) + (type === 'gate' ? 0 : -0.12);
    return { k: k, type: type, x: x, z: z, y: H0(x, z), ry: ry, off: off };
  });
  var H = function (x, z) {
    var h = H0(x, z);
    for (var i = 0; i < LM.length; i++) {
      var dx = x - LM[i].x, dz = z - LM[i].z;
      var w = 1 - smooth(10, 26, Math.sqrt(dx * dx + dz * dz));
      if (w > 0) h = lerp(h, LM[i].y, w);
    }
    return h;
  };
  LM.forEach(function (l) { l.y = H0(l.x, l.z); });

  // terrain mesh: columns follow the path (u = sideways distance), spacing grows away from it
  (function () {
    var us = [0], u, s;
    for (u = 0, s = 3.2; u < 1100;) { u += s; us.push(u); us.unshift(-u); if (u > 45) s *= 1.18; }
    var zsA = [], zz, st;
    for (zz = zStart, st = 3.4; zz > zEnd; zz -= 3.4) zsA.push(zz);
    for (zz = zEnd, st = 3.4; zz > zEnd - 1500; ) { st *= 1.2; zz -= st; zsA.push(zz); }
    var back = [];
    for (zz = zStart, st = 3.4; zz < zStart + 700;) { st *= 1.2; zz += st; back.push(zz); }
    zsA = back.reverse().concat(zsA);
    var nu = us.length, nz = zsA.length;
    var pos = new Float32Array(nu * nz * 3), au = new Float32Array(nu * nz), idx = [];
    for (var j = 0; j < nz; j++) {
      var z = zsA[j], px = PX(z);
      for (var i = 0; i < nu; i++) {
        var x = px + us[i], n = j * nu + i;
        pos[n * 3] = x; pos[n * 3 + 1] = H(x, z); pos[n * 3 + 2] = z; au[n] = us[i];
      }
    }
    for (j = 0; j < nz - 1; j++) for (i = 0; i < nu - 1; i++) {
      var a = j * nu + i, b = a + 1, c = a + nu, d = c + 1;
      idx.push(a, b, c, b, d, c);
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aU', new THREE.BufferAttribute(au, 1));
    g.setIndex(idx);
    g.computeVertexNormals();
    var mat = new THREE.ShaderMaterial({
      uniforms: shared({
        uOlive: { value: col('#587a30') }, uSage: { value: col('#8aa24a') }, uGold: { value: col('#bcae52') },
        uPath: { value: col('#8c7660') }, uDust: { value: col('#a89479') }
      }),
      vertexShader: [
        'attribute float aU; varying vec3 vWP; varying vec3 vN; varying float vU; varying float vFogD;',
        'void main(){ vec4 wp = modelMatrix * vec4(position, 1.0); vWP = wp.xyz; vN = normal; vU = aU;',
        '  vec4 mv = viewMatrix * wp; vFogD = -mv.z; gl_Position = projectionMatrix * mv; }'
      ].join('\n'),
      fragmentShader: [
        'uniform vec3 uSunDir, uSunCol, uAmbSky, uAmbGrd, uFogCol, uOlive, uSage, uGold, uPath, uDust; uniform float uFogDen;',
        'varying vec3 vWP; varying vec3 vN; varying float vU; varying float vFogD;',
        NOISE,
        'void main(){',
        '  vec2 p = vWP.xz;',
        '  float n1 = vn(p * 0.045) * 0.65 + vn(p * 0.13) * 0.35;',
        '  float n2 = vn(p * 0.5 + 7.0);',
        '  float n3 = vn(p * 3.1);',
        '  vec3 col = mix(uOlive, uSage, smoothstep(0.25, 0.75, n1));',
        '  col = mix(col, uGold, smoothstep(0.55, 0.85, n1 * 0.7 + n2 * 0.3) * 0.75);',
        '  col *= 0.78 + 0.32 * n2 + 0.12 * n3;',
        '  float pm = 1.0 - smoothstep(1.0, 2.0, abs(vU) + (n2 - 0.5) * 1.3 + (n3 - 0.5) * 0.5);',
        '  vec3 pc = mix(uPath, uDust, n2) * (0.82 + 0.3 * n3);',
        '  col = mix(col, pc, pm);',
        '  vec3 N = normalize(vN);',
        '  float dif = max(dot(N, uSunDir), 0.0);',
        '  vec3 amb = mix(uAmbGrd, uAmbSky, 0.5 + 0.5 * N.y);',
        '  col *= amb + uSunCol * dif;',
        '  ' + FOGGLSL,
        '  gl_FragColor = vec4(col, 1.0);',
        '  #include <encodings_fragment>',
        '}'
      ].join('\n')
    });
    var m = new THREE.Mesh(g, mat);
    m.frustumCulled = false;
    world.add(m);
  })();

  // ---------------------------------------------------------------- sky dome
  (function () {
    var mat = new THREE.ShaderMaterial({
      uniforms: { uTime: U.uTime, uSunDir: U.uSunDir, uZen: { value: col('#1a2440') }, uMid: { value: col('#4a527c') },
        uWarm: { value: col('#ff9a58') }, uFog: U.uFogCol, uLow: { value: col('#a77f86') } },
      side: THREE.BackSide, depthWrite: false, fog: false,
      vertexShader: 'varying vec3 vDir; void main(){ vDir = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
      fragmentShader: [
        'varying vec3 vDir; uniform vec3 uSunDir, uZen, uMid, uWarm, uFog, uLow; uniform float uTime;',
        NOISE,
        'float fbm(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++){ s += a * vn(p); p *= 2.03; a *= 0.5; } return s; }',
        'void main(){',
        '  vec3 d = normalize(vDir); float e = d.y;',
        '  float sd = max(dot(d, uSunDir), 0.0);',
        '  vec3 col = mix(uFog, uLow, smoothstep(0.0, 0.05, e));',
        '  col = mix(col, uMid, smoothstep(0.03, 0.34, e));',
        '  col = mix(col, uZen, smoothstep(0.3, 0.9, e));',
        '  float low = exp(-max(e, 0.0) * 4.0);',
        '  col += uWarm * (pow(sd, 4.0) * 0.28 + pow(sd, 22.0) * 0.5) * low;',
        '  col += vec3(1.0, 0.82, 0.58) * smoothstep(0.9992, 0.99985, sd) * 1.1;',
        '  if (e > 0.0) {',
        '    vec2 uv = d.xz / (e + 0.14);',
        '    float n = fbm(uv * vec2(0.55, 1.5) + vec2(uTime * 0.0015, 0.0));',
        '    float cl = smoothstep(0.52, 0.78, n) * smoothstep(0.015, 0.14, e) * (1.0 - smoothstep(0.45, 0.85, e));',
        '    vec3 cc = mix(uMid * 0.95, uWarm * 0.9 + vec3(0.12), clamp(pow(sd, 2.0) * 1.1, 0.0, 1.0) * 0.8 + 0.08 * (1.0 - e));',
        '    col = mix(col, cc, cl * 0.75);',
        '  }',
        '  col += (hash(gl_FragCoord.xy) - 0.5) / 200.0;',
        '  gl_FragColor = vec4(col, 1.0);',
        '  #include <encodings_fragment>',
        '}'
      ].join('\n')
    });
    var dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), mat);
    dome.frustumCulled = false; dome.renderOrder = -10;
    S.add(dome);
  })();

  // ---------------------------------------------------------------- geometry builder for landmarks
  var _q = new THREE.Quaternion(), _e = new THREE.Euler(), _s = new THREE.Vector3(), _p = new THREE.Vector3();
  var M = function (x, y, z, rx, ry, rz, sx, sy, sz) {
    _e.set(rx || 0, ry || 0, rz || 0); _q.setFromEuler(_e);
    if (sx == null) sx = 1;
    return new THREE.Matrix4().compose(_p.set(x, y, z), _q, _s.set(sx, sy == null ? sx : sy, sz == null ? sx : sz));
  };
  var hash3 = function (x, y, z) {
    var s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453;
    return s - Math.floor(s);
  };
  function Builder() { this.p = []; this.n = []; this.c = []; this.base = new THREE.Matrix4(); }
  Builder.prototype.add = function (geo, mat, hex, o) {
    o = o || {};
    var g = geo.index ? geo.toNonIndexed() : geo.clone();
    g.applyMatrix4(this.base.clone().multiply(mat));
    if (!o.smooth) g.computeVertexNormals();
    var pa = g.attributes.position, na = g.attributes.normal;
    var c1 = col(hex), c2 = o.hex2 ? col(o.hex2) : null, tmp = new THREE.Color();
    var vr = o.vary == null ? 0.2 : o.vary, gn = o.gain || this.gain || 1;
    for (var i = 0; i < pa.count; i += 3) {
      var cx = (pa.getX(i) + pa.getX(i + 1) + pa.getX(i + 2)) / 3, cy = (pa.getY(i) + pa.getY(i + 1) + pa.getY(i + 2)) / 3, cz = (pa.getZ(i) + pa.getZ(i + 1) + pa.getZ(i + 2)) / 3;
      var h = hash3(cx, cy, cz), f = 1 + vr * (h - 0.5) * 2;
      tmp.copy(c1).multiplyScalar(gn);
      if (c2) {
        var m = (o.mix == null ? 0.5 : o.mix) * hash3(cx * 0.7 + 3, cy * 0.7, cz * 0.7);
        if (o.low) m += clamp(1 - cy / o.low, 0, 1) * 0.6;
        tmp.lerp(c2, clamp(m, 0, 1));
      }
      for (var k = 0; k < 3; k++) {
        this.p.push(pa.getX(i + k), pa.getY(i + k), pa.getZ(i + k));
        this.n.push(na.getX(i + k), na.getY(i + k), na.getZ(i + k));
        this.c.push(tmp.r * f, tmp.g * f, tmp.b * f);
      }
    }
  };
  Builder.prototype.geometry = function () {
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3));
    return g;
  };
  var LAMB = new THREE.MeshLambertMaterial({ vertexColors: true });
  var deform = function (g, amp, f, seed) {
    var p = g.attributes.position, v = new THREE.Vector3();
    for (var i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      var n = Math.sin(v.x * f + seed) * Math.sin(v.y * f * 1.3 + seed * 1.7) * Math.sin(v.z * f * 0.9 + seed * 2.3);
      var m = Math.sin(v.x * f * 2.1 + seed * 3) * Math.cos(v.z * f * 2.3 + seed);
      var s = 1 + amp * (n * 1.4 + m * 0.5);
      p.setXYZ(i, v.x * s, v.y * (1 + (s - 1) * 0.6), v.z * s);
    }
    return g;
  };
  var BOX = new THREE.BoxGeometry(1, 1, 1);
  var bx = function (B, x, y, z, w, h, d, hex, o, rx, ry, rz) { B.add(BOX, M(x, y, z, rx, ry, rz, w, h, d), hex, o); };
  var _qa = new THREE.Quaternion(), _up = new THREE.Vector3(0, 1, 0), _dv = new THREE.Vector3();
  var cylCache = {};
  var limb = function (B, a, b, r0, r1, hex, o, sides) {
    _dv.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    var len = _dv.length(); _dv.normalize();
    _qa.setFromUnitVectors(_up, _dv);
    var key = r0 + '_' + r1 + '_' + (sides || 6);
    var g = cylCache[key] || (cylCache[key] = new THREE.CylinderGeometry(r1, r0, 1, sides || 6, 1));
    var m = new THREE.Matrix4().compose(_p.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), _qa, _s.set(1, len, 1));
    B.add(g, m, hex, o);
  };
  var rock = function (B, x, y, z, r, sy, hex, o, seed) {
    var g = deform(new THREE.IcosahedronGeometry(1, 1), 0.22, 1.7, seed || (x * 3.1 + z * 1.7));
    B.add(g, M(x, y, z, rnd() * 3, rnd() * 6, rnd() * 3, r, r * (sy || 0.7), r * 0.9), hex, o || { hex2: '#6b7852', mix: 0.55, low: r * 1.5 });
  };

  // ---------------------------------------------------------------- landmarks
  var STONE = '#8f897d', STONE2 = '#6f7a53', WOOD = '#76644f', WOOD2 = '#8a7860', DWOOD = '#4f4237';
  var lampHalos = [];      // halo materials of the wall lamps, pulsed below

  var buildStone = function (B) {
    var g = deform(new THREE.CylinderGeometry(0.62, 0.95, 1, 6, 4), 0.14, 2.2, 1.3);
    B.add(g, M(0, 2.45, 0, 0.03, 0.4, -0.04, 1.0, 4.9, 0.78), STONE, { hex2: STONE2, mix: 0.5, low: 2.2, vary: 0.12 });
    B.add(new THREE.TorusGeometry(0.3, 0.04, 5, 18), M(0, 3.4, 0.4, 0, 0, 0, 1, 1, 0.6), '#4f4b43', { smooth: true, vary: 0.05 });
    bx(B, 0, 2.85, 0.4, 0.07, 0.8, 0.07, '#4f4b43', { vary: 0.05 });
    for (var i = 0; i < 5; i++) {
      var th = Math.PI + (i / 4 - 0.5) * 2.4, R = 7.6 + rnd() * 1.2, hh = 1.0 + rnd() * 0.9;
      var s = deform(new THREE.CylinderGeometry(0.4, 0.66, 1, 5, 2), 0.15, 2.0, i * 1.9);
      B.add(s, M(Math.sin(th) * R, hh / 2 - 0.1, Math.cos(th) * R, (rnd() - 0.5) * 0.14, rnd() * 6, (rnd() - 0.5) * 0.14, 1, hh, 0.9), STONE, { hex2: STONE2, mix: 0.5, low: 1.8, vary: 0.14 });
    }
    for (i = 0; i < 8; i++) {
      var a = rnd() * 6.28, r = 1.4 + rnd() * 3.4;
      rock(B, Math.sin(a) * r, 0.05, Math.cos(a) * r, 0.2 + rnd() * 0.4, 0.6, STONE);
    }
    var cx = -2.7, cz = 1.5, ch = 0;
    [0.55, 0.42, 0.3].forEach(function (r, k) { rock(B, cx + (rnd() - 0.5) * 0.12, ch + r * 0.28, cz + (rnd() - 0.5) * 0.12, r, 0.45, '#9a9488', { hex2: STONE2, mix: 0.3, vary: 0.1 }, k); ch += r * 0.5; });
    for (i = 0; i < 4; i++) bx(B, -8.5 + i * 2.0 + rnd() * 0.3, 0.05, 2.6 + (rnd() - 0.5) * 0.5, 0.95 + rnd() * 0.3, 0.14, 0.7 + rnd() * 0.2, '#a39d90', { vary: 0.12 }, 0, rnd() * 0.6, 0);
    return { h: 5, ty: 2.4, d: 19, sx: 5, sl: 11, sign: [-13.5, 22] };
  };

  var buildTree = function (B) {
    var T = '#5b4a3b', T2 = '#74624e';
    limb(B, [0, -0.3, 0], [0, 1.8, 0], 1.9, 1.15, T, { vary: 0.1, hex2: '#6d6a45', mix: 0.3, low: 1.5 }, 9);
    var path = [[0, 1.6, 0, 1.15], [0.35, 3.6, 0.1, 0.98], [-0.25, 5.6, 0, 0.8], [0.15, 7.6, 0.2, 0.6]];
    for (var i = 0; i < path.length - 1; i++) limb(B, path[i], path[i + 1], path[i][3], path[i + 1][3], T, { vary: 0.1 }, 9);
    for (i = 0; i < 7; i++) {
      var a = i / 7 * 6.28 + 0.3;
      limb(B, [Math.sin(a) * 0.3, 1.5, Math.cos(a) * 0.3], [Math.sin(a) * (3.1 + rnd()), -0.1, Math.cos(a) * (3.1 + rnd())], 0.6, 0.12, T, { vary: 0.1 }, 6);
    }
    var tips = [];
    for (i = 0; i < 7; i++) {
      var an = i / 7 * 6.28 + rnd() * 0.5, rr = 4 + rnd() * 3, y0 = 5.2 + rnd() * 2.5, y1 = 9 + rnd() * 3;
      var e = [Math.sin(an) * rr, y1, Math.cos(an) * rr], m = [Math.sin(an) * rr * 0.45, y0 + 1.5, Math.cos(an) * rr * 0.45];
      limb(B, [0, y0, 0], m, 0.5, 0.36, T2, { vary: 0.1 }, 6);
      limb(B, m, e, 0.36, 0.12, T2, { vary: 0.1 }, 6);
      tips.push(e);
      limb(B, m, [m[0] + Math.sin(an + 0.7) * 2.2, m[1] + 2, m[2] + Math.cos(an + 0.7) * 2.2], 0.2, 0.07, T2, { vary: 0.1 }, 5);
    }
    // swing from a low limb
    limb(B, [0.4, 5.3, 0.1], [4.4, 6.5, 1.3], 0.34, 0.14, T2, { vary: 0.1 }, 6);
    limb(B, [4.0, 6.28, 0.95], [4.0, 1.5, 0.95], 0.025, 0.025, '#b0a283', { smooth: true, vary: 0.05 }, 4);
    limb(B, [4.0, 6.28, 1.65], [4.0, 1.5, 1.65], 0.025, 0.025, '#b0a283', { smooth: true, vary: 0.05 }, 4);
    bx(B, 4.0, 1.45, 1.3, 0.34, 0.07, 1.0, WOOD2, { vary: 0.08 });
    // canopy
    var greens = ['#546431', '#677738', '#7a7e3a', '#5d6e35', '#8a8640'];
    var blobs = [];
    tips.forEach(function (t) { blobs.push([t[0], t[1] + 0.8, t[2], 3 + rnd() * 1.2]); blobs.push([t[0] * 0.6, t[1] + 2.4, t[2] * 0.6, 3.4 + rnd()]); });
    for (i = 0; i < 9; i++) { var b = rnd() * 6.28, br = rnd() * 4.5; blobs.push([Math.sin(b) * br, 10 + rnd() * 3.2, Math.cos(b) * br, 3 + rnd() * 1.2]); }
    blobs.forEach(function (bb, k) {
      var g = deform(new THREE.IcosahedronGeometry(1, 2), 0.2, 1.4, k * 2.3);
      B.add(g, M(bb[0], bb[1], bb[2], 0, rnd() * 6, 0, bb[3], bb[3] * 0.72, bb[3]), greens[k % greens.length], { vary: 0.18, hex2: '#9a8f45', mix: 0.55 * (bb[1] > 11 ? 1 : 0.3) });
    });
    for (i = 0; i < 26; i++) { var q = rnd() * 6.28, qr = 2 + rnd() * 6; B.add(new THREE.CircleGeometry(0.25 + rnd() * 0.2, 6), M(Math.sin(q) * qr, 0.06, Math.cos(q) * qr, -Math.PI / 2, 0, rnd() * 6), '#a88a45', { vary: 0.2 }); }
    return { h: 14, ty: 6.3, d: 38, sx: 16, sl: 20, sign: [-12, 46] };
  };

  var buildGate = function (B) {
    var step = 2.4, i;
    for (i = -6; i <= 6; i++) {
      if (Math.abs(i) < 1) continue;
      var x = i * step - Math.sign(i) * 0.7 + (rnd() - 0.5) * 0.1, ph = 1.35 + (rnd() - 0.5) * 0.2;
      bx(B, x, ph / 2 - 0.05, 0, 0.2, ph, 0.2, WOOD, { vary: 0.14, hex2: '#8b8574', mix: 0.4 }, (rnd() - 0.5) * 0.06, rnd() * 3, (rnd() - 0.5) * 0.06);
      if (i !== -6 && i !== 6 && Math.abs(i) !== 1) { /* rails between this post and the next */ }
    }
    var posts = [];
    for (i = -6; i <= 6; i++) if (Math.abs(i) >= 1) posts.push(i * step - Math.sign(i) * 0.7);
    var rails = function (x0, x1) {
      [0.55, 0.92, 1.25].forEach(function (y, k) {
        var len = Math.abs(x1 - x0);
        bx(B, (x0 + x1) / 2, y + (rnd() - 0.5) * 0.05, 0.14, len, 0.1, 0.06, WOOD2, { vary: 0.14, hex2: '#8b8574', mix: 0.3 }, 0, 0, (rnd() - 0.5) * 0.04);
      });
    };
    for (i = 0; i < posts.length - 1; i++) { if (posts[i] < 0 && posts[i + 1] > 0) continue; rails(posts[i], posts[i + 1]); }
    // gate posts
    [-1.9, 1.9].forEach(function (x) {
      bx(B, x, 1.2, 0, 0.34, 2.5, 0.34, DWOOD, { vary: 0.12, hex2: '#8b8574', mix: 0.3 });
      bx(B, x, 2.5, 0, 0.42, 0.12, 0.42, '#5d4f42', { vary: 0.1 });
    });
    // the leaf, swung half open about its hinge
    var prev = B.base;
    B.base = prev.clone().multiply(M(-1.72, 0, 0.05, 0, -0.95, 0));
    bx(B, 0.04, 0.68, 0, 0.1, 1.3, 0.07, WOOD2, { vary: 0.12 });
    bx(B, 3.3, 0.68, 0, 0.1, 1.3, 0.07, WOOD2, { vary: 0.12 });
    [0.18, 0.5, 0.82, 1.14].forEach(function (y) { bx(B, 1.67, y, 0, 3.3, 0.1, 0.06, WOOD, { vary: 0.14, hex2: '#8b8574', mix: 0.3 }); });
    var dl = Math.hypot(3.3, 0.96);
    bx(B, 1.67, 0.66, 0.05, dl, 0.09, 0.05, '#6a5a48', { vary: 0.1 }, 0, 0, Math.atan2(0.96, 3.3));
    B.base = prev;
    // flanking stonework
    for (var s = -1; s <= 1; s += 2) for (i = 0; i < 16; i++) rock(B, s * (15 + rnd() * 3.6), 0.2 + (i > 9 ? 0.4 : 0), (rnd() - 0.5) * 0.9, 0.38 + rnd() * 0.3, 0.7, '#8d877a');
    for (i = 0; i < 12; i++) rock(B, (rnd() - 0.5) * 3, 0.05, 0.9 + rnd() * 1.4, 0.12 + rnd() * 0.16, 0.5, '#9a9488');
    return { h: 3, ty: 1.5, d: 23, sx: 8, sl: 5, sign: [3.4, 28], lantern: [1.9, 2.3, 0.17] };
  };

  var buildLookout = function (B) {
    var W = '#7c6a54';
    var legs = [[-1.9, -1.9], [1.9, -1.9], [-1.9, 1.9], [1.9, 1.9]];
    legs.forEach(function (l) { limb(B, [l[0] * 1.45, -0.2, l[1] * 1.45], [l[0] * 0.82, 5.7, l[1] * 0.82], 0.2, 0.15, DWOOD, { vary: 0.1, hex2: '#8b8574', mix: 0.3 }, 6); });
    [1.2, 3.2].forEach(function (y) {
      var f = 1.45 - (y + 0.2) / 5.9 * 0.63;
      for (var k = 0; k < 4; k++) {
        var a = legs[k], b = legs[(k + 1) % 4 === 2 ? 3 : (k === 3 ? 2 : (k + 1))];
      }
      var s = 1.9 * f;
      limb(B, [-s, y, -s], [s, y + 1.4, -s], 0.06, 0.06, WOOD, { vary: 0.1 }, 4);
      limb(B, [s, y, -s], [-s, y + 1.4, -s], 0.06, 0.06, WOOD, { vary: 0.1 }, 4);
      limb(B, [-s, y, s], [s, y + 1.4, s], 0.06, 0.06, WOOD, { vary: 0.1 }, 4);
      limb(B, [-s, y, -s], [-s, y + 1.4, s], 0.06, 0.06, WOOD, { vary: 0.1 }, 4);
      limb(B, [s, y, s], [s, y + 1.4, -s], 0.06, 0.06, WOOD, { vary: 0.1 }, 4);
    });
    bx(B, 0, 5.75, 0, 3.7, 0.2, 3.7, WOOD2, { vary: 0.12 });
    for (var i = 0; i < 7; i++) bx(B, -1.5 + i * 0.5, 5.87, 0, 0.02, 0.02, 3.6, DWOOD, { vary: 0 });
    // railing on three sides
    [[-1.75, 0, 0.1, 3.5], [1.75, 0, 0.1, 3.5], [0, -1.75, 3.5, 0.1]].forEach(function (r) {
      bx(B, r[0], 6.5, r[1], r[2], 0.08, r[3], WOOD, { vary: 0.1 });
      bx(B, r[0], 6.15, r[1], r[2], 0.06, r[3], WOOD, { vary: 0.1 });
    });
    for (i = 0; i < 4; i++) { bx(B, -1.75, 6.15, -1.75 + i * 1.17, 0.12, 0.9, 0.12, DWOOD, { vary: 0.1 }); bx(B, 1.75, 6.15, -1.75 + i * 1.17, 0.12, 0.9, 0.12, DWOOD, { vary: 0.1 }); }
    bx(B, -0.6, 6.15, -1.75, 0.12, 0.9, 0.12, DWOOD, { vary: 0.1 }); bx(B, 0.6, 6.15, -1.75, 0.12, 0.9, 0.12, DWOOD, { vary: 0.1 });
    // roof posts and roof
    [[-1.75, -1.75], [1.75, -1.75], [-1.75, 1.75], [1.75, 1.75]].forEach(function (p) { bx(B, p[0], 7.0, p[1], 0.14, 2.3, 0.14, DWOOD, { vary: 0.1 }); });
    B.add(new THREE.ConeGeometry(3.3, 1.7, 4), M(0, 9.1, 0, 0, Math.PI / 4, 0), '#5a4a3d', { vary: 0.12, hex2: '#7a7a52', mix: 0.4 });
    bx(B, 0, 8.25, 0, 3.6, 0.1, 3.6, DWOOD, { vary: 0.1 });
    // ladder
    limb(B, [-0.45, 0, 3.2], [-0.45, 5.9, 1.9], 0.05, 0.05, WOOD, { vary: 0.1 }, 4);
    limb(B, [0.45, 0, 3.2], [0.45, 5.9, 1.9], 0.05, 0.05, WOOD, { vary: 0.1 }, 4);
    for (i = 0; i < 14; i++) { var t = (i + 0.5) / 14; bx(B, 0, t * 5.8, 3.2 - t * 1.3, 0.9, 0.05, 0.07, WOOD2, { vary: 0.1 }); }
    for (i = 0; i < 14; i++) rock(B, (rnd() - 0.5) * 7, 0.05, (rnd() - 0.5) * 7, 0.15 + rnd() * 0.2, 0.5, '#8d877a');
    return { h: 9.5, ty: 4.6, d: 32, sx: 5, sl: 14, sign: [-6.5, 34], lantern: [-1.75, 6.6, 1.82] };
  };

  var buildWindmill = function (B, grp) {
    var HT = 10.5, HUB = 11.3;
    B.add(new THREE.CylinderGeometry(2.4, 3.6, HT, 12, 3), M(0, HT / 2, 0), '#cdbfa8', { smooth: true, vary: 0.05, hex2: '#9d9283', mix: 0.35, low: 2.2 });
    for (var k = 0; k < 3; k++) {
      var y = 1.5 + k * 3.4, r = 3.6 - (y / HT) * 1.2 + 0.07;
      B.add(new THREE.CylinderGeometry(r, r, 0.14, 12), M(0, y, 0), '#8f8372', { smooth: true, vary: 0.03 });
    }
    // gallery
    B.add(new THREE.CylinderGeometry(4.4, 4.4, 0.2, 14), M(0, 3.1, 0), WOOD2, { smooth: true, vary: 0.08 });
    for (k = 0; k < 18; k++) { var a = k / 18 * 6.283; bx(B, Math.sin(a) * 4.3, 3.65, Math.cos(a) * 4.3, 0.09, 0.9, 0.09, DWOOD, { vary: 0.1 }); }
    B.add(new THREE.TorusGeometry(4.3, 0.04, 4, 28), M(0, 4.1, 0, Math.PI / 2, 0, 0), WOOD, { smooth: true, vary: 0.05 });
    // door and windows
    bx(B, 0, 1.05, 3.45, 1.1, 2.1, 0.25, '#3d3028', { vary: 0.05 }, 0, 0, 0);
    bx(B, 0, 2.2, 3.4, 1.4, 0.18, 0.3, '#8f8372', { vary: 0.05 });
    [[0, 6.2], [0, 8.6]].forEach(function (w, i) { bx(B, 0, w[1], 2.62 - i * 0.18, 0.7, 1.0, 0.3, '#2c2622', { vary: 0.05 }); bx(B, 0, w[1] - 0.58, 2.7 - i * 0.18, 1.0, 0.1, 0.32, '#8f8372', { vary: 0.05 }); });
    // cap
    B.add(new THREE.CylinderGeometry(2.55, 2.5, 0.35, 12), M(0, HT + 0.1, 0), '#5a4a3d', { smooth: true, vary: 0.06 });
    B.add(new THREE.ConeGeometry(2.8, 3.1, 12), M(0, HT + 1.75, 0), '#5b4a3e', { smooth: true, vary: 0.1, hex2: '#7b7a54', mix: 0.35 });
    B.add(new THREE.SphereGeometry(0.25, 8, 6), M(0, HT + 3.4, 0), '#3d3028', { smooth: true });
    // shaft and hub
    limb(B, [0, HUB, 1.0], [0, HUB, 3.35], 0.4, 0.3, '#3d3028', { vary: 0.04 }, 8);
    B.add(new THREE.SphereGeometry(0.62, 10, 8), M(0, HUB, 3.45, 0, 0, 0, 1, 1, 0.8), '#2d2520', { smooth: true });
    // fantail on the back
    limb(B, [0, HT + 0.6, -2.3], [0, HT + 0.6, -4.6], 0.07, 0.07, DWOOD, { vary: 0.05 }, 5);
    for (k = 0; k < 6; k++) { var fa = k / 6 * 6.283; bx(B, Math.sin(fa) * 0.9, HT + 0.6 + Math.cos(fa) * 0.9, -4.7, 0.3, 1.5, 0.05, '#8f8372', { vary: 0.1 }, 0, 0, -fa); }
    // sails: four stocks with lattice frames, rotating about the hub
    var SB = new Builder();
    for (k = 0; k < 4; k++) {
      var rot = k * Math.PI / 2;
      SB.base = M(0, 0, 0, 0, 0, rot);
      bx(SB, 0, 0, 0, 0.26, 14.6, 0.14, '#4d4034', { vary: 0.06 });
      bx(SB, 0, 0, 0.06, 0.4, 0.4, 0.3, '#2d2520', { vary: 0 });
      // frame on the leading side of the stock
      bx(SB, 0.55, 4.4, 0.02, 0.07, 5.4, 0.05, '#bdb199', { vary: 0.08 });
      bx(SB, 1.75, 4.4, 0.02, 0.07, 5.4, 0.05, '#bdb199', { vary: 0.08 });
      for (var j = 0; j <= 9; j++) bx(SB, 1.15, 1.8 + j * 0.6, 0.02, 1.25, 0.05, 0.05, '#bdb199', { vary: 0.08 });
      bx(SB, 1.15, 4.4, 0.0, 1.2, 5.4, 0.015, '#c9bfa6', { vary: 0.05 });
    }
    var sm = new THREE.Mesh(SB.geometry(), LAMB);
    sm.position.set(0, HUB, 3.62);
    grp.add(sm);
    sm.name = 'rotor'; grp.rotor = sm;
    if (motion) motion.spin(sm, { axis: 'z', speed: -0.22 });   // a natural, slow turn
    for (k = 0; k < 9; k++) rock(B, (rnd() - 0.5) * 10, 0.05, 4 + rnd() * 3, 0.15 + rnd() * 0.25, 0.5, '#8d877a');
    return { h: 18, ty: 8.2, d: 44, sx: 9, sl: 28, sign: [-9, 56] };
  };

  var BUILD = { stone: buildStone, tree: buildTree, gate: buildGate, lookout: buildLookout, windmill: buildWindmill };

  // fake soft ground shadow that follows the terrain
  // alpha-only falloff from the engine (a canvas gradient on a transparent canvas leaves coloured specks)
  var shadowTex = api.radialTex([[0, 0.62], [0.55, 0.3], [1, 0]]);
  var sdir = new THREE.Vector2(-SUN.x, -SUN.z).normalize();
  var shadowMat = new THREE.MeshBasicMaterial({ map: shadowTex, color: 0x0a0814, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  var addShadow = function (l, info) {
    var n = 12, pos = [], uv = [], idx = [];
    var len = info.sl, wd = info.sx, cx = l.x + sdir.x * len * 0.35, cz = l.z + sdir.y * len * 0.35;
    for (var j = 0; j <= n; j++) for (var i = 0; i <= n; i++) {
      var a = i / n - 0.5, b = j / n - 0.5;
      var x = cx + sdir.x * b * len - sdir.y * a * wd, z = cz + sdir.y * b * len + sdir.x * a * wd;
      pos.push(x, H(x, z) + 0.12, z); uv.push(i / n, j / n);
    }
    for (j = 0; j < n; j++) for (i = 0; i < n; i++) { var p = j * (n + 1) + i; idx.push(p, p + n + 1, p + 1, p + 1, p + n + 1, p + n + 2); }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx);
    var m = new THREE.Mesh(g, shadowMat);
    m.renderOrder = 1;
    world.add(m);
  };

  var lw = function (l, lx, lz) { var s = Math.sin(l.ry), c = Math.cos(l.ry); return [l.x + lx * c + lz * s, l.z - lx * s + lz * c]; };
  var woodMat = function (hex) { return new THREE.MeshStandardMaterial({ color: col(hex), roughness: 0.92, metalness: 0 }); };
  var WM = { body: woodMat('#6b5640'), dark: woodMat('#4f4237'), frame: woodMat('#5d4a38') };   // timber for boards and posts
  LM.forEach(function (l) {
    var B = new Builder(), grp = new THREE.Group();
    var info = BUILD[l.type](B, grp);
    for (var kk in info) l[kk] = info[kk];
    var mesh = new THREE.Mesh(B.geometry(), LAMB);
    grp.add(mesh);
    // the path signpost with the zone's name: a kit sign on a post
    var zone = api.zones[l.k];
    if (zone && info.sign && kit) {
      var sg = kit.build('sign', { style: 'real', variant: 'post', text: zone.label, h: 0.46, base: 1.1, fg: '#f2e4c4', bg: '#4a3d33', materials: WM });
      var sp = lw(l, info.sign[0], info.sign[1]);
      sg.position.set(info.sign[0], H(sp[0], sp[1]) - l.y, info.sign[1]); sg.rotation.y = 0.25;
      grp.add(sg);
    }
    // a lit wall lamp on the post (the gate, the lookout)
    if (info.lantern && kit) {
      var lp = kit.build('lamp', { style: 'real', variant: 'wall', color: '#ffb86a', power: 0.9, light: false });
      lp.position.set(info.lantern[0], info.lantern[1], info.lantern[2]);
      grp.add(lp);
      var hm = lp.userData.halo && lp.userData.halo.material;
      if (hm && lampHalos.indexOf(hm) < 0) lampHalos.push(hm);
    }
    l.grp = grp;
    grp.position.set(l.x, l.y, l.z);
    grp.rotation.y = l.ry;
    world.add(grp);
    addShadow(l, info);
  });

  // ---------------------------------------------------------------- distant trees (kit, instanced) and scattered rocks
  (function () {
    var B = new Builder(), tr = api.rnd(77), spots = { broad: [], round: [] };
    var total = (zStart - zEnd);
    var n = 0;
    for (var c = 0; c < 26 + Z * 6; c++) {
      var z0 = zStart - tr() * total, side = tr() < 0.5 ? -1 : 1, u0 = side * (38 + tr() * 130 * (tr() < 0.35 ? 3 : 1));
      var cnt = 2 + Math.floor(tr() * 5), sc0 = 1.8 + tr() * 1.5;
      for (var i = 0; i < cnt; i++) {
        var x = PX(z0) + u0 + (tr() - 0.5) * 18, z = z0 + (tr() - 0.5) * 18, sc = sc0 * (0.7 + tr() * 0.6);
        spots[n++ % 3 ? 'broad' : 'round'].push({ x: x, y: H(x, z) - 0.1, z: z, ry: tr() * 6.283, s: sc * 0.85 });
      }
    }
    if (kit) {
      world.add(kit.instanced('tree', { style: 'real', kind: 'broad', height: 6, leaf: '#2c3a1a', leaf2: '#3d4a26' }, spots.broad));
      world.add(kit.instanced('tree', { style: 'real', kind: 'round', height: 6, leaf: '#34431d', leaf2: '#4a5429' }, spots.round));
    }
    for (c = 0; c < 70; c++) {
      var zr = zStart - tr() * total, ur = (tr() < 0.5 ? -1 : 1) * (3 + tr() * 50);
      var rx = PX(zr) + ur;
      rock(B, rx, H(rx, zr) + 0.05, zr, 0.25 + tr() * 0.6, 0.6, '#8d877a');
    }
    var mesh = new THREE.Mesh(B.geometry(), LAMB);
    mesh.frustumCulled = false;
    world.add(mesh);
  })();

  // ---------------------------------------------------------------- grass and flowers (instanced, wind in the vertex shader)
  var WINDGLSL = [
    'float gust = sin(uTime * 0.7 - dot(aOff.xz, uWind) * 0.05) * 0.5 + 0.5;',   // one slow gust rolling over the field
    'float flut = sin(uTime * 0.55 + aOff.x * 0.12 + aOff.z * 0.09 + aPar.w * 2.0);'
  ].join('\n');

  var samplePositions = function (N, r, avoid) {
    var out = [], tries = 0;
    while (out.length < N * 2 && tries < N * 6) {
      tries++;
      var x, z;
      if (r() < 0.62) {
        var l = LM[Math.floor(r() * LM.length)], a = r() * 6.283, rr = 2.5 + 44 * Math.pow(r(), 1.5);
        x = l.x + Math.sin(a) * rr; z = l.z + Math.cos(a) * rr;
      } else {
        z = zStart - 20 - r() * (zStart - zEnd - 60);
        x = PX(z) + (r() < 0.5 ? -1 : 1) * (1.4 + 60 * Math.pow(r(), 1.6));
      }
      var u = x - PX(z);
      if (Math.abs(u) < 1.5) continue;
      var bad = false;
      for (var i = 0; i < LM.length; i++) {
        var dx = x - LM[i].x, dz = z - LM[i].z;
        if (dx * dx + dz * dz < avoid[LM[i].type] * avoid[LM[i].type]) { bad = true; break; }
      }
      if (bad) continue;
      out.push(x, z, u);
      if (out.length >= N * 3) break;
    }
    return out;
  };
  var AVOID = { stone: 1.4, tree: 2.2, gate: 1.2, lookout: 3.4, windmill: 4.2 };
  var patch = function (x, z) { return 0.5 + 0.5 * Math.sin(x * 0.11 + 1.0) * Math.sin(z * 0.09 + 2.0); };

  (function () {
    var N = Math.min(78000, 30000 + 9000 * Z), gr = api.rnd(5);
    var pts = samplePositions(N, gr, AVOID);
    N = Math.floor(pts.length / 3);
    var off = new Float32Array(N * 3), par = new Float32Array(N * 4);
    for (var i = 0; i < N; i++) {
      var x = pts[i * 3], z = pts[i * 3 + 1], u = Math.abs(pts[i * 3 + 2]);
      off[i * 3] = x; off[i * 3 + 1] = H(x, z) - 0.03; off[i * 3 + 2] = z;
      var h = (0.36 + 0.45 * gr()) * (0.7 + 0.6 * patch(x, z)) * (0.4 + 0.6 * smooth(1.4, 4.0, u));
      par[i * 4] = gr() * 6.283; par[i * 4 + 1] = h; par[i * 4 + 2] = 0.07 + 0.05 * gr(); par[i * 4 + 3] = clamp(patch(x * 1.7, z * 1.3) * 0.7 + gr() * 0.5, 0, 1);
    }
    var base = new THREE.BufferGeometry();
    base.setAttribute('position', new THREE.Float32BufferAttribute([-0.5, 0, 0, 0.5, 0, 0, -0.27, 0.5, 0, 0.27, 0.5, 0, 0, 1, 0], 3));
    base.setIndex([0, 1, 2, 1, 3, 2, 2, 3, 4]);
    var g = new THREE.InstancedBufferGeometry();
    g.index = base.index; g.setAttribute('position', base.attributes.position);
    g.setAttribute('aOff', new THREE.InstancedBufferAttribute(off, 3));
    g.setAttribute('aPar', new THREE.InstancedBufferAttribute(par, 4));
    g.instanceCount = N;
    var mat = new THREE.ShaderMaterial({
      uniforms: shared({ uC0: { value: col('#46662c') }, uC1: { value: col('#6f9a3c') }, uC2: { value: col('#c4c264') } }),
      side: THREE.DoubleSide,
      vertexShader: [
        'attribute vec3 aOff; attribute vec4 aPar; uniform float uTime; uniform vec2 uWind;',
        'varying float vT; varying float vTint; varying vec3 vN; varying vec3 vW; varying float vFogD;',
        'void main(){',
        '  float t = position.y;',
        '  float h = aPar.y * (1.0 - smoothstep(120.0, 190.0, distance(cameraPosition, aOff)));',
        '  float ca = cos(aPar.x), sa = sin(aPar.x);',
        '  vec3 loc = vec3(position.x * aPar.z, t * h, 0.0);',
        '  vec3 p = vec3(ca * loc.x, loc.y, -sa * loc.x);',
        WINDGLSL,
        '  float bend = (0.3 + 0.5 * gust + 0.06 * flut) * t * t * h * 0.6;',
        '  p.xz += uWind * bend; p.y -= bend * bend * 0.4;',
        '  vec3 w = aOff + p; vW = w; vT = t; vTint = aPar.w;',
        '  vN = normalize(mix(vec3(sa, 0.0, ca), vec3(0.0, 1.0, 0.0), 0.62));',
        '  vec4 mv = viewMatrix * vec4(w, 1.0); vFogD = -mv.z; gl_Position = projectionMatrix * mv;',
        '}'
      ].join('\n'),
      fragmentShader: [
        'uniform vec3 uSunDir, uSunCol, uAmbSky, uAmbGrd, uFogCol, uC0, uC1, uC2; uniform float uFogDen;',
        'varying float vT; varying float vTint; varying vec3 vN; varying vec3 vW; varying float vFogD;',
        'void main(){',
        '  vec3 tip = mix(uC1, uC2, vTint);',
        '  vec3 col = mix(uC0, tip, smoothstep(0.0, 0.85, vT));',
        '  vec3 V = normalize(vW - cameraPosition);',
        '  float dif = max(dot(vN, uSunDir), 0.0);',
        '  float trans = pow(max(dot(V, uSunDir), 0.0), 3.0) * vT;',
        '  vec3 amb = mix(uAmbGrd, uAmbSky, 0.5 + 0.5 * vN.y) * mix(0.5, 1.0, vT);',
        '  col *= amb + uSunCol * (dif * 0.75 * mix(0.35, 1.0, vT) + trans * 0.7);',
        '  ' + FOGGLSL,
        '  gl_FragColor = vec4(col, 1.0);',
        '  #include <encodings_fragment>',
        '}'
      ].join('\n')
    });
    var m = new THREE.Mesh(g, mat);
    m.frustumCulled = false;
    world.add(m);
  })();

  (function () {
    var fr = api.rnd(9);
    var pals = ['#f4f0e6', '#f0d874', '#9a82c8', '#eaa7ba'];
    var clusters = [];
    LM.forEach(function (l, k) {
      for (var i = 0; i < 9; i++) {
        var a = fr() * 6.283, r = 4 + fr() * 20;
        clusters.push({ x: l.x + Math.sin(a) * r, z: l.z + Math.cos(a) * r, r: 2.6 + fr() * 3, p: i % pals.length });
      }
    });
    for (var z = zStart - 30; z > zEnd + 40; z -= 16 + fr() * 12) clusters.push({ x: PX(z) + (fr() < 0.5 ? -1 : 1) * (3 + fr() * 14), z: z, r: 2.6 + fr() * 3, p: Math.floor(fr() * pals.length) });
    var cap = Math.min(7000, 2000 + 1100 * Z), per = Math.max(40, Math.min(170, Math.floor(cap / clusters.length)));
    var pts = [];
    clusters.forEach(function (c) {
      var n = Math.floor(per * (0.6 + fr() * 0.8));
      for (var i = 0; i < n; i++) {
        var a = fr() * 6.283, r = c.r * Math.sqrt(-Math.log(1 - fr() * 0.95)) * 0.62;
        var x = c.x + Math.sin(a) * r, z2 = c.z + Math.cos(a) * r, u = x - PX(z2), bad = Math.abs(u) < 1.6;
        for (var q = 0; q < LM.length && !bad; q++) { var dx = x - LM[q].x, dz = z2 - LM[q].z; if (dx * dx + dz * dz < AVOID[LM[q].type] * AVOID[LM[q].type] + 1.5) bad = true; }
        if (!bad) pts.push([x, z2, fr() < 0.85 ? c.p : Math.floor(fr() * pals.length)]);
      }
    });
    var N = pts.length;
    var off = new Float32Array(N * 3), par = new Float32Array(N * 4), cc = new Float32Array(N * 3);
    pts.forEach(function (p, i) {
      off[i * 3] = p[0]; off[i * 3 + 1] = H(p[0], p[1]) - 0.03; off[i * 3 + 2] = p[1];
      par[i * 4] = fr() * 6.283; par[i * 4 + 1] = 0.7 + 0.6 * fr(); par[i * 4 + 2] = 0.14 + 0.08 * fr(); par[i * 4 + 3] = fr();
      var c = col(pals[p[2]]); c.multiplyScalar(0.85 + fr() * 0.3);
      cc[i * 3] = c.r; cc[i * 3 + 1] = c.g; cc[i * 3 + 2] = c.b;
    });
    // one flower: a stem (kind 0), five petals (kind 1), a centre (kind 2)
    var P = [], K = [];
    var tri = function (a, b, c, k) { P.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); K.push(k, k, k); };
    tri([-0.5, 0, 0], [0.5, 0, 0], [-0.5, 0.5, 0], 0); tri([0.5, 0, 0], [0.5, 0.5, 0], [-0.5, 0.5, 0], 0);
    tri([-0.5, 0.5, 0], [0.5, 0.5, 0], [-0.5, 1, 0], 0); tri([0.5, 0.5, 0], [0.5, 1, 0], [-0.5, 1, 0], 0);
    for (var k = 0; k < 5; k++) {
      var a0 = k / 5 * 6.283, w = 0.62;
      var pt = function (a, r, y) { return [Math.cos(a) * r, y, Math.sin(a) * r]; };
      tri([0, 0, 0], pt(a0 - w * 0.55, 0.62, 0.16), pt(a0, 1, 0.34), 1);
      tri([0, 0, 0], pt(a0, 1, 0.34), pt(a0 + w * 0.55, 0.62, 0.16), 1);
    }
    for (k = 0; k < 4; k++) { var b0 = k / 4 * 6.283, b1 = (k + 1) / 4 * 6.283; tri([0, 0.22, 0], [Math.cos(b0) * 0.28, 0.12, Math.sin(b0) * 0.28], [Math.cos(b1) * 0.28, 0.12, Math.sin(b1) * 0.28], 2); }
    var g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    g.setAttribute('aKind', new THREE.Float32BufferAttribute(K, 1));
    g.setAttribute('aOff', new THREE.InstancedBufferAttribute(off, 3));
    g.setAttribute('aPar', new THREE.InstancedBufferAttribute(par, 4));
    g.setAttribute('aCol', new THREE.InstancedBufferAttribute(cc, 3));
    g.instanceCount = N;
    var mat = new THREE.ShaderMaterial({
      uniforms: shared({ uStem: { value: col('#4a5a2b') }, uCen: { value: col('#d6a53c') } }),
      side: THREE.DoubleSide,
      vertexShader: [
        'attribute float aKind; attribute vec3 aOff; attribute vec4 aPar; attribute vec3 aCol; uniform float uTime; uniform vec2 uWind;',
        'varying float vK; varying vec3 vC; varying float vT; varying vec3 vW; varying float vFogD;',
        'void main(){',
        '  float h = aPar.y * (1.0 - smoothstep(110.0, 170.0, distance(cameraPosition, aOff)));',
        '  vec3 loc; float t;',
        '  if (aKind < 0.5) { loc = vec3(position.x * 0.035, position.y * h, 0.0); t = position.y; }',
        '  else { vec3 q = position * aPar.z * (h > 0.001 ? 1.0 : 0.0); float tc = cos(0.55), ts = sin(0.55);',
        '    q = vec3(q.x, q.y * tc - q.z * ts, q.y * ts + q.z * tc); loc = vec3(0.0, h, 0.0) + q; t = 1.0; }',
        '  float ca = cos(aPar.x), sa = sin(aPar.x);',
        '  vec3 p = vec3(ca * loc.x + sa * loc.z, loc.y, -sa * loc.x + ca * loc.z);',
        WINDGLSL,
        '  float bend = (0.3 + 0.5 * gust + 0.06 * flut) * t * t * h * 0.36;',
        '  p.xz += uWind * bend; p.y -= bend * bend * 0.5;',
        '  vec3 w = aOff + p; vW = w; vK = aKind; vC = aCol; vT = t;',
        '  vec4 mv = viewMatrix * vec4(w, 1.0); vFogD = -mv.z; gl_Position = projectionMatrix * mv;',
        '}'
      ].join('\n'),
      fragmentShader: [
        'uniform vec3 uSunDir, uSunCol, uAmbSky, uAmbGrd, uFogCol, uStem, uCen; uniform float uFogDen;',
        'varying float vK; varying vec3 vC; varying float vT; varying vec3 vW; varying float vFogD;',
        'void main(){',
        '  vec3 col = vK < 0.5 ? uStem * (0.6 + 0.5 * vT) : (vK < 1.5 ? vC : uCen);',
        '  vec3 V = normalize(vW - cameraPosition);',
        '  float dif = vK < 0.5 ? 0.35 : 0.7 + 0.3 * max(dot(vec3(0.0, 1.0, 0.0), uSunDir), 0.0);',
        '  float trans = pow(max(dot(V, uSunDir), 0.0), 3.0) * 0.5;',
        '  vec3 amb = mix(uAmbGrd, uAmbSky, 0.85);',
        '  col *= amb * 1.9 + uSunCol * (dif * 0.55 + trans * (vK < 0.5 ? 0.2 : 1.0));',
        '  ' + FOGGLSL,
        '  gl_FragColor = vec4(col, 1.0);',
        '  #include <encodings_fragment>',
        '}'
      ].join('\n')
    });
    var m = new THREE.Mesh(g, mat);
    m.frustumCulled = false;
    world.add(m);
  })();

  // ---------------------------------------------------------------- a few slow pollinators (all motion in the vertex shader)
  (function () {
    var pr = api.rnd(404), P = [], K = [];
    var tri = function (a, b, c, k) { P.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); K.push(k, k, k); };
    tri([0, 0, -0.5], [0.12, 0, 0], [0, 0, 0.5], 0); tri([0, 0, -0.5], [0, 0, 0.5], [-0.12, 0, 0], 0);
    [1, -1].forEach(function (sd) {
      tri([0, 0, -0.1], [sd * 1.0, 0, -0.55], [sd * 0.9, 0, 0.15], 1);
      tri([0, 0, 0.0], [sd * 0.9, 0, 0.15], [sd * 0.5, 0, 0.7], 1);
    });
    var N = 0, off = [], par = [], cc = [];
    var cols = ['#f1ecdc', '#f0d874', '#e9b07a', '#b9a6dc'];
    LM.forEach(function (l) {
      for (var i = 0; i < 6; i++) {
        var a = pr() * 6.283, r = 3 + pr() * 9, x = l.x + Math.sin(a) * r, z = l.z + Math.cos(a) * r;
        var bee = i % 2 === 1;
        off.push(x, H(x, z) + (bee ? 0.9 : 1.2) + pr() * 1.2, z);
        par.push(pr() * 6.283, 2 + pr() * 4, (bee ? 0.34 : 0.22) + pr() * 0.1, bee ? 1 : 0);
        var c = col(bee ? '#d9a62e' : cols[Math.floor(pr() * cols.length)]);
        cc.push(c.r, c.g, c.b); N++;
      }
    });
    var g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    g.setAttribute('aKind', new THREE.Float32BufferAttribute(K, 1));
    g.setAttribute('aOff', new THREE.InstancedBufferAttribute(new Float32Array(off), 3));
    g.setAttribute('aPar', new THREE.InstancedBufferAttribute(new Float32Array(par), 4));
    g.setAttribute('aCol', new THREE.InstancedBufferAttribute(new Float32Array(cc), 3));
    g.instanceCount = N;
    var mat = new THREE.ShaderMaterial({
      uniforms: shared(), side: THREE.DoubleSide,
      vertexShader: [
        'attribute float aKind; attribute vec3 aOff; attribute vec4 aPar; attribute vec3 aCol; uniform float uTime;',
        'varying float vK; varying vec3 vC; varying float vFogD;',
        'void main(){',
        '  float bee = aPar.w; float R = aPar.y; float a = uTime * (0.3 + 0.06 * R) + aPar.x;',
        '  vec3 c = aOff + vec3(R * sin(a), 0.35 * sin(uTime * 0.7 + aPar.x * 3.0), R * 0.7 * sin(2.0 * a));',
        '  float hd = atan(R * cos(a), R * 1.4 * cos(2.0 * a));',
        '  vec3 q = position;',
        '  if (aKind > 0.5) {',
        '    float fl = bee > 0.5 ? 0.5 + sin(uTime * 14.0 + aPar.x) * 0.2 : 0.55 + sin(uTime * 5.5 + aPar.x) * 0.7;',   // lint: small (wing flaps)
        '    float ax = abs(q.x); q.x = sign(q.x) * ax * cos(fl); q.y = ax * sin(fl);',
        '    if (bee > 0.5) { q.x *= 0.55; q.z *= 0.55; }',
        '  }',
        '  q *= aPar.z;',
        '  float ch = cos(hd), sh = sin(hd);',
        '  vec3 p = vec3(ch * q.x + sh * q.z, q.y, -sh * q.x + ch * q.z);',
        '  vK = aKind; vC = aCol;',
        '  vec4 mv = viewMatrix * vec4(c + p, 1.0); vFogD = -mv.z; gl_Position = projectionMatrix * mv;',
        '}'
      ].join('\n'),
      fragmentShader: [
        'uniform vec3 uSunDir, uSunCol, uAmbSky, uAmbGrd, uFogCol; uniform float uFogDen;',
        'varying float vK; varying vec3 vC; varying float vFogD;',
        'void main(){',
        '  vec3 col = vK < 0.5 ? vC * 0.45 : vC;',
        '  col *= uAmbSky * 1.8 + uSunCol * 0.5;',
        '  ' + FOGGLSL,
        '  gl_FragColor = vec4(col, 1.0);',
        '  #include <encodings_fragment>',
        '}'
      ].join('\n')
    });
    var m = new THREE.Mesh(g, mat);
    m.frustumCulled = false;
    world.add(m);
  })();

  // ---------------------------------------------------------------- drifting motes in the low sun (a shader; slow, tiny)
  (function () {
    var mr = api.rnd(31), N = 40 * Z + 80, pos = new Float32Array(N * 3), ph = new Float32Array(N);
    for (var i = 0; i < N; i++) {
      var l = LM[i % LM.length], a = mr() * 6.283, r = mr() * 34;
      pos[i * 3] = l.x + Math.sin(a) * r; pos[i * 3 + 1] = l.y + 0.6 + mr() * 7; pos[i * 3 + 2] = l.z + Math.cos(a) * r;
      pos[i * 3 + 1] = Math.max(pos[i * 3 + 1], H(pos[i * 3], pos[i * 3 + 2]) + 0.6);
      ph[i] = i;
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aPh', new THREE.BufferAttribute(ph, 1));
    var mat = new THREE.ShaderMaterial({
      uniforms: { uTime: U.uTime, uCol: { value: col('#ffd7a0') } },
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: [
        'attribute float aPh; uniform float uTime;',
        'void main(){',
        '  vec3 p = position + vec3(sin(uTime * 0.21 + aPh) * 1.6, sin(uTime * 0.33 + aPh * 1.7) * 0.5, cos(uTime * 0.17 + aPh * 0.6) * 1.4);',
        '  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); gl_PointSize = 1.7;',
        '}'
      ].join('\n'),
      fragmentShader: 'uniform vec3 uCol; void main(){ gl_FragColor = vec4(uCol, 0.32);\n  #include <encodings_fragment>\n}'
    });
    var motes = new THREE.Points(g, mat);
    motes.frustumCulled = false;
    world.add(motes);
  })();

  // ---------------------------------------------------------------- people: walkers on the path, sitters on benches
  var V3 = THREE.Vector3;
  var points = [];   // callout points: [name, object3D, [dx, dy, dz]]
  var walkOn = function (k, z0, z1, off, seed, shirt) {
    if (!kit) return;
    var pts = [], n = Math.max(2, Math.round(Math.abs(z1 - z0) / 4)), i;
    for (i = 0; i <= n; i++) { var z = z0 + (z1 - z0) * i / n, x = PX(z) + off; pts.push([x, H(x, z) + 0.02, z]); }
    var p = kit.build('person', { style: 'real', pose: 'walk', seed: seed, shirt: shirt });
    world.add(p);
    kit.walkPath(p, pts, 0.8);
    points.push(['meadow.walker.' + k, p, [0, 1.8, 0]]);
  };
  walkOn(0, 36, 2, 0.3, 14, '#b5523b');
  if (Z > 1) walkOn(1, LM[1].z - 16, LM[1].z - 60, -0.4, 23);
  if (Z > 3) walkOn(3, LM[3].z + 12, LM[3].z - 36, 0.4, 37);
  // a bench with someone sitting on it, in a landmark's own frame (the tree), or up on the lookout's deck
  var sitOn = function (l, k, x, y, z, yaw, seed) {
    if (!kit) return;
    var b = kit.build('bench', { style: 'real', length: 1.8 });
    var p = kit.build('person', { style: 'real', pose: 'sit', seat: 0.45, seed: seed });
    [b, p].forEach(function (o) { o.position.set(x, y, z); o.rotation.y = yaw * Math.PI / 180; l.grp.add(o); });
    points.push(['meadow.sitter.' + k, p, [0, 1.3, 0]]);
  };
  LM.forEach(function (l) {
    if (l.type === 'tree') sitOn(l, l.k, -3.4, 0, 5.4, -25, 8);
    if (l.type === 'lookout') sitOn(l, l.k, 0, 5.86, -1.28, 0, 19);
  });

  // ---------------------------------------------------------------- where each page stands
  // cam: where the camera stands, in the landmark's frame [x, z] (eye height above the ground); tgt: what it looks at
  // [x, y, z]; sub: the subject [x, y, z, r], the landmark that this page is about; panel: the trail panel that carries the
  // page's words (name = the deck's data-on, asp = the wrapper's width / height, w = width in metres, sx = where its centre
  // lands across the frame, turn = degrees away from facing the camera).
  var PG = {
    stone: [
      { cam: [-9, 12], tgt: [0, 2.6, 0], sub: [0, 2.6, 0, 3.4], panel: { name: 'panel.why', asp: 2.188, w: 2.4, sx: 0.31, sy: 0.56, turn: -6 } },
      { cam: [-13, 3], tgt: [0, 2.6, 0], sub: [0, 2.6, 0, 3.4], panel: { name: 'panel.visit', asp: 2.619, w: 2.4, sx: 0.31, sy: 0.56, turn: -6 } }
    ],
    tree: [
      { cam: [-14, 40], tgt: [0, 6.5, 0], sub: [0, 8, 0, 9], panel: { name: 'panel.day', asp: 1.699, w: 2.4, sx: 0.31, sy: 0.56, turn: -6 } },
      { cam: [-34, 14], tgt: [0, 6.5, 0], sub: [0, 8, 0, 9], panel: { name: 'panel.night', asp: 2.573, w: 2.4, sx: 0.31, sy: 0.56, turn: -6 } }
    ],
    gate: [
      { cam: [-1.5, 12], tgt: [0, 1.5, 0], sub: [0, 1.5, 0, 2.9], panel: { name: 'panel.signals', asp: 2.201, w: 2.4, sx: 0.31, sy: 0.56, turn: -6 } },
      { cam: [-7, 10], tgt: [0, 1.5, 0], sub: [0, 1.5, 0, 2.9], panel: { name: 'panel.shapes', asp: 1.532, w: 2.4, sx: 0.31, sy: 0.56, turn: -6 } }
    ],
    lookout: [
      { cam: [-8, 24], tgt: [0, 4.8, 0], sub: [0, 4.8, 0, 5.6], panel: { name: 'panel.trouble', asp: 2.573, w: 2.4, sx: 0.31, sy: 0.56, turn: -6 } }
    ],
    windmill: [
      { cam: [-12, 44], tgt: [0, 9.2, 2], sub: [0, 9.2, 2, 9.8], panel: { name: 'panel.meadow', asp: 1.809, w: 2.4, sx: 0.31, sy: 0.56, turn: -6 } }
    ]
  };
  var TANH = Math.tan(((api.cfg && api.cfg.look && api.cfg.look.fov) || 42) / 2 * Math.PI / 180), ASP = 16 / 9;
  // the camera state for a camera standing at c = [x, z] (landmark frame) at eye height, looking at t = [x, y, z]
  var standAt = function (l, p) {
    var cw = lw(l, p.cam[0], p.cam[1]), tw = lw(l, p.tgt[0], p.tgt[2]);
    var cy = H(cw[0], cw[1]) + (p.eye || 1.7), ty = l.y + p.tgt[1];
    var dx = cw[0] - tw[0], dy = cy - ty, dz = cw[1] - tw[1], d = Math.sqrt(dx * dx + dy * dy + dz * dz);
    var sw = lw(l, p.sub[0], p.sub[2]);
    return { x: tw[0], y: ty, z: tw[1], d: d, yaw: Math.atan2(dx, dz) * deg, pitch: Math.asin(dy / d) * deg, fx: p.fx || 0.74,
      subject: { x: sw[0], y: l.y + p.sub[1], z: sw[1], r: p.sub[3] }, cam: [cw[0], cy, cw[1]] };
  };
  var pageOf = function (l, slot) { var a = PG[l.type] || PG.stone; return a[slot % a.length]; };

  // ---------------------------------------------------------------- trail panels: where the deck's words stand
  // A post-mounted board beside the path. It is placed from its page's camera: in front of it, on the left of the frame,
  // facing the camera, at a distance where it fills about 56% of the width, so the text reads and the landmark is on the right.
  var used = {};
  (api.at || []).forEach(function (a) { if (a && a.surface) used[a.surface] = 1; });
  LM.forEach(function (l) {
    (PG[l.type] || []).forEach(function (p) {
      var P = p.panel;
      if (!kit || !used[P.name]) return;
      var v = standAt(l, p), C = v.cam;
      var f = new V3(v.x - C[0], v.y - C[1], v.z - C[2]).normalize();
      var rt = new V3().crossVectors(f, new V3(0, 1, 0)).normalize(), up = new V3().crossVectors(rt, f);
      var w = P.w, h = w / P.asp, wf = P.wf || Math.min(0.58, 0.6 * P.asp / ASP);
      var depth = w / (wf * 2 * TANH * ASP), cx = (P.sx - v.fx) * 2 * TANH * ASP;
      var gy = l.y, yc, cy, x, z, it;
      for (it = 0; it < 6; it++) {
        // centre at the page's chosen screen height, but on a post that stands 0.8-1.6 m clear of the ground
        cy = (0.5 - (P.sy || 0.55)) * 2 * TANH;
        yc = C[1] + depth * (f.y + cy * up.y);
        yc = Math.max(gy + 0.8 + h / 2, Math.min(gy + 1.6 + h / 2, yc));
        cy = ((yc - C[1]) / depth - f.y) / up.y;
        x = C[0] + depth * (f.x + cx * rt.x + cy * up.x); z = C[2] + depth * (f.z + cx * rt.z + cy * up.z);
        gy = H(x, z);
      }
      var g = kit.build('sign', { style: 'real', variant: 'post', surface: P.name, w: w, h: h, base: yc - h / 2 - gy, bg: '#d9cba6', materials: WM });
      g.position.set(x, gy, z);
      g.rotation.y = Math.atan2(-f.x, -f.z) + (P.turn || 0) * Math.PI / 180;   // square to the view, so it keeps its size off-axis
      world.add(g);
      P.at = [x, gy, z];
    });
  });

  // ---------------------------------------------------------------- specimens for the callouts: flowers with visitors, flower shapes
  // Pages that describe things (the visitors; the shapes of flowers) pin their words to these through api.point.
  // They are big on purpose (a flower head 0.4 m across, a bee 0.3 m): the camera comes close and the pins must read.
  var specimen = function (l, lx, lz, build) {
    var w = lw(l, lx, lz), gy = H(w[0], w[1]) - l.y, B = new Builder(), grp = new THREE.Group();
    B.gain = 1.55;   // heads face away from the sun: lift them so the colours read
    build(B, grp);
    grp.add(new THREE.Mesh(B.geometry(), LAMB));
    grp.position.set(lx, gy, lz); l.grp.add(grp);
    return grp;
  };
  var marker = function (parent, name, x, y, z) { var o = new THREE.Object3D(); o.name = name; o.position.set(x, y, z); parent.add(o); points.push([name, o, [0, 0, 0], 0.3]); return o; };
  var TILT = 1.0;   // flower heads lean towards the path, so they face the camera
  var dishHead = function (B, h, petal, centre) {
    var prev = B.base; B.base = prev.clone().multiply(M(0, h, 0, TILT, 0, 0));
    for (var k = 0; k < 12; k++) { var a = k / 12 * 6.283; bx(B, Math.cos(a) * 0.17, 0, Math.sin(a) * 0.17, 0.2, 0.02, 0.075, petal, { vary: 0.06 }, 0, -a, 0); }
    B.add(new THREE.CylinderGeometry(0.1, 0.11, 0.05, 12), M(0, 0.02, 0), centre || '#d6a53c', { smooth: true, vary: 0.05 });
    B.base = prev;
  };
  var stem = function (B, h) { limb(B, [0, 0, 0], [0, h, 0], 0.035, 0.025, '#4a5a2b', { vary: 0.08 }, 6); };
  // visitors resting on the head of a dish flower; parts are in the head's frame (+y out of the face)
  var INSECT = {
    bee: function (B) {
      B.add(new THREE.SphereGeometry(1, 10, 8), M(0, 0.1, 0, 0, 0, 0, 0.11, 0.1, 0.17), '#d9a62e', { smooth: true, vary: 0.03 });
      [-0.05, 0.05].forEach(function (z) { B.add(new THREE.SphereGeometry(1, 10, 8), M(0, 0.1, z, 0, 0, 0, 0.115, 0.105, 0.03), '#2a2118', { smooth: true, vary: 0 }); });
      B.add(new THREE.SphereGeometry(1, 8, 6), M(0, 0.12, 0.19, 0, 0, 0, 0.075, 0.07, 0.07), '#2a2118', { smooth: true, vary: 0 });
      [-1, 1].forEach(function (s) { bx(B, s * 0.15, 0.2, -0.02, 0.22, 0.008, 0.11, '#e4ecee', { vary: 0.02 }, 0, 0, s * 0.35); });
    },
    hoverfly: function (B) {
      B.add(new THREE.SphereGeometry(1, 10, 8), M(0, 0.09, 0, 0, 0, 0, 0.07, 0.065, 0.2), '#d3a92b', { smooth: true, vary: 0.03 });
      [-0.07, 0.04].forEach(function (z) { B.add(new THREE.SphereGeometry(1, 8, 6), M(0, 0.09, z, 0, 0, 0, 0.073, 0.068, 0.025), '#2a2118', { smooth: true, vary: 0 }); });
      B.add(new THREE.SphereGeometry(1, 8, 6), M(0, 0.11, 0.2, 0, 0, 0, 0.08, 0.075, 0.075), '#5a4a2a', { smooth: true, vary: 0 });
      [-1, 1].forEach(function (s) { bx(B, s * 0.17, 0.17, 0.0, 0.27, 0.008, 0.09, '#e4ecee', { vary: 0.02 }, 0, 0, s * 0.3); });
    },
    butterfly: function (B) {
      bx(B, 0, 0.04, 0, 0.035, 0.04, 0.3, '#2a2118', { vary: 0 });
      [-1, 1].forEach(function (s) {
        bx(B, s * 0.18, 0.05, -0.07, 0.34, 0.008, 0.26, '#e8964e', { vary: 0.06, hex2: '#b5472f', mix: 0.4 }, 0, 0, s * 0.18);
        bx(B, s * 0.15, 0.05, 0.12, 0.26, 0.008, 0.2, '#f0b56a', { vary: 0.06 }, 0, 0, s * 0.18);
      });
    },
    beetle: function (B) {
      B.add(new THREE.SphereGeometry(1, 10, 8), M(0, 0.07, 0, 0, 0, 0, 0.14, 0.09, 0.2), '#2f5a46', { smooth: true, vary: 0.04 });
      B.add(new THREE.SphereGeometry(1, 8, 6), M(0, 0.07, 0.2, 0, 0, 0, 0.08, 0.06, 0.06), '#1f2a24', { smooth: true, vary: 0 });
      bx(B, 0, 0.16, 0, 0.012, 0.012, 0.3, '#1f2a24', { vary: 0 });
    }
  };
  var VISITORS = [['bee', '#f4f0e6', 0.0], ['hoverfly', '#f0d874', 0.0], ['butterfly', '#eaa7ba', 0.0], ['beetle', '#c9b4e6', 0.0]];
  LM.forEach(function (l) {
    if (l.type === 'tree') VISITORS.forEach(function (v, i) {
      var h = 1.15 + 0.1 * (i % 2);
      var g = specimen(l, -9.2 + i * 1.5, 10 + (i % 2) * 0.7, function (B) { stem(B, h); dishHead(B, h, v[1]); });
      var ib = new Builder(), ig = new THREE.Group();
      ib.gain = 1.5; INSECT[v[0]](ib); ig.add(new THREE.Mesh(ib.geometry(), LAMB));
      ig.position.set(0, h + 0.07 * Math.cos(TILT), 0.07 * Math.sin(TILT)); ig.rotation.x = TILT; ig.rotation.y = i * 0.6 - 0.6;
      g.add(ig); marker(ig, 'meadow.' + v[0], 0, 0.12, 0);
    });
    if (l.type === 'gate') {
      var h = 1.2;
      var g1 = specimen(l, 2.8, 6, function (B) { stem(B, h); dishHead(B, h, '#f4f0e6'); });
      marker(g1, 'meadow.flower.dish', 0, h, 0.05);
      var g2 = specimen(l, 5.2, 6.2, function (B) {
        stem(B, 1.0);
        var prev = B.base; B.base = prev.clone().multiply(M(0, 1.0, 0, 0.75, 0, 0));
        B.add(new THREE.CylinderGeometry(0.17, 0.05, 0.72, 10, 1, true), M(0, 0.36, 0), '#9a82c8', { smooth: true, vary: 0.05, hex2: '#b9a6dc', mix: 0.4 });
        B.add(new THREE.CircleGeometry(0.16, 10), M(0, 0.715, 0, -Math.PI / 2, 0, 0), '#3a2a4a', { smooth: true, vary: 0 });
        B.base = prev;
      });
      marker(g2, 'meadow.flower.tube', 0, 1.35, 0.4);
      var g3 = specimen(l, 7.6, 6, function (B) {
        stem(B, 1.25);
        for (var i = 0; i < 3; i++) {
          var y = 0.8 + i * 0.22, z = 0.1;
          B.add(new THREE.SphereGeometry(1, 10, 8), M(0, y, z, 0, 0, 0, 0.17, 0.12, 0.2), '#eaa7ba', { smooth: true, vary: 0.05 });
          bx(B, 0, y - 0.02, z + 0.2, 0.2, 0.035, 0.06, '#c4627f', { vary: 0.05 });
          bx(B, 0, y - 0.005, z + 0.215, 0.14, 0.012, 0.02, '#3a2a30', { vary: 0 });
        }
      });
      marker(g3, 'meadow.flower.door', 0, 1.0, 0.3);
    }
  });

  // callout points, when the engine has them: a flower patch beside each landmark, the landmark itself, the walkers and sitters
  LM.forEach(function (l) {
    var mk = new THREE.Object3D(); mk.name = 'meadow.' + l.type; mk.position.set(0, l.ty, 0); l.grp.add(mk);
    points.push(['meadow.' + l.type, mk, [0, 0, 0]]);
    var pt = new THREE.Object3D(); pt.name = 'meadow.patch.' + l.k; pt.position.set(-5.5, 0.5, 5); l.grp.add(pt);
    points.push(['meadow.patch.' + l.k, pt, [0, 0, 0]]);
  });
  if (api.point) points.forEach(function (q) { api.point(q[0], q[1], { at: q[2], r: q[3] || 0.6 }); });

  // the wall lamps breathe, slowly and together
  if (motion) lampHalos.forEach(function (m) { motion.pulse(m, { amp: 0.1, period: 6 }); });

  // ---------------------------------------------------------------- camera
  var first = LM[0], last = LM[LM.length - 1];
  var view = function (at) {
    if (!at || at.kind === 'cover') {
      var cz = first.z - 30, cy = H(PX(cz), cz) + 3;
      return { x: PX(cz) + 4, y: cy, z: cz, d: 96, yaw: Math.atan(dPX(cz)) * deg - 4, pitch: 8, fx: 0.76,
        subject: { x: first.x, y: first.y + 3, z: first.z, r: 14 } };
    }
    if (at.kind === 'end') {
      var ez = last.z + 36;
      return { x: PX(ez) + 6, y: H(PX(ez), ez) + 4, z: ez, d: 105 + 12 * Z, yaw: Math.atan(dPX(ez)) * deg + 150, pitch: 12, fx: 0.74,
        subject: { x: PX(ez + 40), y: H(PX(ez + 40), ez + 40) + 6, z: ez + 40, r: 26 } };
    }
    if (at.zone < 0 || at.zone >= LM.length) {
      var dz = first.z + 40;
      return { x: PX(dz), y: H(PX(dz), dz) + 1.4, z: dz, d: 40, yaw: Math.atan(dPX(dz)) * deg, pitch: 7, fx: 0.72,
        subject: { x: PX(dz - 30), y: H(PX(dz - 30), dz - 30) + 1, z: dz - 30, r: 8 } };
    }
    if (at.points && at.points.length) {   // a page of callouts: the engine frames the pins; the scene gives the angle
      var cl = LM[at.zone];
      return { yaw: cl.ry * deg - (cl.type === 'gate' ? 14 : 6), pitch: 5 };
    }
    var l = LM[at.zone], v = standAt(l, pageOf(l, at.slot || 0));
    delete v.cam;
    if (at.surface) v.surface = at.surface;
    return v;
  };

  return {
    view: view,
    tick: function (dt, t) {
      U.uTime.value = t;   // the shader clock; everything else moves through api.motion
      return false;
    }
  };
};
