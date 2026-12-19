// 多日旅行编排层：领域输入 → 统一选点 → 带容量约束的分组 → 开放TSP簇序 → 日内就近排序 → 真实算路 → Markdown + 单文件 HTML（多图池）。
// 用法：
//   node trip.mjs --city 杭州 --days 3 --area 西湖 --out ./out
//   node trip.mjs --city 杭州 --days 2 --points "灵隐寺;飞来峰;断桥残雪;曲院风荷;花港观鱼;雷峰塔;河坊街;南宋御街" --out ./out
//   node trip.mjs --city 杭州 --days 3 --theme 博物馆 --depart "2026-12-16 09:00" --transfer car
// 分组：容量是分配约束（每簇恰好 ≤per-day），不是事后裁剪；簇序按质心做开放 TSP 最小化跨天转移。
// 交通：日内步行；跨天 bus/car 传显式出发时刻并按最短历时确定性选方案，保证数值可复现。
// 内容：--content 供 overview 与按 POI ID 的 intro/why/tags/sources，脚本不编造介绍。

import { mkdirSync, writeFileSync, readFileSync, existsSync } from "node:fs";
import { join, resolve } from "node:path";
import {
  resolveCity, searchPois, findPoi, leg, legOptions, haversine, normalizeDepart, parseLadder, MODE_LABEL,
  embedUrl, jumpUrl, iframeHtml, linkHtml, fmtDistance, fmtDuration, POINT_MAX,
} from "./amap.mjs";
import { buildPool, planDays } from "./select.mjs";

const argv = process.argv.slice(2);
const flags = {};
for (let i = 0; i < argv.length; i++) {
  if (!argv[i].startsWith("--")) { console.error(`无法识别的参数：${argv[i]}`); process.exit(2); }
  flags[argv[i].slice(2)] = argv[++i];
}
if (!flags.city || !flags.days) {
  console.error('用法：node trip.mjs --city 城市 --days N [--area 区域] [--theme 主题] [--points "名1;名2"] [--per-day N] [--pace relaxed|packed] [--transfer bus|car] [--depart "YYYY-MM-DD HH:MM"] [--content 文件] [--title 标题] [--out 目录]');
  process.exit(2);
}

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const log = (...a) => console.error(...a);

const days = Math.max(1, Math.min(Number(flags.days), 7));
const perDay = Math.min(Number(flags["per-day"] || (flags.pace === "packed" ? 6 : 4)), POINT_MAX);
const transferMode = flags.transfer === "car" ? "car" : "bus";
const minGap = Number(flags["min-gap"] || 150);
const radius = Number(flags.radius || (flags.area ? 5000 : 15000));
const heatRatio = Number(flags["min-reviews-ratio"] || 0.05);
const heatFloor = Number(flags["min-reviews"] || 20);
const ladder = parseLadder(flags["mode-ladder"]);
const depart = normalizeDepart(flags.depart);
const routeOpts = { dateTime: depart, pick: "fastest" };
const outDir = resolve(flags.out || "./trip-out");

log(`城市：${flags.city}，${days} 天，每天最多 ${perDay} 点，出发时刻 ${depart}`);
let city;
try { city = await resolveCity(flags.city); }
catch (e) { console.error("城市解析失败：" + e.message); process.exit(1); }
log(`  adcode=${city.adcode}`);

// ---- 选点 ----
let candidates = [];
let selectionNote = "";
const userSpecified = !!flags.points;

if (userSpecified) {
  const names = flags.points.split(/[;；]/).map((s) => s.trim()).filter(Boolean);
  log(`用户指定 ${names.length} 个地点`);
  for (const n of names) {
    try {
      const p = await findPoi(n, city.adcode);
      candidates.push({ ...p, label: n });
      log(`  ✓ ${n} → ${p.name} (${p.id})`);
    } catch (e) { log(`  ✗ ${n}：${e.message}`); }
  }
  selectionNote = "点位由你指定，坐标与地址取自高德 POI 数据。";
} else {
  const kw = `${flags.area || flags.city} ${flags.theme || "景点"}`;
  log(`未指定点位，搜索热门：「${kw}」`);
  const list = await searchPois(kw, city.adcode, 50);
  let center = city;
  let areaId = null;
  const knownAreas = [city.name, flags.city];
  if (flags.area) {
    try {
      center = await findPoi(flags.area, city.adcode);
      areaId = center.id;
      knownAreas.push(center.name, flags.area);
      log(`  区域锚点：${center.name}（只作中心，不计入站点）`);
    } catch { log(`  区域「${flags.area}」未定位，回落城市中心`); }
  }
  const need = days * perDay;
  const { pool, qualified, threshold, stats } = buildPool(list, {
    center, areaId, radius, knownAreas, minGap, ratio: heatRatio, floor: heatFloor, need,
  });
  log(`  原始 ${stats.raw} → 类目 ${stats.afterCategory} → 半径 ${stats.afterRange} → 同类锚定 ${stats.afterCategoryAnchor}（锚 ${stats.anchorCategories.join('/')}）→ 同实体去重 ${stats.afterDedup} → 间距 ${stats.afterMinGap}（有效间距 ${stats.effGap}m，最近邻中位 ${stats.nnMedian}m） → 热度达标 ${stats.qualified}（门限 ${threshold} 条）`);
  // 宁缺毋滥：达标池不足需求容量时少排，并明确告知，不用低热度点凑数
  candidates = qualified.slice(0, need);
  if (!candidates.length && pool.length) {
    log(`  热度门限 ${threshold} 条过高，池内最高仅 ${pool[0].reviews} 条；放宽 --min-reviews-ratio 或 --min-reviews 重试`);
  }
  if (candidates.length < need) {
    log(`  达标点仅 ${candidates.length} 个（需求 ${need}），按实际数量排，不凑低热度点`);
  }
  selectionNote = `点位由高德「${kw}」搜索结果选出：排除交通设施/出入口/道路类，过滤到距${flags.area ? "区域" : "城市"}中心 ${(radius / 1000).toFixed(0)} 公里内，同实体去重、相邻间距不小于 ${stats.effGap} 米（按片区空间尺度自适应），并只保留评论数不低于 ${threshold} 条的地点（共 ${candidates.length} 个）。`;
}
if (candidates.length < days) { console.error(`可用点位（${candidates.length}）少于天数（${days}），减少天数或放宽范围`); process.exit(1); }

// ---- 统一目标分组：日内步行链长 + 跨天转移一起最小化 ----
// 容量用均衡向量（N < 天数×perDay 时摊成 ceil/floor），避免出现 1 点的天。
// 上一版只最小化跨天链端距离、不看日内链长，实测会产出日内 +25% 的更差分组。
const orderedInput = userSpecified ? candidates : [...candidates].sort((a, b) => (b.reviews || 0) - (a.reviews || 0));
const recommendDays = Math.max(1, Math.ceil(orderedInput.length / perDay));
if (recommendDays < days) {
  log(`  建议：达标点 ${orderedInput.length} 个、每天上限 ${perDay} 点，推荐 ${recommendDays} 天（--days ${recommendDays}）。当前仍按你指定的 ${days} 天产出，未静默改天数。`);
}
const walkMax = (ladder.find((r) => r.mode === "walk") || { max: 3000 }).max;
const planned = planDays(orderedInput, days, perDay, { maxLeg: walkMax });
const clusters = planned.groups;
const dropped = planned.leftover;
if (clusters.length < days) {
  log(`  注意：仅形成 ${clusters.length} 个有效分组（少于请求的 ${days} 天），可用点位不足；已按实际天数产出。`);
}
clusters.forEach((g, i) => {
  if (g.length > perDay) log(`  内部错误：Day${i + 1} 超出容量 ${g.length}>${perDay}`);
});
if (dropped.length) log(`  超出总容量（${days} 天 × ${perDay} 点 = ${days * perDay}），未排入：${dropped.map((p) => p.label || p.name).join("、")}`);
log(`  分组：${clusters.map((g, i) => `Day${i + 1}=${g.length}点`).join(" ")}｜统一目标直线代价 ${planned.cost}m｜容量向量 ${JSON.stringify(planned.caps)}`);

// ---- 日内顺序：规划器链序（含 2-opt）＋ 逐段多方式对照 ----
const dayPlans = [];
for (let d = 0; d < clusters.length; d++) {
  const ordered = clusters[d];
  const legs = [];
  for (let i = 0; i < ordered.length - 1; i++) {
    const last = ordered[i], next = ordered[i + 1];
    try {
      const l = await legOptions(last, next, { ...routeOpts, ladder });
      legs.push({ from: last, to: next, ...l });
      const alts = l.alternatives.map((x) => `${MODE_LABEL[x.mode]}${x.minutes}分`).join("/");
      log(`  Day${d + 1} ${last.label || last.name} → ${next.label || next.name}：自动选 ${MODE_LABEL[l.mode]} ${fmtDistance(l.meters)}/${fmtDuration(l.minutes)}｜可选 ${alts}`);
    } catch (e) {
      log(`  Day${d + 1} 算路失败 ${next.label || next.name}：${e.message}（点保留，该段标注失败）`);
      legs.push({ from: last, to: next, mode: null, meters: null, seconds: null, minutes: null, alternatives: [], failed: true });
    }
  }
  const totalMeters = legs.reduce((s, l) => s + (l.meters || 0), 0);
  const totalMinutes = legs.reduce((s, l) => s + (l.minutes || 0), 0);
  dayPlans.push({ day: d + 1, points: ordered, legs, totalMeters, totalMinutes });
}

// ---- 跨天转移（上一天末点 → 下一天首点）----
const transfers = [];
for (let d = 0; d < dayPlans.length - 1; d++) {
  const from = dayPlans[d].points.at(-1);
  const to = dayPlans[d + 1].points[0];
  // 首选指定方式；无方案时回落步行（景区内短距离本就无公交），并如实标注实际方式与回落原因。
  // 绝不静默丢掉转移——否则读者不知道两天之间怎么走。
  let done = false;
  try {
    const l = await leg(from, to, transferMode, routeOpts);
    transfers.push({ from, to, mode: transferMode, fallbackFrom: null, ...l });
    log(`  转移 Day${d + 1}→Day${d + 2}（${transferMode}）：${fmtDistance(l.meters)} / ${fmtDuration(l.minutes)}${l.fare != null ? ` / 约${l.fare}元` : ""}`);
    done = true;
  } catch (e) {
    log(`  ${transferMode} 无方案（${e.message}），回落步行`);
    try {
      const w = await leg(from, to, "walk");
      transfers.push({ from, to, mode: "walk", fallbackFrom: transferMode, ...w });
      log(`  转移 Day${d + 1}→Day${d + 2}（步行回落）：${fmtDistance(w.meters)} / ${fmtDuration(w.minutes)}`);
      done = true;
    } catch (e2) { log(`  步行也失败：${e2.message}`); }
  }
  if (!done) {
    transfers.push({ from, to, mode: null, failed: true, meters: null, minutes: null });
    log(`  转移 Day${d + 1}→Day${d + 2} 全部方式失败，页面将标注需自行查询`);
  }
}

// ---- 内容层 ----
// overview 为整个行程的整体介绍（lead + points），由 Agent 撰写；缺失时用数据事实兜底。
let content = {};
let legRec = {};
let overview = null;
if (flags.content) {
  if (!existsSync(flags.content)) { console.error(`内容文件不存在：${flags.content}`); process.exit(1); }
  const parsed = JSON.parse(readFileSync(flags.content, "utf8"));
  content = parsed.points || {};
  legRec = parsed.legs || {};
  overview = parsed.overview || null;
}
// 段推荐按「起点POI>终点POI」索引：它描述的是这两点之间的走法，与天序站序无关，
// 因此重跑分组变化也不会过期（不同于早先写死天序的做法）。未命中就用按距离自动选中的方式。
for (const dp of dayPlans) {
  for (const l of dp.legs) {
    const r = legRec[`${l.from.id}>${l.to.id}`];
    if (r && r.mode && (l.alternatives || []).some((x) => x.mode === r.mode)) {
      l.recommend = { mode: r.mode, reason: r.reason || "", sources: r.sources || [] };
    } else if (r) {
      log(`  段推荐 ${l.from.label}→${l.to.label} 指定的 ${r.mode} 无可行方案，回落自动选中`);
    }
  }
}
const missing = [];
for (const dp of dayPlans) for (const p of dp.points) {
  const c = content[p.id];
  if (c) Object.assign(p, { intro: c.intro, why: c.why, officialTags: c.officialTags || [], tags: c.tags || [], sources: c.sources || [] });
  else missing.push(p.label || p.name);
  p.label = p.label || p.name;
}
if (missing.length) log(`\n注意：${missing.length} 个点缺人文内容（${missing.join("、")}），产出只含数据与路线，不编造介绍。`);
const hasContent = dayPlans.some((dp) => dp.points.some((p) => p.intro));

const title = flags.title || `${flags.area || flags.city} ${dayPlans.length} 日漫游`;
// 推荐可覆盖自动选中的方式，总计必须按「实际采用方式」重算，否则与逐段之和不符
for (const dp of dayPlans) {
  let m = 0, min = 0;
  for (const l of dp.legs) {
    const use = l.recommend?.mode || l.mode;
    const a = (l.alternatives || []).find((x) => x.mode === use);
    m += a ? a.meters : (l.meters || 0);
    min += a ? a.minutes : (l.minutes || 0);
  }
  dp.totalMeters = m;
  dp.totalMinutes = min;
}

const allPoints = dayPlans.flatMap((dp) => dp.points);
const totalMeters = dayPlans.reduce((s, dp) => s + dp.totalMeters, 0);
const totalMinutes = dayPlans.reduce((s, dp) => s + dp.totalMinutes, 0);

// 整体介绍兜底：只陈述数据事实（每天主线、里程、耗时），不编造观感与赞美。
if (!overview) {
  const dayLines = dayPlans.map((dp) => `Day${dp.day} ${dp.points.map((p) => p.label).join("→")}`).join("；");
  overview = {
    lead: `本行程共 ${dayPlans.length} 天、${allPoints.length} 个点，日内步行合计 ${fmtDistance(totalMeters)}、纯步行约 ${fmtDuration(totalMinutes)}（不含游览停留）。按地理位置分组：${dayLines}。`,
    points: [],
  };
  log("注意：内容文件缺 overview（行程整体介绍），已用数据事实兜底，未撰写人文导语。");
}

// ---- 每天一张步行路线图 ----
// 当日动线图按「主导出行方式」算路：混合方式无法用一条路线表达，
// 取当日累计里程最大的方式作为动线代表，逐段真实方式与数值在下方列表给出。

const dominantMode = (dp) => {
  const sum = {};
  dp.legs.forEach((l) => {
    const m = l.recommend?.mode || l.mode;
    if (!m) return;
    const a = (l.alternatives || []).find((x) => x.mode === m);
    sum[m] = (sum[m] || 0) + (a ? a.meters : (l.meters || 0));
  });
  const best = Object.entries(sum).sort((a, b) => b[1] - a[1])[0];
  return best ? best[0] : "walk";
};
const dayMaps = dayPlans.map((dp) => {
  const pts = dp.points;
  const mode = dominantMode(dp);
  const url = pts.length >= 2
    ? embedUrl("dir", { from: pts[0], to: pts.at(-1), via: pts.slice(1, -1), type: mode, zoom: 14 }, { src: flags.src, host: flags.host })
    : embedUrl("place", { id: pts[0].id, lng: pts[0].lng, lat: pts[0].lat, name: pts[0].label }, { src: flags.src, host: flags.host });
  return { day: dp.day, url, mode };
});

const badgeOf = (i, n) => (i === 0 ? "起" : i === n - 1 ? "终" : `经${i}`);
const navOf = (p) => jumpUrl("nav", { lng: p.lng, lat: p.lat, name: p.name, id: p.id, type: "walk" }, { src: flags.src, host: flags.host });
const detailOf = (p) => jumpUrl("detail", { id: p.id, lng: p.lng, lat: p.lat, name: p.name }, { src: flags.src, host: flags.host });
const routeOf = (l) => jumpUrl("route", { from: l.from, to: l.to, type: l.mode }, { src: flags.src, host: flags.host });


// 天级事实全部由脚本按实际数据生成——分组会随重跑变化，写进内容层必然过期。
const dayFacts = dayPlans.map((dp) => {
  const modes = {};
  // 必须用「实际采用」的方式（推荐可覆盖自动选中），否则日卡构成与逐段标注不一致
  dp.legs.forEach((l) => { const m = l.recommend?.mode || l.mode; if (m) modes[m] = (modes[m] || 0) + 1; });
  const failed = dp.legs.filter((l) => l.failed).length;
  return {
    day: dp.day,
    labels: dp.points.map((p) => p.label),
    meters: dp.totalMeters, minutes: dp.totalMinutes,
    modes, failed,
    mode: dayMaps.find((m) => m.day === dp.day)?.mode || "walk",
    maxLeg: dp.legs.reduce((m, l) => Math.max(m, l.meters || 0), 0),
  };
});
const heaviest = dayFacts.reduce((a, b) => (b.meters > a.meters ? b : a), dayFacts[0]);
const lightest = dayFacts.reduce((a, b) => (b.meters < a.meters ? b : a), dayFacts[0]);
const modeText = (modes) => Object.entries(modes).map(([m, n]) => `${MODE_LABEL[m]} ${n} 段`).join(" · ");
// 每天一张结构化日卡：路线 / 里程时长 / 出行方式构成。等长结构，避免散文格高低不齐。
const autoBrief = dayFacts.map((f) => {
  const comp = modeText(f.modes) || "无可用算路";
  const failTxt = f.failed ? `；${f.failed} 段算路失败` : "";
  return {
    auto: true,
    label: `Day ${f.day}`,
    text: `${f.labels.join(" → ")}｜合计 ${fmtDistance(f.meters)} · 约 ${fmtDuration(f.minutes)}｜${comp}${failTxt}`,
    html: `<span class="card-route">${f.labels.map((x) => esc(x)).join("<i>→</i>")}</span>`
      + `<span class="card-meta"><b>${esc(fmtDistance(f.meters))}</b><em>·</em><b>${esc(fmtDuration(f.minutes))}</b><em>合计</em></span>`
      + `<span class="card-flag${f.failed ? " is-warn" : ""}">${esc(comp + failTxt)}</span>`,
  };
});
const briefAll = [...autoBrief, ...(overview.points || [])];
const factBrief = briefAll.filter((b) => b.auto);
const noteBrief = briefAll.filter((b) => !b.auto);
const heroPick = [...allPoints].filter((p) => p.photo).sort((a, b) => (b.reviews || 0) - (a.reviews || 0))[0];
// 封面按 21:9 请求（实测 CDN 宽度上限 800，按请求比例返回 800x343），避免用 16:9 图硬裁
const heroPhoto = heroPick ? heroPick.photo.replace(/w=\d+&h=\d+/, "w=1600&h=686") : "";
const heroCredit = heroPick ? heroPick.label : "";
const dayCompare = heaviest.day !== lightest.day
  ? `Day ${heaviest.day} 最重（${fmtDistance(heaviest.meters)}），Day ${lightest.day} 最轻（${fmtDistance(lightest.meters)}）`
  : "";

const boundary = [
  `点位与坐标来自高德 POI 数据；日内段间为步行算路（推荐方案），跨天转移为${transferMode === "bus" ? "公交" : "驾车"}算路，均非估算。`,
  `每天一张步行路线图：蓝线为连续步行路径，徽标 起 / 经1…经N / 终 与当日站点列表逐一对应。`,
  `多张地图采用视口调度：同屏最多 2 张加载，滚动到哪天加载哪天，避免浏览器 WebGL 上下文耗尽导致底图空白。`,
  `实景照片取自高德 POI 主图；「官方标签」逐条取自高德 POI 详情页；「看点归纳」为撰写者据史实归纳，非官方标签。`,
  ...(hasContent ? [`行程导语与站点人文介绍由撰写者联网核验后附史料来源链接，可点开核对；「为什么排它」结合官方标签、史实与当日位置给出。`] : []),
  ...(dropped.length ? [`超出总容量（${days} 天 × ${perDay} 点）未排入：${dropped.map((p) => p.label || p.name).join("、")}。可用 --per-day 或 --days 调整。`] : []),
  `跨天转移是「上一天末点 → 下一天首点」的参考走法，未含酒店住宿位置；如已订酒店，以酒店为锚点重算更准。`,
  `公交与驾车数值按 ${depart} 出发计算，并在该时刻的方案集中取最短历时方案。固定出发时刻保证同一时段内可复现；跨时段方案集合与排序仍会变化，实际出行请按当日实时查询。`,
  `每段按直线距离自动选出行方式：${ladder.map((r) => `${r.max === Infinity ? "更长" : "≤" + r.max + " 米"} → ${MODE_LABEL[r.mode]}`).join("；")}。所选方式无算路方案时按回落链改用其它方式，实际采用的方式逐段标在下方。可用 --mode-ladder 自定义阈值。`,
  `每天一张动线图按当日「累计里程最大的方式」算路（混合方式无法用一条路线表达）；逐段真实方式与数值见站点列表。`,
  `驾车与摩托车数值是参考车程，不代表必须自驾；公交数值受班次影响。只有步行与骑行段需要体力付出。`,
  `营业时间、门票、闭馆日与预约要求不在本产出内，出行前请以官方渠道为准。`,
];

// ---- Markdown ----
const md = [];
md.push(`# ${title}\n`);
md.push(`> ${city.name} ｜ ${dayPlans.length} 天 ｜ ${allPoints.length} 个点 ｜ 日内步行合计 ${fmtDistance(totalMeters)} ｜ 约 ${fmtDuration(totalMinutes)}\n> 转移数值按 ${depart} 出发计算\n`);
md.push(selectionNote + "\n");
md.push(`## 行程简介\n`);
md.push(`${overview.lead}\n`);
for (const b of briefAll) md.push(`- **${b.label}**：${b.text}`);
md.push("");
for (const dp of dayPlans) {
  const map = dayMaps.find((m) => m.day === dp.day);
  md.push(`## Day ${dp.day}　${dp.points.map((p) => p.label).join(" → ")}\n`);
  md.push(`步行 ${fmtDistance(dp.totalMeters)} ｜ 约 ${fmtDuration(dp.totalMinutes)}\n`);
  md.push(iframeHtml(map.url, { height: 480, title: `${title} Day${dp.day} · 高德地图` }) + "\n");
  md.push(`| # | 地图标记 | 地点 | 地址 | 到下一站 |`);
  md.push(`| --- | --- | --- | --- | --- |`);
  dp.points.forEach((p, i) => {
    const l = dp.legs[i];
    const legText = l ? (l.meters != null ? `${MODE_LABEL[l.recommend?.mode || l.mode] || "方式待定"} ${fmtDistance(l.meters)} · ${fmtDuration(l.minutes)}${l.alternatives?.length > 1 ? `（另有 ${l.alternatives.length - 1} 种方式可选）` : ""}` : "算路失败") : "当日终点";
    md.push(`| ${i + 1} | ${badgeOf(i, dp.points.length)} | ${p.label} | ${p.address || "—"} | ${legText} |`);
  });
  md.push("");
  for (const [idx, p] of dp.points.entries()) {
    md.push(`### ${p.label}\n`);
    if (p.photo) md.push(`![${p.label} 实景](${p.photo})\n`);
    const meta = p.address || "";
    if (meta) md.push(`${meta}\n`);
    if (p.intro) md.push(`${p.intro}\n`);
    md.push(`**为什么排它**：${p.why ? p.why + " " : ""}${roleNote(dp, idx)}\n`);
    if (p.officialTags?.length) md.push(`官方标签：${p.officialTags.join(" · ")}\n`);
    if (p.tags?.length) md.push(`看点归纳（撰写者）：${p.tags.join(" · ")}\n`);
    md.push(`${linkHtml(navOf(p), "步行导航到这里")} ｜ ${linkHtml(detailOf(p), "查看地点详情")}\n`);
    if (p.sources?.length) md.push(`史料来源：${p.sources.map((s) => linkHtml(s.url, s.title)).join(" ｜ ")}\n`);
  }
  const t = transfers.find((x) => x.from.id === dp.points.at(-1).id);
  if (t) {
    const ml = t.mode === "bus" ? "公交" : t.mode === "car" ? "驾车" : t.mode === "walk" ? "步行" : "方式待定";
    if (t.failed) {
      md.push(`> **去 Day ${dp.day + 1}**：${t.from.label} → ${t.to.label}，该段公交与步行算路均无方案，请自行查询走法。\n`);
    } else {
      const fare = t.fare != null ? ` ｜ 票价约 ${t.fare} 元` : "";
      const walkPart = t.walkMeters != null ? ` ｜ 含步行接驳 ${fmtDistance(t.walkMeters)}` : "";
      const fb = t.fallbackFrom ? `（${t.fallbackFrom === "bus" ? "公交" : "驾车"}无方案，已回落步行）` : "";
      md.push(`> **去 Day ${dp.day + 1}**：${t.from.label} → ${t.to.label}，${ml} ${fmtDistance(t.meters)} · ${fmtDuration(t.minutes)}${fare}${walkPart}${fb} — ${linkHtml(routeOf(t), "查看转移路线")}\n`);
    }
  }
}
md.push(`## 说明与边界\n`);
boundary.forEach((b) => md.push(`- ${b}`));
md.push("");

// ---- HTML（多图池：data-src + 视口调度，同屏最多 2 张带 src）----
// 位置说明由脚本按实际数据生成，不写进内容层——天序/站序/段距会随重跑变化，
// 写死在 content 里会过期（评审实测抓到 3 处矛盾）。内容层只写不随路线变的内在理由。
function roleNote(dp, i) {
  const n = dp.points.length;
  const badge = badgeOf(i, n);
  const l = dp.legs[i];
  const pos = `Day ${dp.day} 第 ${i + 1}/${n} 站（地图标记 ${badge}）`;
  if (!l) return `${pos}，当日终点。`;
  if (l.meters == null) return `${pos}，到下一站算路失败，请点导航查看。`;
  const useMode = l.recommend?.mode || l.mode;
  const alt = (l.alternatives || []).find((x) => x.mode === useMode);
  const am = alt ? alt.meters : l.meters, amin = alt ? alt.minutes : l.minutes;
  const others = (l.alternatives || []).filter((x) => x.mode !== useMode);
  const tail = others.length ? `也可${others.map((x) => `${MODE_LABEL[x.mode]}约 ${fmtDuration(x.minutes)}`).join("、")}。` : "";
  return `${pos}，${MODE_LABEL[useMode] || "方式待定"} ${fmtDistance(am)}、约 ${fmtDuration(amin)} 到${dp.points[i + 1].label}。${tail}`;
}

// 一段路的渲染：推荐方式（内容层联网核验）优先，否则用按距离自动选中的方式；
// 其余可行方式作为对照列出，各自真实耗时。推荐理由与来源只在内容层提供时才显示。
function legHtml(l) {
  const useMode = l.recommend?.mode || l.mode;
  const alt = (l.alternatives || []).find((x) => x.mode === useMode);
  const am = alt ? alt.meters : l.meters, amin = alt ? alt.minutes : l.minutes;
  const fare = alt?.fare != null ? ` · ${esc(alt.fare)} 元` : "";
  const badge = l.recommend ? "推荐" : "按距离";
  const head = `<b class="leg-mode">${esc(MODE_LABEL[useMode] || "方式待定")}</b>`
    + `<span class="leg-basis">${badge}</span>`
    + ` ${esc(fmtDistance(am))} · ${esc(fmtDuration(amin))}${fare} `
    + linkHtml(routeOf({ ...l, mode: useMode }), "查看走法");
  const others = (l.alternatives || []).filter((x) => x.mode !== useMode);
  const altRow = others.length
    ? `<span class="leg-alts">其它方式：${others.map((x) => `${esc(MODE_LABEL[x.mode])} ${esc(fmtDuration(x.minutes))}${x.fare != null ? `/${esc(x.fare)}元` : ""} ${linkHtml(routeOf({ ...l, mode: x.mode }), "走法")}`).join('<em>·</em>')}</span>`
    : "";
  const why = l.recommend?.reason
    ? `<span class="leg-why">${esc(l.recommend.reason)}${(l.recommend.sources || []).length ? ` <span class="leg-src">依据：${l.recommend.sources.map((s) => linkHtml(s.url, esc(s.title))).join(" ｜ ")}</span>` : ""}</span>`
    : "";
  return head + altRow + why;
}

const daySections = dayPlans.map((dp) => {
  const map = dayMaps.find((m) => m.day === dp.day);
  const stops = dp.points.map((p, i) => {
    const l = dp.legs[i];
    const legBlock = l
      ? `<div class="leg"><span class="leg-line"></span><span class="leg-text">${l.meters != null ? legHtml(l) : "该段算路失败，请点导航查看"}</span></div>`
      : `<div class="leg leg-end"><span class="leg-text">当日终点</span></div>`;
    return `<li class="stop">
      <div class="stop-head">
        <span class="num">${i + 1}</span>
        <div class="stop-body">
          <h3>${esc(p.label)}<span class="badge">${esc(badgeOf(i, dp.points.length))}</span></h3>
          ${p.label !== p.name ? `<p class="official">${esc(p.name)}</p>` : ""}
          ${p.photo ? `<figure class="shot"><img src="${esc(p.photo)}" alt="${esc(p.label)} 实景" loading="lazy" referrerpolicy="no-referrer"><figcaption>实景图 · 高德</figcaption></figure>` : ""}
          ${p.intro ? `<p class="intro">${esc(p.intro)}</p>` : ""}
          <p class="why"><b>为什么排它</b>${p.why ? esc(p.why) + " " : ""}<span class="role">${esc(roleNote(dp, i))}</span></p>
          ${p.officialTags?.length ? `<p class="tags official"><span class="tags-label">官方标签</span>${p.officialTags.map((t) => `<span>${esc(t)}</span>`).join("")}</p>` : ""}
          ${p.tags?.length ? `<p class="tags"><span class="tags-label">看点归纳</span>${p.tags.map((t) => `<span>${esc(t)}</span>`).join("")}</p>` : ""}
          <p class="addr">${esc(p.address || "地址待补")}</p>
          <div class="acts">${linkHtml(navOf(p), "步行导航")}<span class="sep">·</span>${linkHtml(detailOf(p), "地点详情")}</div>
          ${p.sources?.length ? `<p class="src">史料来源：${p.sources.map((s) => linkHtml(s.url, esc(s.title))).join(" ｜ ")}</p>` : ""}
        </div>
      </div>
      ${legBlock}
    </li>`;
  }).join("\n");
  const t = transfers.find((x) => x.from.id === dp.points.at(-1).id);
  const modeLabel = (m) => (m === "bus" ? "公交" : m === "car" ? "驾车" : m === "walk" ? "步行" : "方式待定");
  const transferBlock = t ? `<div class="transfer${t.failed ? " transfer-failed" : ""}">
    <b>去 Day ${dp.day + 1}</b>
    ${t.failed
      ? `<span>${esc(t.from.label)} → ${esc(t.to.label)} ｜ 该段公交与步行算路均无方案，请自行查询走法</span>`
      : `<span>${esc(t.from.label)} → ${esc(t.to.label)} ｜ ${modeLabel(t.mode)} ${esc(fmtDistance(t.meters))} · ${esc(fmtDuration(t.minutes))}${t.fare != null ? ` ｜ 票价约 ${esc(t.fare)} 元` : ""}${t.walkMeters != null ? ` ｜ 含步行接驳 ${esc(fmtDistance(t.walkMeters))}` : ""}${t.fallbackFrom ? `（${modeLabel(t.fallbackFrom)}无方案，已回落步行）` : ""}</span>
    ${linkHtml(routeOf(t), "查看转移路线")}`}
  </div>` : "";
  return `<section class="day">
    <h2><span class="day-tag">Day ${dp.day}</span>${esc(dp.points.map((p) => p.label).join(" → "))}</h2>
    <p class="day-meta">步行 ${esc(fmtDistance(dp.totalMeters))} ｜ 约 ${esc(fmtDuration(dp.totalMinutes))} ｜ ${dp.points.length} 个点</p>
    <div class="map pool-frame" data-pool-frame>
      <div class="pool-placeholder">滚动到此处加载地图…</div>
      <iframe data-src="${esc(map.url)}" loading="lazy" height="480" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" title="${esc(title)} Day${dp.day} · 高德地图"></iframe>
    </div>
    <ol class="route">
${stops}
    </ol>
    ${transferBlock}
  </section>`;
}).join("\n");

const html = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title>
<style>
  :root{--paper:#f6f4ef;--card:#fffdf9;--ink:#1b1e1a;--muted:#6d7268;--line:#e3ded2;--green:#2e6b4e;--ochre:#b0603a}
  *{box-sizing:border-box}
  body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Helvetica Neue",sans-serif;-webkit-font-smoothing:antialiased}
  .wrap{max-width:900px;margin:0 auto;padding:0 24px 96px}
  /* Hero：图带 + 深色信息带分离。文字不压图，任何照片都保证可读；无图时纯渐变 */
  .hero{position:relative;margin:0 -24px;background:#1b241d}
  .hero-media{position:relative;aspect-ratio:21/9;overflow:hidden;background:#243026}
  .hero-img{display:block;width:100%;height:100%;object-fit:cover}
  .hero-media::after{content:"";position:absolute;inset:auto 0 0 0;height:46%;
    background:linear-gradient(to top,#1b241d 0%,rgba(27,36,29,.55) 55%,rgba(27,36,29,0) 100%)}
  .hero-credit{position:absolute;right:14px;bottom:10px;z-index:2;font-size:11px;
    color:rgba(255,255,255,.72);letter-spacing:.06em;text-shadow:0 1px 6px rgba(0,0,0,.6)}
  .hero-inner{max-width:900px;margin:0 auto;padding:26px 24px 30px}
  .kicker{font-size:11.5px;letter-spacing:.26em;text-transform:uppercase;color:#8fb69c;margin:0 0 12px;font-weight:600}
  h1{font-family:"Songti SC","Noto Serif SC",serif;font-weight:700;font-size:clamp(32px,5.4vw,52px);
    line-height:1.14;margin:0 0 22px;color:#fff;letter-spacing:.01em}
  .stats{display:flex;flex-wrap:wrap;gap:10px}
  .stat{display:flex;align-items:baseline;gap:6px;padding:7px 14px;border-radius:999px;
    background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.20)}
  .stat b{font-family:"Songti SC","Noto Serif SC",serif;font-size:19px;font-weight:700;color:#fff;line-height:1.2}
  .stat span{font-size:11.5px;color:#b9cdbf;letter-spacing:.08em}
  .note{margin:20px 0 0;font-size:12.5px;color:#9aa093;line-height:1.7}
  .day{margin-top:60px}
  .day h2{font-family:"Songti SC","Noto Serif SC",serif;font-size:22px;margin:0 0 6px;padding-bottom:10px;border-bottom:2px solid var(--line);line-height:1.5}
  .day-tag{display:inline-block;margin-right:12px;padding:2px 12px;background:var(--green);color:#fff;border-radius:6px;font-size:15px;vertical-align:3px}
  .day-meta{margin:8px 0 18px;font-size:13.5px;color:var(--ochre)}
  .map{position:relative;margin:0 0 26px;border-radius:12px;overflow:hidden;background:var(--card);border:1px solid var(--line);box-shadow:0 2px 14px rgba(27,30,26,.06);height:480px}
  .map iframe{display:block;width:100%;height:100%;border:0}
  .pool-placeholder{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#9aa093;font-size:13px;background:#efede7}
  .pool-frame.is-live .pool-placeholder{display:none}
  ol.route{list-style:none;margin:0;padding:0}
  .stop-head{display:flex;gap:16px;align-items:flex-start}
  .num{flex:0 0 auto;width:32px;height:32px;border-radius:50%;background:var(--green);color:#fff;font-family:"Songti SC","Noto Serif SC",serif;font-size:15px;font-weight:700;display:flex;align-items:center;justify-content:center;margin-top:2px}
  .stop-body{flex:1 1 auto;min-width:0}
  .stop-body h3{margin:0;font-size:17.5px;font-weight:600;line-height:1.45}
  .badge{display:inline-block;margin-left:9px;padding:1px 7px;border-radius:4px;background:rgba(46,107,78,.1);color:var(--green);font-size:11.5px;font-weight:600;vertical-align:2px}
  .official{margin:2px 0 0;font-size:12.5px;color:#9aa093}
  .overview{margin:34px 0 0}
  .lead{margin:0;padding:0 0 0 20px;border-left:3px solid var(--green);
    font-family:"Songti SC","Noto Serif SC",serif;font-size:19px;line-height:2.0;color:#2b322b;letter-spacing:.01em}
  h2.mini{font-family:-apple-system,"PingFang SC",sans-serif;font-size:12px;font-weight:700;
    letter-spacing:.2em;color:var(--green);margin:34px 0 12px;padding:0;border:0}
  .facts-head{display:flex;align-items:baseline;justify-content:space-between;gap:16px;flex-wrap:wrap}
  .facts-head h2.mini{margin-bottom:12px}
  .facts-note{font-size:12.5px;color:var(--muted)}
  /* 日卡：结构化等长内容用网格；每项内部三段固定，不会出现高低参差 */
  .brief{margin:0}
  .brief-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
  .brief-cards>div{background:var(--card);border:1px solid var(--line);border-radius:12px;
    padding:16px 18px;display:flex;flex-direction:column;gap:10px;
    box-shadow:0 1px 3px rgba(27,30,26,.04)}
  .brief-cards dt{font-family:"Songti SC","Noto Serif SC",serif;font-size:13px;font-weight:700;
    letter-spacing:.1em;color:#fff;background:var(--green);align-self:flex-start;
    padding:3px 12px;border-radius:6px;margin:0}
  .brief-cards dd{margin:0;display:flex;flex-direction:column;gap:9px}
  .card-route{font-size:14px;line-height:1.85;color:#2f362d;font-weight:500}
  .card-route i{font-style:normal;color:#b6bdb2;margin:0 5px}
  .card-meta{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap;
    padding-top:9px;border-top:1px dashed var(--line)}
  .card-meta b{font-family:"Songti SC","Noto Serif SC",serif;font-size:17px;color:var(--ochre);font-weight:700}
  .card-meta em{font-style:normal;font-size:11.5px;color:#9aa093}
  .card-flag{font-size:12px;line-height:1.65;color:#7d8a78}
  .card-flag.is-warn{color:#a4653c}
  /* 读前须知：悬挂标签行，长文本自然撑高，不用网格 → 无空格、无参差 */
  .brief-notes{display:block;border-top:1px solid var(--line)}
  .brief-notes>div{display:grid;grid-template-columns:96px 1fr;gap:18px;
    padding:14px 0;border-bottom:1px solid var(--line)}
  .brief-notes dt{font-size:12px;font-weight:700;letter-spacing:.1em;color:var(--green);margin:0;padding-top:2px}
  .brief-notes dd{margin:0;font-size:14px;line-height:1.85;color:#4a5044}
  .shot{margin:12px 0 0}
  .shot img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;border-radius:8px;border:1px solid var(--line);background:#eceae4}
  .shot figcaption{margin-top:5px;font-size:11.5px;color:#9aa093}
  .intro{margin:12px 0 0;font-size:15px;line-height:1.85;color:#33382f}
  .why{margin:12px 0 0;padding:11px 14px;background:rgba(46,107,78,.06);border-left:3px solid var(--green);border-radius:0 6px 6px 0;font-size:14px;line-height:1.8;color:#2c3a2f}
  .why b{display:block;font-size:11.5px;letter-spacing:.14em;color:var(--green);margin-bottom:3px;font-weight:700}
  .why .role{color:#5d6357}
  .tags{margin:11px 0 0;display:flex;flex-wrap:wrap;gap:6px}
  .tags span{padding:2px 9px;border-radius:20px;background:#eeece5;color:#5d6357;font-size:12px}
  .tags .tags-label{background:none;color:#9aa093;font-size:11px;letter-spacing:.1em;padding-left:0}
  .tags.official span{background:rgba(46,107,78,.1);color:#3d5a45}
  .addr{margin:8px 0 0;font-size:13.5px;color:var(--muted)}
  .acts{margin:7px 0 0;font-size:13.5px}
  .acts .sep{margin:0 8px;color:var(--line)}
  .src{margin:10px 0 0;font-size:11.5px;color:#9aa093;line-height:1.7}
  .src a{color:#7d8a78;border-bottom-color:rgba(125,138,120,.3)}
  .leg{display:flex;gap:16px;align-items:center;padding:12px 0 14px}
  .leg-line{flex:0 0 auto;width:32px;height:26px;position:relative}
  .leg-line::before{content:"";position:absolute;left:15.5px;top:-4px;bottom:-4px;width:1px;background:repeating-linear-gradient(to bottom,var(--line) 0 4px,transparent 4px 8px)}
  .leg-text{font-size:13px;color:var(--ochre)}
  .leg-text a{margin-left:8px;font-size:12.5px}
  .leg-mode{font-family:"Songti SC","Noto Serif SC",serif;font-size:14px;color:var(--green);font-weight:700}
  .leg-basis{display:inline-block;margin-left:6px;padding:1px 6px;border-radius:4px;font-size:10.5px;
    background:rgba(46,107,78,.1);color:var(--green);letter-spacing:.06em;vertical-align:1px}
  .leg-alts{display:block;margin-top:4px;font-size:12px;color:#7d8a78;line-height:1.9}
  .leg-alts em{font-style:normal;color:#c3c9bd;margin:0 7px}
  .leg-why{display:block;margin-top:4px;font-size:12.5px;color:#4a5044;line-height:1.8}
  .leg-src{color:#9aa093;font-size:11.5px}
  .leg-src a{color:#7d8a78;border-bottom-color:rgba(125,138,120,.3)}
  .bus-alt{display:block;margin-top:3px;color:#5d6357;font-size:12.5px}
  .leg-end .leg-text{color:var(--muted)}
  .transfer{margin:8px 0 0;padding:14px 18px;background:var(--card);border:1px dashed var(--ochre);border-radius:10px;font-size:13.5px;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:baseline}
  .transfer b{color:var(--ochre);font-size:12px;letter-spacing:.1em}
  .transfer-failed{border-color:#b0603a;background:rgba(176,96,58,.06)}
  .transfer span{color:#4a5044}
  a{color:var(--green);text-decoration:none;border-bottom:1px solid rgba(46,107,78,.28)}
  a:hover{border-bottom-color:var(--green)}
  h2.bounds-title{font-family:"Songti SC","Noto Serif SC",serif;font-size:21px;margin:56px 0 18px;padding-bottom:10px;border-bottom:2px solid var(--line)}
  .bounds{margin:0;padding:20px 22px;background:var(--card);border:1px solid var(--line);border-radius:10px}
  .bounds li{font-size:13.5px;color:var(--muted);margin:0 0 9px}
  .bounds li:last-child{margin-bottom:0}
  footer{margin-top:44px;padding-top:18px;border-top:1px solid var(--line);font-size:12.5px;color:var(--muted)}
  @media (max-width:640px){
    .wrap{padding:0 18px 72px}
    .hero{margin:0 -18px}
    .hero-media{aspect-ratio:16/9}
    .hero-inner{padding:22px 18px 24px}
    .stat{padding:6px 11px}.stat b{font-size:16px}
    .lead{font-size:17px;line-height:1.9;padding-left:14px}
    .brief-cards{grid-template-columns:1fr}
    .brief-notes>div{grid-template-columns:1fr;gap:6px;padding:12px 0}
    .leg{gap:12px}.map{height:420px}
  }
</style>
</head>
<body>
<div class="wrap">
  <header class="hero${heroPhoto ? " has-photo" : ""}">
    ${heroPhoto ? `<div class="hero-media"><img class="hero-img" data-cover="1" src="${esc(heroPhoto)}" alt="" referrerpolicy="no-referrer"><span class="hero-credit">封面 · ${esc(heroCredit)}</span></div>` : ""}
    <div class="hero-inner">
      <p class="kicker">${esc(city.name)} · ${dayPlans.length} DAYS</p>
      <h1>${esc(title)}</h1>
      <div class="stats">
        <div class="stat"><b>${dayPlans.length}</b><span>天</span></div>
        <div class="stat"><b>${allPoints.length}</b><span>站</span></div>
        <div class="stat"><b>${esc(fmtDistance(totalMeters))}</b><span>步行合计</span></div>
        <div class="stat"><b>${esc(fmtDuration(totalMinutes))}</b><span>纯步行</span></div>
      </div>
    </div>
  </header>
  <section class="overview">
    <p class="lead">${esc(overview.lead)}</p>
    <div class="facts-head">
      <h2 class="mini">行程骨架</h2>
      ${dayCompare ? `<span class="facts-note">${esc(dayCompare)}</span>` : ""}
    </div>
    <dl class="brief brief-cards">${factBrief.map((b) => `<div data-auto="1"><dt>${esc(b.label)}</dt><dd>${b.html || esc(b.text)}</dd></div>`).join("")}</dl>
    ${noteBrief.length ? `<h2 class="mini">读前须知</h2>
    <dl class="brief brief-notes">${noteBrief.map((b) => `<div><dt>${esc(b.label)}</dt><dd>${esc(b.text)}</dd></div>`).join("")}</dl>` : ""}
    <p class="note">${esc(selectionNote)} 转移数值按 ${esc(depart.slice(0, 16))} 出发计算。</p>
  </section>
${daySections}
  <h2 class="bounds-title">说明与边界</h2>
  <ul class="bounds">
${boundary.map((b) => `    <li>${esc(b)}</li>`).join("\n")}
  </ul>
  <footer>地图与算路数据来自高德地图。段间数值为推荐方案，不含游览停留时间。</footer>
</div>
<script>
(function () {
  var MAX = 2;
  var frames = [].slice.call(document.querySelectorAll('[data-pool-frame] iframe'));
  var ticking = false;
  function update() {
    ticking = false;
    var mid = window.scrollY + window.innerHeight / 2;
    var ranked = frames.map(function (f) {
      var r = f.getBoundingClientRect();
      var center = r.top + window.scrollY + r.height / 2;
      return { f: f, d: Math.abs(center - mid) };
    }).sort(function (a, b) { return a.d - b.d; });
    ranked.forEach(function (x, i) {
      var holder = x.f.closest('[data-pool-frame]');
      if (i < MAX) {
        if (!x.f.getAttribute('src')) x.f.setAttribute('src', x.f.getAttribute('data-src'));
        if (holder) holder.classList.add('is-live');
      } else {
        x.f.removeAttribute('src');
        if (holder) holder.classList.remove('is-live');
      }
    });
  }
  function schedule() { if (ticking) return; ticking = true; requestAnimationFrame(update); }
  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  update();
})();
</script>
</body>
</html>`;

mkdirSync(outDir, { recursive: true });
const slug = title.replace(/[^\w\u4e00-\u9fa5]+/g, "-").replace(/^-+|-+$/g, "") || "trip";
writeFileSync(join(outDir, `${slug}.md`), md.join("\n"));
writeFileSync(join(outDir, `${slug}.html`), html);
writeFileSync(join(outDir, `${slug}.data.json`), JSON.stringify({
  title, city, selectionNote, days: dayPlans.length, perDay, transferMode, depart,
  ladder: ladder.map((r) => ({ mode: r.mode, max: r.max === Infinity ? null : r.max })),
  legRecommendations: Object.keys(legRec).length,
  recommendDays, planCost: planned.cost, caps: planned.caps,
  heatGate: { ratio: heatRatio, floor: heatFloor },
  dayPlans: dayPlans.map((dp) => ({
    ...dp,
    points: dp.points.map((p, i) => ({ ...p, badge: badgeOf(i, dp.points.length) })),
  })),
  transfers, dropped, totalMeters, totalMinutes, dayMaps,
}, null, 2));

console.log(JSON.stringify({
  title, days: dayPlans.length, points: allPoints.length, totalMeters, totalMinutes,
  dropped: dropped.map((p) => p.label || p.name),
  md: join(outDir, `${slug}.md`), html: join(outDir, `${slug}.html`), data: join(outDir, `${slug}.data.json`),
}, null, 2));