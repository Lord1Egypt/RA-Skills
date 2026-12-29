/* 3deck scene: toon.
 *
 * A small island in a calm evening sea, drawn picture-book style: stepped (cel) shading plus a dark outline
 * drawn as an inverted hull that is pushed out in screen space, so the line keeps a steady pixel width.
 * Zones are landmarks around the island: lighthouse, harbour, windmill, hilltop tree with a swing, then a
 * cottage, camp, stone arch and observatory if there are more than four zones.
 *
 * Built from the shared kit (style 'toon'): turbines, solar array, windows, lamps, signs, benches, trees, people.
 * Only the island, sea, sky, clouds and the landmark bodies are drawn here. Every ambient motion goes through
 * api.motion (spin: sails, rotor, beam, clouds; bob and sway: boat, swing, trees; kit.walkPath: walkers).
 *
 * Marks (zones[k].mark in the config; empty or unknown falls back to the default cycle in the order below):
 *   lighthouse (alias: night, light)   red-white lighthouse with a turning beam, a keeper, a cottage
 *   harbour    (alias: sea, port)      jetty with a lamp and a bench, sailing boat, boathouse, notice board
 *   windmill   (alias: wind)           windmill with two wind turbines (the near one carries a nameplate)
 *   solar      (alias: sun)            hilltop array of tilted solar panels on racks, inverter, cable
 *   tree       (alias: hill)           hilltop tree with swing, bench and picnic towel
 *   cottage    (alias: home, house)    cottage with garden, two walkers on the path
 *   camp, arch, observatory            further landmarks
 *
 * Surfaces for slide content (data-on in the flat deck):
 *   turbine    nameplate on the windmill zone's near turbine (plaque)
 *   notice     notice board at the harbour (board)
 *
 * Points for data-at: lantern, battery, tank, generator (lighthouse); rotor, nacelle, wires (windmill); sunlight, panel,
 *   cable, inverter, panels, plants (solar); jetty (harbour); room, lamp, walls, washing, jobs (cottage).
 * Cues for data-cue: solar 0..2 (0.5 sunlight on the panels, 1 the panels shine, 2 current runs to the homes; 1.5 a
 *   cloudy day). Any point name also works as a cue: the engine lights a beacon on it.
 *
 * Local frame of every landmark: +Z faces the island centre (towards the camera), -Z faces the sea.
 */
window.D3SCENE = function (THREE, api) {
  var S = api.scene, renderer = api.renderer, kit = api.kit, motion = api.motion;
  var rnd = api.rnd(20261208);
  var Z = Math.max(1, api.zones.length);
  var TAU = Math.PI * 2, D2R = Math.PI / 180;

  if (kit) kit.style = 'toon';

  // Colours are written as seen on screen, so output stays linear.
  renderer.outputEncoding = THREE.LinearEncoding;

  var C = {
    ink: 0x232846, grassA: 0x86b56c, grassB: 0x74a65f, sand: 0xe6cc9a, sandD: 0xcfae7c, path: 0xe0c493, plaza: 0xcfc6b4,
    rock: 0x9a9cb4, rockD: 0x7f829d, white: 0xf5efe4, cream: 0xf0e0c0, red: 0xd0614f, redD: 0xa8493f, wood: 0xb07c52, woodD: 0x7e583b,
    roof: 0xb95a46, leaf: 0x68a85a, leafL: 0x8cc767, pine: 0x417f5c, pineL: 0x56986a, trunk: 0x8b6142, lit: 0xffd98a,
    teal: 0x4e9fa3, coral: 0xe27d63, pink: 0xf0a9b8, wheat: 0xe4c068, wheatD: 0xd2a954, stone: 0xbdb8ae, glass: 0x2c3358
  };

  // ---------- shared look: gradient ramp, lights, sky colours ----------
  var ramp = new THREE.DataTexture(new Uint8Array([
    104, 102, 124, 255,  150, 146, 168, 255,  200, 196, 210, 255,  255, 255, 255, 255
  ]), 4, 1, THREE.RGBAFormat);
  ramp.minFilter = ramp.magFilter = THREE.NearestFilter;
  ramp.generateMipmaps = false; ramp.needsUpdate = true;

  var hemi = new THREE.HemisphereLight(0xcfc4ee, 0x7f7aa6, 0.78); S.add(hemi);
  var sun = new THREE.DirectionalLight(0xffd4a6, 0.62); sun.position.set(70, 52, 55); S.add(sun);
  // One shadow map covers the island. Only the ground and the grass receive it: the objects keep their clean cel steps.
  // It is redrawn 30 times a second (tick), which is enough for the slow sails and rotors.
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  sun.castShadow = true; sun.position.multiplyScalar(2);
  sun.shadow.mapSize.set(4096, 4096);
  (function (c) { c.left = c.bottom = -92; c.right = c.top = 92; c.near = 40; c.far = 400; c.updateProjectionMatrix(); })(sun.shadow.camera);
  sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.05;
  var HORF = new THREE.Color(0xa88aa6);
  S.background = HORF.clone();
  S.fog = new THREE.FogExp2(HORF.getHex(), 0.0014);

  var toonMat = new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: ramp });
  var litMat = new THREE.MeshBasicMaterial({ vertexColors: true });
  var outU = { uRes: { value: new THREE.Vector2(1280, 720) }, uPx: { value: 2 }, uCol: { value: new THREE.Color(C.ink) } };
  var outMat = new THREE.ShaderMaterial({
    uniforms: outU, side: THREE.BackSide,
    vertexShader: [
      'attribute vec3 onrm; uniform vec2 uRes; uniform float uPx;',
      'void main(){',
      ' vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0);',
      ' vec2 d = normalize((normalMatrix * onrm).xy + vec2(1e-5));',
      ' float k = clamp(150.0 / max(p.w, 1.0), 0.4, 1.0);',
      ' p.xy += d * (uPx * k) * 2.0 / uRes * p.w;',
      ' gl_Position = p; }'].join('\n'),
    fragmentShader: 'uniform vec3 uCol; void main(){ gl_FragColor = vec4(uCol, 1.0); }'
  });

  // ---------- builder: many small primitives -> one toon mesh, one unlit mesh, one outline mesh ----------
  var _o = new THREE.Object3D(); _o.rotation.order = 'YXZ';
  function Builder() { this.t = { p: [], n: [], c: [] }; this.l = { p: [], n: [], c: [] }; this.o = { p: [], n: [] }; }
  Builder.prototype.add = function (geo, col, p, r, s, opt) {
    opt = opt || {}; p = p || [0, 0, 0]; r = r || [0, 0, 0];
    s = typeof s === 'number' ? [s, s, s] : (s || [1, 1, 1]);
    _o.position.set(p[0], p[1], p[2]); _o.rotation.set(r[0], r[1], r[2]); _o.scale.set(s[0], s[1], s[2]); _o.updateMatrix();
    var g = geo.index ? geo.toNonIndexed() : geo.clone();
    g.applyMatrix4(_o.matrix);
    var P = g.attributes.position.array, N = g.attributes.normal.array, n = P.length / 3, i;
    var dst = opt.lit ? this.l : this.t, c = new THREE.Color(col);
    for (i = 0; i < n; i++) { dst.c.push(c.r, c.g, c.b); }
    for (i = 0; i < P.length; i++) { dst.p.push(P[i]); dst.n.push(N[i]); }
    if (!opt.nol) {
      var acc = {}, key = [];
      for (i = 0; i < n; i++) {
        var k = Math.round(P[i * 3] * 100) + ',' + Math.round(P[i * 3 + 1] * 100) + ',' + Math.round(P[i * 3 + 2] * 100);
        key.push(k);
        var a = acc[k] || (acc[k] = [0, 0, 0]);
        a[0] += N[i * 3]; a[1] += N[i * 3 + 1]; a[2] += N[i * 3 + 2];
      }
      for (i = 0; i < n; i++) {
        var a2 = acc[key[i]], l = Math.hypot(a2[0], a2[1], a2[2]) || 1;
        this.o.p.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]);
        this.o.n.push(a2[0] / l, a2[1] / l, a2[2] / l);
      }
    }
    g.dispose();
    return this;
  };
  var G = {
    box: new THREE.BoxGeometry(1, 1, 1), cyl: function (a, b, seg) { return new THREE.CylinderGeometry(a, b, 1, seg || 14); },
    sph: new THREE.SphereGeometry(1, 16, 11), ico: new THREE.IcosahedronGeometry(1, 0), cyl3: new THREE.CylinderGeometry(1, 1, 1, 3)
  };
  Builder.prototype.box = function (w, h, d, x, y, z, col, o) { return this.add(G.box, col, [x, y, z], (o && o.r) || null, [w, h, d], o); };
  // cylinder with radii a (top) b (bottom), height h, base at y
  Builder.prototype.cyl = function (a, b, h, x, y, z, col, o) {
    o = o || {}; return this.add(G.cyl(a, b, o.seg || 16), col, [x, y + h / 2, z], o.r || null, [1, h, 1], o);
  };
  Builder.prototype.cone = function (r, h, x, y, z, col, o) { return this.cyl(0.001, r, h, x, y, z, col, o); };
  Builder.prototype.sph = function (r, x, y, z, col, o) { o = o || {}; return this.add(G.sph, col, [x, y, z], o.r || null, o.s || [r, r, r], o); };
  Builder.prototype.rock = function (r, x, y, z, col, o) { o = o || {}; return this.add(G.ico, col, [x, y, z], [x * 1.3, x * 2.1, 0], o.s || [r, r * 0.75, r], o); };
  // roof with a ridge along z: width w, depth d, rising h, eaves at y
  Builder.prototype.gable = function (w, d, h, x, y, z, col, o) {
    var rr = w / 1.732;
    return this.add(G.cyl3, col, [x, y + rr * 0.5 * (h / (rr * 1.5)), z], [-Math.PI / 2, 0, 0], [rr, d, h / (rr * 1.5) * rr], o);
  };
  Builder.prototype.build = function (parent) {
    var g = new THREE.Group();
    var mk = function (d, mat, extra) {
      if (!d.p.length) return null;
      var geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(d.p, 3));
      if (d.n) geo.setAttribute(extra || 'normal', new THREE.Float32BufferAttribute(d.n, 3));
      if (d.c) geo.setAttribute('color', new THREE.Float32BufferAttribute(d.c, 3));
      var m = new THREE.Mesh(geo, mat); m.frustumCulled = false; g.add(m); return m;
    };
    mk(this.t, toonMat);
    mk(this.l, litMat);
    var o = mk(this.o, outMat, 'onrm'); if (o) o.renderOrder = -1;
    if (parent) parent.add(g);
    return g;
  };

  // ---------- island shape and height ----------
  var R0 = 68;
  var shore = function (th) { return R0 * (1 + 0.10 * Math.sin(2 * th + 1.0) + 0.07 * Math.sin(3 * th + 2.2) + 0.04 * Math.sin(5 * th + 0.5)); };
  var sstep = function (a, b, x) { var t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  var mounds = [];
  var mound = function (x, z) {
    var h = 0, rk = 0;
    for (var i = 0; i < mounds.length; i++) {
      var m = mounds[i], t = 1 - sstep(m.r * 0.5, m.r, Math.hypot(x - m.x, z - m.z));
      h += m.h * t; if (m.rock) rk = Math.max(rk, t);
    }
    return [h, rk];
  };
  var baseH = function (x, z) {
    var s = shore(Math.atan2(x, z)) - Math.hypot(x, z);
    // the beach crosses the waterline at a clear slope (0.2 below, 0.15 above): a shore that meets the sea at a grazing
    // angle fights the sea for depth along a band, and the shoreline crawls as the camera moves
    var h = s < 0 ? s * 0.2 : 3.0 * sstep(0, 11, s) + 0.15 * s * (1 - sstep(0, 4, s));
    return h + 0.22 * Math.sin(x * 0.11) * Math.sin(z * 0.09 + 1) * sstep(10, 20, s);
  };
  var H = function (x, z) { return baseH(x, z) + mound(x, z)[0]; };

  // ---------- landmarks: where they stand ----------
  var TYPES = ['lighthouse', 'harbour', 'windmill', 'tree', 'cottage', 'camp', 'arch', 'observatory', 'solar'];
  var OFF = { lighthouse: 13, harbour: 3.2, windmill: 24, tree: 30, cottage: 22, camp: 18, arch: 7, observatory: 16, solar: 30 };
  var NZ = Math.max(Z, 3), TH0 = 190;
  var LM = [];
  for (var zi = 0; zi < Z; zi++) {
    var mk = String(api.zones[zi].mark || '').toLowerCase();
    var ALIAS = { night: 'lighthouse', light: 'lighthouse', sea: 'harbour', port: 'harbour', wind: 'windmill', sun: 'solar', hill: 'tree', home: 'cottage', house: 'cottage' };
    mk = ALIAS[mk] || mk;
    var type = TYPES.indexOf(mk) >= 0 ? mk : TYPES[zi % TYPES.length], th = (TH0 + zi * 360 / NZ) * D2R;
    var rr = shore(th) - OFF[type];
    var lm = { type: type, th: th, phi: th + Math.PI, x: Math.sin(th) * rr, z: Math.cos(th) * rr, label: api.zones[zi].label };
    if (type === 'lighthouse') mounds.push({ x: lm.x, z: lm.z, r: 12, h: 2.2, rock: true });
    if (type === 'windmill') mounds.push({ x: lm.x, z: lm.z, r: 15, h: 2.2 });
    if (type === 'solar') mounds.push({ x: lm.x, z: lm.z, r: 28, h: 4.5 });
    if (type === 'tree') mounds.push({ x: lm.x, z: lm.z, r: 26, h: 5 });
    if (type === 'observatory') mounds.push({ x: lm.x, z: lm.z, r: 11, h: 3 });
    LM.push(lm);
  }
  LM.forEach(function (l) { l.y = l.type === 'harbour' ? 0 : H(l.x, l.z) - 0.1; });

  // ---------- terrain: polar grid, coloured per pixel so paths, sand and grass patches keep crisp edges up close ----------
  var segDist = function (px, pz, ax, az, bx, bz) {
    var vx = bx - ax, vz = bz - az, t = Math.max(0, Math.min(1, ((px - ax) * vx + (pz - az) * vz) / (vx * vx + vz * vz)));
    return Math.hypot(px - ax - vx * t, pz - az - vz * t);
  };
  var glc = function (n) { return 'vec3(' + [n >> 16 & 255, n >> 8 & 255, n & 255].map(function (v) { return (v / 255).toFixed(4); }).join(',') + ')'; };
  // the ground shades softly: hard cel steps on a gentle slope draw big rings that read as stains
  var softRamp = new THREE.DataTexture(new Uint8Array([
    150, 148, 172, 255,  186, 182, 198, 255,  222, 218, 226, 255,  255, 255, 255, 255
  ]), 4, 1, THREE.RGBAFormat);
  softRamp.minFilter = softRamp.magFilter = THREE.LinearFilter; softRamp.generateMipmaps = false; softRamp.needsUpdate = true;
  var groundMat = new THREE.MeshToonMaterial({ gradientMap: softRamp });
  groundMat.onBeforeCompile = function (sh) {
    sh.uniforms.uLM = { value: LM.map(function (l) { return new THREE.Vector2(l.x, l.z); }) };
    sh.vertexShader = 'attribute float rk; varying float vRk; varying vec3 vGw;\n' + sh.vertexShader
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n vRk = rk; vGw = (modelMatrix * vec4(position, 1.0)).xyz;');
    sh.fragmentShader = [
      'varying float vRk; varying vec3 vGw; uniform vec2 uLM[' + LM.length + '];',
      'float segD(vec2 p, vec2 b){ float t = clamp(dot(p, b) / dot(b, b), 0.0, 1.0); return length(p - b * t); }',
      'float patchy(vec2 p){ return sin(p.x*0.07+1.0)*sin(p.y*0.06) + 0.5*sin(p.x*0.19+p.y*0.13) + 0.13*sin(p.x*0.83+sin(p.y*0.6)) + 0.09*sin(p.y*1.27+p.x*0.4); }',
      ''].join('\n') + sh.fragmentShader.replace('#include <color_fragment>', [
      '{ vec2 p = vGw.xz; float r = length(p), th = atan(p.x, p.y);',
      ' float s = ' + R0.toFixed(1) + ' * (1.0 + 0.10*sin(2.0*th+1.0) + 0.07*sin(3.0*th+2.2) + 0.04*sin(5.0*th+0.5)) - r;',
      ' float w = clamp(distance(vGw, cameraPosition) * 0.0016, 0.02, 0.6);',   // edge softness: about a pixel
      ' float n = patchy(p);',
      ' vec3 c = ' + glc(C.grassA) + ';',
      ' c = mix(c, ' + glc(0x93c074) + ', smoothstep(-w, w, -n - 0.42) * 0.8);',
      ' c = mix(c, ' + glc(C.grassB) + ', smoothstep(-w, w, n - 0.2));',
      ' float e = s - (5.2 + 0.9*sin(th*7.0+1.0) + 0.6*sin(th*13.0) + 0.22*sin(th*61.0));',
      ' c = mix(c, ' + glc(0x6c9c58) + ', 1.0 - smoothstep(0.42 - w, 0.42 + w, e));',   // a darker lip where the grass ends
      ' c = mix(c, ' + glc(C.sand) + ', 1.0 - smoothstep(-w, w, e));',
      ' c = mix(c, ' + glc(C.sandD) + ', 1.0 - smoothstep(-w, w, s - 1.5 - 0.35*sin(th*23.0)));',   // wet sand
      ' float d = 99.0; for (int i = 0; i < ' + LM.length + '; i++) d = min(d, segD(p, uLM[i]));',
      ' d += 0.16*sin(p.x*0.9 + p.y*0.5) + 0.1*sin(p.y*2.1 - p.x*1.3);',
      ' float on = smoothstep(1.0, 2.0, s);',
      ' c = mix(c, ' + glc(0x6c9c58) + ', (1.0 - smoothstep(1.86 - w, 1.86 + w, d)) * smoothstep(-w, w, e));',
      ' c = mix(c, ' + glc(C.path) + ', (1.0 - smoothstep(1.6 - w, 1.6 + w, d)) * on);',
      ' c = mix(c, ' + glc(0xd2b27f) + ', (1.0 - smoothstep(0.1 - w, 0.1 + w, abs(abs(d) - 0.72))) * smoothstep(0.1, 0.3, sin(p.x*1.1)*sin(p.y*1.3)) * on * 0.7);',   // cart ruts
      ' float rk = vRk + 0.05*sin(p.x*1.7) * sin(p.y*1.4);',
      ' c = mix(c, ' + glc(C.rock) + ', smoothstep(0.3 - w * 0.2, 0.3 + w * 0.2, rk));',
      ' diffuseColor.rgb = c; }'].join('\n'));
  };
  (function () {
    var NR = 160, NA = 260, pos = [], rock = [], idx = [];
    for (var i = 0; i <= NR; i++) {
      for (var j = 0; j < NA; j++) {
        var th = j / NA * TAU, rho = i / NR, r = rho * (shore(th) + 14);
        var x = Math.sin(th) * r, z = Math.cos(th) * r;
        var mh = mound(x, z), h = baseH(x, z) + mh[0];
        pos.push(x, h, z);
        rock.push(mh[1]);
      }
    }
    for (var a = 0; a < NR; a++) for (var b = 0; b < NA; b++) {
      var b2 = (b + 1) % NA, p0 = a * NA + b, p1 = a * NA + b2, p2 = (a + 1) * NA + b, p3 = (a + 1) * NA + b2;
      idx.push(p0, p2, p1, p1, p2, p3);
    }
    var geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('rk', new THREE.Float32BufferAttribute(rock, 1));
    geo.setIndex(idx); geo.computeVertexNormals();
    var mesh = new THREE.Mesh(geo, groundMat); mesh.frustumCulled = false; mesh.receiveShadow = true; S.add(mesh);
  })();

  // ---------- sky dome ----------
  var skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { uSun: { value: new THREE.Vector3(0.4, 0.1, 0.9).normalize() } },
    vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = (projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position,1.0)).xyww; }',
    fragmentShader: [
      'varying vec3 vD; uniform vec3 uSun;',
      'void main(){',
      ' vec3 d = normalize(vD); float h = max(d.y, 0.0);',
      ' vec3 hor = vec3(0.74,0.52,0.56), mid = vec3(0.44,0.37,0.64), top = vec3(0.13,0.18,0.42);',
      ' vec3 c = mix(hor, mid, smoothstep(0.0, 0.16, h)); c = mix(c, top, smoothstep(0.1, 0.65, h));',
      ' float cs = dot(d, uSun);',
      ' c += vec3(1.0,0.62,0.38) * 0.2 * pow(max(cs,0.0), 22.0);',
      ' c = mix(c, vec3(1.0,0.86,0.62), step(0.0, 1.0) * smoothstep(0.9991, 0.9993, cs));',
      ' c = mix(c, c + vec3(0.12,0.06,0.0), smoothstep(0.9965, 0.9967, cs));',
      ' gl_FragColor = vec4(c, 1.0); }'].join('\n')
  });
  var sky = new THREE.Mesh(new THREE.SphereGeometry(9000, 24, 14), skyMat);
  sky.renderOrder = -20; sky.frustumCulled = false; S.add(sky);   // the vertex shader pins the dome to the camera: no per-frame move

  // ---------- sea: flat colour bands by distance from the shore, a foam ring, a few glints ----------
  var seaMat = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 } },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: [
      'varying vec3 vW; uniform float uTime; const float R0 = ' + R0.toFixed(1) + ';',
      'void main(){',
      ' float th = atan(vW.x, vW.z), r = length(vW.xz);',
      ' float Rs = R0 * (1.0 + 0.10*sin(2.0*th+1.0) + 0.07*sin(3.0*th+2.2) + 0.04*sin(5.0*th+0.5));',
      ' float d = r - Rs;',
      ' float wob = sin(vW.x*0.09+uTime*0.10)*1.1 + sin(vW.z*0.12-uTime*0.08+1.7)*0.9 + sin((vW.x+vW.z)*0.21+uTime*0.14)*0.35;',
      ' float dd = d + wob * 0.45 * smoothstep(1.5, 10.0, d);  // band edges keep their wavy shape but barely move',
      ' vec3 c = vec3(0.140,0.290,0.490);',
      ' c = mix(c, vec3(0.180,0.400,0.590), 1.0 - smoothstep(46.0, 46.7, dd));',
      ' c = mix(c, vec3(0.240,0.560,0.660), 1.0 - smoothstep(18.0, 18.6, dd));',
      ' c = mix(c, vec3(0.420,0.760,0.740), 1.0 - smoothstep(6.0, 6.5, dd));',
      ' float m = 1.7 + 0.22*sin(uTime*0.22 + th*5.0);',
      ' float f = 1.0 - smoothstep(0.28, 0.5, abs(d - m));',
      ' float f2 = (1.0 - smoothstep(0.2, 0.4, abs(d - m - 3.4 - sin(th*3.0) - 0.15*sin(uTime*0.18 + th*2.0)))) * 0.55;',
      ' c = mix(c, vec3(0.96,0.94,0.88), max(f, max(f2, 1.0 - smoothstep(0.1, 0.4, d))));',
      ' float dist = distance(vW, cameraPosition);',
      ' float g = sin(vW.x*0.55 + sin(vW.z*0.23+uTime*0.08)*2.0) * sin(vW.z*0.9 - uTime*0.14 + sin(vW.x*0.31)*1.5);',
      ' g = smoothstep(0.9, 0.93, g) * (1.0 - smoothstep(120.0, 420.0, dist)) * smoothstep(8.0, 14.0, d);',
      ' c = mix(c, vec3(0.62,0.80,0.90), g * 0.28);',
      ' vec3 vd = (vW - cameraPosition) / dist; float gz = -vd.y;',
      ' c = mix(c, vec3(0.45,0.43,0.63), (1.0 - smoothstep(0.0, 0.16, gz)) * 0.55);',
      ' c = mix(c, vec3(0.74,0.52,0.56), 1.0 - smoothstep(0.0, 0.035, gz));',
      ' float az = dot(normalize(vd.xz), normalize(vec2(0.4, 0.9)));',
      ' float st = sin(vW.z*0.35 + sin(vW.x*0.12)*2.0 - uTime*0.10) * sin(vW.x*0.17 + vW.z*0.08 + 1.0);',
      ' c = mix(c, vec3(1.0,0.80,0.60), smoothstep(0.985, 0.999, az) * smoothstep(0.25, 0.45, st) * smoothstep(8.0, 20.0, d) * (1.0 - smoothstep(0.07, 0.13, gz)) * (1.0 - smoothstep(300.0, 900.0, dist)) * 0.55);',
      ' c = mix(c, vec3(1.0,0.80,0.62), smoothstep(0.99, 1.0, az) * (1.0 - smoothstep(0.02, 0.09, gz)) * 0.45);',
      ' gl_FragColor = vec4(c, 1.0); }'].join('\n')
  });
  // the shader colours by world position, so the plane is cut into ~250-unit cells: a two-triangle plane is clipped by the
  // near plane, and the world position it interpolates drifts with the camera, so band edges and glints shimmer
  var sea = new THREE.Mesh(new THREE.PlaneGeometry(30000, 30000, 120, 120), seaMat);
  sea.rotation.x = -Math.PI / 2; sea.frustumCulled = false; sea.renderOrder = -10; S.add(sea);

  // ---------- helpers for landmark code ----------
  var hx = function (n) { return '#' + ('000000' + n.toString(16)).slice(-6); };
  var place = function (b, lm) {
    var g = b.build(S); g.position.set(lm.x, lm.y, lm.z); g.rotation.y = lm.phi; return g;
  };
  var sub = function (parent, x, y, z) { var g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };
  var worldOf = function (lm, lx, lz) {
    var s = Math.sin(lm.phi), c = Math.cos(lm.phi);
    return [lm.x + lx * c + lz * s, lm.z - lx * s + lz * c];
  };
  var gy = function (lm, lx, lz) { var w = worldOf(lm, lx, lz); return H(w[0], w[1]) - lm.y; };
  // a halo for a light that is not a kit lamp (the lighthouse lantern, a camp fire)
  var glowAt = function (g, x, y, z, size) { var s = api.glow(0xffc46b, size, 0.55); s.position.set(x, y, z); g.add(s); };
  // a kit element in a landmark's local frame (+Z towards the island centre); yaw in degrees
  var K = function (parent, name, opts, x, y, z, yaw) {
    if (!kit) return new THREE.Group();
    var o = kit.build(name, Object.assign({ style: 'toon' }, opts));
    o.position.set(x, y, z); if (yaw) o.rotation.y = yaw * D2R;
    parent.add(o); return o;
  };
  var fence = function (b, x0, z0, x1, z1, y) {
    var n = Math.max(2, Math.round(Math.hypot(x1 - x0, z1 - z0) / 1.6));
    for (var i = 0; i <= n; i++) b.box(0.22, 1.1, 0.22, x0 + (x1 - x0) * i / n, y + 0.55, z0 + (z1 - z0) * i / n, C.wood, { nol: true });
    var L = Math.hypot(x1 - x0, z1 - z0), a = Math.atan2(x1 - x0, z1 - z0);
    b.add(G.box, C.wood, [(x0 + x1) / 2, y + 0.85, (z0 + z1) / 2], [0, a, 0], [0.12, 0.14, L], { nol: true });
  };
  // walls, roof, chimney, door of a cottage; its window is a kit window (cottageWin)
  var cottageBits = function (b, x, y, z, w, d, wallCol, roofCol) {
    b.box(w, 3.4, d, x, y + 1.7, z, wallCol);
    b.gable(w + 1, d + 1.2, 2.6, x, y + 3.3, z, roofCol);
    b.box(0.9, 1.6, 0.9, x + w * 0.25, y + 5, z - d * 0.2, C.stone);
    b.box(1.1, 2.1, 0.3, x - w * 0.18, y + 1.05, z + d / 2 + 0.05, C.woodD);
  };
  var cottageWin = function (g, x, y, z, w, d) {
    K(g, 'window', { lit: true, tone: 'warm', w: 1.1, h: 1.0, cols: 2, rows: 2, curtains: true }, x + w * 0.2, y + 1.5, z + d / 2);
  };
  // a sign on a post carrying the zone's name
  var zoneSign = function (g, lm, x, z, yaw) { K(g, 'sign', { variant: 'post', text: lm.label, h: 1.1 }, x, gy(lm, x, z), z, yaw || 0); };
  // two people walking side by side along the landmark's path (local +Z), z0..z1 away from the landmark
  var walkers = function (g, lm, z0, z1, seed, n) {
    if (!kit) return;
    for (var i = 0; i < n; i++) {
      var off = (i - (n - 1) / 2) * 1.5, pts = [], k;
      for (k = 0; k <= 4; k++) { var z = z0 + (z1 - z0) * k / 4; pts.push([off, gy(lm, off, z), z]); }
      var p = K(g, 'person', { pose: 'walk', seed: seed + i * 5, scale: 1.2 }, pts[0][0], pts[0][1], pts[0][2]);
      kit.walkPath(p, pts, 1.0);
    }
  };
  // a thin square bar from p0 to p1 (power lines), merged into the landmark's builder
  var wire = function (b, p0, p1, t, col) {
    var dx = p1[0] - p0[0], dy = p1[1] - p0[1], dz = p1[2] - p0[2], L = Math.hypot(dx, dy, dz);
    b.add(G.box, col || 0x2a2f45, [(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2],
      [-Math.atan2(dy, Math.hypot(dx, dz)), Math.atan2(dx, dz), 0], [t || 0.1, t || 0.1, L], { nol: true });
  };
  // a callout point: on an object, in its local space (the deck's data-at names it)
  var point = function (name, obj, at, r) { if (api.point) api.point(name, obj, { at: at, r: r }); };
  // the solar cue (data-cue="solar:v"): 0 quiet; 0.5 sunlight falls on the panels; 1 the panels shine; above 1 current runs
  // along the cable from the array to the inverter and on towards the homes, as beads of light (2: full; 1.5: a cloudy day,
  // fewer and slower). Built in the landmark's frame by solarFlow(g); the cue is registered once.
  var flows = [];
  var solarFlow = function (g) {
    var sun = new THREE.Color(0xffd27a), f = { beads: [], phase: 0 };
    f.glow = api.glow(sun, 15, 0); f.glow.position.set(-2, 1.9, -1.6); f.glow.visible = false; g.add(f.glow);
    // short slanted rays that fade out upward (vertex colour black at the top: additive, so it vanishes)
    var rays = [], rc = [], dir = new THREE.Vector3(-0.35, 1, -0.55).normalize();
    [[-7.6, 0.2], [-5.8, -3.2], [-4.0, 0.2], [-2.2, -3.2], [-0.4, 0.2], [1.4, -3.2], [3.2, 0.2]].forEach(function (q) {
      var e = new THREE.Vector3(q[0], 1.9, q[1]), st = e.clone().addScaledVector(dir, 5.5);
      rays.push(st.x, st.y, st.z, e.x, e.y, e.z); rc.push(0, 0, 0, sun.r, sun.g, sun.b);
    });
    var rg = new THREE.BufferGeometry();
    rg.setAttribute('position', new THREE.Float32BufferAttribute(rays, 3)); rg.setAttribute('color', new THREE.Float32BufferAttribute(rc, 3));
    f.rays = new THREE.LineSegments(rg, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    f.rays.visible = false; g.add(f.rays);
    var P = [[4.7, 0.3, -1.55], [6.5, 0.3, -1.55], [6.7, 0.3, -1.3], [6.7, 0.3, 13.5]].map(function (q) { return new THREE.Vector3(q[0], q[1], q[2]); });
    var L = [0]; for (var i = 1; i < P.length; i++) L.push(L[i - 1] + P[i].distanceTo(P[i - 1]));
    f.P = P; f.L = L; f.len = L[L.length - 1];
    f.mat = new THREE.MeshBasicMaterial({ color: 0xffe08a, transparent: true, opacity: 0, toneMapped: false, depthWrite: false });
    f.group = new THREE.Group(); f.group.userData.d3motion = 'cue'; f.group.visible = false; g.add(f.group);
    for (var b = 0; b < 9; b++) { var m = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8), f.mat); f.group.add(m); f.beads.push(m); }
    f.place = function () {
      var n = f.beads.length;
      f.beads.forEach(function (m, k) {
        var d = ((f.phase + k / n) % 1) * f.len, j = 1;
        while (j < P.length - 1 && L[j] < d) j++;
        m.position.copy(P[j - 1]).lerp(P[j], Math.max(0, Math.min(1, (d - L[j - 1]) / ((L[j] - L[j - 1]) || 1))));
      });
    };
    f.place();
    flows.push(f);
    if (flows.length > 1) return;
    var amt = 0;
    // the beads move with the engine's motion clock (frozen by M and reduced motion): one pass takes 6 s at full current
    motion.each(function (dt) { if (amt > 0) flows.forEach(function (x) { x.phase = (x.phase + dt * amt / 6) % 1; x.place(); }); });
    if (api.cue) api.cue('solar', function (v) {
      var sunA = Math.max(0, Math.min(1, v * 2)), shine = Math.max(0, Math.min(1, v)), cur = Math.max(0, Math.min(1, v - 1));
      amt = cur;
      flows.forEach(function (x) {
        x.rays.visible = sunA > 0; x.rays.material.opacity = 0.9 * sunA;
        x.glow.visible = shine > 0; x.glow.material.opacity = 0.32 * shine;
        x.group.visible = cur > 0; x.mat.opacity = 0.25 + 0.75 * cur;
        x.beads.forEach(function (m, k) { m.visible = cur >= 1 || k % 2 === 0; });
      });
    }, { rate: 1.2 });
  };
  var anchored = {};   // facts the camera needs about the content surfaces

  // ---------- the landmarks ----------
  var tries = {
    lighthouse: function (lm) {
      var b = new Builder(), i;
      for (i = 0; i < 6; i++) { var a = i / 6 * TAU + 0.4; b.rock(2.2 + (i % 3) * 0.8, Math.sin(a) * 6, 0.4, Math.cos(a) * 5.4, i % 2 ? C.rock : C.rockD); }
      for (i = 0; i < 4; i++) { var rb = 3.9 - i * 0.5; b.cyl(rb - 0.5, rb, 5.2, 0, 1 + i * 5.2, 0, i % 2 ? C.white : C.red, { seg: 20 }); }
      b.cyl(3.3, 3.0, 0.55, 0, 21.8, 0, C.redD, { seg: 20 });
      for (i = 0; i < 10; i++) { var q = i / 10 * TAU; b.cyl(0.1, 0.1, 1.2, Math.sin(q) * 3.1, 22.35, Math.cos(q) * 3.1, C.woodD, { seg: 6, nol: true }); }
      b.add(new THREE.TorusGeometry(3.1, 0.09, 6, 22), C.woodD, [0, 23.5, 0], [Math.PI / 2, 0, 0], 1, { nol: true });
      b.cyl(1.6, 1.7, 2.5, 0, 22.4, 0, C.lit, { seg: 14, lit: true });
      for (i = 0; i < 4; i++) { var q2 = i / 4 * TAU + 0.78; b.cyl(0.12, 0.12, 2.5, Math.sin(q2) * 1.72, 22.4, Math.cos(q2) * 1.72, C.glass, { seg: 6, nol: true }); }
      b.cone(2.5, 2.3, 0, 24.9, 0, C.red, { seg: 16 });
      b.sph(0.4, 0, 27.4, 0, C.redD, { nol: true });
      b.box(1.3, 2.3, 0.5, 0, 1.15 + 0.3, 3.7, C.woodD);
      cottageBits(b, 8.5, 0, 3, 5.6, 4.6, C.cream, C.roof);
      fence(b, 4.8, 7, 12.5, 7, 0);
      var g = place(b, lm);
      // two windows on the tower, one cottage window
      K(g, 'window', { lit: true, w: 0.7, h: 1.2, cols: 1, rows: 2 }, 0, 7.6, 3.12);
      K(g, 'window', { lit: true, w: 0.7, h: 1.2, cols: 1, rows: 2 }, 0, 13.6, 2.58);
      cottageWin(g, 8.5, 0, 3, 5.6, 4.6);
      K(g, 'lamp', { variant: 'path' }, 4.4, gy(lm, 4.4, 8.4), 8.4, 0).scale.setScalar(1.8);
      // the keeper, a little way from the tower door
      K(g, 'person', { pose: 'stand', seed: 23, shirt: '#46557a', pants: '#3a3f45', hair: '#b9b3a8', scale: 1.2 }, 2.8, gy(lm, 2.8, 6.2), 6.2, 28);
      zoneSign(g, lm, -4.6, 8.4, 18);
      // what the night pages talk about: a battery cabinet, a water tank on legs with its pipe, a backup generator
      var bat = K(g, 'battery', { level: 0.7 }, -9.5, gy(lm, -9.5, 6), 6, 8);
      var tnk = K(g, 'tank', { radius: 1.5, height: 2.8, legs: 2.6 }, -14, gy(lm, -14, -2) - 0.1, -2, 0);
      var gen = K(g, 'generator', { w: 1.9 }, -16.2, gy(lm, -16.2, 5.4), 5.4, 14);
      point('lantern', g, [0, 23.6, 0], 2.8);
      point('battery', bat, [0, 1.2, 0.8], 1.7);
      point('tank', tnk, [0, 4.0, 0], 2.2);
      point('generator', gen, [0, 0.9, 0], 1.3);
      var beam = sub(g, 0, 23.65, 0);
      var bm = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false });
      [1, -1].forEach(function (sg) {
        var cg = new THREE.ConeGeometry(5.0, 48, 18, 6, true); cg.rotateX(-Math.PI / 2); cg.translate(0, 0, 24);
        var pz = cg.attributes.position, cl = [];
        for (var vi = 0; vi < pz.count; vi++) { var f = Math.pow(Math.max(0, 1 - pz.getZ(vi) / 40), 1.4) * 0.13; cl.push(f * 1.0, f * 0.88, f * 0.6); }
        cg.setAttribute('color', new THREE.Float32BufferAttribute(cl, 3));
        var m = new THREE.Mesh(cg, bm); m.rotation.y = sg > 0 ? 0 : Math.PI; m.frustumCulled = false; beam.add(m);
      });
      glowAt(g, 0, 23.6, 0, 14);
      motion.spin(beam, { axis: 'y', speed: -0.6 });   // one sweep about every ten seconds
    },
    harbour: function (lm) {
      var b = new Builder(), i;
      for (i = 0; i < 22; i++) b.box(4.2, 0.28, 1.05, 0, 1.15, 1 - i * 1.15, i % 2 ? C.wood : 0xa57049, { nol: i % 3 !== 0 });
      b.box(0.25, 0.3, 24, 1.85, 0.9, -11, C.woodD, { nol: true }); b.box(0.25, 0.3, 24, -1.85, 0.9, -11, C.woodD, { nol: true });
      for (i = 0; i < 6; i++) { b.cyl(0.28, 0.28, 3.4, 2.2, -1.9, 0.5 - i * 4.8, C.woodD, { seg: 8 }); b.cyl(0.28, 0.28, 3.4, -2.2, -1.9, 0.5 - i * 4.8, C.woodD, { seg: 8 }); }
      var hz = 9, hy = gy(lm, 7.5, hz);
      b.box(6.4, 3.4, 5, 7.5, hy + 1.7, hz, C.cream);
      b.gable(7.6, 6.2, 2.7, 7.5, hy + 3.3, hz, C.teal);
      b.box(1.2, 2.2, 0.3, 5.9, hy + 1.1, hz - 2.55, C.woodD);
      b.box(2.2, 0.15, 1.8, 7.5, hy + 0.2, hz - 4.2, C.wood, { nol: true });
            b.box(1.5, 1.5, 1.5, 3.8, 1.9 + 0.75 - 0.0, 1.2, C.wood); b.box(1.2, 1.2, 1.2, 4.2, 3.2 + 0.1, 1.2, 0xc08a5c);
      b.cyl(0.65, 0.65, 1.3, 4.0, 1.3, -1.3, C.redD, { seg: 12 });
      b.cyl(0.65, 0.65, 1.3, -2.6, gy(lm, -2.6, 4.6), 4.6, C.woodD, { seg: 12 });
      // upturned rowboat on the beach
      b.add(G.sph, C.coral, [-7.4, gy(lm, -7.4, 5.5) + 0.2, 5.5], [0, 0.4, 0], [1.1, 0.8, 3.1]);
      var g = place(b, lm);
      K(g, 'window', { lit: true, w: 1.1, h: 1.0, cols: 2, rows: 2 }, 9.1, hy + 1.5, hz + 2.5);
      K(g, 'lamp', { variant: 'street', scale: 0.8 }, 2.1, 1.29, -22.4, 180);   // the pier lamp, its arm over the deck
      var bn = K(g, 'bench', { scale: 1.2 }, 1.0, 1.29, -9.0, 180);             // a man on a bench, looking out to sea
      void bn;
      K(g, 'person', { pose: 'sit', seat: 0.54, seed: 14, shirt: '#c9a24f', pants: '#3a3f45', scale: 1.2 }, 1.0, 1.29, -9.0, 180);
      point('jetty', g, [0, 1.6, -20], 3);
      var nx = -4.9, nz = 0.9;
      var nb = K(g, 'sign', { variant: 'post', surface: 'notice', w: 4.6, h: 1.6, fg: hx(C.ink), bg: '#f3e6c4' }, nx, gy(lm, nx, nz), nz, 0);
      void nb;
      anchored.notice = { lm: lm, sub: [-1.5, 2.5, -11.5, 14] };
      // sailing boat
      var bb = new Builder();
      var sh = new THREE.Shape(); sh.moveTo(-4.4, 1.5); sh.lineTo(-3.4, -0.2); sh.lineTo(3.2, -0.2); sh.lineTo(4.8, 1.3); sh.lineTo(-4.4, 1.5);
      var hull = new THREE.ExtrudeGeometry(sh, { depth: 2.6, bevelEnabled: false }); hull.translate(0, 0, -1.3); hull.rotateY(Math.PI / 2);
      bb.add(hull, C.red, [0, 0.1, 0]);
      bb.box(2.5, 0.2, 5.0, 0, 1.45, 0.5, C.cream, { nol: true });
      bb.cyl(0.12, 0.14, 7.5, 0, 1.4, -0.4, C.woodD, { seg: 8 });
      var sail = new THREE.Shape(); sail.moveTo(0, 0); sail.lineTo(0, 6.2); sail.lineTo(-3.6, 0); sail.lineTo(0, 0);
      var sg = new THREE.ExtrudeGeometry(sail, { depth: 0.08, bevelEnabled: false }); sg.rotateY(-Math.PI / 2);
      bb.add(sg, C.white, [0, 2.2, -0.35]);
      var fl = new THREE.Shape(); fl.moveTo(0, 0); fl.lineTo(0, 0.9); fl.lineTo(1.1, 0.45); fl.lineTo(0, 0);
      bb.add(new THREE.ExtrudeGeometry(fl, { depth: 0.05, bevelEnabled: false }).rotateY(-Math.PI / 2), C.coral, [0, 8.4, -0.4], null, 1, { nol: true });
      var boat = bb.build(S);
      var bw = worldOf(lm, -5.4, -13.5); boat.position.set(bw[0], 0.05, bw[1]); boat.rotation.y = lm.phi + 0.12;
      motion.bob(boat, { amp: 0.08, speed: 0.5 });
      motion.sway(boat, { axis: 'xz', amp: 0.02, speed: 0.4 });
    },
    windmill: function (lm) {
      var b = new Builder(), i;
      b.cyl(3.4, 5.2, 11, 0, 0, 0, C.cream, { seg: 20 });
      b.cyl(5.35, 5.5, 1.6, 0, 0, 0, C.woodD, { seg: 20 });
      b.cyl(4.0, 3.7, 0.6, 0, 11, 0, C.wood, { seg: 20 });
      b.cone(4.5, 4.4, 0, 11.4, 0, C.roof, { seg: 20 });
      b.sph(0.4, 0, 16, 0, C.woodD, { nol: true });
      b.box(1.7, 2.7, 0.5, 0, 1.35, 5.0, C.woodD);
      b.cyl(0.8, 0.8, 1.8, 0, 9.6, 3.6, C.woodD, { r: [Math.PI / 2, 0, 0], seg: 10 });
      for (i = 0; i < 4; i++) b.box(2.4, 0.5, 2.2, 5.6 + (i % 2) * 2.4, 0.25 + Math.floor(i / 2) * 0.5, 4 + (i >> 1) * 0.8, C.cream, { nol: true });
      for (i = 0; i < 5; i++) b.sph(0.85, -6.2 - (i % 2) * 1.6, 0.7, 3.5 - i * 1.1, C.cream, { s: [0.9, 0.8, 0.9], nol: true });
      for (i = 0; i < 5; i++) b.box(2.1, 0.45, 12, 11 + i * 2.5, 0.2, -2, i % 2 ? C.wheat : C.wheatD, { nol: true });
      fence(b, 9.5, 5, 22.5, 5, 0);
      // power lines from the near turbine to the mill: two poles and a few runs of wire
      var P1 = [-14.5, gy(lm, -14.5, 3.4) + 4.4, 3.4], P2 = [-9.5, gy(lm, -9.5, 3.4) + 4.4, 3.4];
      [P1, P2].forEach(function (q) {
        b.cyl(0.14, 0.18, q[1], q[0], 0, q[2], C.woodD, { seg: 6, nol: true });
        b.box(1.6, 0.14, 0.14, q[0], q[1] - 0.2, q[2], C.woodD, { nol: true });
      });
      wire(b, [-18.4, gy(lm, -18.4, 0.6) + 1.2, 0.6], [P1[0] - 0.7, P1[1] - 0.2, P1[2]]);
      wire(b, [P1[0] + 0.7, P1[1] - 0.2, P1[2]], [P2[0] - 0.7, P2[1] - 0.2, P2[2]]);
      wire(b, [P2[0] + 0.7, P2[1] - 0.2, P2[2]], [-5.2, gy(lm, -5.2, 4.6) + 2.2, 4.6]);
      var g = place(b, lm);
      K(g, 'window', { lit: true, w: 0.9, h: 1.3, cols: 1, rows: 2 }, 0, 5.95, 4.1);
      K(g, 'window', { lit: true, w: 0.8, h: 1.2, cols: 1, rows: 2 }, 0, 3.2, 4.5);
      // two wind turbines on the rise beside the mill; the near one carries the nameplate
      var T1 = { x: -19, z: 0, h: 7.5 }, T2 = { x: -27, z: -17, h: 9 };
      var t1 = K(g, 'turbine', { height: T1.h, blade: 3.0, plateW: 5.6, plateH: 2.1, plateY: 3.1, plateX: -2.8, plateZ: 1.4, surface: 'turbine', spin: -0.9 }, T1.x, gy(lm, T1.x, T1.z) - 0.1, T1.z, 0);
      K(g, 'turbine', { height: T2.h, blade: 4.4, plate: false, spin: -0.7 }, T2.x, gy(lm, T2.x, T2.z) - 0.1, T2.z, 10);
      point('rotor', t1.rotor, [0, 2.2, 0], 3.2);
      point('nacelle', t1, [0, T1.h + 0.2, -0.9], 1.8);
      point('wires', g, [P1[0] + 0.7, P1[1] - 0.2, P1[2]], 2.2);
      anchored.turbine = { lm: lm, hub: [T1.x, gy(lm, T1.x, T1.z) + T1.h, T1.z], h: T1.h };
      zoneSign(g, lm, 8.4, 9.4, -14);
      // the sails: wind turns them at a steady, unhurried pace
      var bl = new Builder();
      bl.cyl(0.7, 0.7, 0.9, 0, -0.3, 0, C.woodD, { r: [Math.PI / 2, 0, 0], seg: 10 });
      for (i = 0; i < 4; i++) {
        var a = i * Math.PI / 2;
        var cs = Math.cos(a), sn = Math.sin(a);
        bl.add(G.box, C.woodD, [-sn * 4.9, cs * 4.9, 0], [0, 0, a], [0.45, 9.6, 0.3]);
        bl.add(G.box, C.cream, [cs * 1.3 - sn * 5.5, sn * 1.3 + cs * 5.5, -0.05], [0, 0, a], [2.4, 5.4, 0.12]);
        bl.add(G.box, C.woodD, [cs * 1.3 - sn * 5.5, sn * 1.3 + cs * 5.5, 0.02], [0, 0, a], [0.12, 5.4, 0.16], { nol: true });
        bl.add(G.box, C.woodD, [cs * 1.3 - sn * 5.5, sn * 1.3 + cs * 5.5, 0.02], [0, 0, a], [2.4, 0.12, 0.16], { nol: true });
      }
      var blades = bl.build(g); blades.position.set(0, 9.6, 4.9);
      motion.spin(blades, { axis: 'z', speed: -0.45 });
    },
    solar: function (lm) {
      var b = new Builder(), i;
      // cable towards the island centre on two posts
      b.box(0.14, 0.14, 15, 6.7, 0.1, 6, 0x2a2f45, { nol: true });
      for (i = 0; i < 2; i++) { b.cyl(0.12, 0.14, 3.6, 6.7, 0, 3 + i * 6, C.woodD, { seg: 6, nol: true }); }
      // sunflowers
      for (i = 0; i < 6; i++) {
        var fx = 12.5 + (i % 3) * 1.1, fz = 3 + Math.floor(i / 3) * 1.6;
        b.cyl(0.05, 0.05, 1.3, fx, 0, fz, C.pine, { seg: 4, nol: true });
        for (var pt = 0; pt < 9; pt++) {   // petals round a dark face, turned to the camera side
          var pa = pt / 9 * TAU;
          b.add(G.sph, 0xf6c94a, [fx + Math.cos(pa) * 0.36, 1.45 + Math.sin(pa) * 0.36, fz + 0.1], [0, 0, pa], [0.24, 0.12, 0.05], { nol: true });
        }
        b.add(G.sph, 0x7a4f2e, [fx, 1.45, fz + 0.14], null, [0.24, 0.24, 0.1], { nol: true });
        b.add(G.sph, C.leaf, [fx + 0.2, 0.65, fz], [0, 0, 0.5], [0.26, 0.06, 0.12], { nol: true });
      }
      var g = place(b, lm);
      // eight panels on racks, the inverter and its cable come from the kit
      K(g, 'solarArray', { rows: 2, cols: 4, inverter: true, scale: 2 }, -2, 0.05, 0.2, 0);
      point('sunlight', g, [-2, 2.5, -3.5], 1.2);
      point('panel', g, [-3.7, 1.7, 0.4], 1.3);
      point('cable', g, [6.7, 0.3, 6], 1.0);
      point('inverter', g, [6.66, 1.7, -1.5], 1.2);
      point('panels', g, [-2, 1.7, -1.6], 6.5);
      point('plants', g, [13.6, 1.0, 3.8], 1.8);
      solarFlow(g);
      K(g, 'tree', { kind: 'round', height: 5.4, leaf: hx(C.leaf), leaf2: hx(C.leafL) }, -13, gy(lm, -13, -9) - 0.1, -9, 0);
      zoneSign(g, lm, -8.5, 9.5, 16);
    },
    tree: function (lm) {
      var b = new Builder(), i;
      b.cyl(0.9, 1.6, 7.5, 0, 0, 0, C.trunk, { seg: 10 });
      b.cyl(0.35, 0.55, 4.2, 2.3, 6.4, 0.3, C.trunk, { r: [0, 0, -1.15], seg: 8 });
      b.cyl(0.35, 0.55, 3.4, -1.8, 7, -0.6, C.trunk, { r: [0, 0, 1.0], seg: 8 });
      var blobs = [[0, 10.8, 0, 5.2, 0], [-3.9, 9.4, 1.2, 4.0, 1], [3.9, 9.7, -1.2, 4.1, 1], [0.4, 14, -0.4, 3.7, 0], [1.2, 8.8, 3.6, 3.3, 1], [-1.6, 12.6, 2.4, 3.2, 0], [-1.4, 9.2, -3.4, 3.4, 0]];
      blobs.forEach(function (o) { b.sph(o[3], o[0], o[1], o[2], o[4] ? C.leaf : C.leafL, { seg: 16 }); });
      var r2 = api.rnd(77);
      for (i = 0; i < 16; i++) {
        var a = r2() * TAU, e = (r2() - 0.2) * 1.0, bl = blobs[i % blobs.length], R = bl[3] * 1.0;
        b.sph(0.34, bl[0] + Math.cos(a) * Math.cos(e) * R, bl[1] + Math.sin(e) * R * 0.9 + 0.1, bl[2] + Math.sin(a) * Math.cos(e) * R, C.pink, { nol: true });
      }
      b.cyl(0.4, 0.4, 0.5, 5.4, 7.7, 0.4, C.woodD, { r: [0, 0, Math.PI / 2], seg: 8, nol: true });
      b.box(3.4, 0.1, 3.0, -2.4, 0.3, 6.2, C.coral, { nol: true });
      b.box(1.0, 0.1, 3.0, -2.4, 0.34, 6.2, C.white, { nol: true });
      var g = place(b, lm);
      K(g, 'bench', { scale: 1.8 }, -7, 0.9, 6.5, 32);
      K(g, 'lamp', { variant: 'street', scale: 0.6 }, 8.5, gy(lm, 8.5, 6.5), 6.5, 90);
      zoneSign(g, lm, 5, 9.5, -10);
      var sw = sub(g, 5.4, 7.6, 0.4), sb = new Builder();
      sb.cyl(0.05, 0.05, 5.6, -0.7, -5.6, 0, C.woodD, { seg: 5, nol: true }); sb.cyl(0.05, 0.05, 5.6, 0.7, -5.6, 0, C.woodD, { seg: 5, nol: true });
      sb.box(2.0, 0.2, 0.7, 0, -5.8, 0, C.coral);
      var swing = sb.build(sw);
      swing.rotation.set(0, Math.PI / 2, 0);
      motion.sway(sw, { axis: 'x', amp: 0.03, speed: 0.4 });
    },
    cottage: function (lm) {
      var b = new Builder(), i;
      cottageBits(b, 0, 0, 0, 8, 6, C.cream, C.roof);
      b.box(3.2, 3.0, 3.4, 5.6, 1.5, -1.2, C.white); b.gable(4.4, 4.2, 2.0, 5.6, 3, -1.2, C.teal);
      fence(b, -7, 6, 7, 6, 0); fence(b, -7, 6, -7, -3, 0); fence(b, 7, 6, 7, 3, 0);
      for (i = 0; i < 6; i++) {   // garden beds: soil, leaves, flower heads
        b.box(1.15, 0.3, 1.3, -4 + i * 1.4, 0.2, 4, 0x8a6246, { nol: true });
        for (var gb = 0; gb < 4; gb++) {
          var gx = -4.28 + i * 1.4 + (gb % 2) * 0.56, gz = 3.7 + (gb >> 1) * 0.6;
          b.sph(0.27, gx, 0.45, gz, gb % 3 ? C.leaf : C.leafL, { s: [0.29, 0.22, 0.29], nol: true });
          b.sph(0.14, gx, 0.7, gz, [C.pink, C.wheat, C.coral][i % 3], { nol: true });
        }
      }
      // a clothes line beside the garden
      var cly = gy(lm, -10, 3.5);
      b.cyl(0.08, 0.1, 2.9, -12.6, cly, 3.5, C.woodD, { seg: 6, nol: true }); b.cyl(0.08, 0.1, 2.9, -7.4, cly, 3.5, C.woodD, { seg: 6, nol: true });
      wire(b, [-12.6, cly + 2.75, 3.5], [-7.4, cly + 2.75, 3.5], 0.05, 0x6b5a48);
      [[-11.7, C.white], [-10.6, C.pink], [-9.4, C.teal], [-8.4, C.cream]].forEach(function (q) { b.box(0.8, 1.0, 0.06, q[0], cly + 2.2, 3.5, q[1], { nol: true }); });
      var g = place(b, lm);
      cottageWin(g, 0, 0, 0, 8, 6);
      K(g, 'window', { lit: true, w: 0.9, h: 0.9, cols: 2, rows: 2 }, 5.6, 1.2, -1.2 + 1.7);
      var cl = K(g, 'lamp', { variant: 'path' }, 4.5, gy(lm, 4.5, 7.2), 7.2, 0); cl.scale.setScalar(1.8);
      point('room', g, [1.6, 2.0, 3.1], 1.0);
      point('lamp', cl, [0, 1.3, 0], 0.8);
      point('walls', g, [-1.5, 4.9, 3.2], 1.8);
      point('washing', g, [-10, cly + 2.2, 3.5], 1.6);
      point('jobs', g, [5.6, 2.0, 0.6], 1.6);
      K(g, 'bench', { scale: 1.5 }, -3.5, gy(lm, -3.5, 8.6), 8.6, -10);
      zoneSign(g, lm, -6.5, 12, 14);
      walkers(g, lm, 11, 23, 7, 2);
    },
    camp: function (lm) {
      var b = new Builder(), i;
      [[-5, 0, 0.3, C.teal], [5.5, -2, -0.4, C.coral]].forEach(function (o) {
        b.add(G.cyl3, o[3], [o[0], 1.55, o[1]], [-Math.PI / 2, o[2], 0], [2.7, 5.4, 1.9]);
        b.add(G.box, C.glass, [o[0] + Math.sin(o[2]) * 2.7, 0.9, o[1] + Math.cos(o[2]) * 2.7], [0, o[2], 0], [1.1, 1.8, 0.1], { nol: true });
      });
      for (i = 0; i < 8; i++) { var a = i / 8 * TAU; b.rock(0.5, Math.sin(a) * 1.5, 0.2, 3.5 + Math.cos(a) * 1.5, C.rockD, { nol: true }); }
      b.add(G.box, C.woodD, [0.4, 0.3, 3.5], [0, 0.6, 0], [2.2, 0.3, 0.3], { nol: true });
      b.add(G.box, C.woodD, [0, 0.3, 3.6], [0, -0.7, 0], [2.0, 0.3, 0.3], { nol: true });
      b.cone(0.8, 2.0, 0, 0.3, 3.5, 0xf08a3c, { seg: 7, lit: true, nol: true });
      b.cyl(0.6, 0.6, 2.0, -3, 0, 6, C.trunk, { r: [0, 0, Math.PI / 2], seg: 10 });
      b.cyl(0.6, 0.6, 2.0, 3.6, 0, 6.5, C.trunk, { r: [0, 0.5, Math.PI / 2], seg: 10 });
      var g = place(b, lm); glowAt(g, 0, 1.2, 3.5, 9);
    },
    arch: function (lm) {
      var b = new Builder();
      b.add(new THREE.TorusGeometry(5, 1.7, 8, 16, Math.PI), C.rock, [0, 6, 0], null, [1, 1, 1.4]);
      b.rock(2.6, -5, 1.6, 0, C.rockD); b.rock(2.6, 5, 1.6, 0, C.rockD); b.rock(1.6, -7.4, 0.5, 2.5, C.rock); b.rock(1.4, 7.6, 0.5, -2, C.rock);
      b.cyl(0.12, 0.12, 4.2, 0, 11, 0, C.woodD, { seg: 6, nol: true });
      var fl = new THREE.Shape(); fl.moveTo(0, 0); fl.lineTo(0, 1.3); fl.lineTo(2.1, 0.65); fl.lineTo(0, 0);
      b.add(new THREE.ExtrudeGeometry(fl, { depth: 0.06, bevelEnabled: false }), C.coral, [0, 14, 0], null, 1, { nol: true });
      var g = place(b, lm);
      K(g, 'lamp', { variant: 'path' }, 0, 0.1, 3.2, 0).scale.setScalar(2.2);
    },
    observatory: function (lm) {
      var b = new Builder(), i;
      b.cyl(3.6, 4.0, 7, 0, 0, 0, C.white, { seg: 20 });
      b.cyl(3.9, 3.9, 0.5, 0, 7, 0, C.redD, { seg: 20 });
      b.add(new THREE.SphereGeometry(1, 20, 10, 0, TAU, 0, Math.PI / 2), C.teal, [0, 7.5, 0], null, 3.7);
      b.add(G.box, C.glass, [0, 9.4, 2.2], [0.55, 0, 0], [1.1, 4.0, 0.9], { nol: true });
      b.cyl(0.45, 0.55, 3.6, 0, 8.7, 3.2, C.woodD, { r: [1.0, 0, 0], seg: 10 });
      b.box(1.3, 2.3, 0.4, 0, 1.15, 4.0, C.woodD);
      for (i = 0; i < 5; i++) b.box(3, 0.4, 1.2, 0, 0.2 + i * 0.0, 4.6 + i * 1.2, C.stone, { nol: true });
      var g = place(b, lm);
      K(g, 'window', { lit: true, w: 0.8, h: 1.2, cols: 1, rows: 2 }, 0, 3.6, 3.6);
    }
  };
  LM.forEach(function (lm) { tries[lm.type](lm); });

  // ---------- scatter: trees (kit, instanced), bushes, flowers, rocks (merged) ----------
  (function () {
    var b = new Builder(), r = api.rnd(5), n, tries2 = 0, kept = [], pines = [], rounds = [];
    var free = function (x, z, m) {
      for (var i = 0; i < LM.length; i++) if (Math.hypot(x - LM[i].x, z - LM[i].z) < (LM[i].type === 'harbour' ? 26 : LM[i].type === 'solar' ? 32 : 22) + m) return false;
      for (var j = 0; j < LM.length; j++) if (segDist(x, z, 0, 0, LM[j].x, LM[j].z) < 3.2 + m * 0.5) return false;
      return Math.hypot(x, z) > 8;
    };
    var pick = function (minS) {
      for (var k = 0; k < 40; k++) {
        var th = r() * TAU, rr = Math.sqrt(r()) * (shore(th) - minS), x = Math.sin(th) * rr, z = Math.cos(th) * rr;
        if (shore(th) - rr > minS) return [x, z];
      }
      return null;
    };
    var trees = 0;
    while (trees < 32 && tries2++ < 600) {
      var p = pick(11); if (!p || !free(p[0], p[1], 1)) continue;
      var ok = true; kept.forEach(function (q) { if (Math.hypot(q[0] - p[0], q[1] - p[1]) < 5) ok = false; }); if (!ok) continue;
      kept.push(p); trees++;
      var y = H(p[0], p[1]) - 0.1, s = 0.65 + r() * 0.5, ry = r() * TAU;
      if (r() < 0.55) pines.push({ x: p[0], y: y, z: p[1], ry: ry, s: s });
      else rounds.push({ x: p[0], y: y, z: p[1], ry: ry, s: s });
    }
    if (kit) {
      var pg = kit.instanced('tree', { style: 'toon', kind: 'cone', height: 7.4, leaf: hx(C.pine), leaf2: hx(C.pineL) }, pines);
      var rg = kit.instanced('tree', { style: 'toon', kind: 'round', height: 5.6, leaf: hx(C.leaf), leaf2: hx(C.leafL) }, rounds);
      S.add(pg); S.add(rg);
    }
    for (n = 0, tries2 = 0; n < 24 && tries2++ < 300;) {
      var q = pick(8); if (!q || !free(q[0], q[1], 0)) continue; n++;
      b.sph(0.9 + r() * 0.5, q[0], H(q[0], q[1]) + 0.3, q[1], r() < 0.5 ? C.leaf : C.leafL, { s: [1.2, 0.8, 1.0] });
    }
    for (n = 0; n < 14; n++) {
      var th2 = r() * TAU, rr2 = shore(th2) - 1.5 - r() * 3.5, x2 = Math.sin(th2) * rr2, z2 = Math.cos(th2) * rr2;
      if (!free(x2, z2, -3)) continue;
      b.rock(0.5 + r() * 0.9, x2, H(x2, z2) + 0.15, z2, r() < 0.5 ? C.rock : C.rockD);
    }
    b.build(S);
  })();

  // ---------- grass tufts and flowers (instanced) ----------
  (function () {
    var r = api.rnd(31), M = new THREE.Matrix4(), q = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
    // triangles listed with both windings and normals pointing up, so a blade takes the light of the ground it stands on
    var leafGeo = function (tris, cols) {
      var P = [], N = [], K2 = [];
      tris.forEach(function (t, k) {
        [[0, 1, 2], [0, 2, 1]].forEach(function (o) { o.forEach(function (j) { P.push(t[j][0], t[j][1], t[j][2]); N.push(0, 1, 0); var v = cols[k][j]; K2.push(v[0], v[1], v[2]); }); });
      });
      var g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
      g.setAttribute('color', new THREE.Float32BufferAttribute(K2, 3)); return g;
    };
    var mat = new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: softRamp });
    var put = function (geo, list) {
      var m = new THREE.InstancedMesh(geo, mat, list.length);
      list.forEach(function (o, i) {
        q.setFromAxisAngle(UP, o.ry); M.compose(new THREE.Vector3(o.x, o.y, o.z), q, new THREE.Vector3(o.s, o.s * o.h, o.s));
        m.setMatrixAt(i, M); m.setColorAt(i, c.set(o.c));
      });
      m.frustumCulled = false; m.receiveShadow = true; m.userData.noCast = true; S.add(m);
    };
    // clear of paths, rock, the beach, and the wheat field and garden of the landmarks
    var ok = function (x, z) {
      if (shore(Math.atan2(x, z)) - Math.hypot(x, z) < 7.2 || mound(x, z)[1] > 0.12) return false;
      for (var i = 0; i < LM.length; i++) {
        var l = LM[i]; if (segDist(x, z, 0, 0, l.x, l.z) < 2.2) return false;
        var dx = x - l.x, dz = z - l.z, cs = Math.cos(l.phi), sn = Math.sin(l.phi), lx = dx * cs - dz * sn, lz = dx * sn + dz * cs;
        if (l.type === 'windmill' && (Math.hypot(lx, lz) < 6 || (lx > 9 && lx < 23.5 && lz > -9 && lz < 5.5))) return false;
        if (l.type === 'cottage' && Math.abs(lx) < 7.6 && lz > -4 && lz < 6.4) return false;
        if (l.type === 'solar' && Math.abs(lx + 2) < 7.5 && Math.abs(lz + 1) < 4) return false;
      }
      return true;
    };
    var spot = function () { var th = r() * TAU, rr = Math.sqrt(r()) * (shore(th) - 7); return [Math.sin(th) * rr, Math.cos(th) * rr]; };
    var lo = [0.86, 0.9, 0.86], hi = [1.16, 1.14, 1.0];
    var tuft = leafGeo([
      [[-0.09, 0, 0], [0.09, 0, 0], [0.03, 0.95, 0.06]], [[-0.24, 0, 0.05], [-0.08, 0, 0.02], [-0.42, 0.66, 0.1]], [[0.07, 0, -0.02], [0.23, 0, 0.03], [0.43, 0.72, -0.08]],
      [[0, 0, -0.22], [0.02, 0, -0.06], [0.08, 0.6, -0.4]]
    ], [[lo, lo, hi], [lo, lo, hi], [lo, lo, hi], [lo, lo, hi]]);
    var list = [], k, g, p;
    for (k = 0; k < 900; k++) {   // in clumps: a few tufts together, then bare grass
      g = spot(); var m2 = 2 + (r() * 6 | 0);
      for (var j = 0; j < m2; j++) {
        p = [g[0] + (r() - 0.5) * 3.2, g[1] + (r() - 0.5) * 3.2]; if (!ok(p[0], p[1])) continue;
        list.push({ x: p[0], y: H(p[0], p[1]) - 0.04, z: p[1], ry: r() * TAU, s: 0.6 + r() * 0.5, h: 0.75 + r() * 0.5, c: [0x74a65f, 0x7db066, 0x6b9d58][r() * 3 | 0] });
      }
    }
    put(tuft, list);
    // a flower: stem, five petals tilted a little to the light, a yellow heart
    var tr = [[[-0.03, 0, 0], [0.03, 0, 0], [0, 0.7, 0]], [[0, 0, -0.03], [0, 0, 0.03], [0, 0.7, 0]]], gr = [0.42, 0.6, 0.34], col = [[gr, gr, gr], [gr, gr, gr]], w1 = [1, 1, 1], w2 = [0.82, 0.8, 0.84], ye = [1.0, 0.8, 0.3];
    for (k = 0; k < 5; k++) {
      var a = k / 5 * TAU, a1 = a - 0.42, a2 = a + 0.42, pt = function (an, d, y) { return [Math.sin(an) * d, y, Math.cos(an) * d]; };
      tr.push([[0, 0.68, 0], pt(a1, 0.27, 0.78), pt(a2, 0.27, 0.78)], [pt(a1, 0.27, 0.78), pt(a, 0.4, 0.8), pt(a2, 0.27, 0.78)]); col.push([w2, w1, w1], [w1, w1, w1]);
      tr.push([[0, 0.83, 0], pt(a, 0.11, 0.79), pt(a + TAU / 5, 0.11, 0.79)]); col.push([ye, ye, ye]);
    }
    var fl = [];
    for (k = 0; k < 95; k++) {
      g = spot(); var fc = [C.white, C.pink, 0xf6d56b, 0xb9a4e6][r() * 4 | 0], m3 = 2 + (r() * 5 | 0);
      for (j = 0; j < m3; j++) {
        p = [g[0] + (r() - 0.5) * 3.6, g[1] + (r() - 0.5) * 3.6]; if (!ok(p[0], p[1])) continue;
        fl.push({ x: p[0], y: H(p[0], p[1]) - 0.03, z: p[1], ry: r() * TAU, s: 0.75 + r() * 0.45, h: 0.8 + r() * 0.4, c: fc });
      }
    }
    put(leafGeo(tr, col), fl);
  })();

  // ---------- far islands: hazy silhouettes that give the sea a distance ----------
  (function () {
    var r = api.rnd(17), b = new Builder();
    for (var i = 0; i < 9; i++) {
      var th = i / 9 * TAU + r() * 0.4, d = 1300 + r() * 1100, w = 90 + r() * 130, near = 1 - (d - 1300) / 1100;
      var c = new THREE.Color(0x9a7c9f).lerp(new THREE.Color(0x6f6a97), near);
      for (var k = 0; k < 3; k++) {
        var a = th + (k - 1) * w / d * 0.8, h = w * (k === 1 ? 0.34 : 0.2) * (0.8 + r() * 0.4);
        b.sph(1, Math.sin(a) * (d + k * 30), -h * 0.12, Math.cos(a) * (d + k * 30), c.getHex(), { s: [w * 0.75, h, w * 0.75], lit: true, nol: true });
      }
    }
    b.build(S).children.forEach(function (m) { m.material = m.material.clone(); m.material.fog = false; });
  })();

  // ---------- clouds: each rides a pivot at the island centre that turns very slowly ----------
  (function () {
    var r = api.rnd(9), geo = new THREE.SphereGeometry(1, 28, 18);
    // three flat tones by the way the surface faces: lit top, pale side, mauve belly. No outline: a soft thing has none
    var mat = new THREE.ShaderMaterial({
      vertexShader: 'varying vec3 vN; varying float vH; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vN = normalize(mat3(modelMatrix) * normal); vH = position.y; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: [
        'varying vec3 vN; varying float vH;',
        'void main(){ float l = dot(normalize(vN), normalize(vec3(0.3, 0.9, 0.25))) * 0.7 + clamp(vH, 0.0, 1.2) * 0.45;',
        ' vec3 c = mix(vec3(0.66,0.54,0.70), vec3(0.86,0.70,0.76), smoothstep(-0.02, 0.06, l));',
        ' c = mix(c, vec3(0.98,0.86,0.82), smoothstep(0.62, 0.69, l));',
        ' gl_FragColor = vec4(c, 1.0); }'].join('\n')
    });
    for (var i = 0; i < 9; i++) {
      var base = 46 + r() * 34, n = 5 + (r() * 3 | 0), P = [], N = [], I = [], x = 0;
      var peak = 0.3 + r() * 0.4, gp = geo.attributes.position;   // the tallest puff sits off centre
      for (var k = 0; k < n; k++) {
        var t = (k + 0.5) / n, near = Math.max(0, 1 - Math.abs(t - peak) * 1.7);
        var R = base * (0.3 + 0.85 * near * near) * (0.8 + r() * 0.4), off = P.length / 3, z = (r() - 0.5) * base * 0.5;
        x += R * 0.55;
        for (var v = 0; v < gp.count; v++) {   // flat belly: everything under the base line is pressed onto it
          var py = gp.getY(v) * R * 0.8 + R * 0.3, flat = py < 0;
          P.push((x + gp.getX(v) * R) / base, Math.max(py, py * 0.08) / base, (z + gp.getZ(v) * R * 0.8) / base);
          N.push(flat ? 0 : gp.getX(v), flat ? -1 : gp.getY(v), flat ? 0 : gp.getZ(v));
        }
        for (v = 0; v < geo.index.count; v++) I.push(geo.index.getX(v) + off);
        x += R * 0.55;
      }
      var cg = new THREE.BufferGeometry();
      cg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); cg.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); cg.setIndex(I);
      var g = new THREE.Mesh(cg, mat); g.frustumCulled = false; g.scale.setScalar(base);
      var th = (i / 9) * TAU + r() * 0.5, rr = 1100 + r() * 700, y = 130 + r() * 190;   // far out: never between the camera and the island
      var piv = new THREE.Group(), wrap = new THREE.Group(); S.add(piv); piv.add(wrap); wrap.add(g); g.position.set(-x / 2, 0, 0);
      wrap.position.set(Math.sin(th) * rr, y, Math.cos(th) * rr); wrap.rotation.y = th + Math.PI;
      motion.spin(piv, { axis: 'y', speed: (0.001 + r() * 0.001) * (i % 2 ? 1 : -1) });
    }
  })();

  // everything solid throws a shadow; light, glass, outlines and the ground cover do not
  S.traverse(function (o) {
    var m = o.material;
    if (o.isMesh && m && m.isMeshToonMaterial && m !== groundMat && !m.transparent && !o.userData.noCast) o.castShadow = true;
  });
  var shadowT = 1;

  // ---------- camera ----------
  // Each view: yaw (relative to the landmark's facing), d, ty, pitch, optional tx/tz/fx, and `sub` = [x, y, z, r], the
  // subject in the landmark's local frame. r is the whole landmark (about 4.2 r = d puts it at a quarter of the frame).
  var VIEWS = {
    lighthouse: [{ yaw: 28, d: 66, ty: 12, pitch: 11, sub: [0, 14, 2, 15.5] }, { yaw: -32, d: 46, ty: 19, pitch: 8, fx: 0.87, sub: [0, 19, 0, 11] }],
    harbour: [{ yaw: 108, d: 60, ty: 2.5, pitch: 21, tz: -7, sub: [-1.5, 2.5, -11.5, 14] }, { yaw: 35, d: 40, ty: 2, pitch: 13, tx: -5.4, tz: -13.5, sub: [-3, 2.5, -11.5, 9.5] }],
    windmill: [{ yaw: 22, d: 74, ty: 8.5, pitch: 12, tx: -6, sub: [-9, 9, 0, 17.5] }, { yaw: 32, d: 42, ty: 9.5, pitch: 8, sub: [0, 9, 4, 10] }],
    solar: [{ yaw: 22, d: 40, ty: 3, pitch: 14, tx: 1.2, fx: 0.76, sub: [-1.5, 2.2, -1.5, 9.5] }, { yaw: -26, d: 40, ty: 2.5, pitch: 17, tx: 1.2, fx: 0.79, sub: [-1.5, 2.2, -1.5, 9.5] }],
    tree: [{ yaw: 28, d: 56, ty: 8.5, pitch: 10, tx: 0, sub: [0, 9, 0, 13] }, { yaw: -15, d: 30, ty: 4.5, pitch: 8, tx: 3, sub: [2, 5, 2, 7] }],
    cottage: [{ yaw: 25, d: 36, ty: 3.5, pitch: 12, sub: [1, 3.2, 0, 8.5] }, { yaw: -28, d: 30, ty: 3, pitch: 9, sub: [1, 3, 0, 7.5] }],
    camp: [{ yaw: 20, d: 40, ty: 2.5, pitch: 14, sub: [0, 1.5, 2, 8] }, { yaw: -30, d: 26, ty: 2, pitch: 10, sub: [0, 1.5, 2, 6] }],
    arch: [{ yaw: 18, d: 48, ty: 6, pitch: 8, sub: [0, 6, 0, 10] }, { yaw: -26, d: 30, ty: 5.5, pitch: 6, sub: [0, 6, 0, 7] }],
    observatory: [{ yaw: 25, d: 52, ty: 6.5, pitch: 11, sub: [0, 6, 2, 11] }, { yaw: -28, d: 30, ty: 8, pitch: 8, sub: [0, 8, 2, 6.5] }]
  };
  var subjectOf = function (lm, s) { var w = worldOf(lm, s[0], s[2]); return { x: w[0], y: lm.y + s[1], z: w[1], r: s[3] }; };
  // pages that put their content on a surface: the engine's own shot fills the frame with the surface, and a
  // nameplate on a turbine that big hides the turbine; pull back so both read
  var surfaceView = function (at) {
    var a = at.auto, n = at.surface, A = anchored[n];
    if (!a || !A) return null;
    var base = Object.assign({}, a, { surface: n });
    if (n === 'turbine') {
      var hub = worldOf(A.lm, A.hub[0], A.hub[2]);
      return Object.assign(base, { y: a.y + 1.9, d: a.d * 1.62, yaw: a.yaw - 18, pitch: -5, fx: 0.62,
        subject: { x: hub[0], y: A.lm.y + A.hub[1] - 2, z: hub[1], r: 6 } });
    }
    if (n === 'notice') return Object.assign(base, { d: a.d * 1.2, yaw: a.yaw - 32, pitch: 9, fx: 0.38, subject: subjectOf(A.lm, A.sub) });
    return null;
  };
  var view = function (at) {
    var fx = 0.76;
    if (at && at.surface) { var sv = surfaceView(at); return sv || Object.assign({}, at.auto, { surface: at.surface }); }
    if (at && at.points && at.zone >= 0 && LM[at.zone]) {   // callout page: the engine frames the points; the scene gives the angle
      var pl = LM[at.zone], pv = VIEWS[pl.type][at.slot % VIEWS[pl.type].length];
      return { yaw: pl.phi / D2R + pv.yaw + Math.floor(at.slot / VIEWS[pl.type].length) * 40, pitch: pv.pitch };
    }
    if (!at || at.kind === 'cover') return { x: 0, y: 4, z: 0, d: 200, yaw: 22, pitch: 13, fx: 0.79, subject: { x: 0, y: 6, z: 0, r: 55 } };
    if (at.kind === 'end') return { x: 0, y: 6, z: 0, d: 200, yaw: 218, pitch: 9, fx: 0.79, subject: { x: 0, y: 6, z: 0, r: 55 } };
    if (at.zone < 0 || !LM[at.zone]) return { x: 0, y: 3, z: 0, d: 150, yaw: 70, pitch: 20, fx: fx };
    var lm = LM[at.zone], vs = VIEWS[lm.type], v = vs[at.slot % vs.length];
    var lap = Math.floor(at.slot / vs.length);
    var yaw = lm.phi / D2R + v.yaw + lap * 40;
    var lx = (v.tx || 0), lz = (v.tz || 0), w = worldOf(lm, lx, lz);
    return { x: w[0], y: lm.y + v.ty, z: w[1], d: v.d * (1 + lap * 0.15), yaw: yaw, pitch: v.pitch, fx: v.fx || fx, subject: subjectOf(lm, v.sub) };
  };

  return {
    view: view,
    tick: function (dt, t) {
      seaMat.uniforms.uTime.value = t;
      shadowT += dt; if (shadowT > 1 / 30) { shadowT = 0; renderer.shadowMap.needsUpdate = true; }
      var sz = renderer.getDrawingBufferSize(new THREE.Vector2());
      outU.uRes.value.copy(sz);
      outU.uPx.value = 1.9 * renderer.getPixelRatio();
      return false;
    }
  };
};
