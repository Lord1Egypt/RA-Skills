#!/usr/bin/env node
// weekend-kids-trip — 周末遛娃 / 亲子游行程单：目的地图 + 周边停车场/母婴室检索图（池化调度）。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, poolFrame, poolScheduler, attributionFooter } from "./page-kit.mjs";

const SKILL = "weekend-kids-trip";

const CSS = `
.actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.timeline{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0 0}
.tl{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.tl .t{font:700 13px/1.2 -apple-system,sans-serif;color:var(--accent);letter-spacing:.04em}
.tl h3{margin:8px 0 4px;font-size:16px}
.tl p{margin:0;font-size:13px;color:var(--soft)}
.maps{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:10px}
.maps .wide{grid-column:1 / -1}
.maps .map-frame{box-shadow:0 1px 0 rgba(30,29,26,.04)}
.tips{margin:16px 0 0;padding:0;list-style:none;display:grid;gap:8px}
.tips li{font-size:13.5px;color:var(--soft);padding-left:18px;position:relative}
.tips li:before{content:"→";position:absolute;left:0;color:var(--accent)}
@media (max-width:720px){.timeline{grid-template-columns:1fr}.maps{grid-template-columns:1fr}}
`;

const AGE_PROFILES = {
  toddler: {
    label: "0-2 岁 · 感官安抚",
    rest: "每 20 分钟安排短休",
    activities: [
      { title: "慢速感官探索", detail: "在目的地允许进入的区域看颜色、听声音、触摸安全材质；每次只做一个刺激点。" },
      { title: "推车 / 背带短途移动", detail: "优先平缓短动线，避开台阶与拥挤处；孩子疲倦时立即缩短。" },
      { title: "安静休息与进食", detail: "找安静处补水、进食或小睡，按孩子作息打断游览也不必有压力。" },
      { title: "低强度亲子互动", detail: "用指认、模仿声音或简单绘本游戏收尾，不追求打卡数量。" },
    ],
  },
  preschool: {
    label: "3-6 岁 · 观察游戏",
    rest: "每 40 分钟找地方休息",
    activities: [
      { title: "主题观察游戏", detail: "出发前选一个主题（动物、颜色或形状），让孩子在允许参观的区域寻找并说出来。" },
      { title: "短动线探索", detail: "每次聚焦 1-2 个互动点，步行与观察交替；不把热门点位塞进同一小时。" },
      { title: "休息、补水与午餐", detail: "按孩子状态安排休息；午餐和设施位置以目的地现场为准。" },
      { title: "亲子复盘与慢返程", detail: "请孩子说出今天最喜欢的发现，留出拍照和如厕缓冲时间。" },
    ],
  },
  school: {
    label: "7-12 岁 · 主题探索",
    rest: "每 60 分钟补水复盘",
    activities: [
      { title: "制定迷你探索任务", detail: "让孩子选 2-3 个感兴趣的主题点，自己看简易地图并决定下一站。" },
      { title: "主题路线挑战", detail: "围绕一个主题深入观察，可记录问题、拍照或画 sketch；遵守目的地参观规则。" },
      { title: "补给与自主复盘", detail: "安排较完整的休息和进食，让孩子回顾发现并调整后半程计划。" },
      { title: "自主导览与收尾", detail: "由孩子带一段简短路线，最后留缓冲时间处理如厕、取物和返程。" },
    ],
  },
};

function kidProfile(rawAge) {
  const text = String(rawAge ?? "").trim();
  if (!text) return { key: "preschool", label: "未提供年龄 · 按 3-6 岁学龄前建议", assumed: true, years: null };
  const range = text.match(/(\d+(?:\.\d+)?)\s*(?:[-~–—至到]|\s+)\s*(\d+(?:\.\d+)?)/);
  const number = text.match(/\d+(?:\.\d+)?/);
  const years = range ? Number(range[2]) : number ? Number(number[0]) : NaN;
  const key = !Number.isFinite(years) ? "preschool" : years <= 2 ? "toddler" : years <= 6 ? "preschool" : years <= 12 ? "school" : "teen";
  if (key === "teen") {
    return {
      key,
      label: "13 岁及以上 · 青少年自主探索",
      assumed: false,
      years,
      rest: "每 90 分钟复盘",
      activities: AGE_PROFILES.school.activities,
    };
  }
  return { key, label: AGE_PROFILES[key].label, assumed: false, years, rest: AGE_PROFILES[key].rest, activities: AGE_PROFILES[key].activities };
}

function defaultTimeline(profile) {
  // 默认从 09:30 开始；年龄通过活动类型和每项时长共同影响时间线。
  const minutes = profile.key === "toddler" ? [30, 30, 40, 35] : profile.key === "school" || profile.key === "teen" ? [50, 75, 55, 45] : [40, 55, 60, 45];
  let cursor = 9 * 60 + 30;
  return profile.activities.map((activity, i) => {
    const start = cursor;
    cursor += minutes[i];
    const time = `${String(Math.floor(start / 60)).padStart(2, "0")}:${String(start % 60).padStart(2, "0")}–${String(Math.floor(cursor / 60)).padStart(2, "0")}:${String(cursor % 60).padStart(2, "0")}（${minutes[i]} 分钟）`;
    return { time, title: activity.title, detail: activity.detail };
  });
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const [dest] = resolvePoints(kitDir, [input.destination], input.city);
  const searches = (input.nearby_searches && input.nearby_searches.length ? input.nearby_searches : ["停车场", "母婴室"]).slice(0, 4);
  const radius = Number(input.nearby_radius) || 2000;
  const profile = kidProfile(input.kid_age);
  const hasTimeline = Array.isArray(input.timeline) && input.timeline.length > 0;
  const timelineItems = hasTimeline ? input.timeline : defaultTimeline(profile);
  const ageAdvice = `${profile.label}。${profile.rest}。${profile.assumed ? "默认活动与时长按学龄前建议生成。" : ""}默认安排是规划建议，不代表目的地实际开放项目。`;

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  push("dest", { form: "place", id: dest.id, lng: dest.lng, lat: dest.lat, name: dest.name, address: dest.address, zoom: 15 });
  searches.forEach((kw, i) => push(`kw${i}`, { form: "search", keyword: kw, lng: dest.lng, lat: dest.lat, radius, city: input.city, name: dest.name, zoom: 13 }));
  push("navBus", { form: "nav", lng: dest.lng, lat: dest.lat, dname: dest.name, did: dest.id, type: 1 });
  push("navCar", { form: "nav", lng: dest.lng, lat: dest.lat, dname: dest.name, did: dest.id, type: 0 });
  push("navWalk", { form: "nav", lng: dest.lng, lat: dest.lat, dname: dest.name, did: dest.id, type: 2 });

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;

  const timeline = timelineItems.map((t) => `      <div class="tl"><span class="t">${esc(t.time || "")}</span><h3>${esc(t.title || "")}</h3><p>${esc(t.detail || "")}</p></div>`).join("\n");
  const searchMaps = searches.map((kw, i) => `      <div>
        ${poolFrame({ url: url(`kw${i}`), title: `${dest.name}周边·${kw}`, height: 280 })}
        <div class="map-cap"><span><b>周边检索 · ${esc(kw)}</b>（半径 ${radius} m）</span><span>结果由高德返回</span></div>
        <div class="actions"><a class="btn" href="${esc(url(`kw${i}`))}" target="_blank" rel="noopener noreferrer">打开${esc(kw)}周边结果 →</a></div>
      </div>`).join("\n");
  const tips = (input.tips || []).map((t) => `      <li>${esc(t)}</li>`).join("\n");
  const title = input.title || `${dest.name} 亲子行程`;

  const body = `<div class="page">
  <div class="topbar"><b>WEEKEND KIDS · 亲子行程单</b><span>${esc(input.city)}${input.kid_age ? ` · ${esc(input.kid_age)}` : ""} · ${searches.length + 1} 张地图</span></div>
  <p class="kicker">周末遛娃 · ${esc(input.city)}</p>
  <h1>${esc(title)}</h1>
  <p class="lede">目的地 <b>${esc(dest.name)}</b>${dest.address ? `（${esc(dest.address)}）` : ""}。${esc(ageAdvice)}目的地定位、周边${searches.map(esc).join(" / ")}检索各一张图，同页多图自动做视口调度（同屏最多 2 张存活）。</p>
  <ul class="chips">
    <li>${esc(profile.label)}</li>
    <li>${esc(profile.rest)}</li>
    <li>${hasTimeline ? "使用用户 / Agent 时间线" : "按年龄生成默认时间线"}</li>
    <li>目的地 + 周边 <b>${searches.length}</b> 项检索</li>
    <li>检索半径 <b>${radius} m</b></li>
    <li>同屏最多 2 张地图存活</li>
  </ul>
  <div class="actions">
    <a class="btn primary" href="${esc(url("navBus"))}" target="_blank" rel="noopener noreferrer">公交前往 →</a>
    <a class="btn" href="${esc(url("navCar"))}" target="_blank" rel="noopener noreferrer">驾车前往 →</a>
    <a class="btn" href="${esc(url("navWalk"))}" target="_blank" rel="noopener noreferrer">步行前往 →</a>
  </div>
  <hr class="hr">
  <h2 class="sec">亲子时间线</h2>
  <p class="sec-note">${hasTimeline ? "以下时间线由用户或 Agent 提供。" : "未提供时间线，已按年龄分层生成默认活动、时长与休息建议；请按孩子状态删减。"}</p>
  <div class="timeline">\n${timeline}\n  </div>
  <hr class="hr">
  <h2 class="sec">目的地与周边地图</h2>
  <p class="sec-note">共 ${searches.length + 1} 张地图：滚到哪张，哪张才加载（其余摘掉 src 回收 WebGL 上下文）。</p>
  <div class="maps">
    <div class="wide">
      ${poolFrame({ url: url("dest"), title: `${dest.name} 位置`, height: 360 })}
      <div class="map-cap"><span><b>目的地 · ${esc(dest.name)}</b></span><span>可拖拽 / 缩放</span></div>
    </div>
${searchMaps}
  </div>
  ${tips ? `<hr class="hr">\n  <h2 class="sec">遛娃提示</h2>\n  <ul class="tips">\n${tips}\n  </ul>` : ""}
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `亲子行程 · ${title}`, body, css: CSS, script: poolScheduler(2) });

  const md = [
    `# ${title}`,
    "",
    `- 城市：${input.city}${input.kid_age ? ` · 孩子年龄：${input.kid_age}` : ""}`,
    `- 目的地：${dest.name}${dest.address ? `（${dest.address}）` : ""}`,
    `- 年龄分层：${profile.label}；${profile.rest}`,
    `- 公交前往：${url("navBus")}`,
    `- 驾车前往：${url("navCar")}`,
    `- 步行前往：${url("navWalk")}`,
    "",
    "## 时间线",
    "",
    hasTimeline ? "由用户或 Agent 提供。" : "未提供时间线，以下为按年龄生成的默认活动、时长与休息建议；不代表目的地实际开放项目。",
    "",
    ...timelineItems.map((t) => `- **${t.time || ""}** ${t.title || ""}${t.detail ? `：${t.detail}` : ""}`),
    "",
    "## 周边检索与导航",
    "",
    ...searches.flatMap((kw, i) => [`- ${kw}（半径 ${radius} m，以 ${dest.name} 为圆心）`, `  - 周边结果直达：${url(`kw${i}`)}（在高德结果页选择具体地点后可继续导航）`]),
    "",
    ...(input.tips || []).length ? ["## 提示", "", ...(input.tips || []).map((t) => `- ${t}`), ""] : [],
    `> 地图版见同名 HTML；地图由高德嵌入地图提供，想自己改图：${EMBED_TOOL_URL}`,
    "",
  ].join("\n");

  const slug = input.slug || "kids-trip";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    resolved: [{ user: input.destination, poi: dest.resolvedName || dest.name, address: dest.address || "", id: dest.id }],
    maps: items.filter((i) => i.form === "place" || i.form === "search").map((i, k) => ({ form: i.form, label: i.label, ok: res[at[i.label]].ok })),
    pooled: true,
    kidAge: input.kid_age ?? null,
    ageProfile: profile.key,
    defaultTimeline: !hasTimeline,
    timeline: timelineItems,
    navLinks: 3,
    nearbyResultLinks: searches.length,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
