#!/usr/bin/env node
// camping-spot-planner — 营地攻略页：自驾路线 + 营地定位 + 周边停车场检索（池化调度）+ 装备清单。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, coordOf, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, poolFrame, poolScheduler, attributionFooter } from "./page-kit.mjs";

const SKILL = "camping-spot-planner";
const MODE_LABEL = { car: "驾车", ride: "骑行", walk: "徒步", bus: "公交" };
const NAV_TYPE = { car: 0, bus: 1, walk: 2, ride: 3 };

const CSS = `
.hero-map{margin-top:6px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}
.split{display:grid;grid-template-columns:1.05fr .95fr;gap:26px;align-items:start;margin-top:6px}
.checklist{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.checklist label{display:flex;gap:10px;align-items:flex-start;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:14px;cursor:pointer}
.checklist input{margin:3px 0 0;accent-color:var(--accent);width:15px;height:15px}
.checklist input:checked + span{color:var(--faint);text-decoration:line-through}
.tips{margin:0;padding:0;list-style:none;display:grid;gap:9px}
.tips li{font-size:13.5px;color:var(--soft);padding-left:18px;position:relative}
.tips li:before{content:"→";position:absolute;left:0;color:var(--accent)}
.route-line{display:flex;align-items:center;gap:10px;font-size:13.5px;color:var(--soft);margin:12px 0 0}
.route-line b{color:var(--ink)}
@media (max-width:720px){.grid2,.split{grid-template-columns:1fr}}
`;

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();

  const wanted = [input.camp, ...(input.start ? [input.start] : [])];
  const pts = resolvePoints(kitDir, wanted, input.city);
  const camp = pts[0];
  const start = input.start ? pts[1] : null;
  const mode = input.travel_mode || "car";
  if (!Object.hasOwn(NAV_TYPE, mode)) {
    console.error("travel_mode 仅支持 walk / ride / bus / car");
    process.exit(2);
  }
  const rawRadius = input.nearby_radius;
  const radius = rawRadius === undefined || rawRadius === null ? 3000 : Number(rawRadius);
  if ((rawRadius !== undefined && rawRadius !== null && (typeof rawRadius === "boolean" || (typeof rawRadius === "string" && !rawRadius.trim()))) || !Number.isFinite(radius) || radius <= 0) {
    console.error("nearby_radius 必须为正数");
    process.exit(2);
  }
  const searches = (input.nearby_searches && input.nearby_searches.length ? input.nearby_searches : ["停车场"]).slice(0, 3);

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  if (start) push("route", { form: "dir", from: coordOf(start), to: coordOf(camp), type: mode, zoom: 11 });
  push("camp", { form: "place", id: camp.id, lng: camp.lng, lat: camp.lat, name: camp.name, address: camp.address, zoom: 14 });
  searches.forEach((kw, i) => push(`kw${i}`, { form: "search", keyword: kw, lng: camp.lng, lat: camp.lat, radius, city: input.city, zoom: 13 }));
  push("navCamp", { form: "nav", lng: camp.lng, lat: camp.lat, dname: camp.name, did: camp.id, type: NAV_TYPE[mode] });

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;

  const checklist = (input.checklist || []).map((c) => `        <li><label><input type="checkbox"><span>${esc(c)}</span></label></li>`).join("\n");
  const tips = (input.tips || []).map((t) => `        <li>${esc(t)}</li>`).join("\n");
  const title = input.title || `${camp.name} 露营攻略`;
  const modeLabel = MODE_LABEL[mode] || mode;

  const routeBlock = start ? `<div class="hero-map">
      ${poolFrame({ url: url("route"), title: `${start.name} 到 ${camp.name} ${modeLabel}路线`, height: 380 })}
      <div class="map-cap"><span><b>${modeLabel}路线</b> · ${esc(start.name)} → ${esc(camp.name)}</span><span>可拖拽 / 缩放</span></div>
    </div>` : "";

  const sideMaps = [
    `<div>${poolFrame({ url: url("camp"), title: `${camp.name} 位置`, height: 300 })}<div class="map-cap"><span><b>营地定位 · ${esc(camp.name)}</b></span><span>GCJ-02</span></div></div>`,
    ...searches.map((kw, i) => `<div>${poolFrame({ url: url(`kw${i}`), title: `营地周边·${kw}`, height: 300 })}<div class="map-cap"><span><b>周边检索 · ${esc(kw)}</b>（${radius} m）</span><span>结果由高德返回</span></div></div>`),
  ].join("\n");

  const mapCount = (start ? 1 : 0) + 1 + searches.length;
  const body = `<div class="page">
  <div class="topbar"><b>CAMP · 营地攻略</b><span>${esc(input.city)} · ${mapCount} 张地图 · 池调度</span></div>
  <p class="kicker">Camping Guide · ${esc(input.city)}</p>
  <h1>${esc(title)}</h1>
  <p class="lede">营地 <b>${esc(camp.name)}</b>${camp.address ? `（${esc(camp.address)}）` : ""}${start ? `，从 <b>${esc(start.name)}</b> 出发约看下方${modeLabel}路线` : ""}。共 ${mapCount} 张地图：滚到哪张哪张才加载，同屏最多 2 张存活。</p>
  <ul class="chips">
    ${start ? `<li>${esc(start.name)} → ${esc(camp.name)}</li>` : ""}
    <li>${modeLabel}路线</li>
    <li>周边检索：${searches.map(esc).join(" / ")}</li>
    <li><b>${(input.checklist || []).length}</b> 项装备清单</li>
  </ul>
  <div class="btn-row">
    <a class="btn primary" href="${esc(url("navCamp"))}" target="_blank" rel="noopener noreferrer">导航到营地 →</a>
    <a class="btn" href="${EMBED_TOOL_URL}" target="_blank" rel="noopener noreferrer">自己改这张图</a>
  </div>
  ${routeBlock}
  <div class="grid2">
    ${sideMaps}
  </div>
  <hr class="hr">
  <div class="split">
    <div>
      <h2 class="sec">装备清单</h2>
      <p class="sec-note">点一下勾掉，出发前逐项核对。</p>
      <ul class="checklist">
${checklist}
      </ul>
    </div>
    <div>
      <h2 class="sec">安全与无痕露营</h2>
      <p class="sec-note">营地政策以现场与官方公告为准。</p>
      <ul class="tips">
${tips}
      </ul>
    </div>
  </div>
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `露营攻略 · ${title}`, body, css: CSS, script: poolScheduler(2) });
  const md = [
    `# ${title}`,
    "",
    `- 城市：${input.city}`,
    `- 营地：${camp.name}${camp.address ? `（${camp.address}）` : ""}`,
    start ? `- 出发地：${start.name}（${modeLabel}路线）` : null,
    `- 导航到营地：${url("navCamp")}`,
    `- 周边检索：${searches.join(" / ")}（半径 ${radius} m）`,
    "",
    "## 装备清单",
    "",
    ...(input.checklist || []).map((c) => `- [ ] ${c}`),
    "",
    ...(input.tips || []).length ? ["## 安全与无痕露营", "", ...(input.tips || []).map((t) => `- ${t}`), ""] : [],
    `> 地图版见同名 HTML；地图由高德嵌入地图提供，想自己改图：${EMBED_TOOL_URL}`,
    "",
  ].filter((l) => l !== null).join("\n");

  const slug = input.slug || "camping";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    resolved: pts.map((p) => ({ user: p.name, poi: p.resolvedName || p.name, address: p.address || "", id: p.id })),
    start: start ? start.name : null,
    travelMode: mode,
    nearbyRadius: radius,
    maps: items.filter((i) => i.form !== "nav").map((i) => ({ form: i.form, label: i.label, ok: res[at[i.label]].ok })),
    pooled: true,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
