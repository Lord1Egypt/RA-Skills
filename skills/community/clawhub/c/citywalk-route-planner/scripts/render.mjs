#!/usr/bin/env node
// citywalk-route-planner — 输入城市与站点，产出带高德步行路线地图的打卡单（HTML + Markdown）。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import {
  parseArgs, requireMapKit, resolvePoints, buildBatch, coordOf,
  EMBED_TOOL_URL, EMBED_DOC_URL,
} from "./mapkit.mjs";
import { esc, pageShell, mapFrame, attributionFooter } from "./page-kit.mjs";
import { nearestOrder, routeLengthKm, addRouteMaps } from "./route-kit.mjs";

const SKILL = "citywalk-route-planner";
const MODE_LABEL = { walk: "步行", ride: "骑行", bus: "公交" };
const NAV_TYPE = { walk: 2, ride: 3, bus: 1, car: 0 };

const CSS = `
.hero-map{margin-bottom:14px}
.stops{display:grid;gap:12px;margin:22px 0 0;padding:0;list-style:none}
.stop{display:grid;grid-template-columns:46px 1fr auto;gap:14px;align-items:start;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.stop .idx{width:34px;height:34px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:var(--ink);color:var(--paper);font:600 14px/1 Georgia,serif}
.stop h3{margin:0 0 2px;font-size:17px;line-height:1.35}
.stop .addr{margin:0;font-size:12.5px;color:var(--faint)}
.stop .note{margin:6px 0 0;font-size:13.5px;color:var(--soft)}
.stop .side{display:flex;flex-direction:column;align-items:flex-end;gap:6px}
.facts{display:flex;flex-wrap:wrap;gap:10px 28px;font-size:13px;color:var(--soft);margin-top:16px}
.facts b{color:var(--ink);font-weight:600}
@media (max-width:720px){.stop{grid-template-columns:38px 1fr}.stop .side{grid-column:2;flex-direction:row}}
`;



function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();

  const mode = input.mode || "walk";
  if (!Array.isArray(input.points) || input.points.length < 2 || input.points.length > 8) {
    console.error("points 必须为数组，且包含 2-8 个站点点位");
    process.exit(2);
  }
  let points = resolvePoints(kitDir, input.points, input.city);
  const reordered = input.optimize !== false;
  if (reordered) points = nearestOrder(points, true);
  const loop = input.loop === true;

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  const first = points[0];
  const last = points[points.length - 1];
  const routes = addRouteMaps(at, items, points, mode, coordOf);
  if (loop) push("routeLoop", { form: "dir", from: coordOf(last), to: coordOf(first), type: mode, zoom: 14 });
  const navType = NAV_TYPE[mode] ?? 2;
  points.forEach((p, i) => push(`nav${i}`, { form: "nav", lng: p.lng, lat: p.lat, dname: p.name, did: p.id, type: navType }));

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;

  const straightKm = routeLengthKm(points);

  const stopsHtml = points.map((p, i) => `    <li class="stop">
      <span class="idx">${i + 1}</span>
      <div>
        <h3>${esc(p.name)}</h3>
        <p class="addr">${esc(p.address || p.cityname || "")}</p>
        ${p.note ? `<p class="note">${esc(p.note)}</p>` : ""}
      </div>
      <div class="side">
        <span class="tag">${MODE_LABEL[mode] || mode}导航</span>
        <a class="btn" href="${esc(url(`nav${i}`))}" target="_blank" rel="noopener noreferrer">导航到这一站 →</a>
        ${i > 0 ? `<a class="btn" href="${esc(url(`route${i}`))}" target="_blank" rel="noopener noreferrer">上一站 → 这一站 →</a>` : ""}
        ${loop && i === points.length - 1 ? `<a class="btn" href="${esc(url("routeLoop"))}" target="_blank" rel="noopener noreferrer">末站 → 首站 →</a>` : ""}
      </div>
    </li>`).join("\n");

  const title = input.title || `${input.city} citywalk 路线`;
  const body = `<div class="page">
  <div class="topbar"><b>CITYWALK · 打卡单</b><span>${esc(input.city)} · ${points.length} 站 · ${MODE_LABEL[mode] || mode}</span></div>
  <p class="kicker">Citywalk Route · ${esc(input.city)}</p>
  <h1>${esc(title)}</h1>
  ${input.theme ? `<p class="lede">${esc(input.theme)}</p>` : ""}
  <ul class="chips">
    <li><b>${points.length}</b> 站</li>
    <li>${MODE_LABEL[mode] || mode}路线</li>
    <li>${esc(first.name)} → ${esc(last.name)}</li>
    <li>相邻站直线合计约 <b>${straightKm.toFixed(1)} km</b></li>
  </ul>
  <div class="hero-map">
    ${mapFrame({ url: url("route"), title: `${title} · ${MODE_LABEL[mode] || mode}路线地图`, height: 440 })}
    <div class="map-cap"><span><b>高德${MODE_LABEL[mode] || mode} dir 总览</b> · ${esc(first.name)} → ${esc(last.name)}</span><span>仅起终点 · 完整途经顺序见下方逐段路线</span></div>
  </div>
  <hr class="hr">
  <h2 class="sec">打卡顺序</h2>
  <p class="sec-note">${reordered ? "保留首站，其余站点按相邻站直线距离最近邻重排；这不是步行路径最优解。" : "保留你给的顺序"}。上方高德 dir 总览仅表示首站到末站，不覆盖完整途经顺序；每站右侧可打开上一站到这一站的逐段路线${loop ? "，末站另附回首站分段" : ""}。</p>
  <ol class="stops">
${stopsHtml}
  </ol>
  <div class="facts">
    <span>相邻站直线距离合计约 <b>${straightKm.toFixed(1)} km</b>，实际步行里程以高德路线为准</span>
    <span>dir 总览仅起终点：<b>${esc(first.name)} → ${esc(last.name)}</b>；完整顺序由逐段路线覆盖</span>
  </div>
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `Citywalk · ${title}`, body, css: CSS });
  const md = [
    `# ${title}`,
    "",
    input.theme ? `> ${input.theme}` : "",
    "",
    `- 城市：${input.city}`,
    `- 方式：${MODE_LABEL[mode] || mode}`,
    `- 站点：${points.map((p) => p.name).join(" → ")}`,
    `- 排序：${reordered ? "保留首站，其余按直线距离最近邻重排" : "保留用户给定顺序"}`,
    `- 相邻站直线距离合计约 ${straightKm.toFixed(1)} km（实际以高德路线为准）`,
    "",
    "## 打卡清单",
    "",
    ...points.flatMap((p, i) => [
      `${i + 1}. **${p.name}**${p.address ? ` · ${p.address}` : ""}`,
      p.note ? `   - ${p.note}` : null,
      `   - 导航：${url(`nav${i}`)}`,
      i > 0 ? `   - 分段路线（${points[i - 1].name} → ${p.name}）：${url(`route${i}`)}` : null,
      loop && i === points.length - 1 ? `   - 闭环分段路线（${p.name} → ${first.name}）：${url("routeLoop")}` : null,
    ].filter(Boolean)),
    "",
    "> 地图说明：高德 dir 总览仅表示首站到末站，不覆盖完整途经顺序；请使用上方逐段路线按打卡顺序导航。",
    `> 含地图的网页版见同名 HTML；地图由高德嵌入地图提供，想自己改图：${EMBED_TOOL_URL}`,
    "",
  ].filter((l) => l !== null).join("\n");

  const slug = input.slug || "citywalk";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    reordered,
    order: points.map((p) => p.name),
    straightKm: Number(straightKm.toFixed(2)),
    loop,
    segmentRoutes: points.length - 1 + (loop ? 1 : 0),
    loopSegmentRoute: loop,
    resolved: points.map((p) => ({ user: p.name, poi: p.resolvedName || p.name, address: p.address || "", id: p.id || "" })),
    maps: [{ form: "dir", type: mode, ok: res[at.route].ok }],
    navLinks: points.length,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
