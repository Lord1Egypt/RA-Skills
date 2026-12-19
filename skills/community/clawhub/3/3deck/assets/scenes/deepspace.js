/* 3deck scene: deep space (深空).
 *
 * A voyage route runs through the dark. Each zone is one body on it: a ringed planet, a nebula-wrapped star,
 * a ring station, an asteroid field cut by the route line (then the sequence repeats if there are more zones).
 * The pages of a zone drift the camera across its landmark. Cover: the first planet at right; end: the last
 * body seen from behind, the route running back into the dark.
 * Zone marks (zones[k].mark in the config) choose the landmark; with no or an unknown mark the cycle
 * ringed planet, star, station, asteroid field is used by zone index. Marks:
 *   moon       cratered grey moon with a small lander, and a lunar outpost (kit window, screen and lamps, an astronaut on EVA)
 *   mars       rust-red planet with a thin atmosphere, a rover on the surface and an orbiter
 *   asteroids  asteroid field cut by the route, three small sample probes among the rocks (alias: field)
 *   ringed     ringed gas giant with a dish probe and a three-wing orbiter (alias: planet)
 *   deep       a lone dish probe with its gold record, against a faint nebula and a distant star
 *   star       nebula-wrapped star;  station: ring station
 * Everything is procedural: shaders for nebula, planet, rings and cloud shells; lines and glow sprites elsewhere.
 * Motion is only api.motion (planet spin, orbits, ring-node, pulses, the probes' sway) and kit.walkPath
 * (the astronaut); tick keeps just the sky following the camera.
 * Points (api.point, when the engine has it): see POINTS below; the deck's data-at names them.
 */
window.D3SCENE = function (THREE, api) {
  var S = api.scene, L = api.look;
  var Z = Math.max(1, api.zones.length);
  var rnd = api.rnd(20261208);
  var V3 = THREE.Vector3;
  var C = function (h, k) { var c = new THREE.Color(h); if (k != null) c.multiplyScalar(k); return c; };
  var LIGHT = new V3(-0.42, 0.36, 0.83).normalize();   // the one sun, shared by every body
  var GAP = 950;
  var SIZE = { planet: 175, star: 140, station: 110, field: 210 };
  var TYPES = ['planet', 'star', 'station', 'field'];
  var ALIAS = { ringed: 'planet', planet: 'planet', star: 'star', station: 'station', asteroids: 'field', field: 'field', moon: 'moon', mars: 'mars', deep: 'deep' };
  var typeOf = function (z) {
    var m = api.zones[z] && api.zones[z].mark;
    return (m && ALIAS[m]) || TYPES[z % 4];
  };

  var NOISE = [
    'float h31(vec3 p){p=fract(p*0.3183099+.1);p*=17.0;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}',
    'float vn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);',
    ' return mix(mix(mix(h31(i),h31(i+vec3(1.,0.,0.)),f.x),mix(h31(i+vec3(0.,1.,0.)),h31(i+vec3(1.,1.,0.)),f.x),f.y),',
    '  mix(mix(h31(i+vec3(0.,0.,1.)),h31(i+vec3(1.,0.,1.)),f.x),mix(h31(i+vec3(0.,1.,1.)),h31(i+vec3(1.,1.,1.)),f.x),f.y),f.z);}',
    'float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+vec3(1.7,9.2,3.1);a*=.5;}return s;}'
  ].join('\n');
  var shader = function (u, vs, fs, o) {
    return new THREE.ShaderMaterial(Object.assign({ uniforms: u, vertexShader: vs, fragmentShader: NOISE + '\n' + fs, fog: false }, o || {}));
  };
  var additive = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };
  var VS_W = 'varying vec3 vL; varying vec3 vN; varying vec3 vW;\nvoid main(){ vL=position; vN=normalize(mat3(modelMatrix)*normal); vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }';

  // ---------- route: anchors, then the spline through them ----------
  var anchor = function (z) { return new V3(Math.sin(z * 1.1) * 260, Math.cos(z * 0.9 + 1) * 90, -z * GAP); };
  var passOff = { planet: [-120, -34, 60], star: [120, 20, 40], station: [-100, 12, 50], field: [0, 0, 0], moon: [-90, -20, 50], mars: [100, 14, 50], deep: [-60, 10, 30] };
  var pts = [anchor(0).add(new V3(-420, 110, 900))];
  for (var z0 = 0; z0 < Z; z0++) { var o = passOff[typeOf(z0)]; pts.push(anchor(z0).add(new V3(o[0], o[1], o[2]))); }
  pts.push(anchor(Z - 1).add(new V3(160, 30, -1100)));
  var curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.5);
  var NP = pts.length - 1;

  // ---------- sky: nebula sphere + stars, both follow the camera ----------
  var sky = new THREE.Group(); S.add(sky);
  var nebula = shader({ cA: { value: C(L.accent, 0.22) }, cB: { value: C(L.accent2, 0.2) } },
    'varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    [
      'varying vec3 vP; uniform vec3 cA; uniform vec3 cB;',
      'void main(){',
      ' vec3 d=normalize(vP);',
      ' vec3 gp=normalize(vec3(0.25,1.,-0.35));',
      ' float band=exp(-pow(abs(dot(d,gp))*2.6,2.));',
      ' float n=fbm(d*2.4+vec3(3.1,0.,1.4)); float m=fbm(d*5.5+vec3(8.,2.,5.)+n*1.5);',
      ' float dens=smoothstep(0.42,0.85,n*0.7+m*0.5)*(0.25+0.75*band);',
      ' float warm=smoothstep(0.45,0.8,fbm(d*1.7+vec3(20.,4.,7.)));',
      ' vec3 col=mix(cA,cB,warm*0.6)*dens;',
      ' col+=cA*0.08*band*m;',
      ' gl_FragColor=vec4(col*0.55,1.);',
      '}'
    ].join('\n'), { side: THREE.BackSide, depthWrite: false, depthTest: false });
  var dome = new THREE.Mesh(new THREE.SphereGeometry(15000, 48, 32), nebula);
  dome.renderOrder = -10; dome.frustumCulled = false; sky.add(dome);

  var starArr = function (n, rad, bandBias) {
    var p = [], c = [];
    for (var i = 0; i < n; i++) {
      var u = rnd() * 2 - 1, t = rnd() * Math.PI * 2, r = Math.sqrt(1 - u * u);
      var v = new V3(r * Math.cos(t), u, r * Math.sin(t));
      if (bandBias && rnd() < bandBias) { v.y *= 0.25; v.normalize(); }
      p.push(v.x * rad, v.y * rad, v.z * rad);
      var b = Math.pow(rnd(), 3) * 0.8 + 0.12, w = rnd();
      var col = w < 0.2 ? [1, 0.82, 0.62] : w < 0.45 ? [0.7, 0.85, 1] : [1, 1, 1];
      c.push(col[0] * b, col[1] * b, col[2] * b);
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
    return g;
  };
  var stars = new THREE.Points(starArr(2600, 14000, 0.45), new THREE.PointsMaterial({ size: 1.7, sizeAttenuation: false, vertexColors: true, fog: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  stars.frustumCulled = false; sky.add(stars);

  // dust near the route: gives parallax while the camera travels
  (function () {
    var p = [], c = [], n = 1800;
    for (var i = 0; i < n; i++) {
      var q = curve.getPoint(rnd()), b = 0.15 + rnd() * 0.35;
      var s = 150 + rnd() * 500, a = rnd() * 6.283, h = (rnd() - 0.5) * 2;
      p.push(q.x + Math.cos(a) * s, q.y + h * s * 0.4, q.z + Math.sin(a) * s);
      c.push(b * 0.7, b * 0.85, b);
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
    S.add(new THREE.Points(g, new THREE.PointsMaterial({ size: 1.4, sizeAttenuation: false, vertexColors: true, fog: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })));
  })();

  // lights for the few solid bodies (stations, rocks)
  var sun = new THREE.DirectionalLight(0xffffff, 1.5); sun.position.copy(LIGHT).multiplyScalar(1000); S.add(sun);
  S.add(new THREE.AmbientLight(0x1b2736, 1.0));

  // ---------- the route line ----------
  var routeBits = new THREE.Group(); S.add(routeBits);
  var samp = curve.getSpacedPoints(Math.round(NP * 260));
  var lg = new THREE.BufferGeometry().setFromPoints(samp);
  routeBits.add(new THREE.Line(lg, api.lineMat(L.accent, 0.85)));
  routeBits.add(new THREE.Mesh(new THREE.TubeGeometry(curve, Math.round(NP * 140), 0.9, 6, false), new THREE.MeshBasicMaterial(Object.assign({ color: L.accent, opacity: 0.12, fog: false }, additive))));
  (function () {  // tick marks every 40 units, a longer one every fifth
    var tk = [], len = curve.getLength(), n = Math.floor(len / 40);
    for (var i = 0; i < n; i++) {
      var u = i / n, p = curve.getPointAt(u), t = curve.getTangentAt(u);
      var sd = new V3().crossVectors(t, new V3(0, 1, 0)).normalize(), k = i % 5 === 0 ? 5 : 2.2;
      tk.push(p.x - sd.x * k, p.y - sd.y * k, p.z - sd.z * k, p.x + sd.x * k, p.y + sd.y * k, p.z + sd.z * k);
    }
    routeBits.add(api.segments(tk, api.lineMat(L.accent, 0.4)));
  })();

  // ---------- landmarks ----------
  var MOT = api.motion, kit = api.kit;
  if (kit) kit.style = 'glow';
  var POINTS = [];   // names registered for the deck's data-at callouts
  var point = function (name, obj, at, r) {
    POINTS.push(name);
    if (api.point) api.point(name, obj, { at: at, r: r || 12 });
  };
  var onSphere = function (R, x, y, z) { var v = new V3(x, y, z).normalize().multiplyScalar(R * 1.03); return [v.x, v.y, v.z]; };
  // gentle brightness only: every halo that breathes goes through pulse (amp <= 0.15, period >= 3 s)
  var breathe = function (sprite, period, amp) { MOT.pulse(sprite.material, { amp: amp || 0.12, period: period || 5 }); return sprite; };
  var lineOf = function (mesh, color, op) {
    var e = new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry, 20), api.lineMat(color, op == null ? 0.6 : op));
    mesh.add(e); return e;
  };
  var HULL = new THREE.MeshLambertMaterial({ color: '#3a424b', flatShading: true });
  var GOLD = new THREE.MeshLambertMaterial({ color: '#8a7550', flatShading: true });
  var CELL = new THREE.MeshBasicMaterial({ color: '#0a1b2c', transparent: true, opacity: 0.78, side: THREE.DoubleSide, depthWrite: false, fog: false });
  var part = function (parent, geo, mat, x, y, z, edge) {
    var m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); parent.add(m);
    if (edge) lineOf(m, edge, 0.55);
    return m;
  };
  // a flat solar wing: dark cells, a grid, a bright outline. Lies in the xz plane, reaching along +x from its root.
  var wing = function (parent, len, wid, x, y, z, ry) {
    var w = new THREE.Group(); w.position.set(x, y, z); if (ry) w.rotation.y = ry; parent.add(w);
    var back = new THREE.Mesh(new THREE.PlaneGeometry(len, wid), CELL); back.rotation.x = -Math.PI / 2; back.position.x = len / 2; w.add(back);
    var g = [], i, nx = Math.max(2, Math.round(len / 3)), nz = Math.max(2, Math.round(wid / 3));
    for (i = 0; i <= nx; i++) g.push(len * i / nx, 0, -wid / 2, len * i / nx, 0, wid / 2);
    for (i = 0; i <= nz; i++) g.push(0, 0, -wid / 2 + wid * i / nz, len, 0, -wid / 2 + wid * i / nz);
    w.add(api.segments(g, api.lineMat(L.accent, 0.5)));
    w.add(api.segments([0, 0, -wid / 2, len, 0, -wid / 2, len, 0, -wid / 2, len, 0, wid / 2, len, 0, wid / 2, 0, 0, wid / 2, 0, 0, wid / 2, 0, 0, -wid / 2], api.lineMat('#bfe9ff', 0.85)));
    return w;
  };
  var dishCap = function (parent, R, ang, z, rimCol) {   // a shallow dish, concave side toward +z
    var d = new THREE.Mesh(new THREE.SphereGeometry(R, 40, 6, 0, Math.PI * 2, 0, ang), new THREE.MeshLambertMaterial({ color: '#6f7a85', side: THREE.DoubleSide }));
    d.rotation.x = -Math.PI / 2; d.position.z = z; parent.add(d);
    var rr = R * Math.sin(ang), rz = z - R * Math.cos(ang), a = [], i;
    for (i = 0; i < 40; i++) { var a0 = i / 40 * 6.2832, a1 = (i + 1) / 40 * 6.2832; a.push(Math.cos(a0) * rr, Math.sin(a0) * rr, rz, Math.cos(a1) * rr, Math.sin(a1) * rr, rz); }
    parent.add(api.segments(a, api.lineMat(rimCol || '#dff1ff', 0.8)));
    return d;
  };
  // a small orbiter or sampler: hexagonal or boxy bus, solar wings, an optional dish, horn or arm. About 24 units across.
  //   o: { wings: 2|3, len, wid, dish, horn, arm }
  var wingProbe = function (o) {
    var g = new THREE.Group(), n = o.wings || 2, len = o.len || 11, wid = o.wid || 4;
    if (n === 3) part(g, new THREE.CylinderGeometry(3.3, 3.3, 4, 6), HULL, 0, 0, 0, L.accent).rotation.x = Math.PI / 2;
    else part(g, new THREE.BoxGeometry(4.4, 3.6, 4.4), HULL, 0, 0, 0, L.accent);
    for (var i = 0; i < n; i++) {
      var a = n === 3 ? i * 2.0944 + 1.57 : i * Math.PI, hub = new THREE.Group(); hub.rotation.z = a; g.add(hub);
      var root = n === 3 ? 3.3 : 2.4;
      hub.add(api.segments([root, 0, 0, root + 1.6, 0, 0], api.lineMat('#dfeaf5', 0.8)));
      wing(hub, len, wid, root + 1.6, 0, 0, 0);
    }
    if (o.dish) dishCap(g, o.dish * 3, 0.5, 2.8 + o.dish);
    if (o.horn) { var h = part(g, new THREE.CylinderGeometry(0.5, 1.5, 3.4, 8), GOLD, 0, 0, -4, L.accent2); h.rotation.x = Math.PI / 2; }
    if (o.arm) g.add(api.segments([0, -1.8, 1, 0, -5, 3, 0, -5, 3, 1.2, -6.4, 4.6], api.lineMat('#dfeaf5', 0.85)));
    var lamp = api.glow(L.accent2, 6, 0.8); lamp.position.set(0, 0, 3.2); g.add(lamp); breathe(lamp, 5.5);
    return g;
  };
  // a six-wheeled rover about 8 units long
  var rover = function () {
    var g = new THREE.Group();
    part(g, new THREE.BoxGeometry(6, 1.3, 8), HULL, 0, 2.3, 0, L.accent);
    part(g, new THREE.BoxGeometry(4.4, 0.5, 5), CELL, 0, 3.1, -0.4, null);   // the deck's solar cells
    var wl = [];
    [-1, 1].forEach(function (s) {
      [-3.3, 0, 3.3].forEach(function (z) {
        var w = part(g, new THREE.CylinderGeometry(1.15, 1.15, 1, 10), new THREE.MeshLambertMaterial({ color: '#2a2f35', flatShading: true }), s * 3.9, 1.15, z, '#dfeaf5');
        w.rotation.z = Math.PI / 2;
        wl.push(s * 3.4, 1.4, z, s * 3, 2.3, z * 0.7);
      });
    });
    g.add(api.segments(wl, api.lineMat('#dfeaf5', 0.7)));
    g.add(api.segments([1.8, 3.1, 3, 1.8, 7.4, 3], api.lineMat('#dfeaf5', 0.9)));   // mast
    part(g, new THREE.BoxGeometry(2.2, 1, 1), HULL, 1.8, 7.8, 3, L.accent);        // camera head
    g.add(api.segments([-1.2, 1.9, 4.1, -1.2, 1.6, 6.2, -1.2, 1.6, 6.2, 0.2, 1.1, 7.2], api.lineMat(L.accent2, 0.85)));   // arm
    var cm = part(g, new THREE.CylinderGeometry(0.7, 0.7, 2, 8), GOLD, 0, 3.3, -4.4, L.accent2); cm.rotation.x = 1.2;
    var l = api.glow(L.accent, 5, 0.8); l.position.set(1.8, 8.6, 3); g.add(l); breathe(l, 5);
    return g;
  };
  // a Voyager-like probe: ten-sided bus, a big dish, booms and a power source on a boom. About 90 units across.
  var voyager = function () {
    var pr = new THREE.Group();
    var bus = part(pr, new THREE.CylinderGeometry(5, 5, 4, 10), HULL, 0, 0, 0, L.accent); bus.rotation.x = Math.PI / 2;
    dishCap(pr, 40, 0.45, 43);
    pr.add(api.segments([0, 0, 0, 0, 0, 22, 0, 0, 22, 2.2, 0, 22, 0, 0, 22, -2.2, 0, 22], api.lineMat(L.accent, 0.7)));
    var boom = function (dx, dy, dz, len) {
      var b = [], n = Math.round(len / 3);
      for (var j = 0; j < n; j++) { var t0 = j / n * len, t1 = (j + 1) / n * len, w = 0.8; b.push(dx * t0, dy * t0, dz * t0, dx * t1, dy * t1, dz * t1, dx * t0 + w, dy * t0 + w, dz * t0, dx * t1 - w, dy * t1 - w, dz * t1); }
      return b;
    };
    pr.add(api.segments(boom(-0.96, 0.12, -0.25, 44), api.lineMat(L.accent, 0.6)));
    pr.add(api.segments(boom(0.9, -0.3, -0.3, 30), api.lineMat(L.accent2, 0.6)));
    pr.add(api.segments(boom(0.2, 0.95, -0.2, 20), api.lineMat(L.accent, 0.5)));
    var rtg = part(pr, new THREE.CylinderGeometry(1.6, 1.6, 9, 8), GOLD, 27, -9, -9); rtg.rotation.set(0.3, 0, 1.2);
    var tip = api.glow(L.accent2, 9, 0.8); tip.position.set(-42, 5, -11); pr.add(tip); breathe(tip, 7);
    var sig = api.glow(L.accent, 12, 0.9); sig.position.set(0, 0, 24); pr.add(sig); breathe(sig, 4.5, 0.15);
    // the gold record on the bus: a plain disc with a spiral groove
    var rec = new THREE.Group(); rec.position.set(5.6, 0, -1); rec.rotation.z = Math.PI / 2; pr.add(rec);
    var disc = part(rec, new THREE.CylinderGeometry(4.2, 4.2, 0.3, 40), new THREE.MeshLambertMaterial({ color: '#b8964a', flatShading: true }), 0, 0, 0, '#ffd98a');
    var sp = [], q;
    for (q = 0; q < 70; q++) { var r0 = 0.9 + q * 0.045, r1 = 0.9 + (q + 1) * 0.045, t0 = q * 0.45, t1 = (q + 1) * 0.45; sp.push(Math.cos(t0) * r0, 0.2, Math.sin(t0) * r0, Math.cos(t1) * r1, 0.2, Math.sin(t1) * r1); }
    rec.add(api.segments(sp, api.lineMat('#ffe7a8', 0.7)));
    var rg = api.glow('#ffd98a', 16, 0.35); rg.position.set(1, 0, 0); rec.add(rg); breathe(rg, 6, 0.1);
    pr.userData.record = rec; pr.userData.dish = new V3(0, 0, 43); pr.userData.rtg = rtg;
    return pr;
  };
  var halo = function (parent, color, size, op, pos) { var g = api.glow(color, size, op); if (pos) g.position.copy(pos); parent.add(g); return g; };
  var circle = function (r, n, plane) {
    var a = [];
    for (var i = 0; i < n; i++) {
      var t0 = i / n * 6.2832, t1 = (i + 1) / n * 6.2832, c0 = Math.cos(t0) * r, s0 = Math.sin(t0) * r, c1 = Math.cos(t1) * r, s1 = Math.sin(t1) * r;
      if (plane === 'xz') a.push(c0, 0, s0, c1, 0, s1); else if (plane === 'yz') a.push(0, c0, s0, 0, c1, s1); else a.push(c0, s0, 0, c1, s1, 0);
    }
    return a;
  };

  var planet = function (g, seed, o) {
    o = o || {};
    var R = o.R || 70, tilt = new THREE.Group(); tilt.rotation.set(o.tx == null ? 0.26 : o.tx, 0, o.tz == null ? 0.22 : o.tz); g.add(tilt);
    var pu = { uLight: { value: LIGHT }, cA: { value: o.cA || C(L.accent, 0.16) }, cB: { value: o.cB || C('#9a8a78', 0.42) }, uSeed: { value: seed }, uBand: { value: o.bands == null ? 1 : o.bands }, uCap: { value: o.cap || 0 } };
    var body = new THREE.Mesh(new THREE.SphereGeometry(R, 64, 48), shader(pu, VS_W, [
      'varying vec3 vL; varying vec3 vN; varying vec3 vW; uniform vec3 uLight,cA,cB; uniform float uSeed,uBand,uCap;',
      'void main(){ vec3 p=normalize(vL); float w=fbm(p*3.+vec3(0.,0.,uSeed))*2.;',
      ' float band=mix(fbm(p*2.2+vec3(uSeed)),.5+.5*sin(p.y*15.+w*3.5),uBand); float det=fbm(vec3(p.x*7.,p.y*34.,p.z*7.)+uSeed);',
      ' vec3 base=mix(cA,cB,clamp(band*.55+det*.6-.12,0.,1.));',
      ' float d=dot(normalize(vN),uLight); float lit=smoothstep(-.1,.75,d);',
      ' base=mix(base,vec3(.78,.8,.84)*.7,uCap*smoothstep(.86,.95,abs(p.y)+det*.05));',
      ' vec3 col=base*(.025+lit*1.15); col+=cB*.12*pow(max(0.,1.-abs(d)*3.),2.)*lit;',
      ' gl_FragColor=vec4(col,1.); }'
    ].join('\n')));
    tilt.add(body);
    MOT.spin(body, { axis: 'y', speed: o.spin || 0.03 });
    // atmosphere: brightest at the limb, fading out to the shell
    var Rs = R * (o.atmo || 1.13);
    var atmo = new THREE.Mesh(new THREE.SphereGeometry(Rs, 64, 48), shader({ uLight: { value: LIGHT }, uCol: { value: o.aCol || C(L.accent, 1.0) }, uK: { value: o.aK == null ? 1 : o.aK }, R: { value: R }, Rs: { value: Rs } }, VS_W, [
      'varying vec3 vL; varying vec3 vN; varying vec3 vW; uniform vec3 uLight,uCol; uniform float R,Rs,uK;',
      'void main(){ vec3 n=normalize(vN); vec3 v=normalize(cameraPosition-vW); float d=abs(dot(n,v));',
      ' float alt=(Rs*sqrt(max(0.,1.-d*d))-R)/(Rs-R); if(alt<0.) discard;',
      ' float I=pow(clamp(1.-alt,0.,1.),2.4); float lit=smoothstep(-.35,.55,dot(n,uLight));',
      ' gl_FragColor=vec4(uCol*uK*I*(.12+lit*1.1),1.); }'
    ].join('\n'), Object.assign({ side: THREE.FrontSide }, additive)));
    tilt.add(atmo);
    g.userData.body = body; g.userData.tilt = tilt;
    if (o.noRing) { halo(g, o.aCol || L.accent, R * 4, 0.04); return R * 1.3; }
    // rings: banded, with the planet's shadow on them
    var ri = R * 1.35, ro = R * 2.45;
    var ringM = shader({ uLight: { value: LIGHT }, uC: { value: g.position }, uR: { value: R }, ri: { value: ri }, ro: { value: ro }, col: { value: C('#bfb4a2', 1) }, uSeed: { value: seed } },
      'varying vec3 vL; varying vec3 vW; void main(){ vL=position; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }',
      [
        'varying vec3 vL; varying vec3 vW; uniform vec3 uLight,uC,col; uniform float uR,ri,ro,uSeed;',
        'void main(){ float r=length(vL.xy); float t=(r-ri)/(ro-ri);',
        ' float h=fbm(vec3(r*.22,uSeed,1.)); float h2=vn(vec3(r*1.7,3.,uSeed));',
        ' float dens=smoothstep(.3,.7,h)*(.55+.45*h2);',
        ' dens*=1.-smoothstep(.56,.58,t)*(1.-smoothstep(.64,.66,t));',
        ' dens*=smoothstep(0.,.05,t)*(1.-smoothstep(.92,1.,t));',
        ' vec3 q=uC-vW; float s=dot(q,uLight); float dist=length(q-s*uLight);',
        ' float sh=(s>0.)?1.-smoothstep(uR*.96,uR*1.06,dist):1.;',
        ' gl_FragColor=vec4(col*(.2+.8*sh)*(.7+.3*h2),dens*.62); }'
      ].join('\n'), { transparent: true, depthWrite: false, side: THREE.DoubleSide });
    var ring = new THREE.Mesh(new THREE.RingGeometry(ri, ro, 160, 1), ringM);
    ring.rotation.x = -Math.PI / 2; tilt.add(ring);
    var lines = [].concat(circle(ri, 120, 'xz'), circle(ro, 160, 'xz'), circle(ri + (ro - ri) * 0.605, 140, 'xz'));
    tilt.add(api.segments(lines, api.lineMat(L.accent, 0.55)));
    tilt.add(api.segments(circle(R * 1.0, 96, 'xy'), api.lineMat(L.accent, 0.0)));
    halo(g, L.accent, R * 5.5, 0.07);
    return R * 2.45;
  };

  var star = function (g, seed) {
    var core = new THREE.Mesh(new THREE.SphereGeometry(13, 32, 24), new THREE.MeshBasicMaterial({ color: '#fff3dc', fog: false }));
    g.add(core);
    halo(g, '#ffffff', 60, 1); halo(g, L.accent2, 200, 0.38); halo(g, L.accent2, 480, 0.09);
    for (var k = 0; k < 3; k++) {   // cloud shells around the star
      var Rr = 80 + k * 55;
      var m = shader({ cA: { value: C(k === 1 ? L.accent : L.accent2, 1) }, uSeed: { value: seed + k * 7.3 }, op: { value: [0.13, 0.1, 0.08][k] }, sR: { value: Rr }, uC: { value: g.position } }, VS_W, [
        'varying vec3 vL; varying vec3 vN; varying vec3 vW; uniform vec3 cA; uniform float uSeed,op,sR; uniform vec3 uC;',
        'void main(){ vec3 p=normalize(vL); float n=fbm(p*2.6+vec3(uSeed)); float m=fbm(p*6.+vec3(uSeed*2.)+n);',
        ' float d=abs(dot(normalize(vN),normalize(cameraPosition-vW)));',
        ' float a=smoothstep(.38,.8,n*.75+m*.45)*pow(d,.9)*op*smoothstep(sR*.9,sR*2.2,distance(cameraPosition,uC)); gl_FragColor=vec4(cA*a,1.); }'
      ].join('\n'), Object.assign({ side: THREE.DoubleSide }, additive));
      var sh = new THREE.Mesh(new THREE.SphereGeometry(Rr, 40, 30), m);
      sh.rotation.set(k * 1.1, k * 2.3, 0); g.add(sh);
    }
    var tr = new THREE.Group(); tr.rotation.set(1.15, 0.2, 0.3); g.add(tr);
    tr.add(api.segments([].concat(circle(46, 96, 'xz'), circle(96, 128, 'xz'), circle(150, 160, 'xz')), api.lineMat(L.accent2, 0.38)));
    var node = api.glow('#ffffff', 10, 0.9); tr.add(node);
    var ringPts = []; for (var rk = 0; rk <= 48; rk++) ringPts.push([Math.cos(rk / 48 * 6.2832) * 96, 0, Math.sin(rk / 48 * 6.2832) * 96]);
    MOT.along(node, ringPts, 11, { loop: 'loop' });
    return 150;
  };

  var station = function (g, seed) {
    var st = new THREE.Group(); st.rotation.set(0.1, -0.5, 0.12); g.add(st);
    var hull = new THREE.MeshLambertMaterial({ color: '#27323f', flatShading: true });
    var spine = new THREE.Mesh(new THREE.BoxGeometry(112, 5.4, 5.4), hull); st.add(spine);
    var lat = [], H = 3.6;
    for (var x = -56; x <= 56; x += 5.6) {
      lat.push(x, -H, -H, x, H, -H, x, H, -H, x, H, H, x, H, H, x, -H, H, x, -H, H, x, -H, -H);
      if (x < 56) { var x2 = x + 5.6, f = ((x + 56) / 5.6) % 2 ? 1 : -1; lat.push(x, -H, -H * f, x2, H, -H * f, x, H * f, H, x2, -H * f, H); }
    }
    for (var i = 0; i < 4; i++) { var cy = i % 2 ? H : -H, cz = i < 2 ? H : -H; lat.push(-56, cy, cz, 56, cy, cz); }
    st.add(api.segments(lat, api.lineMat(L.accent, 0.8)));
    // wheel (axis = spine)
    var wheel = new THREE.Group(); st.add(wheel);
    var WR = 46;
    var torus = new THREE.Mesh(new THREE.TorusGeometry(WR - 3, 2.6, 8, 72), hull); torus.rotation.y = Math.PI / 2; wheel.add(torus);
    var wl = [].concat(circle(WR, 96, 'yz'), circle(WR - 6, 96, 'yz'));
    for (var k = 0; k < 6; k++) { var a = k / 6 * 6.2832; wl.push(0, Math.cos(a) * 4, Math.sin(a) * 4, 0, Math.cos(a) * (WR - 6), Math.sin(a) * (WR - 6)); }
    for (var q = 0; q < 48; q++) { var b = q / 48 * 6.2832; wl.push(-2.6, Math.cos(b) * WR, Math.sin(b) * WR, 2.6, Math.cos(b) * (WR - 6), Math.sin(b) * (WR - 6)); }
    wheel.add(api.segments(wl, api.lineMat(L.accent, 0.75)));
    for (var m = 0; m < 12; m++) {
      var c = m / 12 * 6.2832, lp = api.glow(m % 3 ? L.accent : L.accent2, 7, 0.85);
      lp.position.set(0, Math.cos(c) * WR, Math.sin(c) * WR); wheel.add(lp); breathe(lp, 4 + (m % 3), 0.12);
    }
    // solar arrays: two per end
    var panelBack = new THREE.MeshBasicMaterial({ color: '#0a1b2c', transparent: true, opacity: 0.7, side: THREE.DoubleSide, depthWrite: false, fog: false });
    [-1, 1].forEach(function (sx) {
      [-1, 1].forEach(function (sy) {
        var pg = new THREE.Group(); pg.position.set(sx * 40, 0, 0); st.add(pg);
        var pl = [], w = 20, l0 = 5, l1 = 62;
        for (var j = 0; j <= 6; j++) { var xx = -w / 2 + w * j / 6; pl.push(xx, sy * l0, 0, xx, sy * l1, 0); }
        for (var j2 = 0; j2 <= 14; j2++) { var yy = sy * (l0 + (l1 - l0) * j2 / 14); pl.push(-w / 2, yy, 0, w / 2, yy, 0); }
        var back = new THREE.Mesh(new THREE.PlaneGeometry(w, l1 - l0), panelBack); back.position.set(0, sy * (l0 + l1) / 2, 0); pg.add(back);
        pg.add(api.segments(pl, api.lineMat(L.accent, 0.5)));
        pg.add(api.segments([-w / 2, sy * l0, 0, w / 2, sy * l0, 0, -w / 2, sy * l1, 0, w / 2, sy * l1, 0, -w / 2, sy * l0, 0, -w / 2, sy * l1, 0, w / 2, sy * l0, 0, w / 2, sy * l1, 0], api.lineMat('#bfe9ff', 0.85)));
        pg.rotation.x = sx * 0.2;
      });
    });
    // docking port: collar and four lamps on the +x end
    st.add(api.segments(circle(7, 32, 'yz').map(function (v, i) { return i % 3 === 0 ? 58 : v; }), api.lineMat(L.accent2, 0.9)));
    for (var d = 0; d < 4; d++) { var da = d / 4 * 6.2832 + 0.785, dl = api.glow(L.accent2, 9, 0.9); dl.position.set(58, Math.cos(da) * 7, Math.sin(da) * 7); st.add(dl); breathe(dl, 4.5 + d * 0.5, 0.14); }
    var tip = api.glow(L.accent2, 16, 0.9); tip.position.set(-57, 0, 0); st.add(tip); breathe(tip, 7);
    halo(g, L.accent, 300, 0.05);
    MOT.spin(wheel, { axis: 'x', speed: 0.05 });
    return 110;
  };


  // a small crewed outpost: a long truss, a lit habitat with a kit window and a screen behind its glass, wall lamps and
  // beacons from the kit, two solar wings and an astronaut on EVA walking the truss. About 56 units long.
  var outpost = function () {
    var st = new THREE.Group();
    st.rotation.set(0.1, -1.15, 0.03);
    var tin = new THREE.Group(); st.add(tin);
    // truss and habitat
    part(tin, new THREE.BoxGeometry(52, 4, 4), HULL, 0, 0, 0, L.accent);
    var lat = [], x;
    for (x = -24; x <= 24; x += 4) lat.push(x, -2.1, -2.1, x, 2.1, 2.1, x, 2.1, -2.1, x, -2.1, 2.1);
    tin.add(api.segments(lat, api.lineMat(L.accent, 0.45)));
    part(tin, new THREE.BoxGeometry(16, 11, 11), HULL, 0, 0, 0, L.accent);
    [-1, 1].forEach(function (s2) {
      var cap = part(tin, new THREE.CylinderGeometry(3, 3.4, 6, 10), HULL, s2 * 29, 0, 0, L.accent2); cap.rotation.z = Math.PI / 2;
    });
    // solar wings: two pairs on the truss, reaching up and down, faces to the camera
    [-1, 1].forEach(function (sx) {
      [-1, 1].forEach(function (sy) {
        var arm = new THREE.Group(); arm.position.set(sx * 15, 0, 0); arm.rotation.z = sy * Math.PI / 2; tin.add(arm);
        var w = wing(arm, 22, 8, 2, 0, 0, 0); w.rotation.x = Math.PI / 2;
        arm.add(api.segments([0, 0, 0, 2, 0, 0], api.lineMat('#dfeaf5', 0.8)));
      });
    });
    // kit window with a screen behind its glass
    if (kit) {
      var S = 4.4;
      var win = kit.build('window', { style: 'glow', lit: true, tone: 'warm', scale: S, cols: 2, rows: 2 });
      win.position.set(0, -0.62 * S, 5.5); tin.add(win);
      var scr = kit.build('screen', { style: 'glow', w: 0.88, stand: false, scale: S });
      scr.position.set(0, -0.147 * S, 5.5 + 0.02 * S); tin.add(scr);
      // wall lamps either side of the window, bollard beacons on the truss ends
      [-1, 1].forEach(function (s2) {
        var wl = kit.build('lamp', { style: 'glow', variant: 'wall', scale: 4.2 }); wl.position.set(s2 * 4.2, 3.2, 5.5); tin.add(wl);
        if (wl.userData.halo) MOT.pulse(wl.userData.halo.material, { amp: 0.1, period: 6 });
        var bc = kit.build('lamp', { style: 'glow', variant: 'path', scale: 4, color: s2 < 0 ? '#ffb36b' : '#6FD6FF' }); bc.position.set(s2 * 22, 2, 0); tin.add(bc);
        if (bc.userData.halo) MOT.pulse(bc.userData.halo.material, { amp: 0.12, period: 4 + (s2 > 0 ? 1.5 : 0) });
      });
      // the astronaut: very small, on EVA along the truss's top
      var man = kit.build('person', { style: 'glow', variant: 'astronaut', pose: 'walk', scale: 4.2 });
      tin.add(man);
      kit.walkPath(man, [[-20, 2, 1.6], [20, 2, 1.6]], 1.2);
    }
    return st;
  };

  var moon = function (g, seed) {
    var R = 60;
    var body = new THREE.Mesh(new THREE.SphereGeometry(R, 64, 48), shader({ uLight: { value: LIGHT }, uSeed: { value: seed } }, VS_W, [
      'varying vec3 vL; varying vec3 vN; varying vec3 vW; uniform vec3 uLight; uniform float uSeed;',
      // cell-based craters at three scales: a dark floor, a bright rim
      'float crater(vec3 p,float sc,float sd){ vec3 q=p*sc; vec3 i=floor(q); float best=0.;',
      ' for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){ vec3 c=i+vec3(float(x),float(y),float(z));',
      '  vec3 o=vec3(h31(c+sd),h31(c+sd+7.1),h31(c+sd+3.7)); float rad=.18+.3*h31(c+sd+11.); float d=length(q-(c+o))/rad;',
      '  float fl=-(1.-smoothstep(.0,.85,d))*.55; float rim=smoothstep(.8,1.,d)*(1.-smoothstep(1.,1.25,d))*.4;',
      '  if(h31(c+sd+17.)>.45) best+=fl+rim; }',
      ' return best; }',
      'void main(){ vec3 p=normalize(vL); float mare=smoothstep(.45,.6,fbm(p*1.6+vec3(uSeed)));',
      ' float cr=crater(p,5.,uSeed)+.7*crater(p,11.,uSeed+3.)+.5*crater(p,24.,uSeed+9.);',
      ' float alb=.46+.1*fbm(p*9.)-mare*.17+cr*.35;',
      ' float d=dot(normalize(vN),uLight); float lit=smoothstep(-.06,.5,d);',
      ' vec3 col=vec3(.82,.83,.85)*alb*(.02+lit*1.1)*vec3(1.,.99,.97);',
      ' gl_FragColor=vec4(col,1.); }'
    ].join('\n')));
    g.add(body);
    MOT.spin(body, { axis: 'y', speed: 0.012 });
    var Rs = R * 1.07;
    g.add(new THREE.Mesh(new THREE.SphereGeometry(Rs, 48, 32), shader({ uLight: { value: LIGHT }, uCol: { value: C('#cfe6ff', 1) }, R: { value: R }, Rs: { value: Rs } }, VS_W, [
      'varying vec3 vL; varying vec3 vN; varying vec3 vW; uniform vec3 uLight,uCol; uniform float R,Rs;',
      'void main(){ vec3 n=normalize(vN); vec3 v=normalize(cameraPosition-vW); float d=abs(dot(n,v));',
      ' float alt=(Rs*sqrt(max(0.,1.-d*d))-R)/(Rs-R); if(alt<0.) discard;',
      ' gl_FragColor=vec4(uCol*pow(clamp(1.-alt,0.,1.),3.)*(.04+.35*smoothstep(-.2,.6,dot(n,uLight))),1.); }'
    ].join('\n'), additive)));
    // lander: a descent stage on four legs, hanging in orbit beside the limb
    var lg = new THREE.Group(); lg.position.set(R * 1.0, R * 0.62, R * 0.95); lg.rotation.set(0.3, 0.6, 0.15); lg.scale.setScalar(2.4); g.add(lg);
    var hullM = new THREE.MeshLambertMaterial({ color: '#3a3f45', flatShading: true });
    var stage = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.6, 2.4, 8), hullM); lg.add(stage);
    var up = new THREE.Mesh(new THREE.CylinderGeometry(2.4, 2.8, 3.2, 8), new THREE.MeshLambertMaterial({ color: '#6b624d', flatShading: true })); up.position.y = 2.8; lg.add(up);
    var legs = [];
    for (var k = 0; k < 4; k++) { var a = k * Math.PI / 2 + 0.78, cx = Math.cos(a), cz = Math.sin(a); legs.push(cx * 3, -1, cz * 3, cx * 6.4, -4, cz * 6.4, cx * 6.4, -4, cz * 6.4, cx * 7.4, -4, cz * 7.4, cx * 2, 1, cz * 2, cx * 5.6, -3, cz * 5.6); }
    lg.add(api.segments(legs, api.lineMat('#dfeaf5', 0.9)));
    var lamp = api.glow(L.accent, 7, 0.9); lamp.position.set(0, 5.2, 0); lg.add(lamp); breathe(lamp, 4.5, 0.14);
    point('moon.lander', lg, [0, 2, 0], 9);
    point('moon.site', g, onSphere(R, -0.25, 0.25, 0.93), 8);
    point('moon.sample', g, onSphere(R, 0.35, -0.3, 0.89), 8);
    // the lunar outpost, on a slow orbit about the moon
    var orbit = new THREE.Group(); orbit.rotation.set(0.12, 0, 0.1); g.add(orbit);
    var post = outpost(); post.position.set(R * 0.3, R * 0.2, -R * 2.6); orbit.add(post);
    MOT.spin(orbit, { axis: 'y', speed: 0.003 });
    g.userData.post = post;
    point('moon.outpost', post, [0, 0, 0], 30);
    // a thin orbit line
    var orb = new THREE.Group(); orb.rotation.set(0.5, 0.2, 0.9); orb.add(api.segments(circle(R * 1.55, 120, 'xz'), api.lineMat(L.accent, 0.3))); g.add(orb);
    halo(g, '#cfe0ff', R * 3.2, 0.05);
    return R * 1.55;
  };

  var mars = function (g, seed) {
    var R = 54;
    var ext = planet(g, seed + 2, { R: R, cA: C('#5a2414', 1), cB: C('#c26a3a', 0.62), bands: 0, cap: 1, tx: 0.2, tz: 0.4, noRing: true, atmo: 1.06, aCol: C('#ff9a6a', 0.8), aK: 0.8, spin: 0.012 });
    var body = g.userData.body;
    // a rover on the surface, turning with the planet; it sits on the sunward side so it is lit
    var n = new V3(0.42, 0.16, 0.89).normalize();
    var rv = rover(); rv.scale.setScalar(2.5); rv.position.copy(n).multiplyScalar(R - 0.4);
    rv.quaternion.setFromUnitVectors(new V3(0, 1, 0), n); rv.rotateY(1.9); body.add(rv);
    point('mars.rover', rv, [0, 8, 0], 9);
    point('mars.rover.arm', rv, [0, 1.6, 6.5], 6);
    point('mars.site', g, onSphere(R, -0.3, 0.3, 0.9), 8);
    point('mars.channel', g, onSphere(R, 0.1, -0.35, 0.93), 8);
    // an orbiter on a thin orbit line
    var orb = new THREE.Group(); orb.rotation.set(0.35, 0, 0.45); g.add(orb);
    orb.add(api.segments(circle(R * 1.75, 120, 'xz'), api.lineMat(L.accent, 0.3)));
    var sat = wingProbe({ wings: 2, len: 12, wid: 4.4, dish: 1.6 }); sat.scale.setScalar(1.3); sat.position.set(Math.cos(2.5) * R * 1.75, 0, Math.sin(2.5) * R * 1.75); sat.rotation.set(0.5, 0.4, 0); orb.add(sat);
    MOT.spin(orb, { axis: 'y', speed: 0.016 });
    point('mars.orbiter', sat, [0, 0, 0], 12);
    return ext;
  };

  var deep = function (g, seed) {
    var pr = voyager(); pr.rotation.set(0.25, -0.7, 0.1); g.add(pr);
    MOT.sway(pr, { axis: 'y', amp: 0.03, speed: 0.12 });
    g.userData.probe = pr;
    point('probe.voyager', pr, [0, 0, 0], 22);
    point('probe.voyager.dish', pr, [0, 0, 43], 22);
    point('probe.voyager.record', pr.userData.record, [0, 0, 0], 8);
    point('probe.voyager.power', pr.userData.rtg, [0, 0, 0], 8);
    // its twin, a little behind and off to one side
    var pr2 = voyager(); pr2.scale.setScalar(0.8); pr2.position.set(-170, 28, 130); pr2.rotation.set(0.3, -0.5, -0.1); g.add(pr2);
    MOT.sway(pr2, { axis: 'y', amp: 0.03, speed: 0.1 });
    point('probe.voyager2', pr2, [0, 0, 0], 22);
    // a distant star and a faint cool cloud behind the probe
    var far = api.glow('#ffffff', 22, 1); far.position.set(260, 60, -900); g.add(far);
    halo(g, L.accent, 160, 0.12, far.position);
    for (var q = 0; q < 2; q++) {
      var Rr = 260 + q * 90, m = shader({ cA: { value: C(q ? L.accent2 : L.accent, 1) }, uSeed: { value: seed + q * 9.1 }, op: { value: 0.1 - q * 0.03 } }, VS_W, [
        'varying vec3 vL; varying vec3 vN; varying vec3 vW; uniform vec3 cA; uniform float uSeed,op;',
        'void main(){ vec3 p=normalize(vL); float n=fbm(p*2.2+vec3(uSeed)); float m=fbm(p*5.+vec3(uSeed*2.)+n);',
        ' float d=abs(dot(normalize(vN),normalize(cameraPosition-vW)));',
        ' gl_FragColor=vec4(cA*smoothstep(.4,.82,n*.75+m*.45)*pow(d,.8)*op,1.); }'
      ].join('\n'), Object.assign({ side: THREE.BackSide }, additive));
      var sh = new THREE.Mesh(new THREE.SphereGeometry(Rr, 32, 24), m); sh.position.set(60, 20, -240); g.add(sh);
    }
    return 60;
  };

  var field = function (g, seed, z) {
    var N = 620, geo = new THREE.IcosahedronGeometry(1, 1);
    var pa = geo.attributes.position;
    for (var i = 0; i < pa.count; i++) {   // deterministic lumpiness, same for shared corners
      var x = pa.getX(i), y = pa.getY(i), zz = pa.getZ(i);
      var f = 1 + 0.28 * Math.sin(x * 5.1 + y * 3.3) * Math.cos(zz * 4.7 - x * 2.1) + 0.12 * Math.sin(y * 9 + zz * 7);
      pa.setXYZ(i, x * f, y * f, zz * f);
    }
    geo.computeVertexNormals();
    var mesh = new THREE.InstancedMesh(geo, new THREE.MeshLambertMaterial({ color: '#ffffff', flatShading: true }), N);
    var m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new V3(), p = new V3(), col = new THREE.Color();
    var center = (z + 1) / NP, span = 0.4 / NP, rocks = [];
    var spots = [
      { n: 'asteroid.sampler', o: { wings: 2, len: 10, wid: 4, horn: true }, p: [-46, 14, 26], r: [0.5, 0.7, 0.3], s: 2.2 },
      { n: 'asteroid.arm', o: { wings: 2, len: 10, wid: 4, arm: true }, p: [-6, -16, 52], r: [-0.3, -0.5, 0.2], s: 2.2 },
      { n: 'asteroid.orbiter', o: { wings: 2, len: 13, wid: 4.4, dish: 1.4 }, p: [40, 12, 20], r: [0.2, -0.9, 0.1], s: 2.2 }
    ];
    for (var n = 0; n < N; n++) {
      var u = center + (rnd() - 0.5) * 2 * span * (0.5 + rnd());
      var cp = curve.getPoint(Math.min(0.999, Math.max(0, u)));
      var ang = rnd() * 6.2832, rr = 22 + Math.pow(rnd(), 1.5) * 110;
      var hh = (rnd() - 0.5) * 2 * 32 * (0.4 + rnd());
      p.set(cp.x + Math.cos(ang) * rr, cp.y + hh, cp.z + Math.sin(ang) * rr);
      var sz = 0.8 + Math.pow(rnd(), 3.5) * 6;
      s.set(sz * (0.7 + rnd() * 0.6), sz * (0.6 + rnd() * 0.5), sz * (0.7 + rnd() * 0.6));
      q.setFromEuler(e.set(rnd() * 6, rnd() * 6, rnd() * 6));
      var near = spots.some(function (sp) { var dx = p.x - g.position.x - sp.p[0], dy = p.y - g.position.y - sp.p[1], dz = p.z - g.position.z - sp.p[2]; return dx * dx + dy * dy + dz * dz < 46 * 46; });
      if (near) s.multiplyScalar(0.001);   // keep the probes' neighbourhood clear so they read against the dark
      m4.compose(p.clone().sub(g.position), q, s); mesh.setMatrixAt(n, m4);
      var k = 0.1 + rnd() * 0.12; col.setRGB(k, k * 0.95, k * 0.9); mesh.setColorAt(n, col);
      if (sz > 4.6 && !near) rocks.push({ p: p.clone().sub(g.position), s: s.clone(), q: q.clone() });
    }
    mesh.frustumCulled = false; g.add(mesh);
    // the biggest rocks get a lit edge, as if the route beacon were catching them
    var ed = [], eg = new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(1, 1), 25), ea = eg.attributes.position;
    rocks.slice(0, 14).forEach(function (r) {
      var v = new V3();
      for (var i2 = 0; i2 < ea.count; i2++) { v.fromBufferAttribute(ea, i2).multiply(r.s).applyQuaternion(r.q).add(r.p); ed.push(v.x, v.y, v.z); }
    });
    g.add(api.segments(ed, api.lineMat(L.accent, 0.35)));
    // route beacons through the field
    for (var b = -3; b <= 3; b++) {
      var bp = curve.getPoint(Math.min(0.999, center + b * span * 0.3));
      var bl = api.glow(L.accent, 14, 0.8); bl.position.copy(bp).sub(g.position); g.add(bl);
    }
    // three small probes among the rocks, each a different build (sampler, sampler with an arm, orbiter with a dish)
    spots.forEach(function (sp) {
      var pb = wingProbe(sp.o); pb.scale.setScalar(sp.s); pb.position.set(sp.p[0], sp.p[1], sp.p[2]); pb.rotation.set(sp.r[0], sp.r[1], sp.r[2]); g.add(pb);
      point(sp.n, pb, [0, 0, 0], 14);
    });
    halo(g, L.accent, 420, 0.04);
    return 210;
  };

  var ringed = function (g, seed) {
    var ext = planet(g, seed);
    point('planet', g.userData.tilt, [0, 0, 0], 70);
    point('planet.rings', g.userData.tilt, [-165, 0, 0], 20);
    var vy = voyager(); vy.scale.setScalar(0.7); vy.position.set(120, 62, 150); vy.rotation.set(0.2, -0.9, 0.1); g.add(vy);
    MOT.sway(vy, { axis: 'y', amp: 0.03, speed: 0.12 });
    point('probe.dish', vy, [0, 0, 0], 30);
    // an orbiter on a polar-looking orbit about the planet
    var orb = new THREE.Group(); orb.rotation.set(0.15, 0, 1.25); g.add(orb);
    orb.add(api.segments(circle(100, 120, 'xz'), api.lineMat(L.accent2, 0.3)));
    var jo = wingProbe({ wings: 3, len: 13, wid: 4.4, dish: 1.2 }); jo.scale.setScalar(2.3); jo.position.set(-100, 0, 0); jo.rotation.set(0.3, 0.5, 0); orb.add(jo);
    MOT.spin(orb, { axis: 'y', speed: 0.012 });
    point('probe.orbiter', jo, [0, 0, 0], 16);
    return ext;
  };

  var bodies = [];
  api.zones.forEach(function (zone) {
    var z = zone.index, type = typeOf(z), g = new THREE.Group(), seed = 3 + z * 5.37;
    g.position.copy(anchor(z)); S.add(g);
    var ext = type === 'planet' ? ringed(g, seed) : type === 'star' ? star(g, seed) : type === 'station' ? station(g, seed) : type === 'moon' ? moon(g, seed) : type === 'mars' ? mars(g, seed) : type === 'deep' ? deep(g, seed) : field(g, seed, z);
    var lab = api.label(zone.label, { height: 11, px: 44, color: '#EAF6FF', opacity: 0.8, fog: false });
    lab.position.set(ext * 0.7, -ext * 0.95, 0); g.add(lab);
    var dot = api.glow(L.accent, 12, 0.9); dot.position.copy(lab.position).add(new V3(-lab.scale.x / 2 - 10, 0, 0)); g.add(dot);
    bodies.push({ g: g, type: type, ext: ext });
  });

  // ---------- camera ----------
  // One entry per page of a zone, in the body's local frame: `o` is where the camera looks, `r` the radius of what the page is
  // about (the subject), `d`, `yaw`, `pitch` the shot. A zone with more pages than entries repeats the last one.
  var shots = {
    moon: [
      { o: [0, 0, 0], r: 66, d: 520, yaw: -14, pitch: 8, fx: 0.74 },
      { o: 'post', r: 34, d: 215, yaw: -66, pitch: 14, fx: 0.74 }
    ],
    mars: [
      { o: [0, 0, 0], r: 62, d: 500, yaw: -16, pitch: 9, fx: 0.76 },
      { o: [8, 6, 0], r: 56, d: 400, yaw: -34, pitch: 14, fx: 0.76 }
    ],
    field: [
      { o: [0, 0, 36], r: 62, d: 300, yaw: 38, pitch: 10, fx: 0.74 }
    ],
    planet: [
      { o: [30, 10, 0], r: 150, d: 880, yaw: -16, pitch: 13, fx: 0.74 }
    ],
    deep: [
      { o: [-8, 0, 20], r: 50, d: 320, yaw: 16, pitch: 10, fx: 0.74 },
      { o: 'record', r: 22, d: 150, yaw: 66, pitch: 8, fx: 0.72 }
    ],
    star: [{ o: [0, 0, 0], r: 150, d: 520, yaw: 44, pitch: 8, fx: 0.72 }],
    station: [{ o: [0, 0, 0], r: 110, d: 340, yaw: 26, pitch: 12, fx: 0.72 }]
  };
  var tmp = new V3();
  var local = function (b, o) {   // a shot's look-at in world space
    if (o === 'post') { b.g.userData.post.getWorldPosition(tmp); return tmp.clone(); }
    if (o === 'record') { b.g.userData.probe.userData.record.getWorldPosition(tmp); return tmp.clone(); }
    return new V3(b.g.position.x + o[0], b.g.position.y + o[1], b.g.position.z + o[2]);
  };
  var view = function (at) {
    var a0 = anchor(0), aL = anchor(Z - 1), b;
    if (!at || at.kind === 'cover') {
      b = bodies[0];
      var cs = { moon: [330, 66], mars: [300, 60], deep: [230, 60], star: [520, 150], station: [330, 110], field: [520, 120], planet: [800, 175] }[typeOf(0)] || [600, 100];
      return { x: a0.x, y: a0.y, z: a0.z, d: cs[0], yaw: 30, pitch: 9, fx: 0.76, subject: { x: a0.x, y: a0.y, z: a0.z, r: cs[1] } };
    }
    if (at.kind === 'end') {
      b = bodies[Z - 1];
      return { x: aL.x, y: aL.y, z: aL.z - 120, d: 720, yaw: -152, pitch: 10, fx: 0.72, subject: { x: aL.x, y: aL.y, z: aL.z, r: 70 } };
    }
    var zi = at.zone < 0 ? 0 : at.zone, list = shots[typeOf(zi)], sh = list[Math.min(list.length - 1, at.zone < 0 ? 0 : at.slot)];
    b = bodies[zi];
    var p = local(b, sh.o);
    return { x: p.x, y: p.y, z: p.z, d: sh.d, yaw: sh.yaw, pitch: sh.pitch, fx: sh.fx, subject: { x: p.x, y: p.y, z: p.z, r: sh.r } };
  };

  return {
    view: view,
    tick: function () {
      sky.position.copy(api.camera.position);
      return false;
    }
  };
};
