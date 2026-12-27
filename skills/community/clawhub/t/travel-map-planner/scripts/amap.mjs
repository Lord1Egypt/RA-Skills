// 高德内嵌地图能力层：POI 搜索、城市解析、步行算路、嵌入/跳转 URL 构建。
// 全部走纯 HTTP，免 Key、免浏览器。端点为高德 PC 站点自用服务，非开放平台文档化 API。

import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { realpathSync } from "node:fs";
import { pathToFileURL } from "node:url";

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

// 追加查询串必须判断原 URL 是否已带 ?：部分 pic_info 原值自带 ?type=pic，
// 无脑拼 ?operate=merge 会得到双问号，裁剪失效甚至裂图（实测潮汕三张图）。
export function withQuery(url, query) {
  if (!query) return url;
  return url + (url.includes("?") ? "&" : "?") + query;
}

const WAF_BLOCKED_PATHS = new Set(); // 进程内按「域名+接口路径」熔断：poiInfo 被风控不会误伤 poiTips / getDistrict

async function getJson(url, opts = {}) {
  const u = new URL(url);
  const pathKey = u.host + u.pathname;
  if (!opts.bypassCircuit && WAF_BLOCKED_PATHS.has(pathKey)) {
    const e = new Error(`${u.pathname} 本次进程已因风控熔断，不再重复请求`);
    e.code = "AMAP_WAF";
    throw e;
  }
  let res, text;
  try {
    res = await fetch(url, { headers: opts.headers || HEADERS, signal: AbortSignal.timeout(opts.timeoutMs || TIMEOUT) });
    text = await res.text();
  } catch (e) {
    throw new Error(`网络请求失败：${e.message}（${u.host}${u.pathname}）`);
  }
  if (!res.ok) {
    if (u.host === "www.amap.com" && [403, 418, 429].includes(res.status)) WAF_BLOCKED_PATHS.add(pathKey);
    throw new Error(`HTTP ${res.status} ${u.host}${u.pathname}`);
  }
  let j = null;
  try { j = JSON.parse(text); } catch {}
  if (j === null || typeof j !== "object") {
    if (u.host === "www.amap.com") WAF_BLOCKED_PATHS.add(pathKey);
    const e = new Error(
      `响应非 JSON（疑似接口风控拦截，${text.length} 字节，${u.pathname}）。请勿盲目重试同一接口：先运行 amap.mjs doctor 查通道，或传 --places-file 外部坐标文件。`
    );
    e.code = u.host === "www.amap.com" ? "AMAP_WAF" : "BAD_JSON";
    throw e;
  }
  return j;
}

function isCircuitOpen(url) {
  const u = new URL(url);
  return WAF_BLOCKED_PATHS.has(u.host + u.pathname);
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
async function getDistrictPc(keywords, reqOpts = {}) {
  const url = `${ORIGIN}/ssr/api/getDistrict?keywords=${encodeURIComponent(keywords)}&subdistrict=0`;
  const j = await getJson(url, reqOpts);
  const list = j?.data?.districts;
  if (!Array.isArray(list) || !list.length) throw new Error(`行政区划查询无结果：${keywords}`);
  const hit = list.find((d) => d.adcode && ["province", "city", "district"].includes(String(d.level))) || list.find((d) => d.adcode);
  if (!hit) throw new Error(`行政区划无有效 adcode：${keywords}`);
  const [lng, lat] = String(hit.center || "").split(",").map(Number);
  if (!Number.isFinite(lng) || !Number.isFinite(lat) || !lng || !lat) throw new Error(`行政区「${hit.name}」缺中心坐标`);
  return {
    adcode: String(hit.adcode),
    name: hit.name || keywords,
    lng: String(lng), lat: String(lat),
    isCity: true, level: `GL_${String(hit.level || "CITY").toUpperCase()}`,
    citycode: hit.citycode ? String(hit.citycode) : "",
  };
}

async function resolveCityPc(name) {
  const url = POI_BASE.replace("%N%", "10") + `&keywords=${encodeURIComponent(name)}`;
  const j = await getJson(url);
  const loc = j?.data?.locres?.poi_list || [];
  const hit = loc.find((p) => p.adcode && String(p.level || "").startsWith("GL_"));
  if (!hit) throw new Error(`未能把「${name}」解析为城市或地区行政区`);
  return { adcode: String(hit.adcode), name: hit.name, lng: String(hit.longitude), lat: String(hit.latitude), isCity: true, level: hit.level };
}

// 城市解析：首选 /ssr/api/getDistrict（支持中文与 6 位 adcode），失败再回落 POI locres（互不共用路径熔断）
export async function resolveCity(name, opts = {}) {
  let e1 = null, e2 = null;
  if (!isCircuitOpen(`${ORIGIN}/ssr/api/getDistrict`)) {
    try { return await getDistrictPc(name, opts); }
    catch (e) { e1 = e; }
  }
  if (!isCircuitOpen(`${ORIGIN}/service/poiInfo`)) {
    try { return await resolveCityPc(name); }
    catch (e) { e2 = e; }
  }
  throw new Error(`城市解析通道不可用（可运行 amap.mjs doctor 查通道，或用 --places-file 传外部坐标）：${e1?.message || e2?.message || "已熔断"}`);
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
    // 商圈/片区名：接口自带（实测灵隐寺、南京博物院、邕江夜游都有值），
    // 供内容层填餐饮/住宿片区时参考，省一轮 search。
    businessArea: ((p.domain_list || []).find((d) => d.name === "business_area" && d.value)?.value) || "",
    shape_region: p.shape_region || "",
    // 门点坐标：大景区中心 POI 常与实际出入口差数百米（实测灵隐寺 653m），
    // 用中心点算路会绕圈；单向景区的入口≠出口更是动线关键。接口自带这两组坐标。
    entrances: (p.entrances || []).map((g) => ({ lng: Number(g.longitude), lat: Number(g.latitude) })).filter((g) => g.lng && g.lat),
    exits: (p.exits || []).map((g) => ({ lng: Number(g.longitude), lat: Number(g.latitude) })).filter((g) => g.lng && g.lat),
    // 页面按 16:9 显示、内容宽最大 900 CSS px，retina 需约 1800 物理像素；请求 728 会把大图源白扔掉。
    // 强制 https：http 图在 HTTPS 宿主里会被混合内容拦掉。
    photo: pic ? withQuery(pic.replace(/^http:/, "https:"), "operate=merge&w=1600&h=900&position=5") : "",
  };
}

// POI 搜索。adcode 必传，否则结果落到默认城市。
// T1a：位置输入提示接口 /service/poiTips。纯结构过滤：x/y 为非零有限数且 poiid 以 B0 开头；
// 过滤掉 x/y 为空的泛类目词或行政区词（如裸词「咖啡」返回的「咖啡厅」），绝不拿无坐标提示凑数。
export function normalizeTipList(j, fallbackAdcode = "") {
  const list = j?.data?.tip_list;
  if (!Array.isArray(list)) return [];
  const out = [];
  for (const item of list) {
    const tip = item?.tip || item;
    if (!tip || typeof tip !== "object") continue;
    const rawId = typeof tip.poiid === "string" ? tip.poiid : (typeof tip.id === "string" ? tip.id : "");
    const poiid = /^B0/.test(rawId) ? rawId : "";
    const x = Number(tip.x), y = Number(tip.y);
    if (!poiid || !Number.isFinite(x) || !Number.isFinite(y) || x === 0 || y === 0) continue;
    const name = String(tip.name || "").trim();
    if (!name) continue;
    out.push({
      id: poiid, name,
      lng: String(x), lat: String(y),
      address: typeof tip.address === "string" ? tip.address : "",
      cityname: typeof tip.district === "string" ? tip.district : "",
      adcode: tip.adcode ? String(tip.adcode) : String(fallbackAdcode || ""),
      rating: null, reviews: 0,
      typecode: tip.category ? String(tip.category) : "",
      businessArea: "", shape_region: "", entrances: [], exits: [], photo: "", sourceTier: "poiTips",
    });
  }
  return out;
}

async function searchPoisTips(keywords, adcode, limit = 20, reqOpts = {}) {
  const qs = new URLSearchParams({ words: keywords });
  if (adcode) qs.set("city", String(adcode));
  const j = await getJson(`${ORIGIN}/service/poiTips?${qs.toString()}`, { timeoutMs: 10000, ...reqOpts });
  const res = normalizeTipList(j, adcode).slice(0, Math.min(Math.max(limit, 1), 30));
  Object.defineProperty(res, "tier", { value: "poiTips" });
  return res;
}

// POI 检索：T0 /service/poiInfo → T1a /service/poiTips（纯 HTTP 免 Key，同域不同路径熔断互不误伤）
export async function searchPois(keywords, adcode, limit = 20, opts = {}) {
  let e0 = null;
  if (!isCircuitOpen(`${ORIGIN}/service/poiInfo`)) {
    try {
      const url =
        POI_BASE.replace("%N%", String(Math.min(Math.max(limit, 1), 50))) +
        `&city=${encodeURIComponent(adcode)}&keywords=${encodeURIComponent(keywords)}`;
      const j = await getJson(url, opts);
      const list = j?.data?.poi_list;
      const res = Array.isArray(list) ? list.filter((p) => p.id && p.longitude && p.latitude).map(normalizePoi) : [];
      Object.defineProperty(res, "tier", { value: "pc" });
      return res;
    } catch (e) { e0 = e; }
  } else e0 = new Error("poiInfo 路径已熔断");
  try {
    return await searchPoisTips(keywords, adcode, limit, opts);
  } catch (e1) {
    const err = new Error(`POI 检索不可用（T0 POI 接口与 T1a 位置提示接口均失败/被风控，请运行 amap.mjs doctor 或改用 --places-file 外部坐标文件）`);
    err.code = "POI_UNAVAILABLE";
    err.causeMsg = `${e0?.message || ""} | ${e1?.message || ""}`;
    throw err;
  }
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
// 高德类目码前两位是大类。以下四类永远不是「可停留的游览站点」：
// 07 生活服务（景区服务中心/售票处等）、15 交通设施（停车场/公交站/地铁站）、
// 19 道路与地名、99 出入口与门。
// 其余大类（05 餐饮、06 购物、11 风景名胜、12 商务住宅、14 科教文化…）按主题保留，
// 因此 --theme 咖啡/博物馆/书店 都能选点，而不是被「只留 11xxxx」误杀。
export const NON_STOP_PREFIXES = ["07", "15", "19", "99"];

export function isStop(p) {
  return !NON_STOP_PREFIXES.includes(String(p.typecode || "").slice(0, 2));
}

export async function findPoi(name, adcode, opts = {}) {
  const minCoverage = opts.minCoverage ?? 0.6;
  const list = await searchPois(name, adcode, 5, opts);
  if (!list.length) throw new Error(`未找到地点「${name}」`);
  // 出入口/停车场/服务中心不是可游览站点。自动选点一直过滤，--points 路径此前不过滤，
  // 实测「明孝陵景区」会落到「钟山风景名胜区明孝陵景区(3号门)」（991400，326 评）而非本体（8278 评）。
  // 全部候选都被过滤时不硬失败，退回原列表——宁可给个次优点并如实回显，也不让用户指定的点消失。
  const usable = list.filter(isStop);
  // 全部候选都是设施/出入口时退回原列表：用户显式点名「南京南站」这类交通枢纽是合法的，
  // 不能硬失败。但退回时必须出声，否则真误落门点会静默通过。
  if (!usable.length) {
    console.error(`  注：「${name}」全部候选为设施/出入口类，已按原结果落点，请核对是否误落门点。`);
  }
  const pool = usable.length ? usable : list;
  // 同覆盖率下先比评论热度：精确同名之间按热度取高者，防「同名 0 评论小点」劫持同名真身
  // （实测厦门「曾厝垵」落到同名 0 评点 B0MR3K08ZS）；reviews 全为 0（如 poiTips）时保持接口原序。
  const scored = pool.map((p) => ({ p, cov: nameCoverage(name, p.name) }))
    .sort((a, b) => b.cov - a.cov || (b.p.reviews || 0) - (a.p.reviews || 0));
  const exact = scored.find((x) => x.p.name === name && x.cov >= minCoverage);
  let best = exact || scored[0];
  // 精确同名默认优先于非精确同名（字符覆盖 100% 的长名不等于本体）；但精确同名在 isStop 池内是 0 评论
  // 空壳时（如实测「曾厝垵」0 评壳压在同址 277 评「曾厝垵景区」头上，1046 评 190700 地名正主又被 isStop 过滤），
  // 仅当 scored[0] 与它同址（≤200m）且覆盖 ≥99%、有评论热度才让位；相距 >200m 的不同地点绝不跨点替换。
  if (exact && exact.p.reviews === 0 && scored[0].p !== exact.p && scored[0].cov >= 0.99
      && (scored[0].p.reviews || 0) > 0
      && haversine({ lng: exact.p.lng, lat: exact.p.lat }, { lng: scored[0].p.lng, lat: scored[0].p.lat }) <= 200) {
    best = scored[0];
  }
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

// 公交/地铁算路。参数名与步行不同（x1/y1/x2/y2）。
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
  if (!list.length) throw new Error(`公交/地铁算路无有效方案：${from.name} → ${to.name}`);
  const plan = pickPlan(list, opts.pick || "fastest", (b) => Number(b.expensetime), (b) => Number(b.allLength));
  const meters = Number(plan?.allLength);
  const seconds = Number(plan?.expensetime);
  if (!Number.isFinite(meters) || !Number.isFinite(seconds)) {
    throw new Error(`公交/地铁算路无有效方案：${from.name} → ${to.name}`);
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

export const MODE_LABEL = { walk: "步行", ride: "骑行", bus: "公交/地铁", car: "驾车", motor: "摩托车" };

// 默认距离阶梯（米）：≤3km 步行、≤8km 骑行、≤30km 公交/地铁（无方案回落摩托）、更长驾车。
// 依据：3km 约 40 分钟步行属舒适范围；8km 骑行约半小时；30km 以上骑行/步行都不现实。
// 村落之间常无公交/地铁方案（实测大理环海路），此时中距离回落摩托而非硬凑步行。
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
// ── 有向门点几何 ────────────────────────────────────────────────────
// 单向景区在几何上只有一个本质：入口坐标与出口坐标不重合。
// 把边权改成「A 的出口 → B 的入口」，排序自然把「南进北出」的景区顺排，
// 不需要任何地名规则。缺省 entry=exit=中心点，退化为原来的对称距离。
export function entryOf(p) {
  const g = p.gate?.entry || (p.entrances || [])[0];
  return g ? { lng: Number(g.lng), lat: Number(g.lat) } : { lng: Number(p.lng), lat: Number(p.lat) };
}
export function exitsOf(p) {
  const list = p.gate?.exits || (p.gate?.exit ? [p.gate.exit] : null) || p.exits || [];
  const use = list.length ? list : [p.gate?.entry || (p.entrances || [])[0]].filter(Boolean);
  return use.length ? use.map((g) => ({ lng: Number(g.lng), lat: Number(g.lat) })) : [{ lng: Number(p.lng), lat: Number(p.lat) }];
}
// 算路端点：与边权口径一致——从 A 的最近出口出发，到 B 的入口。
// 大景区中心点算路会绕圈（前门大街偏移 550m 实测），门点算路顺带解决这类偏移。
export function legEndpoints(a, b) {
  const e = entryOf(b);
  const xs = exitsOf(a);
  const x = xs.reduce((best, g) => (haversine(g, e) < haversine(best, e) ? g : best), xs[0]);
  return { from: { ...a, lng: x.lng, lat: x.lat }, to: { ...b, lng: e.lng, lat: e.lat } };
}

// 有向边长：A 任一出口到 B 入口的最小直线距
export function dEdge(a, b) {
  const e = entryOf(b);
  return Math.min(...exitsOf(a).map((x) => haversine(x, e)));
}


export async function legOptions(from, to, opts = {}) {
  const ladder = opts.ladder || DEFAULT_LADDER;
  const straight = haversine(from, to);
  const rung = ladder.find((r) => straight <= r.max) || ladder[ladder.length - 1];
  // 摩托不进常规候选：城市核心区与跨江跨海通道普遍禁摩，列成第一备选会误导。
  // 只有公交/地铁拿不到方案、且距离超出骑行带时才作兜底；用户用 --mode-ladder 显式点名则尊重。
  const inBand = (m) => straight >= PLAUSIBLE[m][0] && straight <= PLAUSIBLE[m][1];
  const modes = Object.keys(PLAUSIBLE).filter((m) => m !== "motor" && inBand(m));
  if (rung.mode === "motor") modes.unshift("motor");
  // 自动选中的方式必须在候选里，否则补进去
  if (!modes.includes(rung.mode)) modes.unshift(rung.mode);
  const alternatives = [];
  for (const mode of modes) {
    try {
      const r = await leg(from, to, mode, opts);
      alternatives.push({
        mode, meters: r.meters, minutes: r.minutes, fare: r.fare ?? null, walkMeters: r.walkMeters ?? null,
        ...(r.estimated ? { estimated: true } : {}),
        ...(r.external ? { external: true } : {}),
        ...(r.source ? { source: r.source } : {}),
      });
    } catch { /* 该方式无方案，跳过 */ }
  }
  if (!alternatives.some((a) => a.mode === "bus") && !alternatives.some((a) => a.mode === "motor")
      && straight > PLAUSIBLE.ride[1]) {
    try {
      const r = await leg(from, to, "motor", opts);
      alternatives.push({ mode: "motor", meters: r.meters, minutes: r.minutes, fare: null, walkMeters: null, fallbackOnly: true });
    } catch { /* 摩托也无方案 */ }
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
// opts 透传 dateTime / pick，保证公交/地铁与驾车数值可复现。
// ── 坐标系转换（纯数学，无网络）────────────────────────────────────────
const PI_D = Math.PI;
const GCJ_A = 6378245.0;
const GCJ_EE = 0.00669342162296594323;
const outOfChina = (lng, lat) => lng < 72.004 || lng > 137.8347 || lat < 0.8293 || lat > 55.8271;
function deltaLat(x, y) {
  let ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * Math.sqrt(Math.abs(x));
  ret += (20.0 * Math.sin(6.0 * x * PI_D) + 20.0 * Math.sin(2.0 * x * PI_D)) * 2.0 / 3.0;
  ret += (20.0 * Math.sin(y * PI_D) + 40.0 * Math.sin(y / 3.0 * PI_D)) * 2.0 / 3.0;
  ret += (160.0 * Math.sin(y / 12.0 * PI_D) + 320 * Math.sin(y * PI_D / 30.0)) * 2.0 / 3.0;
  return ret;
}
function deltaLng(x, y) {
  let ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * Math.sqrt(Math.abs(x));
  ret += (20.0 * Math.sin(6.0 * x * PI_D) + 20.0 * Math.sin(2.0 * x * PI_D)) * 2.0 / 3.0;
  ret += (20.0 * Math.sin(x * PI_D) + 40.0 * Math.sin(x / 3.0 * PI_D)) * 2.0 / 3.0;
  ret += (150.0 * Math.sin(x / 12.0 * PI_D) + 300.0 * Math.sin(x / 30.0 * PI_D)) * 2.0 / 3.0;
  return ret;
}
export function wgs84ToGcj02(lng, lat) {
  lng = Number(lng); lat = Number(lat);
  if (!Number.isFinite(lng) || !Number.isFinite(lat)) throw new Error("WGS-84 坐标必须为数值");
  if (outOfChina(lng, lat)) return { lng, lat };
  let dLat = deltaLat(lng - 105.0, lat - 35.0);
  let dLng = deltaLng(lng - 105.0, lat - 35.0);
  const radLat = lat / 180.0 * PI_D;
  let magic = Math.sin(radLat);
  magic = 1 - GCJ_EE * magic * magic;
  const sqrtMagic = Math.sqrt(magic);
  dLat = (dLat * 180.0) / ((GCJ_A * (1 - GCJ_EE)) / (magic * sqrtMagic) * PI_D);
  dLng = (dLng * 180.0) / (GCJ_A / sqrtMagic * Math.cos(radLat) * PI_D);
  return { lng: +(lng + dLng).toFixed(6), lat: +(lat + dLat).toFixed(6) };
}
export function bd09ToGcj02(lng, lat) {
  lng = Number(lng); lat = Number(lat);
  if (!Number.isFinite(lng) || !Number.isFinite(lat)) throw new Error("BD-09 坐标必须为数值");
  const xPi = PI_D * 3000.0 / 180.0;
  const x = lng - 0.0065, y = lat - 0.006;
  const z = Math.sqrt(x * x + y * y) - 0.00002 * Math.sin(y * xPi);
  const theta = Math.atan2(y, x) - 0.000003 * Math.cos(x * xPi);
  return { lng: +(z * Math.cos(theta)).toFixed(6), lat: +(z * Math.sin(theta)).toFixed(6) };
}
export function toGcj02(lng, lat, coordSystem) {
  const cs = String(coordSystem || "").trim().toLowerCase();
  if (!["gcj02", "wgs84", "bd09"].includes(cs)) throw new Error(`缺 coordSystem 或取值非法（须 gcj02/wgs84/bd09，收到 ${coordSystem ?? "空"}）`);
  const a = Number(lng), b = Number(lat);
  if (!Number.isFinite(a) || !Number.isFinite(b) || Math.abs(a) > 180 || Math.abs(b) > 90) throw new Error(`经纬度越界或非数值：${lng},${lat}`);
  if (cs === "wgs84") return wgs84ToGcj02(a, b);
  if (cs === "bd09") return bd09ToGcj02(a, b);
  return { lng: +a.toFixed(6), lat: +b.toFixed(6) };
}

// 通用几何估算常数（物理速度模型，无城市/场景定制词表）：绕行系数 × 直线距离，m/min 速度与接驳开销分钟
const EST_MODEL = {
  walk: { factor: 1.3, mPerMin: 80, overheadMin: 0 },
  ride: { factor: 1.25, mPerMin: 230, overheadMin: 0 },
  bus: { factor: 1.35, mPerMin: 330, overheadMin: 8 },
  car: { factor: 1.25, mPerMin: 400, overheadMin: 3 },
  motor: { factor: 1.25, mPerMin: 350, overheadMin: 0 },
};
export function geometricEstimate(from, to, mode = "walk") {
  const m = EST_MODEL[mode] || EST_MODEL.walk;
  const straight = haversine(from, to);
  const meters = Math.max(1, Math.round(straight * m.factor));
  const minutes = Math.max(1, Math.round(meters / m.mPerMin) + m.overheadMin);
  return { meters, seconds: minutes * 60, minutes, straight: Math.round(straight), estimated: true, source: "geometric-estimate" };
}

function externalRouteMatch(routes, from, to, mode) {
  if (!Array.isArray(routes) || !routes.length || !MODE_LABEL[mode]) return null;
  const fromKeys = [from.id, from.name, from.label].filter(Boolean).map(String);
  const toKeys = [to.id, to.name, to.label].filter(Boolean).map(String);
  const hits = (r, rev) => {
    const rkFrom = rev ? toKeys : fromKeys;
    const rkTo = rev ? fromKeys : toKeys;
    return r.mode === mode && (rkFrom.includes(String(r.from)) || (r.fromId && fromKeys.includes(String(r.fromId)))) &&
      (rkTo.includes(String(r.to)) || (r.toId && toKeys.includes(String(r.toId))));
  };
  let found = routes.find((r) => hits(r, false));
  if (!found && mode !== "bus") found = routes.find((r) => hits(r, true));
  if (!found) return null;
  return { meters: found.meters, seconds: Math.round(found.minutes * 60), minutes: found.minutes, fare: found.fare, walkMeters: found.walkMeters, external: true, source: found.source || "external-route" };
}

async function legPc(from, to, mode, opts) {
  if (mode === "bus") return busLeg(from, to, opts);
  if (mode === "car") return carLeg(from, to, opts);
  if (mode === "ride") return rideLeg(from, to);
  if (mode === "motor") return motorLeg(from, to);
  return walkLeg(from, to);
}

// 单方式取段优先级：T0 站点算路接口 → T2 外部实查 routes（带来源优先于估算）→ T3 仅 --allow-estimate 估算
export async function leg(from, to, mode = "walk", opts = {}) {
  try { return await legPc(from, to, mode, opts); }
  catch (e) { /* T0 失败或该方式路径已熔断 → 落外部路线/显式估算 */ }
  const ext = externalRouteMatch(opts.externalRoutes, from, to, mode);
  if (ext) return ext;
  if (opts.allowEstimate) return geometricEstimate(from, to, mode);
  throw new Error(`算路不可用（站点算路接口失败或受风控、外部路线无该段 ${mode} 数据${opts.allowEstimate ? "" : "、未开启 --allow-estimate"}）`);
}

function normRouteEntry(r) {
  const meters = Number(r.meters), minutes = Number(r.minutes);
  if (!r.from || !r.to || !MODE_LABEL[r.mode]) throw new Error(`外部路线记录缺 from/to/mode 或 mode 非法：${JSON.stringify(r).slice(0, 120)}`);
  if (!Number.isFinite(meters) || meters < 0 || !Number.isFinite(minutes) || minutes < 0) throw new Error(`外部路线数值非法（meters/minutes 须为非负数字）：${r.from}→${r.to}`);
  return {
    from: String(r.from), to: String(r.to), mode: String(r.mode),
    meters: Math.round(meters), minutes: Math.round(minutes),
    fare: r.fare != null && Number.isFinite(Number(r.fare)) ? Number(r.fare) : null,
    walkMeters: r.walkMeters != null && Number.isFinite(Number(r.walkMeters)) ? Number(r.walkMeters) : null,
    source: r.source ? String(r.source) : "",
  };
}

export function loadRouteData(file) {
  if (!existsSync(file)) throw new Error(`--route-data 文件不存在：${file}`);
  const j = JSON.parse(readFileSync(file, "utf8"));
  const arr = Array.isArray(j) ? j : j.routes;
  if (!Array.isArray(arr)) throw new Error("--route-data 须为数组或 { routes: [...] } JSON");
  return arr.map(normRouteEntry);
}

function hashId(name) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < name.length; i++) { h ^= name.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  return h.toString(16).padStart(8, "0");
}

// 外部坐标与候选点入口（--places-file）：带坐标即跳过 resolveCity/findPoi，产物仍走官方编排与渲染
export function loadPlacesFile(file) {
  if (!existsSync(file)) throw new Error(`--places-file 文件不存在：${file}`);
  const j = JSON.parse(readFileSync(file, "utf8"));
  if (!j || !Array.isArray(j.points) || !j.points.length) throw new Error("--places-file 必须含非空 points 数组");
  const usedIds = new Set();
  const points = j.points.map((p, i) => {
    const name = String(p.name || p.label || "").trim();
    if (!name) throw new Error(`points[${i}] 缺 name`);
    const cs = p.coordSystem || j.coordSystem;
    const src = p.coordSource || j.coordSource;
    let gc;
    try { gc = toGcj02(p.lng, p.lat, cs); }
    catch (e) { throw new Error(`点位「${name}」坐标非法：${e.message}`); }
    if (!src || !String(src).trim()) throw new Error(`点位「${name}」缺 coordSource（公开坐标出处）`);
    const normCs = String(cs).trim().toLowerCase();
    const rawId = p.id != null ? String(p.id) : "";
    const safeRaw = /^[A-Za-z0-9_-]+$/.test(rawId) && !rawId.startsWith("EXT_") ? rawId : "";
    const baseId = safeRaw || `EXT_${hashId(rawId || name)}`;
    let id = baseId, n = 2;
    while (usedIds.has(id)) id = `${baseId}_${n++}`;
    usedIds.add(id);
    let photo = typeof p.photo === "string" ? p.photo.trim().replace(/^http:/, "https:") : "";
    if (photo && !photo.startsWith("https://")) photo = "";
    return {
      id, name, label: p.label ? String(p.label) : name,
      lng: String(gc.lng), lat: String(gc.lat),
      address: typeof p.address === "string" ? p.address : "",
      cityname: p.cityname || j.city?.name || "", adcode: String(p.adcode || j.city?.adcode || ""),
      rating: null, reviews: Number.isFinite(Number(p.reviews)) ? Number(p.reviews) : 0,
      typecode: p.typecode ? String(p.typecode) : "110200",
      businessArea: p.businessArea || "", shape_region: "",
      entrances: Array.isArray(p.entrances) ? p.entrances.filter((g) => Number(g.lng) && Number(g.lat)).map((g) => ({ lng: Number(g.lng), lat: Number(g.lat) })) : [],
      exits: Array.isArray(p.exits) ? p.exits.filter((g) => Number(g.lng) && Number(g.lat)).map((g) => ({ lng: Number(g.lng), lat: Number(g.lat) })) : [],
      photo, coordSystem: normCs, coordSource: String(src).trim(), externalId: !safeRaw,
    };
  });
  let city;
  if (j.city && j.city.lng != null && j.city.lat != null) {
    const gc = toGcj02(j.city.lng, j.city.lat, j.city.coordSystem || j.coordSystem || points[0].coordSystem);
    city = { adcode: String(j.city.adcode || points[0].adcode || ""), name: String(j.city.name || nameFallback()), lng: String(gc.lng), lat: String(gc.lat), isCity: true, level: "GL_CITY" };
  } else {
    const avg = (k) => +(points.reduce((s, p) => s + Number(p[k]), 0) / points.length).toFixed(6);
    city = { adcode: String(points[0].adcode || ""), name: String(j.city?.name || j.cityName || points[0].cityname || nameFallback()), lng: String(avg("lng")), lat: String(avg("lat")), isCity: true, level: "GL_CITY" };
  }
  function nameFallback() { return points[0].name; }
  const routes = Array.isArray(j.routes) ? j.routes.map(normRouteEntry) : [];
  return { city, points, routes };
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
// 上报键为 src，值形如 skill_<技能名>_<宿主>，宿主名取当前运行环境。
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
      .map((p) => (typeof p === "string" ? p : `${p.lng},${p.lat},${p.label || p.name}`))
      .join("|");
    const parts = [`markers=${q(value)}`];
    // name 在多点形态下是右侧列表的顶部标题（带「共 N 个」计数），不改点位名称
    if (params.name) parts.push(`name=${q(params.name)}`);
    if (params.simple) parts.push("simple=1");
    // list 控制列表停靠方位；simple=1 时无面板、该参数被忽略
    if (params.list && !params.simple) parts.push(`list=${q(params.list)}`);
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

// 环境预检：3–5 秒探测各通道可用性，绝不打印 Key，只输出布尔与错误摘要
// 环境预检：3–5 秒探测 getDistrict / poiInfo / poiTips / 算路四个纯 HTTP 接口，输出走哪条 Tier 的指引
export async function runDoctor(cityName = "杭州") {
  const probeUrl = async (url, validate) => {
    const t0 = Date.now();
    try {
      const j = await getJson(url, { timeoutMs: 4000, bypassCircuit: true });
      if (validate && !validate(j)) return { ok: false, ms: Date.now() - t0, code: "EMPTY", error: "返回 JSON 但无有效数据" };
      return { ok: true, ms: Date.now() - t0 };
    } catch (e) {
      return { ok: false, ms: Date.now() - t0, code: e.code || "ERR", error: String(e.message || "").slice(0, 120) };
    }
  };
  const walkUrl = `${ORIGIN}/ssr/api/getWalkRoutePlan?fromX=120.1513&fromY=30.2593&toX=120.1420&toY=30.2528`;
  const [district, poiInfo, poiTips, route] = await Promise.all([
    probeUrl(`${ORIGIN}/ssr/api/getDistrict?keywords=${encodeURIComponent(cityName)}&subdistrict=0`, (j) => Array.isArray(j?.data?.districts)),
    probeUrl(POI_BASE.replace("%N%", "3") + `&city=330100&keywords=${encodeURIComponent("西湖")}`, (j) => Array.isArray(j?.data?.poi_list) && j.data.poi_list.length > 0),
    probeUrl(`${ORIGIN}/service/poiTips?words=${encodeURIComponent(cityName + " 景点")}`, (j) => Array.isArray(j?.data?.tip_list)),
    probeUrl(walkUrl, (j) => Array.isArray(j?.data) && j.data.length > 0),
  ]);
  let mode = "offline";
  if (poiInfo.ok && route.ok) mode = "T0";
  else if (poiTips.ok || district.ok) mode = "T1a";
  const nextSteps = [];
  if (mode === "T0") nextSteps.push("站点检索与算路接口可用，按默认零浏览器流程运行即可");
  if (poiInfo.ok && !route.ok) nextSteps.push("POI 检索可用但算路被风控：可正常出坐标与地图；距离耗时可用外部路线数据（routes/--route-data 带来源）或显式加 --allow-estimate");
  if (!poiInfo.ok && (poiTips.ok || district.ok)) nextSteps.push("POI 主检索被风控但位置提示/行政区接口可用：脚本会自动降级 T1a（不返回照片与评论热度，照片留空并标注、跳过热度门限）");
  if (mode === "offline" || !route.ok) nextSteps.push("算路不可用时的取数法：优先用 web_search 查真实路线距离耗时附来源写入 routes / --route-data；只有显式传 --allow-estimate 才允许几何估算（满屏标「估算」）");
  if (!poiInfo.ok && !poiTips.ok) nextSteps.push("所有 POI 检索接口均不可用：用 web_search 查景点公开坐标（写清 coordSystem 与 coordSource）写入 --places-file 走官方脚本生成三件套与连线图");
  return {
    ok: mode === "T0", mode, city: cityName,
    channels: { district, poiInfo, poiTips, route },
    nextSteps,
    rules: ["全程零浏览器、免 Key、唯一域名 www.amap.com", "外部坐标模式 --places-file 下地图 embed/dir 与就近分组纯本地完成"],
  };
}

// ---- CLI ----
const argv = process.argv.slice(2);
// 宿主用软链挂载技能目录：import.meta.url 是 realpath，argv[1] 是软链路径，
// 直接字符串比较会不等 → CLI 静默退出、0 输出、exit 0（实测直路径 152B、软链 0B）。
// 必须把 argv[1] 也解析成 realpath 再比。
const isCli = (() => {
  if (!process.argv[1]) return false;
  try { return import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href; }
  catch { return false; }
})();
if (argv.length && isCli) {
  const [cmd, ...rest] = argv;
  const BOOL_FLAGS = new Set(["json", "allow-estimate"]);
  const flags = {};
  const pos = [];
  for (let i = 0; i < rest.length; i++) {
    if (rest[i].startsWith("--")) {
      const k = rest[i].slice(2);
      // 布尔开关不吃下一个 token，否则 --json 会吞掉后面的查询词
      flags[k] = BOOL_FLAGS.has(k) ? "1" : rest[++i];
    }
    else pos.push(rest[i]);
  }
  try {
    if (cmd === "doctor") {
      const d = await runDoctor(flags.city || "杭州");
      console.log(JSON.stringify(d, null, 2));
    } else if (cmd === "city") {
      console.log(JSON.stringify(await resolveCity(pos[0]), null, 2));
    } else if (cmd === "search") {
      // 支持批量："关键词@条数" 多个一次查完，免得 Agent 自写循环封装
      if (!pos.length) { console.error('用法：node amap.mjs search "关键词[@条数]" [...] --city 城市 [--json]'); process.exit(2); }
      const c = await resolveCity(flags.city || "杭州");
      const out = [];
      for (const spec of pos) {
        const [kw, lim] = String(spec).split("@");
        const list = await searchPois(kw, c.adcode, Number(lim || flags.limit || 10));
        if (flags.json) { out.push({ keyword: kw, results: list }); continue; }
        console.log(`### ${kw}`);
        for (const p of list) console.log(`${p.id}  ${p.name}  ${p.lng},${p.lat}  评分${p.rating ?? "-"} 评论${p.reviews}  ${p.address}`);
      }
      if (flags.json) console.log(JSON.stringify({ city: c.name, adcode: c.adcode, queries: out }, null, 2));
    } else if (cmd === "walk") {
      const [a, b] = pos.map((s) => { const [lng, lat] = s.split(","); return { lng, lat, name: s }; });
      console.log(JSON.stringify(await leg(a, b, "walk", { allowEstimate: flags["allow-estimate"] === "1" })));
    } else if (cmd === "leg") {
      // 多方式真实对照一条命令拿全：写内容层段推荐时不必再自写算路探针。
      // 支持批量："A>B" 多个一次查完（实测宿主里 Agent 为查两个返程站自写了内联封装）。
      const pairs = pos.length === 2 && !pos[0].includes(">") && !pos[1].includes(">")
        ? [[pos[0], pos[1]]]
        : pos.map((s) => s.split(">").map((x) => x.trim()));
      if (!pairs.length || pairs.some((p) => p.length !== 2 || !p[0] || !p[1])) {
        console.error('leg 用法：node amap.mjs leg <点A> <点B>，或批量 leg "A>B" "C>D" [--city 城市]');
        process.exit(2);
      }
      let cityCache = null;
      const point = async (s) => {
        if (/^-?\d+(\.\d+)?,-?\d+(\.\d+)?$/.test(s)) { const [lng, lat] = s.split(","); return { lng, lat, name: s }; }
        if (!cityCache) cityCache = await resolveCity(flags.city || "杭州");   // 只解析一次
        return await findPoi(s, cityCache.adcode);
      };
      const depart = normalizeDepart(flags.depart);
      const out = [];
      for (const [a, b] of pairs) {
        const rawFrom = await point(a);
        const rawTo = await point(b);
        // 与 trip/citywalk 同口径：走门点（出口→入口），否则大景区会差出数百米
        const ep = legEndpoints(rawFrom, rawTo);
        const from = ep.from, to = ep.to;
        const r = await legOptions(from, to, { dateTime: depart, pick: "fastest", ladder: parseLadder(flags["mode-ladder"]), allowEstimate: flags["allow-estimate"] === "1" || flags["allow-estimate"] === true });
        out.push({
          from: { name: rawFrom.name, id: rawFrom.id, lng: from.lng, lat: from.lat, center: [rawFrom.lng, rawFrom.lat] },
          to: { name: rawTo.name, id: rawTo.id, lng: to.lng, lat: to.lat, center: [rawTo.lng, rawTo.lat] },
          depart, straight: r.straight,
          adopted: { mode: r.mode, meters: r.meters, minutes: r.minutes, ...(r.estimated ? { estimated: true, source: r.source } : {}), ...(r.external ? { external: true, source: r.source } : {}) },
          alternatives: r.alternatives,
          contentKey: rawFrom.id && rawTo.id ? `${rawFrom.id}>${rawTo.id}` : null,
        });
      }
      // 单对保持原形状（既有调用方不变）；多对包一层，避免多个 JSON 拼在一起无法解析
      console.log(JSON.stringify(out.length === 1 ? out[0] : { depart, legs: out }, null, 2));
    } else if (cmd === "url") {
      const params = { ...flags };
      if (flags.markers) params.markers = flags.markers.split("|");
      console.log(embedUrl(pos[0], params, flags));
    } else {
      console.error("用法：node amap.mjs <doctor|city|search|walk|leg|url> ...\n  leg 示例：node amap.mjs leg 灵隐寺 曲院风荷 --city 杭州 --depart \"2026-12-19 09:00\"");
      process.exit(2);
    }
  } catch (e) {
    console.error(`失败：${e.message}`);
    process.exit(1);
  }
}