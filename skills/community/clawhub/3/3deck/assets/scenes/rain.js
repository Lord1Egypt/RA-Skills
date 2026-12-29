/* 3deck scene: rain.
 *
 * A street at dusk under low cloud, in heavy rain. Each zone is a lit place on the right-hand pavement, one every
 * 48 units down the street: a shop with a lit window above it, a bus shelter, a street lamp at a crossing, a cafe
 * awning (then the four repeat). Zone 0 is nearest the start of the street; later zones lie further down it.
 * The camera stands in the road and looks across at the landmark, which sits at fx ~0.72.
 *
 * Marks (zone `mark` in the config): shop (lit window above a shop), shelter (bus shelter), crossing (street lamp at a
 * crossing), cafe (cafe awning), pond (park corner with a pond and a boardwalk). Empty or unknown falls back to the
 * cycle shop, shelter, crossing, cafe.
 *
 * Fixtures and furniture come from the kit (api.kit, real style): street, wall and path lamps, shop and flat windows, lit
 * signs, the shelter's bench and notice frame, the pond's trees, a wall screen, and people with umbrellas. Ambient motion
 * goes through api.motion (tree sway, slow reflection pulse) and kit.walkPath. Surfaces for the deck's data-on:
 * rain.billboard (screen on the facade above the shelter), rain.display (small screen in the shelter), rain.notice (poster
 * in the shelter), rain.pondinfo (information sign by the pond).
 *
 * Points for data-at: greenroof, downpipe, barrel (shop); hardroad, permeable, kerbcut, swale, overflow (crossing);
 * gutter, inlet, grate, manhole, outfall, puddle (cafe).
 * Cues for data-cue: route 0..4 (the water's route lights up stop by stop: roof and road, inlet, pipes, outfall; at the
 * cafe), storm -1..1 (drizzle .. as built .. downpour).
 *
 * The wet road and the puddles mirror the street: the scene is drawn once more from below the ground into a half-size
 * target, and the ground reads it back, smeared where it is rough (mirror, below). Low-power GPUs: api.mirror = false.
 *
 * Rain is one LineSegments object moved in a vertex shader and wrapped around the camera. Ripples are one
 * mesh of ring quads. Everything else is merged by material. No textures or models are loaded.
 */
window.D3SCENE = function (THREE, api) {
  var S = api.scene, R = api.renderer;
  var Z = Math.max(1, api.zones.length);
  var PITCH = 48, ROAD = 7, WALK = 12.5;
  var rnd = api.rnd(20261208);
  var kit = api.kit, MOT = api.motion;
  kit.style = 'real';
  var DEGR = Math.PI / 180;
  var Z0 = function (i) { return -i * PITCH; };
  var col = function (h) { return new THREE.Color(h).convertSRGBToLinear(); };
  var aniso = R.capabilities.getMaxAnisotropy ? Math.min(8, R.capabilities.getMaxAnisotropy()) : 1;

  // ---------- atmosphere ----------
  var FOG = '#37424d';
  S.background = col(FOG);
  S.fog = new THREE.FogExp2(col(FOG), 0.0155);
  var hemi = new THREE.HemisphereLight(col('#9db2cc'), col('#232b33'), 1.75);
  S.add(hemi);
  
  // ---------- canvas helpers ----------
  var canvas = function (w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
  var tex = function (c, repeat, srgb) {
    var t = new THREE.CanvasTexture(c);
    if (srgb !== false) t.encoding = THREE.sRGBEncoding;
    if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = aniso;
    return t;
  };

  // ---------- merged static geometry ----------
  var batches = {};
  var addGeo = function (mat, geo, order) {
    var b = batches[mat.uuid] || (batches[mat.uuid] = { mat: mat, p: [], n: [], u: [], order: order || 0 });
    var g = geo.index ? geo.toNonIndexed() : geo;
    var p = g.attributes.position.array, n = g.attributes.normal.array, u = g.attributes.uv.array;
    for (var i = 0; i < p.length; i++) { b.p.push(p[i]); b.n.push(n[i]); }
    for (var j = 0; j < u.length; j++) b.u.push(u[j]);
    geo.dispose();
  };
  var box = function (mat, w, h, d, x, yb, z, ry) {
    var g = new THREE.BoxGeometry(w, h, d);
    if (ry) g.rotateY(ry);
    g.translate(x, yb + h / 2, z);
    addGeo(mat, g);
  };
  var cyl = function (mat, r, h, x, yb, z, seg, r2) {
    var g = new THREE.CylinderGeometry(r2 == null ? r : r2, r, h, seg || 8, 1);
    g.translate(x, yb + h / 2, z);
    addGeo(mat, g);
  };
  var ball = function (mat, r, x, y, z) {
    var g = new THREE.SphereGeometry(r, 7, 5); g.translate(x, y, z); addGeo(mat, g);
  };
  // quad a-b along u, a-d along v
  var quad = function (mat, a, b, d, um, vm, order) {
    var c = [b[0] + d[0] - a[0], b[1] + d[1] - a[1], b[2] + d[2] - a[2]];
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([].concat(a, b, c, a, c, d), 3));
    var e1 = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]), e2 = new THREE.Vector3(d[0] - a[0], d[1] - a[1], d[2] - a[2]);
    var nn = e1.cross(e2).normalize(), nr = [];
    for (var i = 0; i < 6; i++) nr.push(nn.x, nn.y, nn.z);
    g.setAttribute('normal', new THREE.Float32BufferAttribute(nr, 3));
    um = um || 1; vm = vm || 1;
    g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, um, 0, um, vm, 0, 0, um, vm, 0, vm], 2));
    addGeo(mat, g, order);
  };
  var flush = function () {
    Object.keys(batches).forEach(function (k) {
      var b = batches[k], g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(b.p, 3));
      g.setAttribute('normal', new THREE.Float32BufferAttribute(b.n, 3));
      g.setAttribute('uv', new THREE.Float32BufferAttribute(b.u, 2));
      var m = new THREE.Mesh(g, b.mat);
      m.renderOrder = b.order;
      m.frustumCulled = false;
      S.add(m);
    });
  };

  // ---------- materials ----------
  var lamC = {};
  var lam = function (h, side) {
    var k = h + (side || '');
    return lamC[k] || (lamC[k] = new THREE.MeshLambertMaterial({ color: col(h), side: side ? THREE.DoubleSide : THREE.FrontSide }));
  };
  var emC = {};
  var emi = function (h, op) {
    var k = h + '|' + op;
    return emC[k] || (emC[k] = new THREE.MeshBasicMaterial({ color: col(h), toneMapped: false, transparent: op != null, opacity: op == null ? 1 : op, depthWrite: op == null, side: THREE.DoubleSide }));
  };
  var emMap = function (t, c) { return new THREE.MeshBasicMaterial({ map: t, color: col(c || '#ffffff'), toneMapped: false, side: THREE.DoubleSide }); };
  var glass = new THREE.MeshBasicMaterial({ color: col('#9bb4c8'), transparent: true, opacity: 0.07, depthWrite: false, side: THREE.DoubleSide });

  var DARK = lam('#14181c'), DARK2 = lam('#1d2329'), METAL = lam('#2a3037'), PALE = lam('#4a525a');

  // ---------- facades with windows ----------
  // One tile is 8 x 8 windows (32 x 28.8 units), so the pattern does not repeat within a building. A lit room is brighter
  // near its ceiling, has curtains, blinds, a plant or somebody in it; a dark pane holds a little of the sky.
  var facadeTex = function (seed, litP, wall, brick) {
    var r = api.rnd(seed), N = 1024;
    var c = canvas(N, N), g = c.getContext('2d'), e = canvas(N, N), h = e.getContext('2d'), i;
    g.fillStyle = wall; g.fillRect(0, 0, N, N);
    h.fillStyle = '#000'; h.fillRect(0, 0, N, N);
    if (brick) for (var by = 0; by < N; by += 8) for (var bx = (by / 8 % 2) * 10 - 10; bx < N; bx += 20) { g.fillStyle = 'rgba(' + (r() < 0.5 ? '255,235,220,' : '0,0,0,') + (0.02 + r() * 0.07) + ')'; g.fillRect(bx, by, 19, 7); }
    else for (i = 0; i < 1600; i++) { g.fillStyle = 'rgba(' + (r() < 0.5 ? '255,255,255,' : '0,0,0,') + (r() * 0.04) + ')'; g.fillRect(r() * N, r() * N, 6 + r() * 50, 2 + r() * 8); }
    for (i = 0; i < 60; i++) {   // rain streaks down the wall
      var sx = r() * N, sy = r() * N, sl = 60 + r() * 220, sg = g.createLinearGradient(0, sy, 0, sy + sl);
      sg.addColorStop(0, 'rgba(0,0,0,.22)'); sg.addColorStop(1, 'rgba(0,0,0,0)');  // lint: opaque
      g.fillStyle = sg; g.fillRect(sx, sy, 3 + r() * 12, sl);
    }
    for (var row = 0; row < 8; row++) {
      g.fillStyle = 'rgba(190,210,230,.10)'; g.fillRect(0, row * 128 + 118, N, 3);   // a string course at each floor
      g.fillStyle = 'rgba(0,0,0,.35)'; g.fillRect(0, row * 128 + 121, N, 3);
      for (var cl = 0; cl < 8; cl++) {
        var x = cl * 128 + 30, y = row * 128 + 20, w = 68, hh = 84;
        g.fillStyle = 'rgba(0,0,0,.45)'; g.fillRect(x - 6, y - 8, w + 12, hh + 10);          // the recess
        g.fillStyle = 'rgba(175,195,215,.20)'; g.fillRect(x - 6, y + hh + 2, w + 12, 6);     // the sill, wet
        var gl = g.createLinearGradient(x, y, x + w * 0.6, y + hh); gl.addColorStop(0, '#26323e'); gl.addColorStop(0.5, '#131b23'); gl.addColorStop(1, '#0b1015');
        g.fillStyle = gl; g.fillRect(x, y, w, hh);
        if (r() < litP) {
          var k = r(), tone = k < 0.7 ? [196, 128, 62] : k < 0.88 ? [178, 142, 96] : [84, 118, 146], lv = 0.55 + r() * 0.45;
          var tc = function (m) { return 'rgb(' + tone.map(function (t) { return Math.min(255, t * lv * m) | 0; }).join(',') + ')'; };
          [g, h].forEach(function (q) {
            var lg = q.createLinearGradient(0, y, 0, y + hh); lg.addColorStop(0, tc(1.12)); lg.addColorStop(0.45, tc(0.82)); lg.addColorStop(1, tc(0.42));
            q.fillStyle = lg; q.fillRect(x, y, w, hh);
          });
          var deco = r(), d1 = r(), d2 = r();
          [g, h].forEach(function (q) {
            if (deco < 0.4) { q.fillStyle = 'rgba(40,18,8,.55)'; q.fillRect(x, y, 9 + d1 * 14, hh); q.fillRect(x + w - 9 - d2 * 14, y, 9 + d2 * 14, hh); }
            else if (deco < 0.6) { q.fillStyle = 'rgba(20,12,8,.55)'; for (var bl = 0; bl < hh * (0.3 + d1 * 0.5); bl += 6) q.fillRect(x, y + bl, w, 3); }
            else if (deco < 0.72) { q.fillStyle = 'rgba(12,8,6,.8)'; q.beginPath(); q.arc(x + 20 + d1 * 26, y + 42, 8, 0, 7); q.fill(); q.fillRect(x + 9 + d1 * 26, y + 51, 22, hh - 51); }
            else if (deco < 0.84) { q.fillStyle = 'rgba(12,16,8,.75)'; for (var lf = 0; lf < 6; lf++) { q.beginPath(); q.ellipse(x + 16 + lf * 4 + d1 * 14, y + hh - 22 - (lf % 3) * 7, 5, 13, lf - 2.5, 0, 7); q.fill(); } }
          });
        }
        [g, h].forEach(function (q) { q.fillStyle = q === h ? '#000' : '#0d1216'; q.fillRect(x + w / 2 - 2, y, 4, hh); q.fillRect(x, y + hh * 0.36, w, 3); });
        g.strokeStyle = '#3a444d'; g.lineWidth = 3; g.strokeRect(x, y, w, hh);
      }
    }
    return [tex(c, true), tex(e, true)];
  };
  // the last number picks which windows are lit; 122 keeps the wall behind the kerb page's title dark
  var FAC = [[0.16, '#39434e', false, 100], [0.22, '#46393a', true, 101], [0.13, '#33403f', false, 122]].map(function (f) {
    var t = facadeTex(f[3], f[0], f[1], f[2]);
    return new THREE.MeshLambertMaterial({ map: t[0], color: col('#ffffff'), emissive: col('#ffffff'), emissiveMap: t[1], emissiveIntensity: 0.8 });
  });
  // roofing felt: seams, patches, and rainwater standing in the low spots
  var ROOF = new THREE.MeshLambertMaterial({ color: col('#ffffff'), map: (function () {
    var r = api.rnd(330), c = canvas(512, 512), g = c.getContext('2d'), i;
    g.fillStyle = '#37414a'; g.fillRect(0, 0, 512, 512);
    for (i = 0; i < 2600; i++) { g.fillStyle = 'rgba(' + (r() < 0.5 ? '255,255,255,' : '0,0,0,') + r() * 0.06 + ')'; g.fillRect(r() * 512, r() * 512, 2 + r() * 7, 2 + r() * 5); }
    for (i = 0; i < 9; i++) { g.fillStyle = 'rgba(0,0,0,.20)'; g.fillRect(r() * 440, r() * 440, 30 + r() * 80, 24 + r() * 60); }
    for (i = 0; i < 512; i += 51) { g.fillStyle = 'rgba(0,0,0,.35)'; g.fillRect(i, 0, 2, 512); g.fillStyle = 'rgba(200,215,230,.10)'; g.fillRect(i + 2, 0, 1, 512); }
    for (i = 0; i < 7; i++) {
      var x = 60 + r() * 390, y = 60 + r() * 390, a = r() * 3;
      for (var k = 0; k < 4; k++) { g.fillStyle = '#5d6b78'; g.beginPath(); g.ellipse(x + (r() - 0.5) * 50, y + (r() - 0.5) * 30, 16 + r() * 26, 9 + r() * 14, a, 0, 7); g.fill(); }
    }
    return tex(c, false);
  })() }), CAP = lam('#525d67'), PLANT = lam('#465059');
  var fbox = function (mat, w, h, d, x, yb, z, bare) {
    var g = new THREE.BoxGeometry(w, h, d), uv = g.attributes.uv;
    var dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
    var ou = Math.floor(rnd() * 8) / 8, ov = Math.floor(rnd() * 8) / 8;   // whole windows, whole floors
    for (var f = 0; f < 6; f++) for (var v = 0; v < 4; v++) {
      var i = f * 4 + v;
      uv.setXY(i, uv.getX(i) * dims[f][0] / 32 + ou, uv.getY(i) * dims[f][1] / 28.8 + ov);
    }
    g.translate(x, yb + h / 2, z);
    addGeo(mat, g);
    roof(w, d, x, yb + h, z, bare);
  };
  // a roof: a flat deck over the facade box, a parapet with a pale wet cap, and the things that stand on roofs
  var roofRnd = api.rnd(515);
  var roof = function (w, d, x, y, z, bare) {   // bare: the block lays out its own roof
    var q = roofRnd, i, n;
    box(ROOF, w - 0.3, 0.06, d - 0.3, x, y, z);
    [[w, 0.35, 0, d / 2 - 0.175], [w, 0.35, 0, -d / 2 + 0.175], [0.35, d - 0.7, w / 2 - 0.175, 0], [0.35, d - 0.7, -w / 2 + 0.175, 0]].forEach(function (b) {
      box(PLANT, b[0], 0.62, b[1], x + b[2], y, z + b[3]); box(CAP, b[0] + 0.12, 0.1, b[1] + 0.12, x + b[2], y + 0.62, z + b[3]);
    });
    if (bare) return;
    var X = function (k) { return x + (q() - 0.5) * (w - k); }, Zr = function (k) { return z + (q() - 0.5) * Math.max(0.1, d - k); };
    for (i = 0, n = 1 + (q() * 3 | 0); i < n * Math.max(1, d / 12); i++) { var ax = X(5), az = Zr(4); box(CAP, 1.5, 0.9, 1.1, ax, y + 0.25, az); cyl(DARK, 0.38, 0.06, ax, y + 1.15, az, 12); }   // cooling units
    if (q() < 0.55) { var hx = X(7), hz = Zr(6); box(PLANT, 2.8, 2.3, 2.6, hx, y, hz); box(CAP, 3.1, 0.14, 2.9, hx, y + 2.3, hz); }          // the stair head
    if (q() < 0.4 && d > 10 && x > 0) {                                                                                                           // a water tank on legs; right side only: on the left they stand behind the titles
      var tx = X(6), tz = Zr(6); [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(function (l) { cyl(METAL, 0.09, 1.8, tx + l[0] * 0.8, y, tz + l[1] * 0.8, 5); });
      cyl(lam('#5a4a3c'), 1.35, 2.4, tx, y + 1.8, tz, 14); cyl(lam('#3c444b'), 1.5, 0.9, tx, y + 4.2, tz, 14, 0.05);
    }
    for (i = 0, n = 2 + (q() * 3 | 0); i < n; i++) cyl(CAP, 0.14, 0.7 + q() * 0.6, X(3), y, Zr(3), 7);
    if (q() < 0.5 && x > 0) { var mx = X(4), mz = Zr(4); cyl(METAL, 0.04, 3.4, mx, y, mz, 4); box(METAL, 1.3, 0.04, 0.04, mx, y + 3.0, mz); box(METAL, 0.9, 0.04, 0.04, mx, y + 2.6, mz); }
  };

  // ---------- the mirror: the street seen from below the ground, for the wet road and the puddles ----------
  var MIR = null, noMirror = [];
  if (api.mirror !== false && R.capabilities.isWebGL2) MIR = {
    rt: new THREE.WebGLRenderTarget(640, 360, { type: THREE.HalfFloatType }), cam: new THREE.PerspectiveCamera(), mat: { value: new THREE.Matrix4() }, k: { value: 1.55 }
  };
  var mirrorPass = (function () {
    var F = new THREE.Matrix4().makeScale(1, -1, 1), plane = new THREE.Plane(), clip = new THREE.Vector4(), q = new THREE.Vector4(), sz = new THREE.Vector2();
    var eye = new THREE.Vector3(), fwd = new THREE.Vector3(), up = new THREE.Vector3(), LV = 0.075;   // just above the painted lines
    return function () {
      if (!MIR) return;
      var c = api.camera, v = MIR.cam; c.updateMatrixWorld();
      R.getDrawingBufferSize(sz); var w = Math.max(2, Math.min(960, sz.x >> 1)), h = Math.max(2, Math.round(w * sz.y / sz.x));
      if (MIR.rt.width !== w || MIR.rt.height !== h) MIR.rt.setSize(w, h);
      eye.setFromMatrixPosition(c.matrixWorld); fwd.set(0, 0, -1).transformDirection(c.matrixWorld);
      v.position.set(eye.x, -eye.y, eye.z); v.up.copy(up.set(0, 1, 0).transformDirection(c.matrixWorld)); v.up.y *= -1;
      v.lookAt(eye.x + fwd.x, -(eye.y + fwd.y), eye.z + fwd.z);
      v.updateMatrixWorld(); v.projectionMatrix.copy(c.projectionMatrix);
      // a camera looking up from below sees the picture flipped left to right against the real one: the matrix that reads the
      // target back is its own projection, so the lookup stays right
      MIR.mat.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(v.projectionMatrix).multiply(v.matrixWorldInverse);
      // cut everything at or under the ground with the near plane
      plane.set(new THREE.Vector3(0, 1, 0), -LV).applyMatrix4(v.matrixWorldInverse);
      clip.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant);
      var e = v.projectionMatrix.elements;
      q.set((Math.sign(clip.x) + e[8]) / e[0], (Math.sign(clip.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]);
      clip.multiplyScalar(2 / clip.dot(q));
      e[2] = clip.x; e[6] = clip.y; e[10] = clip.z + 1; e[14] = clip.w;
      v.projectionMatrixInverse.copy(v.projectionMatrix).invert();
      var was = noMirror.map(function (o) { var x = o.visible; o.visible = false; return x; }), rt = R.getRenderTarget(), au = R.shadowMap.autoUpdate;
      R.shadowMap.autoUpdate = false; R.setRenderTarget(MIR.rt); R.clear(); R.render(S, v); R.setRenderTarget(rt); R.shadowMap.autoUpdate = au;
      noMirror.forEach(function (o, i) { o.visible = was[i]; });
    };
  })();
  // reads the mirror at a ground point: rough ground smears the light toward the viewer, as wet asphalt does
  var MIRGL = [
    'uniform sampler2D uMir; uniform mat4 uMirM; uniform float uMirK;',
    'float mh(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }',
    'float mn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(mh(i),mh(i+vec2(1,0)),f.x), mix(mh(i+vec2(0,1)),mh(i+vec2(1,1)),f.x), f.y); }',
    'vec3 mirrorAt(vec3 w, float rough){',
    '  vec4 q = uMirM * vec4(w, 1.0); vec2 uv = q.xy / q.w; float d = distance(w, cameraPosition);',
    '  vec2 j = (vec2(mn(w.xz*3.1), mn(w.zx*3.7+9.0)) - 0.5) * (0.010 + 0.03*rough);',
    '  vec3 c = vec3(0.0); float ws = 0.0, len = 0.004 + 0.13*rough;',
    '  for (int i = 0; i < 9; i++){ float t = (float(i) - 4.0) / 4.0, k = 1.0 - 0.75*abs(t);',
    '    vec2 o = vec2((mh(floor(w.xz*22.0) + float(i)) - 0.5)*0.022*rough, t*len);',
    '    vec3 s = texture2D(uMir, clamp(uv + j + o, 0.002, 0.998)).rgb; c += min(s, vec3(1.4)) * k; ws += k; }',
    '  return c / ws; }',
    'float fres(vec3 w){ float f = 1.0 - clamp(normalize(cameraPosition - w).y, 0.0, 1.0); return 0.10 + 0.90*f*f*f*f; }', ''
  ].join('\n');
  var mirU = function (u) { if (MIR) { u.uMir = { value: MIR.rt.texture }; u.uMirM = MIR.mat; u.uMirK = MIR.k; } return u; };

  // ---------- ground ----------
  (function () {
    var r = api.rnd(7);
    var c = canvas(512, 512), g = c.getContext('2d'), m = canvas(256, 256), h = m.getContext('2d');
    var X = function (x) { return (x + 32) / 64 * 512; };
    g.fillStyle = '#2a3036'; g.fillRect(0, 0, 512, 512);
    g.fillStyle = '#454b52'; g.fillRect(0, 0, X(-ROAD), 512); g.fillRect(X(ROAD), 0, 512, 512);
    for (var i = 0; i < 9000; i++) { var a = r() * 0.07; g.fillStyle = 'rgba(' + (r() < 0.5 ? '255,255,255,' : '0,0,0,') + a + ')'; g.fillRect(r() * 512, r() * 512, 1 + r() * 3, 1 + r() * 2); }
    g.strokeStyle = 'rgba(0,0,0,.35)'; g.lineWidth = 1;
    for (var k = 0; k < 512; k += 12) {
      g.beginPath(); g.moveTo(0, k); g.lineTo(X(-ROAD), k); g.moveTo(X(ROAD), k); g.lineTo(512, k); g.stroke();
    }
    for (var k2 = 0; k2 < 512; k2 += 12) {
      g.beginPath(); g.moveTo(k2, 0); if (k2 < X(-ROAD) || k2 > X(ROAD)) { g.lineTo(k2, 512); } g.stroke();
    }
    g.fillStyle = 'rgba(190,196,202,.5)';
    for (var d = 0; d < 512; d += 96) g.fillRect(X(0) - 1, d, 2, 48);
    g.fillStyle = 'rgba(190,196,202,.28)';
    g.fillRect(X(-ROAD + 0.9) - 1, 0, 2, 512); g.fillRect(X(ROAD - 0.9) - 1, 0, 2, 512);
    g.fillStyle = 'rgba(0,0,0,.4)'; g.fillRect(X(-ROAD) - 3, 0, 3, 512); g.fillRect(X(ROAD), 0, 3, 512);
    // roughness: rough base, glassy puddles
    h.fillStyle = 'rgb(112,112,112)'; h.fillRect(0, 0, 256, 256);
    for (var p = 0; p < 90; p++) {
      var px = 128 + (r() - 0.5) * 120, py = r() * 256, rw = 6 + r() * 26, rh = 3 + r() * 10;
      var gr = h.createRadialGradient(px, py, 0, px, py, rw);
      gr.addColorStop(0, 'rgba(90,90,90,.95)'); gr.addColorStop(1, 'rgba(90,90,90,0)');  // lint: opaque
      h.save(); h.translate(px, py); h.scale(1, rh / rw); h.translate(-px, -py); h.fillStyle = gr; h.fillRect(px - rw, py - rw, rw * 2, rw * 2); h.restore();
    }
    for (var q = 0; q < 1500; q++) { h.fillStyle = 'rgba(' + (r() < 0.5 ? '255,255,255,' : '0,0,0,') + r() * 0.08 + ')'; h.fillRect(r() * 256, r() * 256, 2, 2); }
    var len = Z * PITCH + 520;
    var map = tex(c, true), rmap = tex(m, true, false);
    map.repeat.set(1, len / 32); rmap.repeat.set(1, len / 32);
    var geo = new THREE.PlaneGeometry(64, len, 1, 1);
    geo.rotateX(-Math.PI / 2);
    var gm = new THREE.MeshStandardMaterial({ map: map, roughnessMap: rmap, roughness: 1, metalness: 0.0, color: col('#d8dee6') });
    // standing water where the noise is low: darker ground, a clean reflection; elsewhere a wet film
    if (MIR) gm.onBeforeCompile = function (sh) {
      mirU(sh.uniforms);
      sh.vertexShader = 'varying vec3 vGw;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vGw = (modelMatrix * vec4(position, 1.0)).xyz;');
      sh.fragmentShader = 'varying vec3 vGw;\n' + MIRGL + sh.fragmentShader
        .replace('#include <color_fragment>', '#include <color_fragment>\n' + [
          ' float road = 1.0 - smoothstep(6.8, 7.0, abs(vGw.x));',
          ' float pn = mn(vGw.xz*vec2(0.42,0.20)) * 0.65 + mn(vGw.xz*1.1 + 5.0) * 0.25 + mn(vGw.xz*3.7) * 0.1 + 0.10*smoothstep(4.2, 6.6, abs(vGw.x))*road;',
          ' float pool = smoothstep(0.60, 0.66, pn) * (0.35 + 0.65*road);',
          ' diffuseColor.rgb *= 1.0 - 0.45*pool;'].join('\n'))
        .replace('#include <output_fragment>', [
          ' float mr = mix(0.55, 0.05, pool) + 0.25*(1.0 - road);',
          ' outgoingLight += mirrorAt(vGw, mr) * fres(vGw) * mix(0.62, 1.15, pool) * mix(0.55, 1.0, road) * uMirK;',
          '#include <output_fragment>'].join('\n'));
    };
    var ground = new THREE.Mesh(geo, gm);
    noMirror.push(ground);
    ground.position.set(0, 0, 100 - len / 2);
    S.add(ground);
  })();
  // curbs: the right one is built after the landmarks, because some of them cut an opening into it
  var CUTS = [];   // [zFrom, zTo] with zFrom > zTo
  var curbs = function () {
    var len = Z * PITCH + 520, zTop = 100, zEnd0 = 100 - len, cuts = CUTS.slice().sort(function (a, b) { return b[0] - a[0]; });
    var seg = function (x, a, b) { if (a - b > 0.05) box(lam('#555c63'), 0.4, 0.16, a - b, x, 0, (a + b) / 2); };
    seg(-(ROAD + 0.2), zTop, zEnd0);
    var z = zTop;
    cuts.forEach(function (c) { seg(ROAD + 0.2, z, c[0]); z = c[1]; });
    seg(ROAD + 0.2, z, zEnd0);
  };

  // ---------- sky ----------
  var dome = new THREE.Mesh(new THREE.SphereGeometry(900, 24, 14), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { uT: { value: 0 }, uFlash: { value: 0 }, uFX: { value: 0 }, uHor: { value: col(FOG) }, uZen: { value: col('#1d252d') } },
    vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
    fragmentShader: [
      'varying vec3 vD; uniform float uT, uFlash, uFX; uniform vec3 uHor, uZen;',
      'float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }',
      'float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);',
      '  return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }',
      'float fbm(vec2 p){ float a=0.5, s=0.0; for(int i=0;i<4;i++){ s+=a*n(p); p=p*2.03+vec2(7.1,3.3); a*=0.5; } return s; }',
      'void main(){',
      '  float y = max(vD.y, 0.0);',
      '  vec2 uv = vD.xz/(y+0.22)*1.3 + vec2(uT*0.006, uT*0.002);',
      '  float c = fbm(uv);',
      '  vec3 col = mix(uHor, uZen, pow(y, 0.45));',
      '  col *= 0.72 + 0.6*c;',
      '  col += vec3(0.05,0.03,0.018)*pow(max(-vD.z,0.0),3.0)*(1.0-y)*(1.0-y);',
      '  float fl = uFlash*exp(-(vD.x-uFX)*(vD.x-uFX)*3.24)*(0.25+c)*smoothstep(-0.1,0.5,vD.y+0.2);',
      '  col += vec3(0.55,0.62,0.8)*fl;',
      '  gl_FragColor = vec4(pow(max(col, vec3(0.0)), vec3(1.0/2.2)), 1.0);',
      '}'
    ].join('\n')
  }));
  dome.renderOrder = -10; dome.frustumCulled = false; noMirror.push(dome);
  S.add(dome);

  // ---------- reflections on the wet road ----------
  var reflTex = (function () {
    var r = api.rnd(31), c = canvas(256, 64), g = c.getContext('2d'), id = g.createImageData(256, 64);
    var strip = []; for (var s = 0; s < 64; s++) strip.push(0.55 + 0.45 * r());
    var brk = []; for (var b = 0; b < 40; b++) brk.push(0.6 + 0.4 * r());
    for (var y = 0; y < 64; y++) for (var x = 0; x < 256; x++) {
      var u = x / 255, v = y / 63;
      var wdt = 0.28 + 0.55 * u;
      var a = Math.pow(1 - u, 1.35) * Math.exp(-Math.pow((v - 0.5) * 2 / wdt, 2)) * strip[y] * brk[(x / 6 | 0) % 40 ];
      var i = (y * 256 + x) * 4;
      id.data[i] = id.data[i + 1] = id.data[i + 2] = 255; id.data[i + 3] = Math.max(0, Math.min(255, a * 255));
    }
    g.putImageData(id, 0, 0);
    return tex(c, false, false);
  })();
  var pulseRnd = api.rnd(5);
  // bright end at +x (the light), fading toward the camera side (-x)
  var reflect = function (x, z, len, wid, color, op, y) {
    var geo = new THREE.PlaneGeometry(len, wid);
    geo.rotateX(-Math.PI / 2); geo.rotateY(Math.PI);
    var m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: reflTex, color: col(color), transparent: true, opacity: op * (MIR ? 0.4 : 1), depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    noMirror.push(m);
    m.position.set(x - len / 2, y || 0.04, z);
    m.renderOrder = 2;
    S.add(m);
    // wet-road streaks breathe slowly (api.motion clamps: period >= 3 s, amp <= 0.15)
    MOT.pulse(m.material, { amp: 0.08, period: 4.5 + pulseRnd() * 3, phase: pulseRnd() * 6.28 });
  };

  var glowAt = function (color, size, op, x, y, z) {
    var s = api.glow(col(color), size, op); s.position.set(x, y, z); S.add(s); return s;
  };

  // lights that also brighten the rain around them
  var rainLights = [];
  var lampLight = function (color, intensity, dist, x, y, z, radius) {
    var l = new THREE.PointLight(col(color), intensity, dist, 2);
    l.position.set(x, y, z); S.add(l);
    rainLights.push({ x: x, y: y, z: z, r: radius || 11, c: col(color) });
    return l;
  };

  // ---------- kit helpers ----------
  // A wall element on the pavement-side facade faces -x (toward the road): yaw -90.
  var FACE_ROAD = -90;
  var put = function (name, opts, x, y, z, yaw) {
    var g = kit.build(name, Object.assign({ position: [x, y, z], yaw: yaw || 0 }, opts));
    S.add(g);
    return g;
  };
  // the rain shader brightens drops near a fixture
  var rainLamp = function (color, x, y, z, radius) { rainLights.push({ x: x, y: y, z: z, r: radius || 11, c: col(color) }); };
  // a street lamp whose arm reaches toward the road (yaw 180) or toward +x (yaw 0); returns the lens position
  var LENS = { x: 1.9, y: 6.0 };
  var streetLampAt = function (x, z, opts, scale, toRoad) {
    scale = scale || 1;
    put('lamp', Object.assign({ variant: 'street', scale: scale }, opts), x, 0, z, toRoad === false ? 0 : 180);
    return { x: x + (toRoad === false ? 1 : -1) * LENS.x * scale, y: LENS.y * scale, z: z };
  };

  // shop and cafe display panes: the kit window's lit pane carries a goods texture (one pane per window)
  var paneMats = {};
  var paneMat = function (seed, cafe) {
    var key = seed + (cafe ? 'c' : 's');
    if (paneMats[key]) return paneMats[key];
    var r = api.rnd(seed), c = canvas(256, 192), g = c.getContext('2d'), i;
    var gr = g.createLinearGradient(0, 0, 0, 192);
    if (cafe) { gr.addColorStop(0, '#6a3f1c'); gr.addColorStop(1, '#d99a55'); } else { gr.addColorStop(0, '#7a5530'); gr.addColorStop(1, '#c98f50'); }
    g.fillStyle = gr; g.fillRect(0, 0, 256, 192);
    if (cafe) {
      for (i = 0; i < 3; i++) {
        var x = 40 + i * 88 + r() * 16, rg = g.createRadialGradient(x, 26, 0, x, 26, 52);
        rg.addColorStop(0, 'rgba(255,238,190,.95)'); rg.addColorStop(1, 'rgba(255,200,120,0)');  // lint: opaque
        g.fillStyle = rg; g.fillRect(x - 56, 0, 112, 90);
      }
      // a back shelf with bottles and cups, and the counter
      g.fillStyle = 'rgba(40,22,10,.7)'; g.fillRect(0, 126, 256, 4);
      for (i = 0; i < 12; i++) { g.fillStyle = 'rgba(34,18,8,' + (0.45 + r() * 0.3) + ')'; g.fillRect(10 + i * 20 + r() * 6, 126 - (20 + r() * 20), 7 + r() * 6, 20 + r() * 20); }
      g.fillStyle = 'rgba(40,22,10,.85)'; g.fillRect(0, 158, 256, 34);
    } else {
      g.fillStyle = 'rgba(40,24,10,.75)';
      for (var s = 0; s < 3; s++) g.fillRect(0, 62 + s * 42, 256, 4);
      for (var q = 0; q < 34; q++) {
        var cx = 6 + r() * 236, cy = 20 + (r() * 3 | 0) * 42;
        g.fillStyle = 'rgba(' + (200 + r() * 55 | 0) + ',' + (140 + r() * 70 | 0) + ',' + (60 + r() * 60 | 0) + ',.9)';
        g.fillRect(cx, cy + 12, 6 + r() * 12, 26);
      }
      g.fillStyle = 'rgba(30,18,8,.8)'; g.fillRect(0, 170, 256, 22);
    }
    return (paneMats[key] = new THREE.MeshBasicMaterial({ map: tex(c, false), color: col(cafe ? '#f0d8b8' : '#e8d2b0'), toneMapped: false }));
  };
  // dark, matte window frames for the shop fronts (the kit default is a pale frame)
  var FRAME_DK = { frame: lam('#2a2f34'), body: lam('#23282d') };
  var paneWin = function (z, w, h, y, mat, power) {
    return put('window', { w: w, h: h, lit: true, cols: 1, rows: 1, power: power, materials: { emit: mat, frame: FRAME_DK.frame, body: FRAME_DK.body } }, WALK - 0.31, y, z, FACE_ROAD);
  };
  var stripeTex = function (a, b) {
    var c = canvas(64, 16), g = c.getContext('2d');
    g.fillStyle = a; g.fillRect(0, 0, 32, 16); g.fillStyle = b; g.fillRect(32, 0, 32, 16);
    var t = tex(c, true); t.minFilter = THREE.LinearFilter; return t;
  };

  // permeable paving: pale blocks with open, grassy joints
  var paverTex = function () {
    var c = canvas(128, 128), g = c.getContext('2d'), r = api.rnd(66);
    g.fillStyle = '#2f4a38'; g.fillRect(0, 0, 128, 128);
    for (var y = 0; y < 4; y++) for (var x = 0; x < 4; x++) {
      var v = 82 + r() * 24 | 0;
      g.fillStyle = 'rgb(' + v + ',' + (v + 4) + ',' + (v + 8) + ')'; g.fillRect(x * 32 + 3, y * 32 + 3, 26, 26);
    }
    return tex(c, true);
  };

  // frontage block of one zone, plus the ground-floor plate that hides its lowest windows
  var frontage = function (z0, h, plateTo, k, bare) {
    fbox(FAC[k % 3], 16, h, 28, WALK + 8, 0, z0, bare);
    box(DARK, 0.4, plateTo, 28, WALK - 0.1, 0, z0);
  };

  // ---------- the water's route: puddles, grates, leaves, manhole, outfall (pages the deck pins its words to) ----------
  var P3 = function (x, y, z) { return new THREE.Vector3(x, y, z); };
  var point = function (name, x, y, z, r) { if (api.point) api.point(name, P3(x, y, z), { r: r }); };
  var routes = [];   // the water's route of each cafe block, as four stops of polylines (the route cue lights them)
  // a puddle or a sheet of water: an uneven edge, dark water that mirrors the street, a thin bright rim
  var waterMat = function (round) {
    return new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, fog: false, defines: MIR ? { MIRROR: 1 } : {}, uniforms: mirU({}),
      vertexShader: 'varying vec2 vUv; varying vec3 vGw; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vGw = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'varying vec2 vUv; varying vec3 vGw;\n' + MIRGL.replace('uniform sampler2D', '#ifdef MIRROR\nuniform sampler2D') + '#endif\n' + [
        'void main(){ float a = 1.0, rim = 0.0;',
        '#ifdef MIRROR',
        round ? ' vec2 p = vUv*2.0 - 1.0; float r = length(p) + (mn(vGw.xz*1.3) - 0.5)*0.34 + (mn(vGw.xz*4.0) - 0.5)*0.10; a = 1.0 - smoothstep(0.80, 0.84, r); rim = smoothstep(0.74, 0.80, r) * a;' : '',
        ' vec3 c = vec3(0.012,0.020,0.028) + mirrorAt(vGw, 0.03) * (0.25 + 0.95*fres(vGw)) + vec3(0.05,0.07,0.09)*rim;',
        '#else',
        round ? ' a = 1.0 - smoothstep(0.80, 0.84, length(vUv*2.0 - 1.0));' : '',
        ' vec3 c = vec3(0.012,0.023,0.038);',
        '#endif',
        ' if (a <= 0.0) discard; gl_FragColor = vec4(c, a*0.94);',
        '#include <encodings_fragment>', '}'].join('\n')
    });
  };
  var WET = waterMat(true), SHEET = waterMat(false);
  var puddle = function (x, z, rx, rz, ripples) {
    quad(WET, [x - rx * 1.25, 0.045, z + rz * 1.25], [x + rx * 1.25, 0.045, z + rz * 1.25], [x - rx * 1.25, 0.045, z - rz * 1.25], 1, 1);
    if (ripples) pondRipples.push([x - rx * 0.7, x + rx * 0.7, z - rz * 0.7, z + rz * 0.7]);
  };
  var BAR = lam('#4a525a'), SLOT = lam('#0b0e11');
  var grate = function (x, z, w, d) {        // w along x (across the gutter), d along z
    box(SLOT, w, 0.03, d, x, 0, z);
    for (var i = 0; i < 7; i++) box(BAR, w, 0.05, 0.05, x, 0.02, z - d / 2 + 0.08 + i * (d - 0.16) / 6);
  };
  var leavesOn = function (x, z, w, d, n, seed) {
    var r = api.rnd(seed), cs = ['#3a3020', '#2e3a22', '#463a1e', '#2a2f1c'];
    for (var i = 0; i < n; i++) {
      var g = new THREE.SphereGeometry(0.13 + r() * 0.1, 6, 4); g.scale(1, 0.18, 0.8); g.rotateY(r() * 6);
      g.translate(x + (r() - 0.5) * w, 0.08 + r() * 0.05, z + (r() - 0.5) * d);
      addGeo(lam(cs[i % cs.length]), g);
    }
  };
  var manhole = function (x, z) {
    cyl(lam('#262c32'), 0.55, 0.035, x, 0, z, 18);
    box(lam('#161a1e'), 0.9, 0.04, 0.05, x, 0.02, z); box(lam('#161a1e'), 0.05, 0.04, 0.9, x, 0.02, z);
  };

  // people: umbrellas on the pavement and the crossing, someone waiting at the shelter. Small, slow, quiet.
  var UMB = ['#2f5d6b', '#6a5f8a', '#8a4a3a', '#3f4f66', '#7a6a3f'];
  var walkers = [];
  var walker = function (seed, pts, speed) {
    var p = put('person', { pose: 'umbrella', walk: true, seed: seed, umbrella: UMB[seed % UMB.length] }, pts[0][0], pts[0][1], pts[0][2], 0);
    kit.walkPath(p, pts, speed || 0.55);
    walkers.push(p);
    return p;
  };

  // ---------- landmark 0: a lit window above a shop ----------
  var shop = function (z0, zone, k) {
    frontage(z0, 17, 4.4, k, true);
    var X = WALK - 0.32;
    // shop display windows
    [-8.9, -4.4, 0.1].forEach(function (o, i) { paneWin(z0 + o, 4.3, 3.0, 0.55, paneMat(11 + k * 3 + i, false), 4.5); });
    // door
    box(DARK2, 0.2, 3.5, 2.6, X, 0.3, z0 + 6);
    quad(emi('#8a5f35', 0.8), [X - 0.1, 0.7, z0 + 4.9], [X - 0.1, 0.7, z0 + 7.1], [X - 0.1, 3.5, z0 + 4.9], 1, 1);
    // lit sign above the awning
    put('sign', { variant: 'wall', text: zone.label, lit: true, h: 1.0, fg: '#ffd9a6', bg: '#14100c' }, WALK - 0.02, 4.55, z0 - 6.5, FACE_ROAD);
    // awning
    var aw = new THREE.MeshLambertMaterial({ map: stripeTex('#4a2b2a', '#6e695f'), side: THREE.DoubleSide, emissive: col('#ffffff'), emissiveMap: null, emissiveIntensity: 0 });
    quad(aw, [WALK - 0.1, 4.35, z0 - 11], [WALK - 0.1, 4.35, z0 + 7.5], [WALK - 2.7, 3.4, z0 - 11], 9, 1);
    quad(aw, [WALK - 2.7, 3.4, z0 - 11], [WALK - 2.7, 3.4, z0 + 7.5], [WALK - 2.7, 2.95, z0 - 11], 9, 1);
    // the lit flat window above: curtains and someone at home
    put('window', { w: 4, h: 3.2, lit: true, tone: 'warm', curtains: true, figure: true, cols: 2, rows: 2, power: 7 }, WALK - 0.02, 8.0, z0 + 2.2, FACE_ROAD);
    // downpipe and a wall lamp by the door
    cyl(METAL, 0.09, 16.6, WALK - 0.42, 0, z0 + 9.2, 6);
    box(METAL, 0.25, 0.2, 28, WALK - 0.1, 16.7, z0);
    // a green roof, and a rain barrel under the downpipe
    box(lam('#171f1a'), 0.4, 0.5, 28, WALK + 0.2, 17, z0);
    box(lam('#1c2f22'), 14, 0.35, 27, WALK + 7.5, 17, z0);
    var gr = api.rnd(83 + k), plant = [lam('#27452f'), lam('#2f5638'), lam('#385f3c')];
    for (var q = 0; q < 70; q++) ball(plant[q % 3], 0.3 + gr() * 0.3, WALK + 1.2 + gr() * 12, 17.55 + gr() * 0.15, z0 - 12 + gr() * 24);
    cyl(lam('#244a52'), 0.5, 1.1, WALK - 1.2, 0, z0 + 9.2, 14); cyl(lam('#16302f'), 0.52, 0.08, WALK - 1.2, 1.1, z0 + 9.2, 14);
    box(METAL, 0.8, 0.1, 0.1, WALK - 0.8, 1.25, z0 + 9.2);
    point('greenroof', WALK + 3, 17.6, z0 - 3, 2.2);
    point('downpipe', WALK - 0.42, 6.5, z0 + 9.2, 0.7);
    point('barrel', WALK - 1.2, 0.6, z0 + 9.2, 0.8);
    put('lamp', { variant: 'wall', scale: 1.6, power: 2, color: '#ffbf78', light: true }, WALK - 0.31, 3.6, z0 + 8.2, FACE_ROAD);   // the ground-floor plate's face is at WALK - 0.3
    rainLamp('#ffbf78', WALK - 0.6, 3.3, z0 + 8.2, 7);
    glowAt('#ffb870', 9, 0.24, WALK - 1.5, 2.2, z0 - 4);
    lampLight('#ffb36b', 1.5, 24, WALK - 3, 6.0, z0 - 1, 12);
    reflect(WALK - 2, z0 - 4, 24, 9, '#ff9e54', 0.4);
    reflect(WALK - 2, z0 + 2.2, 26, 3.2, '#ffc07a', 0.34);
  };

  // ---------- landmark 1: bus shelter ----------
  var shelter = function (z0, zone, k) {
    frontage(z0, 14, 3.2, k + 1);
    var xf = 8.0, xb = 10.4, ztop = 3.2, FX = xb - 0.12;
    box(lam('#262c33'), 3.3, 0.16, ztop * 2 + 0.6, (xf + xb) / 2 - 0.1, 3.0, z0);               // roof
    [[xf, -ztop], [xf, ztop], [xb, -ztop], [xb, ztop]].forEach(function (p) { cyl(METAL, 0.07, 3.0, p[0], 0, z0 + p[1], 6); });
    quad(emi('#7d93a6'), [xf + 0.5, 2.93, z0 - 2.6], [xf + 0.5, 2.93, z0 + 2.6], [xb - 0.4, 2.93, z0 - 2.6], 1, 1);
    quad(glass, [xb, 0.2, z0 - ztop], [xb, 0.2, z0 + ztop], [xb, 2.95, z0 - ztop], 1, 1);
    quad(glass, [xf, 0.25, z0 + ztop], [xb, 0.25, z0 + ztop], [xf, 2.95, z0 + ztop], 1, 1);
    quad(glass, [xf, 0.25, z0 - ztop], [xb, 0.25, z0 - ztop], [xf, 2.95, z0 - ztop], 1, 1);
    // the city's public information screen on the facade above the shelter: the warning page is shown on it, seen from the
    // street at eye height with the shelter, the people and the rain in front of it
    put('billboard', { w: 7.2, surface: 'rain.billboard', color: '#9fd0ff', shot: { eye: 2.3 } }, WALK - 0.02, 4.1, z0 + 0.4, FACE_ROAD);
    // on the back glass: a digital ad, the notice poster (a surface for the deck), the route board
    // The notice carries a whole page (residents' checklist), so it is a large board: the engine shoots it from the road
    // edge, with the shelter, the rain and the people around it. Nothing stands in front of it: the bench and the sitter
    // are under the small screen.
    put('screen', { w: 1.5, stand: false, surface: 'rain.display', color: '#9fd0ff' }, FX, 1.1, z0 - 2.3, FACE_ROAD);
    put('frame', { w: 3.0, h: 1.95, art: 'blank', surface: 'rain.notice', frameColor: '#1b2026' }, FX, 1.78, z0 + 1.25, FACE_ROAD);
    // bench and bin
    put('bench', { length: 2.4 }, xb - 0.85, 0, z0 - 1.65, FACE_ROAD);
    cyl(lam('#20262c'), 0.3, 0.9, xb - 1.0, 0, z0 - 3.9, 10);
    // stop pole with a lit sign
    put('sign', { variant: 'post', text: zone.label, lit: true, h: 0.5, fg: '#e4f2ff', bg: '#0c2d52' }, 7.4, 0, z0 + 3.9, FACE_ROAD);
    glowAt('#cfe8ff', 7, 0.4, 9.0, 2.7, z0);
    lampLight('#b5dcff', 0.5, 14, 9.0, 2.6, z0, 10);
    reflect(xf - 0.5, z0, 22, 5.2, '#9fd0ff', 0.2);
    reflect(xb - 1, z0 - 1.6, 26, 2.6, '#7cc4f0', 0.3);
    // someone waits, someone sits
    put('person', { pose: 'stand', seed: 7 }, 9.3, 0, z0 - 3.0, -80);
    put('person', { pose: 'sit', seat: 0.45, seed: 12 }, xb - 0.85, 0, z0 - 2.1, FACE_ROAD);
    walker(4, [[11.6, 0, z0 + 8], [11.6, 0, z0 - 8]], 0.5);
  };

  // ---------- landmark 2: street lamp at a crossing ----------
  var crossing = function (z0, zone, k) {
    frontage(z0, 12, 3.6, k + 2);
    // shutter and a shop sign switched off
    quad(lam('#1c2228'), [WALK - 0.33, 0.2, z0 - 10], [WALK - 0.33, 0.2, z0 + 4], [WALK - 0.33, 3.5, z0 - 10], 1, 1);
    for (var s = 0; s < 14; s++) box(DARK, 0.05, 0.04, 14, WALK - 0.38, 0.4 + s * 0.23, z0 - 3);
    put('sign', { variant: 'wall', text: '', lit: false, w: 2.5, h: 0.55, bg: '#1d3a40' }, WALK - 0.02, 3.7, z0 + 6.2, FACE_ROAD);
    // crosswalk
    var zebra = emi('#b4bbc2', 0.38);
    for (var i = 0; i < 8; i++) {
      var zz = z0 - 3.8 + i * 1.1;
      quad(zebra, [-ROAD + 0.4, 0.035, zz], [ROAD - 0.4, 0.035, zz], [-ROAD + 0.4, 0.035, zz + 0.55], 1, 1, 1);
    }
    quad(emi('#b4bbc2', 0.3), [-ROAD + 0.4, 0.035, z0 - 5.2], [ROAD - 0.4, 0.035, z0 - 5.2], [-ROAD + 0.4, 0.035, z0 - 5.0], 1, 1, 1);
    // the street lamp: pole at the kerb, arm over the road
    var lz = z0 + 4.4;
    var lens = streetLampAt(7.7, lz, { power: 7, light: true }, 1.25);
    var cone = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 5.6, lens.y, 22, 1, true), new THREE.MeshBasicMaterial({ color: col('#ffd9a0'), transparent: true, opacity: 0.02, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false }));
    cone.position.set(lens.x, lens.y / 2, lz); cone.renderOrder = 3; S.add(cone);
    rainLamp('#ffd6a0', lens.x, lens.y - 0.4, lz, 13);
    reflect(lens.x + 0.2, lz, 24, 4.4, '#ffd098', 0.62);
    // pedestrian signal on a short pole across the crossing
    var tx = 7.5, tz = z0 - 6.4;
    cyl(METAL, 0.06, 3.3, tx, 0, tz, 6);
    box(lam('#0e1114'), 0.3, 0.95, 0.34, tx - 0.1, 2.5, tz);
    quad(emi('#ff3a2a'), [tx - 0.27, 3.05, tz - 0.1], [tx - 0.27, 3.05, tz + 0.1], [tx - 0.27, 3.25, tz - 0.1], 1, 1);
    quad(emi('#1a3a28'), [tx - 0.27, 2.6, tz - 0.1], [tx - 0.27, 2.6, tz + 0.1], [tx - 0.27, 2.8, tz - 0.1], 1, 1);
    glowAt('#ff3a2a', 3.4, 0.85, tx - 0.4, 3.15, tz);
    lampLight('#ff4a3a', 0.5, 9, tx - 1, 3.0, tz, 5);
    reflect(tx - 0.6, tz, 16, 1.6, '#ff3a2a', 0.45);
    // street water: a hard road with a puddle along the kerb; a sunken green strip behind a kerb cut with an overflow;
    // permeable paving beside it
    puddle(5.9, z0 - 11, 1.5, 0.75, true);
    var swale = new THREE.MeshLambertMaterial({ color: col('#16281c') });
    quad(swale, [7.7, 0.03, z0 - 14.5], [7.7, 0.03, z0 - 7.5], [9.0, 0.03, z0 - 14.5], 1, 1);
    var edge = lam('#4a4f55');
    box(edge, 0.12, 0.14, 7, 9.06, 0, z0 - 11); box(edge, 1.4, 0.14, 0.12, 8.35, 0, z0 - 14.56); box(edge, 1.4, 0.14, 0.12, 8.35, 0, z0 - 7.44);
    var tr = api.rnd(97 + k), tuft = [lam('#3b6a42'), lam('#4a7d4e'), lam('#2f5836')];
    for (var u = 0; u < 60; u++) {   // clumps of sedge: blades leaning out from one root
      var ux = 7.85 + tr() * 1.0, uz = z0 - 14.3 + tr() * 6.6; if (uz > z0 - 9.7 && uz < z0 - 8.3 && ux < 8.4) continue;
      for (var ub = 0; ub < 5; ub++) {
        var bg = new THREE.ConeGeometry(0.035, 0.4 + tr() * 0.45, 3, 1); bg.translate(0, 0.25, 0); bg.rotateZ((tr() - 0.5) * 0.9); bg.rotateY(tr() * 6.28); bg.translate(ux, 0.03, uz); addGeo(tuft[ub % 3], bg);
      }
      if (u % 5 === 0) ball(lam('#7a6fa8'), 0.07, ux, 0.62 + tr() * 0.15, uz);
    }
    CUTS.push([z0 - 8.4, z0 - 9.6]);
    quad(SHEET, [6.6, 0.034, z0 - 8.45], [8.2, 0.034, z0 - 8.45], [6.6, 0.034, z0 - 9.55], 1, 1);
    cyl(METAL, 0.13, 0.4, 8.35, 0, z0 - 13.6, 10); cyl(lam('#0b0e11'), 0.13, 0.02, 8.35, 0.4, z0 - 13.6, 10);
    var pav = new THREE.MeshLambertMaterial({ map: paverTex(), color: col('#ffffff') });
    quad(pav, [9.2, 0.026, z0 - 14.5], [9.2, 0.026, z0 - 7.5], [12.3, 0.026, z0 - 14.5], 7, 3);
    point('hardroad', 5.7, 0.05, z0 - 11, 1.2);
    point('permeable', 10.7, 0.05, z0 - 11, 1.6);
    point('kerbcut', 7.4, 0.1, z0 - 9, 0.7);
    point('swale', 8.35, 0.15, z0 - 11, 1.0);
    point('overflow', 8.35, 0.4, z0 - 13.6, 0.5);
    // two umbrellas cross, slowly
    walker(1, [[-5.6, 0, z0 - 1.6], [5.6, 0, z0 - 1.6]], 0.55);
    walker(2, [[5.0, 0, z0 + 1.2], [-5.0, 0, z0 + 1.2]], 0.5);
  };

  // ---------- landmark 3: cafe awning ----------
  var cafe = function (z0, zone, k) {
    frontage(z0, 11, 4.5, k + 3);
    var X = WALK - 0.32;
    [-10.3, -6.8, -3.3, 0.2].forEach(function (o, i) { paneWin(z0 + o, 3.4, 3.2, 0.6, paneMat(41 + k * 4 + i, true), 4); });
    box(DARK2, 0.2, 3.6, 2.4, X, 0.3, z0 + 5);
    // the lit doorway sits 3 cm in front of the door block's face (on it, the two would fight for depth and flicker)
    quad(emi('#b07a42', 0.8), [X - 0.13, 0.6, z0 + 3.9], [X - 0.13, 0.6, z0 + 6.1], [X - 0.13, 3.5, z0 + 3.9], 1, 1);
    var aw = new THREE.MeshLambertMaterial({ map: stripeTex('#1a3f43', '#75705f'), side: THREE.DoubleSide });
    quad(aw, [WALK - 0.1, 4.6, z0 - 12.4], [WALK - 0.1, 4.6, z0 + 7], [WALK - 2.9, 3.55, z0 - 12.4], 10, 1);
    quad(aw, [WALK - 2.9, 3.55, z0 - 12.4], [WALK - 2.9, 3.55, z0 + 7], [WALK - 2.9, 3.05, z0 - 12.4], 10, 1);
    // blade sign above the awning
    put('sign', { variant: 'wall', text: zone.label, lit: true, h: 1.0, fg: '#ffe2b8', bg: '#10191b' }, WALK - 0.02, 4.75, z0 + 4.6, FACE_ROAD);
    // the menu board beside the door: a surface for the deck, with a small lamp over it
    put('sign', { variant: 'wall', text: '', w: 2.4, h: 1.0, lit: false, bg: '#232d29' }, WALK - 0.31, 0.9, z0 + 9.6, FACE_ROAD);
    put('lamp', { variant: 'wall', scale: 1.2, power: 1.2, color: '#ffd9a0', light: false }, WALK - 0.31, 3.0, z0 + 9.6, FACE_ROAD);
    // tables and chairs under the awning
    [-9.5, -6, -2.5].forEach(function (o) {
      cyl(lam('#171c20'), 0.42, 0.06, 10.4, 0.76, z0 + o, 12);
      cyl(METAL, 0.04, 0.76, 10.4, 0, z0 + o, 6);
      cyl(METAL, 0.2, 0.04, 10.4, 0, z0 + o, 8);
      [[-0.8, 0], [0.8, 0]].forEach(function (c) {
        box(lam('#242b31'), 0.42, 0.05, 0.42, 10.4, 0.5, z0 + o + c[0]);
        box(lam('#242b31'), 0.05, 0.45, 0.4, 10.4 + (c[0] < 0 ? 0 : 0), 0.5, z0 + o + c[0] * 1.25);
        box(METAL, 0.04, 0.5, 0.04, 10.4, 0, z0 + o + c[0]);
      });
    });
    // planters
    [-12, 3.4].forEach(function (o) { cyl(lam('#262b2a'), 0.35, 0.7, WALK - 3.1, 0, z0 + o, 9, 0.28); ball(lam('#1b2a22'), 0.42, WALK - 3.1, 1.0, z0 + o); });
    // string lights between two poles
    var p0 = z0 - 12.3, p1 = z0 + 6.6, px = 8.1;
    cyl(METAL, 0.06, 3.9, px, 0, p0, 6); cyl(METAL, 0.06, 3.9, px, 0, p1, 6);
    var pts = [];
    for (var i = 0; i <= 16; i++) {
      var f = i / 16, zz = p0 + (p1 - p0) * f, yy = 3.85 - 0.55 * Math.sin(Math.PI * f);
      if (i < 16) { var f2 = (i + 1) / 16; pts.push(px, yy, zz, px, 3.85 - 0.55 * Math.sin(Math.PI * f2), p0 + (p1 - p0) * f2); }
      if (i > 0 && i < 16) glowAt('#ffd9a0', 1.15, 0.9, px, yy - 0.08, zz);
    }
    S.add(api.segments(pts, new THREE.LineBasicMaterial({ color: col('#10151a') })));
    glowAt('#ffc07a', 12, 0.26, X - 1.6, 2.2, z0 - 5);
    lampLight('#ffa860', 1.5, 24, 10.8, 3.0, z0 - 5, 12);
    reflect(WALK - 2.5, z0 - 5, 24, 11, '#ffb06a', 0.46);
    walker(3, [[8.4, 0, z0 + 6], [8.4, 0, z0 - 9]], 0.55);

    // the water's route: roof gutter, downpipe, a channel across the pavement, a kerb inlet with a blocked grate,
    // a manhole, an outfall on the far side, and a puddle where the water comes back up
    var dz = z0 + 12.4, DX = WALK - 0.4;
    box(METAL, 0.25, 0.2, 28, WALK - 0.1, 10.7, z0);
    cyl(METAL, 0.09, 10.7, DX, 0, dz, 6);
    quad(emi('#222c34', 0.85), [DX, 0.03, dz - 0.18], [7.6, 0.03, dz - 0.18], [DX, 0.03, dz + 0.18], 1, 1);
    CUTS.push([dz + 0.7, dz - 0.7]);
    grate(6.7, dz, 0.9, 1.2);
    leavesOn(6.7, dz, 0.8, 1.0, 14, 71);
    manhole(3.4, dz - 2.2);
    // outfall: a concrete headwall with a pipe mouth at the foot of the next building, and the trench the water leaves by
    var oz = z0 + 16.2;
    box(lam('#3b4249'), 0.7, 1.9, 3.2, WALK - 0.35, 0, oz);
    var mouth = new THREE.CylinderGeometry(0.62, 0.62, 0.12, 16); mouth.rotateZ(Math.PI / 2); mouth.translate(WALK - 0.72, 1.0, oz); addGeo(SLOT, mouth);
    quad(emi('#233a4c', 0.9), [WALK - 0.75, 0.03, oz - 0.9], [8.2, 0.03, oz - 0.9], [WALK - 0.75, 0.03, oz + 0.9], 1, 1);
    puddle(5.6, dz - 7.6, 2.5, 1.2, true);
    point('gutter', DX, 6.5, dz, 0.9);
    point('inlet', 7.3, 0.12, dz, 0.6);
    point('grate', 6.7, 0.06, dz, 0.6);
    point('manhole', 3.4, 0.04, dz - 2.2, 0.7);
    point('outfall', WALK - 0.74, 1.0, oz, 0.9);
    point('puddle', 5.6, 0.05, dz - 7.6, 1.2);
    routes.push([
      [[WALK - 0.28, 10.84, z0 + 4], [WALK - 0.28, 10.84, dz], [DX, 10.6, dz], [DX, 0.07, dz], [7.6, 0.07, dz]],   // roof, downpipe, channel
      [[7.6, 0.07, dz], [6.7, 0.07, dz]],                                                                       // into the inlet
      [[6.7, 0.07, dz], [3.4, 0.07, dz - 2.2]],                                                                 // the pipe under the road
      [[3.4, 0.07, dz - 2.2], [3.4, 0.07, oz], [WALK - 1.0, 0.07, oz], [WALK - 0.8, 1.0, oz]]                   // on to the outfall
    ]);
  };


  // ---------- landmark 4: park corner with a pond ----------
  var pondRipples = [];
  var pond = function (z0, zone, k) {
    var PX0 = 16.5, PX1 = 30, PZ0 = z0 - 12, PZ1 = z0 + 8;
    fbox(FAC[k % 3], 14, 22, 30, 42, 0, z0);
    quad(lam('#18241e'), [WALK, 0.015, z0 + 14], [36, 0.015, z0 + 14], [WALK, 0.015, z0 - 14], 1, 1);
    quad(SHEET, [PX0, 0.022, PZ1], [PX1, 0.022, PZ1], [PX0, 0.022, PZ0], 1, 1);
    glowAt('#7fa6c4', 14, 0.16, 22, 0.5, z0 - 2);
    // stone edge
    var stone = lam('#3a4148');
    box(stone, PX1 - PX0, 0.22, 0.45, (PX0 + PX1) / 2, 0, PZ1);
    box(stone, PX1 - PX0, 0.22, 0.45, (PX0 + PX1) / 2, 0, PZ0);
    box(stone, 0.45, 0.22, PZ1 - PZ0, PX0, 0, (PZ0 + PZ1) / 2);
    box(stone, 0.45, 0.22, PZ1 - PZ0, PX1, 0, (PZ0 + PZ1) / 2);
    // low rail and hedge along the pavement, open at the path
    for (var i = -7; i <= 7; i++) {
      var zz = z0 + i * 2;
      if (zz > z0 - 3.5 && zz < z0 + 3.5) continue;
      cyl(METAL, 0.045, 1.0, WALK + 0.2, 0, zz, 5);
    }
    box(METAL, 0.06, 0.06, 10.5, WALK + 0.2, 0.95, z0 - 9.5);
    box(METAL, 0.06, 0.06, 10.5, WALK + 0.2, 0.95, z0 + 9.5);
    box(lam('#14231b'), 1.1, 0.8, 10.5, WALK + 1.2, 0, z0 - 9.5);
    box(lam('#14231b'), 1.1, 0.8, 10.5, WALK + 1.2, 0, z0 + 9.5);
    // path and boardwalk across the water
    box(lam('#2a2c2e'), 4, 0.03, 7, WALK + 2.5, 0.015, z0);
    box(lam('#2d261f'), 12.5, 0.14, 1.8, 22.7, 0.28, z0 - 2);
    for (var b = 0; b < 8; b++) cyl(METAL, 0.07, 0.3, 17 + b * 1.7, 0, z0 - 2.8, 5), cyl(METAL, 0.07, 0.3, 17 + b * 1.7, 0, z0 - 1.2, 5);
    // trees (kit), swaying a little in the wind
    [[19, z0 + 12.5, 1, 'round'], [27, z0 + 11.5, 1.2, 'broad'], [29, z0 - 13, 1.1, 'round'], [14.8, z0 - 12.5, 0.9, 'broad']].forEach(function (t) {
      var tr = put('tree', { kind: t[3], height: 7 * t[2], leaf: '#1d3a2b', leaf2: '#27503a' }, t[0], 0, t[1], t[0] * 37);
      MOT.sway(tr, { axis: 'xz', amp: 0.012, speed: 0.3 });
    });
    // reeds and a rain garden on the near edge
    var rr = api.rnd(61 + k), reed = lam('#26382b');
    for (var q = 0; q < 46; q++) cyl(reed, 0.035, 0.7 + rr() * 0.9, PX0 + 0.4 + rr() * 2.4, 0, PZ1 - 0.2 - rr() * 3.2 + (q % 3 ? 0 : -6), 4, 0.004);
    box(lam('#1d2b22'), 3.2, 0.2, 3.4, PX0 + 1.7, 0, PZ1 + 1.2);
    // path lamps: small street lamps, their arms over the path
    var l1 = streetLampAt(WALK + 3.2, z0 + 3.4, { power: 3, light: true }, 0.62);
    var l2 = streetLampAt(28.6, z0 - 2, { power: 2.2, light: false }, 0.58);
    rainLamp('#ffd2a0', l1.x, l1.y - 0.3, l1.z, 11);
    rainLamp('#ffc890', l2.x, l2.y - 0.3, l2.z, 8);
    reflect(l1.x + 0.1, l1.z, 22, 3, '#ffc890', 0.36);
    reflect(l2.x + 0.1, l2.z, 11, 3, '#ffc890', 0.5);
    // a bench by the path, facing the water
    put('bench', { length: 2.2 }, WALK + 2.0, 0, z0 - 5.5, 90);
    // an information sign beside the path (a surface for the deck) with its name above
    put('sign', { variant: 'post', base: 0.9, w: 2.8, h: 0.95, lit: true, surface: 'rain.pondinfo', bg: '#aebbbd', fg: '#e4f0f2' }, WALK - 1.1, 0, z0 + 8.6, FACE_ROAD);
    put('sign', { variant: 'wall', text: zone.label, lit: true, h: 0.34, fg: '#d6ecdc', bg: '#12201a' }, WALK - 1.1, 1.98, z0 + 8.6, FACE_ROAD);
    pondRipples.push([PX0 + 0.5, PX1 - 0.5, PZ0 + 0.5, PZ1 - 0.5]);
    // an umbrella crosses the boardwalk
    walker(9, [[17.6, 0.35, z0 - 2], [28.0, 0.35, z0 - 2]], 0.5);
  };

  // ---------- generic street lamps ----------
  var streetLamp = function (x, z, strong) {
    var toRoad = x > 0, lens = streetLampAt(x, z, { power: strong ? 5 : 2.4, pool: !!strong, light: false }, 1, toRoad);
    if (strong) reflect(lens.x, z, 20, 3.4, '#ffcc90', 0.42);
  };

  // ---------- build the street ----------
  var BY = { shop: shop, shelter: shelter, crossing: crossing, cafe: cafe, pond: pond };
  var CYCLE = ['shop', 'shelter', 'crossing', 'cafe'];
  var kindOf = api.zones.map(function (zone, i) { return BY[zone.mark] ? zone.mark : CYCLE[i % 4]; });
  api.zones.forEach(function (zone, i) { BY[kindOf[i]](Z0(i), zone, i); });
  curbs();
  var zEnd = Z0(Z - 1) - PITCH * 4;

  // filler buildings, right and left; they stop at the landmark blocks
  (function () {
    var r = api.rnd(404), c = 70, blocks = [];
    for (var i = 0; i < Z; i++) blocks.push([Z0(i) - 14, Z0(i) + 14]);
    while (c > zEnd) {
      var w = 9 + r() * 12;
      var inB = null;
      blocks.forEach(function (b) { if (c > b[0] && c <= b[1] + 0.001 && !(c > b[1])) inB = b; });
      if (inB) { c = inB[0]; continue; }
      blocks.forEach(function (b) { if (c > b[1] && c - w < b[1]) w = c - b[1]; });
      if (w < 2) { c -= w; continue; }
      var cz = c - w / 2, h = 11 + r() * 20, dep = 14;
      fbox(FAC[(r() * 3) | 0], dep, h, w, WALK + dep / 2, 0, cz);
      if (r() < 0.45) {
        box(DARK, 0.4, 3.9, w, WALK - 0.1, 0, cz);
        quad(emi(r() < 0.5 ? '#5a3d22' : '#2f4a58', 1), [WALK - 0.34, 0.7, cz - w * 0.4], [WALK - 0.34, 0.7, cz + w * 0.25], [WALK - 0.34, 3.2, cz - w * 0.4], 1, 1);
      }
      c -= w;
    }
    // left side: dark, a few dim windows
    c = 70;
    while (c > zEnd) {
      var w2 = 9 + r() * 12, h2 = 10 + r() * 22;
      fbox(FAC[(r() * 3) | 0], 14, h2, w2, -WALK - 7, 0, c - w2 / 2);
      c -= w2;
    }
  })();

  // cars parked along the far kerb, now and then one with its lights still on
  (function () {
    var r = api.rnd(212), tyre = lam('#0c0e10'), win = lam('#1a242e'), paint = ['#4a2422', '#22384a', '#3f474e', '#2b343b', '#35413a'];
    var car = function (x, z, k, on) {
      var m = lam(paint[k % paint.length]), sh = new THREE.Shape();
      sh.moveTo(-2.1, 0.32); sh.lineTo(-2.12, 0.78); sh.quadraticCurveTo(-2.0, 0.92, -1.6, 0.94); sh.lineTo(1.15, 0.94); sh.quadraticCurveTo(1.95, 0.88, 2.1, 0.68); sh.lineTo(2.1, 0.32); sh.lineTo(-2.1, 0.32);
      var b = new THREE.ExtrudeGeometry(sh, { depth: 1.62, bevelEnabled: true, bevelSize: 0.06, bevelThickness: 0.08, bevelSegments: 2, curveSegments: 5 }); b.translate(0, 0, -0.81); b.rotateY(Math.PI / 2); b.translate(x, 0, z); addGeo(m, b);
      var ch = new THREE.Shape(); ch.moveTo(-1.65, 0.92); ch.quadraticCurveTo(-1.35, 1.42, -0.95, 1.46); ch.lineTo(0.2, 1.46); ch.quadraticCurveTo(0.6, 1.42, 1.05, 0.92); ch.lineTo(-1.65, 0.92);
      var t = new THREE.ExtrudeGeometry(ch, { depth: 1.42, bevelEnabled: false, curveSegments: 6 }); t.translate(0, 0, -0.71); t.rotateY(Math.PI / 2); t.translate(x, 0, z); addGeo(win, t);
      box(m, 1.36, 0.05, 1.3, x, 1.45, z + 0.37);
      [[-1, -1.3], [1, -1.3], [-1, 1.3], [1, 1.3]].forEach(function (w) { var y = new THREE.CylinderGeometry(0.34, 0.34, 0.22, 16); y.rotateZ(Math.PI / 2); y.translate(x + w[0] * 0.82, 0.34, z + w[1]); addGeo(tyre, y); });
      [-0.62, 0.62].forEach(function (o) {   // tail lights face the camera (+z)
        box(emi(on ? '#ff3524' : '#5a1510'), 0.34, 0.13, 0.06, x + o, 0.7, z + 2.14);
        if (on) glowAt('#ff3a28', 1.7, 0.5, x + o, 0.76, z + 2.3);
      });
    };
    for (var z = 14, k = 0; z > zEnd + 60; z -= 6.2 + r() * 9, k++) if (r() < 0.72) car(-5.75, z, r() * 5 | 0, k % 4 === 1);
  })();

  // lamps along both pavements
  for (var li = 0; li < Z + 4; li++) {
    var lz = -(li - 0.5) * PITCH;
    streetLamp(7.8, lz, true);
    streetLamp(-7.8, lz + 11, false);
  }

  // distant traffic and signals dissolving into the fog
  (function () {
    var r = api.rnd(88);
    for (var i = 0; i < 26; i++) {
      var z = zEnd - 20 - r() * 160, x = (r() - 0.5) * 12, red = r() < 0.45, a = r();
      var s = api.glow(col(red ? '#ff4a3a' : a < 0.5 ? '#ffd9a0' : '#cfe0f0'), 3 + r() * 3.5, 0.28 + r() * 0.2);
      s.position.set(x, 0.7 + r() * 0.9, z); S.add(s);
    }
    for (var j = 0; j < 8; j++) {
      var s2 = api.glow(col(j % 3 ? '#ffd0a0' : '#ff8a5a'), 6, 0.3);
      s2.position.set(6.5 * (j % 2 ? 1 : -1), 6, zEnd + 20 - j * 26); S.add(s2);
    }
  })();

  flush();

  // ---------- rain ----------
  var RB = { x: 58, y: 38, z: 58 };
  var rainMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, fog: false,
    uniforms: {
      uTime: { value: 0 }, uCam: { value: new THREE.Vector3() }, uBox: { value: new THREE.Vector3(RB.x, RB.y, RB.z) },
      uVel: { value: new THREE.Vector3(-3.2, -24, 0.6) }, uLen: { value: 1.25 }, uK: { value: 1 }, uA: { value: 0.55 },
      uL: { value: [] }, uLC: { value: [] }
    },
    vertexShader: [
      'uniform float uTime, uLen, uK; uniform vec3 uCam, uBox, uVel; uniform vec4 uL[8]; uniform vec3 uLC[8];',
      'attribute vec4 aSeed; attribute float aEnd; varying float vA; varying vec3 vLit;',
      'void main(){',
      '  float sp = 0.82 + 0.36*aSeed.w;',
      '  vec3 p = aSeed.xyz*uBox + uVel*sp*uTime;',
      '  p.y = mod(p.y, uBox.y);',
      '  vec2 rel = mod(p.xz - uCam.xz + 0.5*uBox.xz, uBox.xz) - 0.5*uBox.xz;',
      '  vec3 w = vec3(uCam.x + rel.x, p.y, uCam.z + rel.y);',
      '  w -= normalize(uVel)*aEnd*uLen*(0.7 + aSeed.w*0.9);',
      '  float d = distance(w, uCam);',
      '  vA = mix(1.0, 0.05, aEnd)*(1.0-smoothstep(16.0, 31.0, d))*smoothstep(0.6, 2.2, d)*(0.45 + 0.55*aSeed.w);',
      '  vA *= step(0.0, w.y);',
      '  vA *= step(fract(aSeed.w*7.13 + aSeed.z*3.7), uK);',
      '  vLit = vec3(0.0);',
      '  for(int i=0;i<8;i++){ float k = 1.0 - smoothstep(0.0, uL[i].w, distance(w, uL[i].xyz)); vLit += uLC[i]*k*k; }',
      '  vLit *= 1.0 - smoothstep(5.0, 13.0, d);',
      '  gl_Position = projectionMatrix*viewMatrix*vec4(w,1.0);',
      '}'
    ].join('\n'),
    fragmentShader: [
      'uniform float uA; varying float vA; varying vec3 vLit;',
      'void main(){ vec3 c = vec3(0.50,0.60,0.72) + vLit*1.1; c /= max(1.0, max(c.r, max(c.g, c.b))); gl_FragColor = vec4(c, clamp(vA, 0.0, 1.0)*uA); }'
    ].join('\n')
  });
  for (var q = 0; q < 8; q++) {
    var rl = rainLights[q];
    rainMat.uniforms.uL.value.push(rl ? new THREE.Vector4(rl.x, rl.y, rl.z, rl.r) : new THREE.Vector4(1e5, 1e5, 1e5, 1));
    var lc = rl ? rl.c : new THREE.Color(0, 0, 0);
    rainMat.uniforms.uLC.value.push(new THREE.Vector3(lc.r, lc.g, lc.b).multiplyScalar(0.5));
  }
  var rainObj = (function () {
    var r = api.rnd(9), N = 10000, pos = new Float32Array(N * 6), seed = new Float32Array(N * 8), end = new Float32Array(N * 2);
    for (var i = 0; i < N; i++) {
      var a = r(), b = r(), c = r(), d = r();
      for (var v = 0; v < 2; v++) { seed.set([a, b, c, d], (i * 2 + v) * 4); end[i * 2 + v] = v; }
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 4));
    g.setAttribute('aEnd', new THREE.BufferAttribute(end, 1));
    var l = new THREE.LineSegments(g, rainMat);
    l.frustumCulled = false; l.renderOrder = 10;
    S.add(l); noMirror.push(l);
    return l;
  })();

  // ---------- ripples on the wet ground ----------
  var rippleMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, fog: false,
    uniforms: { uTime: { value: 0 }, uCam: { value: new THREE.Vector3() }, uR: { value: 0.5 } },
    vertexShader: [
      'uniform float uTime; uniform vec3 uCam; attribute vec3 aC; attribute vec2 aK; varying vec2 vUv; varying float vP, vA;',
      'void main(){',
      '  float rate = 0.9 + fract(aC.z*7.31)*0.9;',
      '  vP = fract(uTime*rate + aC.z*13.0);',
      '  #ifdef FIXED', '  float zz = aC.y;', '  #else', '  float zz = uCam.z + mod(aC.y - uCam.z + 24.0, 48.0) - 24.0 - 6.0;', '  #endif',
      '  vec3 w = vec3(aC.x + aK.x*0.55, 0.05, zz + aK.y*0.55);',
      '  float d = distance(w.xz, uCam.xz);',
      '  #ifdef FIXED', '  vA = 1.0-smoothstep(16.0, 40.0, d);', '  #else', '  vA = (1.0-smoothstep(10.0, 28.0, d))*(1.0 - smoothstep(8.0,12.4,abs(aC.x)));', '  #endif',
      '  vUv = aK;',
      '  gl_Position = projectionMatrix*viewMatrix*vec4(w,1.0);',
      '}'
    ].join('\n'),
    fragmentShader: [
      'uniform float uR; varying vec2 vUv; varying float vP, vA;',
      'void main(){ float d = length(vUv);',
      '  float q = (d - vP)*9.0; float ring = exp(-q*q);',
      '  float a = ring*(1.0-vP)*(1.0-vP)*vA*uR;',
      '  gl_FragColor = vec4(vec3(0.62,0.72,0.84), a); }'
    ].join('\n')
  });
  (function () {
    var r = api.rnd(12), N = 650, p = [], c = [], k = [];
    var corners = [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]];
    for (var i = 0; i < N; i++) {
      var cx = (r() - 0.5) * 24, cz = r() * 48, sd = r();
      for (var v = 0; v < 6; v++) { p.push(0, 0, 0); c.push(cx, cz, sd); k.push(corners[v][0], corners[v][1]); }
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('aC', new THREE.Float32BufferAttribute(c, 3));
    g.setAttribute('aK', new THREE.Float32BufferAttribute(k, 2));
    var m = new THREE.Mesh(g, rippleMat);
    m.frustumCulled = false; m.renderOrder = 4;
    S.add(m); noMirror.push(m);
  })();

  var rippleFixed = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, defines: { FIXED: 1 }, uniforms: rippleMat.uniforms, vertexShader: rippleMat.vertexShader, fragmentShader: rippleMat.fragmentShader });
  pondRipples.forEach(function (b) {
    var r = api.rnd(77), N = 90, p = [], c = [], k = [];
    var corners = [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]];
    for (var i = 0; i < N; i++) {
      var cx = b[0] + r() * (b[1] - b[0]), cz = b[2] + r() * (b[3] - b[2]), sd = r();
      for (var v = 0; v < 6; v++) { p.push(0, 0, 0); c.push(cx, cz, sd); k.push(corners[v][0] * 1.4, corners[v][1] * 1.4); }
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('aC', new THREE.Float32BufferAttribute(c, 3));
    g.setAttribute('aK', new THREE.Float32BufferAttribute(k, 2));
    var m = new THREE.Mesh(g, rippleFixed); m.frustumCulled = false; m.renderOrder = 4; S.add(m); noMirror.push(m);
  });

  // ---------- cues: the deck's words drive the street (data-cue) ----------
  // route 0..4   the water's route from roof to outfall lights up stop by stop: 1 roof and road, 2 drain inlet, 3 pipes,
  //              4 outfall. Each stop draws along its line; a soft light marks where it ends.
  // storm -1..1  drizzle (-1), the rain as built (0), a downpour (1): fewer or more and longer streaks, ripples, mist.
  var ROUTE_T = { value: 0 }, routeMats = [], routeEnds = [];
  routes.forEach(function (stops) {
    stops.forEach(function (pts, s) {
      var path = new THREE.CurvePath();
      for (var i = 1; i < pts.length; i++) path.add(new THREE.LineCurve3(P3(pts[i - 1][0], pts[i - 1][1], pts[i - 1][2]), P3(pts[i][0], pts[i][1], pts[i][2])));
      var len = path.getLength();
      var m = routeMats[s] || (routeMats[s] = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false,
        uniforms: { uFill: { value: 0 }, uT: ROUTE_T, uLen: { value: len }, uC: { value: new THREE.Vector3(0.62, 0.82, 1.0) } },
        vertexShader: 'varying float vU; void main(){ vU = uv.x; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
        fragmentShader: [
          'uniform float uFill, uT, uLen; uniform vec3 uC; varying float vU;',
          'void main(){ float a = 1.0 - smoothstep(uFill - 0.04, uFill, vU); if (a <= 0.0) discard;',
          '  float f = 0.78 + 0.22*sin(vU*uLen*2.6 - uT*1.8);',   // lint: small (water running down a thin line)
          '  gl_FragColor = vec4(uC*f, a*0.85); }'
        ].join('\n')
      }));
      var tube = new THREE.Mesh(new THREE.TubeGeometry(path, Math.max(8, Math.ceil(len * 5)), 0.06, 6, false), m);
      tube.renderOrder = 6; tube.visible = false; S.add(tube);
      var e = pts[pts.length - 1], g = api.glow(col('#9fd0ff'), 1.4, 0);
      g.position.set(e[0], e[1] + 0.1, e[2]); g.visible = false; S.add(g);
      (routeEnds[s] = routeEnds[s] || []).push({ tube: tube, glow: g });
    });
  });
  if (api.cue) api.cue('route', function (L) {
    routeMats.forEach(function (m, s) {
      var f = Math.max(0, Math.min(1, L - s));
      m.uniforms.uFill.value = f * 1.05;
      routeEnds[s].forEach(function (r) { r.tube.visible = f > 0; r.glow.visible = f > 0.6; r.glow.material.opacity = Math.max(0, f - 0.6) / 0.4 * 0.55; });
    });
  }, { rate: 1.4 });
  var FOG0 = S.fog.density;
  if (api.cue) api.cue('storm', function (L) {
    var k = Math.max(-1, Math.min(1, L)), u = rainMat.uniforms;
    u.uK.value = k < 0 ? 1 + 0.85 * k : 1;
    u.uA.value = 0.55 + (k < 0 ? 0.15 : 0.4) * k;
    u.uLen.value = 1.25 * (1 + (k < 0 ? 0.45 : 0.9) * k);
    rippleMat.uniforms.uR.value = 0.5 * (1 + (k < 0 ? 0.8 : 0.8) * k);
    S.fog.density = FOG0 * (1 + 0.3 * k);
  }, { rate: 0.9 });

  // ---------- camera views ----------
  // s: the page's subject (the landmark), as [x, y, dz (from the zone), r]; sized so it fills about a quarter of the frame
  var KIND = [
    { x: 11, y: 7.0, z: -1, d: 23, yaw: -60, pitch: 5, fx: 0.76, s: [12, 5.5, -3.5, 5.6] },     // shop and lit window
    { x: 9.3, y: 4.0, z: 0.4, d: 13.5, yaw: -58, pitch: 5, s: [9.2, 1.7, 0, 3.4] },       // bus shelter
    { x: 6.5, y: 4.9, z: 1.5, d: 20, yaw: -56, pitch: 5, fx: 0.76, s: [6.5, 4.5, 1.5, 5.2] },   // crossing lamp
    { x: 11, y: 5.0, z: -4.5, d: 19, yaw: -58, pitch: 5, s: [11, 2.6, -4.5, 5.4] },   // cafe
    { x: 21, y: 0.8, z: -3, d: 30, yaw: -52, pitch: 13, s: [20, 2, -2, 7.5] }          // pond
  ];
  var KI = { shop: 0, shelter: 1, crossing: 2, cafe: 3, pond: 4 };
  var DY = [0, -14, 11], DD = [1, 0.82, 1.14], DP = [0, 2, 4];
  // callout pages: the engine picks target and distance from the pinned points; the angle comes from here (kind, slot -> yaw, pitch)
  var ANGLE = { cafe: [[-52, 12], [-14, 10]], shop: [[-28, 14]], crossing: [[-56, 10], [-66, 10]], shelter: [[-58, 5]], pond: [[-52, 13]] };
  var view = function (at) {
    var zc = Z0(Math.floor((Z - 1) / 2)) - 10;
    if (!at || at.kind === 'cover') return { x: 8, y: 4, z: -(Z - 1) * 24 - 30, d: 62 + Z * 6, yaw: -9, pitch: 4, fx: 0.74 };
    if (at.kind === 'end') return { x: 6, y: 4, z: Z0(Z - 1) - 80, d: 64, yaw: -7, pitch: 3.5, fx: 0.72 };
    if (at.zone < 0) return { x: 7, y: 3.5, z: zc, d: 32, yaw: -24, pitch: 5, fx: 0.72 };
    var kd = kindOf[at.zone], k = KIND[KI[kd]], s = at.slot % 3, z0 = Z0(at.zone), an = at.points && ANGLE[kd] && ANGLE[kd][Math.min(s, ANGLE[kd].length - 1)];
    if (an) return { x: k.x, y: k.y, z: z0 + k.z, d: k.d, yaw: an[0], pitch: an[1], fx: 0.5 };
    return { x: k.x, y: k.y, z: z0 + k.z, d: k.d * DD[s], yaw: k.yaw + DY[s], pitch: k.pitch + DP[s], fx: k.fx || 0.72,
      subject: { x: k.s[0], y: k.s[1], z: z0 + k.s[2], r: k.s[3] } };
  };

  // ---------- animation ----------
  // Only the sky and the rain move here: both are shader time. Every other motion goes through api.motion.
  var tR = 0;
  var tick = function (dt) {
    tR += dt;
    var cp = api.camera.position;
    rainMat.uniforms.uTime.value = tR;
    rainMat.uniforms.uCam.value.copy(cp);
    rippleMat.uniforms.uTime.value = tR;
    rippleMat.uniforms.uCam.value.copy(cp);
    ROUTE_T.value = tR;
    dome.position.copy(cp);
    dome.material.uniforms.uT.value = tR;
    mirrorPass();
    return false;
  };

  // Both sides of the street are walls, and every view's camera stands in the road (|x| < 11). So travel moves the
  // camera itself along a straight line (which stays in the road) and the look-at point along its own line, lifting
  // the camera a little on long hops so both ends stay in frame. Yaw/pitch/d are derived from the two points.
  var DEG = 180 / Math.PI;
  var camOf = function (s) {
    var yr = s.yaw / DEG, pr = s.pitch / DEG;
    return [s.x + s.d * Math.cos(pr) * Math.sin(yr), s.y + s.d * Math.sin(pr), s.z + s.d * Math.cos(pr) * Math.cos(yr)];
  };
  var travel = function (a, b, t) {
    var e = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    var pa = camOf(a), pb = camOf(b);
    var gap = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
    var lift = Math.min(9, gap * 0.1) * Math.sin(Math.PI * e);
    var tx = a.x + (b.x - a.x) * e, ty = a.y + (b.y - a.y) * e, tz = a.z + (b.z - a.z) * e;
    // two close-ups on a facade: swing out into the road mid-flight so the camera does not slide along a bare wall
    var pull = 9 * Math.max(0, 1 - Math.min(a.d, b.d) / 8) * Math.sin(Math.PI * e);
    var cx = pa[0] + (pb[0] - pa[0]) * e - pull, cy = pa[1] + (pb[1] - pa[1]) * e + lift, cz = pa[2] + (pb[2] - pa[2]) * e;
    var dx = cx - tx, dy = cy - ty, dz = cz - tz, d = Math.max(Math.min(4, a.d, b.d), Math.hypot(dx, dy, dz));
    var yb = Math.atan2(dx, dz) * DEG, ya = a.yaw;
    while (yb - ya > 180) yb -= 360;
    while (yb - ya < -180) yb += 360;
    return { x: tx, y: ty, z: tz, d: d, yaw: yb, pitch: Math.asin(Math.max(-1, Math.min(1, dy / d))) * DEG, fx: a.fx + (b.fx - a.fx) * e };
  };

  return { view: view, travel: travel, tick: tick };
};
