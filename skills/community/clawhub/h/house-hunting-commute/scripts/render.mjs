#!/usr/bin/env node
// house-hunting-commute — 租房/买房通勤与配套对比：每小区一张通勤路线图 + 一张周边配套检索图（池调度）。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, coordOf, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, poolFrame, poolScheduler, attributionFooter } from "./page-kit.mjs";

const SKILL = "house-hunting-commute";
const MODE_LABEL = { bus: "公交", car: "驾车", ride: "骑行", walk: "步行" };
const NAV_TYPE = { bus: 1, car: 0, ride: 3, walk: 2 };

const CSS = `
.hero-map{margin-top:6px}
.compare{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:6px}
.cc{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 16px 14px;display:flex;flex-direction:column;gap:10px}
.cc .head{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.cc h3{margin:0;font-size:20px;font-family:"Songti SC","Noto Serif SC",Georgia,serif}
.cc .dist{font:700 15px/1.2 Georgia,serif;color:var(--accent);white-space:nowrap}
.cc .addr{margin:0;font-size:12.5px;color:var(--faint)}
.cc .tags{display:flex;flex-wrap:wrap;gap:6px}
.cc .map-cap{margin:4px 2px 0}
.cc .open{font-size:12.5px;color:var(--soft);text-decoration:underline;text-underline-offset:2px}
.note{font-size:12.5px;color:var(--faint);margin-top:14px}
.split2{display:grid;grid-template-columns:1.05fr .95fr;gap:26px;align-items:start;margin-top:6px}
.checklist{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.checklist label{display:flex;gap:10px;align-items:flex-start;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:13.5px;cursor:pointer}
.checklist input{margin:3px 0 0;accent-color:var(--accent);width:15px;height:15px;flex:0 0 auto}
.checklist input:checked + span{color:var(--faint);text-decoration:line-through}
.tips{margin:0;padding:0;list-style:none;display:grid;gap:9px}
.tips li{font-size:13px;color:var(--soft);padding-left:18px;position:relative}
.tips li:before{content:"→";position:absolute;left:0;color:var(--accent)}
.judge{display:grid;gap:8px;margin-top:12px;padding-top:12px;border-top:1px dashed var(--line)}
.judge .row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:12.5px;color:var(--soft)}
.judge select,.judge input[type=number],.judge textarea{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--line-strong);border-radius:8px;padding:6px 8px;max-width:100%}
.judge textarea{width:100%;min-height:62px;resize:vertical}
.judge .save{font-size:12.5px;color:var(--faint)}
.judge .stars{display:flex;gap:4px;flex-wrap:wrap}
.judge .stars label{cursor:pointer;font-size:18px;line-height:1;padding:2px}
.judge .stars input{position:absolute;opacity:0;width:1px;height:1px}
.judge .stars input:checked + span{color:var(--accent)}
.judge .stars label:has(input:focus-visible){outline:2px solid var(--accent);outline-offset:2px}
@media (max-width:820px){.compare{grid-template-columns:1fr}.split2{grid-template-columns:1fr}}
`;

const JUDGMENT_SCRIPT = `<script>
(function () {
  var STORAGE_KEY = "house-hunting-commute:judgments:v1";
  var data = {};
  try { data = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}") || {}; } catch (e) { data = {}; }
  var available = true;
  try {
    var probe = STORAGE_KEY + ":probe";
    localStorage.setItem(probe, "1");
    localStorage.removeItem(probe);
  } catch (e) { available = false; }
  function persist() {
    if (!available) return false;
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(data)); return true; }
    catch (e) { available = false; return false; }
  }
  document.querySelectorAll("[data-judge]").forEach(function (card) {
    var id = card.getAttribute("data-judge");
    var value = data[id] && typeof data[id] === "object" ? data[id] : {};
    var rating = card.querySelector("[data-rating]");
    var note = card.querySelector("[data-note]");
    var status = card.querySelector("[data-status]");
    var message = card.querySelector("[data-save-state]");
    rating.value = Number.isInteger(value.rating) && value.rating >= 1 && value.rating <= 5 ? value.rating : 0;
    note.value = typeof value.note === "string" ? value.note.slice(0, 1000) : "";
    status.value = ["considering", "shortlisted", "rejected"].includes(value.status) ? value.status : "";
    if (!available) message.textContent = "浏览器禁止本地存储：本次判断无法持久化";
    function save() {
      var next = { rating: Number(rating.value) || 0, note: note.value.trim().slice(0, 1000), status: status.value };
      if (!next.rating && !next.note && !next.status) delete data[id];
      else data[id] = next;
      message.textContent = available ? (persist() ? "已保存到本机浏览器" : "保存失败：本地存储不可用") : "未保存：本地存储不可用";
    }
    card.addEventListener("submit", function (event) { event.preventDefault(); save(); });
    card.querySelector("[data-clear-rating]").addEventListener("click", function () {
      rating.value = 0;
      rating.querySelectorAll("input").forEach(function (radio) { radio.checked = false; });
      save();
    });
    [rating, note, status].forEach(function (field) { field.addEventListener("change", save); });
  });
})();
</script>`;

function normalizeNearbySearch(value) {
  if (value === undefined || value === null || value === "") return ["地铁站"];
  let categories;
  if (typeof value === "string") categories = [value];
  else if (Array.isArray(value)) categories = value;
  else throw new Error("nearby_search 必须是字符串或字符串数组");
  categories = [...new Set(categories.map((v) => typeof v === "string" ? v.trim() : "").filter(Boolean))];
  if (!categories.length) throw new Error("nearby_search 不能为空");
  return categories;
}

function haversineKm(a, b) {
  const R = 6371;
  const rad = (d) => (Number(d) * Math.PI) / 180;
  const dLat = rad(b.lat - a.lat), dLng = rad(b.lng - a.lng);
  const s = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s));
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const mode = input.mode || "bus";
  const nearKw = input.nearby_search || "地铁站";
  const radius = Number(input.nearby_radius) || 1500;

  const communitiesIn = input.communities || [];
  if (!Array.isArray(communitiesIn) || communitiesIn.length < 2 || communitiesIn.length > 4) {
    console.error("小区数量必须为 2-4 个（communities 数组）");
    process.exit(2);
  }
  const categories = normalizeNearbySearch(input.nearby_search);
  if (input.nearby_radius !== undefined && (!Number.isFinite(Number(input.nearby_radius)) || Number(input.nearby_radius) <= 0)) {
    console.error("nearby_radius 必须是正数");
    process.exit(2);
  }
  const pts = resolvePoints(kitDir, [...communitiesIn, { name: input.workplace }], input.city);
  const communities = pts.slice(0, communitiesIn.length);
  const work = pts[pts.length - 1];

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  communities.forEach((c, i) => {
    push(`dir${i}`, { form: "dir", from: coordOf(c), to: coordOf(work), type: mode, zoom: 11 });
    categories.forEach((category, j) => {
      push(`near${i}-${j}`, { form: "search", keyword: category, lng: c.lng, lat: c.lat, radius, city: input.city, zoom: 13 });
    });
  });
  push("navWork", { form: "nav", lng: work.lng, lat: work.lat, dname: work.name, did: work.id, type: NAV_TYPE[mode] ?? 1 });

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;

  const rows = communities.map((c, i) => ({ c, i, km: haversineKm(c, work) })).sort((a, b) => a.km - b.km);
  const cards = rows.map(({ c, i, km }, rank) => `    <article class="cc">
      <div class="head"><h3>${esc(c.name)}</h3><span class="dist">直线 ${km.toFixed(1)} km → ${esc(work.name)}</span></div>
      <p class="addr">${esc(c.address || c.cityname || "")}</p>
      <div class="tags"><span class="tag green">${rank === 0 ? "直线更近" : `直线第 ${rank + 1} 近`}</span>${(c.highlights || []).map((h) => `<span class="tag">${esc(h)}</span>`).join("")}</div>
      ${poolFrame({ url: url(`dir${i}`), title: `${c.name} 到 ${work.name} ${MODE_LABEL[mode] || mode}路线`, height: 250 })}
      <div class="map-cap"><span><b>${MODE_LABEL[mode] || mode}路线</b> · ${esc(c.name)} → ${esc(work.name)}</span><a class="open" href="${esc(url(`dir${i}`))}" target="_blank" rel="noopener noreferrer">新窗口打开路线 ↗</a></div>
      ${categories.map((category, j) => `${poolFrame({ url: url(`near${i}-${j}`), title: `${c.name} 周边·${category}`, height: 220 })}
      <div class="map-cap"><span><b>周边检索 · ${esc(category)}</b>（${radius} m）</span><a class="open" href="${esc(url(`near${i}-${j}`))}" target="_blank" rel="noopener noreferrer">打开检索 ↗</a></div>`).join("\n")}
      <form class="judge" data-judge="${esc(c.name)}">
        <div class="row"><b>我的判断</b><span>只保存在本机浏览器，不会上传或自动生成</span></div>
        <div class="row"><span>评分</span><span class="stars">${[1, 2, 3, 4, 5].map((n) => `<label title="${n} 分"><input type="radio" name="rating-${i}" value="${n}" data-rating><span>★</span></label>`).join("")}</span><button type="button" class="btn" data-clear-rating>清除评分</button></div>
        <label class="row">备注<textarea maxlength="1000" data-note placeholder="例如：早高峰实测、采光、噪音等你自己的观察"></textarea></label>
        <div class="row"><label>状态<select data-status><option value="">未选择</option><option value="considering">考虑中</option><option value="shortlisted">已入围</option><option value="rejected">已排除</option></select></label><button class="btn primary" type="submit">保存判断</button><span class="save" data-save-state role="status"></span></div>
      </form>
    </article>`).join("\n");

  const title = input.title || `${input.city} 通勤对比`;
  const body = `<div class="page">
  <div class="topbar"><b>COMMUTE · 通勤对比</b><span>${esc(input.city)} · ${communities.length} 个候选 · ${communities.length * (1 + categories.length)} 张地图池</span></div>
  <p class="kicker">House Hunting · Commute & Amenities</p>
  <h1>${esc(title)}</h1>
  <p class="lede">工作地 <b>${esc(work.name)}</b>${work.address ? `（${esc(work.address)}）` : ""}。每个小区配 1 张${MODE_LABEL[mode] || mode}通勤路线图 + ${categories.length} 张周边检索图（${categories.map((c) => `「${esc(c)}」`).join("、")}）；直线距离仅用于粗略排序，真实通勤时长以地图路线为准。</p>
  <ul class="chips">
    ${rows.map(({ c, km }) => `<li>${esc(c.name)} · 直线 <b>${km.toFixed(1)} km</b></li>`).join("")}
    <li>${MODE_LABEL[mode] || mode}路线</li>
    <li>周边检索「${esc(nearKw)}」· ${radius} m</li>
  </ul>
  <div class="btn-row">
    <a class="btn primary" href="${esc(url("navWork"))}" target="_blank" rel="noopener noreferrer">导航到 ${esc(work.name)} →</a>
    <span class="muted" style="font-size:12.5px;align-self:center">共 ${communities.length * (1 + categories.length)} 张地图：滚到哪张哪张才加载，同屏最多 2 张存活</span>
  </div>
  <hr class="hr">
  <h2 class="sec">小区对比（按直线距离排序）</h2>
  <p class="sec-note">直线距离 = 小区与公司的球面直线距离，不等于道路里程或通勤耗时。</p>
  <div class="compare">
${cards}
  </div>
  <p class="note">说明：周边检索为「以小区为圆心、半径 ${radius} m」，按 ${categories.map((c) => `「${esc(c)}」`).join("、")} 分别检索，结果由高德返回；亮点标签由用户提供或联网核验后写入。下方评分、备注、状态仅由你填写并保存到本机浏览器 localStorage，不会上传，也不会自动生成。</p>
  <hr class="hr">
  <div class="split2">
    <div>
      <h2 class="sec">看房前核对清单</h2>
      <p class="sec-note">线上对比解决「哪片更近」，下面这些只能线下确认。</p>
      <ul class="checklist">
        <li><label><input type="checkbox"><span>早高峰按上方公交路线实测一次（以高德实时路线与耗时为最终参考）</span></label></li>
        <li><label><input type="checkbox"><span>小区步行到最近地铁站 / 公交站的出入口实测</span></label></li>
        <li><label><input type="checkbox"><span>周边商超、菜市场与夜间回家的路况</span></label></li>
        <li><label><input type="checkbox"><span>物业费、水电燃气、取暖方式与车位费用</span></label></li>
        <li><label><input type="checkbox"><span>合同条款：押金、租期、涨租与提前退租约定</span></label></li>
      </ul>
    </div>
    <div>
      <h2 class="sec">口径说明</h2>
      <p class="sec-note">页面上的数字与地图怎么来的，一次说清。</p>
      <ul class="tips">
        <li><b>直线距离</b>：小区与工作地的球面直线距离（Haversine），只用于粗略排序，不等于道路里程或通勤耗时。</li>
        <li><b>通勤路线</b>：高德嵌入地图的${MODE_LABEL[mode] || mode}方案快照（小区 → 工作地），真实高峰耗时以高德路线页为准。</li>
        <li><b>周边检索</b>：以小区为圆心、半径 ${radius} m，按 ${categories.map((c) => `「${esc(c)}」`).join("、")} 分别检索，结果由高德返回，不代表全部配套。</li>
        <li><b>我的判断</b>：评分（1-5）、备注、状态只由用户输入，存入本机浏览器 localStorage；存储不可用时明确提示未保存。</li>
      </ul>
    </div>
  </div>
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `通勤对比 · ${title}`, body, css: CSS, script: poolScheduler(2) + JUDGMENT_SCRIPT });
  const md = [
    `# ${title}`,
    "",
    `- 城市：${input.city} · 工作地：${work.name}（${work.address || ""}）`,
    `- 通勤方式：${MODE_LABEL[mode] || mode} · 周边检索：${nearKw}（${radius} m）`,
    "",
    "| 小区 | 直线距离 | 通勤路线地图 | 周边检索 URL |",
    "| --- | --- | --- | --- |",
    ...rows.map(({ c, i, km }) => `| ${c.name} | ${km.toFixed(1)} km | ${url(`dir${i}`)} | ${categories.map((category, j) => `${category}（${radius} m）：${url(`near${i}-${j}`)}`).join("<br>")} |`),
    "",
    "## 我的判断",
    "",
    "评分、备注与状态需在 HTML 页面亲手填写，保存在本机浏览器 localStorage，不上传、不自动生成；Markdown 不复制这些个人判断。",
    "",
    "## 看房前核对清单",
    "",
    "- [ ] 早高峰按上方${MODE_LABEL[mode] || mode}路线实测一次（以高德实时路线与耗时为最终参考）",
    "- [ ] 小区步行到最近地铁站 / 公交站的出入口实测",
    "- [ ] 周边商超、菜市场与夜间回家的路况",
    "- [ ] 物业费、水电燃气、取暖方式与车位费用",
    "- [ ] 合同条款：押金、租期、涨租与提前退租约定",
    "",
    `> 直线距离仅用于粗略排序，真实通勤时长以高德路线为准。地图版见同名 HTML；想自己改图：${EMBED_TOOL_URL}`,
    "",
  ].join("\n");

  const slug = input.slug || "house-hunting";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    resolved: pts.map((p) => ({ user: p.name, poi: p.resolvedName || p.name, address: p.address || "", id: p.id })),
    distancesKm: rows.map(({ c, km }) => ({ community: c.name, straightLineKm: Number(km.toFixed(1)) })),
    nearbyCategories: categories,
    judgments: { storage: "localStorage", key: "house-hunting-commute:judgments:v1", fabricated: false },
    maps: items.filter((i) => i.form !== "nav").map((i) => ({ form: i.form, label: i.label, keyword: i.keyword, ok: res[at[i.label]].ok })),
    pooled: true,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
