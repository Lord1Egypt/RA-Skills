// citywalk 编排层：领域输入 → 选点 → 就近排序 → 逐段真实算路 → Markdown + 单文件 HTML。
// 用法：
//   node citywalk.mjs --city 杭州 --area 西湖 --max-points 6 --out ./out
//   node citywalk.mjs --city 杭州 --points "断桥残雪;曲院风荷;花港观鱼;雷峰塔" --out ./out
//   node citywalk.mjs --city 上海 --area 武康路 --theme 咖啡 --max-km 5 --start "上海图书馆地铁站"
// 选点规则：用户给了 --points 就用；没给则按 --area/--theme 搜热门（评论数排序）并按地理半径过滤。
// 排序：从锚点出发最近邻贪心；候选用直线距离挑，实际段距用真实步行算路。

import { staticReport, structureSummary, softNotes } from "./static-check.mjs";
import { constraintMd, timelineMd, mealsMd, lodgingMd, returnMd, checklistMd, planBMd, budgetMd, cityTransitMd } from "./render-md.mjs";
import { mkdirSync, writeFileSync, readFileSync, existsSync } from "node:fs";
import { join, resolve } from "node:path";
import {
  resolveCity, searchPois, findPoi, walkLeg, legOptions, haversine, normalizeDepart, parseLadder, MODE_LABEL,
  embedUrl, jumpUrl, iframeHtml, linkHtml, fmtDistance, fmtDuration, POINT_MAX, loadPlacesFile, loadRouteData, nameCoverage,
} from "./amap.mjs";
import { buildPool, annotateClose, buildTimeline, dayLoad, legEndpoints, dEdge, entryOf, exitsOf } from "./select.mjs";
import {
  RENDER_CSS, tocHtml, overviewMapHtml, metaBarHtml, curateTags, isPartialContent, constraintsHtml, contentStub, timelineHtml,
  mealsHtml, lodgingHtml, returnHtml, checklistHtml, planBHtml, budgetHtml, cityTransitHtml,
  mapCaptionText, mapBoundaryLine, legModeLabel, legIsEstimated, estPrefix, otherLegAlternatives,
} from "./render.mjs";

// 官方标签展示上限：精选由内容层负责，脚本只兜底截断
const TAG_MAX = 4;

// 当日主导方式：按「实际采用方式」的里程占比取最大。首站没有上一段，用它兜底。
const dominantModeOf = (legs) => {
  const sum = {};
  for (const l of legs || []) {
    const m = l?.recommend?.mode || l?.mode;
    if (!m) continue;
    const a = (l.alternatives || []).find((x) => x.mode === m);
    sum[m] = (sum[m] || 0) + (a ? a.meters : (l.meters || 0));
  }
  return Object.entries(sum).sort((a, b) => b[1] - a[1])[0]?.[0] || "walk";
};

// 半成品内容层门禁：手写的最小文件（无骨架标记、无导语、无人文、无段推荐）会让产物
// 安静降级——页面看着完成了，Agent 就不会回头补 insideMeters/constraints。
// 纯文档措辞约束力弱，这里默认 exit 2 并给出可复制命令；--allow-partial 供调试放行。
function assertContentUsable(parsed, flags, cmdHint) {
  if (flags["allow-partial"]) return;
  if (!isPartialContent(parsed)) return;
  console.error(`内容层疑似手写最小文件：无骨架标记、无 overview.lead、无 intro、无 legs。这样产出会静默降级（体力只算段间、无约束校验、无段推荐）。`);
  console.error(`请先执行：${cmdHint}`);
  console.error(`填完 intro/why/reason/sources 后带 --content 重生成。仅调试可加 --allow-partial 放行。`);
  process.exit(2);
}

const argv = process.argv.slice(2);
const flags = {};
// 未知参数必须报错：静默接受会让拼错或已废弃的参数看起来生效而实际无效。
// 加新开关的顺序：先写实现（读 flags），再进白名单，最后同步 parameters.md。反过来就会静默接受无效参数。
const KNOWN = new Set(["city", "area", "theme", "points", "max-points", "max-km", "start",
  "radius", "min-gap", "min-reviews", "min-reviews-ratio", "mode-ladder", "depart", "content", "title", "out", "src", "host", "emit-content-stub", "detail", "allow-partial", "plan-only", "places-file", "route-data", "allow-estimate"]);
for (let i = 0; i < argv.length; i++) {
  if (!argv[i].startsWith("--")) {
    // 实测 Agent 把内容层路径当位置参数传，旧报错只说「无法识别」，它只好去 grep flags 解析源码。
    const looksPath = /\.(json|md|html)$/i.test(argv[i]) || argv[i].includes("/");
    console.error(`无法识别的参数：${argv[i]}`);
    if (looksPath) console.error(`这看起来是文件路径。本脚本只接受 --开关 形式；内容层请写：--content "${argv[i]}"`);
    process.exit(2);
  }
  const key = argv[i].slice(2);
  if (!KNOWN.has(key)) { console.error(`未知参数：--${key}。可用参数见 references/parameters.md`); process.exit(2); }
  flags[key] = ["emit-content-stub","allow-partial","plan-only","allow-estimate"].includes(key) ? "1" : argv[++i];
}
if (!flags.city) {
  console.error('用法：node citywalk.mjs --city 城市 [--area 区域] [--theme 主题] [--points "名1;名2"] [--max-points N] [--max-km N] [--start 起点] [--title 标题] [--out 目录]');
  process.exit(2);
}

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const log = (...a) => console.error(...a);

// 数值与时刻参数在入口校验：格式不对要干净报错，不能抛裸堆栈或让 NaN 流进选点。
function numFlag(name, raw, dflt, min, max) {
  if (raw === undefined) return dflt;
  const n = Number(raw);
  if (!Number.isFinite(n) || n < min || n > max) {
    console.error(`参数格式不对：--${name} 应为 ${min}–${max} 之间的数字，收到「${raw}」`);
    process.exit(2);
  }
  return n;
}
// 用户点名了景点且没显式给 --max-points 时放开到 POINT_MAX：默认 6 会把点名点静默截断
// （实测给 9 个点名点只收 6 个、dropped 为空）。显式传了才按用户给的来。
const maxPoints = Math.round(numFlag("max-points", flags["max-points"], flags.points ? POINT_MAX : 6, 1, POINT_MAX));
const maxKm = flags["max-km"] === undefined ? null : numFlag("max-km", flags["max-km"], 1, 0.1, 1000);
const radius = numFlag("radius", flags.radius, flags.area ? 3000 : 10000, 1, 200000);
const minGap = numFlag("min-gap", flags["min-gap"], 150, 0, 100000);
const heatRatio = numFlag("min-reviews-ratio", flags["min-reviews-ratio"], 0.05, 0, 1);
const heatFloor = numFlag("min-reviews", flags["min-reviews"], 20, 0, 10000000);
const ladder = parseLadder(flags["mode-ladder"]);
let depart;
try { depart = normalizeDepart(flags.depart); }
catch (e) { console.error(`参数格式不对：${e.message}`); process.exit(2); }
const outDir = resolve(flags.out || "./citywalk-out");

log(`城市：${flags.city}`);
let pf = null;
let externalRoutes = [];
try {
  pf = flags["places-file"] ? loadPlacesFile(flags["places-file"]) : null;
  externalRoutes = [...(pf ? pf.routes : []), ...(flags["route-data"] ? loadRouteData(flags["route-data"]) : [])];
} catch (e) { console.error("外部坐标/路线文件错误：" + e.message); process.exit(2); }
const routeOpts = { dateTime: depart, pick: "fastest", ladder, allowEstimate: flags["allow-estimate"] === "1", externalRoutes };
let city;
if (pf) {
  city = pf.city;
  log(`  使用外部坐标文件候选 ${pf.points.length} 个（已统一为 GCJ-02），跳过城市接口解析`);
} else {
  try { city = await resolveCity(flags.city); }
  catch (e) { console.error("城市解析失败：" + e.message); process.exit(1); }
  log(`  adcode=${city.adcode} 中心=${city.lng},${city.lat}`);
}

// ---- 选点 ----
let legRec = {};
let content = {};
let contentParsed = null;
let overview = null;
let extras = { meals: [], lodging: [], returnTrip: [], checklist: [], planB: [], budget: [], cityTransit: null };
let candidates = [];
let effGap = minGap;
let anchor = null;
let selectionNote = "";
let center = city;
const userSpecified = !!flags.points;

if (flags.points) {
  const names = flags.points.split(/[;；]/).map((s) => s.trim()).filter(Boolean);
  log(`用户指定 ${names.length} 个地点`);
  for (const n of names) {
    try {
      let p = null;
      if (pf) {
        const exact = pf.points.find((x) => x.name === n || x.label === n);
        if (exact) p = exact;
        else {
          const scored = pf.points.map((x) => ({ x, cov: nameCoverage(n, x.name) })).sort((a, b) => b.cov - a.cov);
          if (scored[0] && scored[0].cov >= 0.8) p = scored[0].x;
          else throw new Error(`外部坐标文件中无「${n}」的可信匹配（未拿其它点顶替）`);
        }
      } else p = await findPoi(n, city.adcode);
      candidates.push({ ...p, label: n });
      log(`  ✓ ${n} → ${p.name} (${p.id})`);
    } catch (e) {
      log(`  ✗ ${n}：${e.message}`);
    }
  }
  selectionNote = pf ? "点位由你指定；坐标来自外部坐标文件（已统一 GCJ-02，坐标出处记录于数据文件），由脚本按坐标做就近排序并生成官方嵌入连线地图。" : "点位由你指定，坐标与地址取自高德 POI 数据。";
} else {
  const kw = `${flags.area || flags.city} ${flags.theme || "景点"}`;
  log(pf ? `使用外部坐标文件候选池（${pf.points.length} 点）` : `未指定点位，搜索热门：「${kw}」`);
  let list = [];
  if (pf) list = pf.points;
  else {
    try { list = await searchPois(kw, city.adcode, 40); }
    catch (e) { console.error("主题/区域检索失败：" + e.message); process.exit(1); }
  }
  let areaId = null;
  const knownAreas = [city.name, flags.city];
  if (flags.area && !pf) {
    try {
      center = await findPoi(flags.area, city.adcode);
      areaId = center.id;
      knownAreas.push(center.name, flags.area);
      log(`  区域锚点：${center.name}（只作中心，不计入站点）`);
    } catch { log(`  区域「${flags.area}」未定位，回落城市中心`); }
  }
  // 与 trip 共用同一套前处理：类目/区域级/半径/同实体/间距/热度门限
  const noHeatGate = Boolean(pf) || list.tier === "poiTips";
  const effRadius = pf && flags.radius === undefined ? 100000 : radius;
  const r = buildPool(list, {
    center, areaId: pf ? null : areaId, radius: effRadius, knownAreas, minGap,
    ratio: noHeatGate ? 0 : heatRatio, floor: noHeatGate ? 0 : heatFloor, need: maxPoints,
  });
  const { pool, qualified, threshold, stats } = r;
  effGap = stats.effGap;
  log(`  原始 ${stats.raw} → 类目 ${stats.afterCategory} → 半径 ${stats.afterRange} → 同类锚定 ${stats.afterCategoryAnchor}（锚 ${stats.anchorCategories.join('/')}）→ 同实体去重 ${stats.afterDedup} → 间距 ${stats.afterMinGap}（有效间距 ${stats.effGap}m，最近邻中位 ${stats.nnMedian}m） → 热度达标 ${stats.qualified}（门限 ${threshold} 条）`);
  // 热度截池：先按热度取够候选池（2–3 倍容量），再在池内做最近邻链，
  // 避免「热度只决定起点、后续纯几何最近邻」把冷门点塞进来。
  candidates = qualified.slice(0, Math.max(maxPoints * 3, maxPoints));
  log(`  候选池（距${flags.area ? "区域" : "城市"}中心）：${candidates.slice(0, maxPoints).map((p) => `${p.label || p.name} ${(haversine(center, p) / 1000).toFixed(1)}km/${p.reviews}评`).join("、")}`);
  if (!candidates.length && pool.length) {
    log(`  热度门限 ${threshold} 条过高，池内最高仅 ${pool[0].reviews} 条；放宽 --min-reviews-ratio 或 --min-reviews 重试`);
  }
  if (candidates.length < maxPoints) log(`  达标点仅 ${candidates.length} 个（上限 ${maxPoints}），按实际数量排，不凑低热度点`);
  selectionNote = pf
    ? `点位候选来自外部坐标文件（已统一 GCJ-02，坐标出处见数据文件），经脚本去重、间距与容量筛选后由脚本按坐标就近串联；未获取评论热度，未按热度排序。`
    : list.tier === "poiTips"
      ? `点位由位置提示降级接口检索选出：已过滤无坐标泛提示项、排除交通设施/出入口类并做去重与间距筛选；未获取评论热度，未按热度排序。`
      : `点位由高德「${kw}」搜索结果选出：排除交通设施/出入口/道路类，过滤到距${flags.area ? "区域" : "城市"}中心 ${(effRadius / 1000).toFixed(0)} 公里内，同实体去重、相邻间距不小于 ${stats.effGap} 米（按片区空间尺度自适应），并只保留评论数不低于 ${threshold} 条的地点。`;
}
if (!candidates.length) { console.error("没有可用点位，换个区域或主题重试"); process.exit(1); }

if (flags.start) {
  try { anchor = pf ? (pf.points.find((x) => x.name === flags.start || x.label === flags.start) || null) : await findPoi(flags.start, city.adcode); if (!anchor) throw new Error("外部文件未含该起点"); log(`起点锚点：${anchor.name}`); }
  catch { log(`起点「${flags.start}」未定位，改用热度最高的点起算`); }
}
if (!anchor) anchor = candidates[0];

// ---- 选站：热度种子 + 最远点采样（热门路径）----
// 纯最近邻会把 N 站全选进同一个同质簇（实测外滩 5 站总长仅 841m，全在观景台一带）。
// 改为先按「离已选集合最远」铺开选站，保证路线覆盖片区；再对选中的站做就近排序。
// 用户显式指定的点不参与采样，全部保留。
let pool = candidates.filter((p) => p.id !== anchor.id);
if (!userSpecified && pool.length > maxPoints - 1) {
  const picked = [anchor];
  const cand = [...pool];
  while (picked.length < maxPoints && cand.length) {
    let bi = 0, bd = -1;
    cand.forEach((p, i) => {
      const d = Math.min(...picked.map((q) => haversine(q, p)));
      if (d > bd) { bd = d; bi = i; }
    });
    picked.push(cand.splice(bi, 1)[0]);
  }
  pool = picked.slice(1);
  log(`  铺开选站（最远点采样）：${picked.map((p) => p.label || p.name).join("、")}`);
}

// 与 trip 同契约：只回显选点，不算路不产文件。放在算路之前，换点集时秒级看穿离群点。
if (flags["plan-only"]) {
  const sel = [anchor, ...pool];
  log(`  --plan-only：只回显选点，不算路、不生成产物。距离基准＝${flags.area ? "区域" : "城市"}中心。`);
  log(`    起点 ${anchor.label || anchor.name} → 候选 ${pool.map((p) => p.label || p.name).join("、") || "（无）"}`);
  log(`  选点对输入顺序完全不变（规范化键 ＋ 最远点采样），不要试变体、不要为降距离删点。`);
  log(`  未改选点参数时 --plan-only 不必重复跑；改了选点可用 --plan-only 快速看候选池（此处未算路，正式站序以生成时为准），不要 import 技能内部模块穷举。`);
  console.log(JSON.stringify({
    planOnly: true, maxPoints, start: anchor.label || anchor.name, centerBasis: flags.area ? "area" : "city", orderInvariant: true,
    points: sel.map((p) => ({ id: p.id, label: p.label || p.name, kmFromCenter: +(haversine(center, p) / 1000).toFixed(1), reviews: p.reviews || 0 })),
    note: "未算路；最终站序与里程以正式生成为准",
  }, null, 2));
  process.exit(0);
}

if (flags.content) {
  if (!existsSync(flags.content)) { console.error(`内容文件不存在：${flags.content}`); process.exit(1); }
  const parsed = JSON.parse(readFileSync(flags.content, "utf8"));
  contentParsed = parsed;
  assertContentUsable(parsed, flags, 'node scripts/citywalk.mjs --city <城市> --points "<点名单>" --emit-content-stub --out ./out');
  content = parsed.points || {};
  legRec = parsed.legs || {};
  overview = parsed.overview || null;
  extras = {
    meals: parsed.meals || [], lodging: parsed.lodging || [], returnTrip: parsed.returnTrip || [],
    checklist: parsed.checklist || [], planB: parsed.planB || [], budget: parsed.budget || [],
    cityTransit: parsed.cityTransit || null,
  };
}
// 内容层字段必须在排序与算路之前落到点上：gate 决定有向边权与门点算路
for (const p of [...pool, anchor]) {
  const c = content[p.id];
  if (!c) continue;
  Object.assign(p, {
    intro: c.intro, why: c.why, officialTags: curateTags({ ...c, officialTags: c.officialTags || [] }, TAG_MAX),
    tags: c.tags || [], sources: c.sources || [],
    stayMinutes: c.stayMinutes ?? null, insideMeters: c.insideMeters ?? null,
    constraints: c.constraints || [], bestTime: c.bestTime || null,
    ...(c.gate ? { gate: c.gate } : {}),
    // 允许内容层显式写 "photo": "" 合法隐藏坏图（目视确认拍的不是本体时），
    // 走重生成保持 html/md/data 一致；严禁手改产物。
    ...(c.photo !== undefined ? { photo: c.photo || "" } : {}),
  });
}
for (const p of [...pool, anchor]) {
  if (!(p.constraints || []).some((c) => c.kind === "entry")) continue;
  const e = p.gate?.entry, xs = p.gate?.exits || (p.gate?.exit ? [p.gate.exit] : []);
  if (!(e && xs.some((x) => haversine(e, x) > 50))) {
    console.error(`单向景区「${p.label || p.name}」标了 entry 约束，但内容层未给相距 >50m 的 gate.entry 与 gate.exits。请补齐门点坐标后重试。`);
    process.exit(1);
  }
}

// ---- 就近排序 + 真实算路 ----
const ordered = [anchor];
const legs = [];
let totalMeters = 0;
let totalMinutes = 0;

while (ordered.length < maxPoints && pool.length) {
  const last = ordered[ordered.length - 1];
  let bestIdx = -1;
  let bestD = Infinity;
  pool.forEach((p, i) => {
    // 热门选点时跳过与已选站点过近的点：几十米内的两个点不构成两站。用户显式指定的点不受此限。
    if (!userSpecified && ordered.some((o) => haversine(o, p) < effGap)) return;
    const d = dEdge(last, p);   // 有向门点：出口→入口，与算路同口径
    if (d < bestD) { bestD = d; bestIdx = i; }
  });
  if (bestIdx < 0) { log("  剩余候选均与已选站点过近，停止"); break; }
  const next = pool[bestIdx];
  let leg;
  let failed = false;
  try { const ep = legEndpoints(last, next); leg = await legOptions(ep.from, ep.to, routeOpts); }
  catch (e) {
    // 与 trip 统一契约：算路失败保留该点并标注，不静默丢点（丢点会让用户指定的点消失）
    log(`  算路失败 ${next.label || next.name}：${e.message}（点保留，该段标注失败）`);
    leg = { meters: null, seconds: null, minutes: null };
    failed = true;
  }
  if (!failed && maxKm && (totalMeters + leg.meters) / 1000 > maxKm) {
    log(`  加入 ${next.name} 会超出 ${maxKm} 公里上限，停止`);
    break;
  }
  // 热门自动选点：若该段直线距离已远超步行舒适范围且池内有替代，跳过该点。
  // 用户明确指定的点绝不跳过——那是契约；方式由距离阶梯自动决定，不再硬凑步行。
  const walkMax = (ladder.find((r) => r.mode === "walk") || { max: 3000 }).max;
  if (!userSpecified && !failed && leg.straight > walkMax * 2 && pool.length > 1) {
    log(`  ${next.label || next.name} 直线 ${leg.straight}m 远超步行范围，池内有替代，跳过`);
    pool.splice(bestIdx, 1);
    continue;
  }
  pool.splice(bestIdx, 1);
  ordered.push(next);
  legs.push({ from: last, to: next, ...leg, failed });
  totalMeters += leg.meters || 0;
  totalMinutes += leg.minutes || 0;
  const alts = (leg.alternatives || []).map((x) => `${MODE_LABEL[x.mode]}${x.minutes}分`).join("/");
  log(`  ${last.label || last.name} → ${next.label || next.name}：${failed ? "算路失败" : `${MODE_LABEL[leg.mode]} ${fmtDistance(leg.meters)} / ${fmtDuration(leg.minutes)}｜可选 ${alts}`}`);
}

const points = ordered.map((p) => ({ ...p, label: p.label || p.name }));
// 片区过小时如实告知：不拒绝产出（几百米的扫街/拍照/带娃漫步是合法需求），
// 但提示必须进产物与 data.json，不能只打在 stderr 让读者看不到。
const smallArea = !userSpecified && points.length >= 3 && totalMeters / points.length < 300;
if (smallArea) {
  log(`  提示：${points.length} 站总步行仅 ${fmtDistance(totalMeters)}（人均 ${Math.round(totalMeters / points.length)}m），该片区尺度偏小。建议扩大搜索半径或换更大区域，否则更像一处景点的内部游线。`);
}
const byId = new Map(points.map((p) => [p.id, p]));
const labelOf = (p) => byId.get(p.id)?.label || p.name;

// 人文内容来自 --content 文件（Agent 联网核验后写入），脚本不编造景点介绍。
// overview 为整条行程的整体介绍（lead + points），同样由 Agent 撰写；缺失时用数据事实兜底。
const missing = [];
for (const p of points) {
  const c = content[p.id];
  if (!c) missing.push(p.label);
}
if (missing.length) log(`\n注意：${missing.length} 个点缺人文内容（${missing.join("、")}），产出只含数据与路线，不编造介绍。用 --content 补齐。`);
// 段推荐按「起点POI>终点POI」索引，描述两点间走法，与站序无关，重跑不会过期
for (const l of legs) {
  const r = legRec[`${l.from.id}>${l.to.id}`];
  // 只有「填了方式且给了理由」才算推荐：骨架预填 mode 而 reason 为空时，
    // 不能把未核验的自动算路段标成「推荐」。
    if (!r) continue;
    if (Array.isArray(r.forbidModes) && r.forbidModes.length) l.forbidModes = r.forbidModes;
    if (r.modeLabel != null && String(r.modeLabel).trim()) l.modeLabel = String(r.modeLabel).trim();
    if (!r.mode) continue;   // 骨架留空段不是「推荐失败」，不该刷告警
    if (!String(r.reason || "").trim()) {
      log(`  段推荐 ${l.from.label}→${l.to.label} 只填了 mode 没给 reason，按「按距离」处理（推荐必须附核验理由）`);
      continue;
    }
    if ((l.alternatives || []).some((x) => x.mode === r.mode)) {
    l.recommend = { mode: r.mode, reason: r.reason || "", sources: r.sources || [] };
  } else if (r) log(`  段推荐 ${l.from.label}→${l.to.label} 指定的 ${r.mode} 无可行方案，回落自动选中`);
}
// 推荐覆盖后重算总计，保证与逐段之和一致
totalMeters = 0; totalMinutes = 0;
for (const l of legs) {
  const use = l.recommend?.mode || l.mode;
  const a = (l.alternatives || []).find((x) => x.mode === use);
  totalMeters += a ? a.meters : (l.meters || 0);
  totalMinutes += a ? a.minutes : (l.minutes || 0);
}
const hasContent = points.some((p) => p.intro);
const title = flags.title || `${flags.area || flags.city} citywalk`;
log(`\n共 ${points.length} 个点，步行 ${fmtDistance(totalMeters)}，约 ${fmtDuration(totalMinutes)}`);

// 整体介绍兜底：只陈述数据事实（起终点、点数、里程、耗时），不编造观感与赞美。
if (!overview) {
  const mid = points.slice(1, -1).map((p) => p.label);
  const via = mid.length ? `，依次经过${mid.join("、")}` : "";
  overview = {
    lead: `这条步行线从${points[0].label}出发${via}，终点${points.at(-1).label}，全程 ${fmtDistance(totalMeters)}、纯步行约 ${fmtDuration(totalMinutes)}（不含游览停留）。`,
    points: [],
  };
  log("注意：内容文件缺 overview（行程整体介绍），已用数据事实兜底，未撰写人文导语。");
}

// 未排入的候选点一律显式列入 dropped：超 POINT_MAX、显式 --max-points、--max-km 截断、
// 或算路/距离判据跳过，都必须让用户看见，绝不静默消失（与 trip 同契约）。
const dropped = pool.map((x) => x.label || x.name);
if (dropped.length) {
  log(`  ⚠ 未排入 ${dropped.length} 个点（已列入 dropped，未静默丢弃）：${dropped.join("、")}`);
  log(`      原因：超出当日容量或里程上限。可调 --max-points / --max-km，或改用多日行程。`);
}

// ---- URL 与片段 ----
// 主图用 dir(walk) + via：端点实测步行接受途经点，渲染连续步行路径与 起/经N/终 顺序徽标。
// marker 形态只标点不连线，不足以表达「路线」，仅在单点退化时使用 place。
let mapUrl;
let mapKind;
let mapMode = "walk";
let mapSchematic = false;
if (points.length >= 2) {
  mapKind = "route";
  const dominant = dominantModeOf(legs);
  // 与 trip 同口径：公交嵌入图不把 via 纳入路径规划且用实时时刻，含途经点时改步行示意
  mapSchematic = dominant === "bus" && points.length > 2;
  mapMode = mapSchematic ? "walk" : dominant;
  mapUrl = embedUrl("dir", {
    from: { ...points[0], ...entryOf(points[0]) },
    to: { ...points.at(-1), ...exitsOf(points.at(-1))[0] },
    via: points.slice(1, -1).map((p) => ({ ...p, ...entryOf(p) })),
    type: mapMode,
    zoom: 13,
  }, { src: flags.src, host: flags.host });
} else {
  mapKind = "place";
  mapUrl = embedUrl("place", { ...(points[0].externalId || String(points[0].id).startsWith("EXT_") ? {} : { id: points[0].id }), lng: points[0].lng, lat: points[0].lat, name: points[0].label }, { src: flags.src, host: flags.host });
}
const mapIframe = iframeHtml(mapUrl, { height: 560, title: `${title} · 高德地图` });

// 地图徽标：首点=起，中间点=经1..经N，末点=终。时序表用同一套标记，便于与地图对照。
const badgeOf = (i) => (i === 0 ? "起" : i === points.length - 1 ? "终" : `经${i}`);

// 近距标注：不删站、不改站序，只告诉读者两站可连着逛（就地写入，保持对象身份供 legs 引用）
annotateClose(points).forEach((p, i) => { points[i].closeToPrev = p.closeToPrev; });
// 时间轴与体力预算：停留与景区内部量由内容层给，缺省 60 分钟并如实标注
const dayTl = buildTimeline(points, legs, depart, { defaultStay: 60, meals: extras.meals });
const dayLoadInfo = dayLoad(points, legs, { defaultStay: 60, mealMinutes: dayTl.mealMinutes });
if (dayTl.conflicts.length) {
  log(`  ⚠ 时刻冲突 ${dayTl.conflicts.length} 处（按内容层约束判定）：`);
  dayTl.conflicts.forEach((c) => log(`      ${c.text}`));
}

// 不早退：同一轮顺带写出产物，省掉「先出 data 再单独出骨架」那一整轮重复算路。
let stubPath = null;
if (flags["emit-content-stub"]) {
  const detail = flags.detail && existsSync(flags.detail) ? JSON.parse(readFileSync(flags.detail, "utf8")) : null;
  mkdirSync(outDir, { recursive: true });
  stubPath = join(outDir, `${title.replace(/[^\w\u4e00-\u9fa5]+/g, "-")}.content-stub.json`);
  const stub = contentStub([{ points, legs }], detail, depart);
  writeFileSync(stubPath, JSON.stringify(stub, null, 2));
  log(`  内容层骨架已写出：${stubPath}（${Object.keys(stub.points).length} 点 / ${Object.keys(stub.legs).length} 段）`);
}

const rows = points.map((p, i) => ({
  index: i + 1,
  badge: badgeOf(i),
  point: p,
  // 导航方式按「到这一站实际采用的方式」给：上一段的推荐/采用方式，首站步行
  navMode: i === 0 ? dominantModeOf(legs) : (legs[i - 1]?.recommend?.mode || legs[i - 1]?.mode || "walk"),
  nav: jumpUrl("nav", { lng: p.lng, lat: p.lat, name: p.name, ...(!p.externalId && !String(p.id).startsWith("EXT_") ? { id: p.id } : {}), type: i === 0 ? dominantModeOf(legs) : (legs[i - 1]?.recommend?.mode || legs[i - 1]?.mode || "walk") }, { src: flags.src, host: flags.host }),
  detail: (!p.externalId && !String(p.id).startsWith("EXT_")) ? jumpUrl("detail", { id: p.id, lng: p.lng, lat: p.lat, name: p.name }, { src: flags.src, host: flags.host }) : jumpUrl("nav", { lng: p.lng, lat: p.lat, name: p.name, type: "walk" }, { src: flags.src, host: flags.host }),
  leg: legs[i] || null,
}));

// 位置说明由脚本按实际数据生成，不写进内容层（站序/段距会随重跑变化）。
function roleNote(i) {
  const n = points.length;
  const l = legs[i];
  const pos = `第 ${i + 1}/${n} 站（地图标记 ${badgeOf(i)}）`;
  if (!l) return `${pos}，全程终点。`;
  if (l.failed) return `${pos}，到下一站算路失败，请点导航查看。`;
  const useMode = l.recommend?.mode || l.mode;
  const alt = (l.alternatives || []).find((x) => x.mode === useMode);
  const am = alt ? alt.meters : l.meters, amin = alt ? alt.minutes : l.minutes;
  const others = otherLegAlternatives(l);
  const tail = others.length ? `也可${others.map((x) => `${legModeLabel(x, x.mode)}约 ${fmtDuration(x.minutes)}`).join("、")}。` : "";
  return `${pos}，${legModeLabel(l, useMode)} ${estPrefix(l, useMode)}${fmtDistance(am)}、约 ${fmtDuration(amin)} 到${points[i + 1].label}。${tail}`;
}

// 一段路的渲染：推荐方式（内容层联网核验）优先，否则按距离自动选中；其余方式作对照。
function legHtml(l) {
  const useMode = l.recommend?.mode || l.mode;
  const alt = (l.alternatives || []).find((x) => x.mode === useMode);
  const am = alt ? alt.meters : l.meters, amin = alt ? alt.minutes : l.minutes;
  const fare = alt?.fare != null ? ` · ${esc(alt.fare)} 元` : "";
  const routeOf = (m) => { const ep = legEndpoints(l.from, l.to); return jumpUrl("route", { from: ep.from, to: ep.to, type: m }, { src: flags.src, host: flags.host }); };
  const extSrc = (!legIsEstimated(l, useMode) && alt?.source && /^https?:\/\//.test(alt.source)) ? ` ｜ ${linkHtml(alt.source, "路线来源")}` : "";
  const head = `<b class="leg-mode">${esc(legModeLabel(l, useMode))}</b>`
    + `<span class="leg-basis">${l.recommend ? "推荐" : "按距离"}</span>`
    + ` ${esc(estPrefix(l, useMode))}${esc(fmtDistance(am))} · ${esc(estPrefix(l, useMode))}${esc(fmtDuration(amin))}${legIsEstimated(l, useMode) ? "" : fare} ` + linkHtml(routeOf(useMode), "查看走法") + extSrc;
  const others = otherLegAlternatives(l);
  const altRow = others.length
    ? `<span class="leg-alts">其它方式：${others.map((x) => `${esc(legModeLabel(x, x.mode))} ${esc(estPrefix(x, x.mode))}${esc(fmtDuration(x.minutes))}${x.fare != null && !legIsEstimated(x, x.mode) ? `/${esc(x.fare)}元` : ""} ${linkHtml(routeOf(x.mode), "走法")}`).join("<em>·</em>")}</span>`
    : "";
  const why = l.recommend?.reason
    ? `<span class="leg-why">${esc(l.recommend.reason)}${(l.recommend.sources || []).length ? ` <span class="leg-src">依据：${l.recommend.sources.map((s) => linkHtml(s.url, esc(s.title))).join(" ｜ ")}</span>` : ""}</span>`
    : "";
  return head + altRow + why;
}

// 路线事实全部由脚本按实际数据生成——站序、段距、长段会随重跑变化，写进内容层必然过期。
const autoBrief = [
  {
    auto: true,
    label: "路线构成",
    text: `${points.map((p, i) => `${i + 1}.${p.label}`).join(" → ")}。共 ${points.length} 站，顺序由就近排序决定，重跑可能变化。`,
  },
  {
    auto: true,
    label: "强度",
    text: (() => {
      const modes = {};
      legs.forEach((l) => { const label = l.modeLabel || MODE_LABEL[l.recommend?.mode || l.mode]; if (label) modes[label] = (modes[label] || 0) + 1; });
      const failed = legs.filter((l) => l.failed).length;
      const maxL = legs.reduce((m, l) => Math.max(m, l.meters || 0), 0);
      const comp = Object.entries(modes).map(([label, n]) => `${label} ${n} 段`).join(" · ") || "无可用算路";
      const base = `合计 ${fmtDistance(totalMeters)}、约 ${fmtDuration(totalMinutes)}（不含游览停留），最长单段 ${fmtDistance(maxL)}。${comp}。`;
      return failed ? `${base}${failed} 段算路失败。` : base;
    })(),
  },
  {
    auto: true,
    label: "起终接驳",
    text: `起点${points[0].label}、终点${points.at(-1).label}，两者直线相距 ${fmtDistance(haversine(points[0], points.at(-1)))}；${haversine(points[0], points.at(-1)) < 300 ? "起终几乎同点，属环线" : "起终不重合，收尾后可就近离开，不必原路折返"}。`,
  },
];
if (smallArea) {
  autoBrief.push({
    auto: true,
    label: "片区尺度提示",
    text: `${points.length} 站总步行仅 ${fmtDistance(totalMeters)}（人均 ${Math.round(totalMeters / points.length)} 米），该片区尺度偏小，更像一处景点的内部游线。若想要一条完整的漫步线，建议扩大搜索半径或换更大区域。`,
  });
}
const briefAll = [...autoBrief, ...(overview.points || [])];

const hasOfficialTags = points.some((x) => (x.officialTags || []).length) > 0;
const estLegsN = legs.filter((l) => legIsEstimated(l)).length;
const failedNoValN = legs.filter((l) => l.failed || l.meters == null).length;
const dataQuality = legs.length && estLegsN === legs.length ? "estimated" : (estLegsN > 0 ? "mixed" : "real");
const boundary = [
  pf ? `点位与坐标来自外部坐标文件（已统一为 GCJ-02，坐标出处见数据文件）；段间优先采用外部实查或接口算路，估算段单独标「估算」。` : `点位与坐标来自高德 POI 数据；段间距离与时长优先取算路接口（推荐方案）。`,
  mapBoundaryLine([{ mode: mapMode, schematic: mapSchematic, kind: mapKind }]),
  `${(pf || points.some((x) => x.sourceTier === "poiTips")) ? (points.some((x) => x.photo) ? "部分照片来自外部坐标文件或内容层提供（缺失处留空）" : "本次降级通道未含实景照片（已留空不伪造）") : (points.some((x) => x.photo) ? "实景照片取自高德 POI 主图" : "本次未取到实景照片（已留空不伪造）")}；${hasOfficialTags ? "「官方标签」逐条取自高德 POI 详情页" : "本次未取官方标签（默认流不启浏览器），站点标签均为撰写者归纳"}；「看点归纳」为撰写者据史实归纳，非官方标签。`,
  ...(hasContent ? [`行程导语与站点人文介绍由撰写者联网核验后附史料来源链接，可点开核对；「为什么排它」${hasOfficialTags ? "结合官方标签、史实与" : "结合景点特色、史实与"}本站在路线中的位置给出。`] : []),
  `地图可拖动、切换标准/卫星底图；缩放需按住 Cmd/Ctrl 滚轮。`,
  `每段按直线距离自动选出行方式，并列出其它可行方式的真实耗时供比较；推荐方式与理由由撰写者联网核验后给出，标「推荐」，未提供的标「按距离」。摩托车仅在公交/地铁无方案时作兜底列出。`,
  `热门自动选点时，直线距离远超步行范围的候选会被跳过；用户明确指定的点一律保留。驾车与摩托数值是参考车程，不代表必须自驾。`,
  ...(dropped.length ? [`未排入：${dropped.join("、")}。超出当日容量或里程上限，可放宽站点数或里程上限后重生成，或改用多日行程。`] : []),
  `公交/地铁数值按 ${depart} 出发计算并取最短历时方案；固定出发时刻保证同一时段内可复现，跨时段方案集合仍会变化，实际出行请按当日实时查询。`,
  `景区稳定规则（单向进出口、闭馆日、需预约与提前天数、停止入园时刻、过桥费、定时开放时段）经联网核验后写入站点约束条，逐条附来源与核验日期；实时余票、当日临时闭园与票价变动不承诺，出行前请复核官方渠道。`,
  ...(failedNoValN > 0 ? [`未数值段说明：有 ${failedNoValN} 段因接口不可用且无外部路线数据未填距离时长（未启用估算），不编造数值；可点「查看这段路线 / 导航」链接在高德地图查看实时路径。`] : []),
  ...(estLegsN > 0 ? [`算路口径：有 ${estLegsN} 段因高德站点接口受环境风控不可用，采用坐标直线修正估算（页面标「估算」处），非实时实测；点击「查看走法 / 导航」链接可在高德地图查看实时路径与耗时。`] : []),
];

// 整体介绍区块（HTML 与 Markdown 共用同一份数据）
const factBrief = briefAll.filter((b) => b.auto);
const noteBrief = briefAll.filter((b) => !b.auto);
const heroPick = [...points].filter((p) => p.photo).sort((a, b) => (b.reviews || 0) - (a.reviews || 0))[0];
// 封面按 21:9 请求（实测 CDN 宽度上限 800，按请求比例返回 800x343），避免用 16:9 图硬裁
const heroPhoto = heroPick ? heroPick.photo.replace(/w=\d+&h=\d+/, "w=1600&h=686") : "";
const heroCredit = heroPick ? heroPick.label : "";
const overviewHtml = `<section class="overview" id="overview">
  <p class="lead">${esc(overview.lead)}</p>
  <h2 class="mini">路线数据</h2>
  <dl class="brief brief-notes">${factBrief.map((b) => `<div data-auto="1"><dt>${esc(b.label)}</dt><dd>${esc(b.text)}</dd></div>`).join("")}</dl>
  ${noteBrief.length ? `<h2 class="mini">读前须知</h2>
  <dl class="brief brief-notes">${noteBrief.map((b) => `<div><dt>${esc(b.label)}</dt><dd>${esc(b.text)}</dd></div>`).join("")}</dl>` : ""}
  <p class="note">${esc(selectionNote)}</p>
</section>`;

// 孤儿推荐键：内容层按 POI 对索引，改站序后可能不再相邻。静默丢弃会让交通建议凭空消失。
// 与 trip 同口径：只告警并打印当前合法相邻键，不自动重映射、不改用户文件。
const adjacentPairs = new Set(legs.map((l) => `${l.from.id}>${l.to.id}`));
const orphanLegKeys = Object.keys(legRec).filter((k) => !adjacentPairs.has(k));
if (orphanLegKeys.length) {
  const nameOf = (id) => (points.find((x) => x.id === id) || {}).label || id;
  log(`  ⚠ 孤儿段推荐 ${orphanLegKeys.length} 条（重排后不再相邻，未生效）：${orphanLegKeys.map((k) => { const [a, b] = k.split(">"); return `${nameOf(a)}→${nameOf(b)}`; }).join("、")}`);
  log(`      请按当前站序改写内容层 legs 键，否则这些交通建议不会出现在产物里。`);
  log(`      当前真实相邻边（可直接改键复用）：`);
  legs.forEach((l) => log(`        ${l.from.id}>${l.to.id}  ${l.from.label}→${l.to.label}  采用 ${l.recommend?.mode || l.mode} ${l.meters}m/${l.minutes}min`));
}

// ---- Markdown ----
const md = [];
md.push(`# ${title}\n`);
md.push(`> ${city.name} ｜ ${points.length} 个点 ｜ 段间合计 ${fmtDistance(totalMeters)} ｜ 步行合计 ${fmtDistance(dayLoadInfo.walkTotal)} ｜ 约 ${fmtDuration(totalMinutes)}${dayLoadInfo.estimated ? "（含估算段）" : ""}\n`);
md.push(selectionNote + "\n");
md.push(`## 行程简介\n`);
md.push(`${overview.lead}\n`);
for (const b of briefAll) md.push(`- **${b.label}**：${b.text}`);
md.push("");
md.push(timelineMd(dayTl, dayLoadInfo));
md.push(`## 路线地图\n`);
md.push(mapIframe + "\n");
const mdMapCap = mapCaptionText({ schematic: mapSchematic });
if (mdMapCap) md.push(`> ${mdMapCap}\n`);
md.push(`## 步行时序\n`);
md.push(`| # | 地图标记 | 地点 | 地址 | 到下一站 |`);
md.push(`| --- | --- | --- | --- | --- |`);
for (const r of rows) {
  const u2 = r.leg && (r.leg.recommend?.mode || r.leg.mode);
  const a2 = r.leg && (r.leg.alternatives || []).find((x) => x.mode === u2);
  const m2 = a2 ? a2.meters : r.leg?.meters, n2 = a2 ? a2.minutes : r.leg?.minutes;
  const otherN = r.leg ? otherLegAlternatives(r.leg).length : 0;
  const legText = r.leg ? (r.leg.failed ? "该段算路失败" : `${legModeLabel(r.leg, u2)} ${estPrefix(r.leg, u2)}${fmtDistance(m2)} · ${estPrefix(r.leg, u2)}${fmtDuration(n2)}${otherN ? `（另有 ${otherN} 种方式可选）` : ""}`) : "终点";
  md.push(`| ${r.index} | ${r.badge} | ${r.point.label} | ${r.point.address || "—"} | ${legText} |`);
}
md.push("");
md.push(`## 站点详情\n`);
for (const r of rows) {
  const p = r.point;
  md.push(`### ${r.index}. ${p.label}　\`${r.badge}\`\n`);
  if (p.photo) md.push(`![${p.label} 实景](${p.photo})\n`);
  const meta = p.address || "";
  if (meta) md.push(`${meta}\n`);
  if (p.intro) md.push(`${p.intro}\n`);
  md.push(`**为什么排它**：${p.why ? p.why + " " : ""}${roleNote(r.index - 1)}\n`);
  if (p.stayMinutes) md.push(`建议停留：${fmtDuration(p.stayMinutes)}${p.insideMeters ? ` ｜ 景区内部步行约 ${fmtDistance(p.insideMeters)}` : ""}\n`);
  if (p.bestTime) md.push(`最佳时段：${p.bestTime}\n`);
  for (const c of p.constraints || []) md.push(constraintMd(c) + "\n");
  if (p.officialTags?.length) md.push(`官方标签：${p.officialTags.join(" · ")}\n`);
    if (p.tags?.length) md.push(`看点归纳（撰写者）：${p.tags.join(" · ")}\n`);
  md.push(`${linkHtml(r.nav, `${MODE_LABEL[r.navMode] || "步行"}导航到这里`)} ｜ ${linkHtml(r.detail, p.externalId || String(p.id).startsWith("EXT_") ? "查看位置" : "查看地点详情")}\n`);
  if (p.sources?.length) md.push(`史料来源：${p.sources.map((s) => linkHtml(s.url, s.title)).join(" ｜ ")}\n`);
}
if (legs.length) {
  md.push(`## 分段路线\n`);
  for (const l of legs) {
    // 按实际采用方式出跳转链接（硬编码 walk 会把驾车段带错），并与算路同走门点
    const use = l.recommend?.mode || l.mode || "walk";
    const ep = legEndpoints(l.from, l.to);
    const u = jumpUrl("route", { from: ep.from, to: ep.to, type: use }, { src: flags.src, host: flags.host });
    const a3 = (l.alternatives || []).find((x) => x.mode === use);
    const m3 = a3 ? a3.meters : l.meters, n3 = a3 ? a3.minutes : l.minutes;
    const nums = l.failed || m3 == null ? "该段算路失败，请点链接查看走法" : `${legModeLabel(l, use)} ${estPrefix(l, use)}${fmtDistance(m3)} · ${estPrefix(l, use)}${fmtDuration(n3)}`;
    md.push(`- ${labelOf(l.from)} → ${labelOf(l.to)}：${nums} — ${linkHtml(u, "查看这段路线")}`);
  }
  md.push("");
}
for (const block of [cityTransitMd(extras.cityTransit), mealsMd(extras.meals), lodgingMd(extras.lodging), returnMd(extras.returnTrip), checklistMd(extras.checklist), planBMd(extras.planB), budgetMd(extras.budget)]) {
  if (block) md.push(block);
}
md.push(`## 说明与边界\n`);
boundary.forEach((b) => md.push(`- ${b}`));
md.push("");

// ---- HTML ----
const timeline = rows.map((r) => {
  const p = r.point;
  const legBlock = r.leg
    ? `<div class="leg"><span class="leg-line"></span><span class="leg-text">${r.leg.failed ? "该段算路失败，请点导航查看" : legHtml(r.leg)}</span></div>`
    : `<div class="leg leg-end"><span class="leg-text">终点</span></div>`;
  return `<li class="stop">
    <div class="stop-head">
      <span class="num">${r.index}</span>
      <div class="stop-body">
        <h3>${esc(p.label)}<span class="badge">${esc(r.badge)}</span></h3>
        ${p.label !== p.name ? `<p class="official">${esc(p.name)}</p>` : ""}
        ${metaBarHtml(p)}
        ${p.photo ? `<figure class="shot"><img src="${esc(p.photo)}" alt="${esc(p.label)} 实景" loading="lazy" referrerpolicy="no-referrer"><figcaption>${/amap|autonavi/.test(p.photo) ? "实景图 · 高德" : "实景图（外部来源）"}</figcaption></figure>` : ""}
        ${p.intro ? `<p class="intro">${esc(p.intro)}</p>` : ""}
        <p class="why"><b>为什么排它</b>${p.why ? esc(p.why) + " " : ""}<span class="role">${esc(roleNote(r.index - 1))}</span></p>
        ${p.bestTime ? `<p class="nearby"><b>最佳时段</b> ${esc(p.bestTime)}</p>` : ""}
        ${p.officialTags?.length ? `<p class="tags official"><span class="tags-label">官方标签</span>${p.officialTags.map((t) => `<span>${esc(t)}</span>`).join("")}</p>` : ""}
          ${p.tags?.length ? `<p class="tags"><span class="tags-label">看点归纳</span>${p.tags.map((t) => `<span>${esc(t)}</span>`).join("")}</p>` : ""}
        ${constraintsHtml(p)}
        <p class="addr">${esc(p.address || "地址待补")}</p>
        <div class="acts">${linkHtml(r.nav, `${MODE_LABEL[r.navMode] || "步行"}导航`)}<span class="sep">·</span>${linkHtml(r.detail, r.point.externalId || String(r.point.id).startsWith("EXT_") ? "查看位置" : "地点详情")}</div>
        ${p.sources?.length ? `<p class="src">史料来源：${p.sources.map((s) => linkHtml(s.url, esc(s.title))).join(" ｜ ")}</p>` : ""}
      </div>
    </div>
    ${legBlock}
  </li>`;
}).join("\n");

const html = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title>
<style>
  :root{
    --paper:#f6f4ef; --card:#fffdf9; --ink:#1b1e1a; --muted:#6d7268;
    --line:#e3ded2; --green:#2e6b4e; --ochre:#b0603a;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--paper);color:var(--ink);
    font:16px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Helvetica Neue",sans-serif;
    -webkit-font-smoothing:antialiased}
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
  h2{font-family:"Songti SC","Noto Serif SC",serif;font-size:21px;margin:52px 0 18px;
    padding-bottom:10px;border-bottom:2px solid var(--line)}
  .map{margin:0;border-radius:12px;overflow:hidden;background:var(--card);
    border:1px solid var(--line);box-shadow:0 2px 14px rgba(27,30,26,.06)}
  .map iframe{display:block;width:100%;border:0}
  ol.route{list-style:none;margin:0;padding:0}
  .stop{position:relative}
  .stop-head{display:flex;gap:16px;align-items:flex-start}
  .num{flex:0 0 auto;width:32px;height:32px;border-radius:50%;background:var(--green);color:#fff;
    font-family:"Songti SC","Noto Serif SC",serif;font-size:15px;font-weight:700;
    display:flex;align-items:center;justify-content:center;margin-top:2px}
  .stop-body{flex:1 1 auto;min-width:0}
  .stop-body h3{margin:0;font-size:17.5px;font-weight:600;line-height:1.45}
  .badge{display:inline-block;margin-left:9px;padding:1px 7px;border-radius:4px;
    background:rgba(46,107,78,.1);color:var(--green);font-size:11.5px;font-weight:600;
    letter-spacing:.04em;vertical-align:2px}
  .addr{margin:3px 0 0;font-size:13.5px;color:var(--muted)}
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
  .shot img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;
    border-radius:8px;border:1px solid var(--line);background:#eceae4}
  .shot figcaption{margin-top:5px;font-size:11.5px;color:#9aa093}
  .intro{margin:12px 0 0;font-size:15px;line-height:1.85;color:#33382f}
  .why{margin:12px 0 0;padding:11px 14px;background:rgba(46,107,78,.06);
    border-left:3px solid var(--green);border-radius:0 6px 6px 0;font-size:14px;line-height:1.8;color:#2c3a2f}
  .why b{display:block;font-size:11.5px;letter-spacing:.14em;color:var(--green);margin-bottom:3px;font-weight:700}
  .why .role{color:#5d6357}
  .tags{margin:11px 0 0;display:flex;flex-wrap:wrap;gap:6px}
  .tags span{padding:2px 9px;border-radius:20px;background:#eeece5;color:#5d6357;font-size:12px}
  .tags .tags-label{background:none;color:#9aa093;font-size:11px;letter-spacing:.1em;padding-left:0}
  .tags.official span{background:rgba(46,107,78,.1);color:#3d5a45}
  .src{margin:10px 0 0;font-size:11.5px;color:#9aa093;line-height:1.7}
  .src a{color:#7d8a78;border-bottom-color:rgba(125,138,120,.3)}
  .acts{margin:7px 0 0;font-size:13.5px}
  .acts .sep{margin:0 8px;color:var(--line)}
  .leg{display:flex;gap:16px;align-items:center;padding:12px 0 14px}
  .leg-line{flex:0 0 auto;width:32px;height:26px;position:relative}
  .leg-line::before{content:"";position:absolute;left:15.5px;top:-4px;bottom:-4px;width:1px;
    background:repeating-linear-gradient(to bottom,var(--line) 0 4px,transparent 4px 8px)}
  .leg-text{font-size:13px;color:var(--ochre);letter-spacing:.02em}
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
  a{color:var(--green);text-decoration:none;border-bottom:1px solid rgba(46,107,78,.28)}
  a:hover{border-bottom-color:var(--green)}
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
    .brief-notes>div{grid-template-columns:1fr;gap:6px;padding:12px 0}
    .leg{gap:12px}
  }
${RENDER_CSS}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero${heroPhoto ? " has-photo" : ""}">
    ${heroPhoto ? `<div class="hero-media"><img class="hero-img" data-cover="1" src="${esc(heroPhoto)}" alt="" referrerpolicy="no-referrer"><span class="hero-credit">封面 · ${esc(heroCredit)}</span></div>` : ""}
    <div class="hero-inner">
      <p class="kicker">${esc(city.name)} · CITYWALK</p>
      <h1>${esc(title)}</h1>
      <div class="stats">
        <div class="stat"><b>${points.length}</b><span>站</span></div>
        <div class="stat"><b>${esc(fmtDistance(dayLoadInfo.walkTotal))}</b><span>步行合计</span></div>
        <div class="stat"><b>${esc(fmtDuration(dayLoadInfo.totalMinutes))}</b><span>含游览用餐</span></div>
      </div>
    </div>
  </header>
${tocHtml([
  { id: "overview", label: "总览" },
  { id: "route", label: "路线与站点" },
  { id: "transit", label: "地铁接驳", show: !!extras.cityTransit?.lines?.length },
  { id: "meals", label: "吃", show: !!extras.meals.length },
  { id: "lodging", label: "住", show: !!extras.lodging.length },
  { id: "return", label: "返程", show: !!extras.returnTrip.length },
  { id: "checklist", label: "行前清单", show: !!extras.checklist.length },
  { id: "planb", label: "B 计划", show: !!extras.planB.length },
  { id: "budget", label: "预算", show: !!extras.budget.length },
  { id: "bounds", label: "说明与边界" },
])}
${overviewHtml}
${timelineHtml(dayTl, dayLoadInfo)}

  <h2 id="route">路线地图</h2>
  <div class="map">${mapIframe}</div>
  ${mapCaptionText({ schematic: mapSchematic }) ? `<p class="mapcap">${esc(mapCaptionText({ schematic: mapSchematic }))}</p>` : ""}

  <h2>${hasContent ? "站点与路线" : "步行时序"}</h2>
  <ol class="route">
${timeline}
  </ol>

${cityTransitHtml(extras.cityTransit)}
${mealsHtml(extras.meals)}
${lodgingHtml(extras.lodging)}
${returnHtml(extras.returnTrip)}
${checklistHtml(extras.checklist)}
${planBHtml(extras.planB)}
${budgetHtml(extras.budget)}
  <h2 id="bounds">说明与边界</h2>
  <ul class="bounds">
${boundary.map((b) => `    <li>${esc(b)}</li>`).join("\n")}
  </ul>

  <footer>地图与算路数据来自高德地图。段间距离与时长为步行推荐方案，不含游览停留时间。</footer>
</div>
</body>
</html>`;

mkdirSync(outDir, { recursive: true });
const slug = title.replace(/[^\w\u4e00-\u9fa5]+/g, "-").replace(/^-+|-+$/g, "") || "citywalk";
const mdPath = join(outDir, `${slug}.md`);
const htmlPath = join(outDir, `${slug}.html`);
writeFileSync(mdPath, md.join("\n"));
writeFileSync(htmlPath, html);
writeFileSync(join(outDir, `${slug}.data.json`), JSON.stringify({
  title, city, selectionNote, radius, maxPoints, maxKm, mapKind, mapMode, mapSchematic, depart, effGap, smallArea, dataQuality,
  ladder: ladder.map((r) => ({ mode: r.mode, max: r.max === Infinity ? null : r.max })),
  heatGate: { ratio: heatRatio, floor: heatFloor },
  points: points.map((p, i) => ({ ...p, badge: badgeOf(i) })),
  legs, totalMeters, totalMinutes, mapUrl,
  tagMax: TAG_MAX,
  timing: [{ day: 1, rows: dayTl.rows, conflicts: dayTl.conflicts, weekdayName: dayTl.weekdayName, endClock: dayTl.endClock, load: dayLoadInfo }],
  conflicts: dayTl.conflicts,
  orphanLegKeys,
  dropped,
  extras,
}, null, 2));

console.log(JSON.stringify({
  title, points: points.length, totalMeters, totalMinutes, mapKind, dataQuality,
  mapUrl, dropped, md: mdPath, html: htmlPath, data: join(outDir, `${slug}.data.json`),
  ...(stubPath ? { stub: stubPath } : {}),
}, null, 2));

// 内置静态自检：判据与 verify-render 同一份，零浏览器毫秒级；必须标明未验渲染。
{
  const r = staticReport(readFileSync(htmlPath, "utf8"), contentParsed, JSON.parse(readFileSync(join(outDir, `${slug}.data.json`), "utf8")), readFileSync(mdPath, "utf8"));
  log(`\n静态自检：${r.ok ? "STATIC-OK" : "STATIC-FAIL"}（仅静态规则，未验浏览器渲染）  图${r.counts.imgs} 地图${r.counts.frames} 表${r.counts.tables}`);
  log(`  未验：${r.notVerified.join("、")}——需要时由开发者跑 verify-render.mjs`);
  r.issues.forEach((x) => log(`  ✗ ${x}`));
  const dataObj = JSON.parse(readFileSync(join(outDir, `${slug}.data.json`), "utf8"));
  log("  结构摘要：" + JSON.stringify(structureSummary(dataObj)));
  // 软提示：长车程/长步行，只报事实不删点
  for (const n of softNotes(dataObj)) log(`  提示：${n}`);
  // 可转发给用户的进度摘要：只在初版/骨架阶段打，终版不打（否则误导用户以为还在核验）
  if (!hasContent) {
    log("");
    log("── 可转发给用户的进度摘要 ──");
    log(`路线：${dataObj.points.map((x) => x.label || x.name).join(" → ")}`);
    log(`  段间 ${fmtDistance(dataObj.totalMeters)} · 约 ${fmtDuration(dataObj.totalMinutes)}`);
    log("下一步：正在核验开放/预约/闭馆等硬规则并撰写人文，完成后出终版。");
    log("──────────────────────");
  }

  r.warns.forEach((x) => log(`  WARN ${x}`));
}