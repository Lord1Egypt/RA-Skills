---
name: camping-spot-planner
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 露营营地攻略规划师
display_name_en: Camping Spot Planner
description: "生成露营、钓鱼或徒步营地出行攻略。根据城市、营地和出发地制作自驾路线图、营地定位、周边停车场检索、装备清单与无痕露营提示，输出 HTML 与 Markdown。"
description_zh: "生成露营、钓鱼或徒步营地出行攻略。根据城市、营地和出发地制作自驾路线图、营地定位、周边停车场检索、装备清单与无痕露营提示，输出 HTML 与 Markdown。"
description_en: "Create a camping, fishing or hiking-base trip guide. Given a city, campsite and starting point, generate an Amap driving route, campsite pin, nearby parking search, gear checklist and leave-no-trace tips, delivered as HTML and Markdown."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 露营营地攻略规划师（camping-spot-planner）

输入城市、营地与出发地，输出营地定位、自驾路线、停车场地图与装备清单。

**camping-spot-planner** 面向露营 / 钓鱼 / 徒步营地需求：输入营地，可选填出发地；内置地图工具生成营地定位图与周边检索图，提供出发地时额外生成对应方式路线图（多图走视口池调度），再配上可勾选的装备清单与无痕露营提示，产出营地攻略 HTML 与 Markdown。

## 触发场景

- 「露营攻略」
- 「露营地点」
- 「露营地图」
- 「营地推荐」
- 「钓鱼点」
- 「徒步营地」
- 「自驾露营」
- 「周末露营」

- 用户说「周末去哪露营」「这个营地怎么去」「附近停车场在哪」「钓鱼/徒步营地攻略」
- 需要把自驾路线、营地坐标、停车图放进同一页
- 只做单营地攻略；多营地对比/多日行程转 travel-map-planner

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 北京 --camp 温榆河公园 --start 国贸 --travel_mode car --out out/
```

- 用户通常直接说人话：先提取城市、地点与输出要求，缺必填项时只问缺少的信息，再按下方「脚本」命令运行，不要让用户先写 JSON。
- 坐标必须来自内置 `scripts/mapkit/get-poi.js`（GCJ-02），禁止编造或推算；URL 必须由 `build-embed.js --check` 生成并实测。
- 地图端点与池调度规则见 [references/map-rules.md](references/map-rules.md)；平台接入与失败恢复按需读 [references/platforms.md](references/platforms.md) 和 [references/troubleshooting.md](references/troubleshooting.md)。

- 每个页面保留高德归属与 [嵌入地图生成工具](https://www.amap.com/ssr/embed-tool) 链接。

## 输入

用户说人话即可；下表是脚本参数契约，供 Agent 提取参数与排查使用。完整示例见 `sample_input.json`。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `city` | string | 是 | 城市名，如 北京 |
| `title` | string | 否 | 攻略标题 |
| `camp` | string | 是 | 营地 / 钓点 / 徒步起点名称 |
| `start` | string | 否 | 出发地（市区集合点），默认不画路线只画营地 |
| `travel_mode` | string | 否 | 路线方式，仅允许 walk / ride / bus / car，默认 car（驾车）；未知值报错 |
| `nearby_searches` | string[] | 否 | 周边检索关键词，默认 ["停车场"] |
| `nearby_radius` | number | 否 | 周边检索半径（米），默认 3000，必须为正数；页面与文档显示实际半径 |
| `checklist` | string[] | 否 | 装备清单条目 |
| `tips` | string[] | 否 | 安全 / 无痕露营提示（用户提供或联网核验后写） |
| `slug` | string | 否 | 输出文件名 slug，默认 camping |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：营地攻略页（自驾路线图 + 营地定位图 + 周边检索图，池调度；装备清单；安全提示）
- `<slug>.md`：Markdown 版（路线链接、营地地址、装备清单、提示）
- 终端 JSON 摘要：落点、地图校验结果、文件路径

## 工作流

1. 确认营地；出发地为可选，未提供时不生成路线图。用户只说「想露营」没给营地时，先给 2-3 个候选营地并回显，不要擅自定。
2. 脚本用内置地图工具 `get-poi.js --batch` 解析营地与可选出发地坐标；`build-embed.js --batch --check` 按需生成 `dir`（出发地→营地，`type` 取 travel_mode）、`place`（营地）、`search`（以营地为圆心，半径取 nearby_radius，默认 3000 米）。
3. 多图（>2）用池调度渲染（`data-pool-frame` + `data-src`，同屏最多 2 张存活），禁止全部直接写 src。
4. 装备清单与提示：只写用户提供或可核验内容；营地是否能生火、是否收费、是否需预约必须联网核验，不确定就标注「以现场/官方为准」。
5. 交付 HTML + Markdown，附营地导航入口；提供出发地时附对应方式路线。导航 type 严格映射 car=0 / bus=1 / walk=2 / ride=3。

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

- 不判断「哪里能扎帐篷」：营地是否允许露营/生火属实地信息，必须联网核验并写清来源与「以现场为准」
- 不提供野外求生或危险水域垂钓建议；安全提示保持保守
- 多营地对比、过夜多日行程转 travel-map-planner
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「北京周末去温榆河公园露营，从国贸出发怎么走」→ 产出 `beijing-wenyuhe-camping.html`：国贸→营地驾车路线图 + 营地定位图 + 停车场检索图 + 装备清单

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
