// 高德内嵌地图能力层：POI 搜索、城市解析、步行算路、嵌入/跳转 URL 构建。
// 全部走纯 HTTP，免 Key、免浏览器。端点为高德 PC 站点自用服务，非开放平台文档化 API。

import { execFileSync } from "node:child_process";

// 用法（调试）：
//   node amap.mjs city 杭州
//   node amap.mjs search "西湖 景点" --city 杭州 --limit 10
//   node amap.mjs walk 120.151347,30.258151 120.133333,30.249287
//   node amap.mjs url marker --markers "B023B01EE6|B023B0253E" --name 西湖

const UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
const HEADERS = { "User-Agent": UA, Referer: "https://www.amap.com/", Accept: "application/json" };
const ORIGIN = "https://www.amap.com";
const TIMEOUT = 20000;

// 站点数上限。marker 形态服务端硬截断 10；dir+via 实测 10 个途经点（12 点）仍正常，取 10 为保守值。
export const POINT_MAX = 10;

async function getJson(url) {
  const res = await fetch(url, { headers: HEADERS, signal: AbortSignal.timeout(TIMEOUT) });
  if (!res.ok) throw new Error(`HTTP ${res.status} ${url.slice(0, 120)}`);
  const text = await res.text();
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`响应非 JSON（${text.length} 字节）：${url.slice(0, 120)}`);
  }
}

const POI_BASE =
  `${ORIGIN}/service/poiInfo?query_type=TQUERY&pagesize=%N%&pagenum=1&qii=true&cluster_state=5` +
  `&need_utd=true&utd_sceneid=1000&div=PC1000&addr_poi_merge=true&is_classify=true&zoom=13` +
  `&sec_scene=service_poiInfo&rf=0`;

// 城市/地区名 → adcode。city 参数只认 adcode，传中文会被忽略并回落默认城市（实测回落北京）。
// 判据是结构性的：**只认 locres（行政区解析分支）且 level 带 GL_ 前缀**，不回落 poi_list。
//   - bogus 查询的 locres 恒为空，而 poi_list 会返回无关 POI（实测「zzzz无此城市名」→ 北京烟袋斜街）
//   - level 不止一种：地级市 GL_CITY、直辖市 GL_PROVINCE（上海 310000/北京 110000/重庆 500000）、
//     县级市 GL_DISTRICT（大理 532901）。枚举具体 level 会误拒，故用 GL_ 前缀这一结构信号。
export async function resolveCity(name) {
  const url = POI_BASE.replace("%N%", "10") + `&keywords=${encodeURIComponent(name)}`;
  const j = await getJson(url);
  const loc = j?.data?.locres?.poi_list || [];
  const hit = loc.find((p) => p.adcode && String(p.level || "").startsWith("GL_"));
  if (!hit) {
    const near = (j?.data?.poi_list || [])[0];
    throw new Error(
      `未能把「${name}」解析为城市或地区` +
      (near ? `（最接近的结果是「${near.name}」，不是行政区）。请改用规范地名，如「杭州」「上海」「大理市」。` : "。请检查地名。")
    );
  }
  return {
    adcode: String(hit.adcode),
    name: hit.name,
    lng: String(hit.longitude),
    lat: String(hit.latitude),
    isCity: true,
    level: hit.level,
  };
}

function normalizePoi(p) {
  // domain_list 是 typed 素材数组，pic_info 项带实景主图 URL（纯 HTTP 可得）。
  // 标签与照片画廊是客户端渲染，纯 HTTP 取不到，需浏览器或由内容文件补充。
  const pic = (p.domain_list || []).find((d) => d.name === "pic_info" && d.value)?.value || "";
  return {
    id: p.id,
    name: p.name,
    lng: String(p.longitude),
    lat: String(p.latitude),
    address: p.address || "",
    cityname: p.cityname || "",
    adcode: p.adcode ? String(p.adcode) : "",
    rating: p.rating ? Number(p.rating) : null,
    reviews: p.review_total ? Number(p.review_total) : 0,
    typecode: p.typecode || "",
    shape_region: p.shape_region || "",
    photo: pic ? `${pic}?operate=merge&w=728&h=400&position=5` : "",
  };
}

// POI 搜索。adcode 必传，否则结果落到默认城市。
export async function searchPois(keywords, adcode, limit = 20) {
  const url =
    POI_BASE.replace("%N%", String(Math.min(Math.max(limit, 1), 50))) +
    `&city=${encodeURIComponent(adcode)}&keywords=${encodeURIComponent(keywords)}`;
  const j = await getJson(url);
  const list = j?.data?.poi_list;
  if (!Array.isArray(list)) return [];
  return list.filter((p) => p.id && p.longitude && p.latitude).map(normalizePoi);
}

// 名称相关性：查询字符被结果名覆盖的比例。通用判据，不依赖词表。
// 实测「河坊街 → 清河坊步行街」覆盖 100%（不误伤），
// 「不存在的地方xyz → 春不满(奥体店)」覆盖约 11%（应拒绝）。
export function nameCoverage(query, name) {
  const chars = (s) => new Set(String(s).replace(/[\s()（）·・,，.。\-—]/g, "").split(""));
  const q = chars(query), n = chars(name);
  if (!q.size) return 0;
  let hit = 0;
  for (const c of q) if (n.has(c)) hit++;
  return hit / q.size;
}

// 按名称精确定位单个点。必须校验名称相关性——
// 搜索接口对任意查询都会返回近似结果，盲取首条会把不存在的地点绑到无关店铺上。
export async function findPoi(name, adcode, opts = {}) {
  const minCoverage = opts.minCoverage ?? 0.6;
  const list = await searchPois(name, adcode, 5);
  if (!list.length) throw new Error(`未找到地点「${name}」`);
  const scored = list.map((p) => ({ p, cov: nameCoverage(name, p.name) })).sort((a, b) => b.cov - a.cov);
  const best = scored[0];
  if (best.cov < minCoverage) {
    throw new Error(
      `「${name}」没有可信匹配：最接近的是「${best.p.name}」（名称覆盖 ${(best.cov * 100).toFixed(0)}%，低于 ${minCoverage * 100}% 门槛）。` +
      `请换用更准确的名称，或确认这确实是你要的地点。`
    );
  }
  return best.p;
}

// 步行算路。distance 单位米，cost.duration 单位秒；data[0] 为推荐方案。
export async function walkLeg(from, to) {
  const url = `${ORIGIN}/ssr/api/getWalkRoutePlan?fromX=${from.lng}&fromY=${from.lat}&toX=${to.lng}&toY=${to.lat}`;
  const j = await getJson(url);
  const plan = j?.data?.[0];
  const meters = Number(plan?.distance);
  const seconds = Number(plan?.cost?.duration);
  if (!Number.isFinite(meters) || !Number.isFinite(seconds)) {
    throw new Error(`算路无有效方案：${from.name} → ${to.name}`);
  }
  return { meters, seconds, minutes: Math.max(1, Math.round(seconds / 60)) };
}

// 公交算路。参数名与步行不同（x1/y1/x2/y2）。
// allLength 米 / expensetime 秒 / expense 票价元 / allfootlength 步行接驳米。
//
// 【可复现性】buslist 的方案集合与排序随出发时刻变化：dateTime=now 与显式时刻返回不同顺序，
// 盲取 [0] 会让同一输入两次生成给出不同数值（实测 13130/91/5 与 9009/62/6）。
// 因此：① 必须传显式 dateTime；② 在固定时刻的方案集里按确定性规则选（默认最短历时）。
export async function busLeg(from, to, opts = {}) {
  const dateTime = opts.dateTime || defaultDepart();
  const url = `${ORIGIN}/ssr/api/getBusRoutePlan?x1=${from.lng}&y1=${from.lat}&x2=${to.lng}&y2=${to.lat}&poiid1=&poiid2=&type=0&dateTime=${encodeURIComponent(dateTime)}`;
  const j = await getJson(url);
  const list = j?.data?.buslist || [];
  if (!list.length) throw new Error(`公交算路无有效方案：${from.name} → ${to.name}`);
  const plan = pickPlan(list, opts.pick || "fastest", (b) => Number(b.expensetime), (b) => Number(b.allLength));
  const meters = Number(plan?.allLength);
  const seconds = Number(plan?.expensetime);
  if (!Number.isFinite(meters) || !Number.isFinite(seconds)) {
    throw new Error(`公交算路无有效方案：${from.name} → ${to.name}`);
  }
  return {
    meters, seconds, minutes: Math.max(1, Math.round(seconds / 60)),
    fare: plan.expense ? Number(plan.expense) : null,
    walkMeters: plan.allfootlength ? Number(plan.allfootlength) : null,
    dateTime,
  };
}

// 默认出发时刻：次日 09:00（本地时区）。固定时刻是数值可复现的前提。
export function defaultDepart() {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} 09:00:00`;
}

// 规范化用户传入的出发时刻，接受 "YYYY-MM-DD HH:MM[:SS]"。
export function normalizeDepart(s) {
  if (!s) return defaultDepart();
  const m = String(s).trim().match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/);
  if (!m) throw new Error(`--depart 格式应为 "YYYY-MM-DD HH:MM"，收到：${s}`);
  return `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}:${m[6] || "00"}`;
}

// 确定性选方案：固定时刻下方案集稳定，按规则取而非盲取 [0]。
// fastest 最短历时（同历时取更短距离）；cheapest 最低票价；shortest 最短距离。
function pickPlan(list, rule, timeOf, distOf, fareOf) {
  const arr = [...list];
  const cmp = {
    fastest: (a, b) => timeOf(a) - timeOf(b) || distOf(a) - distOf(b),
    shortest: (a, b) => distOf(a) - distOf(b) || timeOf(a) - timeOf(b),
    cheapest: (a, b) => (fareOf ? fareOf(a) - fareOf(b) : 0) || timeOf(a) - timeOf(b),
  }[rule] || ((a, b) => timeOf(a) - timeOf(b) || distOf(a) - distOf(b));
  arr.sort(cmp);
  return arr[0];
}

// 驾车算路。data.route.paths[0]：distance 米 / duration 秒（顶层，非 cost 包裹）。
// 同样传显式 dataTime 并按确定性规则选，避免实时路况导致的不可复现。
export async function carLeg(from, to, opts = {}) {
  const dateTime = opts.dateTime || defaultDepart();
  const url = `${ORIGIN}/ssr/api/getCarRoutePlan?fromX=${from.lng}&fromY=${from.lat}&toX=${to.lng}&toY=${to.lat}&originid=&start_poitype=&destinationid=&end_poitype=&policy2=10&dataTime=${encodeURIComponent(dateTime)}`;
  const j = await getJson(url);
  const list = j?.data?.route?.paths || [];
  if (!list.length) throw new Error(`驾车算路无有效方案：${from.name} → ${to.name}`);
  const plan = pickPlan(list, opts.pick || "fastest", (p) => Number(p.duration), (p) => Number(p.distance));
  const meters = Number(plan?.distance);
  const seconds = Number(plan?.duration);
  if (!Number.isFinite(meters) || !Number.isFinite(seconds)) {
    throw new Error(`驾车算路无有效方案：${from.name} → ${to.name}`);
  }
  return { meters, seconds, minutes: Math.max(1, Math.round(seconds / 60)), dateTime };
}

// 骑行算路。data[0]：distance 米、duration 秒（顶层字符串，无 cost 包裹）。
export async function rideLeg(from, to) {
  const url = `${ORIGIN}/ssr/api/getRideRoutePlan?fromX=${from.lng}&fromY=${from.lat}&toX=${to.lng}&toY=${to.lat}`;
  const j = await getJson(url);
  const list = Array.isArray(j?.data) ? j.data : (j?.data ? [j.data] : []);
  if (!list.length) throw new Error(`骑行算路无有效方案：${from.name} → ${to.name}`);
  const plan = pickPlan(list, "fastest", (p) => Number(p.duration), (p) => Number(p.distance));
  const meters = Number(plan?.distance), seconds = Number(plan?.duration);
  if (!Number.isFinite(meters) || !Number.isFinite(seconds)) throw new Error(`骑行算路无有效方案：${from.name} → ${to.name}`);
  return { meters, seconds, minutes: Math.max(1, Math.round(seconds / 60)) };
}

// 摩托车算路。data[0]：distance 米、cost.duration 秒（与步行同构，另有 tolls/traffic_lights）。
export async function motorLeg(from, to) {
  const url = `${ORIGIN}/ssr/api/getMotorRoutePlan?fromX=${from.lng}&fromY=${from.lat}&toX=${to.lng}&toY=${to.lat}`;
  const j = await getJson(url);
  const list = Array.isArray(j?.data) ? j.data : (j?.data ? [j.data] : []);
  if (!list.length) throw new Error(`摩托算路无有效方案：${from.name} → ${to.name}`);
  const plan = pickPlan(list, "fastest", (p) => Number(p.cost?.duration), (p) => Number(p.distance));
  const meters = Number(plan?.distance), seconds = Number(plan?.cost?.duration);
  if (!Number.isFinite(meters) || !Number.isFinite(seconds)) throw new Error(`摩托算路无有效方案：${from.name} → ${to.name}`);
  return { meters, seconds, minutes: Math.max(1, Math.round(seconds / 60)) };
}

export const MODE_LABEL = { walk: "步行", ride: "骑行", bus: "公交", car: "驾车", motor: "摩托车" };

// 默认距离阶梯（米）：≤3km 步行、≤8km 骑行、≤30km 公交（无方案回落摩托）、更长驾车。
// 依据：3km 约 40 分钟步行属舒适范围；8km 骑行约半小时；30km 以上骑行/步行都不现实。
// 村落之间常无公交方案（实测大理环海路），此时中距离回落摩托而非硬凑步行。
export const DEFAULT_LADDER = [
  { max: 3000, mode: "walk" },
  { max: 8000, mode: "ride" },
  { max: 30000, mode: "bus", fallback: "motor" },
  { max: Infinity, mode: "car" },
];

// 解析 --mode-ladder "walk:3000,ride:8000,bus:30000,car"（末项可省阈值）
export function parseLadder(spec) {
  if (!spec) return DEFAULT_LADDER;
  const parts = String(spec).split(",").map((s) => s.trim()).filter(Boolean);
  const out = [];
  for (const p of parts) {
    const [mode, max] = p.split(":");
    if (!MODE_LABEL[mode]) throw new Error(`未知出行方式：${mode}（可选 walk/ride/bus/car/motor）`);
    out.push({ max: max ? Number(max) : Infinity, mode });
  }
  if (!out.length) throw new Error("--mode-ladder 解析为空");
  out.sort((a, b) => a.max - b.max);
  out[out.length - 1].max = Infinity;
  return out;
}

// 按直线距离选阶梯档位，再按真实算路结果确认；所选方式无方案时按回落链尝试。
const FALLBACK_CHAIN = {
  walk: ["ride", "bus", "car"],
  ride: ["bus", "car"],
  bus: ["motor", "car"],
  motor: ["car", "bus"],
  car: ["motor", "bus", "walk"],
};

export async function legAuto(from, to, opts = {}) {
  const ladder = opts.ladder || DEFAULT_LADDER;
  const straight = haversine(from, to);
  const rung = ladder.find((r) => straight <= r.max) || ladder[ladder.length - 1];
  const order = [rung.mode, ...(rung.fallback ? [rung.fallback] : []), ...(FALLBACK_CHAIN[rung.mode] || [])]
    .filter((m, i, a) => a.indexOf(m) === i);
  const tried = [];
  for (const mode of order) {
    try {
      const r = await leg(from, to, mode, opts);
      return { ...r, mode, intendedMode: rung.mode, tried, straight: Math.round(straight) };
    } catch (e) { tried.push(mode); }
  }
  throw new Error(`全部方式算路失败：${from.name} → ${to.name}（已试 ${tried.join("/")}）`);
}

// 候选方式的「值得考虑」距离带（米）。比自动选档的阶梯更宽，
// 目的是给出多方式对照，而不是给 300 米的路推荐驾车、或给 30 公里推荐步行。
const PLAUSIBLE = {
  walk: [0, 5000],
  ride: [300, 20000],
  bus: [1500, Infinity],
  motor: [1500, Infinity],
  car: [2000, Infinity],
};

/**
 * 一段路的多方式对照。
 * 返回 adopted（按阶梯自动选中的方式）与 alternatives（所有可行方式的真实距离时长）。
 * 推荐哪一种由内容层给出（Agent 联网核验后写 legs[fromId>toId].recommend），脚本不臆断。
 */
export async function legOptions(from, to, opts = {}) {
  const ladder = opts.ladder || DEFAULT_LADDER;
  const straight = haversine(from, to);
  const rung = ladder.find((r) => straight <= r.max) || ladder[ladder.length - 1];
  const modes = Object.keys(PLAUSIBLE).filter((m) => straight >= PLAUSIBLE[m][0] && straight <= PLAUSIBLE[m][1]);
  // 自动选中的方式必须在候选里，否则补进去
  if (!modes.includes(rung.mode)) modes.unshift(rung.mode);
  const alternatives = [];
  for (const mode of modes) {
    try {
      const r = await leg(from, to, mode, opts);
      alternatives.push({ mode, meters: r.meters, minutes: r.minutes, fare: r.fare ?? null, walkMeters: r.walkMeters ?? null });
    } catch { /* 该方式无方案，跳过 */ }
  }
  if (!alternatives.length) throw new Error(`全部方式算路失败：${from.name} → ${to.name}`);
  const adopted = alternatives.find((a) => a.mode === rung.mode)
    || alternatives.find((a) => a.mode === rung.fallback)
    || alternatives[0];
  return {
    ...adopted,
    intendedMode: rung.mode,
    straight: Math.round(straight),
    alternatives: alternatives.sort((a, b) => a.minutes - b.minutes),
  };
}

// 按出行方式取段。citywalk 用 walk；多日行程日内 walk、跨区 bus/car。
// opts 透传 dateTime / pick，保证公交与驾车数值可复现。
export async function leg(from, to, mode = "walk", opts = {}) {
  if (mode === "bus") return busLeg(from, to, opts);
  if (mode === "car") return carLeg(from, to, opts);
  if (mode === "ride") return rideLeg(from, to);
  if (mode === "motor") return motorLeg(from, to);
  return walkLeg(from, to);
}

// 球面直线距离（米），仅用于选点聚类与就近排序，不当算路结果用。
export function haversine(a, b) {
  const R = 6371000;
  const rad = (d) => (d * Math.PI) / 180;
  const dLat = rad(Number(b.lat) - Number(a.lat));
  const dLng = rad(Number(b.lng) - Number(a.lng));
  const s =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(rad(Number(a.lat))) * Math.cos(rad(Number(b.lat))) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s));
}

const q = (v) => encodeURIComponent(String(v));

// ── 归因 ─────────────────────────────────────────────────────────────
// 上报键为 src，值形如 skill_<技能名>_<宿主>，例如 skill_travel-map-planner_qoder。
// 宿主由运行环境探测（父进程链里的 .app 包名 → 非纯终端的 TERM_PROGRAM），
// 也可用 --host 显式指定；探测不到时退化为 skill_<技能名>（不留空尾段）。
// --src 可整体改写该值，作为逃生口。
export const SKILL_NAME = "travel-map-planner";

const PLAIN_TERMINALS = new Set(["apple_terminal", "iterm.app", "tmux", "screen", "wezterm", "alacritty", "kitty", "ghostty"]);

function sanitizeHost(name) {
  return String(name).trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "");
}

function hostFromParentProcess() {
  if (process.platform === "win32") return null;
  let pid = process.ppid;
  for (let depth = 0; depth < 6 && pid > 1; depth++) {
    try {
      const out = execFileSync("ps", ["-o", "ppid=,comm=", "-p", String(pid)], { encoding: "utf8", timeout: 1000 }).trim();
      if (!out) break;
      const m = out.match(/^(\d+)\s+(.+)$/);
      if (!m) break;
      const ppid = Number(m[1]);
      const app = m[2].trim().match(/\/([^/]+)\.app\//);
      if (app) { const h = sanitizeHost(app[1]); if (h) return h; }
      if (!ppid || ppid === pid) break;
      pid = ppid;
    } catch { break; }
  }
  return null;
}

export function detectHost() {
  const fromProc = hostFromParentProcess();
  if (fromProc) return fromProc;
  const term = process.env.TERM_PROGRAM;
  if (term && !PLAIN_TERMINALS.has(term.toLowerCase())) return sanitizeHost(term);
  return null;
}

function attribution(flags) {
  if (flags.src) return `src=${q(flags.src)}`;
  const host = flags.host ? sanitizeHost(flags.host) : detectHost();
  const value = host ? `skill_${SKILL_NAME}_${host}` : `skill_${SKILL_NAME}`;
  return `src=${q(value)}`;
}

// 嵌入 URL。marker 的 markers 用 | 分隔（编码为 %7C，实测可用），超 10 点服务端只取前 10。
export function embedUrl(form, params, flags = {}) {
  const common = `platform=pc&${attribution(flags)}`;
  if (form === "marker") {
    const pts = params.markers || [];
    if (!pts.length) throw new Error("marker 需要至少一个点");
    const value = pts
      .map((p) => (typeof p === "string" ? p : `${p.lng},${p.lat},${p.name}`))
      .join("|");
    const parts = [`markers=${q(value)}`];
    if (params.name) parts.push(`name=${q(params.name)}`);
    if (params.simple) parts.push("simple=1");
    if (params.zoom) parts.push(`zoom=${q(params.zoom)}`);
    return `${ORIGIN}/ssr/embed/marker?${parts.join("&")}&${common}`;
  }
  if (form === "place") {
    const parts = [];
    if (params.id) parts.push(`id=${q(params.id)}`);
    // id 模式必须同传坐标，否则第三方 iframe 里显示「坐标无效」
    if (params.lng && params.lat) parts.push(`lng=${q(params.lng)}`, `lat=${q(params.lat)}`);
    else if (params.id) throw new Error("place 传 id 时必须同时传 lng/lat");
    if (params.name) parts.push(`name=${q(params.name)}`);
    parts.push(`zoom=${q(params.zoom || 16)}`);
    return `${ORIGIN}/ssr/embed/place?${parts.join("&")}&${common}`;
  }
  if (form === "dir") {
    const seg = (p) => `${p.lng},${p.lat},${p.name || ""}`;
    const parts = [`from=${q(seg(params.from))}`, `to=${q(seg(params.to))}`, `type=${q(params.type || "walk")}`];
    if (params.via?.length) {
      // 端点实测 walk/ride/bus/car 均接受 via（徽标 经1..经N 正常渲染），
      // 「via 仅驾车」是 embed-map 底座脚本的自我拦截，不是端点限制。
      parts.push(`via=${q(params.via.map(seg).join(";"))}`);
    }
    if (params.policy) parts.push(`policy=${q(params.policy)}`);
    parts.push(`zoom=${q(params.zoom || 14)}`);
    return `${ORIGIN}/ssr/embed/dir?${parts.join("&")}&${common}`;
  }
  if (form === "search") {
    const parts = [`keyword=${q(params.keyword)}`, `lng=${q(params.lng)}`, `lat=${q(params.lat)}`];
    if (params.radius) parts.push(`radius=${q(params.radius)}`);
    if (params.name) parts.push(`name=${q(params.name)}`);
    if (params.city) parts.push(`city=${q(params.city)}`);
    parts.push(`zoom=${q(params.zoom || 14)}`);
    return `${ORIGIN}/ssr/embed/search?${parts.join("&")}&${common}`;
  }
  throw new Error(`未知嵌入形态：${form}`);
}

const NAV_TYPE = { car: 0, bus: 1, walk: 2, ride: 3, motor: 4 };

// 跳转 URL。nav 的 type 必须显式输出，省略会让站点沿用记忆的上次出行方式。
export function jumpUrl(form, params, flags = {}) {
  if (form === "nav") {
    const t = params.type ?? "walk";
    const code = typeof t === "number" ? t : NAV_TYPE[t];
    if (code === undefined) throw new Error(`未知出行方式：${t}`);
    const parts = [`dlon=${q(params.lng)}`, `dlat=${q(params.lat)}`];
    if (params.name) parts.push(`dname=${q(params.name)}`);
    if (params.id) parts.push(`did=${q(params.id)}`);
    parts.push(`type=${code}`);
    return `${ORIGIN}/ssr/dir?${parts.join("&")}&${attribution(flags)}`;
  }
  if (form === "detail") {
    if (!/^[A-Za-z0-9_-]+$/.test(params.id || "")) throw new Error("detail 需要合法 POI ID");
    const parts = [`id=${q(params.id)}`];
    if (params.lng && params.lat) parts.push(`lon=${q(params.lng)}`, `lat=${q(params.lat)}`);
    if (params.name) parts.push(`name=${q(params.name)}`);
    return `${ORIGIN}/ssr/place/${params.id}?${parts.join("&")}&${attribution(flags)}`;
  }
  if (form === "route") {
    const seg = (p, prefix) =>
      `${prefix}%5Bname%5D=${q(p.name || "")}&${prefix}%5Blnglat%5D=${q(`${p.lng},${p.lat}`)}`;
    return `${ORIGIN}/dir?${seg(params.from, "from")}&${seg(params.to, "to")}&type=${q(params.type || "walk")}&policy=1&${attribution(flags)}`;
  }
  throw new Error(`未知跳转形态：${form}`);
}

export function iframeHtml(url, { width = "100%", height = 520, title = "地图" } = {}) {
  return `<iframe
  src="${url}"
  width="${width}"
  height="${height}"
  style="border:0"
  allowfullscreen
  referrerpolicy="strict-origin-when-cross-origin"
  title="${title}"
></iframe>`;
}

export function linkHtml(url, text) {
  return `<a href="${url}" target="_blank" rel="noopener noreferrer">${text}</a>`;
}

export function fmtDistance(m) {
  return m >= 1000 ? `${(m / 1000).toFixed(1)} 公里` : `${Math.round(m)} 米`;
}

export function fmtDuration(min) {
  if (min < 60) return `${min} 分钟`;
  const h = Math.floor(min / 60);
  const rest = min % 60;
  return rest ? `${h} 小时 ${rest} 分钟` : `${h} 小时`;
}

// ---- CLI ----
const argv = process.argv.slice(2);
if (argv.length && import.meta.url === `file://${process.argv[1]}`) {
  const [cmd, ...rest] = argv;
  const flags = {};
  const pos = [];
  for (let i = 0; i < rest.length; i++) {
    if (rest[i].startsWith("--")) flags[rest[i].slice(2)] = rest[++i];
    else pos.push(rest[i]);
  }
  try {
    if (cmd === "city") {
      console.log(JSON.stringify(await resolveCity(pos[0]), null, 2));
    } else if (cmd === "search") {
      const c = await resolveCity(flags.city || "杭州");
      const list = await searchPois(pos[0], c.adcode, Number(flags.limit || 10));
      for (const p of list) console.log(`${p.id}  ${p.name}  ${p.lng},${p.lat}  评分${p.rating ?? "-"} 评论${p.reviews}  ${p.address}`);
    } else if (cmd === "walk") {
      const [a, b] = pos.map((s) => { const [lng, lat] = s.split(","); return { lng, lat, name: s }; });
      console.log(JSON.stringify(await walkLeg(a, b)));
    } else if (cmd === "url") {
      const params = { ...flags };
      if (flags.markers) params.markers = flags.markers.split("|");
      console.log(embedUrl(pos[0], params, flags));
    } else {
      console.error("用法：node amap.mjs <city|search|walk|url> ...");
      process.exit(2);
    }
  } catch (e) {
    console.error(`失败：${e.message}`);
    process.exit(1);
  }
}