#!/usr/bin/env node
// concert-survival-guide — 演唱会 / 音乐节观演指南：场馆定位 + 周边夜宵/地铁检索（池调度）+ 时间线。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, poolFrame, poolScheduler, attributionFooter } from "./page-kit.mjs";

const SKILL = "concert-survival-guide";

const CSS = `
.ticket{background:#1e1d1a;color:#f5f2ea;border-radius:18px;padding:24px 26px;display:grid;grid-template-columns:1fr auto;gap:18px;align-items:center;margin:6px 0 16px}
.ticket .k{font-size:11.5px;letter-spacing:.22em;color:#e58a6f;font-weight:700}
.ticket h2{font-family:"Songti SC","Noto Serif SC",Georgia,serif;font-size:28px;margin:6px 0 4px;line-height:1.2}
.ticket p{margin:0;color:#bfb9a9;font-size:13.5px}
.ticket .stub{border-left:1px dashed #5b574d;padding-left:20px;text-align:right;font-size:12.5px;color:#bfb9a9;line-height:1.8}
.ticket .stub b{display:block;font:700 22px/1.1 Georgia,serif;color:#f5f2ea}
.schedule{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:6px}
.tl{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 15px;position:relative}
.tl .t{font:700 13px/1.2 -apple-system,sans-serif;color:var(--accent);letter-spacing:.05em}
.tl h3{margin:8px 0 4px;font-size:16px}
.tl p{margin:0;font-size:12.5px;color:var(--soft)}
.maps{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:10px}
.maps .wide{grid-column:1 / -1}
.tips{margin:0;padding:0;list-style:none;display:grid;gap:8px}
.tips li{font-size:13.5px;color:var(--soft);padding-left:18px;position:relative}
.tips li:before{content:"→";position:absolute;left:0;color:var(--accent)}
@media (max-width:720px){.ticket{grid-template-columns:1fr}.ticket .stub{border-left:0;padding-left:0;text-align:left}.schedule{grid-template-columns:1fr 1fr}.maps{grid-template-columns:1fr}}
`;

function parseDate(value) {
  if (value === undefined || value === null || value === "") return null;
  const text = String(value).trim();
  const m = text.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) throw new Error("date 必须为 YYYY-MM-DD 格式的真实日历日期");
  const y = Number(m[1]), month = Number(m[2]), day = Number(m[3]);
  const date = new Date(Date.UTC(y, month - 1, day));
  if (date.getUTCFullYear() !== y || date.getUTCMonth() !== month - 1 || date.getUTCDate() !== day) {
    throw new Error(`date 不是有效日历日期：${text}`);
  }
  return text;
}

function parseTime(value, field) {
  if (value === undefined || value === null || value === "") return null;
  const text = String(value).trim();
  const m = text.match(/^(\d{2}):(\d{2})$/);
  if (!m || Number(m[1]) > 23 || Number(m[2]) > 59) throw new Error(`${field} 必须为 HH:mm（24 小时制）`);
  return Number(m[1]) * 60 + Number(m[2]);
}

function formatMinutes(total) {
  const normalized = ((total % 1440) + 1440) % 1440;
  return `${String(Math.floor(normalized / 60)).padStart(2, "0")}:${String(normalized % 60).padStart(2, "0")}`;
}

function defaultTimeline(start, end) {
  const estimatedEnd = end === null;
  const endAt = end === null ? start + 180 : end;
  const crossesMidnight = endAt >= 1440 || endAt < start;
  const dayLabel = crossesMidnight ? "（次日，跨日）" : "";
  const endText = `${formatMinutes(endAt)}${estimatedEnd ? "（估算，未提供 end_time）" : ""}`;
  return [
    { time: `${formatMinutes(start - 60)}（建议提前 60 分钟）`, title: "到场", detail: "为交通、安检与找入口预留缓冲；具体开放时间以官方公告为准。" },
    { time: `${formatMinutes(start - 30)}（建议提前 30 分钟）`, title: "入场", detail: "按现场标识与工作人员指引入场；不预设安检规则或禁带物品清单。" },
    { time: `${endText}${dayLabel}`, title: "散场", detail: "先确认返程方式与交通运营状态，再决定是否停留夜宵或排队打车。" },
  ];
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const date = parseDate(input.date);
  const start = parseTime(input.start_time, "start_time");
  const end = parseTime(input.end_time, "end_time");
  if (start === null && end !== null) throw new Error("提供 end_time 时必须同时提供 start_time");
  const [venue] = resolvePoints(kitDir, [input.venue], input.city);
  const searches = (input.nearby_searches && input.nearby_searches.length ? input.nearby_searches : ["夜宵", "地铁站"]).slice(0, 4);
  const radius = Number(input.nearby_radius) || 2000;
  const hasTimeline = Array.isArray(input.timeline) && input.timeline.length > 0;
  const timelineItems = hasTimeline ? input.timeline : start === null ? [] : defaultTimeline(start, end);
  const crossesMidnight = start !== null && end !== null && end < start;
  const estimatedEnd = !hasTimeline && start !== null && end === null;
  const eventName = typeof input.event_name === "string" && input.event_name.trim() ? input.event_name.trim() : "未提供";
  const scheduleText = [date || "日期未提供", start !== null ? `开始 ${formatMinutes(start)}` : "开始时间未提供", end !== null ? `结束 ${formatMinutes(end)}${crossesMidnight ? "（次日）" : ""}` : "结束时间未提供"].join(" · ");
  const risks = [
    "散场时段场馆周边可能瞬时人流增加，出口与站台以现场指引为准。",
    "打车需求可能集中，排队时间与价格无法预先保证；优先确认正规上车点。",
    "深夜或跨日结束时，地铁、公交可能已停止运营或调整班次；必须另查官方交通信息。",
    "夜间独行或临时改签、变更离场方式时，先告知可信任联系人并选择明亮、有人值守的区域。",
  ];
  const boundaries = [
    "未提供官方 end_time 时，默认时间线只能按 start_time + 3 小时估算，不能当作实际散场时间。",
    "跨日、深夜、交通停运或大型活动临时管制场景，不适用默认返程建议；请以主办方和交通运营方公告为准。",
    "本指南不提供艺人、歌单、安检、票务、医疗或实时交通承诺；未核实信息不写成事实。",
  ];

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  push("venue", { form: "place", id: venue.id, lng: venue.lng, lat: venue.lat, name: venue.name, address: venue.address, zoom: 15 });
  searches.forEach((kw, i) => push(`kw${i}`, { form: "search", keyword: kw, lng: venue.lng, lat: venue.lat, radius, city: input.city, zoom: 13 }));
  push("navBus", { form: "nav", lng: venue.lng, lat: venue.lat, dname: venue.name, did: venue.id, type: 1 });
  push("navCar", { form: "nav", lng: venue.lng, lat: venue.lat, dname: venue.name, did: venue.id, type: 0 });

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;

  const timeline = timelineItems.map((t) => `      <div class="tl"><span class="t">${esc(t.time || "")}</span><h3>${esc(t.title || "")}</h3><p>${esc(t.detail || "")}</p></div>`).join("\n");
  const tips = (input.tips || []).map((t) => `      <li>${esc(t)}</li>`).join("\n");
  const riskHtml = risks.map((t) => `      <li>${esc(t)}</li>`).join("\n");
  const boundaryHtml = boundaries.map((t) => `      <li>${esc(t)}</li>`).join("\n");
  const searchMaps = searches.map((kw, i) => `      <div>
        ${poolFrame({ url: url(`kw${i}`), title: `${venue.name}周边·${kw}`, height: 300 })}
        <div class="map-cap"><span><b>周边检索 · ${esc(kw)}</b>（${radius} m）</span><span>结果由高德返回</span></div>
      </div>`).join("\n");

  const title = input.title || `${venue.name} 观演指南`;
  const body = `<div class="page">
  <div class="topbar"><b>LIVE · 观演生存指南</b><span>${esc(input.city)} · ${searches.length + 1} 张地图 · 池调度</span></div>
  <p class="kicker">Concert Survival Guide · ${esc(input.city)}</p>
  <h1>${esc(title)}</h1>
  <div class="ticket">
    <div>
      <div class="k">EVENT · 活动信息</div>
      <h2>${esc(eventName)}</h2>
      <p>${esc(scheduleText)}</p>
      <p>场馆：${esc(venue.name)} · ${esc(venue.address || venue.cityname || "")}</p>
    </div>
    <div class="stub">
      <b>${esc(input.city)}</b>
      ${esc(date || "日期未提供")}<br>${esc(start !== null ? `开始 ${formatMinutes(start)}` : "开始时间未提供")}<br>${esc(end !== null ? `结束 ${formatMinutes(end)}${crossesMidnight ? "（次日）" : ""}` : "结束时间未提供")}<br>
      周边 ${searches.map(esc).join(" / ")}
    </div>
  </div>
  <div class="btn-row">
    <a class="btn primary" href="${esc(url("navBus"))}" target="_blank" rel="noopener noreferrer">公交去场馆 →</a>
    <a class="btn" href="${esc(url("navCar"))}" target="_blank" rel="noopener noreferrer">驾车去场馆 →</a>
  </div>
  ${timeline ? `<hr class="hr">\n  <h2 class="sec">到场 → 散场时间线</h2>\n  <p class="sec-note">${hasTimeline ? "以下时间线由用户或 Agent 提供。" : "未提供 timeline，以下按 start_time 生成；结束时间未提供时为明确标注的估算。"} ${estimatedEnd ? "当前散场时间为估算，不代表官方安排。" : ""}时间与交通安排以主办方官方公告为准。</p>\n  <div class="schedule">\n${timeline}\n  </div>` : `<hr class="hr">\n  <h2 class="sec">时间线未生成</h2>\n  <p class="sec-note">未提供 timeline 或 start_time，不能可靠推算到场与散场时间；请补充官方时间。</p>`}
  <hr class="hr">
  <h2 class="sec">散场风险</h2>
  <p class="sec-note">以下是一般性风险提示，不是对本次活动人流、交通或安保状况的确认。</p>
  <ul class="tips">\n${riskHtml}\n  </ul>
  <hr class="hr">
  <h2 class="sec">不适用边界</h2>
  <ul class="tips">\n${boundaryHtml}\n  </ul>
  <hr class="hr">
  <h2 class="sec">场馆与周边地图</h2>
  <p class="sec-note">共 ${searches.length + 1} 张地图：滚到哪张哪张才加载（同屏最多 2 张存活）。</p>
  <div class="maps">
    <div class="wide">
      ${poolFrame({ url: url("venue"), title: `${venue.name} 位置`, height: 360 })}
      <div class="map-cap"><span><b>场馆 · ${esc(venue.name)}</b></span><span>可拖拽 / 缩放</span></div>
    </div>
${searchMaps}
  </div>
  ${tips ? `<hr class="hr">\n  <h2 class="sec">观演提示</h2>\n  <ul class="tips">\n${tips}\n  </ul>` : ""}
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `观演指南 · ${title}`, body, css: CSS, script: poolScheduler(2) });
  const md = [
    `# ${title}`,
    "",
    `- 城市：${input.city}`,
    `- 活动：${eventName}`,
    `- 日期：${date || "未提供"}`,
    `- 开始：${start !== null ? formatMinutes(start) : "未提供"}`,
    `- 结束：${end !== null ? `${formatMinutes(end)}${crossesMidnight ? "（次日）" : ""}` : "未提供"}`,
    `- 场馆：${venue.name}${venue.address ? `（${venue.address}）` : ""}`,
    `- 公交去场馆：${url("navBus")}`,
    `- 驾车去场馆：${url("navCar")}`,
    "",
    "## 时间线",
    "",
    hasTimeline ? "由用户或 Agent 提供。" : start === null ? "未提供 timeline 或 start_time，无法生成默认时间线。" : "未提供 timeline，按 start_time 生成默认到场/入场/散场时间。",
    "",
    ...timelineItems.map((t) => `- **${t.time || ""}** ${t.title || ""}${t.detail ? `：${t.detail}` : ""}`),
    ...(estimatedEnd ? ["", "> 注意：end_time 未提供，散场时间是 start_time + 3 小时的估算，不代表官方安排。"] : []),
    "",
    "## 散场风险",
    "",
    "以下为一般性风险提示，不是对本次活动事实的确认。",
    "",
    ...risks.map((t) => `- ${t}`),
    "",
    "## 不适用边界",
    "",
    ...boundaries.map((t) => `- ${t}`),
    "",
    "## 周边检索",
    "",
    ...searches.map((kw) => `- ${kw}（${radius} m）`),
    "",
    ...(input.tips || []).length ? ["## 观演提示", "", ...(input.tips || []).map((t) => `- ${t}`), ""] : [],
    `> 地图版见同名 HTML；地图由高德嵌入地图提供，想自己改图：${EMBED_TOOL_URL}`,
    "",
  ].join("\n");

  const slug = input.slug || "concert-guide";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    resolved: [{ user: input.venue, poi: venue.resolvedName || venue.name, address: venue.address || "", id: venue.id }],
    maps: items.filter((i) => i.form !== "nav").map((i) => ({ form: i.form, label: i.label, ok: res[at[i.label]].ok })),
    pooled: true,
    event: { name: eventName, date, start_time: start !== null ? formatMinutes(start) : null, end_time: end !== null ? formatMinutes(end) : null, crossesMidnight },
    defaultTimeline: !hasTimeline && start !== null,
    estimatedEnd,
    departureRisks: risks.length,
    boundaries: boundaries.length,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
