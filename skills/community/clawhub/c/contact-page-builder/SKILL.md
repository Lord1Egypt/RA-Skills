---
name: contact-page-builder
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 官网联系我们组件生成器
display_name_en: Contact Page Builder
description: "生成官网联系我们区块。根据公司地址输出带高德交互地图、地址卡、电话与邮箱链接、一键导航的 HTML、Tailwind 和 React 组件，并附可预览页面。"
description_zh: "生成官网联系我们区块。根据公司地址输出带高德交互地图、地址卡、电话与邮箱链接、一键导航的 HTML、Tailwind 和 React 组件，并附可预览页面。"
description_en: "Contact page builder: given a company address, generate a contact-us section with an interactive Amap map, address, clickable phone and email links, and navigation. Output HTML, Tailwind, a Tailwind-based React/TSX component and a live preview page."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 官网联系我们组件生成器（contact-page-builder）

输入公司地址，直接吐出带高德交互地图的「联系我们」区块代码：HTML、Tailwind、React 三种栈。

**contact-page-builder** 面向官网建站：输入公司名、地址与联系方式，内置地图工具解析真实坐标并生成免 Key 高德嵌入地图 iframe，脚本同时产出**可视化预览页**与**三套可直接粘贴的代码**（语义化 HTML + CSS、Tailwind、React/TSX 组件），并附导航跳转链接。

## 触发场景

- 「联系我们页面」
- 「联系我们组件」
- 「官网地图」
- 「contact page 模板」
- 「公司地址地图」
- 「官网联系我们」
- 「地址地图组件」
- 「联系页面生成」

- 用户说「给官网做个联系我们」「联系我们页面加个地图」「contact 区块代码」「公司地址地图」
- 需要现成的 HTML / Tailwind / React 代码，而不是只要一段 iframe
- 单地址联系区块；多国家/多办公室列表页需分批

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 杭州 --company 纸间工作室 --address 黄龙国际中心 --stacks html,tailwind,react --out out/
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
| `title` | string | 否 | 区块标题，默认 联系我们 |
| `company` | string | 是 | 公司 / 品牌名 |
| `address` | string | 是 | 公司地址 POI 名称（用于解析真实坐标） |
| `phone` | string | 否 | 电话（只显示用户给的值） |
| `email` | string | 否 | 邮箱（只显示用户给的值） |
| `hours` | string | 否 | 工作时间 |
| `stacks` | string[] | string | 否 | 要生成的代码栈；支持数组或英文逗号分隔字符串。可选 html / tailwind / react，默认全部；未知值在任何坐标解析前失败。react 组件使用 Tailwind CSS |
| `slug` | string | 否 | 输出文件名 slug，默认 contact-page |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `preview.html`：联系我们区块的真实预览（左侧联系信息 + 右侧高德地图 iframe）
- `snippets/contact.html`：语义化 HTML + 内联 CSS 片段
- `snippets/contact.tailwind.html`：Tailwind 类名版本片段
- `snippets/ContactMap.tsx`：React/TSX 组件（依赖 Tailwind CSS，props 可改）
- `<slug>.md`：集成说明与替换清单

## 工作流

1. 确认公司名、地址与要生成的栈；stacks 支持字符串与数组，未知值立即失败；地址太泛（「XX 大厦」多个同名）时先回显实际 POI 让用户确认。
2. 脚本用内置地图工具 `get-poi.js` 解析地址坐标；`build-embed.js --batch --check --iframe --html` 生成 `place`（地址地图 iframe）+ `nav`（一键导航跳转）。
3. 生成预览页与三栈代码：iframe 必须带 `platform=pc` 与 内置工具托管的 `source`，不要手改 URL；导航链接用 `target=_blank rel=noopener noreferrer`。
4. React 组件使用 Tailwind CSS，iframe 地址直接取自 build-embed 返回的结构化 URL；目标项目未接 Tailwind 时先安装配置，或改用内联 CSS 的 HTML 片段。不要改成 Google Maps / 不要加 loading=lazy（单图）。
5. 交付文件清单 + 每个片段贴在哪里的一句话说明；预览页里带 embed-tool 引导链接。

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

- 不编造电话、邮箱、地址门牌号；用户没给的字段就不渲染
- 不做表单提交 / 后端接口；只做展示型联系区块
- 多办公室 / 多门店列表页转 store-locator-generator 或分批
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「给我官网做个联系我们区块，地址是杭州黄龙国际中心，只要 React 和 Tailwind」→ 产出 preview.html + ContactMap.tsx + 集成说明，不要求 HTML 片段

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
