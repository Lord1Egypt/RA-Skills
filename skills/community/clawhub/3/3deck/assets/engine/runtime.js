/* 3deck runtime: navigation for a 1280×720 slide deck.
 *
 * The deck is <div id="stage"> holding <section class="slide"> children. This file owns keys, touch,
 * builds ([data-step]), the table of contents, the counter and the URL hash. It never changes slide text.
 *
 * Events on document:
 *   deck:before {from, to, dir, showAll, hold}  listeners may raise detail.hold (ms) to delay the entrance
 *   deck:step   {index, k}
 *   deck:land   {index}  a press came while the page was still arriving: end the move now, the words come in at once
 * API: window.deck = {slides, info, index(), go(n), next(), back(), toast(text)}
 */
(function () {
  var W = 1280, H = 720;
  var root = document.documentElement;
  var stage = document.getElementById('stage');
  if (!stage) return;
  root.classList.add('d3');
  var slides = [].slice.call(stage.children).filter(function (el) { return el.classList.contains('slide'); });
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var i = 0;
  // UI words follow the deck's own language: <html lang="zh-…"> gets Chinese, anything else English
  var zh = /^zh/i.test(root.lang || '');
  var T = zh ? {
    prev: '上一步', next: '下一步', toc: '目录', fs: '全屏', page: function (k) { return '第 ' + k + ' 页'; },
    keys: '← → 翻页 · Shift 跳页 · G 目录 · F 全屏 · M 动效开关 · B 黑屏', on: '动效：开', off: '动效：关',
    turn: '把手机横过来看'
  } : {
    prev: 'Previous', next: 'Next', toc: 'Contents', fs: 'Full screen', page: function (k) { return 'Slide ' + k; },
    keys: '← → navigate · Shift skip a slide · G contents · F full screen · M motion on/off · B black screen', on: 'Motion on', off: 'Motion off',
    turn: 'Turn your phone sideways'
  };

  var mk = function (tag, id, html, parent) {
    var el = document.createElement(tag);
    if (id) el.id = id;
    el.setAttribute('data-3deck', '');
    if (html) el.innerHTML = html;
    (parent || document.body).appendChild(el);
    return el;
  };
  var esc = function (s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;'); };

  // --- what each slide is: cover, end or a page of a chapter ---
  var info = slides.map(function (sl, k) {
    var kind = sl.classList.contains('cover') ? 'cover' : sl.classList.contains('end') ? 'end' : 'page';
    var head = sl.querySelector('h1, h2, .title');
    var name = sl.getAttribute('data-name') || (head ? head.textContent.trim() : '') || T.page(k + 1);
    return { index: k, kind: kind, chapter: sl.getAttribute('data-chapter') || '', name: name.replace(/\s+/g, ' ') };
  });

  // --- builds: [data-step="n"] shows on the n-th press; everything else rises in, in reading order ---
  // the numbers are ranked, so a gap (0, 2, 3) never costs a press that shows nothing: el._step is 1..n, sl._max is n
  slides.forEach(function (sl) {
    sl._steps = [].slice.call(sl.querySelectorAll('[data-step]'));
    var vals = [];
    sl._steps.forEach(function (el) { var v = +el.getAttribute('data-step') || 0; if (v > 0 && vals.indexOf(v) < 0) vals.push(v); });
    vals.sort(function (a, b) { return a - b; });
    sl._steps.forEach(function (el) { el._step = vals.indexOf(+el.getAttribute('data-step') || 0) + 1; });
    sl._max = vals.length;
    sl._s = 0;
  });
  // --- motion tags: runtime.css animates .d3-u (panels, arrows, plain blocks) and .d3-l (lines inside a panel) ---
  var STEP = 'data-step';
  var tag = function (sl) {
    var n = 0, kids = function (el) { return [].slice.call(el.children).filter(function (c) { return !c.hasAttribute('data-3deck'); }); };
    var unit = function (el) {
      el.classList.add('d3-u');
      if (!el.hasAttribute(STEP)) el.style.setProperty('--i', Math.min(n++, 6));
      if (el.classList.contains('glass')) lines(el);
    };
    var lines = function (panel) {
      var k = 0;
      kids(panel).forEach(function (c) {
        var list = /^(UL|OL)$/.test(c.tagName) || c.classList.contains('tl') ? kids(c) : [c];
        list.forEach(function (l) { l.classList.add('d3-l'); l.style.setProperty('--k', Math.min(k++, 6)); });
      });
    };
    var walk = function (el) {
      kids(el).forEach(function (c) {
        if (c.hasAttribute(STEP) || c.classList.contains('glass') || c.matches('.ar, .arr, hr, .rule')) unit(c);
        else if (c.querySelector('.glass') || /^(UL|OL)$/.test(c.tagName)) { c.classList.add('d3-wrap'); walk(c); }
        else unit(c);
      });
    };
    walk(sl);
    sl._n = n;
    [].slice.call(sl.querySelectorAll('svg path, svg line, svg polyline, svg polygon, svg circle, svg rect, svg ellipse')).forEach(function (p) {
      p.setAttribute('pathLength', '1'); p.classList.add('d3-p');
    });
  };

  slides.forEach(tag);

  // --- lean: words that lie back and run away from the eye, like an opening crawl ---
  // <section data-lean> leans everything on the slide but its footer; data-lean on a top-level block leans that block. The
  // blocks tilt back about one line at the foot of the words, so the last line stays where it was written and the rest
  // recedes. The tilt starts at LEAN_MAX and eases back, in steps, until every line still reads at LEAN_READ px on a 720 px
  // high screen (a line already set smaller than that keeps five sixths of its size). sl._lean = { deg, minPx } is what verify reads.
  var LEAN_MAX = 40, LEAN_MIN = 16, LEAN_READ = 14;
  // a panel (any background, or a blur behind it) does not lean: a tilted card reads as a skewed shape, not as words lying back
  var isPanel = function (c) {
    var cs = getComputedStyle(c), m = (cs.backgroundColor.match(/[\d.]+/g) || []).map(Number);
    var a = m.length > 3 ? m[3] : m.length === 3 ? 1 : 0, bf = cs.backdropFilter || cs.webkitBackdropFilter || 'none';
    return a > 0.05 || cs.backgroundImage !== 'none' || bf !== 'none';
  };
  var leanBlocks = function (sl) {
    var all = [].slice.call(sl.children).filter(function (c) { return !c.hasAttribute('data-3deck') && !c.classList.contains('foot') && !isPanel(c); });
    return sl.hasAttribute('data-lean') ? all : all.filter(function (c) { return c.hasAttribute('data-lean'); });
  };
  var lineRects = function (els) {
    var out = [], rg = document.createRange();
    els.forEach(function (el) {
      var tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), n;
      while ((n = tw.nextNode())) {
        if (!n.nodeValue.trim()) continue;
        rg.selectNodeContents(n);
        var fs = parseFloat(getComputedStyle(n.parentElement).fontSize) || 16;
        [].slice.call(rg.getClientRects()).forEach(function (r) { if (r.width > 0.5) out.push({ h: r.height, fs: fs, l: r.left, r: r.right }); });
      }
    });
    return out;
  };
  var leanAll = function () {
    slides.forEach(function (sl) {
      var bs = leanBlocks(sl);
      if (!bs.length) return;
      sl.classList.remove('d3-lean');
      var yb = 0;
      bs.forEach(function (b) { yb = Math.max(yb, b.offsetTop + b.offsetHeight); });
      bs.forEach(function (b) { b.classList.add('d3-leaned'); b.style.transformOrigin = '50% ' + (yb - b.offsetTop) + 'px'; });
      var flat = lineRects(bs), deg = LEAN_MAX, minPx = 0, ok = false;
      // the words run toward a point above their own middle, not the slide's: words set to one side lean straight back, not askew
      var sr = sl.getBoundingClientRect(), kk = sr.width / W || 1, xl = 1e9, xr = -1e9;
      flat.forEach(function (r) { xl = Math.min(xl, r.l); xr = Math.max(xr, r.r); });
      if (xr > xl) sl.style.perspectiveOrigin = ((xl + xr) / 2 - sr.left) / kk + 'px 10%';
      sl.classList.add('d3-lean');
      for (; deg >= LEAN_MIN; deg -= 4) {
        sl.style.setProperty('--lean', deg + 'deg');
        var now = lineRects(bs);
        minPx = 1e9;
        // a line already set small (a kicker, a caption) may lose a sixth of its size; any other keeps LEAN_READ px
        ok = true;
        for (var q = 0; q < now.length && q < flat.length; q++) {
          var px = now[q].fs * now[q].h / (flat[q].h || 1);
          minPx = Math.min(minPx, px);
          if (px < Math.min(LEAN_READ, now[q].fs * 0.85)) ok = false;
        }
        if (ok) break;
      }
      if (deg < LEAN_MIN) { deg = LEAN_MIN; sl.style.setProperty('--lean', deg + 'deg'); }
      sl._lean = { deg: deg, minPx: Math.round(minPx * 10) / 10, ok: ok };
    });
  };
  leanAll();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(leanAll);
  window.addEventListener('load', leanAll);

  // --- count-up: only [data-count] elements. The text is always restored to the original string. ---
  var counts = [].slice.call(stage.querySelectorAll('[data-count]'));
  counts.forEach(function (el) { el._orig = el.textContent; });
  var stopCount = function (el) {
    if (el._raf) cancelAnimationFrame(el._raf);
    clearTimeout(el._ct);
    el._raf = 0; el._run = 0;
    if (el._orig !== undefined && el.textContent !== el._orig) el.textContent = el._orig;
  };
  var stopCounts = function () { counts.forEach(stopCount); };
  var startCount = function (el, delay) {
    stopCount(el);
    if (reduce || root.classList.contains('d3-still')) return;
    var orig = el._orig, m = /\d[\d,]*(\.\d+)?/.exec(orig);
    if (!m) return;
    var raw = m[0], dec = m[1] ? m[1].length - 1 : 0, grp = raw.indexOf(',') >= 0;
    var to = parseFloat(raw.replace(/,/g, ''));
    if (!isFinite(to) || to === 0) return;
    var fmt = function (v) {
      var s = v.toFixed(dec);
      if (grp) { var p = s.split('.'); p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ','); s = p.join('.'); }
      return orig.slice(0, m.index) + s + orig.slice(m.index + raw.length);
    };
    var tok = el._run = {};
    el.textContent = fmt(0);
    el._ct = setTimeout(function () {
      var t0 = performance.now(), dur = 700;
      var tick = function (now) {
        if (el._run !== tok) return;
        var p = Math.min(1, (now - t0) / dur);
        if (p >= 1) { stopCount(el); return; }
        el.textContent = fmt(to * (1 - Math.pow(1 - p, 4)));
        el._raf = requestAnimationFrame(tick);
      };
      el._raf = requestAnimationFrame(tick);
    }, delay);
  };
  // start the counts that are visible on slide sl; steps that are not yet shown wait for their press
  var countSlide = function (sl, delay) {
    counts.forEach(function (el) {
      if (!sl.contains(el)) return;
      var st = el.closest('[' + STEP + ']');
      if (st && !st.classList.contains('shown')) return;
      startCount(el, delay);
    });
  };

  var setStep = function (sl, k) {
    sl._s = k;
    sl._steps.forEach(function (el) { el.classList.toggle('shown', el._step <= k); });
  };
  // when a build step is pressed: new steps start now (no hold), count-ups inside them start with them
  var press = function (sl, k) {
    var was = sl._s;
    stopCounts();
    sl.style.setProperty('--sd', '0ms');
    sl._steps.forEach(function (el) { el.style.setProperty('--si', 0); });
    setStep(sl, k);
    sl._steps.forEach(function (el) {
      if (!el.classList.contains('shown') || el._step <= was) return;
      [].slice.call(el.querySelectorAll('[data-count]')).concat(el.hasAttribute('data-count') ? [el] : []).forEach(function (c) { startCount(c, 260); });
    });
  };

  // --- chrome: controls, counter, progress, contents, toast, image zoom ---
  var ui = mk('div', 'd3-ui',
    '<button id="d3-prev" aria-label="' + T.prev + '">‹</button><span id="d3-cnt"></span><button id="d3-next" aria-label="' + T.next + '">›</button>' +
    '<button id="d3-toc-btn" aria-label="' + T.toc + '">☰</button><button id="d3-fs" aria-label="' + T.fs + '">⛶</button>');
  var prog = mk('div', 'd3-prog');
  var toc = mk('div', 'd3-toc', '<div class="box"><h3>' + T.toc + '</h3><ol></ol><p class="keys">' + T.keys + '</p></div>');
  var toast = mk('div', 'd3-toast');
  var lb = mk('div', 'd3-lb', '<img alt="">');
  var black = mk('div', 'd3-black');
  // a phone held upright fits the 16:9 stage into a strip too small to read; runtime.css shows this under it only then
  mk('div', 'd3-turn', '<i></i><span>' + T.turn + '</span>').setAttribute('aria-hidden', 'true');
  black.onclick = function () { black.classList.remove('on'); };
  var cnt = ui.querySelector('#d3-cnt');
  var ol = toc.querySelector('ol');
  info.forEach(function (it, k) {
    var li = document.createElement('li');
    li.innerHTML = '<b>' + (k + 1) + '</b>' + esc(it.chapter && it.kind === 'page' ? it.chapter + ' · ' + it.name : it.name);
    li.addEventListener('click', function () { toc.classList.remove('open'); if (k !== i) go(k, k > i ? 1 : -1, k < i); });
    ol.appendChild(li);
  });
  var say = function (t) {
    toast.textContent = t;
    toast.classList.add('on');
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { toast.classList.remove('on'); }, 1600);
  };

  [].slice.call(stage.querySelectorAll('img[data-zoom]')).forEach(function (img) {
    img.addEventListener('click', function (e) {
      e.stopPropagation();
      lb.querySelector('img').src = img.src;
      lb.classList.add('open');
    });
  });
  lb.addEventListener('click', function () { lb.classList.remove('open'); });
  toc.addEventListener('click', function (e) { if (e.target === toc) toc.classList.remove('open'); });

  // --- moving between slides ---
  function go(n, dir, showAll) {
    if (n < 0 || n >= slides.length) return;
    var prev = slides[i], sl = slides[n];
    var ev = new CustomEvent('deck:before', { detail: { from: i, to: n, dir: dir, showAll: !!showAll, hold: 0 } });
    document.dispatchEvent(ev);
    var hold = reduce ? 0 : Math.max(0, ev.detail.hold | 0);
    var rev = dir < 0;
    heading = n === i ? 0 : dir;
    stopCounts();
    if (prev !== sl) {
      prev.classList.toggle('d3-rev', rev);
      prev.style.setProperty('--ld', Math.round(Math.min(600, Math.max(350, hold * .8))) + 'ms');
      prev.classList.remove('active', 'leaving');
      void prev.offsetWidth;
      prev.classList.add('leaving');
      clearTimeout(prev._lt);
      prev._lt = setTimeout(function () { prev.classList.remove('leaving'); }, Math.max(450, Math.min(hold, 900) + 300));
    }
    clearTimeout(sl._lt);
    sl.classList.remove('leaving', 'active');
    sl.style.setProperty('--hold', hold + 'ms');
    sl._enterAt = performance.now() + hold;   // when the slide's words start to come in (anchor.js holds its callouts until then)
    sl.style.setProperty('--sd', hold + 'ms');
    sl.classList.toggle('d3-rev', rev);
    setStep(sl, showAll ? sl._max : 0);
    sl._steps.forEach(function (el) { el.style.setProperty('--si', showAll ? Math.min(sl._n + el._step, 6) : 0); });
    countSlide(sl, hold + 260);
    void sl.offsetWidth; // restart the entrance
    sl.classList.add('active');
    i = n;
    cnt.textContent = (i + 1) + ' / ' + slides.length;
    prog.style.width = ((i + 1) / slides.length * 100) + '%';
    [].slice.call(ol.children).forEach(function (li, k) { li.classList.toggle('cur', k === i); });
    try { history.replaceState(null, '', '#' + (i + 1)); } catch (e) {}
  }
  function next() {
    var sl = slides[i];
    if (sl._s < sl._max) {
      press(sl, sl._s + 1);
      document.dispatchEvent(new CustomEvent('deck:step', { detail: { index: i, k: sl._s } }));
    } else go(i + 1, 1, false);
  }
  function back() {
    var sl = slides[i];
    if (sl._s > 0) {
      press(sl, sl._s - 1);
      document.dispatchEvent(new CustomEvent('deck:step', { detail: { index: i, k: sl._s } }));
    } else go(i - 1, -1, true);
  }

  // --- a press while the page is still arriving lands it instead of turning on ---
  // A nervous double press, or a clicker pressed again during a long move, must not skip a page. While the words still wait
  // for the camera (before _enterAt), another press the same way ends the move at once and brings the words in. Only presenter
  // input (keys, the ‹ › buttons, swipes) does this; deck.next() and deck.back() always turn the page.
  var heading = 0;   // the way the last page turn went: 1 forward, -1 back, 0 none
  var arriving = function (dir) { return dir === heading && performance.now() < (slides[i]._enterAt || 0); };
  var land = function () {
    var sl = slides[i];
    heading = 0;
    slides.forEach(function (s) { if (s !== sl) { clearTimeout(s._lt); s.classList.remove('leaving'); } });
    sl.style.setProperty('--hold', '0ms');
    sl.style.setProperty('--sd', '0ms');
    sl._enterAt = performance.now();
    sl.classList.remove('active');
    void sl.offsetWidth;   // restart the entrance with no wait; the words were still waiting, so nothing on screen jumps
    sl.classList.add('active');
    stopCounts();
    countSlide(sl, 260);
    document.dispatchEvent(new CustomEvent('deck:land', { detail: { index: i } }));
  };
  var fwd = function () { if (arriving(1)) land(); else next(); };
  var bwd = function () { if (arriving(-1)) land(); else back(); };

  // --- scale the 1280×720 stage to the window ---
  function fit() {
    // scale about the top-left corner, then place that corner so the scaled stage sits in the middle
    var w = window.innerWidth, h = window.innerHeight, s = Math.min(w / W, h / H);
    stage.style.left = (w - W * s) / 2 + 'px';
    stage.style.top = (h - H * s) / 2 + 'px';
    stage.style.transform = 'scale(' + s + ')';
  }
  window.addEventListener('resize', fit);
  fit();

  var fs = function () {
    if (!document.fullscreenElement) { if (root.requestFullscreen) root.requestFullscreen(); }
    else if (document.exitFullscreen) document.exitFullscreen();
  };

  document.addEventListener('keydown', function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var k = e.key;
    // B or . blacks the screen (the blackout button on most clickers). B, ., Escape or a page-turn key brings the slide back
    // without turning the page; other keys do nothing while it is black
    if (black.classList.contains('on')) {
      if (/^(b|B|\.|Escape|Arrow(Left|Right|Up|Down)|Page(Up|Down)| |Enter|Backspace|Home|End)$/.test(k)) { e.preventDefault(); black.classList.remove('on'); }
      return;
    }
    if (k === 'b' || k === 'B' || k === '.') { e.preventDefault(); black.classList.add('on'); return; }
    if (lb.classList.contains('open')) { if (k === 'Escape' || k === ' ' || k === 'Enter') { e.preventDefault(); lb.classList.remove('open'); } return; }
    if (toc.classList.contains('open')) { if (k === 'Escape' || k === 'g' || k === 'G') { e.preventDefault(); toc.classList.remove('open'); } return; }
    if (k === 'ArrowRight' || k === 'ArrowDown' || k === 'PageDown' || k === ' ' || k === 'Enter') {
      e.preventDefault();
      if (e.shiftKey) go(i + 1, 1, false); else fwd();
    } else if (k === 'ArrowLeft' || k === 'ArrowUp' || k === 'PageUp' || k === 'Backspace') {
      e.preventDefault();
      if (e.shiftKey) go(i - 1, -1, true); else bwd();
    } else if (k === 'Home') go(0, -1, false);
    else if (k === 'End') go(slides.length - 1, 1, true);
    else if (k === 'g' || k === 'G' || k === 'Escape') toc.classList.add('open');
    else if (k === 'f' || k === 'F') fs();
  });
  ui.querySelector('#d3-prev').onclick = bwd;
  ui.querySelector('#d3-next').onclick = fwd;
  ui.querySelector('#d3-toc-btn').onclick = function () { toc.classList.add('open'); };
  ui.querySelector('#d3-fs').onclick = fs;

  var idle;
  document.addEventListener('mousemove', function () {
    document.body.classList.add('d3-moving');
    clearTimeout(idle);
    idle = setTimeout(function () { document.body.classList.remove('d3-moving'); }, 2000);
  });
  var sx = null;
  document.addEventListener('touchstart', function (e) { sx = e.touches[0].clientX; }, { passive: true });
  document.addEventListener('touchend', function (e) {
    if (sx === null) return;
    var dx = e.changedTouches[0].clientX - sx;
    sx = null;
    if (Math.abs(dx) > 40) { if (dx < 0) fwd(); else bwd(); }
  }, { passive: true });

  window.deck = {
    slides: slides, info: info, lang: zh ? 'zh' : 'en', t: T,
    index: function () { return i; },
    go: function (n) { if (n !== i) go(n, n > i ? 1 : -1, n < i); },
    next: next, back: back, toast: say
  };

  // Start where the hash points, after every other script has registered its listeners.
  var start = Math.max(0, Math.min(slides.length - 1, (parseInt(location.hash.slice(1), 10) || 1) - 1));
  var boot = function () { go(start, 1, false); };
  if (document.readyState === 'complete') setTimeout(boot, 0); else window.addEventListener('load', boot);
})();
