---
name: blog-travel-map
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 博客游记地图嵌入器
display_name_en: Blog Travel Map Embedder
description: "为游记博客或笔记生成高德嵌入地图片段。根据城市与途经点输出路线地图、分段路线和逐站导航，并提供 Astro、Hugo、Hexo、VitePress、Notion、Obsidian 的可用接入方案与文章预览页。"
description_zh: "为游记博客或笔记生成高德嵌入地图片段。根据城市与途经点输出路线地图、分段路线和逐站导航，并提供 Astro、Hugo、Hexo、VitePress、Notion、Obsidian 的可用接入方案与文章预览页。"
description_en: "Generate Amap embeds for travel blog posts and notes. Given a city and stops, create a route map, segment routes and per-stop navigation, with usable integration snippets for Astro, Hugo, Hexo, VitePress, Notion and Obsidian plus an article preview."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 博客游记地图嵌入器（blog-travel-map）

给 Astro / Hugo / Hexo / VitePress / Notion / Obsidian 游记生成高德嵌入地图片段。

**blog-travel-map** 面向写游记的博主：输入文章标题、途经点与出行方式，内置地图工具生成一张高德路线地图 iframe 与逐站跳转链接，脚本同时产出**文章预览页**和 **6 个平台的接入片段**（Astro 组件、Hugo shortcode、Hexo tag、VitePress 组件、Notion/Obsidian 方案），并明确标出净化 HTML 平台的替代做法。

## 触发场景

- 「博客嵌入地图」
- 「Hugo 地图」
- 「Hexo 地图」
- 「Astro 地图」
- 「VitePress 地图」
- 「游记地图」
- 「文章里放地图」
- 「markdown 地图」
- 「Obsidian 地图」
- 「Notion 地图」

- 用户说「在 Hugo / Hexo / Astro / VitePress 博客里放张地图」「游记插入路线图」「Obsidian / Notion 笔记放地图」
- 需要现成平台片段，而不是只有一段 iframe
- 单篇游记一张路线图；多图页面按内置地图规则做池调度

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 青岛 --point 栈桥景区 --point 八大关 --point 五四广场 --mode walk --out out/
```

- 用户通常直接说人话：先提取城市、地点与输出要求，缺必填项时只问缺少的信息，再按下方「脚本」命令运行，不要让用户先写 JSON。
- 坐标必须来自内置 `scripts/mapkit/get-poi.js`（GCJ-02），禁止编造或推算；URL 必须由 `build-embed.js --check` 生成并实测。
- 地图端点与池调度规则见 [references/map-rules.md](references/map-rules.md)；平台接入与失败恢复按需读 [references/platforms.md](references/platforms.md) 和 [references/troubleshooting.md](references/troubleshooting.md)。

- 每个页面保留高德归属与 [嵌入地图生成工具](https://www.amap.com/ssr/embed-tool) 链接。

## 输入

用户说人话即可；下表是脚本参数契约，供 Agent 提取参数与排查使用。完整示例见 `sample_input.json`。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `city` | string | 是 | 城市名 |
| `title` | string | 否 | 文章标题 |
| `excerpt` | string | 否 | 文章导语（预览页展示） |
| `points[]` | string | 是 | 途经点名称（2-8 个，按游览顺序） |
| `mode` | string | 否 | 路线方式：walk（默认）/ ride / bus / car |
| `platforms` | string[] | 否 | 仅允许 astro / hugo / hexo / vitepress / notion / obsidian；未知值或空数组报错；默认全部 6 个，且只生成/展示所选平台片段 |
| `slug` | string | 否 | 输出文件名 slug，默认 blog-travel-map |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `preview.html`：文章预览页（含高德路线地图 + 途经点 + 各平台片段摘要）
- `snippets/AmapEmbed.astro`：Astro 组件
- `snippets/amap-embed.html`：Hugo shortcode（放 layouts/shortcodes/）
- `snippets/hexo-amap.md`：Hexo 写法（原生 iframe 与可选 hexo-tag-iframe 插件）
- `snippets/AmapEmbed.vue`：VitePress 组件（含注册说明）
- `snippets/notion.md`：Notion 静态路线卡片（全部站点列表 + 逐站导航链接）
- `snippets/obsidian.md`：Obsidian 内联 HTML 方案
- `<slug>.md`：接入指南

## 工作流

1. 确认文章标题、途经点与出行方式；平台未指定时默认给全套（6 个平台）。
2. 脚本用内置地图工具 `get-poi.js --batch` 解析途经点坐标；`build-embed.js --batch --check --iframe --html` 生成 1 条整图 `dir`（首站→末站）、相邻站分段 `dir` 与每站 1 条 `nav` 跳转。
3. 严格按 platforms 过滤并生成片段，未知值报错：Astro/VitePress 组件把 iframe 原样放入并注明不要加 loading=lazy（单图）；Hugo shortcode 接收 url/width/height 参数；Hexo 核心没有内置 iframe 标签，优先贴原生 HTML，只有安装 hexo-tag-iframe 后才用 `{% iframe %}`；Notion 生成静态路线卡片（全部站点列表 + 逐站导航链接），Obsidian 给出内联 HTML 方案。
4. 交付 preview.html、所选平台的 snippets/ 文件与指南；预览页和 JSON 摘要均列出 platforms，并提醒：iframe 的 src 不要手改，`platform=pc` 与 `source` 都在 URL 里。

## 脚本

```bash
node scripts/render.mjs --input sample_input.json --out out/
```

| 文件 | 作用 |
| --- | --- |
| `scripts/render.mjs` | 渲染入口：读参数 → 取真实坐标 → 生成并实测 URL → 写产物 |
| `scripts/mapkit.mjs` | 内置地图工具层：坐标、URL 与校验 |
| `scripts/page-kit.mjs` | 页面公共套件：地图容器、池调度与页脚 |

## 质量红线与边界

- 不编造景点介绍或开放时间；excerpt 之外的正文由博主提供
- Notion / 微信公众号等净化 HTML 的平台不能嵌 iframe：明说原因，Notion 片段给静态路线卡片（全部站点列表 + 逐站导航链接），并附静态图与跳转链接替代
- 单篇文章一张主路线图；同页多图（如多日游记）需按内置地图规则做池调度（同屏最多 2 张存活）
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「我 Hugo 博客要写篇青岛一日游，帮我放张路线地图」→ 产出 preview.html + snippets/amap-embed.html（shortcode）+ 其它平台片段 + 指南

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
