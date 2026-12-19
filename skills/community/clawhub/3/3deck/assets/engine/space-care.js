/* 3deck space pack: a clinic (an emergency department, a ward, a treatment room) and the things in it: a hospital bed, a
 * patient monitor, a crash cart with a defibrillator, a ventilator, a triage or reception counter, a row of waiting seats, a
 * hand-wash sink. Everything is drawn from boxes and cylinders into the room's merged geometry: no kit elements. build.mjs
 * bundles it only into a deck whose space is a clinic; the catalog entries are in space.json ("pack": "care"). */
(window.D3SPACE_PACKS = window.D3SPACE_PACKS || []).push((function () {
  var WHITE = '#eef1f0', STEEL = '#b9c0c4', DARK = '#262b30', RED = '#c23a30', SHEET = '#cfe1e6';

  // a monitor face: dark glass, an ECG trace (flat, P, QRS spike, T) in green, a pleth wave in cyan, number blocks at the right
  var ecg = [[0, 0], [0.1, 0], [0.15, 0.08], [0.2, 0], [0.3, 0], [0.33, -0.1], [0.37, 0.95], [0.41, -0.25], [0.45, 0], [0.6, 0], [0.68, 0.22], [0.76, 0], [1, 0]];
  var screen = function (x, w, h, cx, cy, z) {
    x.box('metal', '#0b0e11', w, h, 0.012, cx, cy, z, 0, 0.002);
    var lw = w * 0.64, x0 = cx - w * 0.45, zz = z + 0.008, t = Math.max(0.0025, h * 0.012);
    var line = function (pts, y0, amp, color) {
      for (var i = 1; i < pts.length; i++) x.rod('glow', color, [x0 + pts[i - 1][0] * lw, y0 + pts[i - 1][1] * amp, zz], [x0 + pts[i][0] * lw, y0 + pts[i][1] * amp, zz], t, t, 4);
    };
    var beats = [];
    for (var b = 0; b < 3; b++) ecg.forEach(function (p) { beats.push([(b + p[0]) / 3, p[1]]); });
    line(beats, cy + h * 0.18, h * 0.22, '#3fe07a');
    var pleth = [];
    for (var i = 0; i <= 24; i++) { var u = (i / 24) * 3 % 1; pleth.push([i / 24, Math.max(0, Math.sin(u * Math.PI * 1.4)) * (u < 0.7 ? 1 : 0.3)]); }
    line(pleth, cy - h * 0.22, h * 0.16, '#3fd0e8');
    x.box('glow', '#3fe07a', w * 0.16, h * 0.16, 0.004, cx + w * 0.34, cy + h * 0.22, zz, 0, 0.001);
    x.box('glow', '#3fd0e8', w * 0.16, h * 0.12, 0.004, cx + w * 0.34, cy - h * 0.04, zz, 0, 0.001);
    x.box('glow', '#f0d060', w * 0.12, h * 0.1, 0.004, cx + w * 0.34, cy - h * 0.26, zz, 0, 0.001);
  };
  // castors under a base: four small dark wheels
  var castors = function (x, w, d, cx, cz) {
    [-1, 1].forEach(function (sx) { [-1, 1].forEach(function (sz) { x.cyl('metal', '#1a1d20', 0.045, 0.035, cx + sx * (w / 2 - 0.06), 0.045, cz + sz * (d / 2 - 0.06), 12, 0, 0, Math.PI / 2); }); });
  };

  // the clinic floor: sheet vinyl, pale and lightly flecked, with welded seams every 2 m
  var floorMap = function (canvasTex, specks) {
    return canvasTex(512, 512, function (g, w, h) {
      g.fillStyle = '#d4d8d8'; g.fillRect(0, 0, w, h);
      specks(g, w, h, 9000, 0.05, 0.18, '90,100,105', 1.4); specks(g, w, h, 4000, 0.05, 0.2, '255,255,255', 1.6);
      g.fillStyle = 'rgba(70,80,85,.35)'; g.fillRect(0, 0, w, 1.5);
    });
  };

  // the room: a suspended ceiling with flat light panels, a wayfinding stripe and a bumper rail along the back wall
  var shell = function (x, info) {
    var H = x.H, ZB = x.ZB, ZF = x.ZF, x0 = info.x0 - 0.3, x1 = info.x1 + 2.4, gx, gz;
    for (gx = x0; gx <= x1; gx += 0.6) x.box('metal', '#c9cfd1', 0.024, 0.012, ZF - ZB, gx, H - 0.006, (ZB + ZF) / 2, 0, 0.001);
    for (gz = ZB; gz <= ZF; gz += 0.6) x.box('metal', '#c9cfd1', x1 - x0, 0.012, 0.024, (x0 + x1) / 2, H - 0.006, gz, 0, 0.001);
    for (gx = x0 + 0.9; gx < x1 - 0.6; gx += 2.4) [ZB + 1.5, ZB + 3.9].forEach(function (z) { x.box('glow', '#f4f8fa', 0.56, 0.01, 1.16, gx, H - 0.01, z, 0, 0.001); });
    var accent = x.F.stripe;
    x.box('paint', accent, x1 - x0, 0.09, 0.004, (x0 + x1) / 2, 1.42, ZB + 0.002, 0, 0);
    // the bumper rail on its brackets, and a darker cove skirting
    x.box('wood', '#c9b79a', x1 - x0, 0.1, 0.045, (x0 + x1) / 2, 0.92, ZB + 0.06, 0, 0.012);
    for (gx = x0 + 0.5; gx < x1; gx += 1.2) x.box('metal', STEEL, 0.04, 0.06, 0.05, gx, 0.92, ZB + 0.025, 0, 0.004);
    x.box('paint', '#9aa6aa', x1 - x0, 0.1, 0.006, (x0 + x1) / 2, 0.05, ZB + 0.004, 0, 0);
  };
  // between two stations: a cubicle curtain on its ceiling track, half drawn; or a hand-rub dispenser and a glove box
  var between = function (x, k) {
    var H = x.H;
    if (k % 2 === 0) {
      x.box('metal', STEEL, 0.04, 0.03, 1.6, 0, H - 0.04, 0.8, 0, 0.004);
      for (var i = 0; i < 9; i++) x.box('fabric', i % 2 ? '#8fb7c4' : '#9cc2cd', 0.07, H - 0.75, 0.17, (i % 2 ? 0.02 : -0.02), 0.25 + (H - 0.75) / 2, 0.12 + i * 0.17, 0, 0.03);
      x.box('fabric', '#e8eeee', 0.06, 0.45, 1.55, 0, H - 0.32, 0.82, 0, 0.004);   // the mesh band at the top
    } else {
      x.box('paint', '#f2f4f4', 0.14, 0.24, 0.1, -0.15, 1.25, 0.05, 0, 0.02);
      x.box('metal', '#5aa6d8', 0.06, 0.03, 0.05, -0.15, 1.11, 0.09, 0, 0.004);
      x.box('paint', '#f2f4f4', 0.3, 0.14, 0.12, 0.2, 1.45, 0.06, 0, 0.01);
      ['#4f8fd8', '#8f6fd0', '#5fb87a'].forEach(function (c, j) { x.box('paper', c, 0.08, 0.06, 0.004, 0.1 + j * 0.1, 1.45, 0.122, 0, 0.002); });
    }
  };
  // a screen on a clinic wall: a flat bracket, a cable trunking down to a socket; nothing stands under it
  var backing = function (x, s) {
    x.box('metal', '#9aa3a8', s.screen * 0.4, s.h * 0.6, 0.04, 0, s.cy, 0.02, 0, 0.004);
    x.box('paint', '#f2f4f4', 0.06, s.cy - s.h / 2 - 0.3, 0.03, s.screen * 0.3, (s.cy - s.h / 2 + 0.3) / 2, 0.016, 0, 0.004);
    x.box('paint', '#f2f4f4', 0.1, 0.1, 0.03, s.screen * 0.3, 0.3, 0.016, 0, 0.006);
  };
  // the near end: double doors with porthole windows and kick plates, a green exit light over them
  var nearEnd = function (x, e) {
    var H = x.H, ZB = x.ZB, ZF = x.ZF, wx = e.x - 0.15, cz = e.cz, dz = cz + 0.4;
    x.box('paint', x.F.wall, 0.3, H, ZF - ZB + 0.6, wx, H / 2, cz, 0, 0);
    x.box('metal', STEEL, 0.1, 2.3, 1.9, wx + 0.16, 1.15, dz, 0, 0.004);
    [-1, 1].forEach(function (s) {
      var z = dz + s * 0.46;
      x.box('paint', '#e4e9e8', 0.05, 2.2, 0.88, wx + 0.2, 1.1, z, 0, 0.01);
      x.cyl('glass', '#bcd4e0', 0.15, 0.02, wx + 0.23, 1.55, z, 20, 0, 0, Math.PI / 2);
      x.cyl('metal', STEEL, 0.165, 0.015, wx + 0.225, 1.55, z, 20, 0, 0, Math.PI / 2);
      x.box('metal', '#aab2b6', 0.01, 0.3, 0.84, wx + 0.23, 0.17, z, 0, 0.002);
      x.box('metal', '#8a9296', 0.03, 0.03, 0.3, wx + 0.24, 1.05, z - s * 0.3, 0, 0.004);
    });
    x.box('glow', '#3fcf7a', 0.02, 0.16, 0.38, wx + 0.17, 2.45, dz, 0, 0.002);
  };

  var items = function (x) {
    var W = x.W, D = x.D, B = x.B, H = x.H, box = x.box, cyl = x.cyl, rod = x.rod, pt = x.pt;
    x.SLOT.bed = 'front'; x.SLOT.monitor = 'side'; x.SLOT.crashcart = 'side'; x.SLOT.vent = 'side'; x.SLOT.counter = 'front';
    x.SLOT.seats = 'front'; x.SLOT.sink = 'side';

    // bed: a hospital bed, head to the wall: castor base, a mattress on a raised back, side rails, pillow, an IV pole with a bag
    W.bed = function () { return 1.5; };
    D.bed = function () { return 2.3; };
    B.bed = function (o) {
      var z0 = -1.0, L = 2.1, bw = 0.95, top = 0.62;
      box('metal', '#9aa3a8', bw - 0.1, 0.1, L - 0.2, 0, 0.2, z0 + L / 2, 0, 0.02); castors(x, bw - 0.1, L - 0.2, 0, z0 + L / 2);
      box('metal', STEEL, bw, 0.06, L, 0, top - 0.08, z0 + L / 2, 0, 0.01);
      box('fabric', SHEET, bw - 0.04, 0.14, L * 0.62, 0, top + 0.02, z0 + L * 0.62, 0, 0.05);
      box('fabric', SHEET, bw - 0.04, 0.14, L * 0.4, 0, top + 0.2, z0 + L * 0.2, 0, 0.05, -0.45);
      box('fabric', '#f4f6f6', bw * 0.6, 0.12, 0.34, 0, top + 0.42, z0 + 0.22, 0, 0.05, -0.45);
      box('fabric', '#7fa7b6', bw + 0.01, 0.15, L * 0.34, 0, top + 0.05, z0 + L * 0.8, 0, 0.04);   // a folded blanket at the foot
      box('paint', WHITE, bw + 0.04, 0.75, 0.05, 0, top + 0.2, z0, 0, 0.03);                       // head board
      box('paint', WHITE, bw + 0.04, 0.5, 0.05, 0, top + 0.08, z0 + L, 0, 0.03);                   // foot board
      [-1, 1].forEach(function (s) {
        var rx = s * (bw / 2 + 0.03);
        [0.12, 0.26].forEach(function (y) { box('metal', STEEL, 0.025, 0.025, L * 0.42, rx, top + y, z0 + L * 0.3, 0, 0.008); });
        [0.1, 0.5].forEach(function (f) { box('metal', STEEL, 0.025, 0.3, 0.025, rx, top + 0.12, z0 + L * f, 0, 0.008); });
      });
      // the IV pole at the head, a bag and its line
      var ix = bw / 2 + 0.25, iz = z0 + 0.25;
      cyl('metal', STEEL, 0.014, 2.0, ix, 1.0, iz, 10);
      box('metal', STEEL, 0.3, 0.02, 0.02, ix, 2.0, iz, 0, 0.004);
      box('glass', '#dfeef4', 0.12, 0.2, 0.04, ix + 0.1, 1.85, iz, 0, 0.02);
      rod('metal', '#e8eef0', [ix + 0.1, 1.74, iz], [bw / 2 - 0.1, top + 0.3, z0 + 0.7], 0.003, 0.003, 4);
      [-1, 1].forEach(function (s) { box('metal', '#5b626a', 0.04, 0.03, 0.5, ix, 0.04, iz, s * Math.PI / 4, 0.006); });
      pt(o.name, 0, top + 0.2, z0 + L / 2, 1.1);
      pt(o.name + '.rail', bw / 2 + 0.03, top + 0.2, z0 + L * 0.3, 0.35);
      pt(o.name + '.iv', ix + 0.1, 1.85, iz, 0.25);
      return { focus: [0, 0.8, 0], r: 1.3, lamp: [0, H - 0.6, 1.4] };
    };

    // monitor: a patient monitor on a rolling stand, ECG and pleth traces, numbers at the right
    W.monitor = function () { return 0.8; };
    D.monitor = function () { return 0.7; };
    B.monitor = function (o) {
      var z = 0.35, sy = 1.45;
      cyl('metal', STEEL, 0.02, 1.3, 0, 0.7, z, 10);
      [0, 1, 2, 3, 4].forEach(function (i) { var a = i * 2 * Math.PI / 5; box('metal', '#3a3f45', 0.04, 0.03, 0.32, Math.sin(a) * 0.15, 0.06, z + Math.cos(a) * 0.15, a, 0.006); x.cyl('metal', '#1a1d20', 0.03, 0.03, Math.sin(a) * 0.3, 0.03, z + Math.cos(a) * 0.3, 10, 0, 0, Math.PI / 2); });
      box('paint', '#dfe4e4', 0.46, 0.36, 0.12, 0, sy, z, 0, 0.03);
      screen(x, 0.38, 0.27, 0, sy + 0.01, z + 0.061);
      box('paint', '#3a3f45', 0.1, 0.03, 0.02, 0.14, sy - 0.165, z + 0.061, 0, 0.004);
      pt(o.name, 0, sy, z, 0.35);
      pt(o.name + '.screen', 0, sy, z + 0.07, 0.22);
      return { focus: [0, 1.2, z], r: 0.7, lamp: [0, H - 0.6, 1.2] };
    };

    // crashcart: the red resuscitation trolley: five drawers, a top tray, a defibrillator on top, an oxygen cylinder at its side
    W.crashcart = function () { return 1.3; };
    D.crashcart = function () { return 0.75; };
    B.crashcart = function (o) {
      var cw = 0.75, cd = 0.55, ch = 1.0, z = 0.35;
      castors(x, cw, cd, 0, z);
      box('metal', RED, cw, ch - 0.1, cd, 0, 0.1 + (ch - 0.1) / 2, z, 0, 0.02);
      for (var i = 0; i < 5; i++) {
        var dh = (ch - 0.2) / 5, dy = 0.15 + (i + 0.5) * dh;
        box('metal', '#a8302a', cw - 0.06, dh - 0.02, 0.01, 0, dy, z + cd / 2 + 0.002, 0, 0.004);
        box('metal', '#d9dde0', cw * 0.4, 0.02, 0.025, 0, dy + dh * 0.25, z + cd / 2 + 0.016, 0, 0.006);
      }
      box('metal', '#e6e9ea', cw + 0.04, 0.03, cd + 0.04, 0, ch + 0.015, z, 0, 0.008);
      [-1, 1].forEach(function (s) { box('metal', '#d9dde0', 0.03, 0.06, cd, s * (cw / 2 + 0.01), ch + 0.05, z, 0, 0.006); });
      // the defibrillator: a grey case with a yellow face, a screen with its trace, two paddles in their holders
      var dx = -0.05, dyb = ch + 0.03;
      box('paint', '#4a5056', 0.42, 0.28, 0.32, dx, dyb + 0.14, z, 0, 0.03);
      box('paint', '#e8c33a', 0.42, 0.12, 0.01, dx, dyb + 0.07, z + 0.162, 0, 0.004);
      screen(x, 0.2, 0.14, dx - 0.07, dyb + 0.2, z + 0.162);
      box('glow', '#f04030', 0.04, 0.04, 0.006, dx + 0.12, dyb + 0.2, z + 0.164, 0, 0.002);
      [-1, 1].forEach(function (s) { box('paint', '#2a2e33', 0.08, 0.1, 0.16, dx + 0.27 + s * 0.05, dyb + 0.07, z - 0.02, 0, 0.02); });
      rod('metal', '#1a1d20', [dx + 0.22, dyb + 0.12, z - 0.1], [dx + 0.36, dyb - 0.2, z - 0.25], 0.008, 0.008, 6);
      // oxygen: a green cylinder in a bracket on the side
      var ox = cw / 2 + 0.12;
      cyl('metal', '#2f8a4e', 0.08, 0.8, ox, 0.62, z, 16);
      x.sph('metal', '#2f8a4e', 0.08, ox, 1.02, z);
      cyl('metal', '#c9ced3', 0.025, 0.1, ox, 1.1, z, 10);
      box('metal', '#9aa3a8', 0.2, 0.03, 0.04, ox - 0.05, 0.85, z, 0, 0.004);
      pt(o.name, 0, 0.7, z + 0.2, 0.6);
      pt(o.name + '.drawers', 0, 0.55, z + cd / 2, 0.4);
      pt(o.name + '.defib', dx, dyb + 0.18, z + 0.16, 0.25);
      pt(o.name + '.oxygen', ox, 0.8, z, 0.3);
      return { focus: [0, 0.8, z], r: 0.8, lamp: [0, H - 0.6, 1.2] };
    };

    // vent: a ventilator on its stand: a wheeled base, a white unit with a touch screen, a blue breathing hose on an arm
    W.vent = function () { return 0.9; };
    D.vent = function () { return 0.7; };
    B.vent = function (o) {
      var z = 0.35;
      castors(x, 0.55, 0.55, 0, z);
      box('metal', '#3a3f45', 0.55, 0.06, 0.55, 0, 0.1, z, 0, 0.01);
      cyl('metal', STEEL, 0.03, 0.85, 0, 0.55, z, 10);
      box('paint', WHITE, 0.42, 0.38, 0.32, 0, 1.15, z, 0, 0.04);
      box('paint', '#dfe4e4', 0.36, 0.3, 0.06, 0, 1.52, z + 0.06, 0, 0.03, -0.3);
      screen(x, 0.3, 0.22, 0, 1.53, z + 0.1);
      box('metal', STEEL, 0.03, 0.03, 0.4, 0.23, 1.3, z + 0.1, 0, 0.006);
      var hose = [[0.18, 1.05, z + 0.17], [0.32, 0.95, z + 0.35], [0.42, 1.1, z + 0.5], [0.38, 1.32, z + 0.32]];
      for (var i = 1; i < hose.length; i++) rod('metal', '#6fb1e0', hose[i - 1], hose[i], 0.022, 0.022, 10);
      pt(o.name, 0, 1.2, z, 0.5);
      pt(o.name + '.screen', 0, 1.53, z + 0.12, 0.2);
      pt(o.name + '.hose', 0.36, 1.05, z + 0.4, 0.2);
      return { focus: [0, 1.1, z], r: 0.7, lamp: [0, H - 0.6, 1.2] };
    };

    // counter: a triage or reception counter: a white front with a raised wood ledge, a monitor, a nurse behind it, a
    // vital-signs monitor on a stand at its end
    W.counter = function (o) { return o.monitor === false ? 2.6 : 3.2; };
    D.counter = function () { return 1.6; };
    B.counter = function (o) {
      var cw = 2.4, ch = 1.05, cz = 0.2;
      box('paint', WHITE, cw, ch, 0.12, 0, ch / 2, cz + 0.3, 0, 0.02);
      box('paint', x.F.stripe, cw, 0.08, 0.004, 0, 0.75, cz + 0.362, 0, 0);
      box('wood', '#c9b79a', cw + 0.06, 0.04, 0.3, 0, ch + 0.02, cz + 0.3, 0, 0.01);
      box('paint', '#e4e8e8', cw, 0.04, 0.7, 0, 0.74, cz - 0.1, 0, 0.01);
      box('paint', '#dfe4e4', 0.04, 0.74, 0.7, -cw / 2 + 0.02, 0.37, cz - 0.1, 0, 0.01);
      // a monitor on the desk, its back to us, a keyboard
      box('metal', DARK, 0.5, 0.32, 0.03, -0.4, 1.0, cz - 0.05, 0, 0.01);
      box('metal', DARK, 0.06, 0.2, 0.04, -0.4, 0.84, cz - 0.08, 0, 0.006);
      box('metal', '#3a3f45', 0.4, 0.02, 0.14, -0.4, 0.77, cz - 0.25, 0, 0.004);
      if (o.person !== false) x.place('person', { pose: 'stand', seed: 64 }, 0.35, 0, cz - 0.6, 0);
      if (o.monitor !== false) {
        var mx = cw / 2 + 0.45, mz = cz + 0.2;
        cyl('metal', STEEL, 0.02, 1.15, mx, 0.6, mz, 10);
        [0, 1, 2, 3, 4].forEach(function (i) { var a = i * 2 * Math.PI / 5; box('metal', '#3a3f45', 0.04, 0.03, 0.3, mx + Math.sin(a) * 0.14, 0.06, mz + Math.cos(a) * 0.14, a, 0.006); });
        box('paint', '#dfe4e4', 0.36, 0.3, 0.1, mx, 1.3, mz, 0, 0.03);
        screen(x, 0.3, 0.22, mx, 1.31, mz + 0.051);
        pt(o.name + '.monitor', mx, 1.3, mz + 0.06, 0.2);
      }
      pt(o.name, 0, 1.0, cz + 0.3, 1.2);
      if (o.person !== false) pt(o.name + '.person', 0.35, 1.5, cz - 0.6, 0.35);
      return { focus: [0, 1.0, cz], r: 1.4, lamp: [0, H - 0.6, 1.3] };
    };

    // seats: a row of linked waiting seats on a steel beam
    W.seats = function (o) { return Math.max(2, Math.min(6, o.count || 4)) * 0.58 + 0.4; };
    D.seats = function () { return 0.8; };
    B.seats = function (o) {
      var n = Math.max(2, Math.min(6, o.count || 4)), sw = 0.52, x0 = -(n - 1) * 0.29, c = x.F.seat;
      box('metal', '#5b626a', n * 0.58, 0.05, 0.06, 0, 0.36, 0, 0, 0.01);
      [-1, 1].forEach(function (s) { var lx = s * (n * 0.29 - 0.15); box('metal', '#5b626a', 0.05, 0.36, 0.05, lx, 0.18, -0.1, 0, 0.006); box('metal', '#5b626a', 0.05, 0.36, 0.05, lx, 0.18, 0.15, 0, 0.006); box('metal', '#4a5056', 0.06, 0.02, 0.5, lx, 0.01, 0.02, 0, 0.004); });
      for (var i = 0; i < n; i++) {
        var sx = x0 + i * 0.58;
        box('felt', c, sw, 0.06, 0.46, sx, 0.44, 0.02, 0, 0.03);
        box('felt', c, sw, 0.42, 0.06, sx, 0.72, -0.2, 0, 0.03, 0.12);
        if (i < n - 1) box('metal', '#5b626a', 0.04, 0.2, 0.36, sx + 0.29, 0.58, 0.02, 0, 0.008);
      }
      pt(o.name, 0, 0.6, 0, n * 0.3);
      return { focus: [0, 0.6, 0], r: n * 0.32, lamp: [0, H - 0.6, 1.0] };
    };

    // sink: a hand-wash basin on the wall, an elbow tap, a soap dispenser and a towel box above it
    W.sink = function () { return 0.9; };
    D.sink = function () { return 0.6; };
    B.sink = function (o) {
      box('ceramic', '#f6f8f8', 0.55, 0.16, 0.42, 0, 0.84, 0.22, 0, 0.04);
      box('ceramic', '#dfe5e6', 0.45, 0.02, 0.3, 0, 0.91, 0.24, 0, 0.01);
      box('ceramic', '#f6f8f8', 0.1, 0.5, 0.1, 0, 0.5, 0.08, 0, 0.02);
      cyl('metal', '#d9dde0', 0.018, 0.22, 0, 1.03, 0.1, 10);
      rod('metal', '#d9dde0', [0, 1.13, 0.1], [0, 1.1, 0.24], 0.014, 0.014, 8);
      box('metal', '#d9dde0', 0.18, 0.02, 0.02, 0, 1.02, 0.1, 0, 0.004);
      box('paint', '#f2f4f4', 0.12, 0.22, 0.1, -0.33, 1.28, 0.05, 0, 0.02);
      box('metal', '#5aa6d8', 0.06, 0.03, 0.05, -0.33, 1.15, 0.09, 0, 0.004);
      box('paint', '#f2f4f4', 0.3, 0.36, 0.12, 0.2, 1.42, 0.06, 0, 0.02);
      box('paper', '#ffffff', 0.18, 0.03, 0.02, 0.2, 1.25, 0.12, 0, 0.004);
      box('glass', '#cfe0e6', 0.5, 0.4, 0.006, 0, 1.6, 0.004, 0, 0.002);
      pt(o.name, 0, 0.95, 0.25, 0.35);
      pt(o.name + '.soap', -0.33, 1.28, 0.1, 0.15);
      return { focus: [0, 1.1, 0.2], r: 0.6, lamp: [0, H - 0.6, 1.0] };
    };
  };

  return {
    rooms: function (L) {
      return { clinic: { h: 3.0, wall: '#e3e9e8', floor: '#c9cfd0', floorMap: floorMap, floorTile: 4, floorRough: 0.32, ceil: '#f1f3f3', top: '#cfd6d6', slat: '#a9bcbc', wood: '#c9b79a',
        fabric: '#6f8f9a', felt: '#6f9aa6', base: '#a3adb0', trim: '#8a9497', cove: L.accent2 || '#8FB4E8', slot: '#ffffff', rug: '#9aa5a8', exposure: 1.0,
        stripe: '#4f9a96', seat: '#4f8fa8', thing: '#e9ecec', slots: false, backing: backing, shell: shell, between: between, nearEnd: nearEnd } };
    },
    items: items
  };
})());
