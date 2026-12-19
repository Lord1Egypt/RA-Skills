/* 3deck charts: a plain <table data-chart="bar|line|share"> drawn as a chart that grows with the slide's steps.
 *
 * The table stays the source and stays in the page (visually hidden, still read by screen readers and by verify's text
 * check); the chart is an SVG marked data-3deck beside it. Without 3deck the table shows as a table.
 *
 *   header row      first cell: what the rows are; other cells: one series each (its name, with the unit if any)
 *   each body row   first cell: the category as written; other cells: the value as written. The number drawn is the first
 *                   number in the cell ("38 mm" -> 38, "1,200" -> 1200). Values are >= 0.
 *   bar             one bar per row and series, the cell's text above it, the category below
 *   line            one line per series across the rows, the cell's text at each point
 *   share           a ring, one arc per row (first value column), with the category and the cell's text beside it
 *
 * A row with data-step appears with that step: its bar rises, its stretch of line draws, its arc sweeps. The latest
 * revealed row is the current one (bright); the rest dim a little. A row the pointer focuses (hover or click; stage.js) is
 * the current one while it is focused. data-color on a row (share) or a header cell (bar,
 * line) sets that mark's colour; otherwise colours come from --d3-c0..--d3-c5 (accent, accent2, dim and their tints).
 * data-h on the table sets the chart's height in px (default: 0.55 of its width, at most 320).
 *
 * Runs before runtime.js: it wraps each table in a .d3-chart block, so the runtime treats the block as one unit of the
 * slide. The SVG is drawn the first time its slide becomes active (its width is only known then, on a carrier too).
 * A table that cannot be read keeps showing as a table; the wrapper gets data-err, which verify reports.
 */
(function () {
  var stage = document.getElementById('stage');
  if (!stage) return;
  var NS = 'http://www.w3.org/2000/svg';
  var NUM = /-?\d[\d,]*(\.\d+)?/;
  var KINDS = { bar: 1, line: 1, share: 1 };
  var charts = [];

  var el = function (tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  var txt = function (s, attrs, parent) { var t = el('text', attrs, parent); t.textContent = s; return t; };
  var clean = function (s) { return String(s || '').replace(/\s+/g, ' ').trim(); };

  // --- read the table ---
  var read = function (tb) {
    var rows = [].slice.call(tb.rows), head = null, body = [];
    rows.forEach(function (r) {
      var cells = [].slice.call(r.cells);
      if (!head && (r.parentNode.tagName === 'THEAD' || cells.every(function (c) { return c.tagName === 'TH'; }))) head = r;
      else body.push(r);
    });
    if (!body.length) return { err: 'no data rows' };
    var ncol = Math.max.apply(null, body.map(function (r) { return r.cells.length; }));
    if (ncol < 2) return { err: 'each row needs a category cell and at least one value cell' };
    var series = [];
    for (var j = 1; j < ncol; j++) {
      var hc = head && head.cells[j];
      series.push({ name: hc ? clean(hc.textContent) : '', color: hc && hc.getAttribute('data-color') });
    }
    var out = [], err = null;
    body.forEach(function (r, i) {
      var vals = [];
      for (var j = 1; j < ncol; j++) {
        var c = r.cells[j], t = c ? clean(c.textContent) : '', m = NUM.exec(t);
        if (!m) { err = err || 'row ' + (i + 1) + ' column ' + (j + 1) + ': no number in "' + t + '"'; vals.push({ v: 0, t: t }); continue; }
        var v = parseFloat(m[0].replace(/,/g, ''));
        if (v < 0) err = err || 'row ' + (i + 1) + ': values are >= 0 ("' + t + '")';
        vals.push({ v: Math.max(0, v), t: t });
      }
      out.push({ tr: r, label: clean(r.cells[0].textContent), vals: vals, color: r.getAttribute('data-color') });
    });
    if (err) return { err: err };
    return { head: head ? clean(head.cells[0].textContent) : '', series: series, rows: out };
  };

  // --- wrap every chart table now, before runtime.js tags the slide ---
  [].slice.call(stage.querySelectorAll('table[data-chart]')).forEach(function (tb) {
    var kind = (tb.getAttribute('data-chart') || 'bar').trim().toLowerCase();
    var wrap = document.createElement('div');
    wrap.className = 'd3-chart d3-chart-' + kind;
    tb.parentNode.insertBefore(wrap, tb);
    wrap.appendChild(tb);
    var c = { tb: tb, wrap: wrap, kind: kind, sl: tb.closest('.slide'), w: 0, gates: [] };
    // a chart inside a block that appears on a later step waits for that step
    for (var e = wrap.parentElement; e && e !== c.sl; e = e.parentElement) if (e.hasAttribute('data-step')) c.gates.push(e);
    if (tb.hasAttribute('data-step')) c.gates.push(tb);
    var d = KINDS[kind] ? read(tb) : { err: 'data-chart is bar, line or share, not "' + kind + '"' };
    if (d.err) { wrap.setAttribute('data-err', d.err); console.warn('[3deck] chart: ' + d.err); return; }
    c.d = d;
    wrap.classList.add('d3-chart-on');    // hides the table (anchor.css keeps it for screen readers)
    charts.push(c);
  });
  if (!charts.length) { window.__3deckCharts = []; return; }

  var colorOf = function (k, own) { return own || 'var(--d3-c' + (k % 6) + ')'; };

  // --- draw ---
  var draw = function (c) {
    var w = c.wrap.clientWidth;
    if (!w || w === c.w) return;
    c.w = w;
    if (c.svg) c.svg.remove();
    var hAttr = +c.tb.getAttribute('data-h');
    var h = hAttr > 0 ? hAttr : Math.min(320, Math.round(w * 0.55));
    var svg = el('svg', { width: w, height: h, viewBox: '0 0 ' + w + ' ' + h, 'data-3deck': '', 'aria-hidden': 'true', class: 'd3-chart-svg' });
    c.svg = svg; c.marks = [];
    var d = c.d, rows = d.rows, ns = d.series.length;
    // each row's hit area: its column (bar, line) or its legend line (share), so the pointer finds the row anywhere in it
    var hit = function (g, x, y, hw, hh) { var r = el('rect', { x: x, y: y, width: Math.max(1, hw), height: Math.max(1, hh), class: 'd3-hit' }); g.insertBefore(r, g.firstChild); };
    var mark = function (row, node, i) { node.classList.add('d3-mk'); node._tr = row.tr; node.style.setProperty('--ci', i); c.marks.push({ tr: row.tr, n: node }); return node; };

    if (c.kind === 'share') {
      var tot = rows.reduce(function (a, r) { return a + r.vals[0].v; }, 0) || 1;
      var R = Math.min(h / 2 - 6, w * 0.22), cx = R + 6, cy = h / 2, sw = Math.max(14, R * 0.3), r0 = R - sw / 2;
      el('circle', { cx: cx, cy: cy, r: r0, fill: 'none', class: 'd3-track', 'stroke-width': sw }, svg);
      var acc = 0, lx = cx + R + 28, lh = Math.min(44, (h - 8) / rows.length), ly0 = cy - lh * rows.length / 2 + lh / 2;
      rows.forEach(function (r, i) {
        var f = r.vals[0].v / tot, g = el('g', { class: 'd3-row' }, svg);
        var arc = el('circle', { cx: cx, cy: cy, r: r0, fill: 'none', pathLength: 100, 'stroke-width': sw, transform: 'rotate(' + (-90 + acc * 360) + ' ' + cx + ' ' + cy + ')',
          style: 'stroke:' + colorOf(i, r.color) + ';--len:' + Math.max(0, f * 100 - (rows.length > 1 ? 0.6 : 0)).toFixed(2) }, g);
        arc.classList.add('d3-arc');
        acc += f;
        var y = ly0 + i * lh;
        el('rect', { x: lx, y: y - 7, width: 14, height: 14, rx: 3, style: 'fill:' + colorOf(i, r.color) }, g);
        txt(r.label, { x: lx + 24, y: y, class: 'd3-lab', 'dominant-baseline': 'central' }, g);
        txt(r.vals[0].t, { x: w - 4, y: y, class: 'd3-val', 'text-anchor': 'end', 'dominant-baseline': 'central' }, g);
        hit(g, lx - 6, y - lh / 2, w - lx + 6, lh);
        mark(r, g, i);
      });
    } else {
      var top = ns > 1 || d.series[0].name ? 30 : 8, bot = 30, pad = 6, ph = h - top - bot - 22;
      var max = 0;
      rows.forEach(function (r) { r.vals.forEach(function (v) { max = Math.max(max, v.v); }); });
      max = max || 1;
      // series names: a small legend on the top line (the unit lives there too)
      var lgx = pad;
      d.series.forEach(function (s, j) {
        if (!s.name) return;
        el('rect', { x: lgx, y: 6, width: 12, height: 12, rx: 2, style: 'fill:' + colorOf(j, s.color) }, svg);
        var t = txt(s.name, { x: lgx + 18, y: 12, class: 'd3-lab d3-unit', 'dominant-baseline': 'central' }, svg);
        lgx += 18 + Math.max(40, (t.getComputedTextLength ? t.getComputedTextLength() : s.name.length * 8)) + 22;
      });
      var y0 = top + 22 + ph, slot = (w - pad * 2) / rows.length;
      for (var q = 1; q <= 3; q++) el('line', { x1: pad, x2: w - pad, y1: y0 - ph * q / 3, y2: y0 - ph * q / 3, class: 'd3-grid' }, svg);
      el('line', { x1: pad, x2: w - pad, y1: y0, y2: y0, class: 'd3-base' }, svg);
      rows.forEach(function (r, i) {
        txt(r.label, { x: pad + slot * (i + 0.5), y: y0 + 18, class: 'd3-lab', 'text-anchor': 'middle', 'dominant-baseline': 'central' }, svg);
      });
      if (c.kind === 'bar') {
        var bw = Math.min(64, slot * 0.62 / ns);
        rows.forEach(function (r, i) {
          var g = el('g', { class: 'd3-row' }, svg);
          r.vals.forEach(function (v, j) {
            var bh = Math.max(2, ph * v.v / max), x = pad + slot * (i + 0.5) - bw * ns / 2 + bw * j;
            var b = el('rect', { x: x + 1, y: y0 - bh, width: bw - 2, height: bh, rx: 2, style: 'fill:' + colorOf(j, d.series[j].color) }, g);
            b.classList.add('d3-bar');
            txt(v.t, { x: x + bw / 2, y: y0 - bh - 10, class: 'd3-val', 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g);
          });
          hit(g, pad + slot * i, top, slot, h - top);
          mark(r, g, i);
        });
      } else {
        var px = function (i) { return pad + slot * (i + 0.5); }, py = function (v) { return y0 - ph * v / max; };
        rows.forEach(function (r, i) {
          var g = el('g', { class: 'd3-row' }, svg);
          r.vals.forEach(function (v, j) {
            if (i > 0) {
              var s = el('line', { x1: px(i - 1), y1: py(rows[i - 1].vals[j].v), x2: px(i), y2: py(v.v), pathLength: 1, style: 'stroke:' + colorOf(j, d.series[j].color) }, g);
              s.classList.add('d3-seg');
            }
            el('circle', { cx: px(i), cy: py(v.v), r: 5, style: 'fill:' + colorOf(j, d.series[j].color), class: 'd3-dot' }, g);
            txt(v.t, { x: px(i), y: py(v.v) - 16, class: 'd3-val', 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g);
          });
          hit(g, pad + slot * i, top, slot, h - top);
          mark(r, g, i);
        });
      }
    }
    c.wrap.appendChild(svg);
    sync(c);
  };

  // --- follow the slide: a row's mark is on when its slide is active and the row is not a hidden step ---
  var sync = function (c) {
    if (!c.marks) return;
    // a leaving slide keeps its marks while it fades; they reset once it is gone, so the next visit grows them again
    var act = c.sl && (c.sl.classList.contains('active') || c.sl.classList.contains('leaving')) &&
      c.gates.every(function (g) { return g.classList.contains('shown'); }), best = -1, cur = null;
    c.marks.forEach(function (m) {
      var st = m.tr.hasAttribute('data-step'), on = act && (!st || m.tr.classList.contains('shown'));
      m.n.classList.toggle('on', on);
      if (on && st && (m.tr._step || 0) >= best) { best = m.tr._step || 0; cur = m; }
    });
    // a row the pointer focuses (stage.js: hover or click, .d3-focus) is the current one while it is focused
    c.marks.forEach(function (m) { if (m.n.classList.contains('on') && m.tr.classList.contains('d3-focus')) cur = m; });
    c.wrap.classList.toggle('d3-has-cur', !!cur);
    c.marks.forEach(function (m) { m.n.classList.toggle('cur', m === cur); });
  };
  var watch = new MutationObserver(function (list) {
    var seen = [];
    list.forEach(function (rec) {
      charts.forEach(function (c) {
        if (seen.indexOf(c) >= 0) return;
        if (rec.target === c.sl || c.gates.indexOf(rec.target) >= 0 || (c.marks && c.tb.contains(rec.target))) { seen.push(c); }
      });
    });
    seen.forEach(function (c) {
      if (c.sl.classList.contains('active')) {
        if (!c.svg) {
          // first view: draw at zero, then switch the marks on next frame so they grow
          draw(c); c.marks.forEach(function (m) { m.n.classList.remove('on'); });
          requestAnimationFrame(function () { requestAnimationFrame(function () { sync(c); }); });
          return;
        }
        draw(c);
      }
      sync(c);
    });
  });
  charts.forEach(function (c) {
    if (c.sl) watch.observe(c.sl, { attributes: true, attributeFilter: ['class'] });
    [].slice.call(c.tb.querySelectorAll('tr')).concat(c.gates).forEach(function (tr) { watch.observe(tr, { attributes: true, attributeFilter: ['class'] }); });
  });

  // verify.mjs: what each chart drew
  window.__3deckCharts = charts;
  window.__3deckChartState = function () {
    return [].slice.call(stage.querySelectorAll('.d3-chart')).map(function (w) {
      var c = charts.filter(function (x) { return x.wrap === w; })[0];
      return { slide: deck && deck.slides ? deck.slides.indexOf(w.closest('.slide')) : -1, kind: (w.className.match(/d3-chart-(bar|line|share)/) || [])[1] || '',
        err: w.getAttribute('data-err') || '', rows: c ? c.d.rows.length : 0, drawn: !!(c && c.svg), marks: c && c.marks ? c.marks.length : 0, w: c ? c.w : 0 };
    });
  };
})();
