/* 3deck kit pack: factory, warehouse and loading-dock elements. Same rules as kit.js (metres, standing on y = 0, facing +Z,
 * roles body / frame / dark / accent / glass / emit, every style). build.mjs bundles this file only into a deck whose scene
 * builds one of these elements, or whose space needs them, so other decks do not carry it.
 *
 *   conveyor  machine  robot  rack  pallet  forklift  truck  workbench  bin  cart
 */
(window.D3KIT_PACKS = window.D3KIT_PACKS || []).push(function (E) {
  var PI = Math.PI;
  var STEEL = '#9aa2a9', DARK = '#2b2f33', ORANGE = '#d9822b', YELLOW = '#e0b02a', KRAFT = ['#b9926a', '#a98458', '#c4a078'];
  var each = function (a, f) { a.forEach(f); };
  // a round part lying along x (ax 'x') or z (ax 'z'), centred at (x, y, z)
  var rod = function (c, role, x, y, z, r, len, ax, color, seg) {
    c.cyl(role, x, y - len / 2, z, r, r, len, { color: color, seg: seg || 12, rx: ax === 'z' ? PI / 2 : 0, rz: ax === 'x' ? PI / 2 : 0 });
  };
  var carton = function (c, x, y, z, w, h, d, k, tape) {
    c.box('accent', x, y + h / 2, z, w, h, d, { color: KRAFT[k % 3] });
    if (tape) c.box('frame', x, y + h + 0.002, z, w * 0.2, 0.005, d + 0.004, { color: '#d9c9a6' });
  };
  // a wooden pallet, 1.2 x 1.0 (x by z) and 0.14 high; returns its top
  var pallet = function (c, x, y, z) {
    var i;
    for (i = -1; i <= 1; i++) c.box('body', x + i * 0.54, y + 0.055, z, 0.1, 0.09, 1.0, { color: '#8a6a45' });
    for (i = 0; i < 5; i++) c.box('body', x, y + 0.122, z - 0.42 + i * 0.21, 1.2, 0.022, 0.14, { color: '#ad8a5c' });
    each([-0.43, 0, 0.43], function (dz) { c.box('body', x, y + 0.011, z + dz, 1.2, 0.022, 0.12, { color: '#ad8a5c' }); });
    return y + 0.133;
  };
  // a pallet with layers of 3 x 2 cartons; wrap: stretch film round the load
  var load = function (c, x, y, z, layers, wrap, k) {
    var top = pallet(c, x, y, z), cw = 0.38, ch = 0.29, cd = 0.47, l, i, j;
    for (l = 0; l < layers; l++) for (i = 0; i < 3; i++) for (j = 0; j < 2; j++)
      carton(c, x + (i - 1) * (cw + 0.012), top + l * (ch + 0.004), z + (j - 0.5) * (cd + 0.012), cw, ch, cd, i + j + l + k, l === layers - 1);
    if (wrap) c.box('glass', x, top + layers * (ch + 0.004) / 2, z, 3 * cw + 0.06, layers * (ch + 0.004) + 0.02, 2 * cd + 0.06, { color: '#dfe6ec' });
    return top + layers * (ch + 0.004);
  };
  // a stack light: red, amber, green on a short pole; lit: 'red' | 'amber' | 'green'
  var stack = function (c, x, y, z, lit) {
    rod(c, 'dark', x, y + 0.09, z, 0.018, 0.18, 'y', DARK, 8);
    each([['green', '#3fcf7a', '#1d3a2a'], ['amber', '#ffb340', '#4a3a1c'], ['red', '#ff4a3a', '#4a1f1c']], function (s, i) {
      var on = s[0] === lit;
      c.cyl(on ? 'emit' : 'body', x, y + 0.18 + i * 0.075, z, 0.042, 0.042, 0.07, { color: on ? s[1] : s[2], seg: 14 });
      if (on) c.halo(x, y + 0.215 + i * 0.075, z + 0.06, 0.12, s[1], { op: 0.28 });
    });
    c.cyl('dark', x, y + 0.405, z, 0.045, 0.045, 0.02, { color: DARK, seg: 14 });
  };

  // conveyor: a belt conveyor on legs, running along x. len (3), w (belt width, 0.6), h (belt top, 0.85), goods: 'box' (the
  // default), 'part' or 'none'; gap (metres between goods, 0.9). A drive motor under the far end, an e-stop on the near rail.
  E.conveyor = function (c, o) {
    var L = o.len || 3, w = o.w || 0.6, h = o.h || 0.85, i, n;
    c.box('dark', 0, h - 0.02, 0, L - 0.04, 0.04, w, { color: DARK });
    each([-1, 1], function (s) {
      c.box('frame', 0, h - 0.07, s * (w / 2 + 0.025), L + 0.04, 0.15, 0.04, { color: STEEL });
      c.box('frame', 0, h + 0.07, s * (w / 2 + 0.01), L - 0.1, 0.03, 0.014, { color: '#c9ced3' });
      n = Math.max(2, Math.round(L / 0.8));
      for (i = 0; i <= n; i++) c.box('frame', -L / 2 + 0.06 + i * (L - 0.12) / n, h + 0.03, s * (w / 2 + 0.02), 0.025, 0.08, 0.014, { color: STEEL });
      rod(c, 'dark', s * (L / 2 - 0.02), h - 0.05, 0, 0.05, w + 0.03, 'z', '#5b626a');
    });
    n = Math.max(2, Math.ceil(L / 1.5) + 1);
    for (i = 0; i < n; i++) {
      var x = -L / 2 + 0.15 + i * (L - 0.3) / (n - 1);
      each([-1, 1], function (s) {
        c.box('frame', x, (h - 0.14) / 2, s * (w / 2 - 0.03), 0.05, h - 0.14, 0.05, { color: '#8a9299' });
        c.box('dark', x, 0.012, s * (w / 2 - 0.03), 0.12, 0.024, 0.12, { color: '#3b424a' });
      });
      c.box('frame', x, 0.24, 0, 0.04, 0.04, w - 0.06, { color: '#8a9299' });
    }
    rod(c, 'body', L / 2 - 0.3, h - 0.3, w / 2 + 0.14, 0.085, 0.26, 'z', '#4a6f8f');
    c.box('body', L / 2 - 0.3, h - 0.3, w / 2 + 0.02, 0.22, 0.22, 0.1, { color: '#3e5d78' });
    c.box('accent', -L / 2 + 0.35, h - 0.06, w / 2 + 0.1, 0.1, 0.12, 0.08, { color: YELLOW });
    rod(c, 'accent', -L / 2 + 0.35, h - 0.06, w / 2 + 0.16, 0.032, 0.04, 'z', '#c8372d');
    if (o.goods === 'none') return;
    var gap = o.gap || 0.9; n = Math.max(1, Math.floor((L - 0.4) / gap));
    for (i = 0; i < n; i++) {
      var gx = -L / 2 + 0.2 + (L - 0.4 - n * gap) / 2 + (i + 0.5) * gap;
      if (o.goods === 'part') { c.box('body', gx, h + 0.04, 0, 0.32, 0.08, 0.3, { color: '#7d858c' }); c.cyl('frame', gx, h + 0.08, 0, 0.07, 0.09, 0.12, { color: '#b9c0c6', seg: 12 }); }
      else carton(c, gx, h, 0, 0.36, 0.26, 0.3, i, true);
    }
  };

  // machine: a machining cell in its enclosure: a sliding door with a window, a control panel on a swing arm, a stack light.
  // w (1.8), h (2.1), d (1.5); status: 'run' (green, the default), 'wait' (amber), 'stop' (red).
  // tunnel: true makes it a hood over a conveyor instead (strip curtains at both ends; belt top at o.belt, 0.85)
  E.machine = function (c, o) {
    var lit = { run: 'green', wait: 'amber', stop: 'red' }[o.status] || 'green', i;
    if (o.tunnel) {
      // a hood over the belt: a lid, a back panel and a framed window in front, open at both ends behind strip curtains
      var tw = o.w || 1.3, td = o.d || 1.0, by = o.belt || 0.85, th = by + 0.95, wy0 = by + 0.12, wy1 = by + 0.62;
      each([-1, 1], function (sx) { each([-1, 1], function (sz) { c.box('frame', sx * (tw / 2 - 0.03), th / 2, sz * (td / 2 - 0.03), 0.06, th, 0.06, { color: '#8a9299' }); }); });
      c.box('body', 0, (wy1 + th) / 2, 0, tw, th - wy1, td, { color: '#d9dcdf' });
      c.box('body', 0, (wy0 + wy1) / 2, -td / 2 + 0.02, tw - 0.08, wy1 - wy0, 0.03, { color: '#5b626a' });
      c.box('frame', 0, wy0 - 0.02, td / 2 - 0.02, tw - 0.06, 0.05, 0.04, { color: '#c3c9ce' });
      c.box('glass', 0, (wy0 + wy1) / 2, td / 2 - 0.02, tw - 0.12, wy1 - wy0, 0.01, { color: '#9fc4e0' });
      c.box('emit', 0, wy1 - 0.03, 0, tw - 0.2, 0.02, td - 0.3, { color: '#d6ecff' });
      c.box('dark', 0, th + 0.03, 0, tw + 0.04, 0.06, td + 0.04, { color: '#4a5057' });
      each([-1, 1], function (sx) { for (i = 0; i < 6; i++) c.box('dark', sx * tw / 2, (wy0 + wy1) / 2, -td / 2 + 0.12 + i * (td - 0.24) / 5, 0.01, wy1 - wy0, 0.11, { color: '#3d4f5c' }); });
      c.box('dark', tw / 2 - 0.2, (wy1 + th) / 2, td / 2 + 0.04, 0.26, 0.26, 0.06, { color: DARK });
      c.box('emit', tw / 2 - 0.2, (wy1 + th) / 2 + 0.03, td / 2 + 0.072, 0.2, 0.12, 0.01, { color: '#4fb6e0' });
      stack(c, -tw / 2 + 0.15, th + 0.06, -td / 2 + 0.15, lit);
      return;
    }
    var w = o.w || 1.8, h = o.h || 2.1, d = o.d || 1.5, dw = w * 0.56, dx = -w / 2 + dw / 2 + 0.08;
    c.box('dark', 0, 0.06, 0, w + 0.04, 0.12, d + 0.04, { color: '#3b424a' });
    c.box('body', 0, 0.12 + (h - 0.3) / 2, 0, w, h - 0.3, d, { color: '#d9dcdf' });
    c.box('dark', 0, h - 0.09, -0.05, w, 0.18, d - 0.1, { color: '#4a5057' });
    c.box('frame', dx, 0.25 + (h - 0.6) / 2, d / 2 + 0.02, dw, h - 0.6, 0.03, { color: '#c3c9ce' });
    c.box('glass', dx, h * 0.55, d / 2 + 0.037, dw - 0.2, h * 0.36, 0.01, { color: '#2d4a66' });
    c.box('dark', dx, h * 0.55, d / 2 - 0.2, dw - 0.24, h * 0.34, 0.02, { color: '#1c242c' });
    c.box('emit', dx, h * 0.72, d / 2 - 0.15, dw - 0.3, 0.02, 0.02, { color: '#d6ecff' });
    c.box('frame', dx + dw / 2 - 0.08, h * 0.5, d / 2 + 0.06, 0.03, 0.4, 0.04, { color: '#7d858c' });
    c.box('dark', dx, 0.18, d / 2 + 0.03, dw - 0.1, 0.04, 0.02, { color: '#6b727a' });
    // the control panel on its arm, right of the door
    var px = w / 2 - 0.16;
    c.box('dark', px, h * 0.62, d / 2 + 0.16, 0.42, 0.56, 0.1, { color: DARK });
    c.box('emit', px, h * 0.66, d / 2 + 0.212, 0.32, 0.22, 0.01, { color: '#4fb6e0' });
    for (i = 0; i < 4; i++) c.box('frame', px - 0.13 + i * 0.087, h * 0.53, d / 2 + 0.214, 0.06, 0.04, 0.012, { color: '#8a9299' });
    rod(c, 'accent', px + 0.14, h * 0.47, d / 2 + 0.22, 0.026, 0.03, 'z', '#c8372d');
    c.box('frame', px, h * 0.62, d / 2 + 0.06, 0.06, 0.06, 0.12, { color: '#8a9299' });
    // louvres on the side, a chip bin at the back corner
    for (i = 0; i < 5; i++) c.box('dark', w / 2 + 0.005, h * 0.3 + i * 0.08, -d * 0.15, 0.01, 0.03, d * 0.4, { color: '#6b727a' });
    c.box('accent', -w / 2 - 0.25, 0.25, -d / 2 + 0.3, 0.42, 0.42, 0.5, { color: '#4a6f8f' });
    stack(c, w / 2 - 0.15, h, -d / 2 + 0.2, lit);
  };

  // robot: a six-axis industrial arm on a pedestal, reaching toward +Z. reach (1.3): shoulder to tool; color ('#d9822b');
  // pose: 'reach' (down to a belt in front, the tool about 1.2 m up and 0.85 m out; the default) or 'up' (folded up)
  E.robot = function (c, o) {
    var k = (o.reach || 1.3) / 1.3, col = o.color || ORANGE, gry = '#5d646b';
    var at = function (y, z) { return [0, 0.92 + (y - 0.92) * k, z * k]; };
    var S = [0, 0.92, 0], El, Wr, T;
    if (o.pose === 'up') { El = at(1.7, -0.12); Wr = at(1.9, 0.45); T = at(1.75, 0.6); }
    else { El = at(1.62, 0.05); Wr = at(1.5, 0.78); T = at(1.22, 0.84); }
    c.box('dark', 0, 0.03, 0, 0.72, 0.06, 0.72, { color: '#2f3439' });
    each([[-1, -1], [1, -1], [1, 1], [-1, 1]], function (q) { c.cyl('frame', q[0] * 0.29, 0.06, q[1] * 0.29, 0.024, 0.024, 0.025, { color: STEEL, seg: 8 }); });
    c.cyl('body', 0, 0.06, 0, 0.2, 0.24, 0.42, { color: gry, seg: 18 });
    c.cyl('accent', 0, 0.48, 0, 0.27, 0.27, 0.18, { color: col, seg: 20 });
    c.box('accent', 0, 0.8, -0.04, 0.34, 0.34, 0.38, { color: col });
    rod(c, 'accent', 0, S[1], S[2], 0.15, 0.44, 'x', col, 16);
    c.limb('accent', S, El, 0.12, 0.095, { color: col });
    c.limb('body', [0.2, 0.86, -0.16], [0.2, 1.18, El[2] * 0.4], 0.045, 0.038, { color: gry });
    rod(c, 'accent', 0, El[1], El[2], 0.11, 0.32, 'x', col, 16);
    c.box('body', -0.2, El[1], El[2] - 0.05, 0.12, 0.2, 0.22, { color: gry });
    c.limb('accent', El, Wr, 0.085, 0.065, { color: col });
    c.sph('accent', Wr[0], Wr[1], Wr[2], 0.075, 0.075, 0.075, { color: col });
    c.limb('frame', Wr, T, 0.045, 0.04, { color: STEEL });
    c.box('dark', T[0], T[1] - 0.02, T[2], 0.16, 0.05, 0.08, { color: DARK });
    each([-1, 1], function (s) { c.box('dark', T[0] + s * 0.05, T[1] - 0.1, T[2], 0.022, 0.12, 0.06, { color: DARK }); });
    c.limb('dark', [-0.14, 0.9, -0.16], [-0.13, El[1] - 0.08, El[2] - 0.1], 0.022, 0.022, { color: '#202326' });
  };

  // rack: pallet racking, blue uprights and orange beams, loaded pallets on each level, two pallets a bay. bays (2),
  // levels (3, counting the floor), fill (0-1, 0.75: how many places hold a pallet). About 1.1 m deep, 2.7 m a bay.
  E.rack = function (c, o) {
    var nb = o.bays || 2, nl = o.levels || 3, bw = 2.7, dp = 1.1, lh = 1.35, W = nb * bw, top = (nl - 1) * lh + 1.25;
    var fill = o.fill == null ? 0.75 : o.fill, UPR = '#2f5d8a', i, l;
    for (i = 0; i <= nb; i++) {
      var x = -W / 2 + i * bw;
      each([-1, 1], function (s) {
        c.box('frame', x, top / 2, s * (dp / 2 - 0.04), 0.08, top, 0.07, { color: UPR });
        c.box('dark', x, 0.01, s * (dp / 2 - 0.04), 0.16, 0.02, 0.14, { color: '#3b424a' });
      });
      var seg = Math.round(top / 0.9);
      for (l = 0; l < seg; l++) {
        var y0 = 0.15 + l * (top - 0.3) / seg, y1 = 0.15 + (l + 1) * (top - 0.3) / seg;
        c.beam('frame', [x, y0, -(dp / 2 - 0.08)], [x, y1, dp / 2 - 0.08], 0.03, { color: UPR });
        c.box('frame', x, y0, 0, 0.03, 0.03, dp - 0.16, { color: UPR });
      }
      c.box('accent', x, 0.2, dp / 2 + 0.04, 0.16, 0.4, 0.06, { color: YELLOW });
    }
    for (i = 0; i < nb; i++) {
      var bx = -W / 2 + (i + 0.5) * bw;
      for (l = 0; l < nl; l++) {
        var y = l ? l * lh : 0;
        if (l) each([-1, 1], function (s) { c.box('accent', bx, y - 0.06, s * (dp / 2 - 0.04), bw - 0.08, 0.12, 0.05, { color: ORANGE }); });
        each([-0.64, 0.64], function (dx, p) {
          if (l) c.box('frame', bx + dx, y - 0.06, dp / 2 + 0.002, 0.14, 0.06, 0.004, { color: '#f2f2ee' });
          if (((i * 7 + l * 3 + p * 5) % 10) / 10 < fill) load(c, bx + dx, y, 0, l % 2 ? 2 : 3, false, i + l + p);
        });
      }
    }
  };

  // pallet: a wooden pallet of cartons. layers (2), wrap (true: stretch film round the load), load: false for an empty pallet
  E.pallet = function (c, o) {
    if (o.load === false) pallet(c, 0, 0, 0); else load(c, 0, 0, 0, o.layers || 2, o.wrap !== false, o.seed || 0);
  };

  // forklift: a counterbalance forklift, forks toward +Z. load (true: a pallet of cartons on the forks), lift (fork height,
  // 0.15), color ('#e0b02a'). An amber beacon on the guard.
  E.forklift = function (c, o) {
    var col = o.color || YELLOW, lift = o.lift == null ? 0.15 : o.lift;
    c.box('accent', 0, 0.55, -0.2, 1.06, 0.6, 1.3, { color: col });
    c.box('dark', 0, 0.62, -0.98, 1.1, 0.78, 0.42, { color: '#3a3f45' });
    c.box('dark', 0, 0.88, -0.2, 0.9, 0.04, 1.1, { color: DARK });
    c.box('dark', 0, 1.0, -0.45, 0.5, 0.14, 0.45, { color: '#1d2024' });
    c.box('dark', 0, 1.3, -0.68, 0.5, 0.5, 0.1, { color: '#1d2024' });
    c.limb('dark', [0, 0.9, 0.22], [0, 1.28, 0.06], 0.03, 0.03, { color: DARK });
    c.cyl('dark', 0, 1.27, 0.06, 0.17, 0.17, 0.03, { color: DARK, seg: 16, rx: -0.6 });
    each([[0.5, 0.25, 0.3, 0.24], [0.48, -0.85, 0.23, 0.2]], function (wh) {
      each([-1, 1], function (s) {
        rod(c, 'dark', s * wh[0], wh[2], wh[1], wh[2], wh[3], 'x', '#1b1d20', 18);
        rod(c, 'frame', s * (wh[0] + wh[3] / 2 + 0.004), wh[2], wh[1], wh[2] * 0.45, 0.01, 'x', STEEL, 12);
      });
    });
    // overhead guard
    each([[-0.46, 0.3], [0.46, 0.3], [-0.46, -0.72], [0.46, -0.72]], function (p) { c.beam('dark', [p[0], 0.85, p[1]], [p[0] * 0.95, 2.12, p[1] * 0.92], 0.05, { color: DARK }); });
    c.box('dark', 0, 2.14, -0.2, 0.98, 0.05, 1.08, { color: DARK });
    for (var i = 0; i < 5; i++) c.box('dark', -0.36 + i * 0.18, 2.17, -0.2, 0.04, 0.03, 1.0, { color: '#3b424a' });
    c.cyl('emit', 0.3, 2.17, -0.6, 0.05, 0.06, 0.09, { color: '#ffb340', seg: 12 });
    c.halo(0.3, 2.22, -0.6, 0.1, '#ffb340', { op: 0.25 });
    // mast, carriage, forks
    each([-1, 1], function (s) { c.box('dark', s * 0.33, 1.15, 0.58, 0.08, 2.3, 0.12, { color: '#3b424a' }); });
    c.box('dark', 0, 2.27, 0.58, 0.74, 0.06, 0.1, { color: '#3b424a' });
    rod(c, 'frame', 0, 1.0, 0.56, 0.04, 1.6, 'y', STEEL, 10);
    c.box('dark', 0, lift + 0.3, 0.68, 0.86, 0.5, 0.06, { color: DARK });
    for (i = 0; i < 4; i++) c.box('dark', -0.33 + i * 0.22, lift + 0.85, 0.68, 0.03, 0.6, 0.03, { color: DARK });
    c.box('dark', 0, lift + 1.14, 0.68, 0.86, 0.04, 0.04, { color: DARK });
    each([-1, 1], function (s) {
      c.box('frame', s * 0.27, lift + 0.025, 1.3, 0.12, 0.05, 1.2, { color: '#5b626a' });
      c.box('frame', s * 0.27, lift + 0.3, 0.72, 0.12, 0.6, 0.05, { color: '#5b626a' });
    });
    each([-1, 1], function (s) { c.box('emit', s * 0.4, 1.9, 0.34, 0.1, 0.07, 0.03, { color: '#fff1d6' }); });
    if (o.load) load(c, 0, lift + 0.05, 1.3, 2, true, 1);
  };

  // truck: a box truck, the cab toward +Z and the loading doors at the back (-Z), about 7.6 m long. open (true: the rear
  // doors swung back against the sides, cartons inside), color (the box, '#e8eaec'), stripe ('#2f5d8a')
  E.truck = function (c, o) {
    var bw = 2.44, bh = 2.5, fl = 1.2, bl = 5.6, bz = -1.0, rz = bz - bl / 2, col = o.color || '#e8eaec', st = o.stripe || '#2f5d8a', t = 0.05, i;
    c.box('dark', 0, 0.82, 0.2, 0.96, 0.24, 7.3, { color: '#1d2024' });
    each([[rz + 1.1, true], [rz + 2.15, true], [2.75, false]], function (ax) {
      each([-1, 1], function (s) {
        var ww = ax[1] ? 0.56 : 0.3, wx = s * (bw / 2 - ww / 2 - 0.02);
        rod(c, 'dark', wx, 0.5, ax[0], 0.5, ww, 'x', '#1b1d20', 20);
        rod(c, 'frame', wx + s * (ww / 2 + 0.004), 0.5, ax[0], 0.22, 0.01, 'x', STEEL, 14);
      });
    });
    // the box: floor, roof, sides and front wall; the rear is open or shut
    c.box('body', 0, fl + t / 2, bz, bw, t, bl, { color: '#8a8f94' });
    c.box('body', 0, fl + bh - t / 2, bz, bw, t, bl, { color: col });
    each([-1, 1], function (s) {
      c.box('body', s * (bw / 2 - t / 2), fl + bh / 2, bz, t, bh, bl, { color: col });
      c.box('accent', s * (bw / 2 + 0.002), fl + bh * 0.3, bz, 0.004, 0.32, bl - 0.4, { color: st });
      c.box('dark', s * (bw / 2 - 0.1), 0.95, bz - 0.4, 0.04, 0.36, bl - 2.6, { color: '#3b424a' });
    });
    c.box('body', 0, fl + bh / 2, bz + bl / 2 - t / 2, bw, bh, t, { color: col });
    c.box('frame', 0, fl - 0.04, rz + 0.02, bw, 0.1, 0.08, { color: '#5b626a' });
    c.box('dark', 0, 0.55, rz + 0.12, bw - 0.3, 0.1, 0.1, { color: '#3b424a' });
    each([-1, 1], function (s) { c.box('emit', s * (bw / 2 - 0.2), 0.9, rz - 0.01, 0.22, 0.1, 0.03, { color: '#ff4a3a' }); });
    if (o.open) {
      each([-1, 1], function (s) {
        c.box('body', s * (bw / 2 + 0.04), fl + bh / 2, rz + bw / 4, 0.04, bh - 0.06, bw / 2 - 0.02, { color: col });
        c.box('frame', s * (bw / 2 + 0.065), fl + bh / 2, rz + bw / 4 + 0.3, 0.02, bh - 0.3, 0.03, { color: STEEL });
      });
      c.box('dark', 0, fl + bh / 2, bz + bl / 2 - t - 0.01, bw - 2 * t, bh - 2 * t, 0.01, { color: '#4a4f55' });
      c.box('emit', 0, fl + bh - t - 0.02, bz, 0.08, 0.02, bl - 1.0, { color: '#fff1d6' });
      for (i = 0; i < 3; i++) each([-0.6, 0.6], function (dx, j) { load(c, dx, fl + t, bz + bl / 2 - 0.75 - i * 1.15, 2 + ((i + j) % 2), true, i + j); });
    } else {
      c.box('body', 0, fl + bh / 2, rz + t / 2, bw, bh, t, { color: col });
      c.box('dark', 0, fl + bh / 2, rz - 0.003, 0.02, bh - 0.1, 0.01, { color: '#6b727a' });
      each([-0.75, -0.35, 0.35, 0.75], function (dx) { c.box('frame', dx, fl + bh / 2, rz - 0.02, 0.03, bh - 0.2, 0.03, { color: STEEL }); });
    }
    // the cab
    var cz = 2.75;
    c.box('body', 0, 1.5, cz, bw - 0.06, 1.7, 1.9, { color: '#dfe3e6' });
    c.box('body', 0, 2.6, cz - 0.2, bw - 0.2, 0.5, 1.4, { color: '#dfe3e6' });
    c.box('dark', 0, 2.0, cz + 0.96, bw - 0.36, 0.72, 0.03, { color: '#1c2a38' });
    each([-1, 1], function (s) {
      c.box('dark', s * (bw / 2 - 0.02), 2.0, cz + 0.35, 0.03, 0.6, 0.9, { color: '#1c2a38' });
      c.box('emit', s * (bw / 2 - 0.3), 0.95, cz + 0.96, 0.32, 0.14, 0.03, { color: '#fff3d6' });
      c.box('dark', s * (bw / 2 + 0.16), 2.0, cz + 0.8, 0.06, 0.4, 0.14, { color: DARK });
    });
    c.box('dark', 0, 1.2, cz + 0.96, 1.2, 0.5, 0.03, { color: '#2a2e33' });
    c.box('dark', 0, 0.7, cz + 1.0, bw - 0.1, 0.24, 0.12, { color: '#2a2e33' });
    c.box('accent', 0, 1.62, cz + 0.955, bw - 0.1, 0.08, 0.02, { color: st });
  };

  // workbench: a steel bench with a pegboard of tools and a light bar. w (1.6); kind: 'assembly' (the default: bins on a
  // rail, a driver on a balancer) or 'inspect' (a granite plate, a dial gauge on a stand, a part to check, a measuring screen)
  E.workbench = function (c, o) {
    var w = o.w || 1.6, d = 0.8, th = 0.9, bk = -d / 2 + 0.03, frame = '#3d5a78', i;
    c.box('frame', 0, th - 0.02, 0, w, 0.04, d, { color: '#c9cdc6' });
    each([-1, 1], function (sx) { each([-1, 1], function (sz) { c.box('frame', sx * (w / 2 - 0.05), (th - 0.04) / 2, sz * (d / 2 - 0.05), 0.05, th - 0.04, 0.05, { color: frame }); }); });
    c.box('frame', 0, 0.2, 0, w - 0.1, 0.03, d - 0.1, { color: frame });
    c.box('body', w / 2 - 0.3, 0.55, 0.0, 0.46, 0.62, d - 0.12, { color: '#4a6f8f' });
    for (i = 0; i < 4; i++) c.box('dark', w / 2 - 0.3, 0.32 + i * 0.15, d / 2 - 0.055, 0.2, 0.02, 0.01, { color: '#c9ced3' });
    each([-1, 1], function (s) { c.box('frame', s * (w / 2 - 0.05), th + 0.6, bk, 0.05, 1.2, 0.05, { color: frame }); });
    c.box('body', 0, th + 0.5, bk, w - 0.1, 0.8, 0.02, { color: '#c4c9c2' });
    c.box('frame', 0, th + 1.2, bk + 0.1, w, 0.06, 0.18, { color: frame });
    c.box('emit', 0, th + 1.165, bk + 0.12, w - 0.2, 0.012, 0.08, { color: '#f4f8ff' });
    // tools on the pegboard
    each([[-0.55, 0.15, '#7d858c'], [-0.42, 0.18, '#7d858c'], [-0.3, 0.12, '#c8372d']], function (tl) {
      c.box('dark', tl[0], th + 0.55, bk + 0.02, 0.025, tl[1] + 0.1, 0.012, { color: tl[2] });
    });
    c.box('dark', -0.12, th + 0.62, bk + 0.025, 0.2, 0.012, 0.02, { color: DARK });
    if (o.kind === 'inspect') {
      c.box('dark', -0.15, th + 0.05, 0.05, 0.62, 0.1, 0.45, { color: '#2c2f33' });
      c.cyl('frame', -0.22, th + 0.1, 0.1, 0.07, 0.07, 0.06, { color: '#c9ced3', seg: 16 });
      c.cyl('dark', 0.05, th + 0.1, -0.08, 0.05, 0.06, 0.04, { color: '#3b424a', seg: 12 });
      rod(c, 'frame', 0.05, th + 0.38, -0.08, 0.012, 0.52, 'y', STEEL, 8);
      c.box('frame', -0.04, th + 0.42, -0.08, 0.2, 0.025, 0.025, { color: STEEL });
      rod(c, 'body', -0.15, th + 0.36, -0.06, 0.05, 0.025, 'z', '#f2f2ee', 18);
      c.limb('frame', [-0.15, th + 0.3, -0.06], [-0.18, th + 0.17, 0.07], 0.006, 0.006, { color: STEEL });
      c.limb('dark', [-w / 2 + 0.12, th + 0.02, -0.25], [-w / 2 + 0.3, th + 0.55, -0.1], 0.015, 0.015, { color: DARK });
      c.limb('dark', [-w / 2 + 0.3, th + 0.55, -0.1], [-0.35, th + 0.5, 0.05], 0.013, 0.013, { color: DARK });
      rod(c, 'glass', -0.35, th + 0.47, 0.05, 0.1, 0.03, 'y', '#cfe4f4', 20);
      c.box('dark', w / 2 - 0.3, th + 0.33, -0.15, 0.46, 0.3, 0.03, { color: DARK });
      c.box('emit', w / 2 - 0.3, th + 0.33, -0.133, 0.42, 0.26, 0.005, { color: '#3d9ac4' });
      c.box('dark', w / 2 - 0.3, th + 0.08, -0.18, 0.05, 0.16, 0.04, { color: DARK });
    } else {
      c.box('frame', 0, th + 0.24, bk + 0.05, w - 0.2, 0.025, 0.04, { color: STEEL });
      for (i = 0; i < 5; i++) c.box('accent', -w / 2 + 0.25 + i * (w - 0.5) / 4, th + 0.18, bk + 0.1, 0.18, 0.12, 0.14, { color: '#2f6fa8' });
      c.limb('dark', [0.2, th + 1.17, bk + 0.18], [0.2, th + 0.62, bk + 0.3], 0.006, 0.006, { color: DARK });
      c.cyl('dark', 0.2, th + 0.42, bk + 0.3, 0.025, 0.03, 0.2, { color: DARK, seg: 10 });
      c.box('body', 0.15, th + 0.05, 0.12, 0.36, 0.1, 0.26, { color: '#7d858c' });
    }
  };

  // bin: an open plastic tote, 0.6 x 0.4 x 0.3. color ('#2f6fa8'; a red one for rejects), label (true: a white card on the
  // front), w, d, h
  E.bin = function (c, o) {
    var w = o.w || 0.6, d = o.d || 0.4, h = o.h || 0.3, col = o.color || '#2f6fa8', t = 0.018;
    c.box('accent', 0, t / 2, 0, w - 0.04, t, d - 0.04, { color: col });
    each([-1, 1], function (s) {
      c.box('accent', 0, h / 2, s * (d / 2 - t / 2), w, h, t, { color: col });
      c.box('accent', s * (w / 2 - t / 2), h / 2, 0, t, h, d, { color: col });
      c.box('accent', 0, h - 0.01, s * (d / 2 + 0.008), w + 0.02, 0.02, 0.02, { color: col });
    });
    if (o.label !== false) c.box('frame', 0, h * 0.62, d / 2 + 0.002, w * 0.3, h * 0.32, 0.004, { color: '#f2f2ee' });
  };

  // cart: a picking trolley, two shelves of bins and a push handle at the -X end. bins (3 a shelf)
  E.cart = function (c, o) {
    var n = o.bins || 3, L = n * 0.42 + 0.1, d = 0.5, i;
    each([0.25, 0.85], function (y) { c.box('frame', 0, y, 0, L, 0.03, d, { color: '#7d858c' }); });
    each([-1, 1], function (sx) { each([-1, 1], function (sz) {
      c.box('frame', sx * (L / 2 - 0.02), 0.55, sz * (d / 2 - 0.02), 0.03, 0.7, 0.03, { color: '#7d858c' });
      rod(c, 'dark', sx * (L / 2 - 0.06), 0.06, sz * (d / 2 - 0.06), 0.06, 0.04, 'z', '#1b1d20', 14);
    }); });
    each([-1, 1], function (sz) { c.box('frame', -L / 2 - 0.02, 0.62, sz * 0.18, 0.03, 0.82, 0.03, { color: '#5b626a' }); });
    rod(c, 'dark', -L / 2 - 0.02, 1.02, 0, 0.022, 0.46, 'z', DARK, 10);
    for (i = 0; i < n; i++) each([0.265, 0.865], function (y, j) {
      var bx = -L / 2 + 0.26 + i * 0.42, col = (i + j) % 3 === 2 ? '#c9a24f' : '#2f6fa8';
      c.box('accent', bx, y + 0.09, 0, 0.36, 0.17, 0.42, { color: col });
      c.box('frame', bx, y + 0.12, 0.212, 0.12, 0.06, 0.004, { color: '#f2f2ee' });
    });
  };
});
