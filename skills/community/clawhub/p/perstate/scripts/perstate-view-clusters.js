function moduleName(index) {
  return `M${String(index + 1).padStart(2, '0')}`;
}

function moduleColors(night) {
  return night
    ? ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263']
    : ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
}

// Optional --clusters pass. Work on an undirected projection, not the directed
// multigraph used for picking, document previews and relationship counts.
function findCommunities(graph, ids, resolution = 1.25) {
  const index = new Map(ids.map((id, i) => [id, i]));
  let links = ids.map(() => new Map());
  const add = (row, j, weight) => row.set(j, (row.get(j) || 0) + weight);
  let total = 0;
  graph.forEachEdge((key, data, source, target) => {
    if (source === target) return;
    const i = index.get(source), j = index.get(target);
    add(links[i], j, 1);
    add(links[j], i, 1);
    total += 2;
  });
  if (!total) return [];

  // Bounded multilevel Louvain. Visit in a stable order and keep ties in the
  // current community so the result is independent of the browser's RNG.
  let members = ids.map(id => [id]);
  for (let level = 0; level < 10; level++) {
    const group = links.map((row, i) => i);
    const degree = links.map(row => [...row.values()].reduce((sum, w) => sum + w, 0));
    const volume = degree.slice();
    for (let pass = 0; pass < 12; pass++) {
      let moved = false;
      for (let i = 0; i < links.length; i++) {
        const weights = new Map();
        for (const [j, w] of links[i]) if (i !== j) add(weights, group[j], w);
        const from = group[i];
        volume[from] -= degree[i];
        const penalty = resolution * degree[i] / total;
        let best = from, gain = (weights.get(from) || 0) - penalty * volume[from];
        for (const [to, weight] of weights) {
          const score = weight - penalty * volume[to];
          if (score > gain + 1e-10) { best = to; gain = score; }
        }
        if (from !== best) moved = true;
        group[i] = best;
        volume[best] += degree[i];
      }
      if (!moved) break;
    }
    const keys = [...new Set(group)];
    if (keys.length === links.length) break;
    const compact = new Map(keys.map((key, i) => [key, i]));
    const next = keys.map(() => new Map()), combined = keys.map(() => []);
    for (let i = 0; i < links.length; i++) {
      const bucket = compact.get(group[i]);
      combined[bucket].push(...members[i]);
      // Retain contracted internal weight on the diagonal for the next level.
      for (const [j, w] of links[i]) add(next[bucket], compact.get(group[j]), w);
    }
    links = next;
    members = combined;
  }
  return members.sort((a, b) => b.length - a.length);
}

// Use the full network's centroids to anchor the modules. Layout within
// modules uses only internal links, so bridges can't pull a star apart.
function layoutClusters(graph, ids, Graph, forceAtlas2) {
  const groups = findCommunities(graph, ids);
  const count = groups.filter(group => group.length > 1).length;
  // Bound the pairwise center simulation. Isolates are not communities.
  if (count < 2 || count > 128) return null;
  const modules = groups.slice(0, count).map((members, index) => {
    const points = members.map(id => graph.getNodeAttributes(id));
    const x = points.reduce((sum, p) => sum + p.x, 0) / points.length;
    const y = points.reduce((sum, p) => sum + p.y, 0) / points.length;
    const local = new Graph({ multi: true, type: 'directed' });
    for (const id of members) {
      graph.setNodeAttribute(id, 'community', index);
      local.addNode(id, stablePosition(id, members.length));
    }
    return { members, x, y, local, r: Math.sqrt(members.length), links: new Uint32Array(count) };
  });
  let bridges = 0, strongest = 1;
  graph.forEachEdge((key, data, source, target, a, b) => {
    const i = a.community, j = b.community;
    if (i == null || j == null) return;
    if (i === j) {
      graph.setEdgeAttribute(key, 'community', i);
      if (source !== target) modules[i].local.addEdge(source, target);
    } else {
      bridges++;
      strongest = Math.max(strongest, ++modules[i].links[j]);
      modules[j].links[i]++;
    }
  });

  const unit = Math.sqrt(ids.length / count);
  const initial = Math.max(...modules.map(m => Math.hypot(m.x, m.y)), 1);
  for (const m of modules) {
    m.x *= Math.sqrt(ids.length) / initial;
    m.y *= Math.sqrt(ids.length) / initial;
  }
  for (let tick = 0; tick < 120; tick++) {
    for (const a of modules) { a.dx = -a.x * 0.009; a.dy = -a.y * 0.014; }
    for (let i = 0; i < count; i++) {
      const a = modules[i];
      for (let j = i + 1; j < count; j++) {
        const b = modules[j];
        const dx = a.x - b.x, dy = a.y - b.y, distance = Math.hypot(dx, dy);
        const rest = a.r + b.r + unit * 0.86;
        const force = distance < rest ? (rest - distance) * 0.38
          : (rest - distance) * 0.06 * Math.sqrt(a.links[j] / strongest);
        const fx = force * (distance ? dx / distance : Math.cos(j));
        const fy = force * (distance ? dy / distance : Math.sin(j));
        a.dx += fx; a.dy += fy;
        b.dx -= fx; b.dy -= fy;
      }
    }
    for (const a of modules) {
      // Limit travel when many neighboring centers repel one another at once.
      const step = Math.min(1, unit / (Math.hypot(a.dx, a.dy) || 1));
      a.x += a.dx * step;
      a.y += a.dy * step;
    }
  }
  for (const m of modules) {
    const sub = m.local;
    forceAtlas2.assign(sub, {
      iterations: sub.order < 100 ? 100 : 48,
      settings: { gravity: 0.8, strongGravityMode: true, scalingRatio: 10, barnesHutOptimize: sub.order > 100 },
    });
    const xs = sub.mapNodes((key, p) => p.x), ys = sub.mapNodes((key, p) => p.y);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
    const cy = (Math.min(...ys) + Math.max(...ys)) / 2;
    const radii = xs.map((x, i) => Math.hypot(x - cx, ys[i] - cy)).sort((a, b) => a - b);
    const spread = radii[Math.floor(radii.length * 0.93)] || 1;
    sub.forEachNode((id, point) => {
      const x = (point.x - cx) / spread, y = (point.y - cy) / spread;
      const scale = m.r / Math.sqrt(0.95 + 0.2 * (x * x + y * y));
      // Place bridge nodes towards the modules they actually connect to.
      // Bound this displacement so a single link cannot dissolve the cluster.
      let dx = 0, dy = 0;
      const neighbors = graph.neighbors(id);
      for (const neighbor of neighbors) {
        const other = modules[graph.getNodeAttribute(neighbor, 'community')];
        if (!other || other === m) continue;
        const distance = Math.hypot(other.x - m.x, other.y - m.y) || 1;
        dx += (other.x - m.x) / distance;
        dy += (other.y - m.y) / distance;
      }
      const pull = 0.62 * m.r / Math.max(1, neighbors.length);
      graph.mergeNodeAttributes(id, { x: m.x + x * scale + dx * pull, y: m.y + y * scale + dy * pull });
    });
  }
  const isolates = groups.slice(count);
  const boundary = Math.max(...modules.map(m => Math.hypot(m.x, m.y) + m.r));
  isolates.forEach(([id], i) => {
    const angle = i * Math.PI * (3 - Math.sqrt(5));
    const radius = Math.sqrt(boundary ** 2 + i + 1);
    graph.mergeNodeAttributes(id, { x: radius * Math.cos(angle), y: radius * Math.sin(angle) });
  });
  return { modules: modules.map(m => m.members), bridges, unassigned: isolates.length };
}

// Fit in normalized graph coordinates so opening a module never changes the
// graph or its partition, and the regular reset button returns to overview.
function focusModule(renderer, members) {
  const points = members.map(id => renderer.getNodeDisplayData(id));
  const xs = points.map(p => p.x), ys = points.map(p => p.y);
  const left = Math.min(...xs), right = Math.max(...xs);
  const bottom = Math.min(...ys), top = Math.max(...ys);
  const ratio = Math.max(0.05, Math.min(1, Math.max(right - left, top - bottom) * 1.25));
  renderer.getCamera().animate({ x: (left + right) / 2, y: (top + bottom) / 2, ratio },
    { duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 300 });
}

function renderModuleLegend(legend, clusters, onFocus) {
  legend.hidden = false;
  legend.classList.add('modules');
  legend.setAttribute('aria-label', 'Communities and node counts');
  legend.replaceChildren();
  const slots = moduleColors(false).length;
  for (const [i, members] of clusters.modules.slice(0, slots).entries()) {
    const row = document.createElement('button'), size = document.createElement('small');
    row.type = 'button';
    row.textContent = moduleName(i);
    row.title = `Zoom to ${moduleName(i)} · ${members.length} nodes`;
    row.setAttribute('aria-label', row.title);
    row.onclick = () => onFocus(members);
    size.textContent = members.length.toLocaleString('en-US');
    row.appendChild(size);
    legend.appendChild(row);
  }
  const remaining = clusters.modules.slice(slots).reduce((sum, group) => sum + group.length, clusters.unassigned);
  if (remaining) {
    const rest = document.createElement('span');
    rest.textContent = `Other ${remaining.toLocaleString('en-US')}`;
    legend.appendChild(rest);
  }
}
