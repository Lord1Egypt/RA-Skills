---
name: china-vibe-coding-map
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: AI 建站地图替换器
display_name_en: China Vibe Coding Map
description: "把 AI 建站项目里的 Google Maps 嵌入地图换成国内可访问的高德嵌入地图。stack 实际生成对应框架代码，未知 stack 立即报错；可选 project 安全只读扫描 Google Maps 引用，只报告路径、匹配类型与计数；仅显式 --apply 才修改项目并先备份，修改后自动复查残留。"
description_zh: "把 AI 建站项目里的 Google Maps 嵌入地图换成国内可访问的高德嵌入地图。stack 实际生成对应框架代码，未知 stack 立即报错；可选 project 安全只读扫描 Google Maps 引用，只报告路径、匹配类型与计数；仅显式 --apply 才修改项目并先备份，修改后自动复查残留。"
description_en: "Replace Google Maps embeds in AI-built sites with accessible Amap embeds. stack generates real html/react/next/vue code and rejects unknown values; an optional project is scanned read-only for Google Maps references with paths, match types and counts only. Files are modified only with explicit --apply, backed up first, and residuals are checked automatically."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# AI 建站地图替换器（china-vibe-coding-map）

按 html/react/next/vue 生成真实高德替换代码；项目默认只读扫描，显式 --apply 才备份后修改并复查。

**china-vibe-coding-map** 用真实高德坐标生成免 Key 嵌入地图，并按 stack 输出 HTML、React、Next.js 或 Vue 对应代码。传入 project 时先安全只读扫描；默认只生成报告，只有用户明确传 --apply 才备份并替换完整 HTML embed iframe，随后自动复查残留。扫描不输出源码或密钥内容。

## 触发场景

- 「vibe coding 地图」
- 「Cursor 地图」
- 「Claude Code 地图」
- 「Lovable 地图」
- 「v0 地图」
- 「Google Maps 国内打不开」
- 「网站地图方案」
- 「AI 建站地图」
- 「免 Key 地图」

- 用户说「AI 写的网站地图国内打不开」「把 Google Maps 换成高德」「Cursor / Claude Code / Lovable 生成的地图打不开」
- 需要 html / react / next / vue 对应的高德 iframe 或组件代码
- 需要只读检查项目 Google Maps 残留，或明确要求备份后替换并复查

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 上海 --place 武康大楼 --keyword 咖啡 --out out/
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
| `title` | string | 否 | 页面标题 |
| `place` | string | 是 | 要标注的地点（如门店 / 公司 / 地标） |
| `keyword` | string | 否 | 周边检索词（如 咖啡），用于第二张示例地图 |
| `before` | string | 否 | 原 Google Maps 代码片段，仅用于展示；项目扫描不输出源码 |
| `stack` | string | 否 | html（默认）/ react / next / vue；生成对应代码，未知值 fail fast |
| `project` | string | 否 | 项目目录；必须存在且为真实目录，默认只读扫描；不存在则 fail fast |
| `slug` | string | 否 | 输出文件名 slug，默认 vibe-coding-map |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：Before/After（按 stack 的真实替换代码）+ 安全扫描报告 + 高德落地页 demo（两张图池调度）
- `<slug>.md`：对应 stack 代码、替换指令、修改前扫描、apply 结果、自动复查与残留清单
- 终端 JSON 摘要：stack、mode、每文件匹配类型与计数、apply 修改/备份路径、residualAfter；绝不输出源码或密钥内容

## 工作流

1. 先校验 stack，仅允许 html/react/next/vue；传 project 时立即确认目录存在且不是符号链接，否则失败，不做地图网络请求。
2. 生成该 stack 实际可用的替换片段：HTML iframe、React/Next 组件或 Vue SFC；不能只改说明文字。
3. 用内置 get-poi.js 解析真实 GCJ-02 坐标；build-embed.js --batch --check 生成 place/search/nav，保留 platform=pc 与 source。
4. 有 project 时只读扫描文本源码：统计 google.com/maps/embed、maps.googleapis.com、google.maps API、@googlemaps loader 等；跳过 node_modules/.git/构建产物/备份/.env/密钥类文件，只报告相对路径、匹配类型与计数。
5. 默认模式不修改项目。只有命令行明确出现无值开关 --apply 时才修改；apply 必须同时有 project。
6. apply 仅替换 HTML 中完整的 Google Maps embed iframe，每个文件写入前备份到项目内 .china-vibe-coding-map-backups-<时间>/；JS/组件或不完整引用保留并报告。
7. 修改后自动再次只读扫描，备份目录不纳入扫描；残留不为 0 时明确列出，不宣称全量迁移完成。
8. 交付 HTML + Markdown，并提醒 JS SDK 全量迁移不在本技能范围。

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

- 未知 stack、不存在的 project、非目录 project 必须 fail fast
- 绝不读取 .env 或密钥类文件名，也绝不输出源码片段、环境变量值或密钥内容；扫描只输出路径、匹配类型、计数
- 默认只生成报告；只有用户明确 --apply 才写项目，且必须先备份
- apply 只做完整 HTML embed iframe 的安全替换，不宣称完成 Google Maps JS API → 高德 JSAPI 全量迁移
- 坐标必须由内置 get-poi 取真实值，绝不从 Google 链接里的坐标硬转
- 残留复查是自动步骤；备份副本不计入残留，原文件残留不为 0 必须如实报告
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「我用 Cursor 做的咖啡店官网，Google 地图国内打不开，帮我按 Vue 换掉」→ 生成 Vue SFC 替换代码与真实高德地图
- 用户说「先扫描这个项目，不要改」→ 只读报告每个文件的 Google Maps 匹配类型和计数
- 用户说「确认后按 Next.js 改，并备份」→ 明确 --apply，备份后替换完整 HTML iframe 并自动复查

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
