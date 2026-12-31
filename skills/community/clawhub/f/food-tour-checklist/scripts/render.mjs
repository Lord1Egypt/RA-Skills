#!/usr/bin/env node
// food-tour-checklist — 美食特种兵路线：路线地图 + 逐店导航 + 可勾选必吃清单。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, coordOf, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, mapFrame, attributionFooter } from "./page-kit.mjs";
import { nearestOrder as sharedNearestOrder, routeLengthKm, addRouteMaps } from "./route-kit.mjs";

const SKILL = "food-tour-checklist";
const MODE_LABEL = { walk: "步行", ride: "骑行", bus: "公交" };
const NAV_TYPE = { walk: 2, ride: 3, bus: 1, car: 0 };

const CSS = `
.hero-map{margin-bottom:14px}
.stops{display:grid;gap:12px;margin:20px 0 0;padding:0;list-style:none}
.stop{display:grid;grid-template-columns:54px 1fr auto;gap:16px;align-items:start;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.stop .no{font:700 28px/1 Georgia,"Songti SC",serif;color:var(--accent);padding-top:2px}
.stop h3{margin:0 0 3px;font-size:19px}
.stop .addr{margin:0;font-size:12.5px;color:var(--faint)}
.eats{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0}
.eats label{display:inline-flex;align-items:center;gap:6px;font-size:13px;background:var(--chip);border-radius:999px;padding:4px 11px 4px 8px;cursor:pointer}
.eats input{accent-color:var(--accent);width:14px;height:14px;margin:0}
.eats input:checked + span{color:var(--faint);text-decoration:line-through}
.stop .status{margin:7px 0 0;font-size:12.5px;color:var(--soft)}
.stop .status.unverified{color:var(--faint)}
.stop .side{display:flex;flex-direction:column;align-items:flex-end;gap:6px}
.progress{display:flex;align-items:center;gap:12px;font-size:13px;color:var(--soft);margin:14px 0 0}
.progress b{color:var(--ink)}
.bar{flex:1;height:6px;border-radius:3px;background:var(--chip);overflow:hidden}
.bar i{display:block;height:100%;width:0;background:var(--accent);transition:width .25s ease}
@media (max-width:720px){.stop{grid-template-columns:40px 1fr}.stop .side{grid-column:2;flex-direction:row}}
`;

// eat 既接受数组也接受「、/，」分隔的字符串
function eatList(p) {
  const raw = Array.isArray(p.eat) ? p.eat : String(p.eat || "").split(/[、,，]/);
  return raw.map((s) => String(s).trim()).filter(Boolean);
}

function businessStatus(p) {
  if (typeof p.businessStatus === "string" && p.businessStatus.trim()) return p.businessStatus.trim();
  if (p.businessStatus !== undefined && p.businessStatus !== null && p.businessStatus !== "") return String(p.businessStatus);
  return "营业状态未核实";
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const mode = input.mode || "walk";
  if (!Array.isArray(input.stops) || input.stops.length < 2) {
    console.error("stops 必须是由 Agent 提供的至少 2 家真实店/街区数组；请先核实店名、坐标与营业状态，不要虚构。");
    process.exit(2);
  }
  const invalid = input.stops.find((p) => !p || typeof p.name !== "string" || !p.name.trim());
  if (invalid) { console.error("stops 每一项必须提供非空 name（用户或 Agent 提供的真实店名）"); process.exit(2); }

  let points = resolvePoints(kitDir, input.stops, input.city);
  const reordered = input.sort_by_coords !== false;
  if (reordered) points = sharedNearestOrder(points, true);

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  addRouteMaps(at, items, points, mode, coordOf);
  const navType = NAV_TYPE[mode] ?? 2;
  points.forEach((p, i) => push(`nav${i}`, { form: "nav", lng: p.lng, lat: p.lat, dname: p.name, did: p.id, type: navType }));

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;

  const stopsHtml = points.map((p, i) => {
    const eats = eatList(p);
    const eatsHtml = eats.length
      ? `<div class="eats">${eats.map((e, j) => `<label><input type="checkbox" data-eat data-key="${esc(`${i}:${j}:${e}`)}"><span>${esc(e)}</span></label>`).join("")}</div>`
      : "";
    const status = businessStatus(p);
    const unverified = status === "营业状态未核实";
    return `    <li class="stop">
      <span class="no">${String(i + 1).padStart(2, "0")}</span>
      <div>
        <h3>${esc(p.name)}</h3>
        <p class="addr">${esc(p.address || p.cityname || "")}</p>
        <p class="status${unverified ? " unverified" : ""}">营业状态：${esc(status)}${unverified ? "（请出发前向商家核实）" : ""}</p>
        ${eatsHtml}
      </div>
      <div class="side">
        <span class="tag accent">第 ${i + 1} 站</span>
        <a class="btn" href="${esc(url(`nav${i}`))}" target="_blank" rel="noopener noreferrer">去这家 →</a>
        ${i > 0 ? `<a class="btn" href="${esc(url(`route${i}`))}" target="_blank" rel="noopener noreferrer">上一站 → 这家 →</a>` : ""}
      </div>
    </li>`;
  }).join("\n");

  const title = input.title || `${input.city} 美食打卡路线`;
  const totalStops = points.length;
  const straightKm = routeLengthKm(points);
  const body = `<div class="page">
  <div class="topbar"><b>FOOD TOUR · 美食打卡清单</b><span>${esc(input.city)} · ${totalStops} 站 · ${MODE_LABEL[mode] || mode}</span></div>
  <p class="kicker">Food Tour Checklist · ${esc(input.city)}</p>
  <h1>${esc(title)}</h1>
  <p class="lede">按${reordered ? "坐标就近（保留首站，其余按直线距离最近邻）" : "你给的顺序（sort_by_coords=false）"}串成一条${MODE_LABEL[mode] || mode}路线：<b>${points.map((p) => esc(p.name)).join(" → ")}</b>。勾选必吃项会更新进度并保存在本机浏览器，下次打开继续。</p>
  <ul class="chips">
    <li><b>${totalStops}</b> 站</li>
    <li>${MODE_LABEL[mode] || mode}路线</li>
    <li>${reordered ? "默认最近邻排序 · 保留首站" : "显式保留原序"}</li>
    <li>勾选状态 localStorage 持久化</li>
    <li>营业状态按提供值展示 / 未核实明确标注</li>
  </ul>
  <div class="hero-map">
    ${mapFrame({ url: url("route"), title: `${title} · ${MODE_LABEL[mode] || mode}路线地图`, height: 420 })}
    <div class="map-cap"><span><b>高德${MODE_LABEL[mode] || mode}路线</b> · ${esc(points[0].name)} → ${esc(points[points.length - 1].name)}</span><span>可拖拽 / 缩放</span></div>
  </div>
  <div class="progress"><span>已打卡 <b id="done">0</b> / <b id="total">0</b> 项</span><span class="bar"><i id="bar"></i></span></div>
  <hr class="hr">
  <h2 class="sec">顺路打卡清单</h2>
  <p class="sec-note">整图覆盖「首站 → 末站」；每站右侧可打开上一站到这一站的分段路线。${reordered ? "默认保留首站，其余按相邻站直线距离最近邻排序，仅作参考。" : "sort_by_coords=false，保留你给的顺序。"} 营业状态仅来自 stops.businessStatus；缺失即未核实。</p>
  <ol class="stops">
${stopsHtml}
  </ol>
  ${attributionFooter(SKILL)}
</div>`;

  const counterScript = `<script>
(function () {
  var boxes = [].slice.call(document.querySelectorAll('input[data-eat]'));
  var done = document.getElementById('done'), total = document.getElementById('total'), bar = document.getElementById('bar');
  var storageKey = 'food-tour-checklist:' + ${JSON.stringify(input.slug || "food-tour")};
  var saved = {};
  try {
    saved = JSON.parse(localStorage.getItem(storageKey) || '{}') || {};
    boxes.forEach(function (b) { if (saved[b.getAttribute('data-key')]) b.checked = true; });
  } catch (err) { saved = {}; }
  function sync(persist) {
    var n = boxes.filter(function (b) { return b.checked; }).length;
    done.textContent = n; total.textContent = boxes.length;
    bar.style.width = boxes.length ? (n / boxes.length * 100) + '%' : '0';
    if (persist) {
      var state = {};
      boxes.forEach(function (b) { if (b.checked) state[b.getAttribute('data-key')] = true; });
      try { localStorage.setItem(storageKey, JSON.stringify(state)); } catch (err) { /* 存储不可用时保留当前页内勾选 */ }
    }
  }
  boxes.forEach(function (b) { b.addEventListener('change', function () { sync(true); }); });
  sync(false);
})();
</script>`;

  const html = pageShell({ title: `美食打卡 · ${title}`, body, css: CSS, script: counterScript });
  const md = [
    `# ${title}`,
    "",
    `- 城市：${input.city} · ${MODE_LABEL[mode] || mode} · ${totalStops} 站`,
    `- 顺序：${points.map((p) => p.name).join(" → ")}（${reordered ? "默认保留首站，其余按直线距离就近重排" : "sort_by_coords=false，保留用户给定顺序"}）`,
    `- 相邻站直线距离合计约 ${straightKm.toFixed(1)} km（实际步行里程以高德路线为准）`,
    `- 勾选状态：HTML 使用 localStorage 键 ${input.slug || "food-tour"} 持久化`,
    "",
    "## 打卡清单",
    "",
    ...points.flatMap((p, i) => [`${i + 1}. **${p.name}**${p.address ? ` · ${p.address}` : ""}`, `   - 营业状态：${businessStatus(p)}${businessStatus(p) === "营业状态未核实" ? "（请出发前向商家核实）" : ""}`, ...eatList(p).map((e) => `   - [ ] ${e}`), `   - 导航：${url(`nav${i}`)}`, i > 0 ? `   - 分段路线：${url(`route${i}`)}` : null]),
    "",
    "> 直线顺路排序仅作参考，实际步行里程以高德路线为准。地图版见同名 HTML；想自己改图：" + EMBED_TOOL_URL,
    "",
  ].join("\n");

  const slug = input.slug || "food-tour";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    reordered,
    sortPolicy: reordered ? "nearest-neighbor-keep-first" : "explicit-input-order",
    storageKey: `food-tour-checklist:${input.slug || "food-tour"}`,
    businessStatus: points.map((p) => ({ name: p.name, status: businessStatus(p), verified: businessStatus(p) !== "营业状态未核实" })),
    straightKm: Number(straightKm.toFixed(2)),
    segmentRoutes: points.length - 1,
    order: points.map((p) => p.name),
    resolved: points.map((p) => ({ user: p.name, poi: p.resolvedName || p.name, address: p.address || "", id: p.id })),
    maps: [{ form: "dir", type: mode, ok: res[at.route].ok }],
    navLinks: points.length,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
