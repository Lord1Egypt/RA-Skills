#!/usr/bin/env node
// blog-travel-map — 游记博客嵌入地图：文章预览页 + Astro / Hugo / Hexo / VitePress / Notion / Obsidian 片段。
// 地图能力内置于本技能（scripts/mapkit：get-poi.js 取坐标、build-embed.js 生成并实测 URL）。
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { readInput } from "./input-kit.mjs";
import { parseArgs, requireMapKit, resolvePoints, buildBatch, coordOf, EMBED_TOOL_URL, EMBED_DOC_URL } from "./mapkit.mjs";
import { esc, pageShell, mapFrame, attributionFooter } from "./page-kit.mjs";
import { addRouteMaps } from "./route-kit.mjs";

const SKILL = "blog-travel-map";
const MODE_LABEL = { walk: "步行", ride: "骑行", bus: "公交", car: "驾车" };
const NAV_TYPE = { walk: 2, ride: 3, bus: 1, car: 0 };
const PLATFORM_FILES = {
  astro: "snippets/AmapEmbed.astro",
  hugo: "snippets/amap-embed.html",
  hexo: "snippets/hexo-amap.md",
  vitepress: "snippets/AmapEmbed.vue",
  notion: "snippets/notion.md",
  obsidian: "snippets/obsidian.md",
};

const CSS = `
.post{max-width:760px;margin:0 auto}
.post .meta{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12.5px;color:var(--faint);margin:0 0 18px}
.prose p{font-size:15.5px;color:#3c3932;margin:0 0 14px}
.prose .map-frame{margin:18px 0 8px}
.points{list-style:none;margin:26px 0 0;padding:0;display:grid;gap:8px}
.points li{display:flex;justify-content:space-between;align-items:center;gap:12px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 14px;font-size:14px}
.points li b{font-weight:600}
.points li .addr{font-size:12px;color:var(--faint);margin-left:8px;font-weight:400}
.plats{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:8px}
.plat{background:#1e1d1a;color:#e9e4d6;border-radius:14px;padding:13px 14px;min-width:0}
.plat .cap{display:flex;justify-content:space-between;gap:8px;font:700 11px/1.4 -apple-system,sans-serif;letter-spacing:.12em;color:#e58a6f;margin-bottom:8px}
.plat .cap em{font-style:normal;color:#9d9787;letter-spacing:0;font-weight:500}
.plat pre{margin:0;font:11.5px/1.55 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre-wrap;word-break:break-all;max-height:170px;overflow:auto}
@media (max-width:720px){.plats{grid-template-columns:1fr}}
`;

function headLines(text, n = 13) {
  const lines = String(text).split("\n");
  return lines.slice(0, n).join("\n") + (lines.length > n ? `\n…（完整 ${lines.length} 行见 snippets/）` : "");
}

function makeSnippets({ url, navUrls, points, title, city, modeLabel }) {
  const astro = `---
// AmapEmbed.astro — 高德嵌入地图组件（由内置地图工具生成，免 Key 免 SDK；勿手改 URL）
// 用法：在游记 .md/.mdx 或 .astro 里：
//   import AmapEmbed from '../components/AmapEmbed.astro';
//   <AmapEmbed />
const MAP_URL = "${url}";
---
<div class="amap-embed">
  <iframe
    src={MAP_URL}
    title="${escapeAttr(title)} · ${modeLabel}路线地图"
    style="width:100%;height:420px;border:0;display:block"
    allowfullscreen
    referrerpolicy="strict-origin-when-cross-origin"
  ></iframe>
  <p class="amap-embed__note" style="font-size:12px;color:#8a8477;margin:6px 0 0">
    地图由高德嵌入地图提供 · 想自己改图：<a href="${EMBED_TOOL_URL}" target="_blank" rel="noopener noreferrer">嵌入地图生成工具</a>
  </p>
</div>
`;

  const hugo = `{{- /* layouts/shortcodes/amap-embed.html — Hugo 短代码（由内置地图工具生成）
  用法：{{< amap-embed url="${url}" title="${escapeAttr(title)} · ${modeLabel}路线地图" >}} */ -}}
{{- $url := .Get "url" -}}
{{- $title := .Get "title" | default "高德嵌入地图" -}}
{{- $height := .Get "height" | default "420" -}}
<div style="border:1px solid #ddd6c7;border-radius:14px;overflow:hidden;background:#e8e4d9">
  <iframe src="{{ $url }}" title="{{ $title }}" style="width:100%;height:{{ $height }}px;border:0;display:block" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>
</div>
<p style="font-size:12px;color:#8a8477;margin:6px 0 0">
  地图由高德嵌入地图提供 · 想自己改图：<a href="${EMBED_TOOL_URL}" target="_blank" rel="noopener noreferrer">嵌入地图生成工具</a>
</p>
`;

  const hexo = `# Hexo 写法（原生 HTML，无需插件）

Hexo 核心没有内置 iframe 标签。把下面这段直接贴进文章 Markdown；渲染后检查主题是否保留了 iframe。

<iframe
  src="${url}"
  title="${escapeAttr(title)} · ${modeLabel}路线地图"
  style="width:100%;height:420px;border:0;display:block"
  allowfullscreen
  referrerpolicy="strict-origin-when-cross-origin"
></iframe>

若主题净化了 iframe，可安装 hexo-tag-iframe 后改用下面这一行：

{% iframe ${url} 100% 420 %}

安装命令：npm install hexo-tag-iframe --save
`;

  const vitepress = `<script setup lang="ts">
// AmapEmbed.vue — VitePress 组件（由内置地图工具生成，免 Key 免 SDK；勿手改 URL）
// 注册：.vitepress/theme/index.ts 里 app.component('AmapEmbed', AmapEmbed)
// 用法：在 .md 里直接写 <AmapEmbed />
const MAP_URL = "${url}";
</script>

<template>
  <div class="amap-embed">
    <iframe
      :src="MAP_URL"
      title="${escapeAttr(title)} · ${modeLabel}路线地图"
      style="width:100%;height:420px;border:0;display:block"
      allowfullscreen
      referrerpolicy="strict-origin-when-cross-origin"
    />
    <p class="amap-embed__note" style="font-size:12px;color:#8a8477;margin:6px 0 0">
      地图由高德嵌入地图提供 · 想自己改图：
      <a href="${EMBED_TOOL_URL}" target="_blank" rel="noopener noreferrer">嵌入地图生成工具</a>
    </p>
  </div>
</template>
`;

  const notion = `## Notion 静态路线卡片

Notion 会净化 HTML，不能嵌入 iframe。下面是一张静态路线卡片：按顺序列出全部站点，每站附高德导航链接；可将 preview.html 的路线图截屏放在卡片顶部。

- 路线：${points.map((p) => p.name).join(" → ")}
- 在高德地图查看首末站路线总览：${url}

### 站点与导航

${points.map((p, i) => `${i + 1}. **${p.name}**${p.address ? ` · ${p.address}` : ""}\n   - 导航：${navUrls[i]}`).join("\n")}

> 路线总览仅表示首末站；完整途经顺序以上方站点列表为准。
`;

  const obsidian = `## Obsidian（桌面端可尝试内联 HTML）

桌面端阅读视图通常允许内联 HTML：直接把下面这段 iframe 粘进笔记（若设置里关了 HTML 或用了净化插件，退回「链接 + 截图」）。

<iframe
  src="${url}"
  title="${escapeAttr(title)} · ${modeLabel}路线地图"
  style="width:100%;height:420px;border:0"
  allowfullscreen
  referrerpolicy="strict-origin-when-cross-origin"
></iframe>

保底跳转链接：
${navUrls.map((u, i) => `- ${points[i].name}：${u}`).join("\n")}
`;

  return { astro, hugo, hexo, vitepress, notion, obsidian };
}

function escapeAttr(s) {
  return String(s ?? "").replace(/"/g, "&quot;");
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const input = readInput(args);
  const outDir = args.out || "out";
  const kitDir = requireMapKit();
  const mode = input.mode || "walk";
  const modeLabel = MODE_LABEL[mode] || mode;
  const platforms = input.platforms === undefined || input.platforms === null ? Object.keys(PLATFORM_FILES) : input.platforms;
  if (!Array.isArray(platforms) || !platforms.length || platforms.some((p) => !Object.hasOwn(PLATFORM_FILES, p))) {
    console.error(`platforms 含未知值：${Array.isArray(platforms) ? platforms.filter((p) => !Object.hasOwn(PLATFORM_FILES, p)).join(", ") : JSON.stringify(platforms)}。可选 astro / hugo / hexo / vitepress / notion / obsidian。`);
    process.exit(2);
  }

  const points = resolvePoints(kitDir, input.points || [], input.city);
  if (points.length < 2) { console.error("至少需要 2 个途经点"); process.exit(2); }

  const items = [];
  const at = {};
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, src: SKILL, ...item }); };
  addRouteMaps(at, items, points, mode, coordOf);
  const navType = NAV_TYPE[mode] ?? 2;
  points.forEach((p, i) => push(`nav${i}`, { form: "nav", lng: p.lng, lat: p.lat, dname: p.name, did: p.id, type: navType }));

  const res = buildBatch(kitDir, items);
  const url = (k) => res[at[k]].url;
  const navUrls = points.map((_, i) => url(`nav${i}`));
  const snippets = makeSnippets({ url: url("route"), navUrls, points, title: input.title || "", city: input.city, modeLabel });
  const title = input.title || `${input.city} 游记地图`;

  const pointsHtml = points.map((p, i) => `      <li><span><b>${i + 1}. ${esc(p.name)}</b><span class="addr">${esc(p.address || "")}</span></span><a class="btn" href="${esc(navUrls[i])}" target="_blank" rel="noopener noreferrer">导航 →</a>${i > 0 ? ` <a class="btn" href="${esc(url(`route${i}`))}" target="_blank" rel="noopener noreferrer">上一站 → 这一站 →</a>` : ""}</li>`).join("\n");

  const body = `<div class="page">
  <div class="topbar"><b>BLOG TRAVEL MAP · 游记地图接入</b><span>${esc(input.city)} · platforms: ${esc(platforms.join(", "))}</span></div>
  <article class="post">
    <p class="kicker">游记 · ${esc(input.city)}</p>
    <h1>${esc(title)}</h1>
    <div class="meta"><span>示例作者</span><span>全程${esc(modeLabel)}</span><span>${points.length} 站</span><span>${esc(points.map((p) => p.name).join(" → "))}</span></div>
    ${input.excerpt ? `<p class="lede">${esc(input.excerpt)}</p>` : ""}
    <div class="prose">
      <p>路线从 <b>${esc(points[0].name)}</b> 出发，${points.length > 2 ? `途经 ${points.slice(1, -1).map((p) => `<b>${esc(p.name)}</b>`).join("、")}，` : ""}最后到 <b>${esc(points[points.length - 1].name)}</b>。下面这张路线图可以直接拖动、缩放：</p>
      ${mapFrame({ url: url("route"), title: `${title} · ${modeLabel}路线地图`, height: 420 })}
      <div class="map-cap"><span><b>高德${esc(modeLabel)}路线</b> · ${esc(points[0].name)} → ${esc(points[points.length - 1].name)}</span><span>分段路线见逐站列表 · 不加 loading=lazy</span></div>
      <p>把鼠标移到地图上可以看沿途路名；想单独导航到某一站，点下面的按钮直接唤起高德。</p>
    </div>
    <ul class="points">
${pointsHtml}
    </ul>
  </article>
  <hr class="hr">
  <h2 class="sec">接入你的博客（${platforms.length} 个平台）</h2>
  <p class="sec-note">本次 platforms：${esc(platforms.join(", "))}。完整片段在 snippets/ 目录；iframe 的 src 由内置地图工具托管，别手改。</p>
  <div class="plats">
    ${platforms.map((platform) => {
      const labels = { astro: ["ASTRO", 13], hugo: ["HUGO · shortcode", 13], hexo: ["HEXO", 13], vitepress: ["VITEPRESS · Vue", 13], notion: ["NOTION · 静态路线卡片", 18], obsidian: ["OBSIDIAN", 13] };
      const [label, lines] = labels[platform];
      const wide = platform === "notion" || platform === "obsidian";
      return `<div class="plat"${wide ? ' style="grid-column:1 / -1"' : ""}><div class="cap"><span>${label}</span><em>${PLATFORM_FILES[platform]}</em></div><pre>${esc(headLines(snippets[platform], lines))}</pre></div>`;
    }).join("\n    ")}
  </div>
  ${attributionFooter(SKILL)}
</div>`;

  const html = pageShell({ title: `游记地图 · ${title}`, body, css: CSS });
  const guide = [
    `# ${title} · 博客地图接入指南`,
    "",
    `- 城市：${input.city} · 方式：${modeLabel} · ${points.length} 站：${points.map((p) => p.name).join(" → ")}`,
    `- platforms：${platforms.join(", ")}`,
    `- 路线地图 URL：${url("route")}`,
    `- 逐站导航：${navUrls.map((u, i) => `${points[i].name} ${u}`).join(" · ")}`,
    "",
    "## 文件",
    "",
    "- `preview.html`：文章预览页",
    ...platforms.map((platform) => `- \`${PLATFORM_FILES[platform]}\`：${platform} 片段`),
    "",
    "## 说明",
    "",
    "- 地图由 高德嵌入地图 提供（免 Key 免 SDK），URL 已带 `platform=pc` 与 `source`，不要手改",
    "- 单图场景不要给 iframe 加 `loading=\"lazy\"`（实测部分环境瓦片不加载）",
    "- 净化 HTML 的平台（Notion、公众号、小红书）不能嵌 iframe：给静态图 + 跳转链接",
    `- 想自己改图：${EMBED_TOOL_URL}`,
    `- 官方文档：${EMBED_DOC_URL}`,
    "",
  ].join("\n");

  const slug = input.slug || "blog-travel-map";
  mkdirSync(join(outDir, "snippets"), { recursive: true });
  const previewPath = join(outDir, "preview.html");
  writeFileSync(previewPath, html);
  const snippetPaths = platforms.map((platform) => {
    const path = join(outDir, PLATFORM_FILES[platform]);
    writeFileSync(path, snippets[platform]);
    return path;
  });
  const guidePath = join(outDir, `${slug}.md`);
  writeFileSync(guidePath, guide);

  console.log(JSON.stringify({
    skill: SKILL,
    files: [previewPath, ...snippetPaths, guidePath],
    platforms,
    resolved: points.map((p) => ({ user: p.name, poi: p.resolvedName || p.name, address: p.address || "", id: p.id })),
    maps: [{ form: "dir", type: mode, ok: res[at.route].ok }],
    navLinks: points.length,
    segmentRoutes: points.length - 1,
    order: points.map((p) => p.name),
    embedTool: EMBED_TOOL_URL,
    embedDoc: EMBED_DOC_URL,
  }, null, 2));
}

main();
