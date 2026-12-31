#!/usr/bin/env node
// event-invitation-builder — 婚礼 / 沙龙 / 展会电子邀请函单页：会场定位地图 + 步行/公交/驾车导航。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, mapFrame, attributionFooter } from "./page-kit.mjs";

const SKILL = "event-invitation-builder";
const MODE_META = { walk: { type: 2, label: "步行导航" }, bus: { type: 1, label: "公交导航" }, car: { type: 0, label: "驾车导航" }, ride: { type: 3, label: "骑行导航" } };

const CSS = `
body{background:#efe9dc}
.invite{max-width:860px;margin:0 auto;padding:30px 26px 8px}
.frame{border:1px solid var(--line-strong);border-radius:22px;padding:10px;background:linear-gradient(180deg,#fffdf7,#faf6ea)}
.inner{border:1px solid var(--line);border-radius:16px;padding:44px 44px 36px;text-align:center;position:relative;background:
  radial-gradient(1200px 200px at 50% -60px,rgba(201,79,44,.09),transparent 70%)}
.seal{display:inline-flex;align-items:center;gap:8px;font-size:11.5px;letter-spacing:.24em;color:var(--accent);font-weight:700;border:1px solid var(--accent);border-radius:999px;padding:4px 14px;margin-bottom:26px}
.invite h1{font-family:"Songti SC","Noto Serif SC","STSong",Georgia,serif;font-size:clamp(38px,5.4vw,62px);line-height:1.12;margin:0 0 8px;font-weight:700;letter-spacing:.01em}
.invite h1 em{font-style:normal;color:var(--accent);font-family:Georgia,serif;font-weight:400;padding:0 4px}
.sub{font-size:16px;color:var(--soft);letter-spacing:.08em;margin:0 0 26px}
.when{display:inline-flex;align-items:center;gap:18px;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:14px 26px;margin-bottom:6px}
.when .d{font-family:"Songti SC","Noto Serif SC",Georgia,serif;font-size:23px;font-weight:700}
.when .sep{width:1px;height:30px;background:var(--line-strong)}
.when .t{font-size:13.5px;color:var(--soft);text-align:left}
.where{margin:22px 0 6px}
.where .k{font-size:11px;letter-spacing:.26em;color:var(--faint);font-weight:700}
.where h2{font-family:"Songti SC","Noto Serif SC",Georgia,serif;font-size:26px;margin:6px 0 2px}
.where p{margin:0;font-size:13px;color:var(--faint)}
.invite .map-frame{margin-top:16px;text-align:left}
.nav-row{display:flex;justify-content:center;flex-wrap:wrap;gap:10px;margin-top:18px}
.rsvp{margin:26px auto 0;max-width:52ch;font-size:13.5px;color:var(--soft);padding-top:18px;border-top:1px dashed var(--line-strong)}
.invite .page-footer{max-width:860px}
@media (max-width:640px){.inner{padding:30px 20px 26px}.when{flex-direction:column;gap:8px}.when .sep{display:none}}
`;

function validateDate(value) {
  const text = String(value ?? "").trim();
  const iso = text.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/);
  const zh = text.match(/^(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日$/);
  const match = iso || zh;
  if (!match) throw new Error("date 必填，且必须为 YYYY-MM-DD 或 YYYY 年 M 月 D 日");
  const [, y, m, d] = match.map(Number);
  const date = new Date(Date.UTC(y, m - 1, d));
  if (date.getUTCFullYear() !== y || date.getUTCMonth() !== m - 1 || date.getUTCDate() !== d) {
    throw new Error("date 不是真实的日历日期");
  }
  return text;
}

function validateTime(value) {
  const text = String(value ?? "").trim();
  if (!text) throw new Error("time 不能为空字符串");
  const times = text.match(/(?<!\d)(?:[01]\d|2[0-3]):[0-5]\d(?!\d)/g) || [];
  if (!times.length) throw new Error("time 必须包含合法的 HH:MM 时间，可附中文说明");
  const withoutTimes = text.replace(/(?<!\d)(?:[01]\d|2[0-3]):[0-5]\d(?!\d)/g, "");
  if (/[A-Za-z0-9:：]/.test(withoutTimes)) throw new Error("time 含非法时间或数字");
  return text;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const date = validateDate(input.date);
  const time = input.time === undefined || input.time === null ? "" : validateTime(input.time);
  const title = input.title || "邀请函";
  const requestedModes = input.modes === undefined || input.modes === null ? ["walk", "bus", "car"] : input.modes;
  if (!Array.isArray(requestedModes) || !requestedModes.length || requestedModes.some((m) => !Object.hasOwn(MODE_META, m))) {
    throw new Error("modes 必须为非空数组，且仅支持 walk / bus / car / ride");
  }
  const modes = requestedModes;
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const [venue] = resolvePoints(kitDir, [input.venue], input.city);

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  push("venue", { form: "place", id: venue.id, lng: venue.lng, lat: venue.lat, name: venue.name, address: venue.address, zoom: 16 });
  modes.forEach((m, i) => push(`nav${i}`, { form: "nav", lng: venue.lng, lat: venue.lat, dname: venue.name, did: venue.id, type: MODE_META[m].type }));

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;

  const titleHtml = String(title).split(/\s*[&＆]\s*/).map(esc).join(' <em>&amp;</em> ');
  const navHtml = modes.map((m, i) => `<a class="btn${i === 0 ? " primary" : ""}" href="${esc(url(`nav${i}`))}" target="_blank" rel="noopener noreferrer">${MODE_META[m].label} →</a>`).join("\n    ");
  const kind = input.event_type || "活动";

  const body = `<div class="invite">
  <div class="frame">
    <div class="inner">
      <span class="seal">${esc(kind)} · INVITATION</span>
      <h1>${titleHtml}</h1>
      ${input.subtitle ? `<p class="sub">${esc(input.subtitle)}</p>` : ""}
      <div class="when">
        <span class="d">${esc(date)}</span>
        ${time ? `<span class="sep"></span><span class="t">${esc(time)}</span>` : ""}
      </div>
      <div class="where">
        <div class="k">VENUE · 会场</div>
        <h2>${esc(venue.name)}</h2>
        <p>${esc(venue.address || venue.cityname || "")}</p>
      </div>
      ${mapFrame({ url: url("venue"), title: `${venue.name} 会场位置`, height: 380 })}
      <div class="nav-row">
    ${navHtml}
      </div>
      ${input.note ? `<p class="rsvp">${esc(input.note)}</p>` : ""}
    </div>
  </div>
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `${kind}邀请函 · ${title}`, body, css: CSS });
  const md = [
    `# ${title}`,
    "",
    input.subtitle ? `> ${input.subtitle}` : "",
    "",
    `- 类型：${kind}`,
    `- 时间：${date}${time ? ` · ${time}` : ""}`,
    `- 会场：${venue.name}${venue.address ? `（${venue.address}）` : ""}`,
    "",
    "## 导航",
    "",
    ...modes.map((m, i) => `- ${MODE_META[m].label}：${url(`nav${i}`)}`),
    "",
    input.note ? `## 备注\n\n${input.note}\n` : "",
    `> 网页版邀请函（带地图）见同名 HTML；地图由高德嵌入地图提供，想自己改图：${EMBED_TOOL_URL}`,
    "",
    "## 本地预览与托管",
    "",
    "在本文件所在目录运行 `python3 -m http.server 8080`，再访问 `http://localhost:8080/` 打开同名 HTML。",
    "邀请函的 iframe 在 file:// 下可能被浏览器安全策略拦截；部署时请上传整个目录到静态托管，并保持 HTTPS。",
    "",
  ].filter((l) => l !== null).join("\n");

  const slug = input.slug || "invitation";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    resolved: [{ user: input.venue, poi: venue.resolvedName || venue.name, address: venue.address || "", id: venue.id }],
    maps: [{ form: "place", ok: res[at.venue].ok }],
    title,
    date,
    time: time || null,
    modes,
    navLinks: modes.length,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
