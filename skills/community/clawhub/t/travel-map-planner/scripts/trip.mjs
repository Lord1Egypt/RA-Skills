// 多日旅行编排层：领域输入 → 统一选点 → 带容量约束的分组 → 开放TSP簇序 → 日内就近排序 → 真实算路 → Markdown + 单文件 HTML（多图池）。
// 用法：
//   node trip.mjs --city 杭州 --days 3 --area 西湖 --out ./out
//   node trip.mjs --city 杭州 --days 2 --points "灵隐寺;飞来峰;断桥残雪;曲院风荷;花港观鱼;雷峰塔;河坊街;南宋御街" --out ./out
//   node trip.mjs --city 杭州 --days 3 --theme 博物馆 --depart "2026-12-16 09:00" --transfer car
// 分组：容量是分配约束（每簇恰好 ≤per-day），不是事后裁剪；簇序按质心做开放 TSP 最小化跨天转移。
// 交通：日内步行；跨天 bus/car 传显式出发时刻并按最短历时确定性选方案，保证数值可复现。
// 内容：--content 供 overview 与按 POI ID 的 intro/why/tags/sources，脚本不编造介绍。

import { staticReport, structureSummary, softNotes } from "./static-check.mjs";
import { constraintMd, timelineMd, mealsMd, lodgingMd, returnMd, checklistMd, planBMd, budgetMd, cityTransitMd } from "./render-md.mjs";
import { mkdirSync, writeFileSync, readFileSync, existsSync } from "node:fs";
import { join, resolve } from "node:path";
import {
  resolveCity, searchPois, findPoi, leg, legOptions, haversine, normalizeDepart, parseLadder, MODE_LABEL,
  embedUrl, jumpUrl, iframeHtml, linkHtml, fmtDistance, fmtDuration, POINT_MAX, loadPlacesFile, loadRouteData, nameCoverage,
} from "./amap.mjs";
import { buildPool, planDays, annotateClose, buildTimeline, dayLoad, legEndpoints, unitize, expandUnits, entryOf, exitsOf, chainLength } from "./select.mjs";
import {
  RENDER_CSS, tocHtml, overviewMapHtml, metaBarHtml, curateTags, isPartialContent, constraintsHtml, contentStub, timelineHtml,
  mealsHtml, lodgingHtml, returnHtml, checklistHtml, planBHtml, budgetHtml, cityTransitHtml,
  mapCaptionText, mapBoundaryLine, legModeLabel, legIsEstimated, estPrefix, otherLegAlternatives,
} from "./render.mjs";

// 官方标签展示上限：高德一个点可能挂 19 个标签，全列出来是噪音。
// 精选（按当季与主题）由内容层负责，脚本只兜底截断。
const TAG_MAX = 4;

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
const KNOWN = new Set(["city", "days", "per-day", "pace", "transfer", "area", "theme", "points",
  "radius", "min-gap", "min-reviews", "min-reviews-ratio", "mode-ladder", "depart", "content", "title", "out", "src", "host", "same-city-km", "emit-content-stub", "detail", "allow-partial", "plan-only", "hubs", "lodging", "places-file", "route-data", "allow-estimate"]);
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
if (!flags.city || !flags.days) {
  console.error('用法：node trip.mjs --city 城市 --days N [--area 区域] [--theme 主题] [--points "名1;名2"] [--per-day N] [--pace relaxed|packed] [--transfer bus|car] [--depart "YYYY-MM-DD HH:MM"] [--content 文件] [--title 标题] [--out 目录]');
  process.exit(2);
}

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const log = (...a) => console.error(...a);

// 数值与时刻参数在入口校验：格式不对要干净报错，不能抛裸堆栈或让 NaN 流进规划器。
function numFlag(name, raw, dflt, min, max) {
  if (raw === undefined) return dflt;
  const n = Number(raw);
  if (!Number.isFinite(n) || n < min || n > max) {
    console.error(`参数格式不对：--${name} 应为 ${min}–${max} 之间的数字，收到「${raw}」`);
    process.exit(2);
  }
  return n;
}
const daysAuto = flags.days === "auto";
let days = daysAuto ? 1 : Math.round(numFlag("days", flags.days, 1, 1, 7));
const perDay = Math.round(numFlag("per-day", flags["per-day"], flags.pace === "packed" ? 6 : 4, 1, POINT_MAX));
const transferMode = flags.transfer === "car" ? "car" : "bus";
const minGap = numFlag("min-gap", flags["min-gap"], 150, 0, 100000);
const radius = numFlag("radius", flags.radius, flags.area ? 5000 : 15000, 1, 200000);
const heatRatio = numFlag("min-reviews-ratio", flags["min-reviews-ratio"], 0.05, 0, 1);
const heatFloor = numFlag("min-reviews", flags["min-reviews"], 20, 0, 10000000);
const ladder = parseLadder(flags["mode-ladder"]);
let depart;
try { depart = normalizeDepart(flags.depart); }
catch (e) { console.error(`参数格式不对：${e.message}`); process.exit(2); }
const routeOpts = { dateTime: depart, pick: "fastest", allowEstimate: flags["allow-estimate"] === "1", externalRoutes: [] };
const outDir = resolve(flags.out || "./trip-out");

log(`城市：${flags.city}，${days} 天，每天最多 ${perDay} 点，出发时刻 ${depart}`);
let pf = null;
let externalRoutes = [];
try {
  pf = flags["places-file"] ? loadPlacesFile(flags["places-file"]) : null;
  externalRoutes = [...(pf ? pf.routes : []), ...(flags["route-data"] ? loadRouteData(flags["route-data"]) : [])];
} catch (e) { console.error("外部坐标/路线文件错误：" + e.message); process.exit(2); }
routeOpts.externalRoutes = externalRoutes;
let city;
if (pf) {
  city = pf.city;
  log(`  使用外部坐标文件候选 ${pf.points.length} 个（已统一为 GCJ-02），跳过城市接口解析`);
} else {
  try { city = await resolveCity(flags.city); }
  catch (e) { console.error("城市解析失败：" + e.message); process.exit(1); }
  log(`  adcode=${city.adcode}`);
}

// ---- 选点 ----
let candidates = [];
let selectionNote = "";
let center = city;
const userSpecified = !!flags.points;

if (userSpecified) {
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
    } catch (e) { log(`  ✗ ${n}：${e.message}`); }
  }
  selectionNote = pf ? "点位由你指定；坐标来自外部坐标文件（已统一 GCJ-02，各点坐标来源记录于数据文件），经脚本本地就近分组与官方嵌入连线地图生成。" : "点位由你指定，坐标与地址取自高德 POI 数据。";
  if (!candidates.length) { console.error("没有可用的指定点位（接口不可用且外部坐标文件未覆盖点名），退出。请先运行 amap.mjs doctor 或补齐外部坐标文件。"); process.exit(1); }
} else {
  const kw = `${flags.area || flags.city} ${flags.theme || "景点"}`;
  log(pf ? `使用外部坐标文件候选池（${pf.points.length} 点）` : `未指定点位，搜索热门：「${kw}」`);
  let list = [];
  if (pf) list = pf.points;
  else {
    try { list = await searchPois(kw, city.adcode, 50); }
    catch (e) { console.error("热门检索失败：" + e.message); process.exit(1); }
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
  const need = (daysAuto ? 2 : days) * perDay;
  // 城市级裸搜（无 --points 无 --area）容易混入郊区公园/湿地：本地居民刷的评论数天然压过核心景点。
  // 不阻断，但给足信号让 Agent 改用 --area 或「批量 search → --points」。
  if (!flags.area) {
    log(`  ⚠ 城市级裸搜热门：只保证类目/半径/去重/间距/热度，不保证地理凝聚与景点代表性。`);
    log(`      经典游线建议由你策展：node scripts/amap.mjs search "词1@3" "词2@3" --city ${flags.city} --json 核实后用 --points 交给规划器。`);
  }
  const noHeatGate = Boolean(pf) || list.tier === "poiTips";
  const effRadius = pf && flags.radius === undefined ? 100000 : radius;
  const { pool, qualified, threshold, stats } = buildPool(list, {
    center, areaId: pf ? null : areaId, radius: effRadius, knownAreas, minGap,
    ratio: noHeatGate ? 0 : heatRatio, floor: noHeatGate ? 0 : heatFloor, need,
  });
  log(`  原始 ${stats.raw} → 类目 ${stats.afterCategory} → 半径 ${stats.afterRange} → 同类锚定 ${stats.afterCategoryAnchor}（锚 ${stats.anchorCategories.join('/')}）→ 同实体去重 ${stats.afterDedup} → 间距 ${stats.afterMinGap}（有效间距 ${stats.effGap}m，最近邻中位 ${stats.nnMedian}m） → 热度达标 ${stats.qualified}（门限 ${threshold} 条）`);
  // 宁缺毋滥：达标池不足需求容量时少排，并明确告知，不用低热度点凑数
  candidates = daysAuto ? qualified.slice(0, Math.max(need, perDay)) : qualified.slice(0, need);
  // 回显距中心公里数：让 Agent 配 --plan-only 一眼看穿郊区离群点，不必产多版 HTML 空转
  log(`  入选点（距${flags.area ? "区域" : "城市"}中心）：${candidates.map((p) => `${p.label || p.name} ${(haversine(center, p) / 1000).toFixed(1)}km/${p.reviews}评`).join("、")}`);
  if (!candidates.length && pool.length) {
    log(`  热度门限 ${threshold} 条过高，池内最高仅 ${pool[0].reviews} 条；放宽 --min-reviews-ratio 或 --min-reviews 重试`);
  }
  if (candidates.length < need) {
    log(`  达标点仅 ${candidates.length} 个（需求 ${need}），按实际数量排，不凑低热度点`);
  }
  selectionNote = pf
    ? `点位由外部坐标文件候选池选出，坐标已统一为 GCJ-02（来源记录于数据文件）；未获取评论热度，未按热度排序。`
    : list.tier === "poiTips"
      ? `点位由位置提示降级接口检索选出：已过滤无坐标泛提示项、排除交通设施/出入口类并做去重与间距筛选；未获取评论热度，未按热度排序（共 ${candidates.length} 个）。`
      : `点位由高德「${kw}」搜索结果选出：排除交通设施/出入口/道路类，过滤到距${flags.area ? "区域" : "城市"}中心 ${(effRadius / 1000).toFixed(0)} 公里内，同实体去重、相邻间距不小于 ${stats.effGap} 米（按片区空间尺度自适应），并只保留评论数不低于 ${threshold} 条的地点（共 ${candidates.length} 个）。`;
}
if (candidates.length < days) { console.error(`可用点位（${candidates.length}）少于天数（${days}），减少天数或放宽范围`); process.exit(1); }

// ---- 内容层 ----
// overview 为整个行程的整体介绍（lead + points），由 Agent 撰写；缺失时用数据事实兜底。
let content = {};
let contentParsed = null;
let legRec = {};
let overview = null;
let extras = { meals: [], lodging: [], returnTrip: [], checklist: [], planB: [], budget: [], cityTransit: null };
if (flags.content) {
  if (!existsSync(flags.content)) { console.error(`内容文件不存在：${flags.content}`); process.exit(1); }
  const parsed = JSON.parse(readFileSync(flags.content, "utf8"));
  assertContentUsable(parsed, flags, 'node scripts/trip.mjs --city <城市> --days <N> --points "<点名单>" --emit-content-stub --out ./out');
  contentParsed = parsed;
  content = parsed.points || {};
  legRec = parsed.legs || {};
  overview = parsed.overview || null;
  // 实战拼图：餐饮/住宿片区/返程/行前清单/B计划/预算/地铁。缺就不出区块，脚本不编造。
  extras = {
    meals: parsed.meals || [], lodging: parsed.lodging || [], returnTrip: parsed.returnTrip || [],
    checklist: parsed.checklist || [], planB: parsed.planB || [], budget: parsed.budget || [],
    cityTransit: parsed.cityTransit || null,
  };
}
// 内容层字段必须在分组与算路之前落到点上：gate 决定有向边权，stayMinutes 决定联游组是否该合并。
for (const p of candidates) {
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
const usedIds = new Set(candidates.map((p) => p.id));
const unusedContent = Object.keys(content).filter((id) => !usedIds.has(id));
if (unusedContent.length) log(`  注：内容层有 ${unusedContent.length} 个点未在本次行程中（复用内容文件属正常；若本以为该在，请核对 POI ID 是否写错）`);

// 单向景区必须显式给不同的进出门点，否则接口 entrances 回落会让「南进北出」假顺排
for (const p of candidates) {
  if (!(p.constraints || []).some((c) => c.kind === "entry")) continue;
  const e = p.gate?.entry, xs = p.gate?.exits || (p.gate?.exit ? [p.gate.exit] : []);
  const far = e && xs.some((x) => haversine(e, x) > 50);
  if (!far) {
    console.error(`单向景区「${p.label || p.name}」标了 entry 约束，但内容层未给相距 >50m 的 gate.entry 与 gate.exits。请补齐门点坐标后重试（接口 entrances 不足以表达单向性）。`);
    process.exit(1);
  }
}

// ---- 统一目标分组：日内步行链长 + 跨天转移一起最小化 ----
// 容量用均衡向量（N < 天数×perDay 时摊成 ceil/floor），避免出现 1 点的天。
// 上一版只最小化跨天链端距离、不看日内链长，实测会产出日内 +25% 的更差分组。
const orderedInput = userSpecified ? candidates : [...candidates].sort((a, b) => (b.reviews || 0) - (a.reviews || 0));
let daysBasis = "user";
if (daysAuto) {
  days = Math.min(7, Math.max(1, orderedInput.length ? Math.ceil(orderedInput.length / perDay) : 2));
  daysBasis = `auto（用户未指定天数，暂按 ${days} 天规划）`;
  log(`  天数自动模式：候选 ${orderedInput.length} 点 ÷ 每日上限 ${perDay} → 暂按 ${days} 天规划`);
}
const recommendDays = Math.max(1, Math.ceil(orderedInput.length / perDay));
if (recommendDays < days) {
  log(`  建议：达标点 ${orderedInput.length} 个、每天上限 ${perDay} 点，推荐 ${recommendDays} 天（--days ${recommendDays}）。当前仍按你指定的 ${days} 天产出，未静默改天数。`);
}
const walkMax = (ladder.find((r) => r.mode === "walk") || { max: 3000 }).max;
// 配额按「联游组」数而非点个数：近距点合成一组，仍全部保留
const units = unitize(orderedInput);
if (units.length < orderedInput.length) log(`  联游组：${orderedInput.length} 个点合成 ${units.length} 个配额单位（近距点合并计数，点不删）`);
const plannedUnits = planDays(units, days, perDay, { maxLeg: walkMax });
const planned = { ...plannedUnits, groups: expandUnits(plannedUnits.groups) };
const clusters = planned.groups;
if (flags["plan-only"]) {
  // 距离基准必须与上面的入选点回显同口径：给了 --area 就是区域锚点，否则城市中心。
  // 两处不一致会让同一个点在同一次运行里报出两个「距中心」数，误导选点。
  const km = (p) => +(haversine(center, p) / 1000).toFixed(1);
  const dayLen = clusters.map((g) => Math.round(chainLength(g)));
  log(`  --plan-only：只回显选点与分组，不生成产物。距离基准＝${flags.area ? "区域" : "城市"}中心。`);
  clusters.forEach((g, i) => log(`    Day${i + 1}: ${g.map((p) => `${p.label || p.name}(${km(p)}km)`).join(" → ")}｜当日链长 ${fmtDistance(dayLen[i])}`));
  log(`    直线代价合计 ${planned.cost}m｜容量向量 [${planned.caps.join(",")}]`);
  if (planned.leftover.length) log(`    未排入：${planned.leftover.map((p) => p.label || p.name).join("、")}`);
  // 规划器已对输入顺序完全不变（canonCmp ＋ 直径种子，单测锁 24 置换 1 解）。
  // 未改点集/门点时不重复跑；改了 gate/点集可用 --plan-only --content 零算路预览新站序，防 Agent 读源码心算 2-opt。
  const expectedLegKeys = clusters.flatMap((g) => g.slice(1).map((p, i) => `${g[i].id}>${p.id}`));
  const expectedSet = new Set(expectedLegKeys);
  const orphanLegKeys = Object.keys(legRec).filter((k) => !expectedSet.has(k));
  log(`  规划器对输入顺序完全不变：未改点集或门点时 --plan-only 只跑这一次，改 --points 顺序不会得到别的解，不要试变体、不要为降距离删点。`);
  log(`  若改了 gate 或点集，直接用 --plan-only --content <骨架> 预览新站序与 expectedLegKeys（零算路、不产文件），不要读源码心算排序、不要 import 技能内部模块穷举。`);
  console.log(JSON.stringify({ planOnly: true, days: clusters.length, caps: planned.caps, centerBasis: flags.area ? "area" : "city", planCost: planned.cost, dayChainMeters: dayLen, orderInvariant: true, expectedLegKeys, orphanLegKeys, groups: clusters.map((g) => g.map((p) => ({ id: p.id, label: p.label || p.name, kmFromCenter: km(p), reviews: p.reviews || 0 }))), dropped: planned.leftover.map((p) => p.label || p.name) }, null, 2));
  process.exit(0);
}
const dropped = planned.leftover;
if (clusters.length < days) {
  log(`  注意：仅形成 ${clusters.length} 个有效分组（少于请求的 ${days} 天），可用点位不足；已按实际天数产出。`);
}
clusters.forEach((g, i) => {
  const unitCount = plannedUnits.groups[i] ? plannedUnits.groups[i].length : 0;
  if (unitCount > perDay) log(`  内部错误：Day${i + 1} 联游组数超出容量 ${unitCount}>${perDay}`);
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
      const ep = legEndpoints(last, next);   // 门点算路：出口→入口，与排序边权同口径
      const l = await legOptions(ep.from, ep.to, { ...routeOpts, ladder });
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
// 住宿片区锚点：不取片区质心（可能落水面/园内无路网），取内容层指定的真实交通节点 POI
let lodgingAnchor = null;
const anchorName = (extras.lodging || []).map((l) => l.anchorPoi).find(Boolean);
if (anchorName) {
  try { lodgingAnchor = await findPoi(anchorName, city.adcode); log(`  住宿锚点：${anchorName} → ${lodgingAnchor.name}`); }
  catch (e) { log(`  住宿锚点「${anchorName}」未定位（${e.message}），转移仍按末站→首站`); }
}
const sameCityKm = numFlag("same-city-km", flags["same-city-km"], 25, 1, 500);
const centroidOf = (pts) => ({ lng: pts.reduce((a, p) => a + Number(p.lng), 0) / pts.length, lat: pts.reduce((a, p) => a + Number(p.lat), 0) / pts.length });

for (let d = 0; d < dayPlans.length - 1; d++) {
  const lastOfPrev = dayPlans[d].points.at(-1);
  const to = dayPlans[d + 1].points[0];
  const cityGap = haversine(centroidOf(dayPlans[d].points), centroidOf(dayPlans[d + 1].points));
  const sameCity = cityGap <= sameCityKm * 1000;
  // 同城连住时「昨日末站→次日首站」反常识（游客回酒店睡觉），改用住宿片区锚点作参考起点
  const from = sameCity && lodgingAnchor ? lodgingAnchor : lastOfPrev;
  const anchorUsed = from !== lastOfPrev;
  // 首选指定方式；无方案时回落步行（景区内短距离本就无公交/地铁），并如实标注实际方式与回落原因。
  // 绝不静默丢掉转移——否则读者不知道两天之间怎么走。
  let done = false;
  const ep = legEndpoints(from, to);   // 必须在 try 外：catch 里的步行回落也要用它
  try {
    const l = await leg(ep.from, ep.to, transferMode, routeOpts);
    transfers.push({ day: d + 1, from, to, mode: transferMode, fallbackFrom: null, anchorUsed, sameCity, cityGap: Math.round(cityGap), ...l });
    log(`  转移 Day${d + 1}→Day${d + 2}（${transferMode}）：${fmtDistance(l.meters)} / ${fmtDuration(l.minutes)}${l.fare != null ? ` / 约${l.fare}元` : ""}`);
    done = true;
  } catch (e) {
    log(`  ${transferMode} 无方案（${e.message}），回落步行`);
    try {
      const w = await leg(ep.from, ep.to, "walk", routeOpts);
      transfers.push({ day: d + 1, from, to, mode: "walk", fallbackFrom: transferMode, anchorUsed, sameCity, cityGap: Math.round(cityGap), ...w });
      log(`  转移 Day${d + 1}→Day${d + 2}（步行回落）：${fmtDistance(w.meters)} / ${fmtDuration(w.minutes)}`);
      done = true;
    } catch (e2) { log(`  步行也失败：${e2.message}`); }
  }
  if (!done) {
    transfers.push({ day: d + 1, from, to, mode: null, failed: true, meters: null, minutes: null, anchorUsed, sameCity, cityGap: Math.round(cityGap) });
    log(`  转移 Day${d + 1}→Day${d + 2} 全部方式失败，页面将标注需自行查询`);
  }
}

// 段推荐按「起点POI>终点POI」索引：它描述的是这两点之间的走法，与天序站序无关，
// 因此重跑分组变化也不会过期（不同于早先写死天序的做法）。未命中就用按距离自动选中的方式。
for (const dp of dayPlans) {
  for (const l of dp.legs) {
    const r = legRec[`${l.from.id}>${l.to.id}`];
    if (!r) continue;
    if (Array.isArray(r.forbidModes) && r.forbidModes.length) l.forbidModes = r.forbidModes;
    if (r.modeLabel != null && String(r.modeLabel).trim()) l.modeLabel = String(r.modeLabel).trim();
    // 只有「填了方式且给了理由」才算推荐：骨架预填 mode 而 reason 为空时，
    // 不能把未核验的自动算路段标成「推荐」。
    if (!r.mode) continue;   // 骨架留空段不是「推荐失败」，不该刷告警
    if (!String(r.reason || "").trim()) {
      log(`  段推荐 ${l.from.label}→${l.to.label} 只填了 mode 没给 reason，按「按距离」处理（推荐必须附核验理由）`);
      continue;
    }
    if ((l.alternatives || []).some((x) => x.mode === r.mode)) {
      l.recommend = { mode: r.mode, reason: r.reason || "", sources: r.sources || [] };
    } else {
      log(`  段推荐 ${l.from.label}→${l.to.label} 指定的 ${r.mode} 无可行方案，回落自动选中`);
    }
  }
}
const missing = [];
for (const dp of dayPlans) for (const p of dp.points) {
  const c = content[p.id];
  if (!c) missing.push(p.label || p.name);
  p.label = p.label || p.name;
}
if (missing.length) log(`\n注意：${missing.length} 个点缺人文内容（${missing.join("、")}），产出只含数据与路线，不编造介绍。`);
// 近距标注：相邻站直线距 <600m 时告诉读者可连着逛，不删站、不改站序。
for (const dp of dayPlans) dp.points = annotateClose(dp.points);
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

// 内容层骨架：机器能定的全填好，Agent 只写人文与理由，不必自写探针脚本。
// 不早退：同一轮里顺带把产物也写出来，省掉「先出 data 再单独出骨架」那一整轮重复算路。
let stubPath = null;
if (flags["emit-content-stub"]) {
  const detail = flags.detail && existsSync(flags.detail) ? JSON.parse(readFileSync(flags.detail, "utf8")) : null;
  mkdirSync(outDir, { recursive: true });
  // --hubs / --lodging：一轮里顺带算完返程与住宿锚点，省掉独立的 leg 与 search 往返。
  // 只预填 _measured（全方式真实对照），mode/why/area 留给 Agent 联网核验后填——
  // 算路可行 ≠ 现实可行，实测返程自动选骑行 56 分钟而地铁只要 35 分钟。
  const prefill = { lodging: [], returnTrip: [] };
  const lastPoint = dayPlans[dayPlans.length - 1]?.points.slice(-1)[0] || null;
  if (flags.lodging) {
    try {
      const a2 = await findPoi(flags.lodging, city.adcode);
      prefill.lodging.push({ area: a2.businessArea || "", anchorPoi: a2.name, why: "", sources: [],
        _resolved: { id: a2.id, lng: a2.lng, lat: a2.lat, typecode: a2.typecode } });
      log(`  住宿锚点已预填：${a2.name}（${a2.id}）——area/why 仍需你核实后填`);
    } catch (e) { log(`  住宿锚点「${flags.lodging}」未定位：${e.message}（骨架留空，不阻断）`); }
  }
  if (flags.hubs && lastPoint) {
    for (const name of String(flags.hubs).split(/[;；]/).map((x) => x.trim()).filter(Boolean)) {
      try {
        const hub = await findPoi(name, city.adcode);
        const ep = legEndpoints(lastPoint, hub);
        const r = await legOptions(ep.from, ep.to, { dateTime: depart, pick: "fastest", ladder });
        prefill.returnTrip.push({ to: hub.name, mode: "", minutes: null, note: "", sources: [],
          _measured: { from: lastPoint.label || lastPoint.name, depart, measuredAt: new Date().toISOString(),
            adopted: { mode: r.mode, meters: r.meters, minutes: r.minutes },
            alternatives: (r.alternatives || []).map((x) => ({ mode: x.mode, meters: x.meters, minutes: x.minutes, fare: x.fare ?? null })) } });
        log(`  返程已预测算：${lastPoint.label || lastPoint.name} → ${hub.name}｜${(r.alternatives || []).map((x) => `${MODE_LABEL[x.mode] || x.mode} ${x.minutes}分`).join(" / ")}`);
      } catch (e) { log(`  返程枢纽「${name}」未算成：${e.message}（骨架留空，不阻断）`); }
    }
    if (prefill.returnTrip.length) log(`  返程方式请对照 _measured 自行选定并核验（自动选可能给出明显更慢的方式）。`);
  }
  const stub = contentStub(dayPlans, detail, depart, prefill);
  const slug0 = title.replace(/[^\w\u4e00-\u9fa5]+/g, "-").replace(/^-+|-+$/g, "") || "trip";
  stubPath = join(outDir, `${slug0}.content-stub.json`);
  writeFileSync(stubPath, JSON.stringify(stub, null, 2));
  log(`  内容层骨架已写出：${stubPath}（${Object.keys(stub.points).length} 点 / ${Object.keys(stub.legs).length} 段）`);
  log(`  填完 intro/why/reason/sources 后，带 --content 该文件重新生成即可。`);
}

const allPoints = dayPlans.flatMap((dp) => dp.points);
const totalMeters = dayPlans.reduce((s, dp) => s + dp.totalMeters, 0);
const totalMinutes = dayPlans.reduce((s, dp) => s + dp.totalMinutes, 0);

// 整体介绍兜底：只陈述数据事实（每天主线、里程、耗时），不编造观感与赞美。
if (!overview) {
  const dayLines = dayPlans.map((dp) => `Day${dp.day} ${dp.points.map((p) => p.label).join("→")}`).join("；");
  overview = {
    lead: "",   // 延后到 walkSum 就绪后回填，口径与 html 统计卡一致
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
  const dominant = dominantMode(dp);
  // 实测：embed/dir?type=bus 只把 via 画成静态徽标，不纳入公交路径规划
  //（途经点偏离直线 2km 时，公交线直达终点、完全不碰它；步行线才真绕过去）。
  // 且嵌入公交图用实时墙钟时刻，不认 --depart。故含途经点时一律用步行连线作示意。
  const schematic = dominant === "bus" && pts.length > 2;
  const mode = schematic ? "walk" : dominant;
  const url = pts.length >= 2
    ? embedUrl("dir", { from: { ...pts[0], ...entryOf(pts[0]) }, to: { ...pts.at(-1), ...exitsOf(pts.at(-1))[0] }, via: pts.slice(1, -1).map((p) => ({ ...p, ...entryOf(p) })), type: mode, zoom: 14 }, { src: flags.src, host: flags.host })
    : embedUrl("place", { ...(pts[0].externalId || String(pts[0].id).startsWith("EXT_") ? {} : { id: pts[0].id }), lng: pts[0].lng, lat: pts[0].lat, name: pts[0].label }, { src: flags.src, host: flags.host });
  return { day: dp.day, url, kind: pts.length >= 2 ? "route" : "place", mode, schematic, dominantMode: dominant };
});

const badgeOf = (i, n) => (i === 0 ? "起" : i === n - 1 ? "终" : `经${i}`);
// 导航方式按「到这一站实际采用的方式」给，不再一律硬编码步行——
// 驾车段给步行导航按钮会把读者带错（实测潮汕 Day3 12 个按钮全是步行）。
const hasRealPoiId = (p) => p.id && !p.externalId && !String(p.id).startsWith("EXT_");
const navOf = (p, mode = "walk") => jumpUrl("nav", { lng: p.lng, lat: p.lat, name: p.name, ...(hasRealPoiId(p) ? { id: p.id } : {}), type: mode }, { src: flags.src, host: flags.host });
const detailOf = (p) => hasRealPoiId(p) ? jumpUrl("detail", { id: p.id, lng: p.lng, lat: p.lat, name: p.name }, { src: flags.src, host: flags.host }) : navOf(p, "walk");
const routeOf = (l) => { const ep = legEndpoints(l.from, l.to); return jumpUrl("route", { from: ep.from, to: ep.to, type: l.mode }, { src: flags.src, host: flags.host }); };


// 孤儿推荐键：内容层按 POI 对索引，重排后可能不再相邻。静默丢弃会让交通建议凭空消失，
// 也会让「混合交通」在产物里零演练（实测 4 条推荐只命中 2 条）。必须显式告警。
const adjacentPairs = new Set(dayPlans.flatMap((dp) => dp.legs.map((l) => `${l.from.id}>${l.to.id}`)));
const orphanLegKeys = Object.keys(legRec).filter((k) => !adjacentPairs.has(k));
if (orphanLegKeys.length) {
  const nameOf = (id) => (allPoints.find((p) => p.id === id) || {}).label || id;
  log(`  ⚠ 孤儿段推荐 ${orphanLegKeys.length} 条（重排后不再相邻，未生效）：${orphanLegKeys.map((k) => { const [a, b] = k.split(">"); return `${nameOf(a)}→${nameOf(b)}`; }).join("、")}`);
  log(`      请按当前站序改写内容层 legs 键，否则这些交通建议不会出现在产物里。`);
  log(`      当前真实相邻边（可直接改键复用）：`);
  dayPlans.forEach((dp) => dp.legs.forEach((l) => log(`        ${l.from.id}>${l.to.id}  ${l.from.label}→${l.to.label}  采用 ${l.recommend?.mode || l.mode} ${l.meters}m/${l.minutes}min`)));
}

// 天级事实全部由脚本按实际数据生成——分组会随重跑变化，写进内容层必然过期。
const dayFacts = dayPlans.map((dp) => {
  const modes = {};
  // 必须用「实际采用」的方式（推荐可覆盖自动选中），否则日卡构成与逐段标注不一致
  dp.legs.forEach((l) => { const label = l.modeLabel || MODE_LABEL[l.recommend?.mode || l.mode]; if (label) modes[label] = (modes[label] || 0) + 1; });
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
const modeText = (modes) => Object.entries(modes).map(([label, n]) => `${label} ${n} 段`).join(" · ");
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
// 封面按 21:9 请求，避免用 16:9 图硬裁；CDN 按源图原生分辨率封顶（实测可给到 1600 宽）
const heroPhoto = heroPick ? heroPick.photo.replace(/w=\d+&h=\d+/, "w=1600&h=686") : "";
const heroCredit = heroPick ? heroPick.label : "";
// 比里程而不是比天序：两天里程相等时若按天序判断会输出「最重6.9/最轻6.9」的笑话
const dayCompare = heaviest.meters > lightest.meters
  ? `Day ${heaviest.day} 最重（${fmtDistance(heaviest.meters)}），Day ${lightest.day} 最轻（${fmtDistance(lightest.meters)}）`
  : `各天强度相当（均约 ${fmtDistance(heaviest.meters)} 段间步行）`;

const hasOfficialTags = allPoints.some((x) => (x.officialTags || []).length) > 0;
const allLegsFlat = dayPlans.flatMap((dp) => dp.legs || []);
const estLegsN = allLegsFlat.filter((l) => legIsEstimated(l)).length;
const failedNoValN = allLegsFlat.filter((l) => l.failed || l.meters == null).length;
const dataQuality = allLegsFlat.length && estLegsN === allLegsFlat.length ? "estimated" : (estLegsN > 0 ? "mixed" : "real");
const usedTips = allPoints.some((x) => x.sourceTier === "poiTips");
const hasAnyPhoto = allPoints.some((x) => x.photo);
const photoSourceText = (pf || usedTips) ? (hasAnyPhoto ? "部分照片来自外部坐标文件或内容层提供（缺失处留空）" : "本次降级通道未含实景照片（已留空不伪造）") : (hasAnyPhoto ? "实景照片取自高德 POI 主图" : "本次未取到实景照片（已留空不伪造）");
const boundary = [
  ...(transfers.some((t) => t.anchorUsed) ? [`跨天数值以住宿片区的交通节点为参考起点（不是昨日末站），住同片区不同酒店通常有 ±5–10 分钟误差；未给住宿锚点时仍按末站→首站计算。`] : []),
  `点位与坐标来自高德 POI 数据；日内段间按距离自动选方式并真实算路（推荐方案），跨天转移为${transferMode === "bus" ? "公交/地铁" : "驾车"}算路，均非估算。`,
  mapBoundaryLine(dayMaps),
  `多张地图采用视口调度：同屏最多 2 张加载，滚动到哪天加载哪天，避免浏览器 WebGL 上下文耗尽导致底图空白。`,
  `${photoSourceText}；${hasOfficialTags ? "「官方标签」逐条取自高德 POI 详情页" : "本次未取官方标签（默认流不启浏览器），站点标签均为撰写者归纳"}；「看点归纳」为撰写者据史实归纳，非官方标签。`,
  ...(hasContent ? [`行程导语与站点人文介绍由撰写者联网核验后附史料来源链接，可点开核对；「为什么排它」${hasOfficialTags ? "结合官方标签、史实与当日位置" : "结合景点特色、史实与当日位置"}给出。`] : []),
  ...(dropped.length ? [`超出总容量（${days} 天 × ${perDay} 点）未排入：${dropped.map((p) => p.label || p.name).join("、")}。可放宽每天点数上限或增加天数后重生成。`] : []),
  ...(transfers.some((t) => t.anchorUsed) ? [] : [`跨天转移是「上一天末点 → 下一天首点」的参考走法，未含酒店住宿位置；如已订酒店，以酒店为锚点重算更准。`]),
  `公交/地铁与驾车数值按 ${depart} 出发计算，并在该时刻的方案集中取最短历时方案。固定出发时刻保证同一时段内可复现；跨时段方案集合与排序仍会变化，实际出行请按当日实时查询。`,
  `每段按直线距离自动选出行方式：${ladder.map((r) => `${r.max === Infinity ? "更长" : "≤" + r.max + " 米"} → ${MODE_LABEL[r.mode]}`).join("；")}。所选方式无算路方案时按回落链改用其它方式，实际采用的方式逐段标在下方。摩托车仅在公交/地铁无方案时作兜底列出。`,
  `驾车与摩托车数值是参考车程，不代表必须自驾；公交/地铁数值受班次影响。只有步行与骑行段需要体力付出。`,
  `景区稳定规则（单向进出口、闭馆日、需预约与提前天数、停止入园时刻、过桥费、定时开放时段）经联网核验后写入站点约束条，逐条附来源与核验日期；实时余票、当日临时闭园与票价变动不承诺，出行前请复核官方渠道。`,
  ...(daysBasis !== "user" ? [`天数说明：用户未指定天数，本攻略暂按 ${dayPlans.length} 天规划，可在需求明确后调整天数重排。`] : []),
  ...(failedNoValN > 0 ? [`未数值段说明：有 ${failedNoValN} 段因接口不可用且无外部路线数据未填距离时长（未启用估算），不编造数值；可点「查看走法 / 导航」链接在高德地图查看实时路径。`] : []),
  ...(estLegsN > 0 ? [`算路口径：有 ${estLegsN} 段因高德站点接口受环境风控不可用，采用坐标直线修正估算（页面标「估算」处），非实时实测；点击「查看走法 / 导航」链接可在高德地图查看实时路径与耗时。`] : []),
  ...(externalRoutes.length ? [`外部路线数据：部分段距离/时长来自检索到的外部路线来源（段旁附来源链接处可核对），非高德接口直返，请结合实时路况复核。`] : []),
];

// ---- Markdown ----
// 时间轴与体力预算：停留时长与景区内部步行量由内容层给，缺省 60 分钟并如实标注未计入内部量。
// 每日出发时刻按 depart 的日期顺延，闭馆/停止入园冲突用内容层约束机器判定。
const departDate = new Date(`${depart.slice(0, 10)}T00:00:00`);
const dayTiming = dayPlans.map((dp) => {
  const d = new Date(departDate.getTime() + (dp.day - 1) * 86400000);
  const dayStr = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${depart.slice(11, 16)}:00`;
  // 每天都要吃饭：按当日时段覆盖筛选，而不是只给 Day1 午餐
  const dayStart = Number(depart.slice(11, 13)) * 60;
  const dayEnd = dayStart + dp.points.reduce((a, p) => a + (Number(p.stayMinutes) || 60), 0) + dp.legs.reduce((a, l) => a + (l.minutes || 0), 0) + 120;
  const SLOT = { 早餐: 8 * 60, 午餐: 11 * 60 + 30, 晚餐: 17 * 60 + 30, 夜宵: 21 * 60 };
  const dayText = dp.points.map((p) => `${p.label} ${p.name} ${p.address || ""}`).join(" ");
  const dayMeals = (extras.meals || [])
    .filter((x) => { const t = SLOT[x.slot]; return t == null || (t >= dayStart && t <= dayEnd); })
    .map((x) => {
      if (!x.area) return x;
      // 片区名里的专名若不在当日任何站点/地址中，说明这是别天的片区，不能硬套
      const tokens = String(x.area).split(/[\s/·、,，]+/).filter((t) => t.length >= 2);
      const hit = tokens.some((t) => dayText.includes(t));
      return hit ? x : { ...x, area: "就近用餐" };
    });
  const tl = buildTimeline(dp.points, dp.legs, dayStr, { defaultStay: 60, meals: dayMeals });
  return { day: dp.day, tl, load: dayLoad(dp.points, dp.legs, { defaultStay: 60, mealMinutes: tl.mealMinutes }) };
});
const walkSum = dayTiming.reduce((a, x) => a + x.load.walkTotal, 0);
const stepsSum = dayTiming.reduce((a, x) => a + x.load.steps, 0);
const staySum = dayTiming.reduce((a, x) => a + x.load.totalMinutes, 0);
// 当日总时长软提示：只报事实＋温和建议，不阻断不删点。看累计活跃时长而非收尾钟点，
// 避免误伤合理安排的夜景站（雷峰塔/杜甫江阁）。
const paceCap = flags.pace === "packed" ? 630 : 510;
for (const x of dayTiming) {
  if (x.load.totalMinutes > paceCap) {
    const h = (x.load.totalMinutes / 60).toFixed(1);
    log(`  提示：Day${x.day} 含游览与用餐累计约 ${h} 小时，节奏偏满，建议按体力精简 1 站或改 --pace。`);
    x.overloaded = { hours: +h, capHours: +(paceCap / 60).toFixed(1) };
  }
}

const md = [];
md.push(`# ${title}\n`);
// 抬头先占位：walkSum 在 dayTiming 之后才算得出。md 直到落盘前才回填。
// 旧写法把含公交/驾车的 totalMeters 标成「步行合计」——实测杭州 md 说 11.7km 而段间真步行仅 5.0km。
const mdHeadIdx = md.length; md.push("");
md.push(selectionNote + "\n");
md.push(`## 行程简介\n`);
const mdLeadIdx = md.length; md.push(`${overview.lead}\n`);
for (const b of briefAll) md.push(`- **${b.label}**：${b.text}`);
md.push("");
for (const dp of dayPlans) {
  const map = dayMaps.find((m) => m.day === dp.day);
  if (dp.day === 1) { for (const tm of dayTiming) md.push(timelineMd({ ...tm.tl, overloaded: tm.overloaded }, tm.load, `Day ${tm.day}`)); }
  md.push(`## Day ${dp.day}　${dp.points.map((p) => p.label).join(" → ")}\n`);
  md.push(`段间合计 ${fmtDistance(dp.totalMeters)}${dp.legs.some((x) => legIsEstimated(x)) ? "（含估算）" : ""} ｜ 约 ${fmtDuration(dp.totalMinutes)}\n`);
  md.push(iframeHtml(map.url, { height: 480, title: `${title} Day${dp.day} · 高德地图` }) + "\n");
  const mdMapCap = mapCaptionText(map);
  if (mdMapCap) md.push(`> ${mdMapCap}\n`);
  md.push(`| # | 地图标记 | 地点 | 地址 | 到下一站 |`);
  md.push(`| --- | --- | --- | --- | --- |`);
  dp.points.forEach((p, i) => {
    const l = dp.legs[i];
    const use = l && (l.recommend?.mode || l.mode);
    const alt = l && (l.alternatives || []).find((x) => x.mode === use);
    const lm = alt ? alt.meters : l?.meters, ln = alt ? alt.minutes : l?.minutes;
    const otherN = l ? otherLegAlternatives(l).length : 0;
    const legText = l ? (lm != null ? `${legModeLabel(l, use)} ${estPrefix(l, use)}${fmtDistance(lm)} · ${estPrefix(l, use)}${fmtDuration(ln)}${otherN ? `（另有 ${otherN} 种方式可选）` : ""}` : "算路失败") : "当日终点";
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
  { const lg = dp.legs[idx]; if (lg?.recommend?.reason) md.push(`**交通推荐**：${MODE_LABEL[lg.recommend.mode] || lg.recommend.mode} — ${lg.recommend.reason}${(lg.recommend.sources || []).length ? ` 依据：${lg.recommend.sources.map((x) => linkHtml(x.url, x.title)).join(" ｜ ")}` : ""}\n`); }
    if (p.bestTime) md.push(`最佳时段：${p.bestTime}\n`);
  for (const c of p.constraints || []) md.push(constraintMd(c) + "\n");
  if (p.officialTags?.length) md.push(`官方标签：${p.officialTags.join(" · ")}\n`);
    if (p.tags?.length) md.push(`看点归纳（撰写者）：${p.tags.join(" · ")}\n`);
    const mdMode = idx === 0 ? dominantMode(dp) : (dp.legs[idx - 1]?.recommend?.mode || dp.legs[idx - 1]?.mode || "walk");
    md.push(`${linkHtml(navOf(p, mdMode), `${MODE_LABEL[mdMode] || "步行"}导航到这里`)} ｜ ${linkHtml(detailOf(p), "查看地点详情")}\n`);
    if (p.stayMinutes) md.push(`> 建议停留 ${fmtDuration(Number(p.stayMinutes))}\n`);
    if (p.sources?.length) md.push(`史料来源：${p.sources.map((s) => linkHtml(s.url, s.title)).join(" ｜ ")}\n`);
  }
  const t = transfers.find((x) => x.day === dp.day);   // 按天索引：起点可能是住宿锚点，不能再按末站 id 匹配
  if (t) {
    const ml = t.mode === "bus" ? "公交/地铁" : t.mode === "car" ? "驾车" : t.mode === "walk" ? "步行" : "方式待定";
    if (t.failed) {
      md.push(`> **${t.anchorUsed ? `次日出发参考（住${t.from.label || t.from.name}一带）` : `去 Day ${dp.day + 1}`}**：${t.from.label || t.from.name} → ${t.to.label}，该段公交/地铁与步行算路均无方案，请自行查询走法。\n`);
    } else {
      const fare = t.fare != null ? ` ｜ 票价约 ${t.fare} 元` : "";
      const walkPart = t.walkMeters != null ? ` ｜ 含步行接驳 ${fmtDistance(t.walkMeters)}` : "";
      const fb = t.fallbackFrom ? `（${t.fallbackFrom === "bus" ? "公交/地铁" : "驾车"}无方案，已回落步行）` : "";
      md.push(`> **${t.anchorUsed ? `次日出发参考（住${t.from.label || t.from.name}一带）` : `去 Day ${dp.day + 1}`}**：${t.from.label || t.from.name} → ${t.to.label}，${ml}${t.estimated ? "(估算)" : ""} ${t.estimated ? "约 " : ""}${fmtDistance(t.meters)} · ${t.estimated ? "约 " : ""}${fmtDuration(t.minutes)}${fare}${walkPart}${fb} — ${linkHtml(routeOf(t), "查看转移路线")}\n`);
    }
  }
}
for (const block of [cityTransitMd(extras.cityTransit), mealsMd(extras.meals), lodgingMd(extras.lodging), returnMd(extras.returnTrip), checklistMd(extras.checklist), planBMd(extras.planB), budgetMd(extras.budget)]) {
  if (block) md.push(block);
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
  const others = otherLegAlternatives(l);
  const tail = others.length ? `也可${others.map((x) => `${legModeLabel(x, x.mode)}约 ${fmtDuration(x.minutes)}`).join("、")}。` : "";
  return `${pos}，${legModeLabel(l, useMode)} ${estPrefix(l, useMode)}${fmtDistance(am)}、约 ${fmtDuration(amin)} 到${dp.points[i + 1].label}。${tail}`;
}

// 一段路的渲染：推荐方式（内容层联网核验）优先，否则用按距离自动选中的方式；
// 其余可行方式作为对照列出，各自真实耗时。推荐理由与来源只在内容层提供时才显示。
function legHtml(l) {
  const useMode = l.recommend?.mode || l.mode;
  const alt = (l.alternatives || []).find((x) => x.mode === useMode);
  const am = alt ? alt.meters : l.meters, amin = alt ? alt.minutes : l.minutes;
  const fare = alt?.fare != null ? ` · ${esc(alt.fare)} 元` : "";
  const badge = l.recommend ? "推荐" : "按距离";
  const extSrc = (!legIsEstimated(l, useMode) && alt?.source && /^https?:\/\//.test(alt.source)) ? ` ｜ ${linkHtml(alt.source, "路线来源")}` : "";
  const head = `<b class="leg-mode">${esc(legModeLabel(l, useMode))}</b>`
    + `<span class="leg-basis">${badge}</span>`
    + ` ${esc(estPrefix(l, useMode))}${esc(fmtDistance(am))} · ${esc(estPrefix(l, useMode))}${esc(fmtDuration(amin))}${fare} `
    + linkHtml(routeOf({ ...l, mode: useMode }), "查看走法") + extSrc;
  const others = otherLegAlternatives(l);
  const altRow = others.length
    ? `<span class="leg-alts">其它方式：${others.map((x) => `${esc(legModeLabel(x, x.mode))} ${esc(estPrefix(x, x.mode))}${esc(fmtDuration(x.minutes))}${x.fare != null && !legIsEstimated(x, x.mode) ? `/${esc(x.fare)}元` : ""} ${linkHtml(routeOf({ ...l, mode: x.mode }), "走法")}`).join('<em>·</em>')}</span>`
    : "";
  const why = l.recommend?.reason
    ? `<span class="leg-why">${esc(l.recommend.reason)}${(l.recommend.sources || []).length ? ` <span class="leg-src">依据：${l.recommend.sources.map((s) => linkHtml(s.url, esc(s.title))).join(" ｜ ")}</span>` : ""}</span>`
    : "";
  return head + altRow + why;
}

// 回填 md 抬头与兜底导语：与 html 统计卡用同一个 walkSum（段间步行＋景区内），
// 并把含公交/驾车的总里程如实称「段间合计」。两个数并列，读者不会把 30km 当成要走的路。
md[mdHeadIdx] = `> ${city.name} ｜ ${dayPlans.length} 天 ｜ ${allPoints.length} 个点 ｜ 段间合计 ${fmtDistance(totalMeters)} ｜ 步行合计 ${fmtDistance(walkSum)} ｜ 约 ${fmtDuration(totalMinutes)}${estLegsN ? "（含估算段）" : ""}\n> 转移数值按 ${depart} 出发计算\n`;
if (overview && !String(overview.lead || "").trim()) {
  const dl = dayPlans.map((dp) => `Day${dp.day} ${dp.points.map((p) => p.label).join("→")}`).join("；");
  // 必须浅拷贝局部变量，不能直接改 contentParsed.overview.lead（同一对象引用会把脚本兜底文案送进 scanContent 自判 STATIC-FAIL）
  overview = { ...overview, lead: `本行程共 ${dayPlans.length} 天、${allPoints.length} 个点，段间合计 ${fmtDistance(totalMeters)}、其中步行 ${fmtDistance(walkSum)}（含景区内部），段间通行约 ${fmtDuration(totalMinutes)}（不含游览停留）。按地理位置分组：${dl}。` };
  md[mdLeadIdx] = `${overview.lead}\n`;
}
const allConflicts = dayTiming.flatMap((x) => x.tl.conflicts.map((c) => ({ ...c, day: x.day })));
if (allConflicts.length) {
  log(`  ⚠ 时刻冲突 ${allConflicts.length} 处（按内容层约束判定）：`);
  allConflicts.forEach((c) => log(`      Day${c.day} ${c.text}`));
}

const daySections = dayPlans.map((dp) => {
  const map = dayMaps.find((m) => m.day === dp.day);
  const stops = dp.points.map((p, i) => {
    const l = dp.legs[i];
    // 到本站的方式 = 上一段的采用方式；首站没有上一段，用步行（抵达方式由地铁/接驳区块交代）
    // 首站没有「上一段」，回落到当日主导方式（岛上/景区内首站给步行会把读者带错）
    const arriveMode = i === 0 ? dominantMode(dp) : (dp.legs[i - 1]?.recommend?.mode || dp.legs[i - 1]?.mode || "walk");
    const legBlock = l
      ? `<div class="leg"><span class="leg-line"></span><span class="leg-text">${l.meters != null ? legHtml(l) : "该段算路失败，请点导航查看"}</span></div>`
      : `<div class="leg leg-end"><span class="leg-text">当日终点</span></div>`;
    return `<li class="stop">
      <div class="stop-head">
        <span class="num">${i + 1}</span>
        <div class="stop-body">
          <h3>${esc(p.label)}<span class="badge">${esc(badgeOf(i, dp.points.length))}</span></h3>
          ${p.label !== p.name ? `<p class="official">${esc(p.name)}</p>` : ""}
          ${metaBarHtml(p)}
          ${p.photo ? `<figure class="shot"><img src="${esc(p.photo)}" alt="${esc(p.label)} 实景" loading="lazy" referrerpolicy="no-referrer"><figcaption>${/amap|autonavi/.test(p.photo) ? "实景图 · 高德" : "实景图（外部来源）"}</figcaption></figure>` : ""}
          ${p.intro ? `<p class="intro">${esc(p.intro)}</p>` : ""}
          <p class="why"><b>为什么排它</b>${p.why ? esc(p.why) + " " : ""}<span class="role">${esc(roleNote(dp, i))}</span></p>
          ${p.bestTime ? `<p class="nearby"><b>最佳时段</b> ${esc(p.bestTime)}</p>` : ""}
            ${p.officialTags?.length ? `<p class="tags official"><span class="tags-label">官方标签</span>${p.officialTags.map((t) => `<span>${esc(t)}</span>`).join("")}</p>` : ""}
          ${p.tags?.length ? `<p class="tags"><span class="tags-label">看点归纳</span>${p.tags.map((t) => `<span>${esc(t)}</span>`).join("")}</p>` : ""}
          ${constraintsHtml(p)}
          <p class="addr">${esc(p.address || "地址待补")}</p>
          <div class="acts">${linkHtml(navOf(p, arriveMode), `${MODE_LABEL[arriveMode] || "步行"}导航`)}<span class="sep">·</span>${linkHtml(detailOf(p), "地点详情")}</div>
          ${p.sources?.length ? `<p class="src">史料来源：${p.sources.map((s) => linkHtml(s.url, esc(s.title))).join(" ｜ ")}</p>` : ""}
        </div>
      </div>
      ${legBlock}
    </li>`;
  }).join("\n");
  const t = transfers.find((x) => x.day === dp.day);   // 按天索引：起点可能是住宿锚点，不能再按末站 id 匹配
  const modeLabel = (m) => (m === "bus" ? "公交/地铁" : m === "car" ? "驾车" : m === "walk" ? "步行" : "方式待定");
  const transferBlock = t ? `<div class="transfer${t.failed ? " transfer-failed" : ""}">
    <b>${t.anchorUsed ? `次日出发参考 · 住 ${esc(t.from.label || t.from.name)} 一带` : `去 Day ${dp.day + 1}`}</b>
    ${t.failed
      ? `<span>${esc(t.from.label || t.from.name)} → ${esc(t.to.label)} ｜ 该段公交/地铁与步行算路均无方案，请自行查询走法</span>`
      : `<span>${esc(t.from.label || t.from.name)} → ${esc(t.to.label)} ｜ ${modeLabel(t.mode)}${t.estimated ? "(估算)" : ""} ${esc(t.estimated ? "约 " : "")}${esc(fmtDistance(t.meters))} · ${esc(t.estimated ? "约 " : "")}${esc(fmtDuration(t.minutes))}${t.fare != null ? ` ｜ 票价约 ${esc(t.fare)} 元` : ""}${t.walkMeters != null ? ` ｜ 含步行接驳 ${esc(fmtDistance(t.walkMeters))}` : ""}${t.fallbackFrom ? `（${modeLabel(t.fallbackFrom)}无方案，已回落步行）` : ""}</span>
    ${linkHtml(routeOf(t), "查看转移路线")}`}
  </div>` : "";
  const timing = dayTiming.find((x) => x.day === dp.day);
  return `<section class="day" id="day${dp.day}">
    <h2><span class="day-tag">Day ${dp.day}</span>${esc(dp.points.map((p) => p.label).join(" → "))}</h2>
    <p class="day-meta">段间合计 ${esc(fmtDistance(dp.totalMeters))} ｜ 约 ${esc(fmtDuration(dp.totalMinutes))} ｜ ${dp.points.length} 个点${
      (plannedUnits.groups[dp.day - 1] || []).length < dp.points.length
        ? `（含 ${dp.points.length - (plannedUnits.groups[dp.day - 1] || []).length} 组近距连游，相当于 ${(plannedUnits.groups[dp.day - 1] || []).length} 站节奏）` : ""}</p>
    ${timelineHtml({ ...timing.tl, overloaded: timing.overloaded }, timing.load)}
    <div class="map pool-frame" data-pool-frame>
      <div class="pool-placeholder">滚动到此处加载地图…</div>
      <iframe data-src="${esc(map.url)}" loading="lazy" height="480" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" title="${esc(title)} Day${dp.day} · 高德地图"></iframe>
    </div>
    ${mapCaptionText(map) ? `<p class="mapcap">${esc(mapCaptionText(map))}</p>` : ""}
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
${RENDER_CSS}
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
        <div class="stat"><b>${esc(fmtDistance(walkSum))}</b><span>步行合计</span></div>
        <div class="stat"><b>${esc(fmtDuration(staySum))}</b><span>含游览用餐</span></div>
      </div>
    </div>
  </header>
${tocHtml([
  { id: "overview", label: "总览" },
  ...dayPlans.map((dp) => ({ id: `day${dp.day}`, label: `Day ${dp.day}` })),
  { id: "transit", label: "地铁接驳", show: !!extras.cityTransit?.lines?.length },
  { id: "meals", label: "吃", show: !!extras.meals.length },
  { id: "lodging", label: "住", show: !!extras.lodging.length },
  { id: "return", label: "返程", show: !!extras.returnTrip.length },
  { id: "checklist", label: "行前清单", show: !!extras.checklist.length },
  { id: "planb", label: "B 计划", show: !!extras.planB.length },
  { id: "budget", label: "预算", show: !!extras.budget.length },
  { id: "bounds", label: "说明与边界" },
])}
  <section class="overview" id="overview">
    <p class="lead">${esc(overview.lead)}</p>
${overviewMapHtml(allPoints, { src: flags.src, host: flags.host }, `${title} · 全程点位总览`)}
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
${cityTransitHtml(extras.cityTransit)}
${mealsHtml(extras.meals)}
${lodgingHtml(extras.lodging)}
${returnHtml(extras.returnTrip)}
${checklistHtml(extras.checklist)}
${planBHtml(extras.planB)}
${budgetHtml(extras.budget)}
  <h2 class="bounds-title" id="bounds">说明与边界</h2>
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
  title, city, selectionNote, days: dayPlans.length, daysBasis, perDay, transferMode, depart, dataQuality,
  ladder: ladder.map((r) => ({ mode: r.mode, max: r.max === Infinity ? null : r.max })),
  legRecommendations: Object.keys(legRec).length,
  recommendDays, planCost: planned.cost, caps: planned.caps,
  heatGate: { ratio: heatRatio, floor: heatFloor },
  dayPlans: dayPlans.map((dp) => ({
    ...dp,
    points: dp.points.map((p, i) => ({ ...p, badge: badgeOf(i, dp.points.length) })),
  })),
  transfers, dropped, totalMeters, totalMinutes, dayMaps,
  tagMax: TAG_MAX,
  timing: dayTiming.map((x) => ({ day: x.day, rows: x.tl.rows, conflicts: x.tl.conflicts, weekdayName: x.tl.weekdayName, endClock: x.tl.endClock, load: x.load, overloaded: x.overloaded || null })),
  conflicts: allConflicts,
  orphanLegKeys,
  extras,
}, null, 2));

console.log(JSON.stringify({
  title, days: dayPlans.length, points: allPoints.length, totalMeters, totalMinutes,
  dataQuality, daysBasis,
  dropped: dropped.map((p) => p.label || p.name),
  md: join(outDir, `${slug}.md`), html: join(outDir, `${slug}.html`), data: join(outDir, `${slug}.data.json`),
  ...(stubPath ? { stub: stubPath } : {}),
}, null, 2));

// 内置静态自检：判据与 verify-render 同一份，零浏览器毫秒级。
// 只报事实不阻断（阻断由内容层门禁负责），且必须标明未验渲染，不能冒充全量 PASS。
{
  const r = staticReport(readFileSync(join(outDir, `${slug}.html`), "utf8"), contentParsed, JSON.parse(readFileSync(join(outDir, `${slug}.data.json`), "utf8")), readFileSync(join(outDir, `${slug}.md`), "utf8"));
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
    for (const dp of dataObj.dayPlans || []) {
      log(`Day${dp.day}：${dp.points.map((x) => x.label || x.name).join(" → ")}`);
      log(`  段间 ${fmtDistance(dp.totalMeters)} · 约 ${fmtDuration(dp.totalMinutes)}`);
    }
    log("下一步：正在核验开放/预约/闭馆等硬规则并撰写人文，完成后出终版。");
    log("──────────────────────");
  }

  r.warns.forEach((x) => log(`  WARN ${x}`));
}