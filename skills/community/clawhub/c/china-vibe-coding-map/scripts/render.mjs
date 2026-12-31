#!/usr/bin/env node
// china-vibe-coding-map — Google Maps → 高德嵌入地图；项目只读扫描、显式 --apply 备份后替换、自动复查。
import { existsSync, lstatSync, mkdirSync, writeFileSync, readFileSync, readdirSync, copyFileSync, realpathSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, poolFrame, poolScheduler, attributionFooter } from "./page-kit.mjs";

const SKILL = "china-vibe-coding-map";
const STACKS = new Set(["html", "react", "next", "vue"]);
const SOURCE_EXT = new Set([".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".md", ".mdx"]);
const SKIP_DIRS = new Set(["node_modules", ".git", ".next", ".nuxt", "dist", "build", "coverage", ".cache", ".china-vibe-coding-map-backups"]);
const MAX_FILE_BYTES = 2 * 1024 * 1024;
const MATCHERS = [
  { type: "google_maps_embed", pattern: /google\.com\/maps\/embed|maps\.google\.(?:com|cn)\/maps\/embed/gi },
  { type: "google_maps_script", pattern: /maps\.googleapis\.com\/maps\/api\/js/gi },
  { type: "google_maps_js_api", pattern: /\bgoogle\.maps\.(?:Map|Marker|InfoWindow|places)\b/g },
  { type: "google_maps_loader", pattern: /@googlemaps\/js-api-loader|google-maps-react|\bGoogleMap\b/g },
  { type: "google_maps_other_reference", pattern: /(?:googleapis\.com\/maps|maps\.google\.(?:com|cn))/gi },
];

const CSS = `
.ba{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:8px}
.ba>*,.demo .grid>*{min-width:0}
.code{background:#1e1d1a;color:#e9e4d6;border-radius:14px;padding:14px 16px;font:12px/1.6 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;overflow:auto;max-height:300px;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-all;border:1px solid #2f2d28}
.code .cap{display:flex;justify-content:space-between;gap:8px;font:700 11px/1.4 -apple-system,sans-serif;letter-spacing:.12em;margin-bottom:8px}
.code.bad .cap{color:#ff8a6b}.code.good .cap{color:#7fd6b7}
.demo{background:#fffdf7;border:1px solid var(--line);border-radius:18px;padding:18px;margin-top:10px}
.demo .store{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:10px}
.demo .store h3{margin:0;font-family:"Songti SC","Noto Serif SC",Georgia,serif;font-size:22px}
.demo .store span{font-size:12.5px;color:var(--faint)}
.demo .grid{display:grid;grid-template-columns:1.2fr .8fr;gap:12px}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:8px}
.step{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.step .n{font:700 12px/1 Georgia,serif;color:var(--accent);letter-spacing:.08em}
.step h3{margin:8px 0 4px;font-size:16px}.step p{margin:0;font-size:13px;color:var(--soft)}
.prompt{margin-top:14px;background:#f0ece1;border:1px dashed var(--line-strong);border-radius:12px;padding:12px 14px;font:12.5px/1.7 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-all;color:#3d3a32;max-width:100%}
table.scan{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:10px}
table.scan th,table.scan td{text-align:left;border-bottom:1px solid var(--line);padding:8px 6px;vertical-align:top}
table.scan th{color:var(--faint);font-weight:600}
@media (max-width:820px){.ba,.steps,.demo .grid{grid-template-columns:1fr}}
`;

function fail(message) {
  console.error(message);
  process.exit(2);
}

function normalizeStack(value) {
  const stack = value === undefined || value === null || value === "" ? "html" : String(value).trim().toLowerCase();
  if (!STACKS.has(stack)) fail(`未知 stack：${stack}；仅支持 html / react / next / vue`);
  return stack;
}

function resolveProject(value, apply) {
  if (value === undefined || value === null || value === "") {
    if (apply) fail("--apply 必须同时提供 --project 项目路径");
    return null;
  }
  const project = resolve(String(value));
  if (!existsSync(project)) fail(`project 不存在：${project}`);
  const stat = lstatSync(project);
  if (!stat.isDirectory() || stat.isSymbolicLink()) fail(`project 必须是存在的真实目录（不能是符号链接）：${project}`);
  return { path: project, real: realpathSync(project) };
}

function isInside(parent, child) {
  return child === parent || child.startsWith(parent + sep);
}

function sourceFiles(project) {
  const files = [];
  function walk(dir) {
    const entries = readdirSync(dir, { withFileTypes: true });
    for (const entry of entries) {
      if (entry.isSymbolicLink()) continue;
      const full = join(dir, entry.name);
      if (entry.isDirectory()) {
        if (!SKIP_DIRS.has(entry.name) && !/^\.china-vibe-coding-map-backups-/.test(entry.name)) walk(full);
      } else if (entry.isFile() && SOURCE_EXT.has(entry.name.slice(entry.name.lastIndexOf(".")).toLowerCase())) {
        try {
          const stat = lstatSync(full);
          const name = entry.name.toLowerCase();
          if (/\.(?:env)(?:\.[^/]*)?$|(?:^|[._-])(?:secret|secrets|credentials|private[._-]?key)(?:[._-]|$)/.test(name)) continue;
          if (stat.size <= MAX_FILE_BYTES) files.push(full);
        } catch { /* unreadable files are not scanned */ }
      }
    }
  }
  walk(project.path);
  return files;
}

// Only paths, match categories and counts are returned. Source snippets and environment/secret files are never read or emitted.
function scanProject(project) {
  if (!project) return null;
  const files = [];
  const totals = Object.fromEntries(MATCHERS.map((m) => [m.type, 0]));
  let total = 0;
  for (const file of sourceFiles(project)) {
    const ext = file.slice(file.lastIndexOf(".")).toLowerCase();
    const base = file.slice(file.lastIndexOf(sep) + 1).toLowerCase();
    if (/\.(?:env)(?:\.[^/]*)?$|(?:^|[._-])(?:secret|secrets|credentials|private[._-]?key)(?:[._-]|$)/.test(base)) continue;
    if (!isInside(project.real, realpathSync(file))) continue;
    const source = readFileSync(file, "utf8");
    const counts = {};
    for (const { type, pattern } of MATCHERS) {
      pattern.lastIndex = 0;
      const count = (source.match(pattern) || []).length;
      if (count) { counts[type] = count; totals[type] += count; total += count; }
    }
    const displayPath = relative(project.path, file) || ".";
    if (displayPath === ".." || displayPath.startsWith(".." + sep)) continue;
    if (Object.keys(counts).length) files.push({ path: displayPath, matches: counts });
  }
  return { mode: "read-only", project: project.path, total, byType: totals, files, contentReported: false };
}

function snippetFor(stack, iframe, label) {
  const title = esc(label);
  if (stack === "html") return iframe;
  const srcMatch = iframe.match(/\bsrc="([^"]+)"/);
  if (!srcMatch) fail("地图工具未返回可替换的 iframe src");
  const src = srcMatch[1].replace(/&amp;/g, "&");
  if (stack === "react" || stack === "next") {
    const directive = stack === "next" ? '"use client";\n\n' : "";
    return `${directive}export default function ${stack === "next" ? "AmapEmbed" : "MapEmbed"}() {\n  return (\n    <div className="map-frame" style={{ height: 396 }}>\n      <iframe\n        src=${JSON.stringify(src)}\n        title=${JSON.stringify(label)}\n        width="100%"\n        height="100%"\n        style={{ border: 0 }}\n        allowFullScreen\n        referrerPolicy="strict-origin-when-cross-origin"\n      />\n    </div>\n  );\n}\n// title: ${title.replace(/</g, "&lt;")}`;
  }
  return `<template>\n  <div class="map-frame" style="height:396px">\n    <iframe\n      :src=${JSON.stringify(src)}\n      title=${JSON.stringify(label)}\n      width="100%"\n      height="100%"\n      style="border:0"\n      allowfullscreen\n      referrerpolicy="strict-origin-when-cross-origin"\n    ></iframe>\n  </div>\n</template>`;
}

function applyProject(project, iframe, stack, outDir) {
  if (!project) fail("内部错误：apply 需要 project");
  const changed = [];
  const skipped = [];
  for (const file of sourceFiles(project)) {
    if (!isInside(project.real, realpathSync(file))) continue;
    const ext = file.slice(file.lastIndexOf(".")).toLowerCase();
    if (ext !== ".html" && ext !== ".htm") {
      // JS/JSX/TS/TSX/Vue replacements need component-level context; report rather than performing unsafe broad rewrites.
      const source = readFileSync(file, "utf8");
      if (MATCHERS.some(({ pattern }) => { pattern.lastIndex = 0; return pattern.test(source); })) skipped.push(relative(project.path, file));
      continue;
    }
    const source = readFileSync(file, "utf8");
    if (!/google\.com\/maps\/embed|maps\.google\.(?:com|cn)\/maps\/embed/i.test(source)) {
      if (MATCHERS.some(({ pattern }) => { pattern.lastIndex = 0; return pattern.test(source); })) skipped.push(relative(project.path, file));
      continue;
    }
    const stamp = new Date().toISOString().replace(/[:.]/g, "-");
    const backup = join(project.path, ".china-vibe-coding-map-backups-" + stamp, relative(project.path, file));
    mkdirSync(dirname(backup), { recursive: true });
    copyFileSync(file, backup);
    const next = source.replace(/<iframe\b[^>]*\bsrc\s*=\s*(["'])https?:\/\/(?:www\.)?google\.com\/maps\/embed[^"']*\1[^>]*>\s*<\/iframe>/gi, iframe);
    if (next === source) { skipped.push(relative(project.path, file)); continue; }
    writeFileSync(file, next);
    changed.push({ path: relative(project.path, file), backup: relative(project.path, backup) });
  }
  return { mode: "apply", stack, changed, skipped, note: "仅替换 HTML 中完整的 Google Maps embed iframe；其他引用保留并列入残留复查" };
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const stack = normalizeStack(input.stack);
  const apply = args.apply === true;
  if (args.apply !== undefined && args.apply !== true) fail("--apply 是无值开关；不提供时默认只生成报告");
  const project = resolveProject(input.project, apply);
  // Fail fast before any network/map work; apply also needs the project to exist.
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const [place] = resolvePoints(kitDir, [input.place], input.city);
  const keyword = input.keyword || "咖啡";

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  push("place", { form: "place", id: place.id, lng: place.lng, lat: place.lat, name: place.name, address: place.address, zoom: 16, width: 760, height: 360, title: `${place.name} 位置` });
  push("near", { form: "search", keyword, lng: place.lng, lat: place.lat, radius: 1500, city: input.city, zoom: 13, width: 480, height: 360, title: `周边${keyword}` });
  push("nav", { form: "nav", lng: place.lng, lat: place.lat, dname: place.name, did: place.id, type: 1 });

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;
  const iframe = res[at.place].iframe || `<iframe src="${esc(url("place"))}" width="600" height="450" style="border:0" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" title="${esc(place.name)} 位置"></iframe>`;
  const snippet = snippetFor(stack, iframe, `${place.name} 位置`);
  const beforeSnippet = input.before || `<iframe src="https://www.google.com/maps/embed?pb=..." width="600" height="450" style="border:0" loading="lazy"></iframe>`;
  const title = input.title || "把 Google Maps 换成国内能打开的高德嵌入地图";
  const beforeScan = scanProject(project);
  const applyResult = apply ? applyProject(project, iframe, stack, outDir) : null;
  // Automatic post-change residual check. Backup copies are deliberately excluded from sourceFiles().
  const afterScan = scanProject(project);

  const prompt = stack === "html"
    ? `把项目 HTML 中完整的 Google Maps embed iframe 替换为下面这段高德嵌入地图 iframe，沿用原宽高与 class，不要改其它布局：\n\n${iframe}`
    : `目标技术栈为 ${stack}。把地图组件改为以下对应框架代码；仅嵌入地图替换，不要宣称完成 Google Maps JS SDK 全量迁移：\n\n${snippet}`;

  const scanRows = (scan) => scan ? scan.files.map((f) => `<tr><td>${esc(f.path)}</td><td>${Object.entries(f.matches).map(([type, count]) => `${esc(type)} × ${count}`).join("<br>")}</td></tr>`).join("") : `<tr><td colspan="2">未提供 project，未扫描项目目录</td></tr>`;
  const scanMarkdown = (scan) => !scan ? ["未提供 project；只生成替换指南，未读取任何项目文件。"] : [
    `- 模式：${scan.mode}`,
    `- 项目：${scan.project}`,
    `- 匹配总数：${scan.total}`,
    ...Object.entries(scan.byType).filter(([, count]) => count).map(([type, count]) => `- ${type}：${count}`),
    "",
    "| 文件路径（相对项目） | 匹配类型与计数 |",
    "| --- | --- |",
    ...scan.files.map((f) => `| ${f.path} | ${Object.entries(f.matches).map(([type, count]) => `${type} × ${count}`).join("<br>")} |`),
    "",
    "只报告路径、匹配类型与计数，不输出源码、片段或任何密钥内容。",
  ];

  const body = `<div class="page">
  <div class="topbar"><b>VIBE CODING · 地图替换</b><span>${esc(input.city)} · ${esc(stack)} · ${apply ? "apply（已备份）" : "默认只读报告"}</span></div>
  <p class="kicker">China-ready map for AI-built sites</p>
  <h1>${esc(title)}</h1>
  <p class="lede">把 Google Maps 嵌入地图换成免 Key 高德嵌入地图。下方 AFTER 是 <b>${esc(stack)}</b> 对应代码；${project ? "项目扫描仅报告文件路径、匹配类型与计数。" : "未提供 project，不读取项目文件。"}</p>
  <ul class="chips"><li>stack：<b>${esc(stack)}</b></li><li>项目模式：<b>${apply ? "--apply" : "只读"}</b></li><li>免 Key · 免 SDK</li><li><b>platform=pc</b> 已在 URL 内</li><li>示例地点：${esc(place.name)}</li></ul>
  <h2 class="sec">Before / After</h2>
  <div class="ba">
    <div class="code bad"><div class="cap"><span>BEFORE · Google Maps</span><span>待替换</span></div>${esc(beforeSnippet)}</div>
    <div class="code good"><div class="cap"><span>AFTER · ${esc(stack)}</span><span>对应技术栈代码</span></div>${esc(snippet)}</div>
  </div>
  <hr class="hr">
  <h2 class="sec">项目扫描${apply ? "与修改结果" : "（只读）"}</h2>
  ${apply ? `<p class="sec-note">本次修改 ${applyResult.changed.length} 个文件，每个修改文件均先备份；未安全替换的引用 ${applyResult.skipped.length} 个文件，见复查结果。</p>` : `<p class="sec-note">默认不修改项目。只有用户明确传入 --apply 才写入项目并先备份。</p>`}
  <table class="scan"><thead><tr><th>文件路径</th><th>匹配类型与计数</th></tr></thead><tbody>${scanRows(afterScan || beforeScan)}</tbody></table>
  <hr class="hr">
  <h2 class="sec">替换后的落地页效果</h2>
  <p class="sec-note">以下地图与 AFTER 使用同一条高德 URL，2 张图池调度，同屏最多 2 张存活。</p>
  <div class="demo"><div class="store"><h3>${esc(place.name)}</h3><span>${esc(place.address || input.city)} · 由嵌入地图提供定位</span></div><div class="grid">
    <div>${poolFrame({ url: url("place"), title: `${place.name} 位置`, height: 320 })}<div class="map-cap"><span><b>地点定位 · ${esc(place.name)}</b></span><span>place 形态</span></div></div>
    <div>${poolFrame({ url: url("near"), title: `周边${keyword}`, height: 320 })}<div class="map-cap"><span><b>周边检索 · ${esc(keyword)}</b></span><span>search 形态</span></div></div>
  </div></div>
  <hr class="hr">
  <h2 class="sec">三步替换</h2>
  <div class="steps">
    <div class="step"><span class="n">STEP 01</span><h3>安全扫描</h3><p>读取项目文本文件，只输出路径、Google Maps 引用类型与计数；不输出源码或密钥。</p></div>
    <div class="step"><span class="n">STEP 02</span><h3>按 stack 替换</h3><p>使用 ${esc(stack)} 对应代码。apply 仅替换完整 HTML embed iframe，修改前备份原文件。</p></div>
    <div class="step"><span class="n">STEP 03</span><h3>自动复查</h3><p>修改后再次只读扫描，残留计数不为 0 时明确保留问题，不宣称全部迁移完成。</p></div>
  </div>
  <div class="prompt">${esc(prompt)}</div>
  <div class="btn-row" style="margin-top:14px"><a class="btn primary" href="${esc(url("nav"))}" target="_blank" rel="noopener noreferrer">示例地点导航 →</a><a class="btn" href="${EMBED_TOOL_URL}" target="_blank" rel="noopener noreferrer">用嵌入地图生成工具改图</a></div>
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `Vibe Coding 地图替换 · ${place.name}`, body, css: CSS, script: poolScheduler(2) });
  const applyMd = applyResult ? [
    "## Apply 结果",
    "",
    `- 技术栈：${applyResult.stack}`,
    `- 已修改：${applyResult.changed.length} 个文件`,
    ...applyResult.changed.map((c) => `- ${c.path}（备份：${c.backup}）`),
    `- 未安全替换：${applyResult.skipped.length} 个文件`,
    ...applyResult.skipped.map((p) => `- ${p}`),
    "",
    applyResult.note,
    "",
  ] : ["## 项目模式", "", "未传 --apply：只生成报告，没有修改项目文件。", ""];
  const md = [
    `# ${title}`,
    "",
    `> 示例地点：${place.name}（${input.city}）· stack：${stack} · 免 Key 高德嵌入地图`,
    "",
    "## 为什么打不开",
    "",
    "Google Maps iframe 或 JS SDK 在国内网络通常无法访问。本技能只替换嵌入型地图，不做 JS SDK 全量迁移。",
    "",
    "## Before",
    "",
    "```html", beforeSnippet, "```",
    "",
    `## After（${stack}）`,
    "",
    `\`\`\`${stack === "html" ? "html" : stack === "vue" ? "vue" : "jsx"}`,
    snippet,
    "```",
    "",
    "## 可以喂给 AI 编程工具的替换指令",
    "",
    "```text", prompt, "```",
    "",
    "## 修改前项目扫描",
    "",
    ...scanMarkdown(beforeScan),
    "",
    ...applyMd,
    "## 自动复查（修改后 / 最终状态）",
    "",
    ...scanMarkdown(afterScan),
    "",
    "## 复查清单",
    "",
    "- [ ] 上方最终残留匹配总数为 0；不为 0 时继续处理列出的文件",
    "- [ ] 新 iframe 的 src 带 platform=pc，且由内置 build-embed.js 生成",
    "- [ ] 同页多图按视口池调度，同屏最多 2 张",
    "- [ ] 国内网络下用真实浏览器验证底图渲染",
    "",
    `> 免 Key 嵌入地图官方文档：${EMBED_DOC_URL} · 想自己改图：${EMBED_TOOL_URL}`,
    "",
  ].join("\n");

  const slug = input.slug || "vibe-coding-map";
  mkdirSync(outDir, { recursive: true });
  const htmlPath = join(outDir, `${slug}.html`);
  const mdPath = join(outDir, `${slug}.md`);
  writeFileSync(htmlPath, html);
  writeFileSync(mdPath, md);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [htmlPath, mdPath],
    stack,
    mode: apply ? "apply" : "report-only",
    resolved: [{ user: input.place, poi: place.resolvedName || place.name, address: place.address || "", id: place.id }],
    maps: [{ form: "place", ok: res[at.place].ok }, { form: "search", ok: res[at.near].ok }],
    snippet,
    projectBefore: beforeScan,
    applied: applyResult,
    residualAfter: afterScan,
    pooled: true,
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
