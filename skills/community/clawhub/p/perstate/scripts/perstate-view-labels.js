// Embedded into the file:// viewer. All positions, including text metrics, are
// in CSS pixels; Sigma already scales its canvas context for the device ratio.
function installGraphLabels(renderer, graph, selection, stats, palette) {
  const ctx = renderer.getCanvases().labels.getContext("2d");
  const dense = graph.order > 180;
  const fontSize = dense ? 12 : 14;
  const font = `${fontSize}px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`;
  const labelFont = p => p.compact ? '600 12px ui-monospace, Menlo, monospace' : `${p.active || p.data.size > 6 ? 600 : 450} ${font}`;
  const segmenter = typeof Intl.Segmenter === "function" ? new Intl.Segmenter() : null;
  let hovered = null;

  // Rank once. Stable tie-breaking avoids dependence on file system order or
  // concentrating all labels around the same part of a regular graph.
  const ranked = graph.mapNodes((id, data) => ({ id, data, degree: graph.degree(id), tie: hash32(id) }));
  ranked.sort((a, b) => b.degree - a.degree || a.tie - b.tie);

  function measure(point, active, maxWidth) {
    const cache = point.compact ? "moduleText" : active ? "activeText" : "normalText";
    if (point[cache]?.limit === maxWidth) return point[cache];
    ctx.font = labelFont(point);
    let text = point.compact ? moduleName(point.data.community) : point.data.label.replace(/\s+/gu, " ").trim() || point.data.id;
    if (ctx.measureText(text).width > maxWidth) {
      // Keep whole graphemes (including joined emoji) and leave the original
      // label untouched for the full document preview.
      const parts = segmenter ? segmenter.segment(text) : text;
      let prefix = "";
      for (const part of parts) {
        const next = prefix + (part.segment ?? part);
        if (ctx.measureText(next + "…").width > maxWidth) break;
        prefix = next;
      }
      text = prefix + "…";
    }
    // Advance width alone misses overhangs and tall combining marks. Measure
    // from the same center and middle baseline that paint() will use.
    const m = ctx.measureText(text);
    const width = Math.ceil(Math.max(m.width, 2 * m.actualBoundingBoxLeft, 2 * m.actualBoundingBoxRight));
    const height = Math.ceil(Math.max(fontSize, 2 * m.actualBoundingBoxAscent, 2 * m.actualBoundingBoxDescent));
    return point[cache] = { text, width, height, limit: maxWidth };
  }

  // A summed-area occupancy map lets us test a whole candidate rectangle in
  // four reads, regardless of the number of dots under a long label.
  function obstacles(width, height, visible) {
    const step = 4;
    const stride = Math.ceil(width / step) + 1;
    const rows = Math.ceil(height / step) + 1;
    const map = new Int32Array(stride * rows);
    for (const p of visible) {
      const r = p.r + (p.important ? 4 : 1);
      const left = Math.max(1, 1 + Math.floor((p.x - r) / step));
      const right = Math.min(stride, 1 + Math.ceil((p.x + r) / step));
      const bottom = Math.min(rows, 1 + Math.ceil((p.y + r) / step));
      for (let y = Math.max(1, 1 + Math.floor((p.y - r) / step)); y < bottom; y++) {
        map.fill(1, y * stride + left, y * stride + right);
      }
    }
    for (let y = 1; y < rows; y++) {
      let total = 0;
      for (let i = y * stride + 1; i < (y + 1) * stride; i++) {
        total += map[i];
        map[i] = total + map[i - stride];
      }
    }
    return (box) => {
      const x1 = Math.floor(box.left / step), x2 = Math.ceil(box.right / step);
      const y1 = Math.floor(box.top / step) * stride, y2 = Math.ceil(box.bottom / step) * stride;
      return map[y2 + x2] - map[y2 + x1] - map[y1 + x2] + map[y1 + x1];
    };
  }

  function mark(p) {
    const color = palette.clusters && !p.active ? palette.colors[p.data.community] || palette.muted
      : p.active || (palette.overview && !p.important) ? palette.accent
      : palette.overview ? palette.point : nodeColor(p.data.group);
    if (p.important || p.data.size > 6 || palette.overview) {
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r + (p.important ? 4 : dense ? 3.5 : 2), 0, 2 * Math.PI);
      ctx.fillStyle = palette.paper;
      ctx.fill();
      ctx.lineWidth = p.active ? 2 : 1;
      ctx.strokeStyle = color;
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.r, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
  }

  function leader({ p, left, top, right, bottom }) {
    const endX = Math.max(left, Math.min(p.x, right));
    const endY = Math.max(top, Math.min(p.y, bottom));
    if (Math.hypot(endX - p.x, endY - p.y) > p.r + 9) {
      ctx.strokeStyle = palette.leader;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.lineTo(endX, endY);
      ctx.stroke();
    }
  }

  function paint({ p, text, left, top, right, bottom }) {
    const x = (left + right) / 2, y = (top + bottom) / 2;
    ctx.font = labelFont(p);
    if (p.active) {
      ctx.beginPath();
      roundedRectanglePath(ctx, left, top, right - left, bottom - top, 7);
      ctx.fillStyle = palette.focus;
      ctx.fill();
      ctx.fillStyle = palette.inverse;
    } else {
      ctx.lineWidth = 5;
      ctx.strokeStyle = palette.paper;
      ctx.strokeText(text, x, y);
      ctx.fillStyle = palette.ink;
    }
    ctx.fillText(text, x, y);
  }

  // Sigma only hides its own label pass while moving. Avoid projecting every
  // point on large graphs until the last camera update has settled.
  let settling;
  if (renderer.getSetting("hideLabelsOnMove")) {
    renderer.getCamera().on("updated", () => {
      clearTimeout(settling);
      settling = setTimeout(() => {
        settling = undefined;
        renderer.scheduleRender();
      }, 90);
    });
    renderer.on("kill", () => clearTimeout(settling));
  }

  function draw() {
    const { width, height } = renderer.getDimensions();
    ctx.clearRect(0, 0, width, height);
    stats.visibleLabels = 0;
    if (settling) return;
    const { node, edge } = selection();
    const focus = node || edge;
    const compact = palette.clusters && palette.overview && !focus;
    const named = new Set();
    const priority = new Set(node ? [node] : edge ? graph.extremities(edge) : []);
    const neighbors = new Set(node ? graph.neighbors(node) : []);
    const visible = [], candidates = [], cells = new Map();
    const ratio = renderer.getCamera().ratio;
    const budget = Math.max(compact ? 8 : 6, Math.min(100, Math.round(width * height / (dense ? 88000 : 10500) / Math.sqrt(ratio))));
    const spacing = dense && !focus ? Math.min(compact ? width * 0.13 : 120, 120, Math.sqrt(width * height / budget) * 0.4) : 0;
    const cols = Math.ceil(width / 64);
    for (const p of ranked) {
      p.selected = priority.has(p.id);
      p.active = p.selected || p.id === hovered;
      p.important = p.active || neighbors.has(p.id);
      p.compact = compact && !p.active;
      if (focus && !p.important) continue;
      const { x, y } = renderer.graphToViewport(p.data);
      if (x < 0 || x >= width || y < 0 || y >= height) continue;
      p.x = x; p.y = y; p.r = renderer.scaleSize(p.data.size * palette.dotScale);
      visible.push(p);
      // Shortlist local landmarks before measuring any text in a dense graph.
      const cell = Math.floor(y / 52) * cols + Math.floor(x / 64);
      const n = cells.get(cell) || 0;
      if (p.active || n < 4 || !dense) candidates.push(p);
      cells.set(cell, n + 1);
    }
    if (!visible.length || width < 60 || height < 40) return;
    candidates.sort((a, b) => Number(b.selected) - Number(a.selected) || Number(b.active) - Number(a.active));
    const occupied = obstacles(width, height, visible);
    const origin = graphContainer.getBoundingClientRect();
    const blocked = [];
    let preview;
    for (const el of document.querySelectorAll("#preview, #legend, #layout-status, #tools, #header")) {
      const rect = el.getBoundingClientRect();
      if (!rect.width || !rect.height) continue;
      const box = { left: rect.left - origin.left, top: rect.top - origin.top, right: rect.right - origin.left, bottom: rect.bottom - origin.top };
      if (el === previewElement) preview = box;
      blocked.push(box);
    }
    const labels = [], deferred = [];
    function collides(box) {
      return blocked.some(b => b.left < box.right + 10 && b.right > box.left - 10 &&
                               b.top < box.bottom + 8 && b.bottom > box.top - 8);
    }
    function tooClose(p) {
      return spacing && labels.some(l => (l.p.x - p.x) ** 2 + (l.p.y - p.y) ** 2 < spacing ** 2);
    }
    function place(box) {
      if (box.p.compact) named.add(box.p.data.community);
      labels.push(box);
      blocked.push(box);
    }
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    for (const p of candidates) {
      if (labels.length >= budget) break;
      if (p.compact && (p.data.community == null || named.has(p.data.community))) continue;
      if (!p.active && tooClose(p)) continue;
      const side = p.x < width / 2 ? -1 : 1;
      const { text, width: textWidth, height: textHeight } = measure(p, p.active, Math.min(p.active ? 280 : 174, width - 44));
      const w = textWidth + (p.active ? 22 : 10), h = textHeight + (p.active ? 16 : 8);
      const gap = p.r + (p.important ? 12 : 6);
      const near = gap + w / 2, far = near + 26;
      const dy = (p.y < height / 2 ? -1 : 1) * 16;
      // Prefer the outer margins for overview callouts. As the user zooms in,
      // pull names back against their dots and admit more local landmarks.
      const offsets = [[near, 0], [-near, 0], [0, gap + h / 2], [0, -gap - h / 2],
                       [near, dy], [-near, dy], [near, -dy], [-near, -dy]];
      if (dense && ratio > 0.55 && !focus) offsets.unshift([far, dy], [far, 0], [far, -dy]);
      if (!dense || p.important) {
        offsets.push([near, dy / 2], [-near, dy / 2], [near, -dy / 2], [-near, -dy / 2],
                     [far, 2 * dy], [-far, 2 * dy], [far, -2 * dy], [-far, -2 * dy]);
      }
      let best, cost = Infinity;
      for (const [dx, offsetY] of offsets) {
        let x = Math.round(p.x + dx * side);
        const y = Math.round(p.y + offsetY);
        if (!dx) {
          let start = 8, end = width - 8;
          if (preview && y + h / 2 > preview.top - 8 && y - h / 2 < preview.bottom + 8) {
            if (p.x >= preview.right) start = Math.max(start, preview.right + 10);
            if (p.x <= preview.left) end = Math.min(end, preview.left - 10);
          }
          x = Math.max(start + w / 2, Math.min(x, end - w / 2));
        }
        const box = { left: x - w / 2, right: x + w / 2, top: y - h / 2, bottom: y + h / 2 };
        if (box.left < 8 || box.right > width - 8 || box.top < 8 || box.bottom > height - 8 || collides(box)) continue;
        const hits = occupied(box);
        if (hits < cost) { best = box; cost = hits; }
        if (!hits) break;
      }
      if (!best) continue;
      const label = { ...best, p, text, cost };
      if (cost && !p.active) deferred.push(label);
      else place(label);
    }
    // A tightly zoomed cluster can have no empty rectangle. Keep a few names
    // with a white halo in low-density spots, never on top of another label.
    const floor = Math.min(5, Math.ceil(budget / 3));
    if (!focus && labels.length < floor) {
      for (const label of deferred.sort((a, b) => a.cost - b.cost)) {
        if (!tooClose(label.p) && !collides(label) && !named.has(label.p.data.community)) place(label);
        if (labels.length >= floor) break;
      }
    }
    // Leaders and rings stay below all text. The active dot keeps its ring
    // even if there is no free anchor, without haloing every neighbor of a hub.
    for (const label of labels) leader(label);
    for (const { p } of labels) if (!p.active) mark(p);
    for (const p of visible) if (p.active) mark(p);
    for (const label of labels) paint(label);
    ctx.restore();
    stats.visibleLabels = labels.length;
  }

  function hover(id) {
    if (id === hovered) return;
    hovered = id;
    renderer.scheduleRender();
  }
  renderer.on("enterNode", ({ node }) => hover(node));
  renderer.on("leaveNode", () => hover(null));
  renderer.on("leaveStage", () => hover(null));
  renderer.on("afterRender", draw);
}
