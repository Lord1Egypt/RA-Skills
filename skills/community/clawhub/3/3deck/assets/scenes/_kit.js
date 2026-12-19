/* 3deck QA scene: every kit element in every style, for looking at (not a demo for audiences).
 *
 * Three rows 40 m apart along -Z: glow (front), real, toon. Each row repeats the same line of elements along +X:
 * lamps, bench, trees, people, solar array, a sign, a table with a desk lamp, a monitor and a book, then a wall with
 * windows, a wall lamp, a wall sign, a picture frame, a whiteboard and a plaque.
 * window.__kitShot = {x,y,z,d,yaw,pitch,fx} overrides the camera (used by the QA script, then call __3deck.release()).
 */
window.D3SCENE = function (THREE, api) {
  var S = api.scene, kit = api.kit;
  window.__kitQA = api;   // QA hook
  S.background = new THREE.Color('#0e131a');
  S.fog = null;
  S.add(new THREE.HemisphereLight(0xdfe7f2, 0x3a3f46, 0.8));
  var sun = new THREE.DirectionalLight(0xfff1dc, 0.85); sun.position.set(-20, 30, 40); S.add(sun);
  var GAP = 40, XEND = 96;
  var ROWS = [
    { style: 'glow', name: 'GLOW', ground: '#070b10', wall: '#0a1017', col: '#4FD8FF' },
    { style: 'real', name: 'REAL', ground: '#565b60', wall: '#b9b2a3', col: '#e8edf2' },
    { style: 'toon', name: 'TOON', ground: '#e4d8b8', wall: '#efe3c8', col: '#232846' }
  ];
  var mat = function (hex) { var c = new THREE.Color(hex); if (api.renderer.outputEncoding === THREE.sRGBEncoding) c.convertSRGBToLinear(); return new THREE.MeshStandardMaterial({ color: c, roughness: 0.9, metalness: 0 }); };
  var slab = function (m, w, h, d, x, y, z) { var b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); S.add(b); return b; };
  var tag = function (text, x, z, row) {
    var s = api.label(text, { height: 0.42, px: 40, frame: false, color: row.col, opacity: 0.95, fog: false });
    s.position.set(x, 0.3, z); S.add(s);
  };
  var walkers = [];

  ROWS.forEach(function (row, r) {
    var z0 = -r * GAP, st = row.style;
    var put = function (name, opts, x, y, z, label) {
      var g = kit.build(name, Object.assign({ style: st }, opts));
      g.position.set(x, y || 0, z0 + (z || 0)); S.add(g);
      if (label) tag(label, x, z0 + 1.8, row);
      return g;
    };
    slab(mat(row.ground), XEND + 20, 0.4, 24, XEND / 2 - 4, -0.2, z0 + 4);
    if (st === 'glow') {
      var pts = [], i;
      for (i = -8; i <= XEND + 8; i += 4) pts.push(i, 0.01, z0 - 8, i, 0.01, z0 + 16);
      for (i = -8; i <= 16; i += 4) pts.push(-8, 0.01, z0 + i, XEND + 8, 0.01, z0 + i);
      S.add(api.segments(pts, api.lineMat(api.look.dim, 0.16)));
    }
    var big = api.label(row.name, { height: 2.4, px: 80, frame: false, color: row.col, opacity: 0.95, fog: false });
    big.position.set(-6, 1.4, z0 + 2); S.add(big);

    // free-standing
    var lamp = put('lamp', { variant: 'street' }, 2, 0, 0, 'street lamp');
    if (lamp.userData.halo && st === 'glow') api.motion.pulse(lamp.userData.halo.material, { amp: 0.1, period: 5 });
    put('lamp', { variant: 'path' }, 7, 0, 0, 'path lamp');
    put('bench', {}, 11, 0, 0, 'bench');
    [['round', 16], ['cone', 21], ['broad', 26]].forEach(function (t) {
      var tr = put('tree', { kind: t[0] }, t[1], 0, 0, 'tree ' + t[0]);
      api.motion.sway(tr, { axis: 'xz', amp: 0.015, speed: 0.3 });
    });
    put('person', { pose: 'sit', seat: 0.45, seed: 11 }, 11, 0, 0.0);
    put('person', { pose: 'stand', seed: 3 }, 31, 0, 0, 'person');
    var wk = put('person', { pose: 'walk', seed: 5 }, 34, 0, 4, 'walk');
    walkers.push([wk, z0]);
    put('person', { pose: 'point', seed: 8, target: [2, 1.9, 3] }, 38, 0, 0, 'point');
    put('person', { pose: 'umbrella', seed: 2 }, 42, 0, 0, 'umbrella');
    put('person', { pose: 'stand', variant: 'astronaut' }, 46, 0, 0, 'astronaut');
    put('solarArray', { rows: 2, cols: 3 }, 55, 0, -1, 'solar array');
    put('sign', { variant: 'post', text: 'Storage', lit: false }, 65, 0, 0, 'post sign');
    // table with a desk lamp, a monitor and a book
    slab(mat(st === 'toon' ? '#c9a77a' : st === 'glow' ? '#0b1218' : '#8a6a4a'), 4.2, 0.1, 1.0, 72, 0.7, z0 - 0.0);
    [-1.9, 1.9].forEach(function (dx) { slab(mat(st === 'glow' ? '#0b1218' : '#5a4630'), 0.08, 0.7, 0.8, 72 + dx, 0.35, z0); });
    put('lamp', { variant: 'desk' }, 70.6, 0.75, 0.0);
    put('screen', {}, 72.4, 0.75, -0.1, 'desk lamp / monitor / book');
    var bk = put('book', { open: st === 'real' ? 1 : st === 'toon' ? 0.5 : 0, surface: st === 'real' ? 'qa.book' : undefined }, 73.9, 0.76, 0.1);
    put('lamp', { variant: 'desk', on: false }, 74.9, 0.75, 0.0);

    // wall cluster
    var wx = 80;
    slab(mat(row.wall), 34, 3.8, 0.3, wx + 15, 1.9, z0 - 0.15);
    var Wp = function (name, opts, x, y, label) { var g = put(name, opts, x, y, 0); tag(label, x, z0 + 1.8, row); return g; };
    Wp('window', { lit: true, tone: 'warm' }, wx + 1.5, 1.0, 'window lit warm');
    Wp('window', { lit: true, tone: 'cool', curtains: true }, wx + 4.5, 1.0, 'cool + curtains');
    Wp('window', { lit: true, tone: 'warm', figure: true }, wx + 7.5, 1.0, 'figure');
    Wp('window', { lit: false }, wx + 10.5, 1.0, 'unlit');
    Wp('lamp', { variant: 'wall' }, wx + 13, 2.2, 'wall lamp');
    Wp('sign', { variant: 'wall', text: 'Compute' }, wx + 16, 1.5, 'wall sign');
    Wp('frame', { seed: 4, w: 1.1, h: 0.8 }, wx + 19.5, 1.7, 'picture frame');
    Wp('frame', { w: 1.1, h: 0.8, surface: st === 'real' ? 'qa.frame' : undefined }, wx + 21.6, 1.7, 'blank mat');
    Wp('board', {}, wx + 25, 1.7, 'whiteboard');
    Wp('plaque', { w: 0.5, h: 0.28 }, wx + 28, 1.6, 'plaque');
  });

  // walking people: a short path along the front of each row
  walkers.forEach(function (w) { kit.walkPath(w[0], [[34, 0, w[1] + 4], [41, 0, w[1] + 4]], 0.7); });

  var view = function (at) {
    if (window.__kitShot) return window.__kitShot;
    var k = at && at.index != null ? at.index : 0, r = k % 3;
    if (!at || at.kind === 'cover') return { x: 50, y: 3, z: -GAP, d: 190, yaw: 12, pitch: 28, fx: 0.62 };
    return { x: 20 + (k * 7) % 60, y: 2, z: -r * GAP, d: 22, yaw: -10 + k * 6, pitch: 10, fx: 0.72 };
  };
  return { view: view, tick: function () { return false; } };
};
