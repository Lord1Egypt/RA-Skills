---
name: weekend-kids-trip
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 周末遛娃规划师
display_name_en: Weekend Kids Trip Planner
description: "规划周末遛娃、亲子游或带娃半日行程。根据城市、目的地与孩子年龄生成亲子时间线，并配高德目的地地图、周边停车场或母婴室检索和导航链接，输出 HTML 与 Markdown。"
description_zh: "规划周末遛娃、亲子游或带娃半日行程。根据城市、目的地与孩子年龄生成亲子时间线，并配高德目的地地图、周边停车场或母婴室检索和导航链接，输出 HTML 与 Markdown。"
description_en: "Plan a weekend family or half-day kids trip. Given a city, destination and child's age, generate a family timeline with an Amap destination map, nearby parking or nursing-room searches and navigation links, delivered as HTML and Markdown."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 周末遛娃规划师（weekend-kids-trip）

输入城市、目的地和孩子年龄，输出带目的地/停车场/母婴室地图的半日亲子行程单。

**weekend-kids-trip** 面向「周末带娃去哪儿」的高频场景：用户给出城市、目的地（或让我按区域推荐）与孩子年龄，脚本用内置地图工具 生成一张目的地定位图 + 周边停车场 / 母婴室检索图（多图页面走视口池调度，同屏最多 2 张存活），配上可编辑的亲子时间线，产出可直接转发的 HTML 行程单与 Markdown。

## 触发场景

- 「周末遛娃」
- 「亲子游」
- 「亲子游攻略」
- 「带娃去哪玩」
- 「周末带娃」
- 「周边公园」
- 「母婴室地图」
- 「亲子半日游」

- 用户说「周末遛娃」「亲子游」「带娃去哪玩」「亲子半日游」「附近公园 + 停车方便」
- 需要把目的地、停车、母婴室几张地图放到同一页里
- 只要同城半日/一日亲子行程；跨城多日旅行转 travel-map-planner

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 上海 --destination 上海动物园 --kid_age 3-6岁 --nearby_searches 停车场,母婴室 --out out/
```

- 用户通常直接说人话：先提取城市、地点与输出要求，缺必填项时只问缺少的信息，再按下方「脚本」命令运行，不要让用户先写 JSON。
- 坐标必须来自内置 `scripts/mapkit/get-poi.js`（GCJ-02），禁止编造或推算；URL 必须由 `build-embed.js --check` 生成并实测。
- 地图端点与池调度规则见 [references/map-rules.md](references/map-rules.md)；平台接入与失败恢复按需读 [references/platforms.md](references/platforms.md) 和 [references/troubleshooting.md](references/troubleshooting.md)。

- 每个页面保留高德归属与 [嵌入地图生成工具](https://www.amap.com/ssr/embed-tool) 链接。

## 输入

用户说人话即可；下表是脚本参数契约，供 Agent 提取参数与排查使用。完整示例见 `sample_input.json`。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `city` | string | 是 | 城市名，如 上海 |
| `title` | string | 否 | 行程标题 |
| `destination` | string | 是 | 目的地名称（如 上海动物园） |
| `kid_age` | string | number | 否 | 孩子年龄（岁），支持数字、约 3 岁或 3-6 岁。缺省按学龄前分层；它实际决定默认活动类型、每项时长、休息频次和默认时间线，不只是文案标注 |
| `nearby_searches` | string[] | 否 | 周边检索关键词，默认 ["停车场", "母婴室"] |
| `nearby_radius` | number | 否 | 周边检索半径（米），默认 2000 |
| `timeline[]` | object[] | 否 | 时间线条目：{time, title, detail}，由用户或 Agent 提供；省略或空数组时按 kid_age 生成含时长的默认半日时间线 |
| `tips` | string[] | 否 | 遛娃提示（用户提供或联网核验后写） |
| `slug` | string | 否 | 输出文件名 slug，默认 kids-trip |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：单页亲子行程单。目的地图 + 周边检索图（>2 张时走视口池调度，同屏最多 2 张带 src）
- `<slug>.md`：Markdown 行程单（时间线、目的地地址、导航链接、周边检索说明）
- 终端 JSON 摘要：落点、各地图校验结果、输出路径

## 工作流

1. 确认目的地与孩子年龄；用户只给区域没给目的地时，先推荐 2-3 个适龄目的地并回显确认。
2. 脚本用内置地图工具 `get-poi.js` 解析目的地坐标；调 `build-embed.js --batch --check --iframe --html` 生成：1 条 `place`（目的地）+ 每个关键词 1 条 `search`（以目的地为圆心的周边检索）+ 3 条 `nav`（公交 / 驾车 / 步行跳转）。
3. 拼页面：同一页多图用 `data-pool-frame` + `data-src`，由与内置 `build-pool.js` 同规则的视口调度脚本控制，同屏最多 2 张地图存活（否则 WebGL 上下文耗尽、底图整片空白）。
4. 补时间线与提示：未提供 timeline 或其为空时，脚本按 kid_age 分层生成默认活动、时长和从 09:30 开始的半日时间线（0-2 岁感官安抚与短时移动，3-6 岁探索游戏与观察，7-12 岁主题探索与自主任务）；用户/Agent 提供的 timeline 原样保留。开放时间、票价等只写可核验内容，不确定就标注「以现场为准」。
5. 交付 HTML + Markdown，附目的地公交 / 驾车 / 步行导航，以及各周边关键词的高德周边结果直达链接（链接到检索结果，不预设某家店或 POI 坐标）。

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

- 不做跨城多日游或酒店比价（转 travel-map-planner）
- 周边检索是「以目的地为圆心搜关键词」，结果数量由高德决定，不代表全部；不要声称已罗列全部母婴室
- 页面多图（>2）必须走池调度，禁止直接给全部 iframe 写 src
- 默认活动与时长是适龄规划建议，不代表目的地实际设施、开放项目或演出；需以目的地官方信息与现场为准
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「上海周末带 3-6 岁娃去上海动物园，附近停车和母婴室帮我看下」→ 产出 `shanghai-zoo-kids-trip.html`：目的地 + 停车场 + 母婴室 3 张地图（同屏最多 2 张存活）+ 学龄前默认时间线 + 步行与周边结果导航
- 用户只给「杭州，2 岁，周末半天」且未指定 timeline → 使用 0-2 岁默认活动与较短时长；脚本不会虚构目的地或开放项目，具体目的地与可参与活动需由 Agent 先核实

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
