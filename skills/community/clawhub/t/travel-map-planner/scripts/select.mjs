// 共享选点层：citywalk 与 trip 共用同一套前处理，避免「一个模式有、另一个没有」的漏。
// 全部为通用判据：类目结构、几何、热度分位，无地名黑名单、无场景词表。

import { haversine } from "./amap.mjs";

// 高德类目码前两位是大类。以下四类永远不是「可停留的游览站点」：
// 07 生活服务（景区服务中心/售票处等）、15 交通设施（停车场/公交站/地铁站）、
// 19 道路与地名、99 出入口与门。
// 其余大类（05 餐饮、06 购物、11 风景名胜、12 商务住宅、14 科教文化…）按主题保留，
// 因此 --theme 咖啡/博物馆/书店 都能选点，而不是被「只留 11xxxx」误杀。
export const NON_STOP_PREFIXES = ["07", "15", "19", "99"];

export function isStop(p) {
  return !NON_STOP_PREFIXES.includes(String(p.typecode || "").slice(0, 2));
}

// 同类锚定：搜索接口对「XX 景点」这类查询会返回混合类目（实测宽窄巷子结果里混入
// 川菜馆 050000）。锚 = **热度首位的大类** ∪ **前 K 条中按出现次数的大类多数**。
// 取并集是为了两头都不误伤：
//   宽窄巷子首位是 06 步行街（合法景点，须保），前 5 多数是 11（景区子点，须保），
//   而只出现 1 次的 05 餐馆被排除；
//   咖啡/博物馆/书店主题前 K 同属一类，锚就是那一类，全保留。
// 这是数据自身结构决定的判据，不是场景词表。
export function anchorCategories(byHeat, k = 5) {
  const top = byHeat.slice(0, k);
  if (!top.length) return new Set();
  const pre = (p) => String(p.typecode || "").slice(0, 2);
  const count = new Map();
  for (const p of top) {
    const c = pre(p);
    if (c) count.set(c, (count.get(c) || 0) + 1);
  }
  let majority = null, best = -1;
  for (const [c, n] of count) if (n > best) { best = n; majority = c; }
  const set = new Set();
  const first = pre(top[0]);
  if (first) set.add(first);
  if (majority) set.add(majority);
  return set;
}

// 通用尾名：剥掉最后一个 -/— 之前的机构前缀，再剥掉本次运行已知的区域/城市专名。
// knownAreas 来自本次解析出的城市名与区域名（数据驱动），不硬编码任何地名。
export function coreName(name, knownAreas = []) {
  let s = String(name || "").replace(/^.*[-—]/, "");
  for (const a of knownAreas) {
    if (!a) continue;
    s = s.split(a).join("");
  }
  return s.trim();
}

// shape_region 是 bbox："lng1,lat1,lng2,lat2"（ lat1 > lat2 ）。无值返回 null。
export function bboxOf(p) {
  const raw = p.shape_region;
  if (!raw || typeof raw !== "string") return null;
  const n = raw.split(",").map(Number);
  if (n.length !== 4 || n.some((v) => !Number.isFinite(v))) return null;
  return { w: Math.min(n[0], n[2]), e: Math.max(n[0], n[2]), n: Math.max(n[1], n[3]), s: Math.min(n[1], n[3]) };
}

export function bboxContains(a, b) {
  return a.w <= b.w && a.e >= b.e && a.n >= b.n && a.s <= b.s;
}

export function bboxOverlap(a, b) {
  return a.w <= b.e && b.w <= a.e && a.s <= b.n && b.s <= a.n;
}

// 同实体判据：名称**包含关系** ＋ 空间证据。
// 只用包含、不用「共享前缀」——前缀规则会误伤相邻而异的地点（人民公园/人民广场、静安寺/静安公园），
// 而真正需要合并的「苏堤春晓 ⊃ 苏堤」本身就满足包含关系，前缀规则并无必要。
// 空间证据优先 bbox 包含/相交（实测「苏堤」bbox 完整包含「苏堤春晓」bbox），无 bbox 才回落中心距 <500m。
export function sameEntity(a, b, knownAreas = [], fallbackDist = 500) {
  const na = coreName(a.name, knownAreas);
  const nb = coreName(b.name, knownAreas);
  if (!na || !nb) return false;
  if (!(na.includes(nb) || nb.includes(na))) return false;
  const ba = bboxOf(a), bb = bboxOf(b);
  if (ba && bb) return bboxContains(ba, bb) || bboxContains(bb, ba) || bboxOverlap(ba, bb);
  return haversine(a, b) < fallbackDist;
}

// 热度门限：绝对下限与相对分位取大，但相对分位不得超过池中位数。
// 上限约束的必要性：长尾分布下单个头部点会把 max×ratio 拉高，误杀大多数正常点
// （实测上海外滩 max 1363×5%=69，把 20–60 条的正常站点全杀，只剩 2 站）。
export function heatThreshold(pool, ratio, floor) {
  if (!pool.length) return floor;
  const revs = pool.map((p) => p.reviews || 0).sort((a, b) => a - b);
  const max = revs[revs.length - 1];
  const median = revs[Math.floor(revs.length / 2)];
  return Math.max(floor, Math.min(Math.ceil(max * ratio), median));
}

/**
 * 统一选点前处理。
 * @returns {{pool:Array, qualified:Array, threshold:number, stats:Object}}
 */
export function buildPool(list, opts) {
  const {
    center, areaId = null, radius, knownAreas = [],
    minGap = 150, ratio = 0.05, floor = 20, need = 6,
  } = opts;

  const stats = { raw: list.length };
  const stops = list.filter(isStop);
  stats.afterCategory = stops.length;

  const inRange = stops.filter((p) => !(areaId && p.id === areaId) && haversine(center, p) <= radius);
  stats.afterRange = inRange.length;

  // 同类锚定（按热度前 K 条的大类集合），排除混入的异类结果
  const byHeatAll = [...inRange].sort((a, b) => (b.reviews || 0) - (a.reviews || 0));
  const anchor = anchorCategories(byHeatAll, opts.anchorK || 5);
  const sameCat = anchor.size ? inRange.filter((p) => anchor.has(String(p.typecode || "").slice(0, 2))) : inRange;
  stats.afterCategoryAnchor = sameCat.length;
  stats.anchorCategories = [...anchor];

  // 同实体去重先行（热度高者优先保留）。必须在容器判定之前——
  // 否则「苏堤」(1366) 会因 bbox 包含「苏堤春晓」(656) 被当容器杀掉，留下更冷的子级。
  const byHeat = [...sameCat].sort((a, b) => (b.reviews || 0) - (a.reviews || 0));
  const dedup = [];
  for (const p of byHeat) {
    if (dedup.some((d) => sameEntity(d, p, knownAreas))) continue;
    dedup.push(p);
  }
  stats.afterDedup = dedup.length;

  // 区域级容器判定（去重之后）：某候选 bbox 严格包含 ≥2 个其它候选、且名称被它们包含，
  // 才认定它是「整片区域」而非可停留站点。要求 ≥2 避免把单一父子关系误判成容器。
  const containers = new Set();
  if (!areaId) {
    for (const p of dedup) {
      const bp = bboxOf(p);
      if (!bp) continue;
      const core = coreName(p.name, knownAreas);
      if (!core) continue;
      const kids = dedup.filter((q) => {
        if (q.id === p.id) return false;
        const bq = bboxOf(q);
        return bq && bboxContains(bp, bq) && !bboxContains(bq, bp)
          && coreName(q.name, knownAreas).includes(core);
      });
      if (kids.length >= 2) containers.add(p.id);
    }
  }
  const deContainered = dedup.filter((p) => !containers.has(p.id));
  stats.afterContainer = deContainered.length;

  // 最小间距：固定阈值在密集街区会过度杀点（实测上海外滩 25→14、成都宽窄巷子 22→4）。
  // 改为自适应：取「配置值」与「候选池最近邻距中位数 × 0.4」的较小者，
  // 让间距随片区实际空间尺度缩放；同实体已由 bbox/名称判据处理，这里只防近乎同点。
  const nnMedian = (() => {
    if (deContainered.length < 2) return Infinity;
    const nn = deContainered.map((p) => Math.min(...deContainered.filter((q) => q.id !== p.id).map((q) => haversine(p, q))));
    nn.sort((a, b) => a - b);
    return nn[Math.floor(nn.length / 2)];
  })();
  const effGap = Math.min(minGap, Math.max(20, Math.floor(nnMedian * 0.4)));
  const spaced = [];
  for (const p of deContainered) {
    if (spaced.some((s) => haversine(s, p) < effGap)) continue;
    spaced.push(p);
  }
  stats.afterMinGap = spaced.length;
  stats.effGap = effGap;
  stats.nnMedian = Number.isFinite(nnMedian) ? Math.round(nnMedian) : null;

  const threshold = heatThreshold(spaced, ratio, floor);
  const qualified = spaced.filter((p) => (p.reviews || 0) >= threshold);
  stats.qualified = qualified.length;

  return { pool: spaced, qualified, threshold, stats };
}

/**
 * 带容量约束的聚类分配（初始解）。caps 可为数组（均衡容量向量）或标量。
 * 每簇恰好 ≤caps[i]；N ≤ Σcaps 时必然全部分配。
 */
export function capacitatedGroups(points, k, cap) {
  if (!points.length) return { groups: [], leftover: [] };
  const kk = Math.max(1, Math.min(k, points.length));
  const caps = Array.isArray(cap) ? cap.slice(0, kk) : Array(kk).fill(cap);
  const total = caps.reduce((a, b) => a + b, 0);
  const kept = points.slice(0, total);
  const leftover = points.slice(total);
  if (kept.length <= kk) return { groups: kept.map((p) => [p]), leftover };

  const centers = [kept[0]];
  while (centers.length < kk) {
    let best = null, bestD = -1;
    for (const p of kept) {
      const d = Math.min(...centers.map((c) => haversine(c, p)));
      if (d > bestD) { bestD = d; best = p; }
    }
    centers.push(best);
  }

  let groups = centers.map(() => []);
  for (let iter = 0; iter < 15; iter++) {
    const pairs = [];
    kept.forEach((p, pi) => centers.forEach((c, ci) => pairs.push({ pi, ci, d: haversine(c, p) })));
    pairs.sort((a, b) => a.d - b.d);
    const next = centers.map(() => []);
    const assigned = new Set();
    for (const { pi, ci } of pairs) {
      if (assigned.has(pi) || next[ci].length >= caps[ci]) continue;
      next[ci].push(kept[pi]);
      assigned.add(pi);
    }
    for (let pi = 0; pi < kept.length; pi++) {
      if (assigned.has(pi)) continue;
      const slot = next.findIndex((g, i) => g.length < caps[i]);
      if (slot >= 0) next[slot].push(kept[pi]);
      else leftover.push(kept[pi]);
    }
    const centroid = (g) => ({
      lng: String(g.reduce((s, p) => s + Number(p.lng), 0) / g.length),
      lat: String(g.reduce((s, p) => s + Number(p.lat), 0) / g.length),
    });
    const newCenters = next.map((g, i) => (g.length ? centroid(g) : centers[i]));
    const moved = newCenters.some((c, i) => haversine(c, centers[i]) > 10);
    groups = next;
    centers.splice(0, centers.length, ...newCenters);
    if (!moved) break;
  }
  return { groups: groups.filter((g) => g.length), leftover };
}

/**
 * 均衡容量向量：N ≤ k×cap 时把 N 摊成 ceil/floor，避免出现 1 点的天。
 * N > k×cap 时每簇满 cap，超出部分由调用方列入 dropped。
 */
export function balancedCaps(n, k, cap) {
  const kk = Math.max(1, k);
  if (n >= kk * cap) return Array(kk).fill(cap);
  const base = Math.floor(n / kk);
  const rem = n % kk;
  return Array.from({ length: kk }, (_, i) => Math.min(cap, base + (i < rem ? 1 : 0)));
}

// 链长（直线）。供单簇早退与外部断言共用。
export function chainLength(arr) {
  return arr.reduce((s, p, i) => (i ? s + haversine(arr[i - 1], p) : 0), 0);
}

// 簇内最优步行链：枚举起点 + 最近邻，再 2-opt 改进。n ≤ 10，代价可忽略。
function bestChain(cluster) {
  if (cluster.length === 1) return { order: cluster, length: 0 };
  const n = cluster.length;
  const D = Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => haversine(cluster[i], cluster[j])));
  const lenOf = (o) => o.reduce((s, v, i) => (i ? s + D[o[i - 1]][v] : 0), 0);
  let best = null, bestLen = Infinity;
  for (let s = 0; s < n; s++) {
    const left = new Set(Array.from({ length: n }, (_, i) => i).filter((i) => i !== s));
    const order = [s];
    while (left.size) {
      let bi = -1, bd = Infinity;
      for (const i of left) { const d = D[order[order.length - 1]][i]; if (d < bd) { bd = d; bi = i; } }
      order.push(bi); left.delete(bi);
    }
    // 2-opt
    let improved = true;
    while (improved) {
      improved = false;
      for (let i = 0; i < n - 1; i++) {
        for (let j = i + 1; j < n; j++) {
          const cand = [...order.slice(0, i), ...order.slice(i, j + 1).reverse(), ...order.slice(j + 1)];
          if (lenOf(cand) < lenOf(order) - 1) { order.splice(0, n, ...cand); improved = true; }
        }
      }
    }
    const L = lenOf(order);
    if (L < bestLen) { bestLen = L; best = order; }
  }
  return { order: best.map((i) => cluster[i]), length: bestLen };
}

// 给定簇序，用 DP 选每簇链方向（正/反），最小化跨天转移之和。
function orientChains(chains, order) {
  const k = order.length;
  const ends = (c, rev) => (rev ? [c.order.at(-1), c.order[0]] : [c.order[0], c.order.at(-1)]);
  let dp = [0, 0], pick = [[], []];
  for (let i = 1; i < k; i++) {
    const prev = chains[order[i - 1]], cur = chains[order[i]];
    const nd = [Infinity, Infinity], np = [[], []];
    for (let r = 0; r < 2; r++) {
      for (let pr = 0; pr < 2; pr++) {
        const cost = dp[pr] + haversine(ends(prev, pr)[1], ends(cur, r)[0]);
        if (cost < nd[r]) { nd[r] = cost; np[r] = [...pick[pr], r]; }
      }
    }
    dp = nd; pick = np;
  }
  const last = dp[0] <= dp[1] ? 0 : 1;
  const revs = [...pick[last], last];
  return {
        transfer: dp[last],
    ordered: order.map((ci, i) => (revs[i] ? [...chains[ci].order].reverse() : chains[ci].order)),
  };
}

/**
 * 统一目标规划：日内步行链长 + 跨天转移，二者一起最小化。
 * 上一版只最小化跨天链端距离、不看日内链长，实测会产出日内 +25% 的更差分组。
 * 做法：均衡容量初始解 → 簇内最优链 → 簇序搜索 + 方向 DP → 簇间交换局部搜索。
 */
export function planDays(points, k, cap, opts = {}) {
  const maxLeg = Number(opts.maxLeg) || Infinity;
  // 步行实际距离约为直线 1.3 倍，用于在纯几何阶段估计超预算惩罚
  const EST = 1.3;
  const penaltyOf = (gs) => gs.reduce((sum, g) => sum + g.slice(1).reduce((a, p, i) => a + Math.max(0, haversine(g[i], p) * EST - maxLeg), 0), 0);
  const caps = balancedCaps(points.length, k, cap);
  const { groups, leftover } = capacitatedGroups(points, k, caps);
  // 单簇也必须排链：capacitatedGroups 给的是「按到质心距离」的分配顺序，不是步行链序。
  // 早退会让 --days 1 走出绕路（实测 10219m vs 最优约 6500m），且 caps/cost 缺失。
  if (groups.length <= 1) {
    const ordered = groups.length ? [bestChain(groups[0]).order] : [];
    const cost = ordered.length ? Math.round(chainLength(ordered[0]) + penaltyOf(ordered)) : 0;
    return { groups: ordered, leftover, cost, caps };
  }

  const evaluate = (gs) => {
    const chains = gs.map(bestChain);
    const intra = chains.reduce((s, c) => s + c.length, 0);
    // 惩罚必须落在「实际会走的链序」上，不是分组数组的原始顺序
    const penalty = penaltyOf(chains.map((c) => c.order));
    const idx = gs.map((_, i) => i);
    let best = null;
    const consider = (order) => {
      const r = orientChains(chains, order);
      const total = intra + r.transfer + penalty;
      if (!best || total < best.total - 1) best = { total, ordered: r.ordered };
    };
    if (gs.length <= 4) {
      const perm = (arr, cur = []) => {
        if (!arr.length) { consider(cur); return; }
        arr.forEach((x, i) => perm([...arr.slice(0, i), ...arr.slice(i + 1)], [...cur, x]));
      };
      perm(idx);
    } else {
      const centroid = (g) => ({
        lng: String(g.reduce((s, p) => s + Number(p.lng), 0) / g.length),
        lat: String(g.reduce((s, p) => s + Number(p.lat), 0) / g.length),
      });
      const cs = gs.map(centroid);
      const order = [0];
      const left = idx.slice(1);
      while (left.length) {
        const last = order[order.length - 1];
        let bi = 0, bd = Infinity;
        left.forEach((x, i) => { const d = haversine(cs[last], cs[x]); if (d < bd) { bd = d; bi = i; } });
        order.push(left.splice(bi, 1)[0]);
      }
      consider(order);
      consider([...order].reverse());
    }
    return best;
  };

  let cur = evaluate(groups);
  let curGroups = groups;
  // 簇间交换局部搜索：容量不变，只换点，接受严格改进
  for (let round = 0; round < 40; round++) {
    let moved = false;
    for (let a = 0; a < curGroups.length && !moved; a++) {
      for (let b = a + 1; b < curGroups.length && !moved; b++) {
        for (let i = 0; i < curGroups[a].length && !moved; i++) {
          for (let j = 0; j < curGroups[b].length && !moved; j++) {
            const cand = curGroups.map((g) => [...g]);
            const t = cand[a][i]; cand[a][i] = cand[b][j]; cand[b][j] = t;
            const ev = evaluate(cand);
            if (ev.total < cur.total - 1) { cur = ev; curGroups = cand; moved = true; }
          }
        }
      }
    }
    if (!moved) break;
  }
  return { groups: cur.ordered, leftover, cost: Math.round(cur.total), caps };
}
