/* 3deck space builder: a scene made from a description instead of code.
 *
 * 3deck.json says what the room is and what stands at each chapter's station:
 *
 *   "scene": "space",
 *   "space": { "room": "meeting", "light": "night",
 *              "stations": [ { "items": [ { "type": "table", "name": "prep", "people": 3 }, { "type": "display", "name": "rules" } ] }, ... ] }
 *
 * One station per zone, in zone order, along the back wall of one long room. The builder places every item, keeps the
 * camera inside the room, frames each page, and registers each item's name as a point (data-at) and, for carriers
 * (display, board, poster, book), as a surface (data-on). The catalog of items, their slots, options and the names
 * they offer is engine/space.json; build.mjs checks a description against it and passes the names the deck uses in
 * space.used, so a carrier the deck does not use shows its own content instead of a blank face.
 *
 * Static furniture is merged into one mesh per material; one spot light casts the shadows and follows the camera;
 * three warm point lights are pooled and move to the nearest stations. Nothing moves but the people breathing.
 */
window.D3SCENE = function (THREE, api) {
  var SPEC = (api.cfg && api.cfg.space) || {};
  var USED = {}; (SPEC.used || []).forEach(function (n) { USED[n] = 1; });
  var S = api.scene, renderer = api.renderer, kit = api.kit, L = api.look, PI = Math.PI;
  var R = api.rnd(20261209);
  kit.style = 'real';
  var NZ = Math.max(1, api.zones.length);

  var FIN = {
    meeting: { h: 3.4, wall: '#3b3e44', floor: '#5e5f63', floorTex: 'concrete', ceil: '#26282c', top: '#5a3b26', slat: '#7a5236', wood: '#6a4630',
               fabric: '#33373c', felt: '#59656f', base: '#121314', trim: '#0d0d0e', cove: L.accent2 || '#8FB4E8', slot: '#fff1de', rug: '#26282c', exposure: 0.95 },
    studio:  { h: 3.6, wall: '#9a8d7c', floor: '#8a6e52', floorTex: 'planks', ceil: '#6b6a68', top: '#7a5538', slat: '#a07850', wood: '#7a5538',
               fabric: '#4a5a54', felt: '#5a5048', base: '#2b221b', trim: '#2b221b', cove: L.accent || '#F2B56B', slot: '#ffe6c4', rug: '#4a3a30', exposure: 0.85 },
    office:  { h: 3.2, wall: '#d6d3cc', floor: '#b39c80', floorTex: 'planks', ceil: '#e4e2dc', top: '#c4a982', slat: '#c4a67c', wood: '#b89a72',
               fabric: '#55606c', felt: '#61707e', base: '#b5b0a6', trim: '#8a857c', cove: L.accent2 || '#8FB4E8', slot: '#ffffff', rug: '#6a7078', exposure: 1.0 }
  };
  // outdoor sites: h is the nominal height for lamp positions; ground, path and edge describe the site
  var SITE = {
    garden: { h: 3.0, ground: '#6c8048', groundTex: 'grass', path: '#b9ad95', pathTex: 'gravel', edge: 'fence', wood: '#8a6a48', top: '#9a7a54', slat: '#7d6a52',
              fabric: '#55606c', leaf: ['#4f6b3a', '#5d7a42', '#466236'], rug: '#3a3a30', trim: '#3a3530', cove: L.accent2 || '#8FB4E8', exposure: 1.0 },
    park:   { h: 3.0, ground: '#6f8a4c', groundTex: 'grass', path: '#a9a59c', pathTex: 'paving', edge: 'hedge', wood: '#8a6a48', top: '#9a7a54', slat: '#7d6a52',
              fabric: '#55606c', leaf: ['#4a6a3c', '#557848', '#3f5e34'], rug: '#3a3a30', trim: '#3a3530', cove: L.accent2 || '#8FB4E8', exposure: 1.0 },
    street: { h: 3.0, ground: '#9d9890', groundTex: 'paving', path: '#9d9890', pathTex: 'paving', edge: 'facade', wood: '#7a5a3e', top: '#8a6a4a', slat: '#6d5a48',
              fabric: '#55606c', leaf: ['#4a6a3c', '#557848', '#3f5e34'], rug: '#3a3a30', trim: '#2a2c30', cove: L.accent2 || '#8FB4E8', exposure: 1.0 }
  };
  // packs (space-*.js): rooms and items that build.mjs bundles only into a deck whose description uses them. A pack is
  // { rooms: function (look) -> { name: palette }, items: function (ctx) } (ctx is filled in below, before the layout)
  var PACKS = window.D3SPACE_PACKS || [];
  PACKS.forEach(function (p) { if (p.rooms) Object.assign(FIN, p.rooms(L)); });
  var OUT = !!SITE[SPEC.room];
  var F = OUT ? SITE[SPEC.room] : FIN[SPEC.room] || FIN.meeting;
  var MOOD = { night: 1, dusk: 1, day: 1 }[SPEC.light] ? SPEC.light : 'night';
  var H = F.h, ZB = -3.2, ZF = 5.8;

  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = F.exposure * (MOOD === 'day' ? 1.1 : 1);
  kit.envLevel = { day: 1, dusk: 0.75, night: 0.55 }[MOOD];
  // after dark the lamps, the cove lines and the screens bleed a faint halo, as they do to the eye (stage.js bloom); kept
  // weaker than the glow style's, so a room reads as lit, not as neon
  if (api.bloom === undefined && MOOD !== 'day') api.bloom = { strength: 0.3, threshold: 0.7 };
  // outdoors the sky sets the background and the fog: the horizon colour of the light
  var HORIZON = { day: '#c9d6e2', dusk: '#c89878', night: '#1a2236' };
  var bg = new THREE.Color(OUT ? HORIZON[MOOD] : L.bg || '#0b0c0e');
  S.background = bg;
  S.fog = new THREE.FogExp2(bg.getHex(), OUT ? (MOOD === 'night' ? 0.03 : 0.016) : MOOD === 'day' ? 0.008 : 0.014);

  // ---------- procedural textures (drawn once, opaque) ----------
  var aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy ? renderer.capabilities.getMaxAnisotropy() : 1);
  var canvasTex = function (w, h, draw, clamp) {
    var c = document.createElement('canvas'); c.width = w; c.height = h;
    var g = c.getContext('2d'); draw(g, w, h);
    var t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = clamp ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.encoding = THREE.sRGBEncoding; t.anisotropy = aniso;
    return t;
  };
  var rr = function (a, b) { return a + (b - a) * R(); };
  var pick = function (arr) { return arr[Math.floor(R() * arr.length)]; };
  var specks = function (g, w, h, n, lo, hi, rgb, size) {
    for (var i = 0; i < n; i++) { g.fillStyle = 'rgba(' + rgb + ',' + rr(lo, hi).toFixed(3) + ')'; var s = rr(0.6, size); g.fillRect(R() * w, R() * h, s, s); }
  };
  // wood grain along x (vertical: along y, for slats)
  var woodDraw = function (vertical) {
    return function (g, w, h) {
      g.fillStyle = '#cdb089'; g.fillRect(0, 0, w, h);
      for (var i = 0; i < 260; i++) {
        var p0 = R() * (vertical ? w : h), amp = rr(0.5, 3), k = 1 + Math.floor(R() * 3), ph = R() * 6.28;
        g.strokeStyle = R() < 0.6 ? 'rgba(70,40,15,' + rr(0.04, 0.16).toFixed(3) + ')' : 'rgba(255,235,200,' + rr(0.03, 0.1).toFixed(3) + ')';
        g.lineWidth = rr(0.5, 2.6); g.beginPath();
        for (var s = 0; s <= (vertical ? h : w); s += 16) {
          var q = p0 + Math.sin(s / (vertical ? h : w) * 6.283 * k + ph) * amp;
          if (vertical) { if (s === 0) g.moveTo(q, s); else g.lineTo(q, s); } else { if (s === 0) g.moveTo(s, q); else g.lineTo(s, q); }
        }
        g.stroke();
      }
    };
  };
  var texWood = canvasTex(512, 512, woodDraw(false));
  var texWoodV = canvasTex(512, 512, woodDraw(true));
  var texConcrete = canvasTex(512, 512, function (g, w, h) {
    g.fillStyle = '#9b9a96'; g.fillRect(0, 0, w, h);
    for (var i = 0; i < 40; i++) {
      var x = R() * w, y = R() * h, r = rr(30, 120), gr = g.createRadialGradient(x, y, 0, x, y, r), dark = R() < 0.5;
      gr.addColorStop(0, dark ? 'rgba(40,40,40,.10)' : 'rgba(255,255,255,.07)'); gr.addColorStop(1, 'rgba(0,0,0,0)');  // lint: opaque
      g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
    }
    specks(g, w, h, 4000, 0.03, 0.12, '40,40,40', 2.0);
    specks(g, w, h, 2000, 0.03, 0.08, '255,255,255', 1.6);
    g.strokeStyle = 'rgba(25,25,25,.4)'; g.lineWidth = 1.5; g.strokeRect(0.5, 0.5, w - 1, h - 1);
  });
  var texPlanks = canvasTex(512, 512, function (g, w, h) {
    var rows = 8, rh = h / rows;
    for (var r = 0; r < rows; r++) {
      var x = -R() * 200;
      while (x < w) {
        var len = rr(140, 330), l = rr(0.62, 0.8);
        g.fillStyle = 'hsl(' + rr(26, 34).toFixed(0) + ',' + rr(28, 40).toFixed(0) + '%,' + (l * 100).toFixed(0) + '%)';
        g.fillRect(x, r * rh, len, rh);
        for (var i = 0; i < 14; i++) { g.strokeStyle = 'rgba(60,35,15,' + rr(0.04, 0.14).toFixed(3) + ')'; g.lineWidth = rr(0.5, 1.6); var yy = r * rh + R() * rh; g.beginPath(); g.moveTo(x, yy); g.lineTo(x + len, yy + rr(-2, 2)); g.stroke(); }
        g.fillStyle = 'rgba(30,18,8,.55)'; g.fillRect(x, r * rh, 1.5, rh);
        x += len;
      }
      g.fillStyle = 'rgba(30,18,8,.5)'; g.fillRect(0, r * rh, w, 1.5);
    }
  });
  var texPaint = canvasTex(256, 256, function (g, w, h) {
    g.fillStyle = '#d0d0cf'; g.fillRect(0, 0, w, h);
    specks(g, w, h, 2500, 0.02, 0.06, '50,50,50', 2); specks(g, w, h, 1200, 0.02, 0.05, '255,255,255', 2);
  });
  var texFabric = canvasTex(256, 256, function (g, w, h) {
    g.fillStyle = '#d6d6d6'; g.fillRect(0, 0, w, h);
    for (var x = 0; x < w; x += 3) { g.fillStyle = 'rgba(0,0,0,' + rr(0.05, 0.16).toFixed(3) + ')'; g.fillRect(x, 0, 1, h); }
    for (var y = 0; y < h; y += 3) { g.fillStyle = 'rgba(255,255,255,' + rr(0.04, 0.14).toFixed(3) + ')'; g.fillRect(0, y, w, 1); }
    specks(g, w, h, 1200, 0.05, 0.14, '0,0,0', 2);
  });
  var texFelt = canvasTex(256, 256, function (g, w, h) {
    g.fillStyle = '#c8c8c8'; g.fillRect(0, 0, w, h);
    specks(g, w, h, 9000, 0.04, 0.12, '0,0,0', 1.6); specks(g, w, h, 5000, 0.03, 0.09, '255,255,255', 1.4);
  });

  var texGrass = canvasTex(512, 512, function (g, w, h) {
    g.fillStyle = '#9aa77e'; g.fillRect(0, 0, w, h);
    // a lawn repeats every few metres: a patch or a blade that runs off one edge comes back in at the other, so no seam shows
    var wrap = function (x, y, r, f) { [-w, 0, w].forEach(function (ox) { [-h, 0, h].forEach(function (oy) { if (x + ox + r > 0 && x + ox - r < w && y + oy + r > 0 && y + oy - r < h) f(x + ox, y + oy); }); }); };
    for (var i = 0; i < 30; i++) { var x = R() * w, y = R() * h, r = rr(40, 140), c0 = R() < 0.5 ? 'rgba(60,70,30,.12)' : 'rgba(255,250,200,.08)';
      wrap(x, y, r, function (x, y) { var gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, c0); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r); }); }  // lint: opaque
    for (i = 0; i < 9000; i++) { g.strokeStyle = 'rgba(' + (R() < 0.5 ? '40,60,20' : '230,240,200') + ',' + rr(0.05, 0.2).toFixed(3) + ')'; g.lineWidth = 1; var x0 = R() * w, y0 = R() * h, dx = rr(-2, 2), dy = rr(3, 8);
      wrap(x0, y0, 9, function (x, y) { g.beginPath(); g.moveTo(x, y); g.lineTo(x + dx, y - dy); g.stroke(); }); }
  });
  var texGravel = canvasTex(512, 512, function (g, w, h) {
    g.fillStyle = '#c8c2b6'; g.fillRect(0, 0, w, h);
    for (var i = 0; i < 7000; i++) { var c = rr(120, 235) | 0; g.fillStyle = 'rgba(' + c + ',' + (c - 6) + ',' + (c - 16) + ',' + rr(0.4, 0.9).toFixed(2) + ')'; var s = rr(1.5, 4.5); g.beginPath(); g.ellipse(R() * w, R() * h, s, s * rr(0.6, 1), R() * 3, 0, 6.3); g.fill(); }
  });
  var texPaving = canvasTex(512, 512, function (g, w, h) {
    var n = 4, tw = w / n;
    g.fillStyle = 'hsl(36,6%,68%)'; g.fillRect(0, 0, w, h);   // under the half-offset rows, so their first half tile is paved too
    for (var y = 0; y < n * 2; y++) for (var x = -1; x < n; x++) {
      var l = rr(0.62, 0.74); g.fillStyle = 'hsl(36,6%,' + (l * 100).toFixed(0) + '%)'; g.fillRect(x * tw + (y % 2) * tw / 2, y * tw / 2, tw, tw / 2);
    }
    specks(g, w, h, 5000, 0.03, 0.1, '40,40,40', 2);
    g.fillStyle = 'rgba(40,38,34,.55)';
    for (y = 0; y <= n * 2; y++) { g.fillRect(0, y * tw / 2 - 1, w, 2); for (x = 0; x <= n; x++) g.fillRect(x * tw + (y % 2) * tw / 2 - 1, y * tw / 2, 2, tw / 2); }
  });
  // foliage: small leaves in light and shade, so a crown reads as leaves and not as a smooth ball
  var texLeaf = canvasTex(256, 256, function (g, w, h) {
    g.fillStyle = '#b8c4a0'; g.fillRect(0, 0, w, h);
    for (var i = 0; i < 2600; i++) {
      var x = R() * w, y = R() * h, l = rr(0.45, 1.15);
      g.fillStyle = 'rgba(' + [90 * l, 120 * l, 60 * l].map(function (v) { return Math.min(255, v + 60) | 0; }).join(',') + ',' + rr(0.35, 0.8).toFixed(2) + ')';
      g.beginPath(); g.ellipse(x, y, rr(2, 5), rr(1, 2.5), R() * 3.14, 0, 6.3); g.fill();
    }
    specks(g, w, h, 1500, 0.15, 0.4, '20,35,15', 2.2);
  });
  var texSoil = canvasTex(256, 256, function (g, w, h) {
    g.fillStyle = '#7a6250'; g.fillRect(0, 0, w, h);
    specks(g, w, h, 6000, 0.1, 0.35, '30,20,12', 2.4); specks(g, w, h, 2000, 0.05, 0.2, '200,180,150', 1.6);
  });

  // ---------- materials ----------
  var mk = function (opt) { var o = { vertexColors: true, roughness: 0.7, metalness: 0 }; for (var k in opt) o[k] = opt[k]; return kit.probe(new THREE.MeshStandardMaterial(o), 0.7); };
  // a pack's room may bring its own floor (F.floorMap: sheet vinyl, raised-floor tiles), with its tile size and roughness
  var floorTex = F.floorMap ? F.floorMap(canvasTex, specks) : F.floorTex === 'planks' ? texPlanks : texConcrete;
  var MAT = {
    wood: { m: mk({ map: texWood, roughness: 0.5 }), tile: 1.1, cast: true },
    slat: { m: mk({ map: texWoodV, roughness: 0.6 }), tile: 0.9, cast: true },
    floor: { m: mk({ map: floorTex, roughness: F.floorRough || (F.floorTex === 'planks' ? 0.5 : 0.55), metalness: F.floorTex === 'planks' ? 0 : 0.04 }), tile: F.floorTile || (F.floorTex === 'planks' ? 1.6 : 2.4), cast: false },
    paint: { m: mk({ map: texPaint, roughness: 0.92 }), tile: 1.5, cast: true },
    ceil: { m: mk({ roughness: 0.95 }), tile: 1, cast: false },
    fabric: { m: mk({ map: texFabric, roughness: 1 }), tile: 0.45, cast: true },
    felt: { m: mk({ map: texFelt, roughness: 1 }), tile: 0.6, cast: true },
    metal: { m: mk({ roughness: 0.4, metalness: 0.6 }), tile: 1, cast: true },
    paper: { m: mk({ roughness: 0.92 }), tile: 1, cast: true },
    ceramic: { m: mk({ roughness: 0.28 }), tile: 1, cast: true },
    glow: { m: new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }), tile: 1, cast: false },
    glass: { m: mk({ roughness: 0.08, metalness: 0.1, transparent: true, opacity: 0.18, depthWrite: false }), tile: 1, cast: false },
    grass: { m: mk({ map: texGrass, roughness: 0.95 }), tile: 3.0, cast: false },
    gravel: { m: mk({ map: texGravel, roughness: 0.95 }), tile: 1.4, cast: false },
    paving: { m: mk({ map: texPaving, roughness: 0.85 }), tile: 2.4, cast: false },
    soil: { m: mk({ map: texSoil, roughness: 1 }), tile: 0.8, cast: false },
    leaf: { m: mk({ map: texLeaf, roughness: 0.9 }), tile: 0.55, cast: true }
  };

  // ---------- merged geometry: x, y, z are local to the current frame (push / pop) ----------
  var parts = {}; Object.keys(MAT).forEach(function (k) { parts[k] = []; });
  var FM = new THREE.Matrix4(), FS = [], FY = 0;     // the current frame, and its turn about y (radians) for kit elements
  var tmpM = new THREE.Matrix4(), tmpQ = new THREE.Quaternion(), tmpE = new THREE.Euler(), tmpP = new THREE.Vector3(), tmpS = new THREE.Vector3();
  var push = function (x, y, z, ry) {
    FS.push([FM.clone(), FY]); FM.multiply(tmpM.makeTranslation(x, y, z));
    if (ry) { FM.multiply(tmpM.makeRotationY(ry)); FY += ry; }
  };
  var pop = function () { var f = FS.pop(); FM = f[0]; FY = f[1]; };
  var reset = function () { FM = new THREE.Matrix4(); FS = []; FY = 0; };
  var wp = function (x, y, z) { return new THREE.Vector3(x, y, z).applyMatrix4(FM); };
  var cc = function (hex) { return new THREE.Color(hex).convertSRGBToLinear(); };
  var cache = {};
  // hard goods (a small radius): a crisp face with one rounded step at the edge that catches the light (kit.chamfer);
  // soft goods (cushions, 2 cm and up): the whole face rounds over, like a pillow
  var rbox = function (w, h, d, r) {
    if (r < 0.02) {
      r = Math.max(0, Math.min(r, w / 2 * 0.6, h / 2 * 0.6, d / 2 * 0.6));
      if (r < 0.0015) { var bk = 'b' + w.toFixed(3) + h.toFixed(3) + d.toFixed(3); return cache[bk] || (cache[bk] = new THREE.BoxGeometry(w, h, d)); }
      return kit.chamfer(w, h, d, r);
    }
    var key = 'b' + w.toFixed(3) + h.toFixed(3) + d.toFixed(3) + r;
    if (cache[key]) return cache[key];
    r = Math.min(r, w / 2 * 0.98, h / 2 * 0.98, d / 2 * 0.98);
    var g = new THREE.BoxGeometry(w, h, d, 2, 2, 2), p = g.attributes.position, n = g.attributes.normal, v = new THREE.Vector3(), inn = new THREE.Vector3();
    var hx = w / 2 - r, hy = h / 2 - r, hz = d / 2 - r;
    for (var i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      inn.set(Math.max(-hx, Math.min(hx, v.x)), Math.max(-hy, Math.min(hy, v.y)), Math.max(-hz, Math.min(hz, v.z)));
      v.sub(inn);
      if (v.lengthSq() > 1e-12) { v.normalize(); n.setXYZ(i, v.x, v.y, v.z); p.setXYZ(i, inn.x + v.x * r, inn.y + v.y * r, inn.z + v.z * r); }
    }
    return (cache[key] = g);
  };
  var cylG = function (rt, rb, h, seg) { var k = 'c' + rt + '_' + rb + '_' + h + '_' + seg; return cache[k] || (cache[k] = new THREE.CylinderGeometry(rt, rb, h, seg || 16, 1)); };
  var sphG = function (r, ws, hs) { var k = 's' + r + '_' + ws; return cache[k] || (cache[k] = new THREE.SphereGeometry(r, ws || 14, hs || 10)); };
  var put = function (mat, geo, color, x, y, z, rx, ry, rz, sx, sy, sz) {
    tmpQ.setFromEuler(tmpE.set(rx || 0, ry || 0, rz || 0, 'YXZ'));
    var m = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), tmpQ, new THREE.Vector3(sx == null ? 1 : sx, sy == null ? 1 : sy, sz == null ? 1 : sz));
    m.premultiply(FM);
    parts[mat].push({ g: geo, m: m, c: cc(color) });
    foot(mat, geo, m);
    if (TRACK) { if (!geo.boundingBox) geo.computeBoundingBox(); _tb.copy(geo.boundingBox).applyMatrix4(m); if (_tb.min.y < OVER) TRACK.union(_tb); }
  };
  // the room a station's things take (world box), while one is built: floor words in front of them keep them in the shot.
  // What hangs overhead (a pendant over the table, a cable up to the tray: its bottom above OVER) is not the thing's body
  var OVER = 2.2;
  var TRACK = null, _tb = new THREE.Box3();
  // contact shadows (kit.contact): every part that stands on the ground, the room's own furniture and kit elements alike
  var CONTACT = [], NOFOOT = { floor: 1, grass: 1, gravel: 1, paving: 1, soil: 1, glow: 1, glass: 1, ceil: 1 }, _cb = new THREE.Box3();
  var foot = function (mat, geo, m) {
    if (NOFOOT[mat]) return;
    if (!geo.boundingBox) geo.computeBoundingBox();
    var bb = geo.boundingBox, e = m.elements; _cb.copy(bb).applyMatrix4(m);
    var h = _cb.max.y - _cb.min.y; if (_cb.min.y > 0.03 || _cb.min.y < -0.05 || h < 0.06) return;
    if (Math.abs(e[1]) + Math.abs(e[9]) < 1e-3) {   // turned about y only: the footprint is the part's own rectangle
      var sx = Math.hypot(e[0], e[2]), sz = Math.hypot(e[8], e[10]), c = bb.getCenter(tmpP).applyMatrix4(m);
      CONTACT.push({ x: c.x, z: c.z, w: (bb.max.x - bb.min.x) * sx, d: (bb.max.z - bb.min.z) * sz, h: h, yaw: Math.atan2(-e[2], e[0]) });
    } else CONTACT.push({ x: (_cb.min.x + _cb.max.x) / 2, z: (_cb.min.z + _cb.max.z) / 2, w: _cb.max.x - _cb.min.x, d: _cb.max.z - _cb.min.z, h: h });
  };
  var box = function (mat, color, w, h, d, x, y, z, ry, r, rx, rz) { put(mat, rbox(w, h, d, r == null ? 0.006 : r), color, x, y, z, rx, ry, rz); };
  var onto = function (mat, color, w, h, d, x, y0, z, ry, r) { box(mat, color, w, h, d, x, y0 + h / 2, z, ry, r); };
  var cyl = function (mat, color, r, h, x, y, z, seg, rx, ry, rz) { put(mat, cylG(r, r, h, seg || 16), color, x, y, z, rx, ry, rz); };
  var sph = function (mat, color, r, x, y, z, sx, sy, sz) { put(mat, sphG(r), color, x, y, z, 0, 0, 0, sx, sy, sz); };
  var up = new THREE.Vector3(0, 1, 0);
  var rod = function (mat, color, a, b, rTop, rBot, seg) {
    var A = new THREE.Vector3(a[0], a[1], a[2]), B = new THREE.Vector3(b[0], b[1], b[2]);
    var dir = B.clone().sub(A), len = dir.length(); dir.normalize();
    var m = new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(0.5), new THREE.Quaternion().setFromUnitVectors(up, dir), new THREE.Vector3(1, 1, 1));
    m.premultiply(FM);
    parts[mat].push({ g: cylG(rTop, rBot == null ? rTop : rBot, len, seg || 8), m: m, c: cc(color) });
  };
  var finalize = function () {
    Object.keys(parts).forEach(function (name) {
      var list = parts[name]; if (!list.length) return;
      var nv = 0, ni = 0;
      list.forEach(function (e) { nv += e.g.attributes.position.count; ni += e.g.index.count; });
      var pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), col = new Float32Array(nv * 3), uv = new Float32Array(nv * 2);
      var idx = new Uint32Array(ni), vo = 0, io = 0, tile = MAT[name].tile;
      var v = new THREE.Vector3(), n = new THREE.Vector3(), nm = new THREE.Matrix3();
      list.forEach(function (e) {
        var p = e.g.attributes.position, nn = e.g.attributes.normal, ix = e.g.index;
        nm.getNormalMatrix(e.m);
        for (var i = 0; i < p.count; i++) {
          v.fromBufferAttribute(p, i).applyMatrix4(e.m); n.fromBufferAttribute(nn, i).applyMatrix3(nm).normalize();
          var o = vo + i;
          pos[o * 3] = v.x; pos[o * 3 + 1] = v.y; pos[o * 3 + 2] = v.z;
          nor[o * 3] = n.x; nor[o * 3 + 1] = n.y; nor[o * 3 + 2] = n.z;
          col[o * 3] = e.c.r; col[o * 3 + 1] = e.c.g; col[o * 3 + 2] = e.c.b;
          var ax = Math.abs(n.x), ay = Math.abs(n.y), az = Math.abs(n.z);
          if (ay >= ax && ay >= az) { uv[o * 2] = v.x / tile; uv[o * 2 + 1] = v.z / tile; }
          else if (az >= ax) { uv[o * 2] = v.x / tile; uv[o * 2 + 1] = v.y / tile; }
          else { uv[o * 2] = v.z / tile; uv[o * 2 + 1] = v.y / tile; }
        }
        for (var j = 0; j < ix.count; j++) idx[io + j] = ix.getX(j) + vo;
        vo += p.count; io += ix.count;
      });
      var g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
      g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
      g.setIndex(new THREE.BufferAttribute(idx, 1));
      var mesh = new THREE.Mesh(g, MAT[name].m);
      mesh.castShadow = MAT[name].cast; mesh.receiveShadow = name !== 'glow' && name !== 'glass';
      S.add(mesh);
    });
  };

  // ---------- kit elements, points and surfaces ----------
  var FLAT = { frame: 1, sticky: 1, window: 1 };   // hung flat on a wall: no shadow of their own
  var place = function (name, opts, x, y, z, yaw) {
    var g = kit.build(name, Object.assign({ light: false }, opts));
    g.position.copy(wp(x, y, z)); g.rotation.y = (yaw || 0) * PI / 180 + FY;
    g.traverse(function (m) { if (m.isMesh && !m.material.transparent) { m.receiveShadow = true; m.castShadow = !FLAT[name]; } });
    if (g.position.y < 0.05 && !FLAT[name]) {
      var cy = Math.cos(g.rotation.y), sy = Math.sin(g.rotation.y);
      (g.userData.feet || []).forEach(function (f) {
        var lx = (f[0] + f[2]) / 2, lz = (f[1] + f[3]) / 2;
        CONTACT.push({ x: g.position.x + lx * cy + lz * sy, z: g.position.z - lx * sy + lz * cy, w: f[2] - f[0], d: f[3] - f[1], h: f[4], yaw: g.rotation.y });
      });
    }
    if (TRACK) {   // its solid parts only (not a lamp's halo or the pool of light it throws)
      g.updateMatrixWorld(true);
      g.traverse(function (m) {
        if (!m.isMesh || !m.geometry || (m.material && m.material.transparent)) return;
        if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
        _tb.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld); if (_tb.min.y < OVER) TRACK.union(_tb);
      });
    }
    S.add(g); return g;
  };
  var pt = function (name, x, y, z, r) { if (api.point) api.point(name, wp(x, y, z), { r: r || 0.4 }); };
  var pto = function (name, obj, at, r) { if (api.point) api.point(name, obj, { at: at, r: r || 0.4 }); };
  var anchorAt = function (x, y, z) { var o = new THREE.Object3D(); o.position.copy(wp(x, y, z)); S.add(o); return o; };
  // a point in a figure's own space, for pose 'point' (target and figure in the current frame)
  var aim = function (px, pz, yawDeg, tx, ty, tz) {
    var th = yawDeg * PI / 180, dx = tx - px, dz = tz - pz;
    return [dx * Math.cos(th) - dz * Math.sin(th), ty, dx * Math.sin(th) + dz * Math.cos(th)];
  };

  // ---------- small props ----------
  var BOOKC = ['#8a3b2e', '#2f4a5e', '#c9a24a', '#4f6b4a', '#d8cbb0', '#5a3a5c', '#a8553a', '#233447', '#7d8a6a', '#b8b0a0', '#3a3a3e', '#c47a4a'];
  var books = function (x0, y0, z, width, maxH, depth) {
    var x = x0;
    while (x < x0 + width - 0.05) {
      var w = rr(0.022, 0.06), h = rr(maxH * 0.62, maxH), d = depth * rr(0.8, 1);
      if (R() < 0.08) { x += rr(0.05, 0.14); continue; }
      box('paper', pick(BOOKC), w, h, d, x + w / 2, y0 + h / 2, z, 0, 0.003); x += w + 0.004;
    }
  };
  var plant = function (x, z, s, pot) {
    cyl('ceramic', pot || '#2a2a2c', 0.15 * s, 0.34 * s, x, 0.17 * s, z, 20);
    cyl('paint', '#1d160f', 0.135 * s, 0.02, x, 0.335 * s, z, 16);
    var n = Math.floor(12 + 6 * s);
    for (var i = 0; i < n; i++) {
      var a = R() * 6.28, h = rr(0.55, 1.2) * s, rad = rr(0.05, 0.36) * s;
      var tip = [x + Math.cos(a) * rad, 0.34 * s + h * 0.85, z + Math.sin(a) * rad];
      rod('paint', '#3d5a34', [x, 0.34 * s, z], tip, 0.004, 0.007, 5);
      put('paint', sphG(0.1 * s, 10, 8), pick(['#4a6e3a', '#3e6034', '#587c40']), tip[0], tip[1], tip[2], 0, a, rr(-0.5, 0.5), 1.0, 0.18, 0.6);
    }
  };
  var mug = function (x, y, z, color) { cyl('ceramic', color, 0.04, 0.09, x, y + 0.045, z, 14); box('ceramic', color, 0.012, 0.05, 0.03, x + 0.05, y + 0.05, z, 0, 0.004); };
  // an office chair at (x, z); faces +z when ry = 0
  var chair = function (x, z, ry) {
    var cs = Math.cos(ry), sn = Math.sin(ry), at = function (lx, lz) { return [x + lx * cs + lz * sn, z - lx * sn + lz * cs]; };
    var p;
    p = at(0, 0); box('fabric', F.fabric, 0.5, 0.07, 0.48, p[0], 0.5, p[1], ry, 0.03);
    p = at(0, -0.25); box('fabric', F.fabric, 0.48, 0.5, 0.06, p[0], 0.84, p[1], ry, 0.03, -0.1);
    p = at(0, -0.27); box('metal', '#1d1f22', 0.05, 0.22, 0.03, p[0], 0.62, p[1], ry, 0.01);
    [-1, 1].forEach(function (s) { p = at(s * 0.27, -0.02); box('metal', '#1d1f22', 0.03, 0.03, 0.3, p[0], 0.68, p[1], ry, 0.01); p = at(s * 0.27, -0.12); box('metal', '#1d1f22', 0.025, 0.16, 0.025, p[0], 0.6, p[1], ry, 0.008); });
    cyl('metal', '#1d1f22', 0.025, 0.36, x, 0.28, z, 8);
    for (var i = 0; i < 5; i++) { var a = i / 5 * 6.283 + ry; rod('metal', '#1d1f22', [x, 0.1, z], [x + Math.cos(a) * 0.3, 0.05, z + Math.sin(a) * 0.3], 0.016, 0.016, 6); sph('paint', '#111', 0.025, x + Math.cos(a) * 0.31, 0.03, z + Math.sin(a) * 0.31); }
  };
  var rug = function (x, z, w, d, color) {
    box('fabric', color, w, 0.012, d, x, 0.006, z, 0, 0.004);
    box('fabric', '#3a3c40', w - 0.14, 0.014, d - 0.14, x, 0.007, z, 0, 0.003);
    box('fabric', color, w - 0.2, 0.016, d - 0.2, x, 0.008, z, 0, 0.003);
  };
  // vertical walnut slats on a dark backing, wall plane at z = 0, from y0 to y1
  var slats = function (cx, w, y0, y1) {
    var hgt = y1 - y0, n = Math.max(2, Math.floor(w / 0.075));
    box('paint', F.base, w, hgt, 0.012, cx, y0 + hgt / 2, 0.006, 0, 0.002);
    for (var i = 0; i < n; i++) {
      var x = cx - w / 2 + (i + 0.5) * (w / n), t = 0.9 + R() * 0.2, c = new THREE.Color(F.slat).multiplyScalar(t);
      box('slat', '#' + c.getHexString(), 0.042, hgt, 0.026, x, y0 + hgt / 2, 0.026, 0, 0.004);
    }
    // a hidden strip at the top washes the slats with warm light, fading down the wall
    box('metal', F.trim, w + 0.04, 0.05, 0.09, cx, y1 + 0.025, 0.045, 0, 0.004);
    box('glow', '#ffdcae', w - 0.04, 0.008, 0.03, cx, y1 - 0.004, 0.06, 0, 0.002);
    var wash = new THREE.Mesh(new THREE.PlaneGeometry(w, hgt * 0.8), washMat());
    wash.position.copy(wp(cx, y1 - hgt * 0.4, 0.0405)); wash.renderOrder = 1; S.add(wash);
  };
  // additive, drawn on an opaque black-to-warm ramp: black adds nothing, so no alpha edge to speckle
  var WM = null;
  var washMat = function () {
    if (WM) return WM;
    var t = canvasTex(4, 256, function (g, w, h) {
      var gr = g.createLinearGradient(0, 0, 0, h);
      gr.addColorStop(0, 'rgb(150,104,62)'); gr.addColorStop(0.25, 'rgb(70,46,26)'); gr.addColorStop(0.7, 'rgb(14,9,5)'); gr.addColorStop(1, 'rgb(0,0,0)');
      g.fillStyle = gr; g.fillRect(0, 0, w, h);
    }, true);
    return (WM = new THREE.MeshBasicMaterial({ map: t, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, toneMapped: false }));
  };
  // a marker drawing for a whiteboard that carries no page: boxes, arrows, a little chart, scribbled lines
  var boardArtTex = function (seed) {
    var r = api.rnd(seed || 11);
    return canvasTex(1024, 576, function (g, w, h) {
      g.fillStyle = '#f4f4ef'; g.fillRect(0, 0, w, h);
      var ink = ['#1f4fa0', '#c0453b', '#222222'], line = function (pts, c, lw) { g.strokeStyle = c; g.lineWidth = lw || 5; g.lineJoin = 'round'; g.lineCap = 'round'; g.beginPath(); pts.forEach(function (p, i) { g[i ? 'lineTo' : 'moveTo'](p[0], p[1]); }); g.stroke(); };
      var scrib = function (x, y, len, c) { var pts = [], k; for (k = 0; k <= len; k += 9) pts.push([x + k, y + Math.sin(k * 0.35 + r() * 3) * 3 + (r() - 0.5) * 2]); line(pts, c, 3); };
      for (var i = 0; i < 3; i++) {
        var bx = 70 + i * 300, by = 90 + (i % 2) * 60;
        line([[bx, by], [bx + 200, by + 2], [bx + 198, by + 120], [bx + 2, by + 118], [bx, by]], ink[i % 3], 5);
        scrib(bx + 20, by + 45, 150, ink[2]); scrib(bx + 20, by + 80, 110, ink[2]);
        if (i < 2) { line([[bx + 210, by + 60], [bx + 290, by + 60 + (i ? -30 : 30)]], ink[1], 5); line([[bx + 275, by + 48 + (i ? -30 : 30)], [bx + 290, by + 60 + (i ? -30 : 30)], [bx + 272, by + 70 + (i ? -30 : 30)]], ink[1], 5); }
      }
      line([[80, 520], [80, 340], [80, 520], [420, 520]], ink[2], 4);
      var pts = []; for (var k = 0; k < 7; k++) pts.push([100 + k * 50, 500 - (k * 18 + r() * 40)]); line(pts, ink[0], 6);
      for (k = 0; k < 6; k++) scrib(540, 360 + k * 34, 200 + r() * 200, k % 3 === 0 ? ink[1] : ink[2]);
    }, true);
  };

  // ---------- items: each builds itself in a frame whose origin is its place (wall plane at z = 0 for wall and side
  // items, the footprint's centre for front items) and returns { focus: [x, y, z], r, lamp: [x, y, z] } in that frame ----------
  var W = {};            // width along the wall
  var D = {};            // depth into the room
  var B = {};            // builders
  var LIST = function (o, key, def) { return (o[key] && o[key].length ? o[key] : def).slice(0, 6); };
  var presenterAt = function (o, w, ty) {   // a person at the item's left, pointing at it (the item sits 0.45 right of its slot's centre)
    if (!o.presenter) return;
    var px = -(w / 2 + 0.35), pz = 0.75, yaw = 28;
    place('person', { pose: 'point', seed: 9 + (o.name || '').length, target: aim(px, pz, yaw, 0.45 - w * 0.25, ty, 0.02) }, px + 0.45, 0, pz, yaw);
  };
  var DSIZE = { s: 1.5, m: 1.9, l: 2.4 };

  W.display = function (o) { return (DSIZE[o.size] || DSIZE.m) + 1.1; };
  D.display = function () { return 0.55; };
  B.display = function (o) {
    var w = DSIZE[o.size] || DSIZE.m, h = w * 9 / 16, cy = 1.5, pw = w + 1.1, carrier = !!USED[o.name];
    if (!F.backing) slats(0, pw, 0, H - 0.42);
    var ft = 0.035;
    place('screen', { w: w, stand: false, content: carrier ? 'blank' : (o.content || 'dashboard'), color: L.accent2, color2: L.accent, surface: carrier ? o.name : undefined, shot: { fill: 0.5 } }, 0, cy - h / 2 - ft, 0.074, 0);
    // camera bar on top, low cabinet below with a soundbar and a small plant
    box('metal', '#16171a', 0.52, 0.05, 0.06, 0, cy + h / 2 + ft + 0.05, 0.09, 0, 0.01);
    sph('ceramic', '#0a0a0c', 0.014, 0, cy + h / 2 + ft + 0.05, 0.121);
    if (F.backing) F.backing(ctx, { w: pw, screen: w, h: h, cy: cy });
    else {
      var cw = Math.min(pw - 0.3, w * 1.05), ch = 0.5, cd = 0.42, cz = 0.04 + cd / 2;
      box('metal', F.trim, cw - 0.08, 0.08, cd - 0.06, 0, 0.04, cz - 0.02, 0, 0.004);
      var nd = Math.max(2, Math.round(cw / 0.55));
      for (var i = 0; i < nd; i++) box('wood', F.wood, cw / nd - 0.008, ch - 0.02, 0.02, -cw / 2 + (i + 0.5) * cw / nd, 0.08 + ch / 2, cz + cd / 2 - 0.01, 0, 0.004);
      box('wood', F.wood, cw, ch, cd - 0.03, 0, 0.08 + ch / 2, cz - 0.015, 0, 0.008);
      box('wood', F.top, cw + 0.02, 0.03, cd + 0.02, 0, 0.08 + ch + 0.015, cz, 0, 0.006);
      var ty = 0.08 + ch + 0.03;
      box('metal', '#141518', 0.9, 0.07, 0.09, 0, ty + 0.035, cz - 0.08, 0, 0.02);
      plant(cw / 2 - 0.25, cz, 0.55, '#d8d4cc');
      for (i = 0; i < 4; i++) onto('paper', pick(BOOKC), 0.24 - i * 0.01, 0.03, 0.3, -cw / 2 + 0.3, ty + i * 0.03, cz, 0.08 * i, 0.004);
    }
    pt(o.name, 0, cy, 0.1, w * 0.5);
    return { focus: [0, 1.3, 0.3], r: pw * 0.5, lamp: [0, H - 0.7, 1.3] };
  };

  W.board = function (o) { return o.stand ? 1.9 : (o.w || 2.4) + (o.presenter ? 0.9 : 0) + 0.2; };
  D.board = function (o) { return o.stand ? 1.2 : o.presenter ? 1.2 : 0.15; };
  B.board = function (o) {
    var carrier = !!USED[o.name], w, h, cy, face;
    if (o.stand) {
      // mobile whiteboard: steel posts on wheeled feet, standing a little out from the wall
      w = 1.6; h = 1.0; cy = 1.35; var z = 0.7;
      [-1, 1].forEach(function (s) {
        var x = s * (w / 2 + 0.05);
        box('metal', '#8d9399', 0.04, 1.86, 0.04, x, 0.93 + 0.08, z, 0, 0.01);
        box('metal', '#8d9399', 0.05, 0.04, 0.62, x, 0.11, z, 0, 0.01);
        [-0.28, 0.28].forEach(function (dz) { cyl('metal', '#1d1f22', 0.04, 0.03, x, 0.04, z + dz, 12, 0, 0, PI / 2); });
      });
      face = place('board', { w: w, h: h, surface: carrier ? o.name : undefined }, 0, cy, z, 0);
      if (!carrier) artPlane(w - 0.07, h - 0.07, 0, cy, z + 0.0165, o.name);
      pt(o.name, 0, cy, z + 0.03, w * 0.5);
      return { focus: [0, 1.2, z], r: 1.2, lamp: [0, H - 0.7, z + 1.2] };
    }
    w = o.w || 2.4; h = Math.max(1.0, Math.min(1.35, w * 0.52)); cy = 1.5;
    var bx = o.presenter ? 0.45 : 0;
    if (o.glass) {
      // frameless glass board on four standoffs
      box('paper', '#f3f3ef', w, h, 0.012, bx, cy, 0.036, 0, 0.004);
      [-1, 1].forEach(function (sx) { [-1, 1].forEach(function (sy) {
        cyl('metal', '#b8bcc0', 0.016, 0.032, bx + sx * (w / 2 - 0.07), cy + sy * (h / 2 - 0.07), 0.016, 14, PI / 2);
        cyl('metal', '#d4d8dc', 0.02, 0.008, bx + sx * (w / 2 - 0.07), cy + sy * (h / 2 - 0.07), 0.046, 14, PI / 2);
      }); });
      box('metal', '#8d9399', w * 0.45, 0.02, 0.06, bx + w * 0.2, cy - h / 2 - 0.05, 0.06, 0, 0.004);
      [['#c0453b', 0], ['#1f4fa0', 0.12], ['#222', 0.24]].forEach(function (m) { cyl('ceramic', m[0], 0.009, 0.13, bx + w * 0.1 + m[1], cy - h / 2 - 0.03, 0.06, 8, 0, 0, PI / 2); });
      if (carrier && api.surface) api.surface(o.name, anchorAt(bx, cy, 0.053), { w: w - 0.16, h: h - 0.16, kind: 'board', tone: 'light' });
      else artPlane(w - 0.2, h - 0.2, bx, cy, 0.053, o.name);
    } else {
      place('board', { w: w, h: h, surface: carrier ? o.name : undefined }, bx, cy, 0.004, 0);
      if (!carrier) artPlane(w - 0.07, h - 0.07, bx, cy, 0.0205, o.name);
    }
    presenterAt(o, w, cy);
    pt(o.name, bx, cy, 0.05, w * 0.45);
    return { focus: [bx, cy - 0.1, 0.3], r: w * 0.6, lamp: [bx, H - 0.7, 1.3] };
  };
  // the marker drawing on a board that carries no page
  var artMats = {};
  var artPlane = function (w, h, x, y, z, seed) {
    var k = String(seed), s = 0; for (var i = 0; i < k.length; i++) s = (s * 31 + k.charCodeAt(i)) >>> 0;
    var m = artMats[k] || (artMats[k] = new THREE.MeshStandardMaterial({ map: boardArtTex(s % 9973 + 1), roughness: 0.45 }));
    var p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m); p.position.copy(wp(x, y, z)); p.receiveShadow = true; S.add(p);
  };

  W.poster = function (o) { return (o.w || 1.5) + 0.3; };
  D.poster = function () { return 0.1; };
  B.poster = function (o) {
    var w = o.w || 1.5, h = o.h || 1.05, cy = 1.6, carrier = !!USED[o.name];
    place('frame', { w: w, h: h, seed: 21, art: carrier ? 'blank' : 'abstract', surface: carrier ? o.name : undefined, frameColor: '#1a1a1c' }, 0, cy, 0.004, 0);
    pt(o.name, 0, cy, 0.05, Math.max(w, h) * 0.5);
    return { focus: [0, cy - 0.15, 0.2], r: Math.max(w, h) * 0.7, lamp: [0, H - 0.7, 1.2] };
  };

  W.book = function () { return 1.2; };
  D.book = function () { return 0.9; };
  B.book = function (o) {
    var th = 60 * PI / 180, bx = 0, bz = 0.55, by = 1.05, carrier = !!USED[o.name] || !!USED[o.name + '.L'] || !!USED[o.name + '.R'];
    box('wood', F.wood, 0.8, 0.02, 0.5, bx, by - 0.006, bz - 0.0104, 0, 0.004, th, 0);
    rod('metal', '#1d1f22', [bx, 0.02, bz - 0.1], [bx, by - 0.1, bz - 0.1], 0.03, 0.03, 12);
    cyl('metal', '#1d1f22', 0.22, 0.02, bx, 0.01, bz - 0.1, 24);
    box('wood', F.wood, 0.8, 0.02, 0.03, bx, by - 0.2, bz + 0.12, 0, 0.004);
    var bk = place('book', { w: 0.3, h: 0.4, scale: 1.25, coverColor: '#7a3a30', surface: carrier ? o.name : undefined, open: carrier ? 0 : 1 }, bx, by, bz, 0);
    bk.rotation.x = th;
    pt(o.name, bx, by + 0.1, bz + 0.1, 0.35);
    return { focus: [0, 1.0, bz], r: 0.8, lamp: [0, H - 0.7, 1.4] };
  };

  W.notes = function (o) { return LIST(o, 'groups', ['a', 'b', 'c']).length * 0.95 + 0.3 + (o.presenter ? 0.9 : 0); };
  D.notes = function (o) { return o.presenter ? 1.2 : 0.1; };
  B.notes = function (o) {
    var gs = LIST(o, 'groups', ['a', 'b', 'c']), gw = 0.95, w = gs.length * gw + 0.3, h = 1.5, cy = 1.5, bx = o.presenter ? 0.45 : 0;
    box('metal', F.trim, w + 0.04, h + 0.04, 0.02, bx, cy, 0.01, 0, 0.004);
    box('felt', F.felt, w, h, 0.03, bx, cy, 0.025, 0, 0.008);
    gs.forEach(function (g, i) {
      var gx = bx - w / 2 + 0.15 + gw * (i + 0.5);
      box('paper', '#f4f1ea', 0.36, 0.13, 0.004, gx, cy + 0.52, 0.042, 0, 0.001);
      box('paper', '#3a3a3e', 0.2, 0.014, 0.002, gx, cy + 0.52, 0.0445, 0, 0.0005);
      sph('ceramic', '#c0453b', 0.012, gx, cy + 0.575, 0.046);
      place('sticky', { n: 6 + (i % 3), cols: 3, size: 0.12, seed: 5 + i * 7 }, gx, cy - 0.08, 0.041, 0);
      pt(o.name + '.' + g, gx, cy - 0.08, 0.05, 0.3);
    });
    presenterAt(o, w, cy);
    pt(o.name, bx, cy, 0.05, w * 0.45);
    return { focus: [bx, cy - 0.1, 0.3], r: w * 0.55, lamp: [bx, H - 0.7, 1.3] };
  };

  W.kanban = function (o) { return LIST(o, 'columns', ['todo', 'doing', 'done']).length * 0.78 + 0.5; };
  D.kanban = function () { return 0.1; };
  B.kanban = function (o) {
    var cs = LIST(o, 'columns', ['todo', 'doing', 'done']), cw = 0.78, w = cs.length * cw + 0.2, h = 1.4, cy = 1.5;
    var tape = ['#c9a24f', '#5b8fc9', '#6b9f71', '#b0707a', '#7a6a9a'];
    place('board', { w: w, h: h }, 0, cy, 0.004, 0);
    cs.forEach(function (c, i) {
      var cx = -w / 2 + 0.1 + cw * (i + 0.5);
      box('paper', tape[i % tape.length], cw - 0.14, 0.07, 0.003, cx, cy + h / 2 - 0.13, 0.0185, 0, 0.0005);
      box('paper', '#2a2a2e', 0.22, 0.012, 0.002, cx, cy + h / 2 - 0.13, 0.0205, 0, 0.0005);
      if (i) box('paper', '#3a3a3e', 0.008, h - 0.22, 0.002, cx - cw / 2, cy - 0.05, 0.0175, 0, 0.0005);
      var n = [5, 3, 4, 2, 3][i % 5];
      place('sticky', { n: n, cols: 2, size: 0.15, seed: 31 + i * 5, colors: [tape[i % tape.length], '#f0e6b8', '#e8c84a'] }, cx, cy - 0.12, 0.0172, 0);
      pt(o.name + '.' + c, cx, cy - 0.12, 0.03, 0.32);
    });
    pt(o.name, 0, cy, 0.03, w * 0.45);
    return { focus: [0, cy - 0.1, 0.3], r: w * 0.6, lamp: [0, H - 0.7, 1.3] };
  };

  W.clock = function () { return 0.7; };
  D.clock = function () { return 0.1; };
  B.clock = function (o) {
    var cy = 2.25, r = 0.21;
    cyl('metal', '#1a1b1e', r, 0.05, 0, cy, 0.025, 40, PI / 2);
    cyl('paper', '#f2f0ea', r - 0.02, 0.006, 0, cy, 0.052, 40, PI / 2);
    for (var i = 0; i < 12; i++) { var a = i / 12 * 2 * PI, l = i % 3 ? 0.025 : 0.045; box('metal', '#1a1b1e', 0.009, l, 0.003, Math.sin(a) * (r - 0.05), cy + Math.cos(a) * (r - 0.05), 0.0565, 0, 0.001, 0, -a); }
    [[-PI / 3 + 0.08, 0.1, 0.014], [PI / 3, 0.15, 0.009]].forEach(function (hd) { box('metal', '#111', hd[2], hd[1], 0.004, Math.sin(hd[0]) * hd[1] / 2, cy + Math.cos(hd[0]) * hd[1] / 2, 0.06, 0, 0.002, 0, -hd[0]); });
    cyl('metal', '#c0453b', 0.012, 0.006, 0, cy, 0.064, 12, PI / 2);
    pt(o.name, 0, cy, 0.07, 0.28);
    return { focus: [0, 1.8, 0.2], r: 0.8, lamp: [0, H - 0.7, 1.2] };
  };

  W.shelf = function () { return 1.6; };
  D.shelf = function () { return 0.45; };
  B.shelf = function (o) {
    var w = 1.3, z = 0.2;
    box('wood', F.wood, 0.04, 2.2, 0.34, -w / 2, 1.1, z, 0, 0.006); box('wood', F.wood, 0.04, 2.2, 0.34, w / 2, 1.1, z, 0, 0.006);
    for (var i = 0; i < 6; i++) {
      var yy = 0.06 + i * 0.42;
      box('wood', F.wood, w, 0.03, 0.34, 0, yy, z, 0, 0.006);
      if (i < 5) { if (i !== 2) books(-w / 2 + 0.04, yy + 0.015, z, w - 0.08, 0.3 + (i % 3) * 0.03, 0.26); else { onto('paper', '#d8d4cc', 0.34, 0.24, 0.28, -0.3, yy + 0.015, z, 0.05, 0.01); onto('paper', '#2f4a5e', 0.3, 0.2, 0.26, 0.15, yy + 0.015, z, -0.08, 0.01); plant(0.45, z, 0.32, '#d8d4cc'); } }
    }
    pt(o.name, 0, 1.2, z + 0.2, 0.8);
    return { focus: [0, 1.2, 0.3], r: 1.3, lamp: [0, H - 0.7, 1.2] };
  };

  var windows = [];
  W.window = function (o) { return (o.w || 2.0) + 0.4; };
  D.window = function () { return 0.15; };
  B.window = function (o) {
    var w = o.w || 2.0, y0 = 0.4, y1 = H - 0.35, c = wp(0, 0, 0);
    openings.push({ x0: c.x - w / 2, x1: c.x + w / 2, y0: y0, y1: y1 });
    place('window', { w: w, h: y1 - y0, cols: 3, rows: 2, view: true, materials: { frame: frameMat, body: frameMat } }, 0, y0, 0, 0);
    windows.push({ x: c.x, w: w });
    pt(o.name, 0, (y0 + y1) / 2, 0.05, w * 0.5);
    return { focus: [0, 1.5, 0.3], r: w * 0.6, lamp: [0, H - 0.7, 1.2] };
  };
  var frameMat = new THREE.MeshStandardMaterial({ color: new THREE.Color('#1c1d20').convertSRGBToLinear(), roughness: 0.5, metalness: 0.4 });

  // a table in front of a screen or board turns its head to the wall, the way meeting rooms are laid out: the people sit
  // along its sides and the view down the table to the wall stays clear. On its own it runs along the wall.
  var headOn = function (o) { return !!o._head; };
  W.table = function (o) { return headOn(o) ? 1.15 + 1.6 : tableLen(o) + 0.5; };
  D.table = function (o) { return headOn(o) ? tableLen(o) + 0.3 : 1.15 + 1.5; };
  var tableLen = function (o) { var n = Math.max(4, Math.min(12, o.seats || 8)); n += n % 2; return n / 2 * 0.8 + 0.5; };
  B.table = function (o) {
    if (headOn(o)) { push(0, 0, 0, PI / 2); var res = tableBody(o); pop(); var f = res.focus, lp = res.lamp; res.focus = [f[2], f[1], -f[0]]; res.lamp = [lp[2], lp[1], -lp[0]]; return res; }
    return tableBody(o);
  };
  var tableBody = function (o) {
    var n = Math.max(4, Math.min(12, o.seats || 8)); n += n % 2;
    var per = n / 2, Lt = tableLen(o), Dt = 1.15, ty = 0.74, top = ty + 0.025;
    var people = Math.max(0, Math.min(n, o.people == null ? 3 : o.people));
    var props = o.props && o.props.length ? o.props : (o.props ? [] : ['laptop', 'pad', 'cup']);
    rug(0, 0, Lt + 2.0, Dt + 2.6, F.rug);
    box('wood', F.top, Lt, 0.05, Dt, 0, ty, 0, 0, 0.014);
    box('metal', F.trim, Lt - 0.4, 0.06, Dt - 0.36, 0, ty - 0.055, 0, 0, 0.004);
    [-1, 1].forEach(function (s) {
      var x = s * (Lt / 2 - 0.5);
      [-1, 1].forEach(function (t) { box('metal', '#16171a', 0.06, ty - 0.06, 0.06, x, (ty - 0.06) / 2, t * (Dt / 2 - 0.16), 0, 0.006); });
      box('metal', '#16171a', 0.06, 0.04, Dt - 0.2, x, 0.02, 0, 0, 0.006);
      box('metal', '#16171a', 0.06, 0.04, Dt - 0.26, x, ty - 0.08, 0, 0, 0.006);
    });
    // cable box and conference speaker down the middle
    box('metal', '#141518', 0.46, 0.006, 0.14, -Lt * 0.18, top + 0.003, 0, 0, 0.002);
    cyl('metal', '#202226', 0.13, 0.032, Lt * 0.12, top + 0.016, 0, 32);
    cyl('glow', F.cove, 0.115, 0.004, Lt * 0.12, top + 0.034, 0, 32);
    cyl('metal', '#2a2d31', 0.1, 0.006, Lt * 0.12, top + 0.037, 0, 32);
    // chairs: the back row faces the camera, the front row faces the wall
    var seats = [];
    for (var i = 0; i < per; i++) {
      var x = -Lt / 2 + 0.25 + 0.8 * (i + 0.5);
      seats.push({ x: x, z: -(Dt / 2 + 0.3), ry: (R() - 0.5) * 0.24, back: true });
      seats.push({ x: x, z: Dt / 2 + 0.36, ry: PI + (R() - 0.5) * 0.3, back: false });
    }
    // who sits: the back row from the middle outward, then the front row
    var order;
    if (headOn(o)) {   // the sides, alternating, from the head (+x, at the wall) toward the foot
      var bk = seats.filter(function (s) { return s.back; }).sort(function (a, b) { return b.x - a.x; }), fr = seats.filter(function (s) { return !s.back; }).sort(function (a, b) { return b.x - a.x; });
      order = []; for (var q = 0; q < bk.length; q++) order.push(bk[q], fr[q]);
      order = order.slice(1).concat(order.slice(0, 1));   // leave the head seat nearest the screen for last
    } else order = seats.filter(function (s) { return s.back; }).sort(function (a, b) { return Math.abs(a.x) - Math.abs(b.x); })
      .concat(seats.filter(function (s) { return !s.back; }).sort(function (a, b) { return Math.abs(a.x) - Math.abs(b.x); }));
    var sitters = [];
    seats.forEach(function (s) { chair(s.x, s.z, s.ry); });
    for (i = 0; i < people; i++) {
      var s = order[i];
      sitters.push({ s: s, g: place('person', { pose: 'sit', seat: 0.53, seed: 3 + i * 5 }, s.x, 0, s.z, s.ry * 180 / PI) });
    }
    // things on the table: a laptop at each person on the back row, a pad and a cup here and there
    var laptop = function (x, z, user) {   // user: the side the user sits on (+1: +z); the screen faces them and leans away
      onto('metal', '#b9bcc1', 0.33, 0.014, 0.23, x, top, z, 0, 0.006);
      box('metal', '#b9bcc1', 0.33, 0.22, 0.01, x, top + 0.115, z - user * 0.12, 0, 0.004, -user * 0.28);
      box('paint', '#0f1418', 0.3, 0.19, 0.002, x, top + 0.115, z - user * 0.114, 0, 0.001, -user * 0.28);
    };
    var pad = function (x, z) { onto('paper', '#f1eee6', 0.21, 0.01, 0.29, x, top, z, 0.12, 0.002); rod('metal', '#2a2d31', [x + 0.14, top + 0.006, z - 0.1], [x + 0.16, top + 0.006, z + 0.06], 0.005, 0.005, 6); };
    var spots = {};
    sitters.forEach(function (p, k) {
      var z = p.s.back ? -Dt / 2 + 0.26 : Dt / 2 - 0.26, f = p.s.back ? -1 : 1;
      if (k % 2 === 0) { laptop(p.s.x, z, f); if (!spots.laptop) spots.laptop = [p.s.x, top + 0.15, z]; }
      else { pad(p.s.x - 0.05, z); if (!spots.pad) spots.pad = [p.s.x, top + 0.02, z]; }
      if (k % 3 === 1) { mug(p.s.x + 0.25, top, z + f * 0.08, '#d8d4cc'); if (!spots.cup) spots.cup = [p.s.x + 0.25, top + 0.06, z]; }
    });
    // named props that nobody's seat brought: put them on the near side, spread along the table
    var free = [-Lt * 0.32, Lt * 0.32, -Lt * 0.05, Lt * 0.4, -Lt * 0.42], fi = 0;
    props.forEach(function (p) {
      if (spots[p] || p === 'phone' || p === 'papers') return;
      var x = free[fi++ % free.length], z = Dt / 2 - 0.3;
      if (p === 'laptop') laptop(x, z, 1); else if (p === 'pad') pad(x, z); else if (p === 'cup') mug(x, top, z, '#d8d4cc');
      spots[p] = [x, top + (p === 'laptop' ? 0.15 : 0.04), z];
    });
    if (props.indexOf('papers') >= 0) {
      var px = Lt * 0.3;
      for (i = 0; i < 6; i++) onto('paper', i % 2 ? '#ece8de' : '#f4f1ea', 0.21, 0.004, 0.297, px + (R() - 0.5) * 0.02, top + i * 0.004, 0.05, 0.1 + (R() - 0.5) * 0.1, 0.001);
      spots.papers = [px, top + 0.03, 0.05];
    }
    spots.phone = [Lt * 0.12, top + 0.04, 0];
    props.forEach(function (p) { if (spots[p]) pt(o.name + '.' + p, spots[p][0], spots[p][1], spots[p][2], 0.22); });
    if (sitters.length) pto(o.name + '.people', sitters[0].g, [0, 1.15, 0], 0.4);
    pt(o.name, 0, top + 0.1, 0, Lt * 0.5);
    // the pendant over the table
    var pl = Math.min(Lt * 0.75, 3.2);
    place('lamp', { variant: 'pendant', height: H, drop: H - 2.85, length: pl, power: 1.3, color: '#ffd9a8' }, 0, 0, 0, 0);
    return { focus: [0, 0.95, 0], r: Lt * 0.55, lamp: [0, 2.05, 0.1] };
  };

  W.desk = function () { return 2.2; };
  D.desk = function () { return 1.7; };
  B.desk = function (o) {
    var z = 0.45, ty = 0.745;
    box('wood', F.top, 1.8, 0.04, 0.75, 0, ty, z, 0, 0.01);
    [-0.86, 0.86].forEach(function (x) { box('metal', '#16171a', 0.05, ty - 0.02, 0.6, x, (ty - 0.02) / 2, z, 0, 0.006); });
    var top = ty + 0.02;
    var scr = place('screen', { w: 0.62, content: 'chart', color: L.accent2, color2: L.accent }, -0.15, top, z - 0.12, 0);
    onto('metal', '#b9bcc1', 0.32, 0.014, 0.22, 0.55, top, z + 0.08, 0.2, 0.005);
    box('metal', '#b9bcc1', 0.32, 0.2, 0.01, 0.58, top + 0.1, z - 0.04, 0.2, 0.004, -0.25);
    box('paint', '#1d1f22', 0.42, 0.016, 0.13, -0.15, top + 0.008, z + 0.2, 0, 0.005);
    place('lamp', { variant: 'desk', scale: 1.2, power: 0.35 }, -0.7, top, z - 0.15, 0);
    mug(0.2, top, z + 0.22, '#d8d4cc');
    chair(-0.1, z + 0.75, PI + 0.1);
    var per = o.person === false ? null : place('person', { pose: 'sit', seat: 0.53, seed: 12 }, -0.1, 0, z + 0.75, 180 + 6);
    pt(o.name + '.screen', -0.15, top + 0.35, z - 0.1, 0.35);
    pt(o.name + '.laptop', 0.56, top + 0.12, z + 0.02, 0.25);
    pt(o.name + '.lamp', -0.7, top + 0.35, z - 0.1, 0.25);
    if (per) pto(o.name + '.person', per, [0, 1.15, 0], 0.4); else pt(o.name + '.person', -0.1, 0.9, z + 0.75, 0.4);
    pt(o.name, 0, top + 0.2, z, 0.9);
    return { focus: [0, 0.95, z + 0.2], r: 1.2, lamp: [0, 2.0, z + 0.7] };
  };

  W.lounge = function () { return 3.2; };
  D.lounge = function () { return 2.4; };
  B.lounge = function (o) {
    rug(0, 1.25, 3.0, 2.2, F.rug);
    var sz = 0.55;
    box('fabric', '#4a4f56', 2.2, 0.3, 0.86, 0, 0.32, sz, 0, 0.06);
    box('fabric', '#4a4f56', 2.2, 0.5, 0.2, 0, 0.6, sz - 0.33, 0, 0.06, -0.08);
    [-1, 1].forEach(function (s) { box('fabric', '#4a4f56', 0.18, 0.5, 0.86, s * 1.0, 0.45, sz, 0, 0.06); });
    box('fabric', '#555b62', 0.95, 0.12, 0.66, -0.48, 0.52, sz + 0.05, 0, 0.05); box('fabric', '#555b62', 0.95, 0.12, 0.66, 0.48, 0.52, sz + 0.05, 0, 0.05);
    box('fabric', '#c9a56a', 0.38, 0.36, 0.1, 0.7, 0.74, sz - 0.18, 0.3, 0.04, -0.3);
    [-0.95, 0.95].forEach(function (x) { [-0.35, 0.35].forEach(function (dz) { cyl('metal', '#16171a', 0.02, 0.1, x, 0.06, sz + dz, 8); }); });
    box('wood', F.top, 1.1, 0.04, 0.6, 0, 0.4, 1.6, 0, 0.012);
    [-0.48, 0.48].forEach(function (x) { box('metal', '#16171a', 0.03, 0.38, 0.5, x, 0.19, 1.6, 0, 0.004); });
    onto('paper', '#2f4a5e', 0.22, 0.03, 0.3, -0.2, 0.42, 1.6, 0.3, 0.004); mug(0.25, 0.42, 1.62, '#d8d4cc');
    place('lamp', { variant: 'floor', height: 1.7, power: 1.0 }, 1.35, 0, 0.4, 0);
    pt(o.name + '.sofa', 0, 0.7, sz, 0.8);
    pt(o.name + '.lamp', 1.35, 1.5, 0.4, 0.3);
    pt(o.name, 0, 0.6, 1.0, 1.4);
    return { focus: [0, 0.7, 1.0], r: 1.6, lamp: [1.35, 1.5, 0.6] };
  };

  W.plant = function () { return 0.9; };
  D.plant = function () { return 0.6; };
  B.plant = function (o) { plant(0, 0.4, 2.0); pt(o.name, 0, 1.2, 0.4, 0.6); return { focus: [0, 1.1, 0.4], r: 0.9, lamp: [0, H - 0.7, 1.2] }; };

  W.person = function () { return 0.9; };
  D.person = function () { return 0.6; };
  B.person = function (o, ctx) {
    var yaw = -18, tgt = ctx && ctx.wallX != null ? aim(0, 0, yaw, ctx.wallX, 1.5, ctx.wallZ) : null;
    var g = place('person', { pose: o.pose === 'point' && tgt ? 'point' : 'stand', seed: 17 + (o.name || '').length, target: tgt || undefined }, 0, 0, 0, yaw);
    pto(o.name, g, [0, 1.45, 0], 0.45);
    return { focus: [0, 1.1, 0], r: 0.9, lamp: [0, 2.2, 0.6] };
  };

  // ---------- outdoor items (garden, park, street): the back edge (fence, hedge, facade) is the plane z = 0 ----------
  var leafC = function () { return pick(F.leaf || ['#4f6b3a', '#5d7a42', '#466236']); };
  // a loose clump of leaves: n flat-shaded blobs around (x, y, z) within r
  var clump = function (x, y, z, r, n, colors) {
    for (var i = 0; i < n; i++) {
      var a = R() * 6.283, d = Math.sqrt(R()) * r, s = rr(0.45, 0.8) * r;
      put('leaf', sphG(1, 12, 9), colors ? pick(colors) : leafC(), x + Math.cos(a) * d, y + rr(-0.3, 0.3) * r, z + Math.sin(a) * d, 0, R() * 3, 0, s, s * rr(0.7, 1), s);
    }
  };
  // a low-poly tree, merged: trunk and a crown of clumps; h is the height
  var tree = function (x, z, h) {
    // no tall tree between the path and words in the sky; the ones behind the words stay, the words are drawn over them
    if (h > 3 && skyX.some(function (q) { return Math.abs(x - q[0]) < q[1] + h * 0.25 && z > q[2] - 1.5; })) return;
    rod('wood', '#5a4232', [x, 0, z], [x + rr(-0.1, 0.1), h * 0.5, z + rr(-0.1, 0.1)], 0.07 * h / 5, 0.13 * h / 5, 7);
    clump(x, h * 0.66, z, h * 0.24, 9);
    clump(x, h * 0.84, z, h * 0.16, 5);
  };

  W.sign = function (o) { var st = o.style || 'notice'; return st === 'aframe' ? 1.8 : (o.w || (st === 'post' ? 1.2 : 1.8)) + 0.6; };
  D.sign = function (o) { return (o.style || 'notice') === 'aframe' ? 1.1 : 0.5; };
  B.sign = function (o) {
    var st = o.style || 'notice', carrier = !!USED[o.name];
    if (st === 'aframe') {
      // an A-frame chalkboard on the ground, leaning back, a little out from the edge
      var aw = 1.3, ah = 0.95, z0 = 0.75, lean = 0.15;
      box('wood', F.wood, aw + 0.08, ah + 0.08, 0.035, 0, ah / 2 + 0.04, z0, 0, 0.006, -lean);
      box('wood', F.wood, aw + 0.08, ah + 0.08, 0.035, 0, ah / 2 + 0.04, z0 - 0.42, 0, 0.006, lean);
      box('paint', '#1f2622', aw, ah, 0.01, 0, ah / 2 + 0.04 + 0.0, z0 + 0.02, 0, 0.002, -lean);
      var an = anchorAt(0, ah / 2 + 0.04, z0 + 0.03); an.rotation.x = -lean;
      if (carrier && api.surface) api.surface(o.name, an, { w: aw - 0.08, h: ah - 0.08, kind: 'board', tone: 'dark' });
      else { box('paper', '#e8e4d8', 0.4, 0.012, 0.004, 0, 0.82, z0 + 0.03, 0, 0.001, -lean); box('paper', '#c9c2a8', 0.5, 0.01, 0.004, 0, 0.64, z0 + 0.065, 0, 0.001, -lean); }
      pt(o.name, 0, 0.55, z0 + 0.05, 0.7);
      return { focus: [0, 0.6, z0], r: 1.0, lamp: [0, 2.6, z0 + 1.0] };
    }
    if (st === 'post') {
      var pw = o.w || 1.2, ph = pw * 0.55;
      place('sign', { variant: 'post', w: pw, h: ph, base: 1.0, text: '', bg: '#2f4a3a', surface: carrier ? o.name : undefined }, 0, 0, 0.3, 0);
      pt(o.name, 0, 1.0 + ph / 2, 0.35, pw * 0.5);
      return { focus: [0, 1.2, 0.35], r: pw * 0.7, lamp: [0, 2.8, 1.2] };
    }
    // a roofed notice board on two posts: a pale face (pinned notices when it carries no page)
    var w = o.w || 1.8, h = Math.max(0.9, Math.min(1.25, w * 0.62)), cy = 1.5, z = 0.3;
    [-1, 1].forEach(function (sx) { box('wood', F.wood, 0.1, cy + h / 2 + 0.3, 0.1, sx * (w / 2 + 0.07), (cy + h / 2 + 0.3) / 2, z - 0.02, 0, 0.01); });
    box('wood', F.wood, w + 0.08, h + 0.08, 0.06, 0, cy, z, 0, 0.008);
    box('paper', '#ece6d6', w, h, 0.012, 0, cy, z + 0.032, 0, 0.003);
    // the roof: two boards meeting over the top, and a lit strip under its edge at night
    var ry = cy + h / 2 + 0.32;
    box('paint', '#3a3d3a', w + 0.5, 0.03, 0.42, 0, ry, z + 0.05, 0, 0.004, 0.32);
    box('paint', '#3a3d3a', w + 0.5, 0.03, 0.3, 0, ry - 0.02, z - 0.2, 0, 0.004, -0.5);
    if (MOOD !== 'day') box('glow', '#ffe2b8', w - 0.1, 0.012, 0.02, 0, ry - 0.1, z + 0.2, 0, 0.002);
    if (carrier && api.surface) api.surface(o.name, anchorAt(0, cy, z + 0.048), { w: w - 0.12, h: h - 0.12, kind: 'board', tone: 'light' });
    else {
      var pins = ['#c0453b', '#1f4fa0', '#2a7a4a', '#c9a24a'];
      for (var i = 0; i < 5; i++) {
        var nw = rr(0.24, 0.4), nh = rr(0.3, 0.42), nx = -w / 2 + 0.25 + i * (w - 0.5) / 4, ny = cy + rr(-0.2, 0.2);
        box('paper', i % 2 ? '#f6f3ea' : '#f1ead2', nw, nh, 0.004, nx, ny, z + 0.04 + i * 0.001, 0, 0.001, 0, rr(-0.06, 0.06));
        sph('ceramic', pins[i % 4], 0.012, nx, ny + nh / 2 - 0.04, z + 0.05);
      }
    }
    pt(o.name, 0, cy, z + 0.06, w * 0.5);
    return { focus: [0, cy - 0.1, z + 0.3], r: w * 0.6, lamp: [0, ry - 0.2, z + 1.2] };
  };

  var CROPS = ['leafy', 'herbs', 'flowers', 'tomatoes', 'beans', 'soil'];
  var BEDW = 1.7, BEDD = 0.9;
  var bedLayout = function (n) { var cols = n <= 3 ? n : Math.ceil(n / 2); return { cols: cols, rows: Math.ceil(n / cols) }; };
  W.beds = function (o) { var L2 = bedLayout(LIST(o, 'beds', ['a', 'b', 'c']).length); return L2.cols * (BEDW + 0.55) + 0.5 + (o.people ? 0.6 : 0); };
  D.beds = function (o) { var L2 = bedLayout(LIST(o, 'beds', ['a', 'b', 'c']).length); return L2.rows * (BEDD + 0.7) + 0.2; };
  var crop = function (kind, x, y, z) {
    var i, j;
    if (kind === 'leafy') for (i = 0; i < 2; i++) for (j = 0; j < 5; j++) put('leaf', sphG(1, 12, 9), pick(['#7fa44e', '#6a9444', '#8ab45a']), x - 0.6 + j * 0.3, y + 0.06, z - 0.18 + i * 0.36, 0, R() * 3, 0, 0.13, 0.08, 0.13);
    else if (kind === 'herbs') for (i = 0; i < 7; i++) clump(x - 0.65 + i * 0.22, y + 0.12, z + rr(-0.15, 0.15), 0.13, 4, ['#6f8a5a', '#7d9468', '#5e7a50', '#8a9a7a']);
    else if (kind === 'flowers') for (i = 0; i < 26; i++) { var fx = x + rr(-0.75, 0.75), fz = z + rr(-0.32, 0.32), fh = rr(0.2, 0.45);
      rod('leaf', '#5a7a40', [fx, y, fz], [fx, y + fh, fz], 0.006, 0.008, 4); put('leaf', sphG(1, 6, 4), pick(['#e0c46a', '#d8a0a0', '#b8a8d8', '#efe9da', '#e2a65e']), fx, y + fh, fz, 0, 0, 0, 0.04, 0.03, 0.04); }
    else if (kind === 'tomatoes') for (i = 0; i < 4; i++) { var tx = x - 0.6 + i * 0.4; rod('wood', '#8a6a48', [tx, y, z], [tx, y + 1.25, z], 0.01, 0.012, 5);
      clump(tx, y + 0.45, z, 0.2, 5, ['#4f7a3a', '#5a8442']); clump(tx, y + 0.85, z, 0.16, 4, ['#4f7a3a', '#5a8442']);
      for (j = 0; j < 3; j++) sph('ceramic', j ? '#c0453b' : '#d8a040', 0.035, tx + rr(-0.12, 0.12), y + rr(0.35, 0.9), z + rr(0.08, 0.16)); }
    else if (kind === 'beans') [-0.45, 0.45].forEach(function (bx) {
      for (var k2 = 0; k2 < 4; k2++) { var a = k2 / 4 * 6.283 + 0.4; rod('wood', '#8a6a48', [x + bx + Math.cos(a) * 0.3, y, z + Math.sin(a) * 0.22], [x + bx, y + 1.5, z], 0.009, 0.011, 5); }
      for (var q = 0; q < 6; q++) clump(x + bx + rr(-0.15, 0.15), y + 0.3 + q * 0.2, z + rr(-0.12, 0.12), 0.1, 3, ['#5d8a44', '#6a9a4c']); });
    else for (i = 0; i < 12; i++) put('leaf', sphG(1, 6, 4), '#7fa44e', x + rr(-0.7, 0.7), y + 0.03, z + rr(-0.3, 0.3), 0, 0, 0, 0.04, 0.03, 0.04);
  };
  B.beds = function (o) {
    var names = LIST(o, 'beds', ['a', 'b', 'c']), crops = o.crops || [], L2 = bedLayout(names.length);
    var people = Math.max(0, Math.min(2, o.people || 0)), x0 = -((L2.cols - 1) * (BEDW + 0.55)) / 2 - (people ? 0.3 : 0), bh = 0.36, wood = F.wood;
    names.forEach(function (nm, i) {
      var c = i % L2.cols, r = Math.floor(i / L2.cols), bx = x0 + c * (BEDW + 0.55), bz = (r - (L2.rows - 1) / 2) * (BEDD + 0.7);
      box('wood', wood, BEDW, bh, 0.05, bx, bh / 2, bz - BEDD / 2, 0, 0.006); box('wood', wood, BEDW, bh, 0.05, bx, bh / 2, bz + BEDD / 2, 0, 0.006);
      box('wood', wood, 0.05, bh, BEDD, bx - BEDW / 2, bh / 2, bz, 0, 0.006); box('wood', wood, 0.05, bh, BEDD, bx + BEDW / 2, bh / 2, bz, 0, 0.006);
      box('soil', '#8a7058', BEDW - 0.06, 0.02, BEDD - 0.06, bx, bh - 0.05, bz, 0, 0.002);
      crop(crops[i] && CROPS.indexOf(crops[i]) >= 0 ? crops[i] : CROPS[i % 5], bx, bh - 0.04, bz);
      pt(o.name + '.' + nm, bx, 0.75, bz, 0.55);
    });
    var who = [];
    for (var p = 0; p < people; p++) who.push(place('person', { pose: 'stand', seed: 23 + p * 7 }, x0 + L2.cols * (BEDW + 0.55) - 0.2 + p * 0.1, 0, (p ? 0.6 : -0.3), -60 - p * 30));
    if (who.length) pto(o.name + '.people', who[0], [0, 1.45, 0], 0.45);
    pt(o.name, 0, 0.6, 0, Math.max(L2.cols * BEDW, 1.6) * 0.5);
    return { focus: [0, 0.6, 0], r: Math.max(L2.cols * (BEDW + 0.55), L2.rows * (BEDD + 0.7)) * 0.55, lamp: [0, 2.6, 0.6] };
  };

  W.shed = function () { return 2.8; };
  D.shed = function () { return 2.1; };
  B.shed = function (o) {
    var w = 2.2, d = 1.6, h = 2.05, z = 0.15 + d / 2, col = '#6f7f6a';
    box('slat', col, w, h, d, 0, h / 2 + 0.08, z, 0, 0.01);
    box('wood', '#4a4038', w + 0.1, 0.08, d + 0.1, 0, 0.04, z, 0, 0.006);
    // gable roof running along the edge
    box('paint', '#3a3d40', w + 0.3, 0.05, d * 0.62, 0, h + 0.3, z + d * 0.26, 0, 0.006, 0.55);
    box('paint', '#3a3d40', w + 0.3, 0.05, d * 0.62, 0, h + 0.3, z - d * 0.26, 0, 0.006, -0.55);
    box('slat', col, w, 0.5, d * 0.8, 0, h + 0.15, z, 0, 0.004);
    var fz = z + d / 2;
    box('slat', '#55644f', 0.82, 1.8, 0.04, -0.45, 0.98, fz + 0.02, 0, 0.004);
    sph('metal', '#c9c2a8', 0.025, -0.13, 1.0, fz + 0.05);
    box('wood', '#3a3530', 0.62, 0.52, 0.04, 0.55, 1.45, fz + 0.02, 0, 0.004);
    box('paint', MOOD === 'night' ? '#3a3020' : '#a8b8c0', 0.52, 0.42, 0.01, 0.55, 1.45, fz + 0.045, 0, 0.002);
    box('wood', '#3a3530', 0.52, 0.03, 0.02, 0.55, 1.45, fz + 0.055, 0, 0.002);
    pt(o.name + '.door', -0.45, 1.1, fz + 0.06, 0.5);
    pt(o.name, 0, 1.3, fz, 1.1);
    return { focus: [0, 1.2, z + 0.5], r: 1.5, lamp: [0, 2.8, fz + 1.0] };
  };

  W.tap = function () { return 1.7; };
  D.tap = function () { return 0.9; };
  B.tap = function (o) {
    cyl('paint', '#3c4a3a', 0.32, 0.9, -0.35, 0.45, 0.45, 20);
    [0.15, 0.75].forEach(function (y) { cyl('metal', '#2a2d31', 0.325, 0.03, -0.35, y, 0.45, 20); });
    cyl('paint', '#2e3a2e', 0.31, 0.02, -0.35, 0.91, 0.45, 20);
    rod('metal', '#6a6e72', [0.3, 0, 0.3], [0.3, 0.95, 0.3], 0.025, 0.025, 8);
    rod('metal', '#9aa0a6', [0.3, 0.9, 0.3], [0.3, 0.9, 0.42], 0.02, 0.02, 8);
    cyl('metal', '#c0453b', 0.035, 0.02, 0.3, 0.98, 0.3, 10);
    cyl('paint', '#2a6a4a', 0.16, 0.08, 0.3, 0.55, 0.22, 20, PI / 2);
    // a watering can at the foot of the barrel
    cyl('metal', '#7f9a8a', 0.11, 0.22, 0.05, 0.11, 0.75, 14);
    rod('metal', '#7f9a8a', [0.13, 0.12, 0.75], [0.36, 0.3, 0.75], 0.015, 0.02, 6);
    rod('metal', '#7f9a8a', [-0.06, 0.24, 0.75], [0.08, 0.24, 0.75], 0.008, 0.008, 6);
    pt(o.name + '.barrel', -0.35, 0.7, 0.75, 0.4);
    pt(o.name + '.can', 0.05, 0.25, 0.85, 0.25);
    pt(o.name, 0, 0.7, 0.45, 0.7);
    return { focus: [0, 0.6, 0.45], r: 0.9, lamp: [0, 2.6, 1.2] };
  };

  W.compost = function () { return 2.8; };
  D.compost = function () { return 1.1; };
  B.compost = function (o) {
    for (var b = 0; b < 3; b++) {
      var bx = -0.85 + b * 0.85, z = 0.5;
      for (var i = 0; i < 6; i++) {
        var y = 0.06 + i * 0.15;
        box('wood', F.wood, 0.8, 0.1, 0.03, bx, y, z + 0.4, 0, 0.004);
        box('wood', F.wood, 0.8, 0.1, 0.03, bx, y, z - 0.4, 0, 0.004);
        box('wood', F.wood, 0.03, 0.1, 0.8, bx - 0.4, y, z, 0, 0.004);
      }
      box('soil', b === 2 ? '#5a4a3a' : '#6a5a40', 0.74, 0.04, 0.74, bx, 0.35 + b * 0.18, z, 0, 0.004);
    }
    box('wood', F.wood, 0.03, 0.9, 0.8, 0.85 + 0.4, 0.45, 0.5, 0, 0.004);
    pt(o.name, 0, 0.6, 0.5, 1.2);
    return { focus: [0, 0.5, 0.5], r: 1.3, lamp: [0, 2.6, 1.3] };
  };

  W.tools = function () { return 1.3; };
  D.tools = function () { return 0.4; };
  B.tools = function (o) {
    box('wood', F.wood, 1.0, 0.08, 0.04, 0, 1.55, 0.05, 0, 0.004);
    [[-0.35, 'spade'], [-0.05, 'fork'], [0.3, 'rake']].forEach(function (t, i) {
      var x = t[0], tilt = 0.06 * (i - 1);
      rod('wood', '#b08a5a', [x, 0.25, 0.2], [x + tilt, 1.6, 0.07], 0.016, 0.016, 6);
      if (t[1] === 'spade') box('metal', '#8a9096', 0.2, 0.28, 0.01, x - 0.01, 0.14, 0.22, 0, 0.01, -0.08);
      else if (t[1] === 'fork') for (var k2 = 0; k2 < 4; k2++) box('metal', '#8a9096', 0.012, 0.26, 0.012, x - 0.06 + k2 * 0.04, 0.13, 0.22, 0, 0.003);
      else { box('metal', '#8a9096', 0.36, 0.02, 0.03, x, 0.28, 0.2, 0, 0.004); for (var r2 = 0; r2 < 9; r2++) box('metal', '#8a9096', 0.008, 0.07, 0.008, x - 0.16 + r2 * 0.04, 0.24, 0.21, 0, 0.002); }
    });
    pt(o.name, 0, 1.0, 0.15, 0.6);
    return { focus: [0, 0.9, 0.2], r: 0.8, lamp: [0, 2.6, 1.0] };
  };

  W.tree = function () { return 2.6; };
  D.tree = function () { return 1.6; };
  B.tree = function (o) {
    var h = 5.2;
    if (o.kind === 'cone') place('tree', { kind: 'cone', height: h, leaf: F.leaf[2], leaf2: F.leaf[0] }, 0, 0, 0.9, R() * 360);
    else tree(0, 0.9, o.kind === 'round' ? h * 0.85 : h);
    pt(o.name, 0, h * 0.55, 0.9, 1.6);
    return { focus: [0, 2.2, 0.9], r: 2.2, lamp: [0, 3.0, 2.0] };
  };

  W.bench = function () { return 2.2; };
  D.bench = function () { return 1.1; };
  B.bench = function (o) {
    place('bench', { length: 1.6 }, 0, 0, 0, 0);
    var n = Math.max(0, Math.min(2, o.people == null ? 1 : o.people)), who = [];
    for (var i = 0; i < n; i++) who.push(place('person', { pose: 'sit', seat: 0.47, seed: 31 + i * 9 }, n === 1 ? -0.3 : -0.42 + i * 0.84, 0, -0.04, (i ? -8 : 10)));
    if (who.length) pto(o.name + '.people', who[0], [0, 1.15, 0], 0.4);
    pt(o.name, 0, 0.7, 0, 0.9);
    return { focus: [0, 0.8, 0], r: 1.0, lamp: [0, 2.6, 0.8] };
  };

  W.picnic = function () { return 2.7; };
  D.picnic = function () { return 2.2; };
  B.picnic = function (o) {
    var Lt = 1.9, ty = 0.74, top = ty + 0.02, wood = F.top;
    for (var i = 0; i < 5; i++) box('wood', wood, Lt, 0.04, 0.15, 0, ty, -0.32 + i * 0.16, 0, 0.006);
    [-1, 1].forEach(function (s) {
      var x = s * (Lt / 2 - 0.25);
      [-1, 1].forEach(function (t) { rod('wood', wood, [x, ty - 0.02, 0], [x, 0, t * 0.62], 0.035, 0.035, 6); });
      box('wood', wood, 0.06, 0.06, 1.55, x, 0.42, 0, 0, 0.006);
      [-1, 1].forEach(function (t) { box('wood', wood, Lt, 0.04, 0.26, 0, 0.45, t * 0.66, 0, 0.006); });
    });
    var props = o.props && o.props.length ? o.props : (o.props ? [] : ['cup', 'papers']);
    var n = Math.max(0, Math.min(4, o.people == null ? 2 : o.people)), who = [];
    var seats = [[-0.45, -0.66, 0], [0.45, -0.66, 0], [-0.45, 0.66, 180], [0.45, 0.66, 180]];
    for (i = 0; i < n; i++) who.push(place('person', { pose: 'sit', seat: 0.47, seed: 41 + i * 5 }, seats[i][0], 0, seats[i][1], seats[i][2] + rr(-8, 8)));
    var spots = { cup: [-0.55, 0.06, 0.05], papers: [0.15, 0.02, -0.05], pad: [0.55, 0.02, 0.1], basket: [-0.1, 0.12, 0.12] };
    props.forEach(function (p) {
      var s2 = spots[p]; if (!s2) return;
      if (p === 'cup') { mug(s2[0], top, s2[2], '#d8d4cc'); mug(s2[0] + 0.9, top, s2[2] - 0.15, '#c9a24a'); }
      else if (p === 'papers') for (var k2 = 0; k2 < 5; k2++) onto('paper', k2 % 2 ? '#ece8de' : '#f4f1ea', 0.21, 0.004, 0.297, s2[0] + rr(-0.01, 0.01), top + k2 * 0.004, s2[2], 0.15 + rr(-0.05, 0.05), 0.001);
      else if (p === 'pad') { onto('paper', '#f1eee6', 0.21, 0.01, 0.29, s2[0], top, s2[2], -0.2, 0.002); rod('metal', '#2a2d31', [s2[0] + 0.14, top + 0.01, s2[2] - 0.1], [s2[0] + 0.16, top + 0.01, s2[2] + 0.06], 0.005, 0.005, 6); }
      else if (p === 'basket') { box('wood', '#b08a5a', 0.4, 0.2, 0.28, s2[0], top + 0.1, s2[2], 0.1, 0.03); rod('wood', '#b08a5a', [s2[0] - 0.16, top + 0.2, s2[2]], [s2[0] + 0.16, top + 0.2, s2[2]], 0.012, 0.012, 6); }
      pt(o.name + '.' + p, s2[0], top + s2[1], s2[2], 0.22);
    });
    if (who.length) pto(o.name + '.people', who[0], [0, 1.15, 0], 0.4);
    pt(o.name, 0, top + 0.1, 0, 1.0);
    return { focus: [0, 0.85, 0], r: 1.3, lamp: [0, 2.4, 0.2] };
  };

  W.lamp = function () { return 1.0; };
  D.lamp = function () { return 0.5; };
  B.lamp = function (o) {
    place('lamp', { variant: 'street', on: MOOD !== 'day', power: 3 }, 0, 0, 0.35, -90);
    pt(o.name, 0, 4.5, 0.35, 0.6);
    return { focus: [0, 2.5, 0.35], r: 1.6, lamp: [0, 5.6, 1.6] };
  };

  W.flowers = function () { return 2.8; };
  D.flowers = function () { return 1.0; };
  B.flowers = function (o) {
    box('soil', '#6a5240', 2.5, 0.05, 0.85, 0, 0.025, 0, 0, 0.02);
    for (var i = 0; i < 4; i++) crop('flowers', -0.9 + i * 0.6, 0.04, rr(-0.1, 0.1));
    clump(-1.1, 0.25, -0.2, 0.25, 5); clump(1.1, 0.22, 0.15, 0.22, 4);
    pt(o.name, 0, 0.4, 0, 1.1);
    return { focus: [0, 0.4, 0], r: 1.3, lamp: [0, 2.4, 0.8] };
  };

  // ---------- words on the floor and in the sky ----------
  // floor: a page printed on the floor or the ground in front of the station, read standing at its foot, looking down
  // (anchor.js shoots a face that lies flat that way). On a lawn the words are painted straight on the grass over a soft dark
  // patch (opts.shade); on a floor or paving they sit on a dark inlay edged with a thin line of light, so they read on any floor
  // and in any light.
  W.floor = function (o) { return (o.w || 3.2) + 0.3; };
  D.floor = function (o) { return (o.d || (o.w || 3.2) * 0.6); };
  B.floor = function (o, at) {
    var w = o.w || 3.2, d = D.floor(o), carrier = !!USED[o.name], lawn = OUT && F.groundTex === 'grass';
    // the tallest thing of human size standing behind the words (an analyser, a centrifuge, a fridge; not a plant, not what
    // hangs on the wall, not a rack or a dock door, which are the building), up to 1.6 m: the shot keeps its top in the picture,
    // so the page shows what it is about (anchor.js shot.keep)
    var xa = wp(-w / 2, 0, 0).x, xb = wp(w / 2, 0, 0).x, keep = null, top = 0.3;
    ((at && at.behind) || []).forEach(function (it) {
      var b = it._box; if (!b || b.isEmpty() || it.type === 'plant' || b.min.y > 0.1 || b.max.y > 2.1 || b.max.y <= top || b.max.x < Math.min(xa, xb) - 0.2 || b.min.x > Math.max(xa, xb) + 0.2) return;
      top = b.max.y; keep = [Math.min(Math.max((b.min.x + b.max.x) / 2, Math.min(xa, xb)), Math.max(xa, xb)), Math.min(b.max.y, 1.6), b.min.z];
    });
    if (!lawn) {
      box('paint', OUT ? '#2c2f33' : '#141619', w, 0.008, d, 0, 0.004, 0, 0, 0.002);
      var lc = OUT ? '#e8e2d2' : F.cove, t = 0.014;
      [[0, -d / 2 + t / 2, w, t], [0, d / 2 - t / 2, w, t]].forEach(function (e) { box(OUT ? 'paint' : 'glow', lc, e[2], 0.004, e[3], e[0], 0.009, e[1], 0, 0.001); });
      [-1, 1].forEach(function (sx) { box(OUT ? 'paint' : 'glow', lc, t, 0.004, d, sx * (w / 2 - t / 2), 0.009, 0, 0, 0.001); });
    }
    if (carrier && api.surface) {
      var an = anchorAt(0, 0.014, 0); an.rotation.order = 'YXZ'; an.rotation.set(-PI / 2, FY, 0);
      api.surface(o.name, an, { w: w - 0.2, h: d - 0.2, kind: 'floor', tone: 'dark', shade: lawn, shot: { fill: 0.45, max: 0.68, keep: keep } });   // the whole inlay stays in the picture
    } else if (!lawn) box('glow', F.cove || '#8FB4E8', w * 0.5, 0.004, 0.02, 0, 0.01, 0, 0, 0.001);
    pt(o.name, 0, 0.02, 0, Math.max(w, d) * 0.5);
    return { focus: [0, 0.1, 0], r: Math.max(w, d) * 0.6, lamp: [0, 2.6, 0.6] };
  };
  // sky: a page written across the sky above the station, over the treetops and facing down toward the path; outdoors only.
  // It takes no room along the edge: it is built after the stations, above the station it belongs to.
  // The words stand behind the edge, high enough to clear the hedge and low enough to read from the path looking up about 25
  // degrees; no tall tree grows behind a station with words in its sky (see buildSite).
  var SKYAT = { garden: [8, 5], park: [8.4, 5.5] };   // height of the centre, distance behind the edge
  var skyX = [];
  W.sky = function () { return 0; };
  D.sky = function () { return 0; };
  B.sky = function (o) {
    var w = o.w || 10, h = w * 0.42, at = SKYAT[SPEC.room] || SKYAT.garden, tilt = 38 * PI / 180;
    skyX.push([wp(0, 0, 0).x, w / 2 + 2.5, ZB - at[1]]);
    if (USED[o.name] && api.surface) {
      var an = anchorAt(0, at[0], ZB - at[1]); an.rotation.order = 'YXZ'; an.rotation.set(tilt, FY, 0);
      api.surface(o.name, an, { w: w, h: h, kind: 'sky', tone: MOOD === 'day' ? 'light' : 'dark', shot: { eye: 1.7, fill: 0.55, yaw: 0, fx: 0.5, below: 0.25 } });
    }
    pt(o.name, 0, at[0], ZB - at[1], w * 0.5);
    return { focus: [0, at[0], ZB - at[1]], r: w * 0.6, lamp: [0, 2.6, 0.6] };
  };

  // ---------- what packs build with ----------
  var openings = [], SLOT = {};
  var ctx = { THREE: THREE, api: api, S: S, kit: kit, L: L, F: F, H: H, ZB: ZB, ZF: ZF, MOOD: MOOD, USED: USED, PI: PI, R: R, rr: rr, pick: pick,
    W: W, D: D, B: B, SLOT: SLOT, LIST: LIST, box: box, onto: onto, cyl: cyl, sph: sph, rod: rod, put: put, cylG: cylG, sphG: sphG,
    place: place, pt: pt, pto: pto, anchorAt: anchorAt, aim: aim, wp: wp, push: push, pop: pop, reset: reset, presenterAt: presenterAt,
    plant: plant, slats: slats, openings: openings, windows: windows };
  PACKS.forEach(function (p) { if (p.items) p.items(ctx); });

  // ---------- layout: one station per zone, along the back wall ----------
  var slotOf = function (it) { return it.type === 'board' && it.stand ? 'side' : (typeof SLOT[it.type] === 'function' ? SLOT[it.type](it) : SLOT[it.type]) || { table: 'front', person: 'front', desk: 'side', lounge: 'side', plant: 'side', shelf: 'side', book: 'side',
    beds: 'front', bench: 'front', picnic: 'front', flowers: 'front', floor: 'front', sky: 'sky', shed: 'side', tap: 'side', compost: 'side', tools: 'side', tree: 'side', lamp: 'side' }[it.type] || 'wall'; };
  var GAP = 1.4;
  var stations = [];
  for (var k = 0; k < NZ; k++) {
    var st = (SPEC.stations || [])[k] || {}, items = (st.items || st).filter ? (st.items || st) : [];
    items = items.filter(function (it) { return it && B[it.type]; }).map(function (it, j) { return Object.assign({ name: 'z' + k + '.' + it.type + j }, it); });
    var hasWall = items.some(function (it) { return slotOf(it) === 'wall'; });
    items.forEach(function (it) { if (it.type === 'table') it._head = hasWall; });
    if (!items.length) items = [{ type: 'poster', name: 'z' + k + '.poster' }];
    var air = items.filter(function (it) { return slotOf(it) === 'sky'; }), grounded = items.filter(function (it) { return slotOf(it) !== 'sky'; });
    if (!grounded.length) grounded = [{ type: 'plant', name: 'z' + k + '.plant' }];
    var along = grounded.filter(function (it) { return slotOf(it) !== 'front'; }), front = grounded.filter(function (it) { return slotOf(it) === 'front'; });
    var paged = function (it) { return USED[it.name] || USED[it.name + '.L'] || USED[it.name + '.R']; };
    var byWall = function (it) { it._out = D[it.type](it) / 2 + 0.15; return it; };   // a front thing standing by the wall, drawn round its middle
    // words on the floor are read standing at their foot, looking at what stands behind them: the station's other front
    // things (seats, a bed, a bench) move back to the wall behind the words, where the floor shot keeps them in the picture
    if (front.some(function (it) { return it.type === 'floor' && USED[it.name]; })) {
      along = along.concat(front.filter(function (it) { return it.type !== 'floor' && !headOn(it); }).map(byWall));
      front = front.filter(function (it) { return it.type === 'floor' || headOn(it); });
    }
    var wa, wf, da, df, xa, fx0, cspan;
    var measure = function () {
      wa = along.reduce(function (s, it) { return s + W[it.type](it); }, 0) + 0.3 * Math.max(0, along.length - 1);
      wf = front.reduce(function (s, it) { return s + W[it.type](it); }, 0) + 0.4 * Math.max(0, front.length - 1);
      da = along.reduce(function (m, it) { return Math.max(m, D[it.type](it) + (it._out ? 0.15 : 0)); }, 0);
      df = front.reduce(function (m, it) { return Math.max(m, D[it.type](it)); }, 0);
      xa = []; var xx = -wa / 2;
      along.forEach(function (it) { var w = W[it.type](it); xa.push(xx + w / 2); xx += w + 0.3; });
      fx0 = -wf / 2; cspan = null;
      along.forEach(function (it, j) { if (paged(it)) { var w = W[it.type](it); cspan = cspan || [1e9, -1e9]; cspan[0] = Math.min(cspan[0], xa[j] - w / 2); cspan[1] = Math.max(cspan[1], xa[j] + w / 2); } });
    };
    measure();
    // A front block (other than a table turned head-on to a screen) does not stand in front of a carrier with a page on it.
    // It joins the wall row instead, right after the first carrier (between the first two when there are more): out in the
    // room beside the carriers it would stand level with the camera that shoots their pages, out of their picture
    if (cspan && front.length && !front.some(headOn) && fx0 < cspan[1] && fx0 + wf > cspan[0]) {
      var at = along.findIndex(paged) + 1;
      along = along.slice(0, at).concat(front.map(byWall), along.slice(at));
      front = [];
      measure();
    }
    var lo = Math.min(-wa / 2, front.length ? fx0 : 0), hi = Math.max(wa / 2, front.length ? fx0 + wf : 0), mid = (lo + hi) / 2;
    stations.push({ items: grounded, air: air, along: along, front: front, wa: wa, wf: wf, da: da, df: df, xa: xa.map(function (v) { return v - mid; }), fx0: fx0 - mid, hw: (hi - lo) / 2 + 0.5 });
  }
  var X = [0];
  for (k = 1; k < NZ; k++) X.push(X[k - 1] + stations[k - 1].hw + stations[k].hw + GAP);
  var X_MIN = X[0] - stations[0].hw - 1.8, X_MAX = X[NZ - 1] + stations[NZ - 1].hw + 1.8;

  // ---------- build the stations ----------
  var lampPos = [];
  stations.forEach(function (st, k) {
    reset();
    push(X[k], 0, 0);
    var x, firstWall = null;
    st.air.forEach(function (it) { push(0, 0, 0); var r = B[it.type](it); r.at = [0, 0, 0]; it._r = r; pop(); });   // first: it keeps the sky above clear
    st.along.forEach(function (it, j) {
      x = st.xa[j]; push(x, 0, ZB + (it._out || 0)); TRACK = new THREE.Box3();   // _out: a front thing standing by the wall, drawn round its middle
      var r = B[it.type](it); r.at = [x, 0, ZB + (it._out || 0)]; it._r = r; it._box = TRACK; TRACK = null; it._f = wp(r.focus[0], r.focus[1], r.focus[2]); if (firstWall == null && slotOf(it) === 'wall') firstWall = x;
      pop();
    });
    st.fz = ZB + Math.max(st.front.some(headOn) ? 0.7 : 1.0, st.da + 0.45) + st.df / 2;
    x = st.fx0;
    st.front.forEach(function (it) {
      var w = W[it.type](it); push(x + w / 2, 0, st.fz); TRACK = new THREE.Box3();
      var r = B[it.type](it, { wallX: firstWall == null ? null : firstWall - (x + w / 2), wallZ: ZB - st.fz, behind: st.along }); r.at = [x + w / 2, 0, st.fz]; it._r = r;
      it._box = TRACK; TRACK = null; it._f = wp(r.focus[0], r.focus[1], r.focus[2]); pop(); x += w + 0.4;
    });
    var main = (st.front[0] || st.along[0])._r;
    lampPos[k] = wp(main.at[0] + main.lamp[0], main.lamp[1], main.at[2] + main.lamp[2]);
    st.depth = st.front.length ? st.fz + st.df / 2 - ZB : st.da;
    pop();
  });

  // A page on a carrier shows what it is about: the station's own things (not a page's carrier, not what dresses the room: a
  // plant, a lamp, a bookshelf, a clock, a window) go to the carrier's shot (anchor.js shot.with) as the sphere the item is
  // framed by (its focus and r), their names to shot.about, and the shot keeps one of them in the picture beside the words.
  // Words on the floor have their own rule (shot.keep).
  var DRESS = { plant: 1, lamp: 1, flowers: 1, floor: 1, sky: 1, shelf: 1, clock: 1, window: 1 };
  var carries = function (it) { return USED[it.name] || USED[it.name + '.L'] || USED[it.name + '.R']; };
  if (api.surfaces) stations.forEach(function (st) {
    // a thing counts as its box cut to the room (a dock's truck bay lies past the wall, a tree's crown above the roof line):
    // [x, y, z, half width, half height], so a low table is not taken for the air above it. A long thing (a conveyor, a
    // run of racks, a table turned head-on to the screen) counts in pieces about 1.4 m long along its longer side: one
    // piece of it beside the words shows what it is
    var things = [], about = [];
    st.items.forEach(function (it) {
      if (DRESS[it.type] || carries(it) || !it._f) return;
      about.push(it.name);
      var b = it._box;
      if (!b || b.isEmpty()) { things.push([it._f.x, it._f.y, it._f.z, it._r.r || 1, it._r.r || 1]); return; }
      var z0 = Math.max(b.min.z, ZB), z1 = Math.min(b.max.z, ZF), y0 = Math.max(0, b.min.y), y1 = Math.min(b.max.y, H);
      var wx = b.max.x - b.min.x, wz = Math.max(0, z1 - z0), deep = wz > wx, w = Math.max(wx, wz), n = Math.max(1, Math.round(w / 1.4));
      var ym = (y0 + y1) / 2, hy = Math.max(0.2, (y1 - y0) / 2), xm = (b.min.x + b.max.x) / 2, zm = (z0 + z1) / 2;
      for (var i = 0; i < n; i++) things.push(deep ? [xm, ym, z0 + (i + 0.5) * w / n, wx / 2, hy] : [b.min.x + (i + 0.5) * w / n, ym, zm, w / n / 2, hy]);
    });
    if (things.length) st.items.forEach(function (it) {
      if (it.type !== 'floor' && carries(it)) [it.name, it.name + '.L', it.name + '.R'].forEach(function (n) { var sf = api.surfaces[n]; if (sf) sf.shot = Object.assign({}, sf.shot, { with: things, about: about }); });
    });
  });

  // ---------- outdoor site: ground, path, back edge, what lies beyond, sky and light ----------
  var sun = null;
  function buildSite() {
    reset();
    var deep = stations.reduce(function (m, st) { return Math.max(m, st.depth); }, 1.5);
    var ZP = ZB + deep + 0.8, PW = 1.7;                   // the path runs along the stations, in front of them
    var GX0 = X_MIN - 30, GX1 = X_MAX + 30, GL = GX1 - GX0, GC = (GX0 + GX1) / 2;
    var groundMat = F.groundTex === 'paving' ? 'paving' : 'grass', pathMat = F.pathTex === 'paving' ? 'paving' : 'gravel';
    box(groundMat, F.ground, GL, 0.2, 80, GC, -0.1, ZB + 10, 0, 0);
    if (SPEC.room === 'street') {
      // pavement up to a kerb, then the road
      box('paint', '#b9b4aa', GL, 0.14, 0.24, GC, 0.07, ZP + PW + 0.2, 0, 0.01);
      box('paint', '#3a3c40', GL, 0.2, 14, GC, -0.08, ZP + PW + 7.3, 0, 0);
      for (var dx = GX0; dx < GX1; dx += 4) box('paint', '#d8d4c8', 2.0, 0.01, 0.12, dx, 0.025, ZP + PW + 4.2, 0, 0.002);
    } else {
      box(pathMat, F.path, GL, 0.04, PW, GC, 0.0, ZP + PW / 2, 0, 0.004);
      [ZP, ZP + PW].forEach(function (z) { box('wood', '#5a4a3a', GL, 0.06, 0.04, GC, 0.02, z, 0, 0.004); });
    }
    var EX0 = X_MIN - 14, EX1 = X_MAX + 14;
    if (F.edge === 'fence') {
      // timber fence: posts, two rails, close boards; a hedge and trees beyond
      for (var x = EX0; x < EX1; x += 2.0) box('wood', '#5e4a38', 0.1, 1.7, 0.1, x, 0.85, ZB - 0.08, 0, 0.01);
      [0.35, 1.3].forEach(function (y) { box('wood', '#5e4a38', EX1 - EX0, 0.08, 0.04, (EX0 + EX1) / 2, y, ZB - 0.05, 0, 0.004); });
      for (x = EX0; x < EX1; x += 0.14) box('slat', pick(['#8a7258', '#7d6a52', '#86705a']), 0.125, rr(1.5, 1.56), 0.02, x, 0.77, ZB - 0.015, 0, 0.003);
      // the hedge stays behind the fence: every blob's front is at least 0.15 behind it
      for (x = EX0; x < EX1; x += 0.55) { var hs = rr(0.4, 0.6); put('leaf', sphG(1, 12, 9), leafC(), x + rr(-0.2, 0.2), rr(1.4, 2.0), ZB - 0.15 - hs - rr(0, 0.5), 0, R() * 3, 0, hs, hs * rr(0.8, 1.1), hs); }
      for (x = EX0; x < EX1; x += rr(3.2, 5.5)) tree(x, ZB - rr(3, 7), rr(5, 8.5));
    } else if (F.edge === 'hedge') {
      // a clipped hedge, then a row of trees
      box('leaf', '#4f6b3e', EX1 - EX0, 1.05, 0.9, (EX0 + EX1) / 2, 0.52, ZB - 0.45, 0, 0.08);
      for (x = EX0; x < EX1; x += 0.7) put('leaf', sphG(1, 12, 9), pick(['#4f6b3e', '#577446', '#4a663a']), x, 1.02, ZB - 0.45, 0, R() * 3, 0, 0.42, 0.14, 0.46);
      for (x = EX0; x < EX1; x += rr(4.5, 6.5)) tree(x, ZB - rr(2.2, 3.2), rr(6, 8));
      for (x = EX0; x < EX1; x += rr(3, 5)) tree(x, ZB - rr(8, 14), rr(5, 9));
    } else {
      // street: facades with shop fronts below and windows above
      x = EX0;
      var cols = ['#8a8178', '#9c958a', '#6f6a66', '#a89f92', '#7d7468', '#8f8a80'];
      while (x < EX1) {
        var bw = rr(6, 10), bh = rr(9, 15), cx = x + bw / 2, c0 = pick(cols);
        box('paint', c0, bw - 0.05, bh, 0.6, cx, bh / 2, ZB - 0.3, 0, 0);
        box('paint', '#2a2c30', bw - 0.05, 0.25, 0.7, cx, bh + 0.12, ZB - 0.3, 0, 0.02);
        // ground floor: a dark shop window and a lintel; the stations stand in front of it
        box('paint', MOOD === 'day' ? '#2a3238' : '#3a3428', bw - 0.6, 2.6, 0.02, cx, 1.55, ZB + 0.005, 0, 0.002);
        box('paint', '#2a2c30', bw - 0.05, 0.4, 0.12, cx, 3.05, ZB + 0.06, 0, 0.01);
        for (var fy = 4.2; fy < bh - 1.2; fy += 2.4) for (var wx = x + 0.9; wx < x + bw - 1.0; wx += 1.6) {
          var lit = MOOD !== 'day' && R() < 0.35;
          box(lit ? 'glow' : 'paint', lit ? pick(['#ffd49a', '#ffcf8a', '#f0e0c0']) : '#2b333a', 0.9, 1.4, 0.02, wx + 0.45, fy, ZB + 0.004, 0, 0.002);
          box('paint', '#5a5550', 1.0, 0.06, 0.1, wx + 0.45, fy - 0.73, ZB + 0.05, 0, 0.004);
        }
        x += bw;
      }
    }
    // between stations: a shrub or a small tree against the edge
    for (var k = 0; k < NZ - 1; k++) {
      var gx = X[k] + stations[k].hw + GAP / 2;
      // low enough to stay under the boards beside it; a tree stands behind the edge instead of over the stations
      clump(gx, 0.45, ZB + 0.55, 0.45, 6);
      if (k % 2 === 1 && F.edge !== 'facade') tree(gx, ZB - 1.6, 5.5);
    }
    // the far landscape: low hills (garden, park) or a city line (street) for the sky to sit on
    if (SPEC.room !== 'street') for (var i = 0; i < 9; i++) put('leaf', sphG(1, 9, 6), pick(['#5d6e52', '#617457', '#56684e']), GC + (i - 4) * 18 + rr(-5, 5), -3, ZB - rr(40, 60), 0, 0, 0, rr(14, 22), rr(6, 10), rr(8, 12));
    finalize();

    // sky: a dome with the light's gradient
    var pal = MOOD === 'day' ? ['#6f9ccc', '#9cbcdc', '#c9d6e2'] : MOOD === 'dusk' ? ['#2a3460', '#8a6a80', '#e0a070'] : ['#04060e', '#0c1428', '#1a2236'];
    var skyT = canvasTex(8, 512, function (g, w, h) { var gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, pal[0]); gr.addColorStop(0.6, pal[1]); gr.addColorStop(1, pal[2]); g.fillStyle = gr; g.fillRect(0, 0, w, h); }, true);
    var dome = new THREE.Mesh(new THREE.SphereGeometry(120, 32, 16, 0, PI * 2, 0, PI / 2 + 0.05), new THREE.MeshBasicMaterial({ map: skyT, side: THREE.BackSide, fog: false, depthWrite: false }));
    dome.position.set(GC, -2, ZB); dome.renderOrder = -1; S.add(dome);

    // light: hemisphere, a sun (or the moon) with shadows that follow the camera, warm pools at night
    var hemi = { day: [0xdfe8f4, 0x6a6650, 1.0], dusk: [0xe8b890, 0x3a3040, 0.6], night: [0x50607e, 0x15141a, 0.4] }[MOOD];
    S.add(new THREE.HemisphereLight(hemi[0], hemi[1], hemi[2]));
    var sl = { day: [0xfff0d8, 1.7, 7, 11, 6], dusk: [0xffb070, 1.2, -12, 4, 7], night: [0x9fb4e0, 0.35, -6, 9, 5] }[MOOD];
    sun = new THREE.DirectionalLight(sl[0], sl[1]); sun.userData.off = [sl[2], sl[3], sl[4]];
    sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
    var sc = sun.shadow.camera; sc.left = -11; sc.right = 11; sc.top = 9; sc.bottom = -9; sc.near = 1; sc.far = 40;
    sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
    S.add(sun); S.add(sun.target);
    pool = [0, 1, 2].map(function () { var l = new THREE.PointLight(0xffc890, 0, 9, 1.6); S.add(l); return l; });
    BOUND = { x0: X_MIN - 6, x1: X_MAX + 6, y0: 0.5, y1: 7, z1: ZP + PW + (SPEC.room === 'street' ? 3.5 : 9) };
  }

  var BOUND, pool, spot, fill;
  if (OUT) buildSite(); else {
  // ---------- room shell ----------
  reset();
  var LEN = X_MAX - X_MIN, CX = (X_MAX + X_MIN) / 2, CZ = (ZF + ZB) / 2;
  var XE = X_MAX + 2.6, XS = X_MIN - 0.3, LX = XE - XS, CXX = (XE + XS) / 2;   // the shell runs on past the glass into the corridor
  box('floor', F.floor, LX, 0.2, ZF - ZB + 0.6, CXX, -0.1, CZ, 0, 0);
  box('ceil', F.ceil, LX, 0.2, ZF - ZB + 0.6, CXX, H + 0.1, CZ, 0, 0);
  // linear light slots in the ceiling, with a dark reveal
  if (F.slots !== false) [ZB + 1.6, ZB + 4.6].forEach(function (z) {
    box('metal', F.trim, LEN - 1.2, 0.006, 0.12, CX, H - 0.003, z, 0, 0.001);
    box('glow', F.slot, LEN - 1.4, 0.01, 0.05, CX, H - 0.005, z, 0, 0.002);
  });
  // the line of light along the top of the back wall, under a shallow soffit
  box('ceil', F.ceil, LEN, 0.14, 0.24, CX, H - 0.07, ZB + 0.12, 0, 0.004);
  box('glow', F.cove, LEN, 0.018, 0.012, CX, H - 0.15, ZB + 0.012, 0, 0.002);
  // the front wall (behind the camera)
  box('paint', F.wall, LX, H, 0.3, CXX, H / 2, ZF + 0.15, 0, 0);
  // the far end: a glass partition onto a lit corridor
  (function () {
    var x = X_MAX, n = 4, span = ZF - ZB - 0.6;
    box('paint', F.wall, 0.3, H, ZF - ZB, x + 2.4, H / 2, CZ, 0, 0);
    for (var i = 0; i <= n; i++) box('metal', F.trim, 0.06, H, 0.06, x, H / 2, ZB + 0.3 + span * i / n, 0, 0.004);
    box('metal', F.trim, 0.08, 0.06, ZF - ZB, x, H - 0.03, CZ, 0, 0.004); box('metal', F.trim, 0.08, 0.06, ZF - ZB, x, 0.03, CZ, 0, 0.004);
    box('glass', '#a9c4d8', 0.012, H - 0.12, ZF - ZB - 0.2, x, H / 2, CZ, 0, 0.001);
    box('paper', '#e8e8e4', 0.014, 0.3, ZF - ZB - 0.2, x, 1.3, CZ, 0, 0.001);
    box('paint', '#6b5a48', 0.04, 2.2, 1.0, x + 2.37, 1.1, CZ + 1.2, 0, 0.004);
    box('glow', '#ffe6c8', 0.02, 0.03, ZF - ZB - 0.4, x + 2.25, H - 0.2, CZ, 0, 0.002);
  })();
  // the near end: a window wall onto the city, or the room's own end wall (F.nearEnd: a factory's roller door)
  if (F.nearEnd) { reset(); F.nearEnd(ctx, { x: X_MIN, cz: CZ }); reset(); }
  else (function () {
    var x = X_MIN, span = ZF - ZB - 1.2, n = 4;
    for (var i = 0; i <= n; i++) box('metal', F.trim, 0.08, H - 0.5, 0.06, x + 0.02, 0.25 + (H - 0.5) / 2, ZB + 0.6 + span * i / n, 0, 0.004);
    box('metal', F.trim, 0.12, 0.08, span + 0.1, x + 0.02, 0.25, ZB + 0.6 + span / 2, 0, 0.004);
    box('metal', F.trim, 0.12, 0.08, span + 0.1, x + 0.02, H - 0.25, ZB + 0.6 + span / 2, 0, 0.004);
  })();
  backWall();
  function backWall() {
    var segs = openings.slice().sort(function (a, b) { return a.x0 - b.x0; }), x = X_MIN - 0.3;
    var wall = function (x0, x1, y0, y1) { if (x1 - x0 < 0.01 || y1 - y0 < 0.01) return; box('paint', F.wall, x1 - x0, y1 - y0, 0.3, (x0 + x1) / 2, (y0 + y1) / 2, ZB - 0.15, 0, 0); };
    segs.forEach(function (o) { wall(x, o.x0, 0, H); x = o.x1; wall(o.x0, o.x1, 0, o.y0); wall(o.x0, o.x1, o.y1, H); });
    wall(x, XE, 0, H);
    box('paint', F.trim, LEN, 0.08, 0.02, CX, 0.04, ZB + 0.01, 0, 0.003);
    var lo = new THREE.Color(F.cove).multiplyScalar(0.55);
    box('glow', '#' + lo.getHexString(), LEN, 0.008, 0.006, CX, 0.1, ZB + 0.004, 0, 0.001);
    // large wall panels with shadow gaps: a joint every 1.2 m, skipping windows
    for (var jx = X_MIN + 0.6; jx < X_MAX; jx += 1.2) {
      if (openings.some(function (o) { return jx > o.x0 - 0.05 && jx < o.x1 + 0.05; })) continue;
      box('metal', F.trim, 0.008, H - 0.36, 0.003, jx, 0.12 + (H - 0.36) / 2, ZB + 0.0015, 0, 0.001);
    }
  }
  // between stations: a tall plant, or a narrow slat panel with a wall light
  for (k = 0; k < NZ - 1; k++) {
    reset();
    var gx = X[k] + stations[k].hw + GAP / 2;
    push(gx, 0, ZB);
    if (F.between) F.between(ctx, k); else if (k % 2 === 0) plant(0, 0.4, 1.7); else slats(0, 0.9, 0, H - 0.42);
    pop();
  }
  // ends: a plant by the window wall, a low bench by the glass
  reset();
  if (!F.nearEnd) plant(X_MIN + 0.8, ZB + 0.6, 1.8);
  // the room's own fittings (a factory's trusses, high-bay lamps, columns and floor lines)
  if (F.shell) { reset(); F.shell(ctx, { x0: X_MIN, x1: X_MAX, cx: CX, len: LEN, X: X, stations: stations }); }
  finalize();

  // ---------- outside: what the windows show ----------
  var skyTex = canvasTex(2048, 1024, function (g, w, h) {
    var sky = g.createLinearGradient(0, 0, 0, h * 0.9), pal = MOOD === 'day' ? ['#7fa8d8', '#a9c8e8', '#d8e4ee', '#e8eef2'] : MOOD === 'dusk' ? ['#0b1230', '#26335e', '#8a5a6a', '#e09a60'] : ['#05070f', '#0b1126', '#18203c', '#2a2a44'];
    sky.addColorStop(0, pal[0]); sky.addColorStop(0.45, pal[1]); sky.addColorStop(0.75, pal[2]); sky.addColorStop(1, pal[3]);
    g.fillStyle = sky; g.fillRect(0, 0, w, h);
    var layers = MOOD === 'day' ? [['#9aa8b8', 0.62, 0.7, 0.0], ['#7f8c9c', 0.68, 0.8, 0.0], ['#66717f', 0.74, 0.9, 0.0]] : [['#1a1f38', 0.62, 0.7, 0.08], ['#121630', 0.68, 0.8, 0.12], ['#0a0d20', 0.74, 0.9, 0.2]];
    layers.forEach(function (Ly) {
      var x = -20;
      while (x < w) {
        var bw = rr(30, 90), bh = rr(0.06, 0.26 + (Ly[1] - 0.6)) * h * (Ly[2] > 0.85 ? 1.0 : 0.8), top = h * 0.9 - bh * (Ly[2] > 0.8 ? 1.1 : 0.9) - (Ly[1] - 0.6) * h * 0.2;
        g.fillStyle = Ly[0]; g.fillRect(x, top, bw, h);
        for (var wy = top + 8; wy < h * 0.9; wy += 11) for (var wx = x + 5; wx < x + bw - 6; wx += 9) {
          if (R() < Ly[3] * 0.7 + (MOOD === 'day' ? 0 : 0.02)) { g.fillStyle = R() < 0.8 ? 'rgba(255,214,140,' + rr(0.5, 0.95).toFixed(2) + ')' : 'rgba(170,205,255,0.8)'; g.fillRect(wx, wy, 4, 5); }
        }
        x += bw + rr(0, 8);
      }
    });
    g.fillStyle = MOOD === 'day' ? '#5a6370' : '#070912'; g.fillRect(0, h * 0.88, w, h * 0.12);
  }, true);
  var skyMat = new THREE.MeshBasicMaterial({ map: skyTex, fog: false, color: MOOD === 'day' ? 0xffffff : 0x8890a8 });
  windows.forEach(function (wn) { var p = new THREE.Mesh(new THREE.PlaneGeometry(26, 13), skyMat); p.position.set(wn.x, 3.2, ZB - 9); S.add(p); });
  if (!F.nearEnd) { var endSky = new THREE.Mesh(new THREE.PlaneGeometry(30, 15), skyMat); endSky.rotation.y = PI / 2; endSky.position.set(X_MIN - 10, 3.2, CZ); S.add(endSky); }
  // the near end is open glass: fill it with a pane so the room reads as closed
  var pane = new THREE.Mesh(new THREE.PlaneGeometry(ZF - ZB, H), MAT.glass.m.clone()); pane.material.vertexColors = false; pane.material.color = new THREE.Color('#8fa8c0');
  pane.rotation.y = PI / 2; pane.position.set(X_MIN + 0.01, H / 2, CZ); if (!F.nearEnd) S.add(pane);
  // corridor glow beyond the glass
  var corr = new THREE.PointLight(0xffe2c0, 0.6, 7, 1.6); corr.position.set(X_MAX + 1.2, 2.4, CZ); S.add(corr);

  // ---------- lights ----------
  var day = MOOD === 'day';
  S.add(new THREE.HemisphereLight(day ? 0xdfe8f4 : 0x4a5677, day ? 0x8a7c6c : 0x1a1714, day ? 1.0 : 0.5));
  // the lamps' colour: warm by default; a room may light cool (F.tint: [key, fill, pools], a machine room's white LEDs)
  var TINT = F.tint || [0xffe4c4, 0xffe6cc, 0xffb870];
  fill = new THREE.PointLight(TINT[1], day ? 0.35 : 0.28, 14, 1.2); fill.position.set(CX, 1.7, ZB + 5.2); S.add(fill);
  spot = new THREE.SpotLight(TINT[0], day ? 1.0 : 1.35, 16, 0.95, 0.85, 1.2);
  spot.castShadow = true; spot.shadow.mapSize.set(2048, 2048); spot.shadow.camera.near = 1; spot.shadow.camera.far = 13;
  spot.shadow.bias = -0.0004; spot.shadow.normalBias = 0.025; spot.shadow.radius = 3;
  S.add(spot); S.add(spot.target);
  var winLight = new THREE.PointLight(day ? 0xdfe8ff : 0x6f8fd8, day ? 0.9 : 0.6, 10, 1.6); winLight.position.set(X_MIN + 1.0, 2.0, CZ - 1); S.add(winLight);
  pool = [0, 1, 2].map(function () { var l = new THREE.PointLight(TINT[2], 0, 8, 1.6); S.add(l); return l; });
  BOUND = { x0: X_MIN + 0.6, x1: X_MAX - 0.6, y0: 0.5, y1: H - 0.35, z1: ZF - 0.4 };
  }

  if (CONTACT.length) S.add(kit.contact(CONTACT));

  // ---------- views ----------
  var fit = function (s) {
    var yr = s.yaw * PI / 180, pr = s.pitch * PI / 180;
    var ox = s.d * Math.cos(pr) * Math.sin(yr), oy = s.d * Math.sin(pr), oz = s.d * Math.cos(pr) * Math.cos(yr), kk = 1;
    if (oz > 0 && s.z + oz > BOUND.z1) kk = Math.min(kk, (BOUND.z1 - s.z) / oz);
    if (oy > 0 && s.y + oy > BOUND.y1) kk = Math.min(kk, (BOUND.y1 - s.y) / oy);
    if (oy < 0 && s.y + oy < BOUND.y0) kk = Math.min(kk, (BOUND.y0 - s.y) / oy);
    if (ox > 0 && s.x + ox > BOUND.x1) kk = Math.min(kk, (BOUND.x1 - s.x) / ox);
    if (ox < 0 && s.x + ox < BOUND.x0) kk = Math.min(kk, (BOUND.x0 - s.x) / ox);
    if (kk < 1) { s = Object.assign({}, s); s.d *= Math.max(0.25, kk); }
    return s;
  };
  var clampZ = function (z) { return Math.max(0, Math.min(NZ - 1, z)); };
  var stationShot = function (k, slot) {
    var st = stations[k], its = st.items;
    if (slot > 0 && its.length > 1) {
      var it = its[(slot - 1) % its.length], r = it._r, ax = X[k] + r.at[0] + r.focus[0], ay = r.focus[1], az = r.at[2] + r.focus[2];
      var high = ay > 1.2;
      return { x: ax, y: ay, z: az, d: Math.max(2.4, r.r * 2.6), yaw: slot % 2 ? 14 : -16, pitch: high ? 5 : 22, fx: 0.72, _r: r.r };
    }
    var cz = ZB + Math.min(st.depth, 4.2) / 2 + 0.2, rad = Math.hypot(st.hw, Math.min(st.depth, 4.2) / 2);
    return { x: X[k], y: st.front.length ? 1.0 : 1.3, z: cz, d: Math.max(3.6, Math.min(8.5, rad * 2.3)), yaw: -14, pitch: st.front.length ? 18 : 8, fx: 0.72, _r: rad };
  };
  var view = function (at) {
    var s;
    if (at && at.surface && at.auto) return Object.assign({}, at.auto, { surface: at.surface });
    if (at && at.points && at.frame && !at.surface) {
      // on the wall: nearly face on; on a table: a three-quarter view from the side, so the camera never hovers under the pendant
      var fr = at.frame, hi = fr.y > 1.15;
      return fit({ x: fr.x, y: fr.y, z: fr.z, d: Math.max(hi ? 2.0 : 2.4, fr.r / 0.21), yaw: hi ? -10 : -34, pitch: hi ? 5 : 30, fx: 0.6, points: at.points });
    }
    if (!at || at.kind === 'cover') {
      s = { x: X[0], y: 1.0, z: ZB + 1.6, d: 7.5, yaw: 30, pitch: 14, fx: 0.74, _r: stations[0].hw };
    } else if (at.kind === 'end') s = { x: X[NZ - 1], y: 1.1, z: ZB + 1.2, d: 7.5, yaw: 28, pitch: 12, fx: 0.74, _r: stations[NZ - 1].hw };
    else if (at.zone < 0) s = { x: CX, y: 1.2, z: ZB + 1.6, d: 8, yaw: -10, pitch: 10, fx: 0.72, _r: 3 };
    else s = stationShot(clampZ(at.zone), at.slot || 0);
    s = fit(s);
    s.subject = { x: s.x, y: s.y, z: s.z, r: Math.min(s._r || 1, 0.3 * s.d) };
    delete s._r;
    return s;
  };

  // a walk along the room: the look-at point slides, the camera stays inside the box
  var smooth = function (x) { return x * x * (3 - 2 * x); };
  var travel = function (a, b, t) {
    var e = smooth(t), g = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
    var yb = b.yaw; while (yb - a.yaw > 180) yb -= 360; while (yb - a.yaw < -180) yb += 360;
    var d = Math.exp(Math.log(a.d) + (Math.log(b.d) - Math.log(a.d)) * e) + Math.sin(PI * e) * Math.min(g * 0.16, 2.4);
    var s = { x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, z: a.z + (b.z - a.z) * e, d: d,
      yaw: a.yaw + (yb - a.yaw) * e, pitch: a.pitch + (b.pitch - a.pitch) * e, fx: a.fx + (b.fx - a.fx) * e };
    // the room's walls pull the camera in on the way; the two ends are the pages' own views (a carrier's shot may stand a
    // little past the box), so the pull fades out toward them and the move lands exactly on its view
    var f = fit(s), w = Math.min(1, 4 * e * (1 - e) * 1.5);
    s.d += (f.d - s.d) * w;
    return s;
  };

  var tick = function (dt, time, cam) {
    var cx = cam.x, wide = Math.max(0, Math.min(0.7, (cam.d - 6) / 7));
    if (sun) {   // the shadow box follows the camera along the path
      var so = sun.userData.off; sun.target.position.set(cx, 0, ZB + 2.5); sun.position.set(cx + so[0], so[1], ZB + 2.5 + so[2]);
    } else {
      spot.position.set(cx + 1.2, H - 0.25, ZB + 2.2);
      fill.position.x = cx;
      spot.target.position.set(cx, 0.7, ZB + 0.4);
    }
    for (var j = 0; j < 3; j++) {
      var best = -1, bd = 1e9;
      for (var q = j; q < NZ; q += 3) { var dd = Math.abs(cx - X[q]); if (dd < bd) { bd = dd; best = q; } }
      var l = pool[j];
      if (best < 0 || !lampPos[best]) { l.intensity = 0; continue; }
      var w = Math.max(0, 1 - bd / (1.2 * (stations[best].hw * 2 + GAP))); w = w * w * (3 - 2 * w);
      l.position.copy(lampPos[best]);
      l.intensity = (OUT ? (MOOD === 'day' ? 0 : MOOD === 'dusk' ? 0.8 : 1.6) : 2.2) * Math.max(w, wide * 0.6);
    }
    return false;
  };

  return { view: view, travel: travel, tick: tick };
};
