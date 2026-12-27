// 纯 Node 静态验收：内容层 schema ＋ HTML 静态断言。不启浏览器、无网络。
// 判据只有这一份：生成脚本末尾与 verify-render 都调它，避免各写一份导致口径漂移
// （实测宿主里 Agent 因浏览器崩溃自写过 offline-check.mjs 复刻这些规则）。
//
// 明确不覆盖（只有真浏览器能验）：底图瓦片真渲染、WebGL 上下文耗尽、横向溢出、
// 图片 naturalWidth。所以结论必须标「未验浏览器渲染」，不得冒充全量 PASS。
import { existsSync, readFileSync, realpathSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { mapCaptionText } from "./render.mjs";

export const NOT_VERIFIED = ["底图瓦片真渲染", "WebGL 上下文", "横向溢出", "图片 naturalWidth"];

// 高确定性站序/天序断言：写进内容层必然随重跑过期，保持 FAIL。
const VOLATILE = [
  [/Day\s*\d+/i, "Day N"],
  [/第\s*\d+\s*[天站]/, "第N天/第N站"],
  [/第[一二三四五六七八九十]+[天站]/, "第X天/第X站"],
];
// 高歧义通用词：可能是官方称号或地理事实，不是行程断言。
// 实测「第一批国家级夜间文化和旅游消费集聚区」被当违规，Agent 为过闸删掉「夜间」二字，
// 把官方称号改失真；「象征重庆公路的起点」同理。这类只报 WARN，绝不阻断过闸。
const AMBIGUOUS = [
  [/(上午|下午|傍晚|清晨|晚上|夜间|黄昏)/, "时段词"],
  [/(起点|终点|首站|末站|开头|收尾|压轴|后半段|前半段)/, "位置词"],
];
// 承接动词结构：隐含先后顺序的句式。词表拦不住「从宫殿与坛庙走到这里」这类语义型跨站参照，
// 这里扫的是句式结构而非景点名词，且只报 WARN 交人工/Agent 复核，不误伤「毗邻」这类静态空间描述。
const REL_DAY = /(次日|隔天|前一天|头一天|最后一天)/;   // 只在人文叙述里禁；planB 的「改约次日」是正当写法
const SEQUENCE = [
  /从[^，。]{1,20}走到(这里|此处)/, /看完[^，。]{1,20}接着/, /逛完[^，。]{1,20}去/,
  /离开[^，。]{1,20}后/, /(下一站|上一站)/, /再往[^，。]{1,12}走/,
];

const groupsOf = (data) => data?.dayPlans ? data.dayPlans.map((d) => d.points) : [data?.points || []];

// 收已解析对象，便于生成脚本在内存里直接调用；verify-render 读文件后传进来。
export function scanContent(j, data) {
  if (!j || typeof j !== "object") return { checked: false, issues: [], warns: [], arrowIssues: [] };
  const issues = [], warns = [], arrowIssues = [];
  const groups = groupsOf(data);
  const labels = groups.flat().map((p) => p.label || p.name);
  // 真实相邻有向边集合：内容层写 X→Y 时必须命中，否则是写反或臆造
  const edges = new Set();
  for (const g of groups) for (let i = 0; i < g.length - 1; i++) edges.add(`${g[i].label || g[i].name}→${g[i + 1].label || g[i + 1].name}`);
  // allowTime 只豁免 AMBIGUOUS 里的「时段词」（WARN 级）；位置词属 AMBIGUOUS 在所有已扫字段只 WARN。
  // VOLATILE（Day N/第N天站）在所有已扫字段判 FAIL；REL_DAY（次日等）按 allowRelDay 决定（bestTime 禁，清单等豁免）。
  // 本函数只判 issues/warns/arrowIssues（进 STATIC-FAIL 自检报告），不直接 process.exit；进程硬阻断在生成脚本门禁。
  const scan = (text, where, opts = false) => {
    const allowTime = opts === true || opts.allowTime === true;
    const allowRelDay = opts === true || opts.allowRelDay === true;
    if (typeof text !== "string") return;
    for (const [re, label] of VOLATILE) {
      if (re.test(text)) issues.push(where + " 含" + label + "：" + text.slice(0, 46) + "…");
    }
    for (const [re, label] of AMBIGUOUS) {
      if (allowTime && label === "时段词") continue;
      if (re.test(text)) warns.push(where + " 含" + label + "（可能是官方称号或地理事实，请复核是否行程断言）：" + text.slice(0, 46) + "…");
    }
    if (!allowRelDay && REL_DAY.test(text)) issues.push(where + " 含相对天数词：" + text.slice(0, 46) + "…");
    for (const re of SEQUENCE) {
      if (re.test(text)) warns.push(where + " 含承接句式（需复核是否写死顺序）：" + text.slice(0, 46) + "…");
    }
    if (labels.length) {
      for (const m of text.matchAll(/([^\s，。；：、（）()]{2,12})\s*(?:→|->)\s*([^\s，。；：、（）()]{2,12})/g)) {
        const a = labels.find((l) => m[1].includes(l) || l.includes(m[1]));
        const b = labels.find((l) => m[2].includes(l) || l.includes(m[2]));
        if (a && b && a !== b && !edges.has(`${a}→${b}`)) {
          arrowIssues.push(`${where}：写了「${a}→${b}」，但本次行程没有这条相邻边（实际顺序可能相反）`);
        }
      }
    }
  };
  scan(j.overview?.lead, "overview.lead");
  (j.overview?.points || []).forEach((b, i) => scan(b.text, "overview.points[" + i + "](" + b.label + ")"));
  Object.entries(j.points || {}).forEach(([id, p]) => { scan(p.why, id + ".why"); scan(p.intro, id + ".intro"); scan(p.bestTime, id + ".bestTime", { allowTime: true, allowRelDay: false }); });
  (j.planB || []).forEach((b, i) => { scan(b.when, `planB[${i}].when`, true); scan(b.swap, `planB[${i}].swap`, true); scan(b.why, `planB[${i}].why`, true); });
  (j.meals || []).forEach((m, i) => scan(m.text, `meals[${i}].text`, true));
  (j.lodging || []).forEach((l, i) => scan(l.why, `lodging[${i}].why`, true));
  (j.returnTrip || []).forEach((r, i) => scan(r.note, `returnTrip[${i}].note`, true));
  (j.checklist || []).forEach((c, i) => scan(c.text, `checklist[${i}].text`, true));
  return { checked: true, issues, warns, arrowIssues };
}

export function scanContentFile(file, data) {
  if (!file || !existsSync(file)) return { checked: false, issues: [], warns: [], arrowIssues: [] };
  return scanContent(JSON.parse(readFileSync(file, "utf8")), data);
}

const adjacentKeysFromData = (data) => {
  const out = new Set();
  const addFromPoints = (pts) => {
    for (let i = 0; pts && i < pts.length - 1; i++) if (pts[i]?.id && pts[i + 1]?.id) out.add(`${pts[i].id}>${pts[i + 1].id}`);
  };
  for (const dp of data?.dayPlans || []) addFromPoints(dp?.points);
  addFromPoints(data?.points);
  return out;
};

// 单扫内容层（不读 html/md）：与终跑 staticReport 的内容层判据同源，
// 额外在传入 data.json 时补查孤儿 legs 键（与 staticHtmlCheck 同文案），不虚构新的 FAIL 规则。
export function contentOnlyReport(j, data = null) {
  const sc = scanContent(j, data);
  const issues = [...sc.issues];
  const notes = [];
  let arrowChecked = false;
  if (data) {
    const adj = adjacentKeysFromData(data);
    if (adj.size) {
      arrowChecked = true;
      const orphans = [...new Set([...Object.keys(j?.legs || {}).filter((k) => !adj.has(k)), ...(data.orphanLegKeys || [])])];
      if (orphans.length) issues.push("孤儿推荐键（内容层写了非相邻段，静默失效）：" + orphans.join("、"));
    }
  }
  if (!arrowChecked) notes.push("未传有效 data.json：已跳过 X→Y 相邻边与孤儿 legs 键校验（同时传产物 data.json 可一并检查）");
  for (const [k, r] of Object.entries(j?.legs || {})) {
    if (!r || typeof r !== "object") continue;
    if (r.mode && !["walk", "ride", "bus", "car", "motor"].includes(r.mode)) {
      notes.push(`legs["${k}"] 的 mode「${r.mode}」非 walk/ride/bus/car/motor：生成脚本会回落按距离自动选（不判 FAIL）`);
    } else if (r.mode && !String(r.reason || "").trim()) {
      notes.push(`legs["${k}"] 填了 mode 但 reason 为空：生成脚本按「按距离」处理、不标推荐（日志告警，不判 FAIL）`);
    }
    if (r.forbidModes != null && !Array.isArray(r.forbidModes)) notes.push(`legs["${k}"] 的 forbidModes 应为数组（如 ["ride"]），非数组将被忽略`);
  }
  const ok = issues.length === 0 && sc.arrowIssues.length === 0;
  return { ok, issues, arrowIssues: sc.arrowIssues, warns: sc.warns, notes, checked: sc.checked, arrowChecked };
}

// HTML 属性里的 & 被转义成 &amp;，不解码会把「缺 platform=pc」误报出来（实测南京产物即如此）。
const unesc = (s) => String(s).replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'");

// 地图连线说明与官方标签措辞一致性（HTML 去标签文本与 Markdown 共用一套判据）
function wordingIssues(txt, data) {
  const out = [];
  if (!data) return out;
  const hasSchematic = (Array.isArray(data.dayMaps) && data.dayMaps.some((m) => m?.schematic)) || data.mapSchematic === true;
  if (hasSchematic) {
    // 必须匹配完整图注句：boundary 总括句本身也含「示意连线」四字，只查子串会永远漏检（实测假阳性）
    if (!txt.includes(mapCaptionText({ schematic: true }))) out.push("地图含步行示意连线，但缺与地图一致的「示意连线」图注句");
    if (txt.includes("蓝线为连续步行路径")) out.push("地图含步行示意连线，仍残留「蓝线为连续步行路径」绝对化表述");
  }
  const pts = Array.isArray(data.dayPlans) ? data.dayPlans.flatMap((d) => d.points || []) : (data.points || []);
  if (pts.length && pts.every((p) => !(p.officialTags || []).length) && txt.includes("结合官方标签")) {
    out.push("未取官方标签（officialTags 全空），正文不得写「结合官方标签」");
  }
  return out;
}

// HTML 静态断言。池化地图用 data-src，总览图用 src，两者都要数。
export function staticHtmlCheck(html, j, data) {
  const issues = [];
  const text = html.replace(/<script[\s\S]*?<\/script>/g, "").replace(/<style[\s\S]*?<\/style>/g, "").replace(/<[^>]+>/g, " ");
  const cli = [...new Set([...text.matchAll(/--[a-z][a-z0-9-]{2,}/g)].map((m) => m[0]))];
  if (cli.length) issues.push("面向用户的正文出现 CLI 参数：" + cli.join("、"));
  const imgs = [...html.matchAll(/<img[^>]+src="([^"]+)"/g)].map((m) => unesc(m[1]));
  const badImg = imgs.filter((u) => !u.startsWith("https://") || u.includes("??"));
  if (badImg.length) issues.push("图片 URL 非 https 或含双问号：" + badImg.length + " 个");
  const frames = [...html.matchAll(/<iframe[^>]+(?:data-src|src)="([^"]+)"/g)].map((m) => unesc(m[1]));
  const expectMaps = data?.dayMaps ? data.dayMaps.length + 1 : 1;
  if (frames.length !== expectMaps) issues.push(`地图数 ${frames.length} ≠ 应有 ${expectMaps}`);
  if (frames.some((u) => u.includes("??"))) issues.push("地图 URL 含双问号");
  if (frames.some((u) => !/[?&]platform=pc/.test(u))) issues.push("地图 URL 缺 platform=pc（移动端会被跳走）");
  if (/评分|评价数/.test(text)) issues.push("正文残留评分/评价数（红线：不展示评分）");
  // 模板漏字会把 undefined/NaN 直接印给用户（实测苏州 md 出现「住undefined一带」）。
  if (/\bundefined\b|\bNaN\b/.test(text)) issues.push("正文出现 undefined/NaN（模板字段漏回落）");
  const tagMax = data?.tagMax ?? 4;
  // 只能数「渲染出来的」标签：内容层存全量，脚本按 tagMax 兜底截断。
  // 数内容层数组会把正常产物误报成超限（实测杭州样例 7 个点全被误报）。
  const rows = [...html.matchAll(/<p class="tags official">([\s\S]*?)<\/p>/g)].map((m) => (m[1].match(/<span/g) || []).length - 1);
  const over = rows.filter((n) => n > tagMax);
  if (over.length) issues.push("渲染出的官方标签超上限 " + tagMax + "：" + over.join("、"));
  for (const [key, arr, id] of [["meals", j?.meals, "meals"], ["lodging", j?.lodging, "lodging"], ["returnTrip", j?.returnTrip, "return"], ["checklist", j?.checklist, "checklist"], ["planB", j?.planB, "planb"], ["budget", j?.budget, "budget"]]) {
    if ((arr || []).length && !new RegExp(`id="${id}"`).test(html)) issues.push(`内容层给了 ${key} 但页面没有对应区块`);
  }
  if (j?.cityTransit?.lines?.length && !/id="transit"/.test(html)) issues.push("内容层给了 cityTransit 但页面没有对应区块");
  // 孤儿推荐键：内容层写了本次并不相邻的段，页面不会展示，属静默失效
  if ((data?.orphanLegKeys || []).length) issues.push("孤儿推荐键（内容层写了非相邻段，静默失效）：" + data.orphanLegKeys.join("、"));
  const groups = groupsOf(data);
  const tables = (html.match(/<table/g) || []).length;
  if (tables < groups.length) issues.push(`时间轴表 ${tables} 张 < 分组 ${groups.length} 个`);
  for (const s of wordingIssues(unesc(text), data)) issues.push(s);
  return { issues, imgs: imgs.length, frames: frames.length, tables };
}

// Markdown 结构断言：实测曾因 md[0] 写死下标把一级 # 标题整行覆盖，
// 且兜底导语只赋给 overview.lead 没回填 md，导致「行程简介」下空白。静态档必须能抓这两类。
export function staticMdCheck(md, j = null, data = null) {
  const issues = [];
  if (!/^# \S/m.test(md)) issues.push("Markdown 缺一级 # 标题");
  if (/\bundefined\b|\bNaN\b/.test(md)) issues.push("Markdown 出现 undefined/NaN（模板字段漏回落）");
  if (!/^> .*段间合计/m.test(md)) issues.push("Markdown 缺抬头统计行（应含「段间合计」）");
  const m = md.match(/## 行程简介\s*\n+([\s\S]*?)(?:\n## |\n# |$)/);
  if (m && !m[1].trim()) issues.push("Markdown「行程简介」下为空（兜底导语未回填）");
  // 与 staticHtmlCheck 同口径：内容层给了区块，md 就必须有对应二级标题（防漏渲染）
  const BLOCKS = [["meals", "吃在当地"], ["lodging", "住哪个片区"], ["returnTrip", "返程怎么留时间"], ["checklist", "行前清单"], ["planB", "弹性 B 计划"], ["budget", "预算参考"]];
  for (const [key, title] of BLOCKS) {
    if ((j?.[key] || []).length && !md.includes("## " + title)) issues.push(`内容层给了 ${key} 但 Markdown 缺「${title}」区块`);
  }
  if (j?.cityTransit?.lines?.length && !md.includes("## 地铁与接驳")) issues.push("内容层给了 cityTransit 但 Markdown 缺「地铁与接驳」区块");
  const hasTiming = data?.timing?.length || data?.dayPlans?.length || data?.points?.length;
  if (hasTiming) {
    if (!md.includes("| 时段 | 站点 / 用餐 | 建议停留 |")) issues.push("Markdown 缺时间轴表（时段/站点/建议停留）");
    if (!md.includes("当日体力")) issues.push("Markdown 缺「当日体力」行");
  }
  return issues.concat(wordingIssues(md, data));
}

// 产物结构摘要：Agent 实测会自己 dump data.json 的 TOPKEYS / dayPlan keys / orphanLegKeys，
// 这里一次给全，省掉那几轮往返。
export function structureSummary(data) {
  const groups = data?.dayPlans ? data.dayPlans.map((d) => d.points) : [data?.points || []];
  const legs = data?.dayPlans ? data.dayPlans.flatMap((d) => d.legs || []) : (data?.legs || []);
  const byMode = {};
  for (const l of legs) { const m = l.recommend?.mode || l.mode || "unknown"; byMode[m] = (byMode[m] || 0) + (l.meters || 0); }
  return {
    topKeys: Object.keys(data || {}),
    days: groups.length,
    pointsPerDay: groups.map((g) => g.length),
    legsPerDay: data?.dayPlans ? data.dayPlans.map((d) => (d.legs || []).length) : [legs.length],
    totalMeters: data?.totalMeters ?? null,
    totalMinutes: data?.totalMinutes ?? null,
    metersByMode: byMode,
    planCost: data?.planCost ?? null,
    endClocks: (data?.timing || []).map((t) => t.endClock ?? null),
    conflicts: (data?.conflicts || []).length,
    orphanLegKeys: data?.orphanLegKeys || [],
    dropped: data?.dropped || [],
  };
}

// 软提示：只报事实＋温和建议，不阻断、不删点。
// 文案刻意不诱导删远点——远郊大景区长车程是真实地理事实（丽江古城→玉龙雪山 30km/1.5h）。
export function softNotes(data) {
  const notes = [];
  for (const t of data?.transfers || []) {
    if ((t.minutes || 0) > 60) {
      const label = { walk: "步行", ride: "骑行", bus: "公交/地铁", car: "驾车", motor: "摩托车" }[t.mode] || t.mode || "通行";
      notes.push(`跨天${label}约 ${t.minutes} 分钟偏长${t.mode === "walk" ? "（该段公交/地铁无方案，已回落步行，实际应改乘车）" : ""}：若目的地是远郊景区属正常，请在行程里提示预留早起与交通时间；只有该远点并非必须时才考虑调整。`);
    }
  }
  // 单日 citywalk 的 data 没有 dayPlans，只有顶层 points/legs——不兼容就永远收不到软提示
  const groups = data?.dayPlans ? data.dayPlans : (data?.points ? [{ day: 1, points: data.points, legs: data.legs || [] }] : []);
  for (const dp of groups) {
    let walk = 0;
    for (const l of dp.legs || []) {
      const use = l.recommend?.mode || l.mode;
      const a = (l.alternatives || []).find((x) => x.mode === use);
      const m = a ? a.meters : (l.meters || 0);
      if (use === "walk" && !l.modeLabel) {
        walk += m;
        if (m > 2200) {
          const faster = (l.alternatives || []).filter((x) => x.mode !== "walk" && x.minutes != null).sort((x, y) => x.minutes - y.minutes)[0];
          notes.push(`Day${dp.day} ${l.from.label || l.from.name}→${l.to.label || l.to.name} 步行 ${(m / 1000).toFixed(1)}km${faster ? `，${faster.mode} 仅 ${faster.minutes} 分钟` : ""}：值得在 legs 里写推荐，别让读者默认暴走。`);
        }
      }
    }
    if (walk > 12000) notes.push(`Day${dp.day} 段间步行合计 ${(walk / 1000).toFixed(1)}km（约 ${Math.round(walk * 1.4)} 步）：建议把其中长段改成公交/打车/骑行推荐。`);
  }
  return notes;
}

// 生成脚本末尾调用：只报事实与结论，不阻断产出（阻断由内容层门禁负责）。
export function staticReport(html, j, data, md = null) {
  const sc = scanContent(j, data);
  const hc = staticHtmlCheck(html, j, data);
  const issues = [...sc.issues, ...sc.arrowIssues, ...hc.issues, ...(md == null ? [] : staticMdCheck(md, j, data))];
  return { ok: issues.length === 0, issues, warns: sc.warns, checked: sc.checked, counts: hc, notVerified: NOT_VERIFIED };
}

// CLI 两种用法：
//   node scripts/static-check.mjs <html文件> <data.json> [content.json] [--md <md文件>]
//   node scripts/static-check.mjs --content <content.json> [data.json]
// 供 Agent 不 import 内部模块也能单独验收；STATIC-OK 退出 0，STATIC-FAIL 退出 1，用法/文件错误退出 2。
const isCli = (() => {
  if (!process.argv[1]) return false;
  try { return import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href; } catch { return false; }
})();
if (isCli) {
  const USAGE = "用法：node static-check.mjs <html文件> <data.json> [content.json] [--md <md文件>]  或  node static-check.mjs --content <content.json> [data.json]";
  const a = process.argv.slice(2);
  const mi = a.indexOf("--md"), ci = a.indexOf("--content");
  const mdPath = mi >= 0 ? a[mi + 1] : null;
  const contentOnlyPath = ci >= 0 ? a[ci + 1] : null;
  if ((mi >= 0 && (!mdPath || mdPath.startsWith("--"))) || (ci >= 0 && (!contentOnlyPath || contentOnlyPath.startsWith("--")))) {
    console.error(USAGE);
    process.exit(2);
  }
  const skip = new Set([...(mi >= 0 ? [mi, mi + 1] : []), ...(ci >= 0 ? [ci, ci + 1] : [])]);
  const pos = a.filter((_, idx) => !skip.has(idx));
  if (ci >= 0) {
    if (mi >= 0 || pos.length > 1) {
      console.error("--content 单扫模式不要再传位置 html 参数或 --md（可选位置参数仅 1 个 data.json）：\n" + USAGE);
      process.exit(2);
    }
    try {
      const j = JSON.parse(readFileSync(contentOnlyPath, "utf8"));
      const data = pos[0] ? JSON.parse(readFileSync(pos[0], "utf8")) : null;
      const r = contentOnlyReport(j, data);
      console.log(JSON.stringify({ ok: r.ok, verdict: r.ok ? "STATIC-OK" : "STATIC-FAIL", scope: "content", issues: r.issues, arrowIssues: r.arrowIssues, warns: r.warns, notes: r.notes, arrowChecked: r.arrowChecked }, null, 2));
      process.exit(r.ok ? 0 : 1);
    } catch (e) {
      console.error("内容层自检执行失败：" + e.message);
      process.exit(2);
    }
  }
  const [htmlPath, dataPath, contentPath] = pos;
  if (!htmlPath || !dataPath) {
    console.error(USAGE);
    process.exit(2);
  }
  try {
    const html = readFileSync(htmlPath, "utf8");
    const data = JSON.parse(readFileSync(dataPath, "utf8"));
    const j = contentPath ? JSON.parse(readFileSync(contentPath, "utf8")) : null;
    const md = mdPath ? readFileSync(mdPath, "utf8") : null;
    const r = staticReport(html, j, data, md);
    console.log(JSON.stringify({ ok: r.ok, verdict: r.ok ? "STATIC-OK" : "STATIC-FAIL", issues: r.issues, warns: r.warns, counts: r.counts }, null, 2));
    process.exit(r.ok ? 0 : 1);
  } catch (e) {
    console.error("自检执行失败：" + e.message);
    process.exit(2);
  }
}
