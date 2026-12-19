/* 3deck space pack: a factory hall and the things in it (a production line, machines, pallet racking, a staging lane with a
 * forklift, a loading dock with a truck backed in, an inspection bench). build.mjs bundles it, with kit-industry.js, only
 * into a deck whose space is a factory; the catalog entries are in space.json ("pack": "factory"). */
(window.D3SPACE_PACKS = window.D3SPACE_PACKS || []).push((function () {
  var TAPE = '#d9b13a', INK = '#1d1f22', STEEL = '#3b4148';
  // the cable tray runs just under the trusses' bottom chord (H - 1.0) and over the top of the racking (3 levels, 3.95 m)
  var trayY = function (H) { return H - 1.15; };

  // a strip of floor tape from (x0, z0) to (x1, z1), axis-aligned
  var tape = function (x, x0, z0, x1, z1, w, color) {
    var dx = Math.abs(x1 - x0), dz = Math.abs(z1 - z0);
    x.box('paint', color || TAPE, Math.max(dx, w), 0.004, Math.max(dz, w), (x0 + x1) / 2, 0.003, (z0 + z1) / 2, 0, 0.001);
  };
  var outline = function (x, x0, z0, x1, z1) {
    tape(x, x0, z0, x1, z0, 0.07); tape(x, x0, z1, x1, z1, 0.07); tape(x, x0, z0, x0, z1, 0.07); tape(x, x1, z0, x1, z1, 0.07);
  };
  // the pieces of a wall run [a, b] that no opening reaching down to the floor cuts
  var runs = function (x, a, b) {
    var out = [], at = a;
    x.openings.filter(function (o) { return o.y0 < 0.2; }).sort(function (p, q) { return p.x0 - q.x0; }).forEach(function (o) {
      if (o.x0 > at) out.push([at, Math.min(o.x0, b)]); at = Math.max(at, o.x1);
    });
    if (at < b) out.push([at, b]);
    return out;
  };

  // a screen on a factory wall: a powder-coated panel with a conduit up to the cable tray, a steel cabinet and an extinguisher
  var backing = function (x, s) {
    var pw = s.w - 0.3, top = s.cy + s.h / 2 + 0.3, bot = s.cy - s.h / 2 - 0.35;
    x.box('metal', '#4a5058', pw, top - bot, 0.03, 0, (top + bot) / 2, 0.016, 0, 0.004);
    x.box('metal', '#2a2e33', pw + 0.06, 0.05, 0.05, 0, top, 0.03, 0, 0.004);
    x.cyl('metal', '#7d858c', 0.025, trayY(x.H) - top, -pw / 2 + 0.12, (trayY(x.H) + top) / 2, 0.05, 8);
    x.box('metal', '#2a2e33', 0.5, 0.9, 0.32, pw / 2 - 0.25, 0.45, 0.18, 0, 0.01);
    x.box('metal', '#c8372d', 0.16, 0.42, 0.16, -pw / 2 + 0.25, 0.42, 0.12, 0, 0.04);
  };
  // between two stations: a steel column against the wall, its foot wrapped in yellow and black
  var column = function (x) {
    var H = x.H;
    x.box('metal', STEEL, 0.32, H, 0.03, 0, H / 2, 0.015, 0, 0.002);
    x.box('metal', STEEL, 0.03, H, 0.3, 0, H / 2, 0.16, 0, 0.002);
    x.box('metal', STEEL, 0.32, H, 0.03, 0, H / 2, 0.3, 0, 0.002);
    x.box('metal', '#2a2e33', 0.5, 0.03, 0.5, 0, 0.015, 0.16, 0, 0.002);
    for (var i = 0; i < 8; i++) x.box('paint', i % 2 ? INK : TAPE, 0.4, 0.15, 0.4, 0, 0.075 + i * 0.15, 0.16, 0, 0.004);
  };
  // the hall: roof trusses and purlins, high-bay lamps over the stations, a cable tray, clerestory windows, a dado band and
  // the yellow walkway along the front of the stations
  var shell = function (x, info) {
    var H = x.H, ZB = x.ZB, ZF = x.ZF, x0 = info.x0 - 0.3, x1 = info.x1 + 2.4, i, tx;
    for (tx = x0 + 1.2; tx < x1; tx += 6) {
      var yt = H - 0.12, yb = H - 1.0, n = 6, step = (ZF - ZB) / n;
      x.box('metal', STEEL, 0.12, 0.14, ZF - ZB, tx, yt, (ZF + ZB) / 2, 0, 0.004);
      x.box('metal', STEEL, 0.1, 0.1, ZF - ZB, tx, yb, (ZF + ZB) / 2, 0, 0.004);
      for (i = 0; i <= n; i++) {
        var z = ZB + i * step;
        x.box('metal', STEEL, 0.05, yt - yb, 0.05, tx, (yt + yb) / 2, z, 0, 0.002);
        if (i < n) x.rod('metal', STEEL, [tx, i % 2 ? yt : yb, z], [tx, i % 2 ? yb : yt, z + step], 0.025, 0.025, 6);
      }
    }
    for (i = 0; i < 5; i++) x.box('metal', '#2e3237', x1 - x0, 0.1, 0.08, (x0 + x1) / 2, H - 0.25, ZB + 0.6 + i * (ZF - ZB - 1.2) / 4, 0, 0.003);
    // high-bay lamps: a housing, a reflector and a bright lens, two to a station and one between
    var lamps = [];
    info.X.forEach(function (cx, k) {
      var hw = info.stations[k].hw; lamps.push(cx - hw * 0.45, cx + hw * 0.45);
    });
    lamps.forEach(function (lx) {
      var ly = H - 1.55, lz = ZB + 2.6;
      x.rod('metal', '#2a2e33', [lx, H - 1.0, lz], [lx, ly + 0.3, lz], 0.01, 0.01, 6);
      x.cyl('metal', '#3b4148', 0.14, 0.22, lx, ly + 0.2, lz, 14);
      x.put('metal', x.cylG(0.17, 0.36, 0.26, 20), '#8a9299', lx, ly - 0.02, lz);
      x.put('glow', x.cylG(0.33, 0.33, 0.012, 20), '#f2f6fa', lx, ly - 0.15, lz);
    });
    // cable tray along the back wall, on brackets
    x.box('metal', '#7d858c', x1 - x0, 0.08, 0.36, (x0 + x1) / 2, trayY(H), ZB + 0.3, 0, 0.004);
    for (tx = x0 + 1.5; tx < x1; tx += 3) x.box('metal', '#5b626a', 0.04, 0.04, 0.5, tx, trayY(H) + 0.06, ZB + 0.25, 0, 0.004);
    // clerestory: a band of frosted panes high on the back wall, with mullions
    var sky = { day: '#dfe8f0', dusk: '#8a7a8a', night: '#22304a' }[x.MOOD] || '#22304a', wy = H - 1.05, wh = 0.7;
    x.box('glow', sky, x1 - x0, wh, 0.01, (x0 + x1) / 2, wy, ZB + 0.005, 0, 0.001);
    for (tx = x0; tx < x1; tx += 1.5) x.box('metal', '#1b1d20', 0.05, wh + 0.06, 0.04, tx, wy, ZB + 0.02, 0, 0.002);
    x.box('metal', '#1b1d20', x1 - x0, 0.05, 0.05, (x0 + x1) / 2, wy - wh / 2, ZB + 0.025, 0, 0.002);
    x.box('metal', '#1b1d20', x1 - x0, 0.05, 0.05, (x0 + x1) / 2, wy + wh / 2, ZB + 0.025, 0, 0.002);
    // a darker dado band along the foot of the back wall, broken by doors: paint, 2 mm proud, so the wall's panel joints (3 mm)
    // run on over it and a board or a poster hung over it (its back 4 mm out) stays in front of it
    runs(x, x0, x1).forEach(function (r) { x.box('paint', '#3e444b', r[1] - r[0], 1.2, 0.002, (r[0] + r[1]) / 2, 0.6, ZB + 0.001, 0, 0); });
    // the walkway: two yellow lines along the front of the stations
    var deep = info.stations.reduce(function (m, s) { return Math.max(m, s.depth); }, 0);
    var zw = Math.min(ZB + deep + 0.35, ZF - 2.4);
    tape(x, info.x0 + 0.4, zw, info.x1 - 0.4, zw, 0.1); tape(x, info.x0 + 0.4, zw + 1.5, info.x1 - 0.4, zw + 1.5, 0.1);
  };

  // the near end of the hall: a block wall with a closed roller door, a fire exit with its green sign, the high windows
  var nearEnd = function (x, e) {
    var H = x.H, ZB = x.ZB, ZF = x.ZF, wx = e.x - 0.15, cz = e.cz, dw = 4.2, dh = 4.0, dz = cz + 0.6;
    x.box('paint', x.F.wall, 0.3, H, ZF - ZB + 0.6, wx, H / 2, cz, 0, 0);
    x.box('paint', '#3e444b', 0.003, 1.2, ZF - ZB, wx + 0.1515, 0.6, cz, 0, 0);
    x.box('metal', '#5b626a', 0.4, 0.5, dw + 0.4, wx + 0.35, dh + 0.25, dz, 0, 0.02);
    for (var i = 0; i < 16; i++) x.box('metal', i % 2 ? '#8a9299' : '#7d858c', 0.04, dh / 16 - 0.006, dw, wx + 0.18, (i + 0.5) * dh / 16, dz, 0, 0.003);
    [-1, 1].forEach(function (s) { x.box('metal', TAPE, 0.12, dh, 0.12, wx + 0.2, dh / 2, dz + s * (dw / 2 + 0.06), 0, 0.004); });
    var ez = dz - dw / 2 - 1.3;
    x.box('metal', '#4a5058', 0.06, 2.1, 1.0, wx + 0.17, 1.05, ez, 0, 0.004);
    x.box('metal', '#c9ced3', 0.03, 0.04, 0.3, wx + 0.22, 1.0, ez + 0.3, 0, 0.004);
    x.box('glow', '#3fcf7a', 0.02, 0.18, 0.4, wx + 0.18, 2.35, ez, 0, 0.002);
    x.box('glow', x.MOOD === 'day' ? '#dfe8f0' : x.MOOD === 'dusk' ? '#8a7a8a' : '#22304a', 0.01, 0.7, ZF - ZB - 0.8, wx + 0.16, H - 1.05, cz, 0, 0.001);
  };

  var items = function (x) {
    var W = x.W, D = x.D, B = x.B, H = x.H, USED = x.USED, box = x.box, place = x.place, pt = x.pt;
    x.SLOT.line = 'front'; x.SLOT.machine = 'side'; x.SLOT.rack = 'side'; x.SLOT.pallets = 'front'; x.SLOT.inspect = 'front';

    // line: a conveyor along the wall with a work cell for each step, a robot, a worker or a machine hood over the belt
    // (by, one per step; robot, person, machine in turn by default), each cell outlined in yellow tape
    var CELL = 1.9, steps = function (o) { return x.LIST(o, 'steps', ['a', 'b', 'c']).slice(0, 4); };
    W.line = function (o) { return steps(o).length * CELL + 0.8; };
    D.line = function () { return 2.1; };
    B.line = function (o) {
      var st = steps(o), n = st.length, len = n * CELL + 0.4, bz = 0.35, by = o.by || [], turn = ['robot', 'person', 'machine'];
      place('conveyor', { len: len, gap: CELL / 2 }, 0, 0, bz, 0);
      st.forEach(function (name, i) {
        var cx = -len / 2 + 0.2 + (i + 0.5) * CELL, kind = by[i] || turn[i % 3], py = 1.25, pz = bz - 0.3;
        if (kind === 'machine') { place('machine', { tunnel: true, w: 1.3, d: 1.0, belt: 0.85, status: 'run' }, cx, 0, bz, 0); py = 1.4; pz = bz; }
        else if (kind === 'person') {
          place('person', { pose: 'stand', seed: 31 + i * 7 }, cx, 0, bz - 0.72, 0);
          box('metal', '#5b626a', 0.05, 0.95, 0.05, cx + 0.62, 0.475, bz - 0.55, 0, 0.01);
          place('bin', { w: 0.4, d: 0.3, h: 0.18 }, cx + 0.62, 0.95, bz - 0.55, 0);
        } else place('robot', { reach: 1.3 }, cx, 0, bz - 0.85, 0);
        outline(x, cx - CELL / 2 + 0.1, bz - 1.35, cx + CELL / 2 - 0.1, bz + 0.6);
        pt(o.name + '.' + name, cx, py, pz, 0.7);
      });
      pt(o.name, 0, 1.1, bz, len * 0.5);
      return { focus: [0, 1.0, 0], r: len * 0.55, lamp: [0, H - 1.6, 1.2] };
    };

    // machine: a machining cell against the wall; status lights its stack light
    W.machine = function () { return 2.7; };
    D.machine = function () { return 1.8; };
    B.machine = function (o) {
      place('machine', { status: o.status || 'run' }, 0.25, 0, 0.9, 0);
      pt(o.name, 0.25, 1.2, 1.65, 1.1);
      pt(o.name + '.panel', 0.25 + 0.74, 1.3, 1.85, 0.3);
      pt(o.name + '.light', 0.25 + 0.75, 2.35, 0.35, 0.25);
      return { focus: [0.2, 1.1, 0.9], r: 1.5, lamp: [0, H - 1.6, 2.2] };
    };

    // rack: pallet racking against the wall; cart: a picking trolley in front of it
    var BAY = 2.7;
    W.rack = function (o) { return Math.max(1, Math.min(3, o.bays || 2)) * BAY + 0.4; };
    D.rack = function (o) { return o.cart ? 2.0 : 1.25; };
    B.rack = function (o) {
      var nb = Math.max(1, Math.min(3, o.bays || 2)), nl = Math.max(2, Math.min(3, o.levels || 3)), w = nb * BAY;
      place('rack', { bays: nb, levels: nl }, 0, 0, 0.6, 0);
      tape(x, -w / 2, 1.3, w / 2, 1.3, 0.07);
      if (o.cart) { place('cart', {}, w / 2 - 0.9, 0, 1.65, -14); pt(o.name + '.cart', w / 2 - 0.9, 0.9, 1.65, 0.6); }
      pt(o.name, 0, 1.7, 1.15, w * 0.45);
      return { focus: [0, 1.5, 1.0], r: w * 0.6, lamp: [0, H - 1.6, 2.2] };
    };

    // pallets: a staging lane of wrapped pallets, outlined in tape, and a forklift bringing one more
    var npal = function (o) { return Math.max(1, Math.min(4, o.count || 3)); };
    W.pallets = function (o) { return npal(o) * 1.4 + (o.forklift === false ? 0.6 : 2.4); };
    D.pallets = function () { return 2.6; };
    B.pallets = function (o) {
      var n = npal(o), fk = o.forklift !== false, w = W.pallets(o), x0 = -w / 2 + 0.3;
      for (var i = 0; i < n; i++) place('pallet', { layers: 2 + (i % 2), seed: i }, x0 + 0.7 + i * 1.4, 0, -0.4, 0);
      outline(x, x0, -1.0, x0 + n * 1.4, 0.2);
      if (fk) { place('forklift', { load: true, lift: 0.25 }, w / 2 - 1.0, 0, 0.3, -90); pt(o.name + '.forklift', w / 2 - 1.0, 1.4, 0.3, 0.9); }
      pt(o.name, x0 + n * 0.7, 0.8, -0.4, n * 0.75);
      return { focus: [0, 0.9, 0], r: w * 0.5, lamp: [0, H - 1.6, 1.4] };
    };

    // dock: a loading door in the back wall, a truck backed up to it with its doors open, a dock shelter round the gap, the
    // roller door rolled up, a leveller plate and a traffic light. Outside the yard is 1.25 m below the hall floor, so the truck's bed meets it
    W.dock = function () { return 4.4; };
    D.dock = function () { return 0.3; };
    B.dock = function (o) {
      var dw = 3.0, dh = 3.0, c = x.wp(0, 0, 0);
      x.openings.push({ x0: c.x - dw / 2, x1: c.x + dw / 2, y0: 0, y1: dh });
      place('truck', { open: true }, 0, -1.25, -0.35 - 3.8, 180);
      // the shelter: black pads round the opening, outside the wall
      [-1, 1].forEach(function (s) { box('fabric', '#16181b', 0.3, dh, 0.35, s * (dw / 2 - 0.15), dh / 2, -0.47, 0, 0.02); });
      box('fabric', '#16181b', dw, 0.4, 0.35, 0, dh - 0.2, -0.47, 0, 0.02);
      box('paint', '#2a2e33', dw + 0.4, 0.3, 0.3, 0, -0.15, -0.45, 0, 0.004);
      // the roller door, rolled up in its drum
      box('metal', '#5b626a', dw + 0.3, 0.45, 0.4, 0, dh + 0.25, 0.2, 0, 0.02);
      box('metal', '#8a9299', dw, 0.22, 0.04, 0, dh - 0.11, 0.04, 0, 0.004);
      [-1, 1].forEach(function (s) { box('metal', '#5b626a', 0.08, dh, 0.1, s * (dw / 2 + 0.04), dh / 2, 0.05, 0, 0.004); });
      // the leveller plate, its hazard edge, and the floor in front
      box('metal', '#7d858c', 2.2, 0.02, 1.6, 0, 0.01, 0.8, 0, 0.004);
      for (var i = 0; i < 11; i++) box('paint', i % 2 ? INK : TAPE, 0.2, 0.024, 0.12, -1.0 + i * 0.2, 0.012, 0.06, 0, 0.002);
      // traffic light beside the door: green, the truck may be loaded
      box('metal', INK, 0.2, 0.42, 0.1, dw / 2 + 0.45, 1.7, 0.05, 0, 0.02);
      x.cyl('metal', '#4a1f1c', 0.06, 0.03, dw / 2 + 0.45, 1.8, 0.1, 14, Math.PI / 2);
      x.cyl('glow', '#3fcf7a', 0.06, 0.03, dw / 2 + 0.45, 1.6, 0.1, 14, Math.PI / 2);
      pt(o.name, 0, 1.3, 0.1, 1.7);
      pt(o.name + '.truck', 0, 1.0, -1.6, 1.0);
      pt(o.name + '.door', 0, dh + 0.2, 0.3, 0.6);
      return { focus: [0, 1.4, 0.4], r: 2.2, lamp: [0, H - 1.6, 1.5] };
    };
    x.SLOT.dock = 'wall';

    // inspect: an inspection bench (a surface plate, a dial gauge, a part under the magnifier, a measuring screen), a green
    // bin for good parts and a red one for rejects, an inspector at its end
    W.inspect = function (o) { return o.person === false ? 3.0 : 3.6; };
    D.inspect = function () { return 1.6; };
    B.inspect = function (o) {
      var who = o.person !== false, bx = who ? 0.3 : 0;
      place('workbench', { kind: 'inspect' }, bx, 0, 0, 0);
      place('bin', { color: '#3f8f5a' }, bx + 1.2, 0, -0.25, 0);
      place('bin', { color: '#c8372d' }, bx + 1.2, 0, 0.25, 0);
      box('paint', '#c8372d', 0.12, 0.08, 0.004, bx + 1.32, 0.24, 0.452, 0, 0.002);
      if (who) { place('person', { pose: 'stand', seed: 57 }, bx - 1.25, 0, 0.15, 70); pt(o.name + '.person', bx - 1.25, 1.45, 0.15, 0.4); }
      pt(o.name, bx, 1.0, 0, 0.9);
      pt(o.name + '.piece', bx - 0.22, 1.05, 0.1, 0.2);
      pt(o.name + '.ok', bx + 1.2, 0.35, -0.25, 0.3);
      pt(o.name + '.ng', bx + 1.2, 0.35, 0.25, 0.3);
      return { focus: [bx, 1.0, 0], r: 1.4, lamp: [0, H - 1.6, 1.3] };
    };
  };

  return {
    rooms: function (L) {
      return { factory: { h: 5.2, wall: '#5d646c', floor: '#6c7270', floorTex: 'concrete', ceil: '#202327', top: '#7a8088', slat: '#5a6068', wood: '#6a6f75',
        fabric: '#3b4148', felt: '#4a535c', base: '#24272b', trim: '#1b1d20', cove: L.accent2 || '#8FB4E8', slot: '#eef3f6', rug: '#2a2d31', exposure: 0.95,
        slots: false, backing: backing, between: column, shell: shell, nearEnd: nearEnd } };
    },
    items: items
  };
})());
