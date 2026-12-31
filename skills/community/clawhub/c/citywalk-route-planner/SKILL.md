---
name: citywalk-route-planner
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: Citywalk 路线规划师
display_name_en: Citywalk Route Planner
description: "规划同城 Citywalk、城市漫步或扫街路线。用户给出城市与想去的点后，保留首站并按相邻站直线距离最近邻重排其余站点，生成带高德路线地图、分段路线与逐站导航的 HTML 和 Markdown 打卡单。用户明确要求保持顺序时保留原序。"
description_zh: "规划同城 Citywalk、城市漫步或扫街路线。用户给出城市与想去的点后，保留首站并按相邻站直线距离最近邻重排其余站点，生成带高德路线地图、分段路线与逐站导航的 HTML 和 Markdown 打卡单。用户明确要求保持顺序时保留原序。"
description_en: "Citywalk route planner: turn a city and a list of stops into a walking reference route, keeping the first stop and ordering the rest by straight-line nearest neighbor. Generate an Amap route map, segment directions, per-stop navigation, and HTML plus Markdown checklists. Preserve the supplied order when requested."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# Citywalk 路线规划师（citywalk-route-planner）

把一串想去的点排成顺路的城市漫步路线，输出带高德路线地图的打卡单。

**citywalk-route-planner** 是出行场景的轻量规划技能：用户给出城市和几个想去的点名（或区域/主题），默认保留首站并按相邻站直线距离最近邻重排其余站点，串成一条步行参考路线，用内置地图能力画出一张高德路线地图，并逐站配导航链接，最终产出单文件 HTML 打卡单与 Markdown 清单。

## 触发场景

- 「citywalk 路线」
- 「citywalk 规划」
- 「城市漫步路线」
- 「步行路线规划」
- 「半日游路线」
- 「打卡地图」
- 「扫街路线」
- 「citywalk 打卡单」

- 用户说「citywalk」「城市漫步」「扫街」「半日步行路线」「这几个点帮我排个顺序」
- 用户给了一串同城地点，想要一张带路线图和打卡清单的页面
- 2-8 个点、半日到一日的同城步行路线；更多点或跨城需求转 travel-map-planner

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 杭州 --point "断桥残雪|白堤起点" --point "曲院风荷|夏日赏荷" --point "花港观鱼" --point "雷峰塔" --out out/
```

- 用户通常直接说人话：先提取城市、地点与输出要求，缺必填项时只问缺少的信息，再按下方「脚本」命令运行，不要让用户先写 JSON。
- 坐标必须来自内置 `scripts/mapkit/get-poi.js`（GCJ-02），禁止编造或推算；URL 必须由 `build-embed.js --check` 生成并实测。
- 地图端点与池调度规则见 [references/map-rules.md](references/map-rules.md)；平台接入与失败恢复按需读 [references/platforms.md](references/platforms.md) 和 [references/troubleshooting.md](references/troubleshooting.md)。

- 每个页面保留高德归属与 [嵌入地图生成工具](https://www.amap.com/ssr/embed-tool) 链接。

## 输入

用户说人话即可；下表是脚本参数契约，供 Agent 提取参数与排查使用。完整示例见 `sample_input.json`。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `city` | string | 是 | 城市名，如 杭州 |
| `title` | string | 否 | 路线标题 |
| `theme` | string | 否 | 一句话主题，显示在标题下方 |
| `points[].name` | string | 是 | 站点名称；points 数组强制 2-8 个 |
| `optimize` | boolean | 否 | 默认 true：保留首站，其余按直线距离最近邻重排；false 保持原序 |
| `loop` | boolean | 否 | 默认 false；true 时额外生成末站回首站的分段 dir 路线（总览图仍仅起终点） |
| `points[].note` | string | 否 | 这一站的看点/提示（用户提供，或 Agent 联网核验后写） |
| `mode` | string | 否 | 步行方式：walk（默认）/ ride / bus |
| `slug` | string | 否 | 输出文件名 slug，默认 citywalk |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：单文件打卡单，含高德步行路线地图 iframe、逐站卡片与导航按钮、embed-tool 页脚
- `<slug>.md`：Markdown 打卡清单（站点顺序、实际地址、导航链接）
- 终端 JSON 摘要：每站实际落点、地图实测结果、输出文件路径

## 工作流

1. 读输入：缺 `points` 或 `city` 时先问用户；`points` 强制为 2-8 个，越界直接报错。只给区域/主题没给点名单时，先搜 4-6 个热门点并回显确认再继续。
2. 取坐标与路线：`render.mjs` 自动调内置 `get-poi.js --batch` 解析每站坐标与 POI id，再调 `build-embed.js --batch --check --iframe --html` 生成 1 条起终点 `dir` 总览、相邻站分段 `dir` 与每站 1 条 `nav` 跳转；`loop=true` 时再生成末站回首站分段 `dir`。
3. 生成页面：脚本产出单文件 HTML 与 Markdown；单图用裸 iframe（不加 loading=lazy），页脚带 embed-tool 引导链接。
4. 回显落点：把「用户写的名字 → 实际 POI 名 + 地址」打印出来让用户核对；落点不对就换更精确的名字重跑。
5. 交付：给出 HTML 路径与逐站导航链接；提醒公众号 / 小红书等净化 HTML 的平台不能嵌 iframe，需改静态图 + 跳转链接。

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

- 不用于多日行程 / 跨城交通 / 驾车导航为主的需求（转 travel-map-planner）
- 默认保留首站并按直线距离最近邻重排，明确告知这不是步行路径最优解；用户要求保持顺序时设 `optimize=false`
- `note` 属内容层：Agent 写入前需联网核验；不确定就不写，不要编造开放时间、门票价
- 高德 dir 总览仅表示首站到末站，不得声称覆盖完整途经顺序；真正按途经各站导航的是逐段路线，闭环路线额外增加末站回首站分段
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「杭州西湖 citywalk，断桥残雪、曲院风荷、花港观鱼、雷峰塔，帮我排一下」→ 产出 `xihu-northwest-citywalk.html` + `.md`，含 1 张整路线图、3 条分段路线和 4 个导航按钮

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
