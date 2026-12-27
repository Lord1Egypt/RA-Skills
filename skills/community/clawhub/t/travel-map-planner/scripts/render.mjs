// 共享渲染层：目录、总览图、站点元信息条、时间轴、餐饮/住宿/返程/清单/B计划/预算。
// 只渲染内容层给出的事实，缺字段就不出区块——脚本不编造景区规则。
import { embedUrl, fmtDistance, fmtDuration, POINT_MAX, haversine, MODE_LABEL } from "./amap.mjs";

const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

export const RENDER_CSS = `
.toc{position:sticky;top:0;z-index:20;background:rgba(246,244,239,.94);backdrop-filter:blur(6px);
  border-bottom:1px solid var(--line);margin:0 -24px 18px;padding:9px 24px;display:flex;gap:6px;flex-wrap:wrap}
.toc a{font-size:12.5px;color:var(--green);border:1px solid var(--line);background:var(--card);
  border-radius:999px;padding:4px 11px;white-space:nowrap}
.toc a:hover{border-color:var(--green)}
@media (max-width:640px){
  .toc{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;scrollbar-width:none}
  .toc::-webkit-scrollbar{display:none}
}
.ovwrap{margin:0 0 22px}
.ovmap{margin:0}
.ovwrap .cap{font-size:12px;color:var(--muted);margin:7px 0 0}
.stopmeta{display:flex;flex-wrap:wrap;gap:6px;margin:9px 0 0}
.stopmeta span{font-size:11.5px;color:#4a5348;background:#eef1ea;border:1px solid #dfe4d9;
  border-radius:6px;padding:3px 8px}
.stopmeta span.warn{color:#8a3b1e;background:#fbeee6;border-color:#f0d9c9}
.nearby{font-size:13px;color:var(--muted);margin:8px 0 0;padding:8px 11px;background:#f2f1ea;border-radius:8px}
.nearby b{color:var(--green);font-weight:600}
.cons{margin:10px 0 0;padding:0;list-style:none;border-top:1px dashed var(--line)}
.cons li{font-size:13px;line-height:1.75;color:#3c453a;padding:7px 0;border-bottom:1px dashed var(--line)}
.cons .k{display:inline-block;font-size:11px;color:#fff;background:var(--green);border-radius:4px;
  padding:1px 6px;margin-right:7px;vertical-align:1px}
.cons .k.hard{background:var(--ochre)}
.cons .ck{color:#9aa093;font-size:11.5px;margin-left:8px}
.blk .ck{margin-left:8px}
.blk .ck::before{content:"· ";color:#c9cec4}
.tl{margin:14px 0 0;border:1px solid var(--line);border-radius:10px;background:var(--card);overflow:hidden}
.tl table{width:100%;border-collapse:collapse;font-size:13px}
.tl th,.tl td{padding:7px 11px;text-align:left;border-bottom:1px solid var(--line)}
.tl th{font-size:11.5px;color:var(--muted);font-weight:600;background:#f2f1ea}
.tl tr:last-child td{border-bottom:0}
.tl td.t{font-family:"Songti SC","Noto Serif SC",serif;color:var(--green);white-space:nowrap}
.tl tr.bad td{background:#fbeee6}
.tl tr.meal td{background:#f4f2ea;color:#6d7268}
.tl .cf{color:#8a3b1e;font-size:12px}
.load{margin:10px 0 0;font-size:13px;color:#3c453a;padding:10px 13px;background:#eef1ea;border-radius:8px}
.load b{color:var(--ochre);font-family:"Songti SC","Noto Serif SC",serif}
.blk{margin:34px 0 0}
.blk h2{font-family:"Songti SC","Noto Serif SC",serif;font-size:21px;margin:0 0 14px;
  padding-bottom:10px;border-bottom:2px solid var(--line)}
.blk ul{margin:0;padding:0;list-style:none}
.blk li{font-size:14px;line-height:1.85;color:#33382f;padding:9px 0;border-bottom:1px dashed var(--line)}
.blk li:last-child{border-bottom:0}
.blk .sub{color:var(--muted);font-size:12.5px}
.ck-list li{display:flex;gap:9px;align-items:flex-start}
.ck-list input{margin-top:5px;accent-color:var(--green);flex:0 0 auto}
.budget table{width:100%;border-collapse:collapse;font-size:13.5px}
.budget th,.budget td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:left}
.budget th{font-size:11.5px;color:var(--muted);background:#f2f1ea}
.src{font-size:11.5px;color:#9aa093}
.src a{color:#7d8a78}
@media print{
  .toc{display:none}
  [data-pool-frame]{display:none}
  .mapnote{display:block !important}
  body{background:#fff}
  .blk li,.cons li{break-inside:avoid}
}
.mapcap{font-size:12px;color:var(--muted);margin:7px 0 0;line-height:1.7}
.mapnote{display:none;font-size:12.5px;color:var(--muted);padding:10px 12px;background:#f2f1ea;border-radius:8px}
`;

export function tocHtml(items) {
  const use = items.filter((i) => i.show !== false);
  if (use.length < 3) return "";
  return `<nav class="toc">${use.map((i) => `<a href="#${esc(i.id)}">${esc(i.label)}</a>`).join("")}</nav>`;
}

// 全局总览图：marker 形态免 Key，服务端硬截断 10 点，超出取等距代表点并如实说明。
export function overviewMapHtml(points, flags = {}, label = "全程点位总览") {
  if (!points.length) return "";
  let use = points;
  let note = "";
  if (points.length > POINT_MAX) {
    const step = (points.length - 1) / (POINT_MAX - 1);
    use = Array.from({ length: POINT_MAX }, (_, i) => points[Math.round(i * step)]);
    note = `共 ${points.length} 个点，总览图按服务端上限示意 ${POINT_MAX} 个代表点；完整点位见各日地图。`;
  }
  // 不传 simple：多点默认展示右侧地点列表（名称＋区县标签＋地址），读者一眼看清有哪些点。
  // 侧栏档要求容器宽≥600 且高>340，故高度取 420；窄容器由嵌入页自动降级为底部横排条。
  const url = embedUrl("marker", { markers: use, name: label, list: "right" }, flags);
  // 高度按点数自适应，让列表一屏看全；下限 380 保证仍落在「侧栏档」（宽≥600 且高>340）
  const h = Math.max(380, Math.min(560, 96 + use.length * 60));
  // 与各日地图同一套池标记：data-src + 占位，交给页面底部的视口调度统一挂载/摘除
  return `<div class="ovwrap">
    <figure class="map ovmap pool-frame" data-pool-frame style="height:${h}px">
      <div class="pool-placeholder">滚动到此处加载总览图…</div>
      <iframe data-src="${esc(url)}" loading="lazy" height="${h}" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" title="${esc(label)}"></iframe>
    </figure>
    <p class="cap">${esc(label)}${note ? " " + esc(note) : ""}</p>
  </div>
  <p class="mapnote">打印/弱网模式：总览与各日地图为交互嵌入，离线时请按下方时间轴与逐段距离表出行。</p>`;
}

// 估算段的展示口径：方式名后缀「(估算)」，距离/时长前加「约」，与实测区分且不含 CLI 符号
export const legIsEstimated = (l, mode) => {
  if (!l) return false;
  const m = mode || l.recommend?.mode || l.mode;
  const alt = (l.alternatives || []).find((x) => x.mode === m);
  return !!(alt ? alt.estimated : l.estimated);
};
export const legModeLabel = (l, mode) => {
  // modeLabel 是内容层对该段主方式的显式核验标注（如轮渡段，算路把船段并进了步行数值）；
  // 只作用于主段对象，备选对照方式（传 alt 对象）仍用自己的 mode 标签。
  const main = mode == null || mode === (l?.recommend?.mode || l?.mode);
  const base = (main && l?.modeLabel ? String(l.modeLabel) : null) || MODE_LABEL[mode || l?.recommend?.mode || l?.mode] || "方式待定";
  return `${base}${legIsEstimated(l, mode) ? "(估算)" : ""}`;
};

const KNOWN_FORBID_MODES = new Set(["walk", "ride", "bus", "car", "motor"]);
const normModes = (arr) => (Array.isArray(arr) ? arr : []).map((m) => (m === "bike" ? "ride" : m)).filter((m) => KNOWN_FORBID_MODES.has(m));

// 段级现实禁行方式集合：legs[key].forbidModes 显式指定 + 起终点 kind:"vehicle" 约束的 forbidModes/分句文本判禁。
// 文本判禁按分句切（标点与「但」断开），且先剔除「非机动车」再判「机动车」——
// 防「禁止非机动车」子串误杀汽车、防「禁带火种，湖边可骑车」跨句误杀骑行。
export function legForbidModes(l, extraModes) {
  const out = new Set(normModes(extraModes || l?.forbidModes));
  for (const p of [l?.from, l?.to]) {
    for (const c of p?.constraints || []) {
      if (c?.kind !== "vehicle") continue;
      for (const m of normModes(c.forbidModes)) out.add(m);
      for (const s of String(c.text || "").split(/[。；;，,！!？?\n]+|但/)) {
        if (!s.includes("禁")) continue;
        if (/非机动车|自行车|骑行|单车/.test(s)) out.add("ride");
        if (s.replace(/非机动车/g, "").includes("机动车")) { out.add("car"); out.add("motor"); }
        if (s.includes("禁摩")) out.add("motor");
      }
    }
  }
  return out;
}

// 卡片/对照表里的「其它方式」：排除当前采用方式，并过滤现实禁行方式（如全岛禁自行车还推骑行）。
export function otherLegAlternatives(l) {
  const useMode = l?.recommend?.mode || l?.mode;
  const forbid = legForbidModes(l);
  return (l?.alternatives || []).filter((x) => x.mode !== useMode && !forbid.has(x.mode));
}
export const estPrefix = (l, mode) => (legIsEstimated(l, mode) ? "约 " : "");

// 地图说明唯一事实源：boundary 总括句、HTML 图注、md 图注共用，避免 schematic 分支三处各写一套打架。
export function mapCaptionText(map) {
  return map?.schematic
    ? "示意连线：按站序用步行路径串起各点。当日实际含公交/地铁段，公交嵌入图不把途经点纳入路径规划且用实时时刻，故不用它画主图；真实方式与耗时见下方逐段表。"
    : "";
}
export function mapBoundaryLine(maps = []) {
  const list = (maps || []).filter(Boolean);
  if (list.length && list.every((m) => m.kind === "place")) return "地图标注站点位置（单点形态无路线连线）。";
  if (list.some((m) => m.schematic)) return "路线图按当日主导方式算路（徽标 起 / 经1…经N / 终 与站点列表对应）；主导方式为公交/地铁且含途经点时，主图改用步行示意连线并在图下注「示意连线」，逐段真实方式与耗时以站点列表为准。";
  if (list.length && list.every((m) => m.mode === "walk" && !m.schematic && m.kind !== "place")) return "路线图以步行路径串起站点，徽标 起 / 经1…经N / 终 与站点列表逐一对应。";
  return "路线图按当日累计里程最大的主导方式算路，徽标 起 / 经1…经N / 终 与站点列表逐一对应；混合方式下逐段真实方式与耗时以站点列表为准。";
}

// 标签上限不能硬取前 N：那样会把 bestTime/why 正在引用的标签截掉（实测雷峰塔「夜景」被丢）。
// 判据来自数据自身的引用关系——被本文引用的标签优先，其余按内容层给的顺序补齐。
export function curateTags(p, max = 4) {
  const tags = p.officialTags || [];
  if (tags.length <= max) return tags;
  const text = `${p.bestTime || ""} ${p.why || ""} ${p.intro || ""}`;
  const cited = tags.filter((t) => text.includes(t));
  const rest = tags.filter((t) => !cited.includes(t));
  return [...cited, ...rest].slice(0, max);
}

export const KIND_LABEL = { entry: "进出口", closed: "闭馆", booking: "预约", cutoff: "停止入园", fee: "费用", schedule: "时段", vehicle: "通行" };
const HARD_KINDS = new Set(["entry", "closed", "cutoff", "vehicle"]);

export function metaBarHtml(p) {
  const chips = [];
  if (p.stayMinutes) chips.push(`建议停留 ${fmtDuration(Number(p.stayMinutes))}`);
  if (p.closeToPrev != null) chips.push(`距上一站仅 ${p.closeToPrev}m·可连着逛`);
  const cs = p.constraints || [];
  const pick = (k) => cs.find((c) => c.kind === k);
  const bk = pick("booking");
  if (bk) chips.push(bk.days ? `需预约·提前${bk.days}天` : "需预约");
  const cl = pick("closed");
  if (cl) chips.push(cl.weekdays ? `闭馆:${cl.weekdays.map((d) => ["周日", "周一", "周二", "周三", "周四", "周五", "周六"][d]).join("/")}` : "有闭馆日");
  const cut = pick("cutoff");
  if (cut && cut.time) chips.push(`${cut.time} 停止入园`);
  const en = pick("entry");
  // 只有约束真表明单向时才打「单向游览」；否则只标「进出口」，不凭空给读者加限制。
  if (en) chips.push(en.oneWay === true || /单向|不可折返|不走回头/.test(en.text || "") ? "单向游览" : "进出口");
  const fee = pick("fee");
  if (fee && fee.amount) chips.push(fee.amount);
  if (!chips.length) return "";
  return `<div class="stopmeta">${chips.map((c) => `<span>${esc(c)}</span>`).join("")}</div>`;
}

function srcSpan(sources, checkedAt) {
  if (!sources || !sources.length) return checkedAt ? `<span class="ck">核验 ${esc(checkedAt)}</span>` : "";
  const links = sources.map((s) => s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.title || s.url)}</a>` : esc(s.title || "")).join(" · ");
  return `<span class="ck">${links}${checkedAt ? ` · 核验 ${esc(checkedAt)}` : ""}</span>`;
}

export function constraintsHtml(p) {
  const cs = p.constraints || [];
  if (!cs.length) return "";
  return `<ul class="cons">${cs.map((c) => `<li><span class="k${HARD_KINDS.has(c.kind) ? " hard" : ""}">${esc(KIND_LABEL[c.kind] || c.kind)}</span>${esc(c.text)}${srcSpan(c.source ? [c.source] : c.sources, c.checkedAt)}</li>`).join("")}</ul>`;
}

export function timelineHtml(tl, load) {
  if (!tl || !tl.rows.length) return "";
  const rows = tl.rows.map((r) => `<tr${r.conflicts.length ? ' class="bad"' : ""}${r.kind === "meal" ? ' class="meal"' : ""}>
      <td class="t">${esc(r.arrive)}–${esc(r.leave)}</td>
      <td>${r.kind === "meal" ? "🍜 " : ""}${esc(r.label)}${r.conflicts.length ? `<div class="cf">⚠ ${esc(r.conflicts.join("；"))}</div>` : ""}</td>
      <td>${fmtDuration(r.stayMinutes)}</td>
    </tr>`).join("");
  let loadLine = "";
  if (load) {
    const parts = [`步行段 ${esc(fmtDistance(load.walkLegMeters))}`];
    if (load.insideEstimated) parts.push(`景区内部约 ${esc(fmtDistance(load.insideMeters))}`);
    const other = [];
    if (load.rideMeters) other.push(`骑行 ${esc(fmtDistance(load.rideMeters))}`);
    if (load.transitMeters) other.push(`公交/地铁 ${esc(fmtDistance(load.transitMeters))}`);
    if (load.driveMeters) other.push(`驾车 ${esc(fmtDistance(load.driveMeters))}`);
    loadLine = `<p class="load">当日体力：${parts.join(" ＋ ")} ＝ 步行 <b>${esc(fmtDistance(load.walkTotal))}</b>，${load.insideEstimated
      ? `约 <b>${(Math.round(load.steps*0.88/1000)*1000).toLocaleString("en-US")}–${(Math.round(load.steps*1.12/1000)*1000).toLocaleString("en-US")}</b> 步`
      : `段间至少约 <b>${(Math.floor(load.steps/1000)*1000).toLocaleString("en-US")}</b> 步（未计景区内部，实际会明显更多）`}。${other.length ? `另有不产生步行的 ${other.join(" · ")}。` : ""}含游览${load.mealMinutes ? "与用餐" : ""}共约 ${esc(fmtDuration(load.totalMinutes))}${
      tl.endClock ? `，预计 ${esc(tl.endClock)} 收尾` : ""}${load.estimated ? "（含估算通行段）" : ""}。</p>`;
  }
  const over = tl.overloaded ? `<p class="load load-note">节奏提示：本日含游览与用餐累计约 <b>${tl.overloaded.hours} 小时</b>（${tl.overloaded.capHours} 小时以上偏满），建议按体力精简 1 站。</p>` : "";
  return `<div class="tl"><table><thead><tr><th>时段</th><th>站点 / 用餐</th><th>建议停留</th></tr></thead><tbody>${rows}</tbody></table></div>${loadLine}${over}`;
}

const listBlock = (id, title, items, render) => {
  if (!items || !items.length) return "";
  return `<section class="blk" id="${esc(id)}"><h2>${esc(title)}</h2><ul>${items.map(render).join("")}</ul></section>`;
};

export function mealsHtml(meals) {
  return listBlock("meals", "吃在当地", meals, (m) =>
    `<li><b>${esc(m.slot || "正餐")}</b> · ${esc(m.text)}${m.area ? ` <span class="sub">${esc(m.area)}</span>` : ""}${srcSpan(m.source ? [m.source] : m.sources, m.checkedAt)}</li>`);
}

export function lodgingHtml(lodging) {
  return listBlock("lodging", "住哪个片区", lodging, (l) =>
    `<li><b>${esc(l.area)}</b> · ${esc(l.why)}${srcSpan(l.source ? [l.source] : l.sources, l.checkedAt)}</li>`);
}

export function returnHtml(ret) {
  if (!ret || !ret.length) return "";
  return listBlock("return", "返程怎么留时间", ret, (r) =>
    `<li><b>${esc(r.to)}</b> · ${esc(r.mode || "")} 约 ${esc(r.minutes ? fmtDuration(Number(r.minutes)) : "—")}${r.note ? ` · ${esc(r.note)}` : ""}${srcSpan(r.source ? [r.source] : r.sources, r.checkedAt)}</li>`);
}

export function checklistHtml(items) {
  if (!items || !items.length) return "";
  return `<section class="blk" id="checklist"><h2>行前清单</h2><ul class="ck-list">${
    items.map((c) => `<li><input type="checkbox"><span>${esc(c.text)}${srcSpan(c.source ? [c.source] : c.sources, c.checkedAt)}</span></li>`).join("")}</ul></section>`;
}

export function planBHtml(items) {
  return listBlock("planb", "弹性 B 计划", items, (b) =>
    `<li><b>${esc(b.when)}</b> → ${esc(b.swap)}${b.why ? ` <span class="sub">${esc(b.why)}</span>` : ""}</li>`);
}

export function budgetHtml(rows) {
  if (!rows || !rows.length) return "";
  const total = rows.reduce((s, r) => ({ low: s.low + (Number(r.low) || 0), high: s.high + (Number(r.high) || 0) }), { low: 0, high: 0 });
  return `<section class="blk budget" id="budget"><h2>预算参考（人均）</h2>
    <table><thead><tr><th>项目</th><th>区间</th><th>口径</th></tr></thead><tbody>${
      rows.map((r) => `<tr><td>${esc(r.item)}</td><td>${esc(String(r.low))}–${esc(String(r.high))} ${esc(r.unit || "元")}</td><td class="sub">${esc(r.note || "")}${srcSpan(r.source ? [r.source] : r.sources, r.checkedAt)}</td></tr>`).join("")
    }<tr><td><b>合计</b></td><td><b>${total.low}–${total.high} 元</b></td><td class="sub">不含大交通与住宿</td></tr></tbody></table></section>`;
}

export function cityTransitHtml(t) {
  if (!t || !t.lines || !t.lines.length) return "";
  return `<section class="blk" id="transit"><h2>地铁与接驳</h2><ul>${
    t.lines.map((l) => `<li><b>${esc(l.line)}</b> · ${esc(l.use)}${l.exit ? ` <span class="sub">出站口 ${esc(l.exit)}</span>` : ""}${srcSpan(l.source ? [l.source] : l.sources, l.checkedAt)}</li>`).join("")
  }${t.note ? `<li class="sub">${esc(t.note)}</li>` : ""}</ul></section>`;
}
// 内容层骨架：把「机器能确定的」全部填好，Agent 只写人文与推荐理由。
// 为什么需要：实测宿主里 Agent 会自写 probe/ret/busprobe/walkprobe 四类脚本去凑这些值，
// 桂林任务甚至自建 stub.content.json——技能不给，它就自己造，每次十几分钟。
// legs 键按「当前真实站序」生成，顺带杜绝重排后键失配（孤儿推荐）。
export function contentStub(groups, detail = null, depart = null, prefill = null) {
  const d = detail?.points || {};
  const points = {};
  const legs = {};
  for (const g of groups) {
    const pts = g.points || g;
    const ls = g.legs || [];
    pts.forEach((p, i) => {
      const info = d[p.id] || {};
      points[p.id] = {
        _label: p.label || p.name,
        _address: p.address || "",
        // 接口 business_area 实测返回行政区名（西湖区/玄武区），不是商圈；据实命名，供填餐饮/住宿片区参考
        ...(p.businessArea ? { _district: p.businessArea } : {}),
        // 门点参考：接口 entrances/exits 与「入口离中心多远」。
        // 实测古城/步行街类 POI 的 entrances[0] 是外围可通车下客点（丽江古城 859m、
        // 四方街 496m、蓝月谷 3222m），盲目拿它算步行线会把路线甩到外环马路。
        // 只给事实与偏移量，是否回落中心点由撰写者判断——脚本不替它决定。
        ...((p.entrances || []).length || (p.exits || []).length ? {
          _gateHint: {
            center: { lng: Number(p.lng), lat: Number(p.lat) },
            entrances: p.entrances || [], exits: p.exits || [],
            entranceOffsetMeters: (p.entrances || [])[0] ? Math.round(haversine({ lng: p.lng, lat: p.lat }, (p.entrances || [])[0])) : null,
          },
        } : {}),
        intro: "", why: "",
        officialTags: info.tags?.length ? info.tags.slice(0, 4) : (info.category ? [info.category] : []),
        tags: [], sources: [],
        stayMinutes: null, insideMeters: null, bestTime: "",
        constraints: [],
        // 没有 detail（零浏览器默认流）时也要给出主图：data 里的 poiInfo URL 本就可用。
        // 不给的话 Agent 得回头自己 dump data.json 找图，等于逼它自写探针。
        ...((info.photo || p.photo) ? { photo: info.photo || p.photo } : {}),
        ...(info.verified === false ? { _note: "官方标签未核实，officialTags 请留空并在交付时标注" } : {}),
      };
      const l = ls[i];
      if (!l) return;
      const mode = l.recommend?.mode || l.mode;
      legs[`${l.from.id}>${l.to.id}`] = {
        // mode 必须留空：预填会让未核验的自动算路段被打上「推荐」徽标，破坏诚信边界。
        // 自动选中的方式放在 _measured.adopted.mode 供参考。
        mode: "", reason: "", sources: [],
        _measured: {
          from: l.from.label || l.from.name, to: l.to.label || l.to.name,
          depart, measuredAt: new Date().toISOString(),
          adopted: { mode, meters: l.meters, minutes: l.minutes },
          alternatives: (l.alternatives || []).map((a) => ({ mode: a.mode, meters: a.meters, minutes: a.minutes, fare: a.fare ?? null, walkMeters: a.walkMeters ?? null })),
        },
      };
    });
  }
  return {
    _stubVersion: 1,
    _readme: "带 _ 前缀的是机器填的参考值，可删。_measured 的距离时长票价是实测值可直接引用（注意 depart/measuredAt 时效）；但填 mode 与 reason 前必须联网核验现实禁行/单向/停运——mode 留空即按距离自动选，填了才标「推荐」且必须给 reason。intro/why/sources 需联网核验后填写。legs 键已按当前站序生成，改站序后需重生成骨架。stayMinutes/insideMeters/constraints 见 references/content-authoring.md。",
    // 车费参考：各段实际采用方式的票价合计（接口实测值）。门票/餐饮仍需自行核验。
    _fares: (() => {
      const rows = [];
      for (const g of groups) for (const l of (g.legs || [])) {
        const mode = l.recommend?.mode || l.mode;
        const alt = (l.alternatives || []).find((a) => a.mode === mode);
        const fare = alt?.fare ?? null;
        if (fare != null) rows.push({ from: l.from.label || l.from.name, to: l.to.label || l.to.name, mode, fare });
      }
      return { byLeg: rows, total: rows.reduce((a, r) => a + r.fare, 0), note: "仅段间公共交通票价，不含门票/餐饮/大交通" };
    })(),
    overview: { lead: "", points: [] },
    points, legs,
    meals: [], lodging: prefill?.lodging || [], returnTrip: prefill?.returnTrip || [], checklist: [], planB: [], budget: [], cityTransit: null,
  };
}

// 半成品内容层判据（纯函数，便于单测）：无骨架标记、无导语、无人文、无段推荐 → 视为手写最小文件。
// 任一具备即放行，避免误伤「只补了导语」这类正当局部内容。
export function isPartialContent(parsed) {
  if (!parsed || typeof parsed !== "object") return true;
  if (parsed._stubVersion != null) return false;
  if (parsed.overview && String(parsed.overview.lead || "").trim()) return false;
  if (Object.values(parsed.points || {}).some((p) => String(p.intro || "").trim())) return false;
  if (Object.keys(parsed.legs || {}).length > 0) return false;
  return true;
}
