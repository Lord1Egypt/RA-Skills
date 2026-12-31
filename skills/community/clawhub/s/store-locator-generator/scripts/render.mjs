#!/usr/bin/env node
// store-locator-generator — 单店 / 多门店到店指引：每店真实定位、周边检索与公交/步行/驾车导航。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, poolFrame, poolScheduler, attributionFooter } from "./page-kit.mjs";

const SKILL = "store-locator-generator";
const CSS = `
.store-list{display:grid;gap:22px;margin-top:18px}
.store-card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px}
.store-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:12px}
.store-head h2{margin:0;font:700 24px/1.25 "Songti SC","Noto Serif SC",Georgia,serif}
.store-head span{font-size:12px;color:var(--faint)}
.store-grid{display:grid;grid-template-columns:.9fr 1.1fr;gap:18px;align-items:start}
.info{display:grid;gap:12px}
.kv{display:grid;gap:4px}
.kv .k{font-size:11px;letter-spacing:.2em;color:var(--faint);font-weight:700}
.kv .v{font-size:14.5px;color:var(--ink)}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.transit{margin:0;padding:0;list-style:none;display:grid;gap:6px}
.transit li{font-size:13px;color:var(--soft);padding-left:16px;position:relative}
.transit li:before{content:"→";position:absolute;left:0;color:var(--accent)}
.nearby{margin-top:14px}
@media (max-width:860px){.store-grid{grid-template-columns:1fr}}
`;

function normalizeStores(input) {
  if (input.stores !== undefined) {
    if (!Array.isArray(input.stores) || !input.stores.length) throw new Error("stores 必须是非空数组");
    return input.stores.map((s) => typeof s === "string" ? { name: s } : { ...s });
  }
  if (typeof input.store !== "string" || !input.store.trim()) throw new Error("必须提供 store 或 stores");
  return [{ name: input.store, hours: input.hours, tags: input.tags, transit: input.transit }];
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const storeInputs = normalizeStores(input);
  const stores = resolvePoints(kitDir, storeInputs, input.city);
  const nearKw = input.nearby_search || "地铁站";
  const radius = Number(input.nearby_radius) || 1500;

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  stores.forEach((store, i) => {
    const base = { lng: store.lng, lat: store.lat, dname: store.name, did: store.id };
    push(`store${i}`, { form: "place", id: store.id, lng: store.lng, lat: store.lat, name: store.name, address: store.address, zoom: 16 });
    push(`near${i}`, { form: "search", keyword: nearKw, lng: store.lng, lat: store.lat, radius, city: input.city, zoom: 13 });
    push(`navBus${i}`, { form: "nav", ...base, type: 1 });
    push(`navWalk${i}`, { form: "nav", ...base, type: 2 });
    push(`navCar${i}`, { form: "nav", ...base, type: 0 });
  });

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;
  const title = input.title || (stores.length === 1 ? `${stores[0].resolvedName || stores[0].name} 到店指引` : `${input.city}门店到店指引`);

  const cards = stores.map((store, i) => {
    const label = store.resolvedName || store.name;
    const hours = store.hours ?? input.hours;
    const tags = store.tags ?? input.tags ?? [];
    const transit = store.transit ?? input.transit ?? [];
    return `<article class="store-card">
      <div class="store-head"><h2>${esc(label)}</h2><span>门店 ${i + 1} / ${stores.length}</span></div>
      <div class="store-grid">
        <div class="info">
          <div class="card">
            <div class="kv"><span class="k">ADDRESS · 地址</span><span class="v">${esc(store.address || store.cityname || "")}</span></div>
            ${hours ? `<div class="kv" style="margin-top:12px"><span class="k">HOURS · 营业时间</span><span class="v">${esc(hours)}</span></div>` : ""}
            ${tags.length ? `<div class="tags">${tags.map((t) => `<span class="tag">${esc(t)}</span>`).join("")}</div>` : ""}
          </div>
          ${transit.length ? `<div class="card"><div class="kv"><span class="k">GET HERE · 怎么到店</span></div><ul class="transit" style="margin-top:8px">${transit.map((t) => `<li>${esc(t)}</li>`).join("")}</ul></div>` : ""}
          <div class="btn-row">
            <a class="btn primary" href="${esc(url(`navBus${i}`))}" target="_blank" rel="noopener noreferrer">公交导航 →</a>
            <a class="btn" href="${esc(url(`navWalk${i}`))}" target="_blank" rel="noopener noreferrer">步行导航 →</a>
            <a class="btn" href="${esc(url(`navCar${i}`))}" target="_blank" rel="noopener noreferrer">驾车导航 →</a>
          </div>
        </div>
        <div>
          ${poolFrame({ url: url(`store${i}`), title: `${store.name} 位置`, height: 330 })}
          <div class="map-cap"><span><b>门店定位 · ${esc(store.name)}</b></span><a href="${esc(url(`store${i}`))}" target="_blank" rel="noopener noreferrer">打开定位 ↗</a></div>
          <div class="nearby">
            ${poolFrame({ url: url(`near${i}`), title: `${store.name} 周边·${nearKw}`, height: 250 })}
            <div class="map-cap"><span><b>周边${esc(nearKw)}检索 URL</b>（半径 ${radius} m）</span><a href="${esc(url(`near${i}`))}" target="_blank" rel="noopener noreferrer">打开检索 ↗</a></div>
          </div>
        </div>
      </div>
    </article>`;
  }).join("\n");

  const body = `<div class="page">
  <div class="topbar"><b>STORE GUIDE · 到店指引</b><span>${esc(input.city)} · ${stores.length} 家门店 · ${stores.length * 2} 张地图 · 池调度</span></div>
  <p class="kicker">Visit Guide · ${esc(input.city)}</p>
  <h1>${esc(title)}</h1>
  <p class="lede">${stores.length === 1 ? `${esc(stores[0].resolvedName || stores[0].name)}${stores[0].address ? `，${esc(stores[0].address)}` : ""}` : `共 ${stores.length} 家门店`}。每家门店分别展示真实定位、周边「${esc(nearKw)}」检索和公交 / 步行 / 驾车导航。</p>
  <div class="store-list">
${cards}
  </div>
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `到店指引 · ${title}`, body, css: CSS, script: poolScheduler(2) });
  const md = [
    `# ${title}`,
    "",
    `- 城市：${input.city} · 门店数：${stores.length}`,
    `- 周边检索：${nearKw}（半径 ${radius} m，各门店分别检索）`,
    "",
    ...stores.flatMap((store, i) => {
      const label = store.resolvedName || store.name;
      const hours = store.hours ?? input.hours;
      const tags = store.tags ?? input.tags ?? [];
      const transit = store.transit ?? input.transit ?? [];
      return [
        `## ${label}`,
        "",
        `- 地址：${store.address || store.cityname || ""}`,
        hours ? `- 营业时间：${hours}` : null,
        tags.length ? `- 标签：${tags.join(" / ")}` : null,
        "",
        "### 导航",
        "",
        `- 公交导航：${url(`navBus${i}`)}`,
        `- 步行导航：${url(`navWalk${i}`)}`,
        `- 驾车导航：${url(`navCar${i}`)}`,
        "",
        `- 门店定位地图：${url(`store${i}`)}`,
        `- 周边检索 URL · ${nearKw}（半径 ${radius} m）：${url(`near${i}`)}`,
        "",
        "### 怎么到店",
        "",
        ...(transit.length ? transit.map((t) => `- ${t}`) : ["- 未提供；以门店实际信息为准"]),
        "",
      ];
    }),
    `> 地图由高德嵌入地图提供，想自己改图：${EMBED_TOOL_URL}`,
    "",
  ].filter((l) => l !== null).join("\n");

  const slug = input.slug || "store-locator";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    storeCount: stores.length,
    resolved: stores.map((store, i) => ({
      index: i,
      user: storeInputs[i].name,
      poi: store.resolvedName || store.name,
      address: store.address || "",
      id: store.id,
      lng: store.lng,
      lat: store.lat,
      nearbySearchUrl: url(`near${i}`),
      navigationUrls: { bus: url(`navBus${i}`), walk: url(`navWalk${i}`), car: url(`navCar${i}`) }
    })),
    maps: items.filter((i) => i.form !== "nav").map((i) => ({ form: i.form, label: i.label, keyword: i.keyword, ok: res[at[i.label]].ok })),
    pooled: true,
    navLinks: stores.length * 3,
    markdownNearbySearchUrls: stores.length,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
