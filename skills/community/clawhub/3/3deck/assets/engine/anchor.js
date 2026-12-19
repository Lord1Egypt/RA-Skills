/* 3deck anchors: slide content that lives in the 3D world.
 *
 * Two ways to belong to the scene, both real DOM text (selectable, crisp, counted by the text check):
 *
 *   data-on="<surface>"  the words are displayed BY the object: a painting, a book page, a monitor, a nameplate.
 *     The scene registers api.surface(name, object3D, {w, h, kind, tone, reveal, offset}). Each frame the surface's
 *     corners are projected to the screen, the homography from the element's content box to that quad is solved and
 *     written as a CSS matrix3d. The content is fitted to the surface (see fitItem).
 *
 *   data-at="<point>"    the words DESCRIBE the object: a drain grate, a downpipe, a bee on a flower.
 *     The scene registers api.point(name, vec3 | object3D, {r, at}). The element is laid out in screen space beside
 *     the projected point (a plain 2D translate), with a thin leader line ending in a ring on the point.
 *
 * Loaded before stage.js. stage.js calls window.D3ANCHOR(api) once, before the scene runs; it
 *   - adds api.surface, api.point, api.surfaces, api.points and api.onFrame (per-frame callbacks),
 *   - sets api.at[k].surface / api.at[k].points for slides that carry data-on / data-at elements,
 *   - returns view(at, sceneView): the camera state for such a slide (the engine's own, unless the scene returns a
 *     state carrying `surface` / `points` to take over).
 * If WebGL or the scene fails, stage.js never calls it and the elements stay flat cards.
 */
(function () {
  'use strict';
  var FILL = 0.76;      // a surface fills this share of the frame (height, or width for wide surfaces)
  var MARGIN = 0.04;    // content sits this far inside the surface edge (share of the surface)
  var FRAME = 0.6;      // callout slides: the points sit within this share of half the frame; the rest is for labels
  var GAP = 56;         // callout: distance from the point to the label's near edge (stage px)
  var CALL_M = 14;      // callout: clear margin kept to other labels, the slide title and surfaces (stage px)
  var CALL_H = 150, CALL_WMAX = 440;   // callout: a label taller than CALL_H is widened, up to CALL_WMAX (stage px)
  var CAP = 2;          // fitted content is never scaled beyond this many times its authored size (at 720p)
  var WMIN = 260, WMAX = 1400, GAPF = 0.07;   // reflow range (element px) and the gutter of a spread, as a share of the width
  var READ = 14;        // warn when the smallest settled text would be under this many px on a 720 px high screen
  var PROMOTE = 16;     // a page whose text would come out under this many px is offered the whole spread
  // A carrier page is shot in its surroundings, not as a full-frame close-up: the surface fills CTX.fill of the frame (more
  // only when the smallest text would come out under GOAL px, up to CTX.max), seen CTX.yaw degrees off its face and a little
  // off centre so the world beside it shows. The side and distance are chosen so nothing opaque stands between the face and
  // the camera. api.surface(name, obj, {shot: {fill, max, yaw, pitch, eye, fx, below, keep, with}}) overrides any of these for one surface
  // (max: the most of the frame it may take to make small text read; below: words in the sky sit this share of their height above the aim;
  // keep: words on the floor keep this world point, the top of the thing behind them, in the frame; with: spheres [x, y, z, r]
  // of the things the page is about, one of which stays in the picture beside the words).
  var CTX = { fill: 0.5, max: 0.8, yaw: 12, pitch: 3, fx: 0.06 };
  var GOAL = 16;
  var FACEMAX = 0.45;    // a carrier shot that comes closer than wished keeps its face under this share of the frame
  // A face that lies on the floor or the ground (words printed on it) is read the way a person reads a floor marking: standing
  // at the foot of the words, looking down at LIE degrees. Its text reads smaller by the sine of that angle, and the fit counts it.
  // A face within about 20 degrees of level counts as lying; a book on a lectern does not.
  var LIE = 50;
  var AMB = 0.035;      // a carrier shows its page whenever it is in view and covers at least this share of the frame
  var SKIN = { frame: 'paper', book: 'page', paper: 'page', board: 'board', screen: 'screen', plaque: 'plaque', sign: 'plaque', floor: 'floor', sky: 'sky' };
  var TONE = { screen: 'dark' };      // what a surface of this kind is when its colour cannot be read

  var sst = function (a, b, x) { x = (x - a) / (b - a); x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); };
  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  var num = function (x) { return String(+x.toPrecision(9)); };

  // ---------- projective maths ----------
  // Solve A·x = b (n×n) by Gaussian elimination with partial pivoting. A is row arrays, modified in place.
  function solve(A, b) {
    var n = b.length, i, j, k;
    for (i = 0; i < n; i++) {
      var p = i;
      for (j = i + 1; j < n; j++) if (Math.abs(A[j][i]) > Math.abs(A[p][i])) p = j;
      if (Math.abs(A[p][i]) < 1e-12) return null;
      var t = A[i]; A[i] = A[p]; A[p] = t; t = b[i]; b[i] = b[p]; b[p] = t;
      for (j = i + 1; j < n; j++) {
        var f = A[j][i] / A[i][i];
        if (!f) continue;
        for (k = i; k < n; k++) A[j][k] -= f * A[i][k];
        b[j] -= f * b[i];
      }
    }
    var x = new Array(n);
    for (i = n - 1; i >= 0; i--) {
      var s = b[i];
      for (j = i + 1; j < n; j++) s -= A[i][j] * x[j];
      x[i] = s / A[i][i];
    }
    return x;
  }
  // The 3×3 homography (row-major, h33 = 1) taking the unit square (0,0) (1,0) (1,1) (0,1) to the quad q = [x0,y0, … x3,y3].
  function squareToQuad(q) {
    var sq = [0, 0, 1, 0, 1, 1, 0, 1], A = [], b = [], k;
    for (k = 0; k < 4; k++) {
      var u = sq[2 * k], v = sq[2 * k + 1], X = q[2 * k], Y = q[2 * k + 1];
      A.push([u, v, 1, 0, 0, 0, -u * X, -v * X]); b.push(X);
      A.push([0, 0, 0, u, v, 1, -u * Y, -v * Y]); b.push(Y);
    }
    var h = solve(A, b);
    return h ? [h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1] : null;
  }
  function mul3(a, b) {
    var c = new Array(9);
    for (var r = 0; r < 3; r++) for (var s = 0; s < 3; s++) c[3 * r + s] = a[3 * r] * b[s] + a[3 * r + 1] * b[3 + s] + a[3 * r + 2] * b[6 + s];
    return c;
  }
  // 3×3 homography (row-major) as a CSS matrix3d (column-major 4×4; the plane stays at z = 0)
  function css3d(T) {
    var n = T[8];
    var m = [T[0], T[3], 0, T[6], T[1], T[4], 0, T[7], 0, 0, 1, 0, T[2], T[5], 0, T[8]];
    return 'matrix3d(' + m.map(function (x) { return num(x / n); }).join(',') + ')';
  }

  window.D3ANCHOR = function (api) {
    var THREE = api.THREE, cam = api.camera, deck = window.deck, root = document.documentElement;
    var stage = document.getElementById('stage');
    if (!deck || !stage) return null;
    var reduceMQ = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
    var surfaces = {}, points = {}, virt = {}, items = [], calls = [], warned = {};
    var warn = function (key, msg) { if (!warned[key]) { warned[key] = 1; console.warn('[3deck] ' + msg); } };
    var V3 = THREE.Vector3;
    var ZERO = new V3(), UP = new V3(0, 1, 0);
    // framing works in the stage's own frame (stage.js api.frame: the 16:9 frustum the camera maps onto the stage), not the
    // window's: a 4:3 or 21:9 window shows the same shot with more scene around it, so shots are worked out once for all
    var FR = api.frame || { fov: cam.fov, aspect: 16 / 9 }, TANF = Math.tan(FR.fov * Math.PI / 360);
    var tanH = function () { return TANF; };
    var still = function () { return root.classList.contains('d3-still') || (reduceMQ && reduceMQ.matches); };

    // ---------- scene API ----------
    api.surfaces = surfaces;
    api.points = points;
    api.onFrame = [];
    api.surface = function (name, obj, o) {
      o = o || {};
      if (!name || !obj || !obj.isObject3D) { console.warn('[3deck] api.surface(name, object3D, opts): bad arguments'); return null; }
      if (surfaces[name]) warn('dup:' + name, 'surface "' + name + '" registered twice; the later one wins');
      delete virt[name.replace(/\.[LR]$/, '')];
      return (surfaces[name] = {
        name: name, obj: obj, w: o.w > 0 ? +o.w : 1, h: o.h > 0 ? +o.h : 1, kind: o.kind || '',
        tone: o.tone === 'dark' || o.tone === 'light' ? o.tone : '',
        reveal: typeof o.reveal === 'function' ? o.reveal : null, rv: 0, base: 0, last: -1,
        offset: o.offset && o.offset.length >= 3 ? [+o.offset[0] || 0, +o.offset[1] || 0, +o.offset[2] || 0] : null,
        shot: o.shot && typeof o.shot === 'object' ? o.shot : null,
        shade: !!o.shade   // words painted straight on a mid-tone ground (a lawn): a soft dark patch under them keeps them legible
      });
    };
    // A pin for callouts: a world position, or an object whose world position it follows (opts.at: a local offset).
    api.point = function (name, target, o) {
      o = o || {};
      var isObj = target && target.isObject3D;
      if (!name || !target || (!isObj && target.x == null)) { console.warn('[3deck] api.point(name, vec3 | object3D, opts): bad arguments'); return null; }
      if (points[name]) warn('pdup:' + name, 'point "' + name + '" registered twice; the later one wins');
      return (points[name] = {
        name: name, obj: isObj ? target : null, v: isObj ? null : new V3(target.x, target.y, target.z || 0),
        local: o.at && o.at.length >= 3 ? new V3(o.at[0], o.at[1], o.at[2]) : null,
        r: o.r > 0 ? +o.r : 0.6     // how big the pinned thing is (world units); it frames the shot
      });
    };
    var PW = new V3();
    var pointWorld = function (p, out) {
      if (p.obj) { p.obj.updateWorldMatrix(true, false); return out.copy(p.local || ZERO).applyMatrix4(p.obj.matrixWorld); }
      return out.copy(p.v);
    };
    // data-on="book" with surfaces "book.L" and "book.R" registered: the whole spread
    var spreadOf = function (base) {
      if (virt[base]) return virt[base];
      var L = surfaces[base + '.L'], R = surfaces[base + '.R'];
      if (!L || !R) return null;
      return (virt[base] = { name: base, parts: [L, R], kind: R.kind || 'paper', spread: true, reveal: null, offset: R.offset, tone: R.tone, shot: R.shot });
    };
    var lookup = function (name) { return surfaces[name] || spreadOf(name); };
    var parts = function (s) { return s.parts || [s]; };
    var rvOf = function (s) { var m = 1; parts(s).forEach(function (q) { if (q.reveal) m = Math.min(m, q.rv); }); return m; };
    var withOpen = function (s, f) {     // run f with the surface in its finished state
      var ps = parts(s).filter(function (q) { return q.reveal; });
      ps.forEach(function (q) { try { q.reveal(1); } catch (e) {} });
      var r = f();
      ps.forEach(function (q) { try { q.reveal(q.rv); } catch (e) {} });
      return r;
    };

    // ---------- the flat deck's elements ----------
    var SVGNS = 'http://www.w3.org/2000/svg';
    deck.slides.forEach(function (sl, k) {
      var a = api.at[k];
      [].slice.call(sl.querySelectorAll('[data-on]')).forEach(function (el) {
        items.push({ el: el, slide: sl, k: k, name: el.getAttribute('data-on'), skin: el.getAttribute('data-skin') || '',
          mode: el.getAttribute('data-fit') === 'box' ? 'box' : 'content', state: 0, sm: 1, was: false, key: '', info: null });
        el.classList.add('d3-pre');   // hidden until the first frame has placed it (html.has3d only)
        if (a && !a.surface) a.surface = el.getAttribute('data-on');
      });
      // cue names on the slide (data-cue): those that turn out to be points join the shot like data-at pins (see view)
      if (a) [sl].concat([].slice.call(sl.querySelectorAll('[data-cue]'))).forEach(function (el) {
        (el.getAttribute('data-cue') || '').trim().split(/\s+/).forEach(function (t) {
          var n = t.split(':')[0];
          if (n) { a.cuePts = a.cuePts || []; if (a.cuePts.indexOf(n) < 0) a.cuePts.push(n); }
        });
      });
      var els = [].slice.call(sl.querySelectorAll('[data-at]'));
      if (!els.length) return;
      // Callouts written as a row of cards or a list (div.cols > div[data-at], ul > li[data-at]) keep that layout in the flat
      // deck; in 3D each is lifted out to the slide, in order, just before its wrapper, and the emptied wrapper is hidden.
      // Only a wrapper left with no words of its own is emptied (an arrow between the cards keeps it, and verify names it).
      var wraps = [];
      els.forEach(function (el) {
        if (el.parentElement === sl || el.closest('[data-on]')) return;
        var n = el; while (n.parentElement && n.parentElement !== sl) n = n.parentElement;
        if (wraps.indexOf(n) < 0) wraps.push(n);
      });
      wraps.forEach(function (w) {
        var mine = [].slice.call(w.querySelectorAll('[data-at]'));
        if (mine.some(function (e) { return e.querySelector('[data-at]'); })) return;
        var rest = w.cloneNode(true);
        [].slice.call(rest.querySelectorAll('[data-at]')).forEach(function (e) { e.remove(); });
        if (rest.textContent.trim()) return;
        mine.forEach(function (e) { sl.insertBefore(document.createTextNode(' '), w); sl.insertBefore(e, w); });
        w.setAttribute('data-3deck-lifted', '');
        w.style.display = 'none';
      });
      var svg = document.createElementNS(SVGNS, 'svg');   // the leader lines of this slide, in stage px
      svg.setAttribute('class', 'd3-leaders'); svg.setAttribute('data-3deck', ''); svg.setAttribute('aria-hidden', 'true');
      svg.setAttribute('width', '1280'); svg.setAttribute('height', '720');
      sl.appendChild(svg);
      els.forEach(function (el) {
        var c = { el: el, slide: sl, k: k, name: el.getAttribute('data-at'), side: el.getAttribute('data-side') || '', cur: '',
          state: 0, sm: 1, was: false, key: '', info: null, svg: svg };
        calls.push(c);
        el.classList.add('d3-pre');
        if (a) { if (!a.points) a.points = []; if (a.points.indexOf(c.name) < 0) a.points.push(c.name); }
      });
    });
    var topOf = function (it) { var n = it.el; while (n.parentNode && n.parentNode !== it.slide) n = n.parentNode; return n; };
    var firstItem = function (k) { for (var i = 0; i < items.length; i++) if (items[i].k === k) return items[i]; return null; };

    // Which side of the surface is lit: 'light' or 'dark'. The scene may say (opts.tone); otherwise a ray is cast at the face
    // and its colour read (texture, vertex colour or material); otherwise the kind decides.
    var RC = new THREE.Raycaster(), TC = new THREE.Color(), PX = null;
    var lum = function (c) { return 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b; };
    var sniffTone = function (s) {
      var r = parts(s)[parts(s).length - 1];
      if (r.tone) return r.tone;
      return withOpen(s, function () { return sniffRay(s, r); });
    };
    var sniffRay = function (s, r) {
      try {
        api.scene.updateMatrixWorld(true);
        var g = geom(r), f = new V3(), org = new V3();
        var d = 0.05 * Math.min(g.ww, g.hw);
        org.copy(N).multiplyScalar(d).add(C);
        f.copy(N).negate();
        RC.set(org, f); RC.far = d * 4; RC.camera = cam;
        var hits = RC.intersectObjects(api.scene.children, true);
        for (var i = 0; i < hits.length; i++) {
          var h = hits[i], o = h.object;
          if (!o.isMesh || !o.material) continue;
          var m = Array.isArray(o.material) ? o.material[(h.face && h.face.materialIndex) || 0] : o.material;
          if (!m || (m.transparent && m.opacity < 0.5)) continue;
          TC.setRGB(1, 1, 1);
          var col = o.geometry && o.geometry.attributes && o.geometry.attributes.color;
          if (col && h.face) {
            var a = col.getX(h.face.a) + col.getX(h.face.b) + col.getX(h.face.c), b = col.getY(h.face.a) + col.getY(h.face.b) + col.getY(h.face.c), c2 = col.getZ(h.face.a) + col.getZ(h.face.b) + col.getZ(h.face.c);
            TC.setRGB(a / 3, b / 3, c2 / 3);
            if (m.color && m.vertexColors) TC.multiply(m.color);
          } else if (m.color) TC.copy(m.color);
          if (m.map && m.map.image && h.uv) {
            try {
              if (!PX) { PX = document.createElement('canvas'); PX.width = PX.height = 1; }
              var im = m.map.image, iw = im.width || im.videoWidth, ih = im.height || im.videoHeight;
              var cx = PX.getContext('2d', { willReadFrequently: true });
              var sw = Math.max(1, Math.round(iw * 0.5)), sh = Math.max(1, Math.round(ih * 0.5));
              cx.drawImage(im, clamp(h.uv.x * iw - sw / 2, 0, iw - sw), clamp((1 - h.uv.y) * ih - sh / 2, 0, ih - sh), sw, sh, 0, 0, 1, 1);
              var px = cx.getImageData(0, 0, 1, 1).data;
              TC.multiply(new THREE.Color(px[0] / 255, px[1] / 255, px[2] / 255));
            } catch (e) {}
          }
          if (m.emissive && m.emissiveIntensity) TC.r += m.emissive.r * m.emissiveIntensity, TC.g += m.emissive.g * m.emissiveIntensity, TC.b += m.emissive.b * m.emissiveIntensity;
          return lum(TC) > 0.42 ? 'light' : 'dark';
        }
      } catch (e) {}
      return TONE[s.kind] || 'light';
    };

    var resolve = function (it) {
      if (it.state) return it.state > 0;
      var s = lookup(it.name);
      if (!s) {
        it.state = -1; it.el.classList.remove('d3-pre');
        warn('miss:' + it.name, 'slide ' + (it.k + 1) + ' has data-on="' + it.name + '" but the scene registered no such surface; it stays a flat card');
        return false;
      }
      it.state = 1; it.s = it.s0 = s;
      var el = it.el;
      // glass panels inside the element: the ones that blur what is behind them
      [].slice.call(el.querySelectorAll('*')).forEach(function (n) {
        var cs = getComputedStyle(n), bf = cs.backdropFilter || cs.webkitBackdropFilter;
        if (bf && bf !== 'none') n.classList.add('d3-glass');
      });
      it.skinName = it.skin || SKIN[s.kind] || '';
      el.classList.add('d3-anch');
      if (it.skinName) el.classList.add('d3-skin-' + it.skinName);
      el.classList.add('d3-tone-' + sniffTone(s));
      el.classList.toggle('d3-shaded', !!s.shade);
      var n = topOf(it);
      n.classList.add('d3-anc');
      it.slide.classList.add('d3-hasanch');
      it.slide.classList.add('d3-amb');    // the carrier stays in the world when its slide is off (anchor.css)
      if (n !== el) warn('nest:' + it.k + it.name, 'slide ' + (it.k + 1) + ': data-on="' + it.name + '" is nested; put it directly in the <section> so no parent clips or animates it');
      return true;
    };
    var resolveCall = function (c) {
      if (c.state) return c.state > 0;
      var p = points[c.name];
      if (!p) {
        c.state = -1; c.el.classList.remove('d3-pre');
        warn('pmiss:' + c.name, 'slide ' + (c.k + 1) + ' has data-at="' + c.name + '" but the scene registered no such point; it stays a flat card');
        return false;
      }
      c.state = 1; c.p = p;
      c.el.classList.add('d3-call');
      var n = topOf(c);
      n.classList.add('d3-anc');
      c.slide.classList.add('d3-hasanch');
      if (n !== c.el) warn('nest:' + c.k + c.name, 'slide ' + (c.k + 1) + ': data-at="' + c.name + '" is nested; put it directly in the <section>');
      var g = document.createElementNS(SVGNS, 'g');
      g.innerHTML = '<line></line><circle class="ring"></circle><circle class="dot"></circle>';
      c.svg.appendChild(g); c.g = g; c.ln = g.firstChild; c.ring = g.childNodes[1]; c.dot = g.childNodes[2];
      // a label folded into a tall column (a name column beside the text, a long line at 300 px) is widened until it is
      // at most CALL_H tall or CALL_WMAX wide; only the default width is touched. A width the author set is kept: the
      // default cap would otherwise squeeze it (max-width wins over width), folding a wide list into a tall column
      var cs = getComputedStyle(c.el);
      // a row (number | text | note, a flex line) squeezed into a label folds every column into a narrow stack of
      // two or three words each; once it takes more than one line, it is laid out as a block instead: the text runs
      // the full width and the note goes under it (anchor.css .d3-call-stack). A row that fits on one line stays a row
      if (/flex/.test(cs.display) && !/column/.test(cs.flexDirection)) {
        var lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.4;
        var inner = c.el.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
        if (inner > lh * 1.5) { c.el.classList.add('d3-call-stack'); cs = getComputedStyle(c.el); }
      }
      if (cs.maxWidth === '300px' && c.el.style.width) c.el.style.setProperty('max-width', 'none');
      else if (cs.maxWidth === '300px' && c.el.offsetHeight > CALL_H) {
        for (var w = 340; w <= CALL_WMAX && c.el.offsetHeight > CALL_H; w += 40) c.el.style.setProperty('max-width', w + 'px');
      }
      c.eff = minFont(c.el);
      if (c.eff < READ) warn('csmall:' + c.k + c.name, 'slide ' + (c.k + 1) + ': the callout "' + c.name + '" has text of ' + c.eff + ' px (limit ' + READ + ')');
      return true;
    };
    var minFont = function (el) {
      var min = 1e9;
      [el].concat([].slice.call(el.querySelectorAll('*'))).forEach(function (n) {
        for (var c = n.firstChild; c; c = c.nextSibling) {
          if (c.nodeType === 3 && c.nodeValue.trim()) { min = Math.min(min, parseFloat(getComputedStyle(n).fontSize) || 16); break; }
        }
      });
      return min < 1e9 ? min : 0;
    };

    // ---------- surface geometry ----------
    var C = new V3(), N = new V3(), SC = new V3(), Mi = new THREE.Matrix4(), Ml = new THREE.Matrix4(), pt = new V3();
    // The rectangle of a surface in its frame object's local space: a page is its own rect; a spread is the box of both
    // pages in the right page's space (the open book lies flat, so both pages sit in one plane).
    var frameOf = function (s) {
      var ps = parts(s), R = ps[ps.length - 1];
      R.obj.updateWorldMatrix(true, false);
      var bb = [-R.w / 2, -R.h / 2, R.w / 2, R.h / 2], z1 = 0;
      if (s.parts) {
        var L = ps[0];
        L.obj.updateWorldMatrix(true, false);
        Mi.copy(R.obj.matrixWorld).invert(); Ml.multiplyMatrices(Mi, L.obj.matrixWorld);
        [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(function (q) {
          pt.set(q[0] * L.w / 2, q[1] * L.h / 2, 0).applyMatrix4(Ml);
          bb[0] = Math.min(bb[0], pt.x); bb[1] = Math.min(bb[1], pt.y); bb[2] = Math.max(bb[2], pt.x); bb[3] = Math.max(bb[3], pt.y);
          z1 = Math.max(z1, pt.z);
        });
      }
      return { F: R.obj, bb: bb, z1: z1 };   // z1: the highest page above the right page's plane (a spread's mask lies there)
    };
    // fills C (centre) and N (normal) in world space
    var geom = function (s) {
      var f = frameOf(s), m = f.F.matrixWorld, bb = f.bb;
      C.set((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, 0).applyMatrix4(m);
      N.set(0, 0, 1).transformDirection(m);
      f.sx = SC.setFromMatrixColumn(m, 0).length(); f.sy = SC.setFromMatrixColumn(m, 1).length();
      f.ww = (bb[2] - bb[0]) * f.sx; f.hw = (bb[3] - bb[1]) * f.sy;
      return f;
    };
    // a face that lies flat, up (a floor marking) or down: it has no 'in front', the camera stands at the foot of its words
    var lies = function (s) { return withOpen(s, function () { geom(s); return Math.abs(N.y) > 0.93; }); };
    var sizeOpen = function (s) { return withOpen(s, function () { var g = geom(s); return { ww: g.ww, hw: g.hw }; }); };
    var distFor = function (sz, aspect, fill) { var t = 2 * tanH(); fill = fill || FILL; return Math.max(sz.hw / (fill * t), sz.ww / (fill * t * aspect)); };

    // ---------- fitting the content to the surface ----------
    // data-fit="content" (default): the content, not the declared box, is what lands on the surface. The element is
    // reflowed to the surface's aspect (its width follows from its content height) and the real extent of its content
    // (the box and everything that sticks out of it, build steps included) is mapped onto the surface, as large as it fits,
    // capped at CAP times the authored size. data-fit="box": the element's own box, as authored.
    var layoutPos = function (el) {
      var x = 0, y = 0, n = el;
      while (n && n !== stage) {
        x += n.offsetLeft; y += n.offsetTop;
        var p = n.offsetParent;
        if (p && p !== stage) { x += p.clientLeft; y += p.clientTop; }
        n = p;
      }
      return n === stage ? [x, y] : null;
    };
    var measure = function (el, W, spread) {
      el.style.setProperty('width', W + 'px', 'important');
      if (spread) el.style.setProperty('column-gap', (W * GAPF).toFixed(1) + 'px', 'important'); else el.style.removeProperty('column-gap');
      var ew = el.offsetWidth, eh = el.offsetHeight, o = layoutPos(el) || [0, 0];
      var m = { x0: 0, y0: 0, x1: ew, y1: eh }, ds = el.getElementsByTagName('*');
      for (var i = 0; i < ds.length; i++) {
        var d = ds[i];
        if (!d.offsetWidth && !d.offsetHeight) continue;
        var p = layoutPos(d);
        if (!p) continue;
        var rx = p[0] - o[0], ry = p[1] - o[1];
        m.x0 = Math.min(m.x0, rx); m.y0 = Math.min(m.y0, ry); m.x1 = Math.max(m.x1, rx + d.offsetWidth); m.y1 = Math.max(m.y1, ry + d.offsetHeight);
      }
      return m;
    };
    // How much of the frame the surface fills when its slide is on: CTX.fill (or the surface's shot.fill), more when the text
    // would be too small, never more than CTX.max. e1: the smallest text's size if the surface filled the whole frame.
    var shotOf = function (s) { return s.shot || {}; };
    var pickFill = function (it, e1) {
      var sh = shotOf(it.s), base = clamp(+sh.fill || CTX.fill, 0.2, 0.95), f = clamp(e1 > 0 ? GOAL / e1 : base, base, Math.max(base, +sh.max || CTX.max));
      // shot.max is a wish: past it the camera still comes as close as it takes for the text to reach READ (up to CTX.max)
      if (e1 > 0 && e1 * f < READ) f = clamp(READ / e1, f, Math.max(f, CTX.max));
      return f;
    };
    // the settled size of the smallest text, on a 720 px high screen, for content gk world units per element px at most
    var settle = function (it, gk) {
      var ppu1 = 720 / (2 * distFor(it.sz, FR.aspect, 1) * tanH()), fs = it.fore || 1;
      it.fill = pickFill(it, it.minFont * gk * ppu1 * fs);
      var ppu = ppu1 * it.fill;
      it.kcap = CAP / ppu;
      return Math.round(it.minFont * Math.min(gk, it.kcap) * ppu * fs * 10) / 10;
    };
    var effOf = function (it) {
      return settle(it, Math.min(it.sz.ww * (1 - 2 * MARGIN) / it.ext.ex, it.sz.hw * (1 - 2 * MARGIN) / it.ext.ey));
    };
    var fitRun = function (it, s) {
      var el = it.el, spread = !!s.parts, pad = it.pad;
      it.s = s; el.classList.toggle('d3-spread', spread);
      it.sz = sizeOpen(s);
      var sa = it.sz.ww / it.sz.hw, asp = function (m) { return (m.x1 - m.x0 + 2 * pad) / (m.y1 - m.y0 + 2 * pad); };
      var lo = WMIN, hi = WMAX, best = hi;
      // a child with its own width (a list at width:720px) sets the floor: narrowing below it would only fold the free text
      // (the title) into more lines, while the block stays as wide as that child
      var m0 = measure(el, lo, spread);
      lo = clamp(Math.ceil(m0.x1 - m0.x0), WMIN, hi);
      if (asp(measure(el, hi, spread)) > sa) {
        if (asp(measure(el, lo, spread)) >= sa) best = lo;
        else { for (var i = 0; i < 9; i++) { var mid = (lo + hi) / 2; if (asp(measure(el, mid, spread)) < sa) lo = mid; else hi = mid; } best = hi; }
      }
      var m = measure(el, best, spread);
      it.ext = { x0: m.x0 - pad, y0: m.y0 - pad, ex: m.x1 - m.x0 + 2 * pad, ey: m.y1 - m.y0 + 2 * pad };
      it.eff = effOf(it);
    };
    // A spread reads as a book: the text never breaks inside a paragraph, and a short page puts its title on the left page
    // and the words on the right. Both layouts are fitted; the one whose smallest text comes out larger stays.
    var fitSpread = function (it, s) {
      var el = it.el, h = s.parts && el.querySelector('h1, h2, h3, h4');
      el.classList.remove('d3-split');
      fitRun(it, s);
      if (!h || !(h.nextElementSibling || h.parentNode !== el && h.parentNode.nextElementSibling)) return;
      var a = { ext: it.ext, eff: it.eff, fill: it.fill, kcap: it.kcap };
      h.classList.add('d3-turn'); el.classList.add('d3-split');
      fitRun(it, s);
      if (!(it.eff > a.eff * 1.04)) { el.classList.remove('d3-split'); fitRun(it, s); }
    };
    // the share of the open face the fitted content covers
    var fillOf = function (it) {
      var g = Math.min(it.sz.ww * (1 - 2 * MARGIN) / it.ext.ex, it.sz.hw * (1 - 2 * MARGIN) / it.ext.ey, it.kcap || Infinity);
      return it.ext.ex * g * it.ext.ey * g / (it.sz.ww * it.sz.hw);
    };
    // the share of the fitted extent the words themselves cover (the box round every line of text and every chart or picture),
    // measured flat, with the surface's transform lifted for the moment
    var inkOf = function (it) {
      var el = it.el, tf = el.style.transform, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, rg = document.createRange();
      el.style.transform = 'none';
      var grow = function (r) { if (r.width > 1 && r.height > 1) { x0 = Math.min(x0, r.left); y0 = Math.min(y0, r.top); x1 = Math.max(x1, r.right); y1 = Math.max(y1, r.bottom); } };
      var tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), n, k = el.getBoundingClientRect().width / (el.offsetWidth || 1) || 1;
      while ((n = tw.nextNode())) if (n.nodeValue.trim()) { rg.selectNodeContents(n); [].forEach.call(rg.getClientRects(), grow); }
      [].forEach.call(el.querySelectorAll('svg, img, canvas, video'), function (e) { grow(e.getBoundingClientRect()); });
      el.style.transform = tf;
      return x1 > x0 ? Math.min(1, (x1 - x0) * (y1 - y0) / (k * k) / (it.ext.ex * it.ext.ey)) : 1;
    };
    // A panel with a width of its own (a list at width:720px) holds the block at that width. Its lines may be much shorter than
    // the panel, and on a tall face that leaves a strip of words across a bare board. When the words cover less than INK of the
    // face, every element that stays wider than the narrowest reflow lets go of its width and the content reflows to the face's
    // shape. The new fit is kept when the words cover clearly more of the face and the smallest text stays readable (READ, or
    // its size before if it was smaller); otherwise the widths come back. Tried again at every refit: web fonts arriving
    // change the measure.
    var INK = 0.5;
    var loosen = function (it) {
      if (it.loose) return;
      var was = fillOf(it) * inkOf(it), effWas = it.eff;
      if (was >= INK) return;
      var el = it.el, held = [];
      measure(el, WMIN, !!it.s.parts);
      [].forEach.call(el.getElementsByTagName('*'), function (d) {
        if (/^(svg|img|canvas|video|table)$/i.test(d.tagName) || (d.parentElement && d.parentElement.closest('svg, table'))) return;
        if (d.offsetWidth > WMIN + 2) held.push([d, d.getAttribute('style')]);
      });
      held.forEach(function (h) { h[0].style.setProperty('width', 'auto', 'important'); h[0].style.setProperty('max-width', '100%', 'important'); });
      fitRun(it, it.s);   // also puts the element back at its chosen width after the narrow measure
      if (held.length && fillOf(it) * inkOf(it) > was * 1.15 && it.eff >= Math.min(READ, effWas)) { it.loose = true; return; }
      held.forEach(function (h) { if (h[1] == null) h[0].removeAttribute('style'); else h[0].setAttribute('style', h[1]); });
      if (held.length) fitRun(it, it.s);
      it.loose = false;
    };
    var fitItem = function (it) {
      if (it.fitted || it.state < 1) return;
      it.fitted = true;
      var el = it.el;
      it.pad = it.skinName === 'paper' ? 16 : 0;
      it.minFont = minFont(el);
      it.fore = lies(it.s0) ? Math.sin((+shotOf(it.s0).pitch || LIE) * Math.PI / 180) : 1;
      if (it.mode === 'box') {
        it.ext = null; it.sz = sizeOpen(it.s);
        it.eff = settle(it, Math.min(it.sz.ww * (1 - 2 * MARGIN) / (el.offsetWidth + 2 * it.pad || 1), it.sz.hw * (1 - 2 * MARGIN) / (el.offsetHeight + 2 * it.pad || 1)));
      } else {
        el.classList.add('d3-fit');
        fitSpread(it, it.s0);
        var name = it.s0.name, base = name.replace(/\.[LR]$/, '');
        if (it.eff < PROMOTE && base !== name && !it.s0.parts) {
          var sp = spreadOf(base);
          if (sp) {
            var was = it.eff;
            fitSpread(it, sp);
            if (it.eff < was * 1.25) fitSpread(it, it.s0);
            else it.promoted = true;
          }
        }
        loosen(it);
      }
      if (it.minFont && it.eff < READ) {
        var hint = !it.s.parts && /\.[LR]$/.test(it.s.name) ? ' Use data-on="' + it.s.name.replace(/\.[LR]$/, '') + '" for the whole spread, or cut the text' : ' Cut the text or use a bigger surface';
        warn('small:' + it.k + it.name, 'slide ' + (it.k + 1) + ': the smallest text on "' + it.name + '" will be about ' + it.eff + ' px on a 720 px high screen (want ' + READ + ').' + hint);
      }
    };
    var refit = function () { items.forEach(function (it) { if (it.state > 0 && it.mode !== 'box') { it.fitted = false; fitItem(it); } }); };
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(refit);
    window.addEventListener('load', function () { setTimeout(refit, 50); });

    // ---------- the camera view for an anchored slide ----------
    // Is the line from the face to a camera position free? Sample points on the face, opaque meshes only, the carrier's own
    // kit object left out (its bezel and stand are part of it).
    var RV = new THREE.Raycaster(), ov = new V3(), dv = new V3(), cpos = new V3();
    var kitOf = function (s) {
      for (var o = parts(s)[parts(s).length - 1].obj, i = 0; o && i < 4; o = o.parent, i++) if (o.userData && o.userData.kit) return o;
      return null;
    };
    var opaqueHit = function (h, skip) {
      var o = h.object;
      if (!o.isMesh || !o.visible || o.userData.d3mask) return false;
      // the floor or the ground itself is not in the way (a camera looking down at a floor marking sees the floor around it)
      if (h.point && h.point.y < 0.06 && h.face && Math.abs(h.face.normal.y) > 0.9) return false;
      for (var p = o; p; p = p.parent) { if (p === skip) return false; if (p.visible === false) return false; }
      var m = Array.isArray(o.material) ? o.material[(h.face && h.face.materialIndex) || 0] : o.material;
      return !!m && m.visible !== false && !(m.transparent && m.opacity < 0.6) && m.blending !== THREE.AdditiveBlending;
    };
    var blocked = function (g, n, cp, skip) {
      var hit = 0, tot = 0, m = g.F.matrixWorld, bb = g.bb;
      for (var i = -1; i <= 1; i++) for (var j = -1; j <= 1; j++) {
        ov.set((bb[0] + bb[2]) / 2 + i * 0.4 * (bb[2] - bb[0]), (bb[1] + bb[3]) / 2 + j * 0.4 * (bb[3] - bb[1]), 0).applyMatrix4(m).addScaledVector(n, 0.02);
        dv.copy(cp).sub(ov); var far = dv.length(); dv.divideScalar(far || 1);
        RV.set(ov, dv); RV.far = far; RV.camera = cam;
        var hs = RV.intersectObjects(api.scene.children, true);
        tot++;
        for (var q = 0; q < hs.length; q++) if (opaqueHit(hs[q], skip)) { hit++; break; }
      }
      return hit / tot;
    };
    // Is anything close to the camera inside the frame? A head or a chair back a metre from the lens fills a corner and
    // reads as a mistake even when the words stay clear. Rays through a 7x5 grid of the frame (denser low, where people and furniture come in), corners included; a hit nearer than 80% of the
    // shooting distance (at most 3.2 m), out to the frame edges, counts. Returns the share of rays that hit.
    var ncF = new V3(), ncR = new V3(), ncU = new V3(), ncD = new V3(), UPY = new V3(0, 1, 0), NCX = [-0.97, -0.66, -0.33, 0, 0.33, 0.66, 0.97], NCY = [-0.95, -0.7, -0.4, 0.2, 0.95];
    var nearClutter = function (cp, target, d, aspect, skip) {
      ncF.copy(target).sub(cp).normalize(); ncR.crossVectors(ncF, UPY).normalize(); ncU.crossVectors(ncR, ncF);
      var th = tanH(), tw = th * aspect, lim = Math.min(3.2, d * 0.8), hit = 0, tot = 0;
      for (var i = 0; i < NCX.length; i++) for (var j = 0; j < NCY.length; j++) {
        ncD.copy(ncF).addScaledVector(ncR, NCX[i] * tw).addScaledVector(ncU, NCY[j] * th).normalize();
        RV.set(cp, ncD); RV.far = lim; RV.camera = cam;
        var hs = RV.intersectObjects(api.scene.children, true);
        tot++;
        for (var q = 0; q < hs.length; q++) if (opaqueHit(hs[q], skip)) { hit++; break; }
      }
      return hit / tot;
    };
    // Is another carrier cut by the frame edge? Half a whiteboard at the side, its words sliced off, reads as a mistake: a
    // neighbour is either in the picture or out of it. A 3x3 grid on each other surface within 2.5 shooting distances is
    // projected for this camera (sx: where the subject sits off centre, in NDC); a surface with 2 to 7 of its 9 points in frame is cut. Returns the share of such surfaces,
    // at most 1 (a sliver at the very edge or a board almost wholly in frame does not count).
    var ecF = new V3(), ecR = new V3(), ecU = new V3(), ecQ = new V3();
    var edgeCut = function (cp, target, d, aspect, self, sx) {
      ecF.copy(target).sub(cp).normalize(); ecR.crossVectors(ecF, UPY).normalize(); ecU.crossVectors(ecR, ecF);
      var th = tanH(), tw = th * aspect, base = self.name.replace(/\.[LR]$/, ''), cut = 0;
      for (var name in surfaces) {
        if (name.replace(/\.[LR]$/, '') === base) continue;
        var f = frameOf(surfaces[name]), m = f.F.matrixWorld, bb = f.bb, k = 0, near = false;
        for (var i = 0; i < 3; i++) for (var j = 0; j < 3; j++) {
          ecQ.set(bb[0] + (bb[2] - bb[0]) * (0.05 + 0.45 * i), bb[1] + (bb[3] - bb[1]) * (0.05 + 0.45 * j), 0).applyMatrix4(m).sub(cp);
          var z = ecQ.dot(ecF);
          if (z > 0 && z < 2.5 * d) near = true;
          if (z > 0 && Math.abs(ecQ.dot(ecR) / (z * tw) + sx) <= 1 && Math.abs(ecQ.dot(ecU) / (z * th)) <= 1) k++;
        }
        if (near && k >= 2 && k <= 7) cut++;
      }
      return Math.min(1, cut);
    };
    // The share of the frame the carrier's own face takes from this camera (its bounding box in NDC). Coming closer to
    // dodge a cut neighbour must not turn the page into a full-frame slide: verify `carrier` wants the words under half.
    var faceShare = function (cp, target, aspect, s, sx) {
      ecF.copy(target).sub(cp).normalize(); ecR.crossVectors(ecF, UPY).normalize(); ecU.crossVectors(ecR, ecF);
      var th = tanH(), tw = th * aspect, x0 = 1, x1 = -1, y0 = 1, y1 = -1;
      parts(s).forEach(function (q) {
        var f = frameOf(q), m = f.F.matrixWorld, bb = f.bb;
        [[0, 1], [2, 1], [0, 3], [2, 3]].forEach(function (ij) {
          ecQ.set(bb[ij[0]], bb[ij[1]], 0).applyMatrix4(m).sub(cp);
          var z = Math.max(1e-3, ecQ.dot(ecF)), x = clamp(ecQ.dot(ecR) / (z * tw) + sx, -1, 1), y = clamp(ecQ.dot(ecU) / (z * th), -1, 1);
          x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
        });
      });
      return Math.max(0, x1 - x0) * Math.max(0, y1 - y0) / 4;
    };
    // The things a carrier's page is about (shot.with: [x, y, z, r] or [x, y, z, half width, half height] in world space; a
    // space hands in each of its station's things as its box): how well the best of them is in the picture from this camera. Its
    // centre must be well inside the frame; then the share of its rectangle (on screen) inside the frame, or, for a thing too
    // big to come in whole (a dock door, a run of racks), the frame share it takes against a quarter of the frame (the frame
    // is 2 x 2 in NDC, so a quarter is 1). 1: wholly in the picture
    var sbQ = new V3();
    var seenOne = function (cx, cy, rx, ry) {
      if (Math.abs(cx) > 0.8 || Math.abs(cy) > 0.85) return 0;   // its middle well inside, not sliced by the edge
      var a = 4 * rx * ry, i = Math.max(0, Math.min(1, cx + rx) - Math.max(-1, cx - rx)) * Math.max(0, Math.min(1, cy + ry) - Math.max(-1, cy - ry));
      return a > 0 ? Math.min(1, i / Math.min(a, 1)) : 0;
    };
    var seenOf = function (cp, target, aspect, things, sx) {
      ecF.copy(target).sub(cp).normalize(); ecR.crossVectors(ecF, UPY).normalize(); ecU.crossVectors(ecR, ecF);
      var th = tanH(), tw = th * aspect, best = 0;
      things.forEach(function (b) {
        sbQ.set(b[0], b[1], b[2]).sub(cp);
        var z = sbQ.dot(ecF);
        var ry = b[4] == null ? b[3] : b[4];
        if (z > b[3] * 0.5) best = Math.max(best, seenOne(sbQ.dot(ecR) / (z * tw) + sx, sbQ.dot(ecU) / (z * th), b[3] / (z * tw), ry / (z * th)));
      });
      return best;
    };
    var SEEN = 0.6;      // a carrier shot keeps at least this share of one of its things (shot.with) in the picture
    // Is the carrier's face wholly inside the frame (a small margin kept)?
    var faceIn = function (cp, target, aspect, s, sx) {
      ecF.copy(target).sub(cp).normalize(); ecR.crossVectors(ecF, UPY).normalize(); ecU.crossVectors(ecR, ecF);
      var th = tanH(), tw = th * aspect;
      return parts(s).every(function (q) {
        var f = frameOf(q), m = f.F.matrixWorld, bb = f.bb;
        return [[0, 1], [2, 1], [0, 3], [2, 3]].every(function (ij) {
          ecQ.set(bb[ij[0]], bb[ij[1]], 0).applyMatrix4(m).sub(cp);
          var z = ecQ.dot(ecF);
          return z > 0 && Math.abs(ecQ.dot(ecR) / (z * tw) + sx) <= 0.94 && Math.abs(ecQ.dot(ecU) / (z * th)) <= 0.94;
        });
      });
    };
    var shotCache = {};
    var autoView = function (s, it) {
      var ASP = FR.aspect, key = s.name + ':' + (it ? it.k + ':' + it.fill : '');
      if (!shotCache[key]) shotCache[key] = withOpen(s, function () {
        api.scene.updateMatrixWorld(true);
        var g = geom(s), c = C.clone(), n = N.clone(), sh = shotOf(s);
        var fill = it && it.fill ? it.fill : clamp(+sh.fill || CTX.fill, 0.2, 0.95);
        var d0 = distFor({ ww: g.ww, hw: g.hw }, ASP, fill), dmin = distFor({ ww: g.ww, hw: g.hw }, ASP, 0.92);
        var off = s.offset || (s.parts && s.parts[1].offset);
        var yaw0 = Math.atan2(n.x, n.z) * 180 / Math.PI, pitch0 = clamp(Math.asin(clamp(n.y, -1, 1)) * 180 / Math.PI, -80, 80);
        var flat = Math.abs(n.y) > 0.93;
        if (flat) {   // lying flat: stand at the foot of the words (the face's -y, along the ground), look down at LIE (shot.pitch: absolute)
          var fd = new V3(0, -1, 0).transformDirection(g.F.matrixWorld);
          yaw0 = Math.atan2(fd.x, fd.z) * 180 / Math.PI;
        }
        var pitchOf = function (d) {
          if (sh.eye != null) return clamp(Math.asin(clamp((+sh.eye - c.y) / d, -0.9, 0.9)) * 180 / Math.PI, -60, 60);
          if (flat) return (n.y > 0 ? 1 : -1) * clamp(sh.pitch != null ? +sh.pitch : LIE, 20, 75);
          return clamp(pitch0 + (sh.pitch != null ? +sh.pitch : CTX.pitch), -80, 80);
        };
        // a face on the floor is read square on (words seen askew on the ground read as a mistake); an upright one a little off its face
        var yaws = sh.yaw != null ? [+sh.yaw] : flat ? [0, 6, -6, 12, -12] : [CTX.yaw, -CTX.yaw, CTX.yaw / 2, -CTX.yaw / 2, 0];
        // A page about the things beside its carrier (shot.with) shows one of them: the search also tries wider angles, the
        // words to either side of the frame, and standing back (the nearest that works) as far as the smallest text stays at GOAL px, at most 1.6 times: further
        // and the page turns into a small screen in a big room; then verify says so and the station is laid out again
        var WITH = !flat && sh.with && sh.with.length ? sh.with : null;
        var fs = [1, 0.8, 0.62];
        if (WITH) {
          var fmax = clamp(it && it.eff ? it.eff / GOAL : 1.3, 1, 1.6);
          fs = [1, 1.2, 1.4, 1.6].filter(function (f) { return f <= fmax + 1e-6; }).concat([0.8]);
          if (sh.yaw == null) yaws = [CTX.yaw, -CTX.yaw, 2 * CTX.yaw, -2 * CTX.yaw, 0];   // past 24 degrees the words read askew
        }
        var skip = kitOf(s), best = null;
        // nearest-to-the-wish first: the wished distance at each angle, then closer; then the same from higher up, looking
        // down over whatever stands in front (people at a table, a bed of plants); the first clear line wins
        [0, 14, 24].some(function (lift) {
          if (sh.eye != null && lift) return false;
          return fs.some(function (f) {
            var d = Math.max(dmin, d0 * f);
            return yaws.some(function (dy, i) {
              var p = clamp(pitchOf(d) + lift, -80, flat ? 75 : 60), yr = (yaw0 + dy) * Math.PI / 180, pr = p * Math.PI / 180;
              cpos.set(c.x + d * Math.cos(pr) * Math.sin(yr), c.y + d * Math.sin(pr), c.z + d * Math.cos(pr) * Math.cos(yr));
              var s0 = -(dy > 0 ? 1 : dy < 0 ? -1 : WITH ? 1 : 0) * 2 * CTX.fx;
              // with things: the words a little off centre, then a third of the way over, then at a quarter of the frame with the thing across from them
              var sxs = sh.fx != null ? [2 * sh.fx - 1] : flat ? [0] : WITH ? [s0, -s0, 2.5 * s0, -2.5 * s0, 4 * s0, -4 * s0] : [s0];
              var b = blocked(g, n, cpos, skip), nc = nearClutter(cpos, c, d, ASP, skip);
              return sxs.some(function (sx, j) {
                var ec = edgeCut(cpos, c, d, ASP, s, sx), seen = WITH ? seenOf(cpos, c, ASP, WITH, sx) : 1;
                if (WITH && j > 1 && !faceIn(cpos, c, ASP, s, sx)) return false;   // pushed aside, the carrier itself stays whole in the frame
                // closer than wished only while the face keeps under FACEMAX of the frame
                var big = f < 1 && faceShare(cpos, c, ASP, s, sx) > FACEMAX ? 1 : 0;
                var score = b * 10 + nc * 4 + big * 3 + ec + Math.abs(1 - f) + i * 0.01 + j * 0.01 + lift * 0.02 + Math.max(0, SEEN - seen) * 6;
                if (!best || score < best.score) best = { score: score, dy: dy, sx: sx, p: p, d: d, b: b, nc: nc, ec: ec, seen: seen };
                return b === 0 && nc === 0 && ec === 0 && !big && seen >= SEEN;
              });
            });
          });
        });
        var fx = sh.fx != null ? +sh.fx : flat ? 0.5 : WITH ? (best.sx + 1) / 2 : 0.5 - (best.dy > 0 ? 1 : best.dy < 0 ? -1 : 0) * CTX.fx;
        var view = { x: c.x + (off ? off[0] : 0), y: c.y + (off ? off[1] : 0), z: c.z + (off ? off[2] : 0), d: best.d, yaw: yaw0 + best.dy,
          pitch: best.p, fx: fx, blocked: best.b, near: best.nc, cut: best.ec, seen: WITH ? best.seen : null, subject: { x: c.x, y: c.y, z: c.z, r: Math.hypot(g.ww, g.hw) / 2 } };
        // Words on the floor sit in the lower part of the frame, so what stands beyond them (the station) is in the picture;
        // words in the sky (shot.below: a share of the face's height) sit in the upper part, over the treetops and the ground.
        // The camera stays where the search put it; only its aim moves.
        var aim = null;
        if (flat && !off) { var up = new V3(0, 1, 0).transformDirection(g.F.matrixWorld).multiplyScalar(g.hw * 0.28); aim = c.clone().add(up); }
        else if (sh.below > 0 && !off) aim = c.clone().add(new V3(0, -g.hw * +sh.below, 0));
        if (aim) {
          var yr = view.yaw * Math.PI / 180, pr = view.pitch * Math.PI / 180;
          var P = new V3(c.x + best.d * Math.cos(pr) * Math.sin(yr), c.y + best.d * Math.sin(pr), c.z + best.d * Math.cos(pr) * Math.cos(yr)), v = P.clone().sub(aim), dl = v.length();
          Object.assign(view, { x: aim.x, y: aim.y, z: aim.z, d: dl, yaw: Math.atan2(v.x, v.z) * 180 / Math.PI, pitch: Math.asin(clamp(v.y / dl, -1, 1)) * 180 / Math.PI });
        }
        // Words on the floor in front of a thing (shot.keep: the top of the tallest thing standing behind them): its top stays in
        // the picture, so the page shows what it is about. The camera tips up first (the words slide down the frame); while the
        // near edge of the words would leave the bottom, it stands back a little, up to 1.6 times as far.
        if (flat && !off && sh.keep) {
          var kK = new V3(+sh.keep[0], +sh.keep[1], +sh.keep[2]), kN = c.clone().add(new V3(0, -g.hw / 2, 0).transformDirection(g.F.matrixWorld).multiplyScalar(g.hw / 2));
          var kth = tanH(), kTop = Math.atan(0.9 * kth), kBot = -Math.atan(0.92 * kth), kT0 = new V3(view.x, view.y, view.z);
          var kyr = view.yaw * Math.PI / 180, kpr = view.pitch * Math.PI / 180, kd0 = view.d, kfit = null;
          var kdir = new V3(Math.cos(kpr) * Math.sin(kyr), Math.sin(kpr), Math.cos(kpr) * Math.cos(kyr)), kF = kdir.clone().negate();
          var kR = new V3().crossVectors(kF, UPY).normalize(), kU = new V3().crossVectors(kR, kF);
          var kAng = function (kP, kQ) { var kq = kQ.clone().sub(kP); return Math.atan2(kq.dot(kU), kq.dot(kF)); };
          for (var ks = 0; ks <= 4; ks++) {
            var kf = 1 + ks * 0.1, kP = kT0.clone().addScaledVector(kdir, kd0 * kf);
            // standing back is for open floor: not into a lamp, a shelf or the roof
            if (ks && (blocked(g, n, kP, skip) || nearClutter(kP, c, kd0 * kf, ASP, skip))) break;
            var kaN = kAng(kP, kN), kdl = Math.max(0, kAng(kP, kK) - kTop), kdo = Math.min(kdl, Math.max(0, kaN - kBot));
            var kp2 = kpr - kdo, kt = kP.clone().addScaledVector(new V3(-Math.cos(kp2) * Math.sin(kyr), -Math.sin(kp2), -Math.cos(kp2) * Math.cos(kyr)), kd0 * kf);
            kfit = { x: kt.x, y: kt.y, z: kt.z, d: kd0 * kf, pitch: kp2 * 180 / Math.PI };
            if (kdo >= kdl) break;   // the thing is whole and the words still in
          }
          if (kfit) Object.assign(view, kfit);
        }
        return view;
      });
      var v = shotCache[key];
      return Object.assign({}, v, { subject: Object.assign({}, v.subject) });
    };
    // callout slides: one camera that holds all the slide's points with room for their labels
    var sphereOf = function (ps) {
      var lo = new V3(1e9, 1e9, 1e9), hi = new V3(-1e9, -1e9, -1e9), q = new V3(), rmax = 0;
      ps.forEach(function (p) { pointWorld(p, q); lo.min(q); hi.max(q); rmax = Math.max(rmax, p.r); });
      var c = lo.clone().add(hi).multiplyScalar(0.5), R = 0;
      ps.forEach(function (p) { pointWorld(p, q); R = Math.max(R, q.distanceTo(c)); });
      return { x: c.x, y: c.y, z: c.z, r: R + rmax };
    };
    // the part of the frame the pins may use: below the slide's own title, above the bottom margin. As NDC of the stage's
    // frame (stage px, the window's shape plays no part): centre c, half-height h
    var bandOf = function (k) {
      var sl = k != null && deck.slides[k], hd = sl && sl.querySelector(':scope > h1, :scope > h2');
      var top = Math.min(hd && hd.offsetHeight ? hd.offsetTop + hd.offsetHeight + 16 : 56, 320), bot = 720 - 56;
      var nt = 1 - 2 * top / 720, nb = 1 - 2 * bot / 720;
      var band = { c: (nt + nb) / 2, h: (nt - nb) / 2, x: 0, w: 1 };
      // a page without callouts keeps its own blocks where the author put them (a chart panel, a card): pins framed for it
      // (a cue that names a point) go into the side those blocks leave free
      if (sl && !calls.some(function (c) { return c.k === k; })) {
        var l = 1e9, r = -1e9;
        [].slice.call(sl.children).forEach(function (el) {
          if (el.hasAttribute('data-3deck') || el === hd || el.classList.contains('foot') || !el.offsetWidth) return;
          l = Math.min(l, el.offsetLeft); r = Math.max(r, el.offsetLeft + el.offsetWidth);
        });
        var xl = 40, xr = 1240;
        if (r > l && r < 1280 * 0.62) xl = r + 32; else if (r > l && l > 1280 * 0.38) xr = l - 32;
        var nl = 2 * xl / 1280 - 1, nr = 2 * xr / 1280 - 1;
        if (xl > 40 || xr < 1240) { band.x = (nl + nr) / 2; band.w = (nr - nl) / 2; }
      }
      return band;
    };
    var fitPoints = function (ps, yaw, pitch, frame, band) {
      frame = frame || FRAME; band = band || { c: 0, h: 1 };
      var bx = band.x || 0, bw = band.w || 1;
      var th = tanH(), asp = FR.aspect;
      var yr = yaw * Math.PI / 180, pr = pitch * Math.PI / 180;
      var D = new V3(Math.cos(pr) * Math.sin(yr), Math.sin(pr), Math.cos(pr) * Math.cos(yr)), f = D.clone().negate();
      var right = new V3().crossVectors(f, UP); if (right.lengthSq() < 1e-6) right.set(1, 0, 0); right.normalize();
      var upv = new V3().crossVectors(right, f).normalize();
      var sp = sphereOf(ps), c0 = new V3(sp.x, sp.y, sp.z), q = new V3(), rows = [];
      var amin = 1e9, amax = -1e9, bmin = 1e9, bmax = -1e9;
      ps.forEach(function (p) {
        pointWorld(p, q); q.sub(c0);
        var a = q.dot(right), b = q.dot(upv), c = q.dot(f);
        rows.push([a, b, c, p.r]);
        amin = Math.min(amin, a - p.r); amax = Math.max(amax, a + p.r); bmin = Math.min(bmin, b - p.r); bmax = Math.max(bmax, b + p.r);
      });
      var am = (amin + amax) / 2, bm = (bmin + bmax) / 2, d = 0, cmin = 1e9;
      rows.forEach(function (r) {
        var a = Math.abs(r[0] - am) + r[3] * 0, b = Math.abs(r[1] - bm);
        d = Math.max(d, (a + r[3]) / (frame * bw * th * asp) - r[2], (b + r[3]) / (frame * band.h * th) - r[2]);
        cmin = Math.min(cmin, r[2]);
      });
      d = Math.max(d, 1.5 - cmin);
      // aim above the pins so they sit in the middle of the band, not behind the title
      var ctr = c0.clone().addScaledVector(right, am - bx * d * th * asp).addScaledVector(upv, bm - band.c * d * th);
      return { x: ctr.x, y: ctr.y, z: ctr.z, d: d, yaw: yaw, pitch: pitch, fx: 0.5, subject: { x: sp.x, y: sp.y, z: sp.z, r: sp.r } };
    };
    var view = function (at, sceneView) {
      var k = at && at.index, it = k != null ? firstItem(k) : null;
      // the scene has registered its points by now: a cue that names one is framed like a callout's pin
      if (at && at.cuePts && !at.cueDone) {
        at.cueDone = true;
        at.cuePts.forEach(function (n) { if (points[n]) { at.points = at.points || []; if (at.points.indexOf(n) < 0) at.points.push(n); } });
      }
      if (it) { resolve(it); fitItem(it); }
      var s = it && it.state > 0 ? it.s : at && at.surface && lookup(at.surface);
      if (!s) {
        var ps = at && at.points && at.points.map(function (n) { return points[n]; }).filter(Boolean);
        if (!ps || !ps.length) return sceneView(at);
        var sp = sphereOf(ps);
        var v = sceneView(Object.assign({}, at, { frame: sp }));    // the scene sees at.points and at.frame {x,y,z,r}
        if (v && v.points) return v;                                  // a scene takes over by returning {…, points}
        var out = fitPoints(ps, v && v.yaw != null ? v.yaw : 0, v && v.pitch != null ? v.pitch : 10, 0, bandOf(k));
        calls.forEach(function (c) { if (c.k === k) resolveCall(c); });
        return out;
      }
      var auto = autoView(s, it && it.s === s ? it : null);
      // a slide that also has callouts: the shot widens until the pins are in frame beside the surface
      var pins = at.points && at.points.map(function (n) { return points[n]; }).filter(Boolean);
      if (pins && pins.length) {
        var cs = [];
        withOpen(s, function () {
          var g = geom(s), bb = g.bb, m = g.F.matrixWorld;
          [[bb[0], bb[1]], [bb[2], bb[1]], [bb[2], bb[3]], [bb[0], bb[3]]].forEach(function (q) { cs.push({ v: new V3(q[0], q[1], 0).applyMatrix4(m), r: 0 }); });
        });
        var wide = fitPoints(pins.concat(cs), auto.yaw, auto.pitch, 0.78, bandOf(k));
        if (wide.d > auto.d) { wide.subject = auto.subject; auto = wide; }
      }
      var v2 = sceneView(Object.assign({}, at, { auto: auto }));    // the scene sees at.surface and at.auto
      var out2 = v2 && v2.surface ? v2 : auto;                       // a scene takes over by returning {…, surface}
      return out2;
    };

    // ---------- reveal: the surface's own animation, driven by travel progress ----------
    var lastIdx = -1, act = [];
    var drive = function (prog) {
      var idx = deck.index(), any = false, name;
      if (idx !== lastIdx) {
        lastIdx = idx;
        var fi = firstItem(idx), as = fi && fi.state > 0 ? fi.s : (api.at[idx] && api.at[idx].surface ? lookup(api.at[idx].surface) : null);
        act = as ? parts(as) : [];
        for (name in surfaces) surfaces[name].base = surfaces[name].rv;
      }
      for (name in surfaces) {
        var s = surfaces[name];
        if (!s.reveal) continue;
        // arriving: opens over the last two thirds of the move; leaving: closes over the first part
        var want = act.indexOf(s) >= 0 ? Math.max(s.base, sst(0.3, 0.95, prog)) : s.base * (1 - sst(0, 0.6, prog));
        if (Math.abs(want - s.last) > 1e-4) {
          s.rv = s.last = want; any = true;
          try { s.reveal(want); } catch (e) { warn('rev:' + name, 'reveal() of surface "' + name + '" threw: ' + e); s.reveal = null; }
        }
      }
      return any;
    };

    // ---------- per frame: surfaces ----------
    var PV = new THREE.Matrix4(), M = new THREE.Matrix4();
    var MASKL = 31, MASKG = new THREE.PlaneGeometry(1, 1);
    // writes (0,0,0,0) wherever the face is the nearest thing; polygon offset keeps it over the face it lies on
    var MASKM = new THREE.MeshBasicMaterial({ color: 0x000000, fog: false, depthWrite: true, depthTest: true, blending: THREE.CustomBlending,
      blendEquation: THREE.AddEquation, blendSrc: THREE.ZeroFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.ZeroFactor,
      polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 });
    // How far an element paints past its own box (box-shadow: a paper sheet's margin, its edge line, a drop shadow), in
    // element px per side. Whatever stands in front of a carrier must cover that paint too, or the sheet's edge shows over
    // a post or a sign that hides the words.
    var paintOut = function (el) {
      var o = { l: 0, r: 0, t: 0, b: 0 }, bs = getComputedStyle(el).boxShadow;
      if (bs && bs !== 'none') bs.replace(/rgba?\([^)]*\)|#[0-9a-f]+|[a-z-]+\([^)]*\)/gi, '').split(',').forEach(function (sh) {
        if (/inset/.test(sh)) return;
        var n = (sh.match(/-?[\d.]+px/g) || []).map(parseFloat), x = n[0] || 0, y = n[1] || 0, e = (n[2] || 0) + (n[3] || 0);
        o.l = Math.max(o.l, e - x); o.r = Math.max(o.r, e + x); o.t = Math.max(o.t, e - y); o.b = Math.max(o.b, e + y);
      });
      return o;
    };
    var place = function (it, W, H, sr, k, dt, snap, amb) {
      var el = it.el, s = it.s, ew = el.offsetWidth, eh = el.offsetHeight, pos = layoutPos(el);
      var g = geom(s), bb = g.bb;
      var m = M.multiplyMatrices(PV, g.F.matrixWorld).elements;
      var ext = it.ext || { x0: -it.pad, y0: -it.pad, ex: ew + 2 * it.pad, ey: eh + 2 * it.pad };
      // content keeps its aspect and sits centred inside the surface
      var wk = Math.min(it.sz.ww * (1 - 2 * MARGIN) / ext.ex, it.sz.hw * (1 - 2 * MARGIN) / ext.ey, it.kcap);
      var hx = ext.ex * wk / (2 * g.sx), hy = ext.ey * wk / (2 * g.sy), cx0 = (bb[0] + bb[2]) / 2, cy0 = (bb[1] + bb[3]) / 2;
      var lx = [cx0 - hx, cx0 + hx, cx0 + hx, cx0 - hx], ly = [cy0 + hy, cy0 + hy, cy0 - hy, cy0 - hy], q = [], i, behind = false;
      // the occlusion mask: everything the element paints on the face, its sheet and shadow included (drawn only in the
      // occlusion pass, see below)
      if (it.outKey !== el.className) { it.outKey = el.className; it.out = paintOut(el); }
      var po = it.out, ux = 2 * hx / ext.ex, uy = 2 * hy / ext.ey;
      var mx0 = cx0 - hx + (Math.min(ext.x0, -po.l) - ext.x0) * ux, mx1 = cx0 - hx + (Math.max(ext.x0 + ext.ex, ew + po.r) - ext.x0) * ux;
      var my1 = cy0 + hy - (Math.min(ext.y0, -po.t) - ext.y0) * uy, my0 = cy0 + hy - (Math.max(ext.y0 + ext.ey, eh + po.b) - ext.y0) * uy;
      if (!it.mask) { it.mask = new THREE.Mesh(MASKG, MASKM); it.mask.visible = false; it.mask.frustumCulled = false; it.mask.userData.d3mask = true; it.mask.layers.set(MASKL); }
      if (it.mask.parent !== g.F) g.F.add(it.mask);
      it.mask.position.set((mx0 + mx1) / 2, (my0 + my1) / 2, g.z1 || 0); it.mask.scale.set((mx1 - mx0) || 1e-4, (my1 - my0) || 1e-4, 1);
      var proj = function (x, y, out) {
        var cx = m[0] * x + m[4] * y + m[12], cy = m[1] * x + m[5] * y + m[13], cw = m[3] * x + m[7] * y + m[15];
        if (cw <= cam.near) behind = true;
        out.push((cx / cw * 0.5 + 0.5) * W, (0.5 - cy / cw * 0.5) * H);
      };
      for (i = 0; i < 4; i++) proj(lx[i], ly[i], q);
      var occ = [], face = [];
      [[mx0, my1], [mx1, my1], [mx1, my0], [mx0, my0]].forEach(function (c) { proj(c[0], c[1], occ); });
      var bh = behind;   // the whole face, for verify; a corner of a big face behind the camera says nothing about the words
      [[bb[0], bb[3]], [bb[2], bb[3]], [bb[2], bb[1]], [bb[0], bb[1]]].forEach(function (c) { proj(c[0], c[1], face); });
      behind = bh;
      var T = null;
      if (!behind && ew && eh && pos) {
        var Hs = squareToQuad(q);
        if (Hs) {
          // element px -> unit square (the fitted extent) -> screen px -> stage px -> relative to the element's own layout position
          var A = [1 / k, 0, -sr.left / k - pos[0], 0, 1 / k, -sr.top / k - pos[1], 0, 0, 1];
          T = mul3(mul3(A, Hs), [1 / ext.ex, 0, -ext.x0 / ext.ex, 0, 1 / ext.ey, -ext.y0 / ext.ey, 0, 0, 1]);
        }
      }
      var alpha = 0, rv = rvOf(s), info = it.info = { quad: q, face: face, occ: occ, behind: behind, cos: 0, size: 0, alpha: 0, rv: rv, amb: amb };
      if (T) {
        var vx = cam.position.x - C.x, vy = cam.position.y - C.y, vz = cam.position.z - C.z, dist = Math.hypot(vx, vy, vz) || 1;
        var cos = (N.x * vx + N.y * vy + N.z * vz) / dist;
        var xs = [q[0], q[2], q[4], q[6]], ys = [q[1], q[3], q[5], q[7]];
        var wpx = Math.max.apply(0, xs) - Math.min.apply(0, xs), hpx = Math.max.apply(0, ys) - Math.min.apply(0, ys);
        var size = Math.max(hpx / sr.height, wpx / sr.width);   // of the stage's frame: the same on any window
        info.cos = cos; info.size = size;
        // off the screen altogether (or so close that the quad is huge): nothing to show
        var off = Math.max.apply(0, xs) < 0 || Math.min.apply(0, xs) > W || Math.max.apply(0, ys) < 0 || Math.min.apply(0, ys) > H || size > 4;
        // Facing away or edge-on: hidden. Tiny: hidden, then fades in as it grows. Cover still closed: hidden. Far in fog: as
        // faint as the object itself. The carrier shows its page whichever slide is on: it is part of the world.
        alpha = off ? 0 : sst(0.06, 0.28, cos) * sst(AMB, AMB * 2.5, size) * sst(0.55, 0.9, rv) * fogAt(dist);
        var str = css3d(T);
        if (str !== it.key) { el.style.transform = str; it.key = str; }
      }
      // builds and arrival: eased, and cut when motion is off
      var step = el.hasAttribute('data-step') ? (el.classList.contains('shown') ? 1 : 0) : 1;
      if (snap) it.sm = step; else it.sm += (step - it.sm) * Math.min(1, dt * 7);
      alpha *= it.sm;
      // Another page's carrier gives way to the slide on screen: where its words would sit behind this slide's title or
      // labels, they dim to a trace, so two texts never read on top of each other.
      var yt = 1;
      if (amb && alpha > 0.004 && yieldRects.length) {
        var qx0 = Math.min(q[0], q[2], q[4], q[6]), qx1 = Math.max(q[0], q[2], q[4], q[6]), qy0 = Math.min(q[1], q[3], q[5], q[7]), qy1 = Math.max(q[1], q[3], q[5], q[7]);
        var qa = Math.max(1, (qx1 - qx0) * (qy1 - qy0));
        for (var yi = 0; yi < yieldRects.length; yi++) {
          var yr = yieldRects[yi], ow = Math.min(qx1, yr.r) - Math.max(qx0, yr.l), oh = Math.min(qy1, yr.b) - Math.max(qy0, yr.t);
          if (ow > 0 && oh > 0 && ow * oh > 0.03 * Math.min(qa, yr.a)) { yt = YIELD; break; }
        }
      }
      if (it.yf == null || snap) it.yf = yt; else it.yf += (yt - it.yf) * Math.min(1, dt * 6);
      alpha *= it.yf;
      info.alpha = alpha; info.yield = it.yf;
      it.amb = amb ? alpha : 0;
      var o = alpha < 0.004 ? '0' : alpha > 0.996 ? '1' : alpha.toFixed(3);
      if (o !== it.op) { el.style.opacity = o; it.op = o; el.style.visibility = o === '0' ? 'hidden' : 'visible'; }
      var pe = amb || alpha < 0.3 ? 'none' : '';
      if (pe !== it.pe) { el.style.pointerEvents = pe; it.pe = pe; }
    };
    var fogAt = function (d) {
      var f = api.scene.fog;
      if (!f) return 1;
      if (f.isFogExp2) return Math.exp(-Math.pow(f.density * d, 2));
      return clamp((f.far - d) / ((f.far - f.near) || 1), 0, 1);
    };

    // ---------- per frame: callouts ----------
    var projectPt = function (p, W, H, sr, k) {
      pointWorld(p, PW);
      var e = PV.elements;
      var cx = e[0] * PW.x + e[4] * PW.y + e[8] * PW.z + e[12], cy = e[1] * PW.x + e[5] * PW.y + e[9] * PW.z + e[13], cw = e[3] * PW.x + e[7] * PW.y + e[11] * PW.z + e[15];
      if (cw <= cam.near) return null;
      var X = (cx / cw * 0.5 + 0.5) * W, Y = (0.5 - cy / cw * 0.5) * H;
      // R: how big the pinned thing (its r) is on screen, stage px
      return { X: X, Y: Y, x: (X - sr.left) / k, y: (Y - sr.top) / k, R: (p.r || 0) * H * 0.5 / (cw * tanH()) / k };
    };
    var overlap = function (a, b) {
      var w = Math.min(a.r, b.r) - Math.max(a.l, b.l), h = Math.min(a.b, b.b) - Math.max(a.t, b.t);
      return w > 0 && h > 0 ? w * h : 0;
    };
    var TR = document.createRange();      // the title's words, not its full-width box
    var setA = function (el, o) { for (var n in o) { var v = String(+o[n].toFixed(2)); if (el._a && el._a[n] === v) continue; (el._a = el._a || {})[n] = v; el.setAttribute(n, v); } };
    var placeCalls = function (list, W, H, sr, k, dt, snap, liveItems) {
      // labels keep inside the stage (what lies around it on a window of another shape is scene, not page), clear of its edges
      var safe = { l: 28 / k, t: 28 / k, r: 1280 - 84 / k, b: 720 - 56 / k };
      var bySlide = [];
      list.forEach(function (c) { (bySlide[c.k] = bySlide[c.k] || []).push(c); });
      bySlide.forEach(function (grp, sk) {
        if (!grp) return;
        // how big the slide's pinned things are on screen: far shots show no labels yet
        var ps = (api.at[sk].points || []).map(function (n) { return points[n]; }).filter(Boolean);
        var frac = 0;
        if (ps.length) { var sp = sphereOf(ps); frac = sp.r / (Math.max(cam.position.distanceTo(PW.set(sp.x, sp.y, sp.z)), 0.01) * tanH()); }
        var aSize = sst(0.16, 0.32, frac);
        var prj = grp.map(function (c) { return projectPt(c.p, W, H, sr, k); });
        var placed = [];
        liveItems.forEach(function (it) {     // a surface on the same slide is an obstacle
          if (it.k !== sk || !it.info || it.info.alpha < 0.05) return;
          var q = it.info.quad;
          placed.push({ l: (Math.min(q[0], q[2], q[4], q[6]) - sr.left) / k, r: (Math.max(q[0], q[2], q[4], q[6]) - sr.left) / k,
            t: (Math.min(q[1], q[3], q[5], q[7]) - sr.top) / k, b: (Math.max(q[1], q[3], q[5], q[7]) - sr.top) / k });
        });
        // the slide's own title (not one on a carrier) is an obstacle too
        var hd = grp[0].slide.querySelector(':scope > h1, :scope > h2');
        if (hd && hd.offsetWidth) { TR.selectNodeContents(hd); var hr = TR.getBoundingClientRect(); placed.push({ l: (hr.left - sr.left) / k, r: (hr.right - sr.left) / k, t: (hr.top - sr.top) / k, b: (hr.bottom - sr.top) / k }); }
        // the pinned things are obstacles too, their own label's included: a label sits beside its thing, never on it.
        // A thing is taken as the square inside its circle (0.8 r), at least the 28 px of the ring
        var half = function (P) { return Math.max(14, 0.8 * P.R); };
        var dots = prj.map(function (P) { return P ? { l: P.x - half(P), r: P.x + half(P), t: P.y - half(P), b: P.y + half(P) } : null; });
        // each label: the best of its candidate spots (four sides, each sliding along the object), given the other rects
        var choose = function (c, ci, P, ew, eh, obst, sticky) {
          // data-side is a preference: the other sides cost more, and win only when the preferred one would cover something
          var all = ['right', 'left', 'up', 'down'], sides = c.side ? [c.side].concat(all.filter(function (v) { return v !== c.side; })) : all, best = null;
          var G = GAP + half(P) - 14;     // the label's near edge stands GAP clear of its thing's edge, not of its centre
          var sy = [], sx = [], t;     // slide in small steps, so a label can stop just clear of its neighbour
          for (t = 0; t <= eh + 20; t += 12) { sy.push(t); if (t) sy.push(-t); }
          for (t = 0; t <= ew / 2; t += 20) { sx.push(t); if (t) sx.push(-t); }
          sides.forEach(function (sd, idx) {
            (sd === 'up' || sd === 'down' ? sx : sy).forEach(function (sh) {
              var x, y;
              if (sd === 'left') { x = P.x - G - ew; y = P.y - eh / 2 + sh; }
              else if (sd === 'up') { x = P.x - ew / 2 + sh; y = P.y - G - eh; }
              else if (sd === 'down') { x = P.x - ew / 2 + sh; y = P.y + G; }
              else { sd = 'right'; x = P.x + G; y = P.y - eh / 2 + sh; }
              var cx = clamp(x, safe.l, Math.max(safe.l, safe.r - ew)), cy = clamp(y, safe.t, Math.max(safe.t, safe.b - eh));
              var rect = { l: cx, t: cy, r: cx + ew, b: cy + eh };
              // labels keep a clear margin (CALL_M) from each other, the title and surfaces: touching reads as one block
              var pad = { l: rect.l - CALL_M, t: rect.t - CALL_M, r: rect.r + CALL_M, b: rect.b + CALL_M };
              // any overlap costs more than sliding a label a long way: a clear spot always wins when there is one
              var hit = 0, near = 0;
              obst.forEach(function (o) { hit += overlap(rect, o); near += overlap(pad, o); });
              dots.forEach(function (o) { if (o) hit += overlap(rect, o); });
              var key = sd + sh.toFixed(0);
              var pen = (Math.abs(cx - x) + Math.abs(cy - y)) * 2 + idx * 6 + (c.side && idx ? 150 : 0) + Math.abs(sh) * 0.6 + (hit ? 400 + hit * 2 : 0) + near * 0.05;
              if (sticky && key === c.cur && !hit) pen -= 80;     // keep a clear spot: labels don't hop between near-equal places
              if (P.x > rect.l - 8 && P.x < rect.r + 8 && P.y > rect.t - 8 && P.y < rect.b + 8) pen += 5000;
              if (!best || pen < best.pen) best = { pen: pen, side: sd, key: key, rect: rect, hit: hit };
            });
          });
          return best;
        };
        var sz = grp.map(function (c) { return [c.el.offsetWidth, c.el.offsetHeight]; });
        // two passes: in order, then each again with all the others in place, so an early label can make room for a later one
        var layout = function (sticky, order) {
          var pk = [], hit = 0;
          for (var pass = 0; pass < 2; pass++) {
            (order || grp.map(function (c, ci) { return ci; })).forEach(function (ci) {
              var c = grp[ci];
              if (!prj[ci]) return;
              var obst = placed.slice();
              pk.forEach(function (b, j) { if (b && j !== ci) obst.push(b.rect); });
              pk[ci] = choose(c, ci, prj[ci], sz[ci][0], sz[ci][1], obst, sticky);
            });
          }
          pk.forEach(function (b) { if (b) hit += b.hit; });
          return { pick: pk, hit: hit };
        };
        // staying put never excuses an overlap: if the sticky layout overlaps, lay out afresh and keep whichever overlaps less
        var lay = layout(true);
        if (lay.hit > 0) { var fresh = layout(false); if (fresh.hit < lay.hit) lay = fresh; }
        // still crowded: a later label may need an earlier one to take another side first. Try starting from each label,
        // forwards and backwards, and keep the layout that overlaps least (only while something overlaps).
        for (var o0 = 0; lay.hit > 0 && o0 < grp.length && grp.length > 1; o0++) {
          [1, -1].forEach(function (dir) {
            if (!lay.hit) return;
            var ord = grp.map(function (c, j) { return ((o0 + dir * j) % grp.length + grp.length) % grp.length; });
            var alt = layout(false, ord); if (alt.hit < lay.hit) lay = alt;
          });
        }
        var pick = lay.pick;
        grp.forEach(function (c, ci) {
          var el = c.el, P = prj[ci], info = c.info = { alpha: 0, behind: !P };
          // a slide that is leaving: its labels fade and their leaders draw back to the pin
          // an arriving slide's callouts wait for its hold, in reading order like its words (runtime.css --t), so a box never
          // shows empty while the camera is still flying; a step pressed later starts at once (its --si is 0)
          var st = el.hasAttribute('data-step'), gate = 0;
          if (c.slide._enterAt && !document.documentElement.classList.contains('d3-still'))
            gate = c.slide._enterAt + 70 * (+el.style.getPropertyValue(st ? '--si' : '--i') || 0);
          var step = !c.slide.classList.contains('active') || performance.now() < gate ? 0 : st ? (el.classList.contains('shown') ? 1 : 0) : 1;
          if (snap) c.sm = step; else c.sm += (step - c.sm) * Math.min(1, dt * 7);
          if (!P) { c.g.setAttribute('opacity', '0'); el.style.opacity = '0'; el.style.visibility = 'hidden'; return; }
          var pos = layoutPos(el) || [0, 0], best = pick[ci];
          c.cur = best.key;
          var rc = best.rect;
          var tr = 'translate(' + num(rc.l - pos[0]) + 'px,' + num(rc.t - pos[1]) + 'px)';
          if (tr !== c.key) { el.style.transform = tr; c.key = tr; }
          // leader: from the point to the label's near edge, ending (here: starting) in a ring on the object
          var ax, ay;
          if (best.side === 'left') { ax = rc.r; ay = clamp(P.y, rc.t + 8, rc.b - 8); }
          else if (best.side === 'up') { ax = clamp(P.x, rc.l + 8, rc.r - 8); ay = rc.b; }
          else if (best.side === 'down') { ax = clamp(P.x, rc.l + 8, rc.r - 8); ay = rc.t; }
          else { ax = rc.l; ay = clamp(P.y, rc.t + 8, rc.b - 8); }
          var grow = 1 - Math.pow(1 - clamp(c.sm, 0, 1), 3);
          var edge = Math.min(P.X, W - P.X, P.Y, H - P.Y);
          var alpha = sst(-10, 50, edge) * aSize;
          setA(c.ln, { x1: P.x, y1: P.y, x2: P.x + (ax - P.x) * grow, y2: P.y + (ay - P.y) * grow });
          setA(c.ring, { cx: P.x, cy: P.y, r: 5.5 / k }); setA(c.dot, { cx: P.x, cy: P.y, r: 1.9 / k });
          var go = alpha * clamp(c.sm * 4, 0, 1);
          c.g.setAttribute('opacity', go < 0.004 ? '0' : go.toFixed(3));
          var ta = alpha * sst(0.35, 1, c.sm);
          var o = ta < 0.004 ? '0' : ta > 0.996 ? '1' : ta.toFixed(3);
          if (o !== c.op) { el.style.opacity = o; c.op = o; el.style.visibility = o === '0' ? 'hidden' : ''; el.style.pointerEvents = ta < 0.3 ? 'none' : ''; }
          info.X = P.X; info.Y = P.Y; info.x = P.x; info.y = P.y; info.R = P.R * k; info.alpha = ta; info.side = best.side; info.rect = rc; info.attach = [ax, ay]; info.k = k;
        });
      });
    };

    // ---------- the slide on screen: where its own words are (title, labels, floating panels) ----------
    var YIELD = 0.12, yieldRects = [], YR = document.createRange();
    var textRects = function () {
      var sl = deck.slides[deck.index()], out = [];
      if (!sl) return out;
      var add = function (r) { if (r.width > 2 && r.height > 2) out.push({ l: r.left, t: r.top, r: r.right, b: r.bottom, a: r.width * r.height }); };
      [].forEach.call(sl.children, function (el) {
        if (el.hasAttribute('data-on') || el.classList.contains('foot')) return;
        var cs = getComputedStyle(el);
        if (cs.visibility === 'hidden' || +cs.opacity < 0.3) return;
        if (/^H[1-3]$/.test(el.tagName)) { YR.selectNodeContents(el); add(YR.getBoundingClientRect()); }
        else add(el.getBoundingClientRect());
      });
      return out;
    };

    // ---------- per frame ----------
    var checked = false;
    var frame = function (dt, camState, moving, prog) {
      var changed = drive(prog == null ? 1 : prog);
      if (!checked) {   // once, early: fit every element and warn about text that will be too small
        checked = true;
        items.forEach(function (it) { if (resolve(it)) fitItem(it); });
        calls.forEach(resolveCall);
      }
      var W = window.innerWidth, H = window.innerHeight, snap = still();
      var live = [], liveC = [];
      var gate = function (it, resolver) {
        var on = it.slide.classList.contains('active'), lv = it.slide.classList.contains('leaving');
        if (!(on || lv) || !resolver(it)) { it.was = false; it.info = null; return false; }
        it.el.classList.remove('d3-pre');
        if (on && !it.was) it.sm = snap ? 1 : 0;        // arrival: the content fades in as the camera travels
        it.was = on;
        return true;
      };
      // A carrier is placed every frame, whichever slide is on: the bus-stop screen keeps showing its notice as the camera
      // passes. Its own slide being on only decides whether the page arrives (fades in with the move) or is already there.
      items.forEach(function (it) {
        if (!resolve(it)) { it.was = false; it.info = null; return; }
        var on = it.slide.classList.contains('active');
        it.el.classList.remove('d3-pre');
        if (on && !it.was) it.sm = snap || it.amb > 0.05 ? 1 : 0;
        it.was = on;
        fitItem(it); live.push(it);
      });
      calls.forEach(function (c) { if (gate(c, resolveCall)) liveC.push(c); });
      if (!live.length && !liveC.length) return changed;
      cam.updateMatrixWorld(true);
      PV.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
      var sr = stage.getBoundingClientRect(), k = sr.width / (stage.offsetWidth || 1280);
      yieldRects = live.some(function (it) { return !it.slide.classList.contains('active'); }) ? textRects() : [];
      live.forEach(function (it) { place(it, W, H, sr, k, dt, snap, !(it.slide.classList.contains('active') || it.slide.classList.contains('leaving'))); });
      if (liveC.length) placeCalls(liveC, W, H, sr, k, dt, snap, live);
      return changed;
    };
    api.onFrame.push(frame);

    // ---------- occlusion: whatever stands in front of a carrier is drawn over its words ----------
    // The words are DOM above the 3D canvas. Just before the main render, stage.js calls this: the scene is rendered once
    // more, inside the carriers' screen rectangles only, with each carrier's text area as a mask that writes transparent
    // pixels; the result, clipped to those areas, goes onto a 2D layer (#d3-fg) above the words. What stands in front of a
    // face (rain, a post, a passer-by, glass) lands on that layer; where the face is the nearest thing it stays clear.
    var fgc = document.createElement('canvas'), fgx = null, fgOn = false;
    fgc.id = 'd3-fg'; fgc.setAttribute('data-3deck', ''); fgc.setAttribute('aria-hidden', 'true');
    api.beforeRender = api.beforeRender || [];
    var seeThru = null, seeAge = 0;
    api.beforeRender.push(function (r, scn, camera) {
      var gl = r.domElement, pr = r.getPixelRatio(), Wd = gl.width, Hd = gl.height;
      if (!fgc.parentNode) { document.body.appendChild(fgc); fgx = fgc.getContext('2d'); }
      if (!fgx) return;
      if (fgc.width !== Wd || fgc.height !== Hd) { fgc.width = Wd; fgc.height = Hd; fgOn = false; }
      if (fgc.style.opacity !== gl.style.opacity) fgc.style.opacity = gl.style.opacity;
      var vis = items.filter(function (it) { return it.info && it.mask && it.info.alpha > 0.01 && !it.info.behind; });
      if (fgOn) { fgx.clearRect(0, 0, Wd, Hd); fgOn = false; }
      if (!vis.length) return;
      var x0 = Wd, y0 = Hd, x1 = 0, y1 = 0;
      vis.forEach(function (it) {
        var q = it.info.occ || it.info.quad;
        for (var i = 0; i < 8; i += 2) { x0 = Math.min(x0, q[i] * pr); x1 = Math.max(x1, q[i] * pr); y0 = Math.min(y0, q[i + 1] * pr); y1 = Math.max(y1, q[i + 1] * pr); }
      });
      x0 = Math.max(0, Math.floor(x0) - 2); y0 = Math.max(0, Math.floor(y0) - 2); x1 = Math.min(Wd, Math.ceil(x1) + 2); y1 = Math.min(Hd, Math.ceil(y1) + 2);
      if (x1 - x0 < 2 || y1 - y0 < 2) return;
      // only opaque things count as standing in front of the words. A glow, rain or anything see-through would write a
      // colour with almost no alpha; copied into the 2D layer, the browser divides by that alpha and the pixel turns into
      // a bright or coloured speck (banded where alpha steps by 1/255). They stay in the main picture, behind the words.
      if (!seeThru || ++seeAge > 60) { seeAge = 0; seeThru = []; scn.traverse(function (o) {
        var m = o.material; if (!m || m === MASKM) return;
        if ((Array.isArray(m) ? m : [m]).some(function (x) { return x.transparent || x.opacity < 1 || x.depthWrite === false || x.blending !== THREE.NormalBlending; })) seeThru.push(o);
      }); }
      var was = seeThru.map(function (o) { var v = o.visible; o.visible = false; return v; });
      vis.forEach(function (it) { it.mask.visible = true; });
      camera.layers.enable(MASKL);
      var sm = r.shadowMap.autoUpdate;
      r.shadowMap.autoUpdate = false;
      r.setScissorTest(true); r.setScissor(x0 / pr, (Hd - y1) / pr, (x1 - x0) / pr, (y1 - y0) / pr);
      r.render(scn, camera);
      r.setScissorTest(false);
      r.shadowMap.autoUpdate = sm;
      camera.layers.disable(MASKL);
      vis.forEach(function (it) { it.mask.visible = false; });
      seeThru.forEach(function (o, i) { o.visible = was[i]; });
      fgx.save(); fgx.beginPath();
      // The clip is drawn 2 px inside the mask: along the mask's own edge the 3D pass leaves a ragged line of whatever lies
      // behind the face, which over a board is the board but over the sky or the ground shows as a dotted frame.
      vis.forEach(function (it) {
        var q = it.info.occ || it.info.quad, mx = (q[0] + q[2] + q[4] + q[6]) / 4, my = (q[1] + q[3] + q[5] + q[7]) / 4;
        for (var i = 0; i < 8; i += 2) {
          var dx = mx - q[i], dy = my - q[i + 1], dl = Math.hypot(dx, dy) || 1, ix = (q[i] + dx / dl * 2.8) * pr, iy = (q[i + 1] + dy / dl * 2.8) * pr;
          if (i) fgx.lineTo(ix, iy); else fgx.moveTo(ix, iy);
        }
        fgx.closePath();
      });
      fgx.clip();
      fgx.drawImage(gl, x0, y0, x1 - x0, y1 - y0, x0, y0, x1 - x0, y1 - y0);
      fgx.restore(); fgOn = true;
    });
    // share of an anchored element's text area that something in the scene covers (read back from the occlusion layer)
    var coverOf = function (it) {
      if (!fgx || !it.info || !it.info.quad || it.info.behind) return null;
      var pr = fgc.width / (window.innerWidth || 1), q = it.info.quad.map(function (v) { return v * pr; });
      var xs = [q[0], q[2], q[4], q[6]], ys = [q[1], q[3], q[5], q[7]];
      var x0 = Math.max(0, Math.floor(Math.min.apply(0, xs))), y0 = Math.max(0, Math.floor(Math.min.apply(0, ys)));
      var x1 = Math.min(fgc.width, Math.ceil(Math.max.apply(0, xs))), y1 = Math.min(fgc.height, Math.ceil(Math.max.apply(0, ys)));
      if (x1 - x0 < 2 || y1 - y0 < 2) return null;
      var d = fgx.getImageData(x0, y0, x1 - x0, y1 - y0).data, w = x1 - x0, inn = 0, hit = 0;
      var inside = function (x, y) {
        var s = 0;
        for (var i = 0; i < 4; i++) {
          var ax = xs[i], ay = ys[i], bx = xs[(i + 1) % 4], by = ys[(i + 1) % 4], c = (bx - ax) * (y - ay) - (by - ay) * (x - ax);
          if (c !== 0) { if (s && (c > 0) !== (s > 0)) return false; s = c; }
        }
        return true;
      };
      for (var y = y0 + 1; y < y1; y += 3) for (var x = x0 + 1; x < x1; x += 3) {
        if (!inside(x, y)) continue;
        inn++; if (d[((y - y0) * w + (x - x0)) * 4 + 3] > 140) hit++;
      }
      return inn ? Math.round(hit / inn * 1000) / 1000 : null;
    };
    var areaOf = function (it) {
      if (!it.info || !it.info.quad) return null;
      var q = it.info.quad, a = 0;
      for (var i = 0; i < 4; i++) { var j = (i + 1) % 4; a += q[2 * i] * q[2 * j + 1] - q[2 * j] * q[2 * i + 1]; }
      var sr = stage.getBoundingClientRect();
      return Math.round(Math.abs(a) / 2 / (sr.width * sr.height || 1) * 1000) / 1000;
    };

    // after a window resize the shot may no longer fill the frame as intended: re-aim once the window settles
    var rt = 0;
    window.addEventListener('resize', function () {
      clearTimeout(rt);
      rt = setTimeout(function () {
        var h = window.__3deck, a = api.at[deck.index()];
        if (h && h.ok && a && (a.surface || a.points) && !h.state().moving && !h.state().frozen) h.release();
      }, 150);
    });

    // for verify: how well the page's things (shot.with) are in the picture from the live camera, within the stage's frame
    var seenLive = function (it) {
      var w = it.s && it.s.shot && it.s.shot.with;
      if (!w || !w.length) return null;
      cam.updateMatrixWorld();
      var W0 = window.innerWidth, H0 = window.innerHeight, k = Math.min(W0 / 1280, H0 / 720), hx = 1280 * k / W0, hy = 720 * k / H0, best = 0, q = new V3(), e = new V3(), P = cam.projectionMatrix.elements;
      w.forEach(function (b) {
        var z = -e.set(b[0], b[1], b[2]).applyMatrix4(cam.matrixWorldInverse).z;
        if (z <= b[3] * 0.5) return;
        q.set(b[0], b[1], b[2]).project(cam);
        best = Math.max(best, seenOne(q.x / hx, q.y / hy, b[3] * P[0] / z / hx, (b[4] == null ? b[3] : b[4]) * P[5] / z / hy));
      });
      return Math.round(best * 100) / 100;
    };
    // for verify scripts and screenshots
    window.__3deckAnchor = {
      surfaces: surfaces, points: points, camera: cam,
      // anchored elements: minPx = the settled size of the smallest text on a 720 px high screen
      items: function () {
        return items.map(function (it) {
          var r = it.el.getBoundingClientRect();
          return { k: it.k, name: it.name, surface: it.s && it.s.name, ok: it.state > 0, el: it.el, info: it.info, eff: it.eff, minPx: it.eff, fit: it.mode,
            promoted: !!it.promoted, loose: !!it.loose, tone: it.el.className.replace(/.*d3-tone-(\w+).*/, '$1'), rect: { l: r.left, t: r.top, r: r.right, b: r.bottom },
            fill: it.fill, area: areaOf(it), cover: coverOf(it), seen: seenLive(it), about: (it.s && it.s.shot && it.s.shot.about) || null };
        });
      },
      calls: function () {
        return calls.map(function (c) {
          var r = c.el.getBoundingClientRect();
          return { k: c.k, name: c.name, ok: c.state > 0, el: c.el, info: c.info, minPx: c.eff, line: c.ln, ring: c.ring, dot: c.dot,
            rect: { l: r.left, t: r.top, r: r.right, b: r.bottom } };
        });
      }
    };
    return view;
  };
})();
