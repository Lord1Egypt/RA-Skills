/* 3deck example scene: the tower.
 *
 * A lattice tower rises from a ground station. Every page is a module on the tower, one above the other (PP apart) and
 * each a little further round (STEP), so the camera rides up a gentle spiral like a lift and every move flies. A zone's
 * first module sits on that zone's ring station; its other modules dock on arms off the trunk above the ring. Light
 * pulses climb the rails. The cover sees the whole tower from afar; the end looks down from above the top station.
 *
 * Marks: each zone gets its own module (zone.mark, else by zone index):
 *   storage  stacked ribbed disc platters
 *   compute  a rack of cubes with staggered pulses
 *   semantic a small node-link graph, slowly turning
 *   app      three outward-facing kit screens (dashboard, chart, doc)
 *   ai       a faceted core (two icosahedra) with an inner glow, flanked by two small kit consoles
 * An empty or unknown mark falls back to the order above (zone 0 = storage ... zone 4 = ai, then repeats).
 *
 * Views: a page camera stands 62 degrees round the tower from its module (ALPHA), aimed a little above it, so the
 * module sits lower right under the text cards, the trunk falls off the right edge, and the module is turned a little
 * toward the camera. The modules above and below are a page height away, out of frame. A move to the next page climbs
 * PP and turns STEP, about 1.3 s; two modules side by side on one ring would need a half-turn between them, which
 * dissolves. Every view returns a `subject` (the module). The cover frames the whole tower, the end looks down from
 * above the top station, turned like the last page.
 * Station signs are kit signs on posts behind each module; a few technicians (kit person) work on the lowest platform.
 * Motion: lamps and halos pulse (api.motion.pulse), data pulses climb the rails
 * (api.motion.along), the graph turns (spin), the core breathes; the technician walks (kit.walkPath).
 *
 * Use it as a working reference for the scene contract (references/scene-contract.md), not as a template to
 * restyle: a new metaphor gets its own file, started from _template.js.
 */
window.D3SCENE = function (THREE, api) {
  var S = api.scene, L = api.look;
  var R = 6, RR = 26, SEG = 6;
  // one module per page, in reading order: page g stands PP higher and STEP degrees further round than page g - 1
  var PP = 30, STEP = -24, D2R = Math.PI / 180;
  var first = [], PAGES = 0;            // a zone's first page number, and the page count
  api.zones.forEach(function (zone) { first.push(PAGES); PAGES += Math.max(1, zone.slots); });
  PAGES = Math.max(1, PAGES);
  var pageY = function (g) { return g * PP; };
  var pageAngle = function (g) { return g * STEP * D2R; };
  var TOP = pageY(PAGES - 1);           // y of the top module
  var BASE = -14;                       // ground level
  var rnd = api.rnd(20261208);
  var root = new THREE.Group();
  S.add(root);

  var basic = function (color, opacity) {
    return new THREE.MeshBasicMaterial({ color: color, transparent: true, opacity: opacity, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false });
  };

  // --- the tower: four rails, braced on every face ---
  var H0 = BASE, H1 = TOP + 90;
  var brace = [];
  var C = [[-R, -R], [R, -R], [R, R], [-R, R]];
  for (var y = H0; y < H1; y += SEG) {
    for (var k = 0; k < 4; k++) {
      var a = C[k], b = C[(k + 1) % 4];
      brace.push(a[0], y, a[1], b[0], y, b[1]);                         // ring
      if (((y - H0) / SEG) % 2 === 0) brace.push(a[0], y, a[1], b[0], y + SEG, b[1]);  // zig
      else brace.push(b[0], y, b[1], a[0], y + SEG, a[1]);              // zag
    }
  }
  root.add(api.segments(brace, api.lineMat(L.accent, 0.2)));
  C.forEach(function (c) {
    var h = H1 - H0;
    var core = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, h, 6, 1, true), basic(L.accent, 0.5));
    var halo = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.7, h, 10, 1, true), basic(L.accent, 0.035));
    core.position.set(c[0], H0 + h / 2, c[1]);
    halo.position.copy(core.position);
    root.add(core, halo);
  });
  // above the top station the tower is still being built: the lattice thins out
  var scaf = [];
  for (var y2 = H1; y2 < H1 + 60; y2 += SEG) {
    C.forEach(function (c) { if (rnd() < 0.8 - (y2 - H1) / 80) scaf.push(c[0], y2, c[1], c[0], y2 + SEG * 0.8, c[1]); });
  }
  root.add(api.segments(scaf, api.lineMat(L.dim, 0.25)));

  // --- landmarks, one kind per zone; geometries and materials are shared ---
  var MSCALE = 2;                       // landmarks are built about 7 wide; scaled up so they read as the subject
  var MARKS = ['storage', 'compute', 'semantic', 'app', 'ai'];
  var FRAME_GEO = new THREE.EdgesGeometry(new THREE.BoxGeometry(7.8, 0.4, 5.8));
  var FRAME_MAT = api.lineMat(L.accent, 0.6);
  var WHITE = api.lineMat('#CFEFFF', 0.85), SOFT = api.lineMat('#CFEFFF', 0.45);
  var DISC = new THREE.EdgesGeometry(new THREE.CylinderGeometry(2.7, 2.7, 0.75, 22), 1);
  var CUBE = new THREE.EdgesGeometry(new THREE.BoxGeometry(1.1, 1.1, 1.1));
  var PANEL = new THREE.EdgesGeometry(new THREE.PlaneGeometry(3.4, 2.3));
  var ICO_A = new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(2.3, 0));
  var ICO_B = new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(1.2, 1), 20);
  var NODE = new THREE.SphereGeometry(0.28, 8, 6);
  var NODE_MAT = basic(L.accent2, 0.95);
  var panelFill = new THREE.MeshBasicMaterial({ color: '#0B1824', transparent: true, opacity: 0.5, side: THREE.DoubleSide, depthWrite: false });
  var qa = api.motion;                  // ambient motion goes through api.motion only
  // a console that carries a page turns toward the side the page cameras stand on (ALPHA round from the module, the
  // mark already turned FACE): its own shot then faces about the same way as the pages around it, and the move flies
  var CONSOLE_TURN = 0.3;
  // slide text in the world: points for callouts (data-at), screens for text on a console (data-on).
  // Names are '<mark>.<part>'. A zone's first module offers the points, its second module the console, so no name is registered twice.
  var buildMark = function (kind, slot, last) {
    var g = new THREE.Group(), i, j;
    var P = function (name, obj, at, r) { if (api.point && slot === 0) api.point(kind + '.' + name, obj, { at: at, r: r * MSCALE }); };
    var consoleOn = function (name) { return slot === 1 ? kind + '.' + name : undefined; };
    if (kind === 'storage') {
      var ds = [];
      for (i = 0; i < 4; i++) {
        var d = new THREE.LineSegments(DISC, i % 2 ? SOFT : WHITE);
        d.position.y = 0.6 + i * 1.15;
        g.add(d); ds.push(d);
      }
      var core = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.CylinderGeometry(0.35, 0.35, 4.6, 8)), api.lineMat(L.accent2, 0.9));
      core.position.y = 2.4;
      g.add(core);
      P('file', ds[0], [-2.6, 0, 0.7], 1.3); P('tables', ds[3], [2.6, 0, 0.7], 1.3); P('formats', core, [0, 2.3, 0], 1.0);
      if (slot === 1) {
        var cs = api.kit.build('screen', { style: 'glow', w: 3.2, stand: true, surface: 'storage.console' });
        cs.position.set(4.6, 0, 1.0); cs.rotation.y = CONSOLE_TURN; g.add(cs);
      }
    } else if (kind === 'compute') {
      var cubes = {};
      for (var x = 0; x < 3; x++) for (var y = 0; y < 3; y++) for (var zz = 0; zz < 2; zz++) {
        var c = new THREE.LineSegments(CUBE, WHITE);
        c.position.set((x - 1) * 1.7, 1.0 + y * 1.45, (zz - 0.5) * 1.8);
        g.add(c); cubes[x + '' + y + zz] = c;
        if (zz === 1) {
          var gl = api.glow(L.accent2, 1.6, 0.35);
          gl.position.set(c.position.x, c.position.y, 1.2);
          qa.pulse(gl.material, { amp: 0.1, period: 3.6 + ((x + y * 3) % 4) * 0.5, phase: (x + y * 3) * 0.9 });
          g.add(gl);
        }
      }
      P('batch', cubes['001'], [0, 0, 0.55], 1.3); P('stream', cubes['221'], [0, 0, 0.55], 1.3); P('rack', g, [0, 4.9, 0], 1.6);
      if (slot === 1) {
        var cc = api.kit.build('screen', { style: 'glow', w: 3.2, stand: true, surface: 'compute.console' });
        cc.position.set(4.9, 0, 1.0); cc.rotation.y = CONSOLE_TURN; g.add(cc);
      }
    } else if (kind === 'semantic') {
      var G = new THREE.Group(), pts = [], seg = [];
      G.position.y = 2.4;
      for (i = 0; i < 8; i++) {
        var u = rnd() * 2 - 1, ph = rnd() * 6.283, rr = 1.6 + rnd() * 0.9, q = Math.sqrt(1 - u * u);
        pts.push([Math.cos(ph) * q * rr, u * rr * 0.85, Math.sin(ph) * q * rr]);
      }
      pts.forEach(function (p, k) {
        var nd = new THREE.Mesh(NODE, NODE_MAT);
        nd.position.set(p[0], p[1], p[2]);
        var hl = api.glow(L.accent2, 1.6, 0.45); hl.position.copy(nd.position);
        G.add(nd, hl);
        pts.forEach(function (o, k2) {
          if (k2 <= k) return;
          var dx = p[0] - o[0], dy = p[1] - o[1], dz = p[2] - o[2];
          if (dx * dx + dy * dy + dz * dz < 7.5) seg.push(p[0], p[1], p[2], o[0], o[1], o[2]);
        });
      });
      G.add(api.segments(seg, api.lineMat('#CFEFFF', 0.7)));
      qa.spin(G, { axis: 'y', speed: 0.04 }); g.add(G);
      // nodes the pages talk about: left and right for the two terms, top, bottom and front for the lineage
      var pick = function (f) { var b = 0; pts.forEach(function (p, k) { if (f(p) > f(pts[b])) b = k; }); return pts[b]; };
      // the semantic zone offers points from both modules (terms on the first, lineage on the second), so PN skips P's slot rule
      var PN = function (name, p) { if (api.point) api.point(kind + '.' + name, G, { at: [p[0], p[1], p[2]], r: 2.4 * MSCALE }); };
      if (slot === 0) { PN('term', pick(function (p) { return -p[0]; })); PN('metric', pick(function (p) { return p[0]; })); }
      else { PN('up', pick(function (p) { return p[1]; })); PN('down', pick(function (p) { return -p[1]; })); PN('trust', pick(function (p) { return p[2]; })); }
    } else if (kind === 'app') {
      // three kit screens, a little fanned out; the middle one is the tallest
      var spec = [[-3.8, 1.0, 0.1, 0.5, 'chart', 'dash'], [0, 2.0, 0.8, 0, 'dashboard', 'apps'], [3.8, 0.7, 0.1, -0.5, 'doc', 'api']];
      spec.forEach(function (sp) {
        var sc = api.kit.build('screen', { style: 'glow', w: 3.4, stand: false, content: sp[4] });
        sc.position.set(sp[0], sp[1], sp[2]);
        sc.rotation.y = sp[3];
        g.add(sc);
        P(sp[5], sc, [0, 1.05, 0.05], 2.0);
      });
      P('base', g, [0, 0.2, 2.6], 1.6);
    } else {
      var A = new THREE.Group();
      A.position.y = 2.6;
      var ia = new THREE.LineSegments(ICO_A, WHITE), ib = new THREE.LineSegments(ICO_B, api.lineMat(L.accent, 0.8));
      var glow = api.glow(L.accent, 7, 0.6);
      A.add(ia, ib, glow);
      qa.pulse(glow.material, { amp: 0.05, period: 10 });   // a slow glow: page cameras that face the ai screen see the core
      qa.breathe(A, { amp: 0.01, speed: 0.4 });
      qa.spin(A, { axis: 'y', speed: 0.08 });
      g.add(A);
      // two small consoles beside the core, turned in a little
      var lc = api.kit.build('screen', { style: 'glow', w: 2.2, stand: true, content: 'chart' });
      lc.position.set(-3.6, 0, 1.4); lc.rotation.y = 0.45; g.add(lc);
      // the dashboard screen on the right carries the page's text; one surface per zone, so only the last module registers it
      var rc = api.kit.build('screen', { style: 'glow', w: 3.4, stand: true, surface: last ? 'ai.screen' : undefined });
      rc.position.set(4.3, 0, 1.2); rc.rotation.y = CONSOLE_TURN; g.add(rc);
    }
    return g;
  };

  // --- stations: one ring per zone at its first page, a module per page ---
  var stationY = function (z) { return pageY(first[z]); };
  var ALPHA = 62, FACE = 34;            // page camera stands ALPHA degrees round the tower from a module; the module turns FACE toward it
  var slotAngle = function (z, s) { return pageAngle(first[z] + s); };
  var slotY = function (z, s) { return pageY(first[z] + s); };
  // a docking arm from a module's frame back to the trunk, in the module's own frame (+z points away from the trunk):
  // a top chord, a bottom chord that meets the trunk lower down, and diagonals between them
  var ARM = (function () {
    var a = [], z0 = -5.2, z1 = -(RR - 1.2) + R + 0.6, n = 4;
    [-4.2, 4.2].forEach(function (x) {
      var xt = x * 0.55;
      for (var i = 0; i < n; i++) {
        var u0 = i / n, u1 = (i + 1) / n;
        var X = function (u) { return x + (xt - x) * u; }, Zz = function (u) { return z0 + (z1 - z0) * u; };
        var yb = function (u) { return -1.2 - 6 * u; };
        a.push(X(u0), 0, Zz(u0), X(u1), 0, Zz(u1));                       // top chord
        a.push(X(u0), yb(u0), Zz(u0), X(u1), yb(u1), Zz(u1));             // bottom chord
        a.push(X(u0), (i % 2 ? yb(u0) : 0), Zz(u0), X(u1), (i % 2 ? 0 : yb(u1)), Zz(u1));   // diagonal
      }
      a.push(x, 0, z0, x, -1.2, z0, xt, 0, z1, xt, -7.2, z1);
    });
    for (var j = 0; j <= 4; j++) { var u = j / 4, zz = z0 + (z1 - z0) * u, xx = 4.2 + (4.2 * 0.55 - 4.2) * u; a.push(-xx, 0, zz, xx, 0, zz); }
    return a;
  })();
  var ARM_MAT = api.lineMat(L.accent, 0.45);
  api.zones.forEach(function (zone) {
    var z = zone.index, yS = stationY(z), g = new THREE.Group();
    var ring = [], n = 64;
    for (var i = 0; i < n; i++) {
      var t0 = i / n * Math.PI * 2, t1 = (i + 1) / n * Math.PI * 2;
      ring.push(Math.sin(t0) * RR, 0, Math.cos(t0) * RR, Math.sin(t1) * RR, 0, Math.cos(t1) * RR);
      ring.push(Math.sin(t0) * (RR - 2.4), 0, Math.cos(t0) * (RR - 2.4), Math.sin(t1) * (RR - 2.4), 0, Math.cos(t1) * (RR - 2.4));
    }
    for (var sp = 0; sp < 8; sp++) {
      var ts = sp / 8 * Math.PI * 2 + Math.PI / 8;
      ring.push(Math.sin(ts) * R * 1.3, 0, Math.cos(ts) * R * 1.3, Math.sin(ts) * (RR - 2.4), 0, Math.cos(ts) * (RR - 2.4));
      ring.push(Math.sin(ts) * R * 1.3, -4, Math.cos(ts) * R * 1.3, Math.sin(ts) * (RR - 1.2), 0, Math.cos(ts) * (RR - 1.2)); // strut
      var lamp = api.glow(L.accent2, 2.6, 0.8);
      lamp.position.set(Math.sin(ts) * RR, 0.2, Math.cos(ts) * RR);
      qa.pulse(lamp.material, { amp: 0.1, period: 4 + rnd() * 3, phase: rnd() * 6.28 });
      g.add(lamp);
    }
    g.add(api.segments(ring, api.lineMat(L.accent, 0.7)));
    var deck = new THREE.Mesh(new THREE.RingGeometry(RR - 2.4, RR, 64, 1), new THREE.MeshBasicMaterial({ color: '#0B1824', transparent: true, opacity: 0.55, side: THREE.DoubleSide, depthWrite: false }));
    deck.rotation.x = -Math.PI / 2;
    g.add(deck);
    // a module per page: the zone's own landmark on a docking frame, facing out
    var kind = MARKS.indexOf(zone.mark) >= 0 ? zone.mark : MARKS[z % MARKS.length];
    for (var s = 0; s < Math.max(1, zone.slots); s++) {
      var th = slotAngle(z, s);
      var m = new THREE.Group();
      var frame = new THREE.LineSegments(FRAME_GEO, FRAME_MAT);
      var mk = buildMark(kind, s, s === Math.max(1, zone.slots) - 1);
      mk.scale.setScalar(MSCALE); frame.scale.setScalar(MSCALE * 0.9);
      mk.rotation.y = FACE * Math.PI / 180;
      m.add(frame, mk);
      // station sign: a kit sign on posts, standing behind the module like a gantry
      var sign = api.kit.build('sign', { style: 'glow', variant: 'post', text: zone.label, lit: false, glow: 0.55, h: 0.9, base: 2.3, scale: 3.6 });
      sign.position.set(0, 0, -5);
      m.add(sign);
      // the first module stands on the ring; the others dock on an arm off the trunk, higher up
      if (s > 0) m.add(api.segments(ARM, ARM_MAT));
      m.position.set(Math.sin(th) * (RR - 1.2), 0.2 + slotY(z, s) - yS, Math.cos(th) * (RR - 1.2));
      m.rotation.y = th;
      g.add(m);
    }
    if (z === 0) {
      // technicians on the lowest platform, for scale: two stand in front of the first module, one walks along the deck
      var th0 = slotAngle(0, 0), rs = RR - 1.2;
      var at = function (d) { var a = th0 + d * Math.PI / 180; return [Math.sin(a) * rs, 0.1, Math.cos(a) * rs]; };
      [[18, 3, 2.6], [22, 7, -2.2]].forEach(function (p) {
        var f = api.kit.build('person', { style: 'glow', pose: 'stand', seed: p[1], scale: 1.2 });
        var q = at(p[0]); f.position.set(q[0], q[1], q[2]);
        f.rotation.y = th0 + p[2] * 0.3 + 1.2;
        g.add(f);
      });
      var w = api.kit.build('person', { style: 'glow', pose: 'walk', seed: 11, scale: 1.2 });
      g.add(w);
      api.kit.walkPath(w, [at(30), at(46)], 0.6 * 1.2, { loop: 'pingpong' });
    }
    g.position.y = yS;
    root.add(g);
  });

  // --- light pulses climbing the rails (api.motion.along, slow; data going up the stack) ---
  C.forEach(function (c, k) {
    [0, 0.5].forEach(function (ph) {
      var p = api.glow(L.accent2, 3.4, 0.45);
      root.add(p);
      qa.along(p, [[c[0], H0, c[1]], [c[0], H1, c[1]]], 5, { loop: 'loop', phase: (k * 0.25 + ph) % 1 });
    });
  });

  // --- ground station and the ground grid ---
  var gnd = [];
  [40, 80, 160, 320, 640].forEach(function (r, k) {
    var n = 96;
    for (var i = 0; i < n; i++) {
      var a0 = i / n * Math.PI * 2, a1 = (i + 1) / n * Math.PI * 2;
      gnd.push(Math.sin(a0) * r, BASE, Math.cos(a0) * r, Math.sin(a1) * r, BASE, Math.cos(a1) * r);
    }
  });
  for (var rl = 0; rl < 24; rl++) {
    var ar = rl / 24 * Math.PI * 2;
    gnd.push(Math.sin(ar) * 40, BASE, Math.cos(ar) * 40, Math.sin(ar) * 640, BASE, Math.cos(ar) * 640);
  }
  root.add(api.segments(gnd, api.lineMat(L.dim, 0.12)));
  var hex = [];
  for (var hx = 0; hx < 6; hx++) {
    var h0 = hx / 6 * Math.PI * 2, h1 = (hx + 1) / 6 * Math.PI * 2;
    [16, 24].forEach(function (r) { hex.push(Math.sin(h0) * r, BASE + 0.2, Math.cos(h0) * r, Math.sin(h1) * r, BASE + 0.2, Math.cos(h1) * r); });
    hex.push(Math.sin(h0) * 16, BASE + 0.2, Math.cos(h0) * 16, Math.sin(h0) * 24, BASE + 0.2, Math.cos(h0) * 24);
  }
  root.add(api.segments(hex, api.lineMat(L.accent, 0.5)));
  var beacon = api.glow(L.accent, 30, 0.35);
  beacon.position.set(0, BASE + 1, 0);
  root.add(beacon);

  // --- stars, far away, unaffected by fog ---
  var sp3 = [];
  for (var st = 0; st < 1400; st++) {
    var u = rnd() * 2 - 1, ph = rnd() * Math.PI * 2, rr = 4000;
    var yy = Math.abs(u) * rr * 0.9 + 200;
    var ss = Math.sqrt(1 - u * u) * rr;
    sp3.push(Math.cos(ph) * ss, yy - 600, Math.sin(ph) * ss);
  }
  var sg = new THREE.BufferGeometry();
  sg.setAttribute('position', new THREE.Float32BufferAttribute(sp3, 3));
  S.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: '#BFD8F0', size: 1.6, sizeAttenuation: false, transparent: true, opacity: 0.7, fog: false, depthWrite: false })));

  // --- views ---
  var whole = (H1 - BASE);
  var MID = 4.6, MR = 7.6;              // a module's centre above its station, and its radius
  var view = function (at) {
    if (!at || at.kind === 'cover') return {
      x: 0, y: BASE + whole * 0.52, z: 0, d: whole * 0.62, yaw: 30, pitch: -24, fx: 0.74,
      subject: { x: 0, y: BASE + whole * 0.52, z: 0, r: 60 }
    };
    // the end turns like the last page, so the last move is a climb and a pull-back, not a turn
    if (at.kind === 'end') return {
      x: 0, y: TOP + 20, z: 0, d: 150, yaw: pageAngle(PAGES - 1) / D2R + ALPHA - 20, pitch: 30, fx: 0.72,
      subject: { x: 0, y: TOP + 20, z: 0, r: 34 }
    };
    if (at.zone < 0) return { x: 0, y: BASE + 4, z: 0, d: 70, yaw: 20, pitch: 14, fx: 0.7, subject: { x: 0, y: BASE + 4, z: 0, r: 16 } };
    // aim at the module and stand round the tower from it: the trunk then falls off the right edge
    var th = slotAngle(at.zone, at.slot), rm = RR - 1.2;
    var x = Math.sin(th) * rm, y = slotY(at.zone, at.slot) + MID, z = Math.cos(th) * rm;
    // a page on a console screen: the engine's own shot, facing the screen
    if (at.surface) return Object.assign({}, at.auto, { surface: at.surface });
    // callout pages: the engine frames the pinned points; only the angle is ours (a little round from the module's face)
    if (at.points) return { x: x, y: y, z: z, d: 4.4 * MR, yaw: th / D2R + ALPHA, pitch: 10, fx: 0.5, subject: { x: x, y: y, z: z, r: MR } };
    // the look-at point sits above the module, so the module lands in the lower right, under the text cards
    return { x: x, y: y + 3, z: z, d: 4.4 * MR, yaw: th / D2R + ALPHA, pitch: 12, fx: 0.73, subject: { x: x, y: y, z: z, r: MR } };
  };

  return { view: view };
};
