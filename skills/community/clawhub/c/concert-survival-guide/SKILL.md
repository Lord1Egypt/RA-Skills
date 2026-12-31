---
name: concert-survival-guide
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 演唱会观演生存指南
display_name_en: Concert Survival Guide
description: "生成演唱会或音乐节观演指南。根据城市、场馆与用户提供的活动名称/日期/开始结束时间制作到场、入场、散场时间线，并配高德场馆地图、周边地铁站与夜宵检索及导航，输出 HTML 与 Markdown。"
description_zh: "生成演唱会或音乐节观演指南。根据城市、场馆与用户提供的活动名称/日期/开始结束时间制作到场、入场、散场时间线，并配高德场馆地图、周边地铁站与夜宵检索及导航，输出 HTML 与 Markdown。"
description_en: "Create a concert or music-festival guide. Given a city, venue and user-provided event name/date/start/end times, generate arrival, entry and departure timelines with an Amap venue map, nearby subway and late-night food searches and navigation, delivered as HTML and Markdown."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 演唱会观演生存指南（concert-survival-guide）

输入场馆名，一张图看懂场馆定位、周边地铁、散场夜宵与到场离场时间线。

**concert-survival-guide** 面向演唱会 / 音乐节观演人群：用户给出城市与场馆，脚本用内置地图工具 生成场馆定位图 + 周边地铁站 / 夜宵检索图（3 张图走视口池调度），再配到场与散场时间线，产出可转发的观演攻略 HTML 与 Markdown。

## 触发场景

- 「演唱会攻略」
- 「演唱会指南」
- 「音乐节指南」
- 「观演指南」
- 「场馆怎么去」
- 「散场夜宵」
- 「演唱会停车」
- 「梅奔怎么去」

- 用户说「XX 演唱会怎么去」「散场去哪吃」「场馆附近地铁」「观演攻略」
- 需要场馆定位 + 周边地铁 + 夜宵一张图看清
- 只做单场馆指南；多日跨城观演行程转 travel-map-planner

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 上海 --venue 梅赛德斯-奔驰文化中心 --nearby_searches 夜宵,地铁站 --out out/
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
| `title` | string | 否 | 指南标题 |
| `venue` | string | 是 | 场馆名称 |
| `event_name` | string | 否 | 用户或官方来源提供的活动 / 演出名称；缺失时显示未提供，不编造艺人或场次 |
| `date` | string | 否 | 活动日期 YYYY-MM-DD；非法日期会报错，不会生成时间线 |
| `start_time` | string | 否 | 开始时间 HH:mm（24 小时）；用于默认到场/入场时间线 |
| `end_time` | string | 否 | 结束时间 HH:mm；早于开始时间时按次日结束校验并明确标注跨日 |
| `nearby_searches` | string[] | 否 | 周边检索关键词，默认 ["夜宵", "地铁站"] |
| `nearby_radius` | number | 否 | 周边检索半径（米），默认 2000 |
| `timeline[]` | object[] | 否 | 到场/开演/散场/返程时间线：{time, title, detail}；省略或空数组且提供 start_time 时生成默认到场/入场/散场时间线 |
| `tips` | string[] | 否 | 观演提示（用户提供或联网核验后写） |
| `slug` | string | 否 | 输出文件名 slug，默认 concert-guide |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：观演指南页（场馆定位图 + 周边检索图池 + 时间线 + 导航按钮）
- `<slug>.md`：Markdown 版观演指南
- 终端 JSON 摘要：落点、地图校验结果、文件路径

## 工作流

1. 确认场馆与城市；同名场馆先回显实际落点让用户确认（尤其是「体育馆」「体育中心」这类泛称）。
2. 脚本用内置地图工具 `get-poi.js` 解析场馆坐标；`build-embed.js --batch --check` 生成 `place`（场馆）+ 每个关键词 1 条 `search`（周边检索）+ `nav`（公交 / 驾车跳转）。
3. 多图（>2）必须池调度（同屏最多 2 张存活），禁止给全部 iframe 直接写 src。
4. 先校验 date 为真实日历日期、start_time/end_time 为 HH:mm；end_time 早于 start_time 按次日处理并标注。未提供 timeline 且存在 start_time 时，生成开始前 60 分钟到场、前 30 分钟入场、end_time（未提供则 start_time + 3 小时，明确标注估算）散场的默认时间线。
5. 活动名称、日期与时间只采用用户提供或官方可核验信息；缺失显示未提供，不编造艺人、歌单、安检规则、开演/散场时间。末班车、地铁运营和散场风险以官方公告与现场为准。
6. 单独展示散场风险（人流、打车排队、末班交通、夜间独行）与不适用边界（无官方结束时间、跨日/深夜、交通停运时）；默认时间线中的结束时间若为估算必须显式标注。
7. 交付 HTML + Markdown，附场馆导航入口。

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

- 不售卖/不保证票务信息，也不编造活动名称、开场时间、嘉宾、歌单或散场时间
- 「末班车 / 地铁运营时间」必须联网核验并标来源，不确定就写「以官方为准」
- 不把估算结束时间、周边夜宵检索或一般性散场风险写成已确认事实；不提供无依据的安保、医疗或交通承诺
- 多日跨城观演行程转 travel-map-planner
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「上海梅赛德斯奔驰文化中心看演唱会，散场去哪吃夜宵」→ 产出 `shanghai-mercedes-concert-guide.html`：场馆定位 + 夜宵 + 地铁站 3 张地图（池调度）+ 时间线
- 用户提供 event_name、date=2026-12-26、start_time=19:30、end_time=22:00 且未提供 timeline → 默认 18:30 到场、19:00 入场、22:00 散场；若未给 end_time，则 22:30 标为估算

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
