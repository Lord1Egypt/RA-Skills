/* 3deck space pack: a machine room (a data centre, a server or equipment room) and the things in it: a row of server racks
 * (front: servers and their lights; back: cables, fans and power strips), a power distribution cabinet, a UPS with its
 * battery cabinet, a precision air conditioner. Everything is drawn from boxes and cylinders into the room's merged
 * geometry: no kit elements. build.mjs bundles it only into a deck whose space is a machine room; the catalog entries are in
 * space.json ("pack": "tech"). */
(window.D3SPACE_PACKS = window.D3SPACE_PACKS || []).push((function () {
  var BLACK = '#16181b', UNIT = ['#2a2e33', '#30353b', '#26292d'], TRAY = '#d9b13a', LEDS = ['#3fe07a', '#3fe07a', '#3fe07a', '#4fa8ff', '#f0b040'];
  var seed = 7, rnd = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };

  // the raised floor: 600 mm tiles in a grey grid; the row in front of the racks is perforated (cold air comes up there)
  var floorMap = function (canvasTex, specks) {
    return canvasTex(512, 512, function (g, w, h) {
      var n = 4, t = w / n;
      for (var i = 0; i < n; i++) for (var j = 0; j < n; j++) {
        var l = 76 + ((i * 7 + j * 3) % 5) * 0.8;
        g.fillStyle = 'hsl(210,4%,' + l.toFixed(1) + '%)'; g.fillRect(i * t, j * t, t, t);
        if (j === 1) { g.fillStyle = 'rgba(40,44,48,.55)'; for (var a = 10; a < t - 6; a += 9) for (var b = 10; b < t - 6; b += 9) g.fillRect(i * t + a, j * t + b, 4, 4); }
      }
      specks(g, w, h, 3000, 0.03, 0.08, '40,40,40', 1.4);
      g.fillStyle = 'rgba(30,32,36,.7)';
      for (i = 0; i <= n; i++) { g.fillRect(i * t - 1.5, 0, 3, h); g.fillRect(0, i * t - 1.5, w, 3); }
    });
  };

  // the room: cable trays on hanger rods, a red suppression pipe with nozzles, linear lights between the trays
  var shell = function (x, info) {
    var H = x.H, ZB = x.ZB, ZF = x.ZF, x0 = info.x0 - 0.3, x1 = info.x1 + 2.4, len = x1 - x0, cx = (x0 + x1) / 2, tx;
    [ZB + 0.6, ZB + 2.3].forEach(function (z) {
      var y = H - 0.42;
      x.box('metal', TRAY, len, 0.06, 0.03, cx, y, z - 0.22, 0, 0.004);
      x.box('metal', TRAY, len, 0.06, 0.03, cx, y, z + 0.22, 0, 0.004);
      for (tx = x0 + 0.15; tx < x1; tx += 0.3) x.box('metal', TRAY, 0.025, 0.02, 0.44, tx, y - 0.02, z, 0, 0.002);
      for (tx = x0 + 0.6; tx < x1; tx += 1.5) [-1, 1].forEach(function (s) { x.cyl('metal', '#7d858c', 0.006, 0.42, tx, H - 0.21, z + s * 0.24, 6); });
      // cable bundles lying in the tray
      ['#3a6fb0', '#d8d4c8', '#3a3f45'].forEach(function (c, i) { x.box('fabric', c, len, 0.04, 0.09, cx, y + 0.01, z - 0.12 + i * 0.12, 0, 0.02); });
    });
    x.cyl('metal', '#b8322a', 0.03, len, cx, H - 0.15, ZB + 1.45, 10, 0, 0, Math.PI / 2);
    for (tx = x0 + 1.5; tx < x1; tx += 3) { x.cyl('metal', '#b8322a', 0.012, 0.14, tx, H - 0.24, ZB + 1.45, 8); x.cyl('metal', '#c9ced3', 0.03, 0.03, tx, H - 0.32, ZB + 1.45, 10); }
    for (tx = x0 + 0.9; tx < x1 - 0.6; tx += 1.8) [ZB + 1.45, ZB + 3.6].forEach(function (z) {
      x.box('metal', '#3a3f45', 1.24, 0.05, 0.1, tx, H - 0.08, z, 0, 0.004);
      x.box('glow', '#eef6ff', 1.2, 0.01, 0.06, tx, H - 0.108, z, 0, 0.001);
    });
  };
  // between two stations: a fire extinguisher on its bracket, or an environment sensor panel with its readouts
  var between = function (x, k) {
    if (k % 2 === 0) {
      x.cyl('metal', '#c23a30', 0.085, 0.5, 0, 0.55, 0.12, 16);
      x.sph('metal', '#c23a30', 0.085, 0, 0.8, 0.12);
      x.box('metal', BLACK, 0.06, 0.06, 0.06, 0, 0.88, 0.12, 0, 0.01);
      x.rod('metal', BLACK, [0.03, 0.9, 0.14], [0.11, 0.5, 0.2], 0.012, 0.012, 6);
      x.box('metal', '#5b626a', 0.2, 0.06, 0.06, 0, 0.62, 0.03, 0, 0.004);
    } else {
      x.box('paint', '#e6e8ea', 0.22, 0.3, 0.05, 0, 1.45, 0.025, 0, 0.01);
      x.box('metal', '#0b0e11', 0.16, 0.12, 0.006, 0, 1.5, 0.052, 0, 0.002);
      x.box('glow', '#3fe07a', 0.1, 0.03, 0.004, 0, 1.52, 0.056, 0, 0.001);
      x.box('glow', '#4fa8ff', 0.07, 0.025, 0.004, -0.015, 1.47, 0.056, 0, 0.001);
      x.box('glow', '#3fe07a', 0.02, 0.02, 0.004, 0.07, 1.37, 0.052, 0, 0.001);
    }
  };
  // the near end: a steel door with a vision panel, a card reader, an exit light; a yellow gas-release box beside it
  var nearEnd = function (x, e) {
    var H = x.H, ZB = x.ZB, ZF = x.ZF, wx = e.x - 0.15, cz = e.cz, dz = cz + 0.6;
    x.box('paint', x.F.wall, 0.3, H, ZF - ZB + 0.6, wx, H / 2, cz, 0, 0);
    x.box('metal', '#5b626a', 0.08, 2.2, 1.1, wx + 0.16, 1.1, dz, 0, 0.004);
    x.box('metal', '#8a9299', 0.05, 2.1, 1.0, wx + 0.19, 1.05, dz, 0, 0.006);
    x.box('glass', '#9fb6c6', 0.01, 0.5, 0.18, wx + 0.22, 1.55, dz + 0.25, 0, 0.002);
    x.box('metal', '#c9ced3', 0.04, 0.03, 0.22, wx + 0.23, 1.02, dz - 0.36, 0, 0.004);
    x.box('metal', BLACK, 0.03, 0.14, 0.09, wx + 0.17, 1.2, dz - 0.75, 0, 0.006);
    x.box('glow', '#3fe07a', 0.006, 0.02, 0.02, wx + 0.186, 1.24, dz - 0.75, 0, 0.001);
    x.box('glow', '#3fcf7a', 0.02, 0.14, 0.34, wx + 0.17, 2.35, dz, 0, 0.002);
    x.box('paint', '#e8c33a', 0.1, 0.32, 0.26, wx + 0.2, 1.4, dz - 1.2, 0, 0.01);
    x.cyl('metal', '#c23a30', 0.04, 0.03, wx + 0.26, 1.42, dz - 1.2, 14, 0, 0, Math.PI / 2);
  };
  // a screen on a machine-room wall: a black bracket, a conduit up to the cable tray
  var backing = function (x, s) {
    x.box('metal', BLACK, s.screen * 0.4, s.h * 0.6, 0.04, 0, s.cy, 0.02, 0, 0.004);
    x.cyl('metal', '#7d858c', 0.02, x.H - 0.42 - (s.cy + s.h / 2), s.screen * 0.3, (x.H - 0.42 + s.cy + s.h / 2) / 2, 0.03, 8);
  };

  var items = function (x) {
    var W = x.W, D = x.D, B = x.B, H = x.H, box = x.box, cyl = x.cyl, rod = x.rod, pt = x.pt;
    x.SLOT.servers = 'side'; x.SLOT.pdu = 'side'; x.SLOT.ups = 'side'; x.SLOT.crac = 'side';
    var RW = 0.62, RH = 2.05, RD = 1.1;

    // servers: a row of racks. face "front": servers in their slots with drive bays and status lights, a storage shelf with
    // an amber status display, a blue light bar on top; face "back": cable bundles, fan grilles, red and black power strips
    var nr = function (o) { return Math.max(2, Math.min(5, o.count || 3)); };
    W.servers = function (o) { return nr(o) * RW + 0.3; };
    D.servers = function () { return RD + 0.25; };
    B.servers = function (o) {
      var n = nr(o), back = o.face === 'back', z = 0.08 + RD / 2, zf = z + RD / 2, x0 = -(n - 1) * RW / 2, alert = o.alert !== false;
      seed = 7;
      for (var r = 0; r < n; r++) {
        var cx = x0 + r * RW;
        box('metal', BLACK, RW - 0.01, RH, RD, cx, RH / 2, z, 0, 0.006);
        box('metal', '#0e1012', RW - 0.08, RH - 0.14, 0.01, cx, RH / 2, zf + 0.002, 0, 0.002);
        box('paper', '#e8e8e4', 0.3, 0.05, 0.004, cx, RH - 0.06, zf + 0.008, 0, 0.002);   // the rack's label strip
        box('glow', '#4fa8ff', RW - 0.14, 0.012, 0.004, cx, RH - 0.12, zf + 0.008, 0, 0.001);
        var y = 0.12;
        while (y < RH - 0.22) {
          var u = rnd() < 0.3 ? 0.088 : 0.044, top = y + u;
          if (top > RH - 0.2) break;
          if (rnd() < 0.08) { box('metal', '#1b1e21', RW - 0.1, u - 0.004, 0.01, cx, y + u / 2, zf + 0.006, 0, 0.001); y = top; continue; }   // a blanking panel
          if (!back) {
            box('metal', UNIT[(r + Math.round(y * 50)) % 3], RW - 0.1, u - 0.004, 0.02, cx, y + u / 2, zf + 0.01, 0, 0.002);
            for (var b = 0; b < (u > 0.05 ? 8 : 6); b++) box('metal', '#4a5056', 0.035, u * 0.6, 0.004, cx - 0.2 + b * 0.045, y + u / 2, zf + 0.022, 0, 0.001);
            box('glow', LEDS[Math.floor(rnd() * LEDS.length)], 0.012, 0.012, 0.004, cx + 0.2, y + u * 0.62, zf + 0.022, 0, 0.001);
            box('glow', '#3fe07a', 0.012, 0.012, 0.004, cx + 0.225, y + u * 0.62, zf + 0.022, 0, 0.001);
          } else {
            // the back of a server: fan grilles at the left, a row of network ports with link lights, the power supply at the right
            box('metal', '#24272b', RW - 0.1, u - 0.004, 0.02, cx, y + u / 2, zf + 0.01, 0, 0.002);
            var fr = u * 0.42;
            for (var f = 0; f < 2; f++) {
              cyl('metal', '#454b52', fr, 0.006, cx - 0.16 + f * 0.075, y + u / 2, zf + 0.022, 16, Math.PI / 2);
              cyl('metal', '#15171a', fr * 0.78, 0.008, cx - 0.16 + f * 0.075, y + u / 2, zf + 0.022, 16, Math.PI / 2);
              cyl('metal', '#5b626a', fr * 0.3, 0.01, cx - 0.16 + f * 0.075, y + u / 2, zf + 0.022, 10, Math.PI / 2);
            }
            for (var q = 0; q < 4; q++) {
              box('metal', '#8a9299', 0.018, 0.014, 0.006, cx - 0.03 + q * 0.024, y + u / 2, zf + 0.022, 0, 0.001);
              box('glow', q % 3 === 2 ? '#f0b040' : '#3fe07a', 0.005, 0.004, 0.004, cx - 0.035 + q * 0.024, y + u / 2 + 0.01, zf + 0.024, 0, 0.001);
            }
            box('metal', '#3a3f45', 0.05, u * 0.7, 0.006, cx + 0.1, y + u / 2, zf + 0.022, 0, 0.001);
            box('glow', '#3fe07a', 0.008, 0.008, 0.004, cx + 0.115, y + u / 2, zf + 0.026, 0, 0.001);
            // a patch cord from the first port, out and down to the bundle on the right side of the rack
            if (rnd() < 0.7) rod('fabric', rnd() < 0.5 ? '#3a6fb0' : '#d9b13a', [cx - 0.03 + Math.floor(rnd() * 4) * 0.024, y + u / 2, zf + 0.03], [cx + RW / 2 - 0.13, y + u / 2 - 0.06, zf + 0.07], 0.004, 0.004, 5);
          }
          y = top;
        }
        if (back) {
          // a red and a black power strip up each side, their outlets lit; cable bundles down the middle
          [[-1, '#a8302a'], [1, '#1d2024']].forEach(function (p) {
            box('metal', p[1], 0.05, RH - 0.3, 0.04, cx + p[0] * (RW / 2 - 0.07), RH / 2, zf + 0.05, 0, 0.004);
            for (var q = 0; q < 10; q++) box('glow', '#3fe07a', 0.008, 0.008, 0.004, cx + p[0] * (RW / 2 - 0.07), 0.3 + q * 0.16, zf + 0.072, 0, 0.001);
          });
          // the bundle: cords gathered down the right side, a hook-and-loop tie every 30 cm
          var bx = cx + RW / 2 - 0.13;
          ['#3a6fb0', '#d9b13a', '#3a6fb0', '#c9ced3', '#3a6fb0', '#d9b13a'].forEach(function (c, i) {
            rod('fabric', c, [bx - 0.02 + (i % 3) * 0.018, RH - 0.1, zf + 0.06 + Math.floor(i / 3) * 0.016], [bx - 0.02 + (i % 3) * 0.018, 0.12, zf + 0.06 + Math.floor(i / 3) * 0.016], 0.007, 0.007, 6);
          });
          for (var tY = 0.3; tY < RH - 0.2; tY += 0.3) box('fabric', '#1d2024', 0.07, 0.016, 0.05, bx, tY, zf + 0.068, 0, 0.004);
          rod('fabric', '#3a6fb0', [cx + 0.1, RH, 0.6], [cx + 0.1, H - 0.42, 0.6], 0.03, 0.03, 8);   // up into the tray over the row
        }
      }
      if (!back) {
        // a storage shelf at eye height in the middle rack, its status display amber when something is wrong
        var mx = x0 + Math.floor(n / 2) * RW, my = 1.42;
        box('metal', '#3a3f45', RW - 0.1, 0.13, 0.03, mx, my, zf + 0.016, 0, 0.003);
        box('metal', '#0b0e11', 0.16, 0.06, 0.004, mx - 0.12, my, zf + 0.033, 0, 0.001);
        box('glow', alert ? '#f0b040' : '#3fe07a', 0.12, 0.022, 0.004, mx - 0.12, my + 0.008, zf + 0.036, 0, 0.001);
        box('glow', alert ? '#f04030' : '#3fe07a', 0.02, 0.02, 0.004, mx + 0.2, my, zf + 0.036, 0, 0.001);
        pt(o.name + '.panel', mx - 0.12, my, zf + 0.04, 0.18);
        pt(o.name + '.lights', x0 + RW * (n > 1 ? 1 : 0) + 0.21, 1.0, zf + 0.03, 0.3);
      } else {
        pt(o.name + '.cables', x0 + RW / 2 - 0.13, 1.2, zf + 0.08, 0.35);
        pt(o.name + '.fans', x0 - 0.12, 1.0, zf + 0.03, 0.3);
        pt(o.name + '.power', x0 - RW / 2 + 0.07, 1.0, zf + 0.06, 0.3);
      }
      pt(o.name + '.label', x0, RH - 0.06, zf + 0.01, 0.2);
      pt(o.name, 0, 1.1, zf, n * RW * 0.5);
      return { focus: [0, 1.1, zf - 0.2], r: Math.max(n * RW, RH) * 0.55, lamp: [0, H - 0.5, 1.6] };
    };

    // pdu: a power distribution cabinet: meters behind a glass upper door, rows of breakers below, indicator lamps, a
    // yellow warning triangle
    W.pdu = function () { return 1.1; };
    D.pdu = function () { return 0.8; };
    B.pdu = function (o) {
      var cw = 0.8, ch = 2.0, cd = 0.6, z = 0.05 + cd / 2, zf = z + cd / 2;
      box('metal', '#c9cdd0', cw, ch, cd, 0, ch / 2, z, 0, 0.008);
      box('metal', '#b3b8bc', cw - 0.04, 0.1, 0.01, 0, 0.05, zf + 0.002, 0, 0.002);
      box('metal', '#aeb3b7', 0.01, ch - 0.15, 0.01, 0, ch / 2, zf + 0.004, 0, 0.001);
      // the meters: three round dials and two digital readouts
      box('glass', '#9fb6c6', cw - 0.12, 0.5, 0.006, 0, 1.6, zf + 0.006, 0, 0.002);
      [-0.22, 0, 0.22].forEach(function (mx) {
        cyl('metal', '#f2f2ee', 0.075, 0.01, mx, 1.7, zf + 0.004, 20, Math.PI / 2);
        box('metal', BLACK, 0.004, 0.06, 0.004, mx + 0.01, 1.72, zf + 0.011, 0, 0, 0, -0.6);
      });
      [-0.12, 0.12].forEach(function (mx) { box('metal', '#0b0e11', 0.16, 0.06, 0.004, mx, 1.48, zf + 0.004, 0, 0.001); box('glow', '#f04030', 0.12, 0.03, 0.004, mx, 1.48, zf + 0.007, 0, 0.001); });
      // indicator lamps: three green, one red
      ['#3fe07a', '#3fe07a', '#3fe07a', '#f04030'].forEach(function (c, i) { cyl('glow', c, 0.016, 0.01, -0.15 + i * 0.1, 1.3, zf + 0.006, 12, Math.PI / 2); });
      // the breakers: three rows behind a window
      box('glass', '#9fb6c6', cw - 0.16, 0.56, 0.006, 0, 0.9, zf + 0.006, 0, 0.002);
      for (var r = 0; r < 3; r++) for (var c = 0; c < 8; c++) {
        box('metal', '#f2f2ee', 0.05, 0.1, 0.03, -0.25 + c * 0.072, 0.72 + r * 0.17, zf + 0.004, 0, 0.002);
        box('metal', c === 5 && r === 1 ? '#c23a30' : BLACK, 0.02, 0.03, 0.01, -0.25 + c * 0.072, 0.73 + r * 0.17, zf + 0.022, 0, 0.001);
      }
      // the warning triangle and the handle
      x.put('paint', x.cylG(0.07, 0.07, 0.004, 3), '#e8c33a', 0, 1.98 - 0.12, zf + 0.004, Math.PI / 2, 0, 0);
      box('metal', BLACK, 0.012, 0.05, 0.004, 0, 1.86, zf + 0.008, 0, 0.001);
      box('metal', '#6a7076', 0.03, 0.18, 0.04, cw / 2 - 0.08, 1.1, zf + 0.02, 0, 0.006);
      pt(o.name, 0, 1.2, zf, 0.6);
      pt(o.name + '.meter', 0, 1.62, zf + 0.01, 0.25);
      pt(o.name + '.breakers', 0, 0.9, zf + 0.01, 0.3);
      pt(o.name + '.lights', 0, 1.3, zf + 0.01, 0.18);
      return { focus: [0, 1.2, z], r: 1.0, lamp: [0, H - 0.5, 1.4] };
    };

    // ups: a UPS cabinet with its status screen and load bar, and a battery cabinet beside it, louvred
    W.ups = function () { return 1.6; };
    D.ups = function () { return 1.0; };
    B.ups = function (o) {
      var cw = 0.6, ch = 1.9, cd = 0.85, z = 0.05 + cd / 2, zf = z + cd / 2, ux = -0.32, bx = 0.32;
      box('metal', '#26292d', cw, ch, cd, ux, ch / 2, z, 0, 0.008);
      box('metal', '#26292d', cw, ch, cd, bx, ch / 2, z, 0, 0.008);
      box('metal', '#1b1d20', 0.01, ch - 0.1, 0.01, 0, ch / 2, zf + 0.002, 0, 0.001);
      // the screen: a blue panel with a load bar and readouts; a row of status lights
      box('metal', '#3a3f45', 0.36, 0.26, 0.02, ux, 1.45, zf + 0.01, 0, 0.004);
      box('glow', '#1a3a6a', 0.3, 0.2, 0.004, ux, 1.46, zf + 0.022, 0, 0.001);
      [0.7, 0.45, 0.85].forEach(function (f, i) { box('glow', '#7fc8ff', 0.22 * f, 0.025, 0.004, ux - 0.11 + 0.11 * f, 1.52 - i * 0.05, zf + 0.025, 0, 0.001); });
      ['#3fe07a', '#3fe07a', '#f0b040'].forEach(function (c, i) { cyl('glow', c, 0.012, 0.008, ux - 0.08 + i * 0.08, 1.27, zf + 0.012, 10, Math.PI / 2); });
      for (var i = 0; i < 12; i++) box('metal', '#3a3f45', cw - 0.12, 0.012, 0.012, ux, 0.25 + i * 0.05, zf + 0.008, 0, 0.001);
      // the battery cabinet: louvres top and bottom, a gauge window
      for (i = 0; i < 26; i++) box('metal', '#3a3f45', cw - 0.12, 0.012, 0.012, bx, 0.2 + i * 0.06 + (i > 12 ? 0.04 : 0), zf + 0.008, 0, 0.001);
      box('metal', '#0b0e11', 0.14, 0.05, 0.004, bx, 1.0, zf + 0.012, 0, 0.001);
      box('glow', '#3fe07a', 0.1, 0.02, 0.004, bx - 0.01, 1.0, zf + 0.015, 0, 0.001);
      pt(o.name, 0, 1.0, zf, 0.7);
      pt(o.name + '.screen', ux, 1.46, zf + 0.03, 0.2);
      pt(o.name + '.battery', bx, 0.8, zf + 0.02, 0.35);
      return { focus: [0, 1.1, z], r: 1.0, lamp: [0, H - 0.5, 1.4] };
    };

    // crac: a precision air conditioner: a pale cabinet, the return-air grille across its top, a control screen, the supply
    // grille low down; a drip tray under it and a yellow leak-detection cable round it on the floor
    W.crac = function () { return 2.0; };
    D.crac = function () { return 1.3; };
    B.crac = function (o) {
      var cw = 1.7, ch = 2.0, cd = 0.85, z = 0.06 + cd / 2, zf = z + cd / 2;
      box('metal', '#dfe2e4', cw, ch, cd, 0, ch / 2, z, 0, 0.01);
      for (var i = 0; i < 9; i++) box('metal', '#5b626a', cw - 0.12, 0.018, 0.02, 0, 1.55 + i * 0.045, zf + 0.006, 0, 0.002);   // the return grille
      for (i = 0; i < 6; i++) box('metal', '#5b626a', cw - 0.3, 0.016, 0.02, 0, 0.16 + i * 0.04, zf + 0.006, 0, 0.002);       // the supply grille
      [-1, 1].forEach(function (s) { box('metal', '#c9cdd0', 0.01, 1.05, 0.006, s * 0.1, 0.92, zf + 0.004, 0, 0.001); box('metal', '#8a9299', 0.025, 0.16, 0.03, s * 0.16, 0.95, zf + 0.016, 0, 0.004); });
      box('metal', '#3a3f45', 0.3, 0.2, 0.02, -0.5, 1.25, zf + 0.012, 0, 0.004);
      box('glow', '#7fc8ff', 0.24, 0.14, 0.004, -0.5, 1.25, zf + 0.024, 0, 0.001);
      box('glow', '#3fe07a', 0.04, 0.02, 0.004, -0.42, 1.2, zf + 0.027, 0, 0.001);
      box('metal', '#7d858c', cw + 0.06, 0.012, 0.12, 0, 0.006, zf + 0.06, 0, 0.002);                         // the drip tray's lip
      var lz = zf + 0.4, lw = cw + 0.5;
      [[0, lz, lw, 0.025], [-lw / 2, z + 0.1, 0.025, lz - z]].forEach(function (q) { box('paint', TRAY, q[2], 0.012, q[3] === 0.025 ? 0.025 : q[3], q[0], 0.006, q[3] === 0.025 ? q[1] : (q[1] + lz) / 2, 0, 0.002); });
      box('paint', TRAY, 0.025, 0.012, lz - z - 0.1, lw / 2, 0.006, (z + 0.1 + lz) / 2, 0, 0.002);
      box('metal', '#3a3f45', 0.08, 0.03, 0.05, lw / 2, 0.02, lz, 0, 0.004);
      pt(o.name, 0, 1.1, zf, 0.9);
      pt(o.name + '.screen', -0.5, 1.25, zf + 0.03, 0.18);
      pt(o.name + '.return', 0.2, 1.73, zf + 0.02, 0.3);
      pt(o.name + '.supply', 0.1, 0.26, zf + 0.02, 0.3);
      pt(o.name + '.leak', lw / 2, 0.03, lz, 0.2);
      return { focus: [0, 1.1, z], r: 1.15, lamp: [0, H - 0.5, 1.5] };
    };
  };

  return {
    rooms: function (L) {
      return { machine: { h: 3.3, wall: '#c9cdd1', floor: '#c4c8cc', floorMap: floorMap, floorTile: 2.4, floorRough: 0.45, ceil: '#2a2d31', top: '#3a3f45', slat: '#5a6068', wood: '#5a6068',
        fabric: '#3b4148', felt: '#4a535c', base: '#1d2024', trim: '#22262a', cove: L.accent2 || '#8FB4E8', slot: '#eaf4ff', rug: '#2a2d31', exposure: 0.95,
        thing: '#2b2f34', tint: [0xe6eeff, 0xe8f0ff, 0xcfe0ff], slots: false, backing: backing, shell: shell, between: between, nearEnd: nearEnd } };
    },
    items: items
  };
})());
