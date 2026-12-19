/* 3deck demo scene: the studio interior.
 *
 * A long evening studio. Zone k is a station along the back wall, 7.5 m apart: desk with lamp, whiteboard wall,
 * model table, reading corner by a tall window (the type cycles every four zones). The pages of a zone are
 * different close-ups of the same station. The camera walks along the room, never leaving its box.
 *
 * Marks (zones[k].mark): desk | board | model | read picks the station for that zone; empty or unknown
 * falls back to the cycle desk, board, model, read.
 *
 * Content surfaces (data-on in the deck): "book.R" and "book.L", the two pages of an open book on a reading stand
 * (first desk); "poster", a framed picture on the wall (last desk, or the only one); "board", the whiteboard, and
 * "monitor", a screen on a cart (first board station). A deck that names a surface the zones do not give stays flat.
 * Furniture is merged geometry; lamps, windows, pictures, the board, screens, the book and the three people are
 * api.kit elements. People breathe through api.motion and nothing else moves.
 *
 * Static furniture is merged into one mesh per material (vertex colours carry the tints); one spot light casts
 * the only shadow and follows the camera; three warm point lights are pooled and hop to the nearest stations.
 */
window.D3SCENE = function (THREE, api) {
  var S = api.scene, renderer = api.renderer;
  var NS = Math.max(api.zones.length, 3);
  var SP = 7.5, H = 3.7, ZB = -5.0, ZF = 5.6;
  var X_MIN = -4.2, X_MAX = (NS - 1) * SP + 4.2;
  var R = api.rnd(20261208);
  var PI = Math.PI;
  var kit = api.kit;
  kit.style = 'real';

  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.8;
  var BGC = new THREE.Color('#0d0a08');
  S.background = BGC;
  S.fog = new THREE.FogExp2(0x120d0a, 0.018);

  // ---------- procedural textures ----------
  var aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy ? renderer.capabilities.getMaxAnisotropy() : 1);
  var canvasTex = function (w, h, draw) {
    var c = document.createElement('canvas'); c.width = w; c.height = h;
    var g = c.getContext('2d'); draw(g, w, h);
    var t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.encoding = THREE.sRGBEncoding; t.anisotropy = aniso;
    return t;
  };
  var rr = function (a, b) { return a + (b - a) * R(); };
  var specks = function (g, w, h, n, lo, hi, rgb, size) {
    for (var i = 0; i < n; i++) {
      g.fillStyle = 'rgba(' + rgb + ',' + rr(lo, hi).toFixed(3) + ')';
      var s = rr(0.6, size); g.fillRect(R() * w, R() * h, s, s);
    }
  };
  var texWood = canvasTex(512, 512, function (g, w, h) {
    g.fillStyle = '#cdb089'; g.fillRect(0, 0, w, h);
    for (var i = 0; i < 300; i++) {
      var y0 = R() * h, amp = rr(0.5, 3), k = 1 + Math.floor(R() * 3), ph = R() * 6.28;
      g.strokeStyle = R() < 0.6 ? 'rgba(70,40,15,' + rr(0.04, 0.16).toFixed(3) + ')' : 'rgba(255,235,200,' + rr(0.03, 0.1).toFixed(3) + ')';
      g.lineWidth = rr(0.5, 2.6);
      g.beginPath();
      for (var x = 0; x <= w; x += 16) { var yy = y0 + Math.sin(x / w * 6.283 * k + ph) * amp; if (x === 0) g.moveTo(x, yy); else g.lineTo(x, yy); }
      g.stroke();
    }
    for (var n = 0; n < 3; n++) {
      var kx = R() * w, ky = R() * h;
      for (var q = 1; q < 6; q++) { g.strokeStyle = 'rgba(70,40,15,.07)'; g.lineWidth = 1; g.beginPath(); g.ellipse(kx, ky, q * 9, q * 3, 0, 0, 6.283); g.stroke(); }
    }
  });
  var texFloor = canvasTex(512, 512, function (g, w, h) {
    var rows = 8, rh = h / rows;
    for (var r = 0; r < rows; r++) {
      var x = -R() * 200;
      while (x < w) {
        var len = rr(140, 330), l = rr(0.62, 0.8);
        g.fillStyle = 'hsl(' + rr(26, 34).toFixed(0) + ',' + rr(28, 40).toFixed(0) + '%,' + (l * 100).toFixed(0) + '%)';
        g.fillRect(x, r * rh, len, rh);
        for (var i = 0; i < 14; i++) {
          g.strokeStyle = 'rgba(60,35,15,' + rr(0.04, 0.14).toFixed(3) + ')'; g.lineWidth = rr(0.5, 1.6);
          var yy = r * rh + R() * rh; g.beginPath(); g.moveTo(x, yy); g.lineTo(x + len, yy + rr(-2, 2)); g.stroke();
        }
        g.fillStyle = 'rgba(30,18,8,.55)'; g.fillRect(x, r * rh, 1.5, rh);
        x += len;
      }
      g.fillStyle = 'rgba(30,18,8,.5)'; g.fillRect(0, r * rh, w, 1.5);
    }
  });
  var texConcrete = canvasTex(512, 512, function (g, w, h) {
    g.fillStyle = '#9b9a96'; g.fillRect(0, 0, w, h);
    for (var i = 0; i < 40; i++) {
      var x = R() * w, y = R() * h, r = rr(30, 120);
      var gr = g.createRadialGradient(x, y, 0, x, y, r);
      var dark = R() < 0.5;
      gr.addColorStop(0, dark ? 'rgba(40,40,40,.10)' : 'rgba(255,255,255,.07)'); gr.addColorStop(1, 'rgba(0,0,0,0)');  // lint: opaque
      g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
    }
    specks(g, w, h, 5000, 0.03, 0.14, '40,40,40', 2.2);
    specks(g, w, h, 2500, 0.03, 0.1, '255,255,255', 1.8);
    g.strokeStyle = 'rgba(30,30,30,.35)'; g.lineWidth = 1.5;
    g.strokeRect(0.5, 0.5, w - 1, h - 1);
    g.fillStyle = 'rgba(30,30,30,.35)';
    [[128, 128], [384, 128], [128, 384], [384, 384]].forEach(function (p) { g.beginPath(); g.arc(p[0], p[1], 5, 0, 6.283); g.fill(); });
  });
  var texPlaster = canvasTex(256, 256, function (g, w, h) {
    g.fillStyle = '#d3cabd'; g.fillRect(0, 0, w, h);
    specks(g, w, h, 3000, 0.02, 0.07, '60,50,40', 2);
    specks(g, w, h, 1500, 0.02, 0.06, '255,255,255', 2);
  });
  var texFabric = canvasTex(256, 256, function (g, w, h) {
    g.fillStyle = '#d6d6d6'; g.fillRect(0, 0, w, h);
    for (var x = 0; x < w; x += 3) { g.fillStyle = 'rgba(0,0,0,' + rr(0.05, 0.16).toFixed(3) + ')'; g.fillRect(x, 0, 1, h); }
    for (var y = 0; y < h; y += 3) { g.fillStyle = 'rgba(255,255,255,' + rr(0.04, 0.14).toFixed(3) + ')'; g.fillRect(0, y, w, 1); }
    specks(g, w, h, 1200, 0.05, 0.14, '0,0,0', 2);
  });

  // ---------- materials ----------
  var mk = function (opt) {
    var o = { vertexColors: true, roughness: 0.7, metalness: 0 };
    for (var k in opt) o[k] = opt[k];
    return new THREE.MeshStandardMaterial(o);
  };
  var MAT = {
    wood: { m: mk({ map: texWood, roughness: 0.55 }), tile: 1.1, cast: true },
    floor: { m: mk({ map: texFloor, roughness: 0.5 }), tile: 1.6, cast: false },
    plaster: { m: mk({ map: texPlaster, roughness: 0.95 }), tile: 1.5, cast: true },
    concrete: { m: mk({ map: texConcrete, roughness: 0.9 }), tile: 2.4, cast: true },
    fabric: { m: mk({ map: texFabric, roughness: 1 }), tile: 0.45, cast: true },
    metal: { m: mk({ roughness: 0.42, metalness: 0.65 }), tile: 1, cast: true },
    paint: { m: mk({ roughness: 0.6 }), tile: 1, cast: true },
    paper: { m: mk({ roughness: 0.95 }), tile: 1, cast: true },
    ceramic: { m: mk({ roughness: 0.25 }), tile: 1, cast: true },
    glow: { m: new THREE.MeshBasicMaterial({ vertexColors: true }), tile: 1, cast: false }
  };

  // ---------- merged-geometry kit ----------
  var parts = {}; Object.keys(MAT).forEach(function (k) { parts[k] = []; });
  var FM = new THREE.Matrix4(), FS = [];
  var tmpM = new THREE.Matrix4(), tmpQ = new THREE.Quaternion(), tmpE = new THREE.Euler(), tmpP = new THREE.Vector3(), tmpS = new THREE.Vector3();
  var push = function (x, y, z, ry) {
    FS.push(FM.clone());
    tmpQ.setFromEuler(tmpE.set(0, ry || 0, 0, 'YXZ'));
    tmpM.compose(tmpP.set(x, y, z), tmpQ, tmpS.set(1, 1, 1));
    FM.multiply(tmpM);
  };
  var pop = function () { FM = FS.pop(); };
  var wp = function (x, y, z) { return new THREE.Vector3(x, y, z).applyMatrix4(FM); };
  // kit elements are their own small groups; x, y, z are station-local metres, like the merged furniture
  var CAST = { person: 1, lamp: 1, book: 1, screen: 1 };
  var place = function (name, opts, x, y, z, yaw) {
    var g = kit.build(name, Object.assign({ light: false }, opts));
    g.position.copy(wp(x, y, z)); g.rotation.y = (yaw || 0) * PI / 180;
    g.traverse(function (m) { if (m.isMesh && !m.material.transparent) { m.receiveShadow = true; m.castShadow = !!CAST[name]; } });
    S.add(g); return g;
  };
  var frameK = function (x, y, w, h, seed, surface) {
    return place('frame', { w: w, h: h, seed: seed, art: 'abstract', surface: surface }, x, y, ZB + 0.002, 0);
  };
  // callout anchors for data-at: a station-local point, or an object (optionally a point in its own space)
  var pt = function (name, x, y, z, r) { if (api.point) api.point(name, wp(x, y, z), { r: r || 0.4 }); };
  var pto = function (name, obj, at, r) { if (api.point) api.point(name, obj, { at: at, r: r || 0.4 }); };
  // a point (station-local) in a figure's own space, for pose: 'point'
  var aim = function (px, pz, yawDeg, tx, ty, tz) {
    var th = yawDeg * PI / 180, dx = tx - px, dz = tz - pz;
    return [dx * Math.cos(th) - dz * Math.sin(th), ty, dx * Math.sin(th) + dz * Math.cos(th)];
  };
  var cc = function (hex) { return new THREE.Color(hex).convertSRGBToLinear(); };
  var cache = {};
  var rbox = function (w, h, d, r) {
    var key = 'b' + w.toFixed(3) + h.toFixed(3) + d.toFixed(3) + r;
    if (cache[key]) return cache[key];
    r = Math.max(0, Math.min(r, w / 2 * 0.98, h / 2 * 0.98, d / 2 * 0.98));
    var g = new THREE.BoxGeometry(w, h, d, 2, 2, 2);
    var p = g.attributes.position, n = g.attributes.normal, v = new THREE.Vector3(), inn = new THREE.Vector3();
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
  };
  // box centred at (x, y, z); y is the centre height
  var box = function (mat, color, w, h, d, x, y, z, ry, r, rx, rz) {
    put(mat, rbox(w, h, d, r == null ? 0.008 : r), color, x, y, z, rx, ry, rz);
  };
  // box sitting on a base height
  var onto = function (mat, color, w, h, d, x, y0, z, ry, r) { box(mat, color, w, h, d, x, y0 + h / 2, z, ry, r); };
  var cyl = function (mat, color, r, h, x, y, z, seg, rx, ry, rz) { put(mat, cylG(r, r, h, seg || 16), color, x, y, z, rx, ry, rz); };
  var sph = function (mat, color, r, x, y, z, sx, sy, sz) { put(mat, sphG(r), color, x, y, z, 0, 0, 0, sx, sy, sz); };
  // a rod from a to b (arrays), optionally tapered
  var up = new THREE.Vector3(0, 1, 0);
  var rod = function (mat, color, a, b, rTop, rBot, seg) {
    var A = new THREE.Vector3(a[0], a[1], a[2]), B = new THREE.Vector3(b[0], b[1], b[2]);
    var dir = B.clone().sub(A), len = dir.length(); dir.normalize();
    var q = new THREE.Quaternion().setFromUnitVectors(up, dir);
    var mid = A.clone().add(B).multiplyScalar(0.5);
    var m = new THREE.Matrix4().compose(mid, q, new THREE.Vector3(1, 1, 1));
    m.premultiply(FM);
    parts[mat].push({ g: cylG(rTop, rBot == null ? rTop : rBot, len, seg || 8), m: m, c: cc(color) });
  };
  var tube = function (mat, color, pts, r, seg) {
    var curve = new THREE.CatmullRomCurve3(pts.map(function (p) { return new THREE.Vector3(p[0], p[1], p[2]); }));
    var g = new THREE.TubeGeometry(curve, seg || 24, r, 6, false);
    parts[mat].push({ g: g, m: FM.clone(), c: cc(color) });
  };
  var pick = function (arr) { return arr[Math.floor(R() * arr.length)]; };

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
          v.fromBufferAttribute(p, i).applyMatrix4(e.m);
          n.fromBufferAttribute(nn, i).applyMatrix3(nm).normalize();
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
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
      g.setAttribute('color', new THREE.BufferAttribute(col, 3));
      g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
      g.setIndex(new THREE.BufferAttribute(idx, 1));
      var mesh = new THREE.Mesh(g, MAT[name].m);
      mesh.castShadow = MAT[name].cast; mesh.receiveShadow = name !== 'glow';
      S.add(mesh);
    });
  };

  // ---------- reusable props ----------
  var BOOKC = ['#8a3b2e', '#2f4a5e', '#c9a24a', '#4f6b4a', '#d8cbb0', '#5a3a5c', '#a8553a', '#233447', '#7d8a6a', '#b8b0a0', '#3a3a3e', '#c47a4a'];
  var books = function (x0, y0, z, width, maxH, depth) {
    var x = x0;
    while (x < x0 + width - 0.05) {
      var w = rr(0.022, 0.06), h = rr(maxH * 0.62, maxH), d = depth * rr(0.8, 1);
      if (R() < 0.08) { x += rr(0.05, 0.14); continue; }
      var lean = R() < 0.06 ? rr(0.1, 0.3) : 0;
      if (lean) { box('paper', pick(BOOKC), w, h, d, x + w / 2 + h * 0.05, y0 + h / 2, z, 0, 0.003, 0, -lean); x += w + h * 0.12; }
      else { box('paper', pick(BOOKC), w, h, d, x + w / 2, y0 + h / 2, z, 0, 0.003); x += w + 0.004; }
    }
  };
  var plant = function (x, z, scale, pot) {
    var s = scale || 1;
    cyl('ceramic', pot || '#b8a58c', 0.13 * s, 0.26 * s, x, 0.13 * s, z, 16);
    cyl('paint', '#2a1f17', 0.115 * s, 0.02, x, 0.255 * s, z, 12);
    var n = Math.floor(10 + 6 * s);
    for (var i = 0; i < n; i++) {
      var a = R() * 6.28, h = rr(0.5, 1.15) * s, rad = rr(0.04, 0.34) * s;
      var tip = [x + Math.cos(a) * rad, 0.26 * s + h * 0.85, z + Math.sin(a) * rad];
      rod('paint', '#3d5a34', [x, 0.26 * s, z], tip, 0.004, 0.006, 5);
      put('paint', sphG(0.09 * s, 10, 8), pick(['#4a6e3a', '#3e6034', '#587c40']), tip[0], tip[1], tip[2], 0, a, rr(-0.5, 0.5), 1.0, 0.18, 0.6);
    }
  };
  var stool = function (x, z, h, color) {
    cyl('wood', color || '#b9946a', 0.19, 0.04, x, h, z, 20);
    for (var i = 0; i < 4; i++) {
      var a = i * PI / 2 + 0.785, lx = x + Math.cos(a) * 0.14, lz = z + Math.sin(a) * 0.14;
      rod('metal', '#222', [lx, 0, lz], [x + Math.cos(a) * 0.19, h - 0.02, z + Math.sin(a) * 0.19], 0.012, 0.012, 6);
    }
    cyl('metal', '#222', 0.17, 0.012, x, h * 0.4, z, 16);
  };
  var mug = function (x, y, z, color) {
    cyl('ceramic', color, 0.04, 0.09, x, y + 0.045, z, 14);
    box('ceramic', color, 0.012, 0.05, 0.03, x + 0.05, y + 0.05, z, 0, 0.004);
  };
  var chair = function (x, z, ry, color) {
    push(x, 0, z, ry);
    box('fabric', color, 0.5, 0.07, 0.48, 0, 0.5, 0, 0, 0.03);
    box('fabric', color, 0.46, 0.46, 0.06, 0, 0.82, -0.25, 0, 0.03, -0.12);
    cyl('metal', '#2b2b2b', 0.025, 0.28, 0, 0.3, 0, 8);
    for (var i = 0; i < 5; i++) {
      var a = i / 5 * 6.283;
      rod('metal', '#2b2b2b', [0, 0.1, 0], [Math.cos(a) * 0.28, 0.06, Math.sin(a) * 0.28], 0.016, 0.016, 6);
      sph('paint', '#111', 0.025, Math.cos(a) * 0.29, 0.035, Math.sin(a) * 0.29);
    }
    box('metal', '#2b2b2b', 0.04, 0.2, 0.04, 0, 0.62, -0.26, 0, 0.01);
    pop();
  };
  var lampPos = [], warmCol = '#ffb866';
  var bulb = function (x, y, z, size, op) {
    put('glow', sphG(0.04, 10, 8), '#ffe2b0', x, y, z);
    var g = api.glow('#ffb35c', size || 0.9, op == null ? 0.55 : op);
    var w = wp(x, y, z); g.position.copy(w); S.add(g);
  };
  var rug = function (x, z, w, d, color) {
    box('fabric', color, w, 0.014, d, x, 0.007, z, 0, 0.005);
    box('fabric', '#e8e0d0', w - 0.12, 0.016, d - 0.12, x, 0.007, z, 0, 0.004);
    box('fabric', color, w - 0.2, 0.018, d - 0.2, x, 0.007, z, 0, 0.004);
  };

  // ---------- room shell ----------
  var openings = [];
  var shell = function () {
    var L = X_MAX - X_MIN, cx = (X_MAX + X_MIN) / 2, cz = (ZB + ZF) / 2;
    box('floor', '#7f6b57', L + 1, 0.2, ZF - ZB + 1, cx, -0.1, cz, 0, 0);
    box('concrete', '#6b6a68', L + 1, 0.3, ZF - ZB + 1, cx, H + 0.15, cz, 0, 0);
    for (var bx = X_MIN + 1.5; bx < X_MAX; bx += 2.5) box('concrete', '#7a7977', 0.24, 0.32, ZF - ZB, bx, H - 0.16, cz, 0, 0.01);
    // end walls and the front wall (plaster, seen from inside)
    box('plaster', '#8f8373', 0.3, H, ZF - ZB, X_MIN - 0.15, H / 2, cz, 0, 0);
    box('plaster', '#8f8373', 0.3, H, ZF - ZB, X_MAX + 0.15, H / 2, cz, 0, 0);
    box('plaster', '#8f8373', L, H, 0.3, cx, H / 2, ZF + 0.15, 0, 0);
    // baseboards
    box('paint', '#2b221b', L, 0.1, 0.025, cx, 0.05, ZB + 0.013, 0, 0.004);
    box('paint', '#2b221b', 0.025, 0.1, ZF - ZB, X_MIN + 0.013, 0.05, cz, 0, 0.004);
    box('paint', '#2b221b', 0.025, 0.1, ZF - ZB, X_MAX - 0.013, 0.05, cz, 0, 0.004);
  };
  var backWall = function () {
    var segs = openings.slice().sort(function (a, b) { return a.x0 - b.x0; });
    var x = X_MIN - 0.3;
    var wall = function (x0, x1, y0, y1) {
      if (x1 - x0 < 0.01) return;
      box('plaster', '#9a8d7c', x1 - x0, y1 - y0, 0.3, (x0 + x1) / 2, (y0 + y1) / 2, ZB - 0.15, 0, 0);
    };
    segs.forEach(function (o) {
      wall(x, o.x0, 0, H); x = o.x1;
      wall(o.x0, o.x1, 0, o.y0); wall(o.x0, o.x1, o.y1, H);
    });
    wall(x, X_MAX + 0.3, 0, H);
  };

  // ---------- stations ----------
  var X0 = function (k) { return k * SP; };
  var DET = {
    desk: [
      { tx: 0.25, ty: 1.0, tz: -4.4, d: 4.3, yaw: -16, p: 9 },
      { tx: 0.85, ty: 0.98, tz: -4.4, d: 2.4, yaw: 19, p: 18 },
      { tx: -0.6, ty: 1.15, tz: -4.5, d: 2.7, yaw: -22, p: 12 }
    ],
    board: [
      { tx: 0.5, ty: 1.55, tz: -4.9, d: 4.7, yaw: -12, p: 3 },
      { tx: 1.3, ty: 1.6, tz: -4.9, d: 2.8, yaw: 16, p: 3 },
      { tx: -0.4, ty: 1.5, tz: -4.9, d: 3.0, yaw: -20, p: 4 }
    ],
    model: [
      { tx: 0, ty: 0.95, tz: -2.6, d: 4.0, yaw: -28, p: 26 },
      { tx: 0.4, ty: 0.95, tz: -2.6, d: 2.4, yaw: 28, p: 34 },
      { tx: -0.5, ty: 1.0, tz: -2.8, d: 2.6, yaw: -40, p: 20 }
    ],
    read: [
      { tx: 0.4, ty: 1.15, tz: -4.1, d: 4.6, yaw: -20, p: 6 },
      { tx: 1.0, ty: 0.85, tz: -3.8, d: 2.7, yaw: 24, p: 12 },
      { tx: 0.6, ty: 1.7, tz: -4.8, d: 3.6, yaw: -10, p: 2 }
    ]
  };
  var TYPES = ['desk', 'board', 'model', 'read'];
  var typeOf = function (k) {
    var m = api.zones[k] && api.zones[k].mark;
    return TYPES.indexOf(m) >= 0 ? m : TYPES[k % 4];
  };

  var deskStation = function (k) {
    var z = -4.58, hasBook = k === DESKS[0], hasPoster = k === DESKS[DESKS.length - 1];
    rug(0.3, -3.5, 3.2, 1.9, '#4a3a30');
    // table: walnut top, steel frame, drawer pedestal
    box('wood', '#7a5538', 3.0, 0.045, 0.78, 0, 0.745, z, 0, 0.012);
    box('metal', '#262626', 0.05, 0.72, 0.05, -1.45, 0.36, z - 0.3, 0, 0.004);
    box('metal', '#262626', 0.05, 0.72, 0.05, -1.45, 0.36, z + 0.3, 0, 0.004);
    box('metal', '#262626', 0.05, 0.05, 0.62, -1.45, 0.68, z, 0, 0.004);
    box('metal', '#262626', 0.05, 0.05, 0.62, 0.7, 0.68, z, 0, 0.004);
    box('metal', '#262626', 2.2, 0.04, 0.04, -0.4, 0.2, z - 0.32, 0, 0.004);
    box('wood', '#6b4a32', 0.62, 0.62, 0.7, 1.15, 0.38, z, 0, 0.012);
    [0.14, 0.38, 0.6].forEach(function (yy) { box('wood', '#7a5538', 0.56, 0.2, 0.012, 1.15, yy - 0.0, z + 0.352, 0, 0.004); box('metal', '#aaa', 0.14, 0.012, 0.014, 1.15, yy + 0.02, z + 0.362, 0, 0.003); });
    // monitor
    place('screen', { w: 0.58, content: 'chart', color: '#8FB4E8', color2: '#F2B56B' }, -0.2, 0.7675, z - 0.12, 0);
    // laptop
    box('metal', '#b5b5b8', 0.32, 0.014, 0.22, -1.2, 0.775, z + 0.08, 0.2, 0.005);
    box('metal', '#b5b5b8', 0.32, 0.2, 0.01, -1.15, 0.87, z - 0.05, 0.2, 0.004, -0.25);
    // keyboard, mouse
    box('paint', '#2b2b2e', 0.42, 0.016, 0.13, 0.08, 0.775, z + 0.25, 0, 0.005);
    box('paint', '#2b2b2e', 0.06, 0.02, 0.1, 0.5, 0.777, z + 0.26, 0, 0.01);
    // desk lamp (kit); the pooled point lights give it its light
    place('lamp', { variant: 'desk', scale: 1.2, power: 0.35 }, -0.8, 0.7675, z - 0.2, 0);
    lampPos[k] = wp(-0.75, 1.15, z + 0.1);
    // table clutter
    for (var i = 0; i < 5; i++) onto('paper', pick(BOOKC), 0.22 - i * 0.012, 0.03 + R() * 0.012, 0.3, -1.15 + (R() - 0.5) * 0.03, 0.77 + i * 0.037, z - 0.12, 0.12 + R() * 0.2, 0.004);
    onto('paper', '#d8d0c0', 0.3, 0.012, 0.21, -0.45, 0.77, z + 0.2, -0.2, 0.002);
    onto('paper', '#2f4a5e', 0.15, 0.015, 0.21, -0.45, 0.782, z + 0.2, -0.2, 0.002);
    mug(-0.3, 0.77, z + 0.12, '#d8d0c0'); mug(1.4, 0.77, z + 0.3, '#6b8f94');
    cyl('ceramic', '#3a3a3e', 0.04, 0.1, 0.1, 0.82, z - 0.3, 12);
    for (i = 0; i < 4; i++) rod('paint', pick(['#c47a4a', '#233447', '#a8553a']), [0.1, 0.84, z - 0.3], [0.1 + (R() - 0.5) * 0.06, 0.95, z - 0.3 + (R() - 0.5) * 0.04], 0.004, 0.004, 5);
    // cables, strip
    tube('paint', '#121212', [[-0.1, 0.9, z - 0.2], [0.25, 0.77, z - 0.37], [0.35, 0.6, z - 0.4], [0.25, 0.3, z - 0.38], [0.5, 0.02, z - 0.3], [0.9, 0.02, z - 0.1]], 0.006, 30);
    tube('paint', '#d0cfc8', [[-0.9, 0.77, z + 0.02], [-0.7, 0.73, z - 0.2], [-0.5, 0.4, z - 0.38], [-0.2, 0.02, z - 0.3]], 0.005, 24);
    box('paint', '#e0dcd0', 0.3, 0.035, 0.06, 0.9, 0.02, z - 0.1, 0.1, 0.01);
    // a person at the laptop, in a chair (kit person: idle breathing only)
    chair(-1.25, -3.78, PI + 0.12, '#33403c');
    var sitter = hasBook ? place('person', { pose: 'sit', seat: 0.55, seed: 4 }, -1.25, 0, -3.78, 180 + 7) : null;
    if (hasBook) { pt('desk.pad', -0.45, 0.82, z + 0.2, 0.25); pto("desk.people", sitter, [0, 1.3, 0], 0.35); pt('desk.laptop', -1.2, 0.95, z + 0.05, 0.3); }
    if (hasPoster) { pt('desk2.screen', -0.2, 1.1, z - 0.12, 0.35); pt('desk2.board', -2.2, 1.6, ZB + 0.03, 0.5); pt('desk2.laptop', -1.2, 0.95, z + 0.05, 0.3); }
    // a reading stand with an album: the book opens as the camera arrives (surface book.L / book.R)
    if (hasBook) {
      var th = 60 * PI / 180, bx = 0.72, bz = -4.58, by = 0.993;
      box('wood', '#7a5a3c', 0.8, 0.02, 0.5, bx, by - 0.006, bz - 0.0104, 0, 0.004, th, 0);
      [-0.34, 0.34].forEach(function (dx) { rod('wood', '#6b4a32', [bx + dx, 1.19, bz - 0.135], [bx + dx, 0.7675, bz - 0.135], 0.012, 0.012, 6); });
      box('wood', '#7a5a3c', 0.8, 0.02, 0.03, bx, 0.78, bz + 0.12, 0, 0.004);
      var bk = place('book', { w: 0.3, h: 0.4, scale: 1.25, coverColor: '#7a3a30', surface: 'book' }, bx, by, bz, 0);
      bk.rotation.x = th;
    }
    [1.75, 2.25].forEach(function (yy, j) {
      box('wood', '#8a6648', 2.3, 0.035, 0.26, -0.5, yy, -4.86, 0, 0.008);
      box('metal', '#222', 0.02, 0.2, 0.2, -1.5, yy - 0.1, -4.88, 0, 0.003); box('metal', '#222', 0.02, 0.2, 0.2, 0.6, yy - 0.1, -4.88, 0, 0.003);
      books(-1.5 + j * 0.2, yy + 0.0175, -4.86, 1.45, 0.3, 0.2);
    });
    plant(0.35, -4.82, 0.5, '#b0a08a');
    box('paint', '#6b4f38', 1.0, 0.72, 0.025, -2.2, 1.6, ZB + 0.013, 0, 0.004);
    for (i = 0; i < 9; i++) {
      var pw = rr(0.14, 0.26), ph = rr(0.14, 0.24);
      box('paper', pick(['#e6dcc4', '#d6c08a', '#b8c4b0', '#d49a8a', '#c4cfd8']), pw, ph, 0.004, -2.2 + (R() - 0.5) * (1.0 - pw) * 0.9, 1.6 + (R() - 0.5) * (0.72 - ph) * 0.9, ZB + 0.03, (R() - 0.5) * 0.2, 0.001);
    }
    if (hasPoster) frameK(2.0, 1.95, 1.9, 1.0, 21, 'poster');
    else frameK(1.9, 1.85, 0.8, 1.0, 15);
  };

  var boardStation = function (k) {
    var first = k === BOARDS[0];
    box('concrete', '#8a8985', 5.4, 3.0, 0.05, 0.1, 1.55, ZB + 0.025, 0, 0.004);
    // the whiteboard (kit): the page of facts and judgments is written on it (surface board)
    place('board', { w: 3.4, h: 1.45, surface: first ? 'board' : undefined }, 0.45, 1.75, ZB + 0.052, 0);
    // a monitor on a cart (kit screen, surface monitor)
    box('metal', '#4b4f52', 0.7, 0.62, 0.45, -2.0, 0.31, -4.5, 0, 0.012);
    [0.1, 0.31, 0.52].forEach(function (yy) { box('metal', '#6b7074', 0.62, 0.17, 0.01, -2.0, yy, -4.27, 0, 0.003); box('metal', '#aaa', 0.12, 0.012, 0.012, -2.0, yy + 0.04, -4.265, 0, 0.003); });
    place('screen', { w: 0.9, content: 'blank', color: '#8FB4E8', color2: '#F2B56B', surface: first ? 'monitor' : undefined }, -2.0, 0.62, -4.55, 0);
    mug(-1.7, 0.62, -4.4, '#d8d0c0');
    onto('paper', '#d8d0c0', 0.3, 0.05, 0.22, -2.3, 0.62, -4.4, 0.2, 0.004);
    // the facilitator at the board
    place('person', { pose: 'point', seed: 9, target: aim(2.4, -4.5, -62, 1.5, 1.7, ZB) }, 2.4, 0, -4.5, -62);
    // standing floor lamp (kit)
    place('lamp', { variant: 'floor', height: 1.7, power: 1.0 }, 3.25, 0, -4.2, 0);
    lampPos[k] = wp(3.45, 1.5, -3.9);
    stool(2.9, -3.4, 0.65, '#c4a070');
    plant(-3.3, -4.55, 1.5, '#b8a58c');
    box('wood', '#8a6648', 1.5, 0.035, 0.26, -2.1, 2.4, -4.86, 0, 0.008);
    books(-2.8, 2.4175, -4.86, 1.1, 0.3, 0.2);
    [-2.8, -1.5].forEach(function (xx) { box('metal', '#222', 0.02, 0.22, 0.2, xx, 2.28, -4.88, 0, 0.003); });
    rug(0.8, -3.1, 3.0, 1.6, '#3b3f42');
  };

  var modelStation = function (k) {
    var tz = -2.6;
    rug(0, tz, 3.8, 2.4, '#2f3437');
    box('wood', '#b08a60', 2.6, 0.05, 1.3, 0, 0.84, tz, 0, 0.012);
    [[-1.15, -0.5], [1.15, -0.5], [-1.15, 0.5], [1.15, 0.5]].forEach(function (p) { box('metal', '#222', 0.07, 0.82, 0.07, p[0], 0.41, tz + p[1], 0, 0.006); });
    box('metal', '#222', 2.3, 0.05, 0.05, 0, 0.3, tz - 0.5, 0, 0.004); box('metal', '#222', 2.3, 0.05, 0.05, 0, 0.3, tz + 0.5, 0, 0.004);
    // the model: base, roads, blocks, trees
    onto('paper', '#d8d2c2', 2.0, 0.03, 1.05, 0, 0.865, tz, 0, 0.004);
    onto('paper', '#3a3a3c', 2.0, 0.006, 0.09, 0, 0.895, tz + 0.05, 0, 0.001);
    onto('paper', '#3a3a3c', 0.09, 0.006, 1.05, -0.2, 0.895, tz, 0, 0.001);
    for (var i = 0; i < 38; i++) {
      var bx = (R() - 0.5) * 1.85, bz = (R() - 0.5) * 0.92;
      if (Math.abs(bx + 0.2) < 0.1 || Math.abs(bz - 0.05) < 0.08) continue;
      var w = rr(0.07, 0.2), d = rr(0.07, 0.18), h = rr(0.04, 0.12) + (Math.abs(bx) < 0.5 ? rr(0, 0.26) : 0);
      onto(R() < 0.8 ? 'paper' : 'wood', pick(['#ebe6da', '#d8d2c2', '#c8c0b0', '#e0d8c8', '#c9a97c']), w, h, d, bx, 0.895, tz + bz, R() < 0.3 ? 0.2 : 0, 0.003);
    }
    for (i = 0; i < 16; i++) {
      var tx = 0.5 + R() * 0.45, tzz = (R() - 0.5) * 0.9;
      put('paint', cylG(0.0, 0.025, 0.07, 6), pick(['#5b7a48', '#4a6a3c']), tx, 0.93, tz + tzz);
    }
    // linear pendant (kit)
    place('lamp', { variant: 'pendant', height: H, drop: H - 2.55, power: 1.6 }, 0, 0, tz, 0);
    lampPos[k] = wp(0, 2.3, tz + 0.1);
    stool(-0.6, tz + 1.35, 0.62, '#2b2b2e'); stool(0.5, tz + 1.4, 0.62, '#c4a070');
    place('person', { pose: 'stand', seed: 6 }, 1.85, 0, tz + 0.1, -72);
    if (k === MODELS[0]) {
      // sticky notes on the wall (the chain of whys) and three places on the model (what the causes touch)
      var st = place('sticky', { n: 12, cols: 4, size: 0.13, seed: 5 }, 0.5, 2.3, ZB + 0.002, 0);
      pto('whys', st, [0, 0, 0.02], 0.4); pto('guide', st, [0, -0.45, 0.02], 0.3);
      pt('cause.trigger', -0.75, 0.97, tz - 0.25, 0.3); pt('cause.amplify', 0.05, 1.1, tz + 0.05, 0.35); pt('cause.gap', 0.65, 0.95, tz + 0.3, 0.3);
    }
    // wall side: plan chest, pegboard, shelf with boxes, rolled drawings
    box('wood', '#6b4f38', 1.3, 0.8, 0.8, -2.1, 0.4, -4.55, 0, 0.012);
    for (i = 0; i < 5; i++) box('wood', '#7d5d42', 1.22, 0.12, 0.01, -2.1, 0.12 + i * 0.15, -4.15, 0, 0.003);
    onto('paper', '#4a7a5a', 0.9, 0.006, 0.6, -2.1, 0.8, -4.55, 0.05, 0.001);
    onto('metal', '#bbb', 0.4, 0.004, 0.03, -2.0, 0.806, -4.4, 0.05, 0.001);
    box('wood', '#9a7a58', 1.5, 1.1, 0.03, -2.3, 1.7, ZB + 0.016, 0, 0.004);
    for (i = 0; i < 12; i++) {
      var hx = -2.9 + (i % 6) * 0.22 + 0.1, hy = 1.4 + Math.floor(i / 6) * 0.45;
      var tool = pick([[0.03, 0.2], [0.05, 0.14], [0.02, 0.26], [0.08, 0.1]]);
      box('metal', pick(['#2a2a2a', '#9a9a9c', '#b04a2a']), tool[0], tool[1], 0.02, hx, hy, ZB + 0.05, 0, 0.003);
    }
    box('wood', '#8a6648', 1.6, 0.035, 0.3, 0.6, 1.6, -4.84, 0, 0.008);
    for (i = 0; i < 6; i++) onto('paper', pick(['#e0d8c8', '#d0c8b8', '#ebe6da']), 0.2 + R() * 0.1, 0.14 + R() * 0.08, 0.2, -0.05 + i * 0.28, 1.6175, -4.84, (R() - 0.5) * 0.1, 0.006);
    cyl('metal', '#3a3a3e', 0.14, 0.5, 2.0, 0.25, -4.45, 18);
    for (i = 0; i < 7; i++) cyl('paper', '#e8e2d2', 0.022, 0.8, 1.93 + R() * 0.14, 0.62, -4.45 + (R() - 0.5) * 0.1, 10, (R() - 0.5) * 0.12, 0, (R() - 0.5) * 0.12);
    plant(2.6, -4.4, 1.0, '#8a8f92');
  };

  var readStation = function (k) {
    var wx0 = -0.8, wx1 = 2.0;
    openings.push({ x0: X0(k) + wx0, x1: X0(k) + wx1, y0: 0.45, y1: 3.0 });
    // the window (kit, view: clear glass so the city shows through the opening)
    place('window', { w: wx1 - wx0, h: 2.55, cols: 4, rows: 3, view: true }, (wx0 + wx1) / 2, 0.45, ZB, 0);
    // sticky notes on the glass: the actions the group settled on
    if (k === READS[0]) {
      var sg = place('sticky', { n: 9, cols: 3, size: 0.17, seed: 8 }, 0.25, 1.72, ZB + 0.022, 0);
      [['actions.h', 0, 0.36], ['actions.1', -0.2, 0.2], ['actions.2', 0.2, 0], ['actions.3', 0, -0.2], ['actions.b', -0.2, -0.36]].forEach(function (q) { pto(q[0], sg, [q[1], q[2], 0.02], 0.2); });
    }
    // curtains
    [[wx0 - 0.75, 0.9], [wx1 - 0.1, 0.9]].forEach(function (c, j) {
      for (var i = 0; i < 7; i++) box('fabric', j ? '#a99a84' : '#9d8f7a', 0.13, 3.45, 0.06, c[0] + i * 0.12 + j * 0.1, 1.77, ZB + 0.15 + (i % 2) * 0.05, 0, 0.02);
    });
    box('metal', '#222', 4.0, 0.025, 0.025, 0.6, 3.55, ZB + 0.15, 0, 0.004);
    // armchair at an angle
    rug(0.6, -3.5, 3.0, 2.0, '#6a5646');
    push(0.9, 0, -3.7, -0.4);
    box('fabric', '#5a6a60', 0.86, 0.2, 0.8, 0, 0.36, 0, 0, 0.06);
    box('fabric', '#677569', 0.78, 0.1, 0.62, 0, 0.5, 0.06, 0, 0.04);
    box('fabric', '#5a6a60', 0.88, 0.62, 0.2, 0, 0.7, -0.35, 0, 0.06, -0.18);
    box('fabric', '#5a6a60', 0.16, 0.3, 0.78, -0.44, 0.58, 0, 0, 0.05);
    box('fabric', '#5a6a60', 0.16, 0.3, 0.78, 0.44, 0.58, 0, 0, 0.05);
    [[-0.38, -0.32], [0.38, -0.32], [-0.38, 0.32], [0.38, 0.32]].forEach(function (p) { rod('wood', '#7a5538', [p[0], 0.2, p[1]], [p[0] * 1.08, 0, p[1] * 1.1], 0.025, 0.014, 6); });
    box('fabric', '#c9a56a', 0.34, 0.34, 0.1, 0.22, 0.74, -0.2, 0.3, 0.04, -0.3);
    pop();
    // standing lamp (kit) beside the window
    place('lamp', { variant: 'floor', height: 1.8, power: 1.2 }, -1.5, 0, -4.2, 0);
    lampPos[k] = wp(-1.3, 1.5, -3.8);
    // bookshelf
    var sx = -2.6;
    box('wood', '#6b4a32', 0.04, 2.3, 0.32, sx - 0.6, 1.15, -4.84, 0, 0.006); box('wood', '#6b4a32', 0.04, 2.3, 0.32, sx + 0.6, 1.15, -4.84, 0, 0.006);
    for (var i = 0; i < 6; i++) {
      var yy = 0.1 + i * 0.44;
      box('wood', '#6b4a32', 1.2, 0.03, 0.32, sx, yy, -4.84, 0, 0.006);
      if (i < 5) books(sx - 0.56, yy + 0.015, -4.84, 1.12, 0.3 + (i % 2) * 0.04, 0.24);
    }
    box('wood', '#6b4a32', 1.2, 0.02, 0.02, sx, 1.1, -4.98, 0, 0.002);
    // side table
    cyl('wood', '#9a7a58', 0.28, 0.035, 2.2, 0.56, -3.8, 24);
    rod('metal', '#222', [2.2, 0.0, -3.8], [2.2, 0.55, -3.8], 0.02, 0.02, 8);
    cyl('metal', '#222', 0.16, 0.02, 2.2, 0.01, -3.8, 16);
    onto('paper', '#2f4a5e', 0.2, 0.03, 0.28, 2.15, 0.58, -3.8, 0.4, 0.004);
    onto('paper', '#c9a24a', 0.19, 0.025, 0.27, 2.15, 0.61, -3.8, 0.3, 0.004);
    mug(2.3, 0.58, -3.72, '#d8d0c0');
    plant(2.55, -4.55, 1.7, '#8a7a68');
    frameK(-1.45, 2.8, 0.8, 0.62, 14);
    // cool light from the window
    var wl = new THREE.PointLight(0x7da2e8, 0.9, 9, 1.6);
    wl.position.set(X0(k) + 0.6, 1.9, ZB - 0.6); S.add(wl);
    // city backdrop outside
    var city = canvasTex(2048, 1024, function (g, w, h) {
      var sky = g.createLinearGradient(0, 0, 0, h * 0.9);
      sky.addColorStop(0, '#0b1230'); sky.addColorStop(0.45, '#26335e'); sky.addColorStop(0.75, '#8a5a6a'); sky.addColorStop(1, '#e09a60');
      g.fillStyle = sky; g.fillRect(0, 0, w, h);
      var layers = [['#2a2f55', 0.62, 0.7, 36, 0.05], ['#1c2144', 0.68, 0.8, 30, 0.08], ['#10142e', 0.74, 0.9, 24, 0.14]];
      layers.forEach(function (L) {
        var x = -20;
        while (x < w) {
          var bw = rr(30, 90), bh = rr(0.06, 0.26 + (L[1] - 0.6)) * h * (L[2] > 0.85 ? 1.0 : 0.8), top = h * 0.9 - bh * (L[2] > 0.8 ? 1.1 : 0.9) - (L[1] - 0.6) * h * 0.2;
          g.fillStyle = L[0]; g.fillRect(x, top, bw, h);
          for (var wy = top + 8; wy < h * 0.9; wy += 11) for (var wx = x + 5; wx < x + bw - 6; wx += 9) {
            if (R() < L[4] + 0.04) { g.fillStyle = R() < 0.8 ? 'rgba(255,214,140,' + rr(0.5, 0.95).toFixed(2) + ')' : 'rgba(170,205,255,0.8)'; g.fillRect(wx, wy, 4, 5); }
          }
          x += bw + rr(0, 8);
        }
      });
      g.fillStyle = '#0a0c1c'; g.fillRect(0, h * 0.88, w, h * 0.12);
      for (var i = 0; i < 90; i++) {
        var gx = R() * w, gy = h * (0.84 + R() * 0.12), gr = g.createRadialGradient(gx, gy, 0, gx, gy, rr(5, 14));
        var cl = pick(['255,200,120', '255,120,90', '140,190,255']);
        gr.addColorStop(0, 'rgba(' + cl + ',.8)'); gr.addColorStop(1, 'rgba(' + cl + ',0)');  // lint: opaque
        g.fillStyle = gr; g.fillRect(gx - 16, gy - 16, 32, 32);
      }
    });
    city.wrapS = city.wrapT = THREE.ClampToEdgeWrapping;
    var back = new THREE.Mesh(new THREE.PlaneGeometry(26, 13), new THREE.MeshBasicMaterial({ map: city, fog: false, color: 0xbfc4d8 }));
    back.position.set(X0(k) + 0.6, 3.6, ZB - 9); S.add(back);
  };

  // ---------- gaps and ends ----------
  var tallShelf = function (x, z, ry, w) {
    push(x, 0, z, ry);
    box('wood', '#6b4a32', 0.04, 2.2, 0.34, -w / 2, 1.1, 0, 0, 0.006); box('wood', '#6b4a32', 0.04, 2.2, 0.34, w / 2, 1.1, 0, 0, 0.006);
    for (var i = 0; i < 6; i++) {
      var yy = 0.06 + i * 0.42;
      box('wood', '#6b4a32', w, 0.03, 0.34, 0, yy, 0, 0, 0.006);
      if (i < 5) { if (R() < 0.75) books(-w / 2 + 0.04, yy + 0.015, 0, w - 0.08, 0.3 + (i % 3) * 0.03, 0.26); else { onto('paper', pick(BOOKC), 0.3, 0.2, 0.25, -0.2 + R() * 0.4, yy + 0.015, 0, 0.2, 0.01); plant(w / 2 - 0.2, 0, 0.0001, '#888'); } }
    }
    box('wood', '#5a3f2a', w, 0.02, 0.02, 0, 1.1, -0.15, 0, 0.002);
    pop();
  };
  var gapDecor = function (x, j) {
    var t = j % 3;
    if (t === 0) { tallShelf(x - 0.8, ZB + 0.19, 0, 1.3); plant(x + 0.3, -4.5, 1.9, '#b8a58c'); }
    else if (t === 1) {
      frameK(x - 0.6, 1.9, 0.8, 1.0, 11); frameK(x + 0.3, 1.95, 1.15, 0.8, 12);
      box('wood', '#8a6648', 1.8, 0.05, 0.4, x, 0.45, -4.78, 0, 0.012); box('metal', '#222', 0.04, 0.42, 0.04, x - 0.8, 0.21, -4.78, 0, 0.004); box('metal', '#222', 0.04, 0.42, 0.04, x + 0.8, 0.21, -4.78, 0, 0.004);
      onto('fabric', '#8a7a68', 0.5, 0.1, 0.34, x - 0.4, 0.475, -4.78, 0.1, 0.04);
      plant(x + 1.1, -4.6, 1.2, '#8a8f92');
    } else {
      box('wood', '#8a7254', 1.8, 0.8, 0.42, x, 0.4, -4.76, 0, 0.012);
      for (var i = 0; i < 3; i++) { box('wood', '#9a8264', 0.58, 0.7, 0.012, x - 0.6 + i * 0.6, 0.4, -4.54, 0, 0.003); box('metal', '#222', 0.012, 0.12, 0.014, x - 0.4 + i * 0.6, 0.4, -4.53, 0, 0.003); }
      onto('ceramic', '#e0d8c8', 0.18, 0.28, 0.18, x - 0.5, 0.8, -4.76, 0, 0.04); onto('paper', '#2f4a5e', 0.3, 0.04, 0.22, x + 0.2, 0.8, -4.76, 0.15, 0.004);
      frameK(x, 1.8, 1.4, 0.95, 13);
      plant(x + 1.2, -4.5, 1.6, '#b0a08a');
    }
  };

  // ---------- build ----------
  var DESKS = [], BOARDS = [], MODELS = [], READS = [];
  for (var q0 = 0; q0 < NS; q0++) { var t0 = typeOf(q0); if (t0 === 'desk') DESKS.push(q0); else if (t0 === 'board') BOARDS.push(q0); else if (t0 === 'model') MODELS.push(q0); else READS.push(q0); }
  shell();
  for (var k = 0; k < NS; k++) {
    FM = new THREE.Matrix4(); FS = [];
    push(X0(k), 0, 0, 0);
    var ty = typeOf(k);
    if (ty === 'desk') deskStation(k); else if (ty === 'board') boardStation(k); else if (ty === 'model') modelStation(k); else readStation(k);
    pop();
    if (k < NS - 1) { push(X0(k) + SP / 2, 0, 0, 0); gapDecor(0, k); pop(); }
  }
  FM = new THREE.Matrix4();
  // ends: a shelf wall at the left, a door at the right
  push(-3.0, 0, 0, 0); tallShelf(0, ZB + 0.19, 0, 1.3); pop();
  box('wood', '#6b4a32', 1.0, 2.2, 0.05, X_MAX - 0.1, 1.1, 1.2, 0, 0.01, 0, 0);
  FM = new THREE.Matrix4();
  rug(X0(0) - 1.0, 1.5, 2.2, 1.4, '#4a3a30');
  // simple low sofa at the right end of the room
  push(X_MAX - 1.3, 0, -3.8, 0.0);
  box('fabric', '#6a5a4c', 2.0, 0.28, 0.85, 0, 0.3, 0, 0, 0.06); box('fabric', '#6a5a4c', 2.0, 0.5, 0.2, 0, 0.55, -0.34, 0, 0.06, -0.08);
  box('fabric', '#7a6a58', 0.9, 0.12, 0.65, -0.5, 0.5, 0.06, 0, 0.05); box('fabric', '#7a6a58', 0.9, 0.12, 0.65, 0.5, 0.5, 0.06, 0, 0.05);
  pop();
  FM = new THREE.Matrix4();
  backWall();
  finalize();

  // ---------- lights ----------
  var hemi = new THREE.HemisphereLight(0x4a5a8a, 0x2a1e16, 0.4); S.add(hemi);
  var wash = new THREE.PointLight(0xffd0a0, 0.25, 14, 1.4); wash.position.set(0, 3.0, 0.5); S.add(wash);
  var spot = new THREE.SpotLight(0xffe0bc, 1.3, 16, 0.95, 0.85, 1.2);
  spot.castShadow = true;
  spot.shadow.mapSize.set(2048, 2048);
  spot.shadow.camera.near = 1; spot.shadow.camera.far = 12;
  spot.shadow.bias = -0.0004; spot.shadow.normalBias = 0.025; spot.shadow.radius = 3;
  S.add(spot); S.add(spot.target);
  var pool = [0, 1, 2].map(function () { var l = new THREE.PointLight(0xffa550, 0, 8, 1.6); S.add(l); return l; });

  // ---------- views ----------
  var BOUND = { x0: X_MIN + 0.5, x1: X_MAX - 0.5, y0: 0.5, y1: H - 0.45, z1: ZF - 0.4 };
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
  var MID = (NS - 1) * SP / 2;
  var view = function (at) {
    var s;
    // a slide on a surface (book, board, monitor, poster): the engine's own shot, face on and filling the frame
    if (at && at.surface && at.auto) return Object.assign({}, at.auto, { surface: at.surface });
    // callouts (data-at): the engine frames the pins' bounding sphere; this view only gives the angle and a distance that
    // keeps the camera inside the room, and carries the points so the shot stays ours
    if (at && at.points && at.frame && !at.surface) {
      var fr = at.frame, dz = DET[typeOf(Math.max(0, Math.min(at.zone, NS - 1)))];
      dz = dz[at.slot % dz.length];
      var hi = fr.y > 1.8;     // on the wall above the furniture: nearly face on
      return fit({ x: fr.x, y: fr.y, z: fr.z, d: Math.max(hi ? 1.9 : 2.4, fr.r / 0.21), yaw: hi ? -12 : dz.yaw, pitch: hi ? 4 : dz.p, fx: 0.6, points: at.points });
    }
    if (!at || at.kind === 'cover') {
      // calm left third: look at the model table from the side, so the left of the frame is floor and rug
      var mz = -1; for (var q = 0; q < NS; q++) if (typeOf(q) === 'model') { mz = q; break; }
      if (mz < 0) mz = Math.min(2, NS - 1);
      s = { x: X0(mz) + 0.3, y: 0.9, z: -2.6, d: 6.2, yaw: -14, pitch: 24, fx: 0.76 };
    }
    else if (at.kind === 'end') s = { x: X0(NS - 1) + 1.0, y: 1.0, z: -3.6, d: 6.5, yaw: 12, pitch: 18, fx: 0.76 };
    else if (at.zone < 0) s = { x: MID, y: 1.2, z: -3.6, d: 6, yaw: -12, pitch: 8, fx: 0.72 };
    else {
      var z = Math.min(at.zone, NS - 1), list = DET[typeOf(z)], dv = list[at.slot % list.length];
      s = { x: X0(z) + dv.tx, y: dv.ty, z: dv.tz, d: dv.d, yaw: dv.yaw, pitch: dv.p, fx: 0.72 };
    }
    s = fit(s);
    // what the page is about: the station's landmark at the look-at point, about a quarter of the frame
    s.subject = { x: s.x, y: s.y, z: s.z, r: 0.25 * s.d };
    return s;
  };

  // A walk: the look-at point slides along the room, the camera stays a few metres out and inside the box.
  var smooth = function (x) { return x * x * (3 - 2 * x); };
  var travel = function (a, b, t) {
    var e = smooth(t), g = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
    var yb = b.yaw; while (yb - a.yaw > 180) yb -= 360; while (yb - a.yaw < -180) yb += 360;
    var d = Math.exp(Math.log(a.d) + (Math.log(b.d) - Math.log(a.d)) * e) + Math.sin(Math.PI * e) * Math.min(g * 0.16, 2.4);
    return fit({
      x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, z: a.z + (b.z - a.z) * e, d: d,
      yaw: a.yaw + (yb - a.yaw) * e, pitch: a.pitch + (b.pitch - a.pitch) * e, fx: a.fx + (b.fx - a.fx) * e
    });
  };

  var sx = 0, lampBase = 0;
  var tick = function (dt, time, cam) {
    var cx = cam.x, wide = Math.max(0, Math.min(0.7, (cam.d - 6) / 7));
    sx = cx;   // the shadow light rides with the camera's look-at point; no lag of its own, so nothing creeps at rest
    spot.position.set(sx + 1.2, H - 0.25, -1.2);
    spot.target.position.set(sx, 0.7, -3.6);
    for (var j = 0; j < 3; j++) {
      var best = -1, bd = 1e9;
      for (var q = j; q < NS; q += 3) { var dd = Math.abs(cx - X0(q)); if (dd < bd) { bd = dd; best = q; } }
      var l = pool[j];
      if (best < 0 || !lampPos[best]) { l.intensity = 0; continue; }
      var w = Math.max(0, 1 - bd / (1.2 * SP)); w = w * w * (3 - 2 * w);
      l.position.copy(lampPos[best]);
      l.intensity = 2.6 * Math.max(w, wide * (best === Math.round(cx / SP) ? 1 : 0.6));
    }
    return false;
  };

  return { view: view, travel: travel, tick: tick };
};
