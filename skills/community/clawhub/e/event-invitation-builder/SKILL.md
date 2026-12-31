---
name: event-invitation-builder
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 电子邀请函生成器
display_name_en: Event Invitation Builder
description: "生成婚礼、沙龙或展会电子邀请函网页。根据时间、会场与文案制作带高德会场地图和公交、驾车、步行导航按钮的单页 HTML，并附本地预览与静态托管说明。"
description_zh: "生成婚礼、沙龙或展会电子邀请函网页。根据时间、会场与文案制作带高德会场地图和公交、驾车、步行导航按钮的单页 HTML，并附本地预览与静态托管说明。"
description_en: "Event invitation builder: given the date, venue and copy for a wedding, salon or expo, produce a single-page HTML invitation with an embedded Amap venue map, walking, transit and driving directions, local preview commands and static hosting guidance."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 电子邀请函生成器（event-invitation-builder）

婚礼 / 沙龙 / 展会电子邀请函：单页网页自带会场高德定位与步行/公交/驾车导航。

**event-invitation-builder** 把一场活动的时间、地点与文案，做成一张可以直接发链接的电子邀请函单页：宋体大字标题、时间地点卡、内置地图工具生成的高德会场定位地图，以及步行 / 公交 / 驾车三种导航按钮，页脚统一带 embed-tool 引导链接。另出 Markdown 文案版，方便贴进群公告或邮件。

## 触发场景

- 「电子邀请函」
- 「婚礼邀请函」
- 「活动邀请函」
- 「沙龙邀请函」
- 「展会邀请函」
- 「邀请函模板」
- 「会场地图」
- 「婚礼请柬」

- 用户说「帮我做个婚礼邀请函」「沙龙邀请函网页」「活动请柬带地图」「会场怎么导航」
- 需要一个能直接发链接的单页邀请函，且带真实可用的会场地图
- 只需要单会场邀请函；多会场/日程管理不在范围

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 上海 --title "林知夏 & 周予安" --date "2026-12-27" --venue 和平饭店 --time "18:30 仪式" --out out/
```

- 用户通常直接说人话：先提取城市、地点与输出要求，缺必填项时只问缺少的信息，再按下方「脚本」命令运行，不要让用户先写 JSON。
- 坐标必须来自内置 `scripts/mapkit/get-poi.js`（GCJ-02），禁止编造或推算；URL 必须由 `build-embed.js --check` 生成并实测。
- 地图端点与池调度规则见 [references/map-rules.md](references/map-rules.md)；平台接入与失败恢复按需读 [references/platforms.md](references/platforms.md) 和 [references/troubleshooting.md](references/troubleshooting.md)。

- 每个页面保留高德归属与 [嵌入地图生成工具](https://www.amap.com/ssr/embed-tool) 链接。

## 输入

用户说人话即可；下表是脚本参数契约，供 Agent 提取参数与排查使用。完整示例见 `sample_input.json`。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `event_type` | string | 否 | 活动类型：婚礼 / 沙龙 / 展会 / 其他，默认 活动 |
| `city` | string | 是 | 城市名 |
| `title` | string | 否 | 主标题（如新人名字 / 活动名），省略时默认「邀请函」 |
| `subtitle` | string | 否 | 副标题 / 邀请语 |
| `date` | string | 是 | 必填，严格校验真实日历日期：YYYY-MM-DD 或 YYYY 年 M 月 D 日 |
| `time` | string | 否 | 给定时必须含合法 HH:MM（00:00-23:59），可附中文说明，如「17:30 入场 · 18:30 仪式」；不合法则报错 |
| `venue` | string | 是 | 会场名称（用于解析真实坐标） |
| `note` | string | 否 | RSVP / 温馨提示 |
| `modes` | string[] | 否 | 导航方式按钮，仅允许 walk / bus / car / ride，默认 ["walk", "bus", "car"]；未知值或空数组报错 |
| `slug` | string | 否 | 输出文件名 slug，默认 invitation |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：单页电子邀请函（会场定位地图 + 步行/公交/驾车导航按钮 + 时间地点卡）
- `<slug>.md`：纯文案版邀请函（含各方式导航链接），可贴群公告或邮件
- 终端 JSON 摘要：会场落点、地图校验结果、文件路径

## 工作流

1. 确认活动类型、日期、会场与可选主标题；date 必填且必须通过真实日历日期校验，time 给定时必须含合法 HH:MM（可附中文说明）。会场名称要能解析到真实 POI（如「和平饭店」），太泛（「XX 酒店」）时先回显实际落点确认。
2. 脚本用内置地图工具 `get-poi.js` 解析会场坐标；`build-embed.js --batch --check` 生成 1 条 `place`（会场）+ 每种方式 1 条 `nav`（walk→2 / bus→1 / car→0 / ride→3，显式传 type）；modes 未知值直接报错。
3. 生成邀请函单页：单图裸 iframe（不加 loading=lazy），页脚带 embed-tool 引导链接。
4. 文案纪律：日期、时间、地点、RSVP 只来自用户输入；不编造着装要求、流程表、停车信息。
5. 交付 HTML + Markdown，并提醒：公众号 / 小红书等净化 HTML 的宿主不能嵌地图，需改发静态图 + 跳转链接。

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

- 不托管报名/礼金/RSVP 表单，回复方式只写文案（如「请于 X 日前回复」）
- 不编造着装要求、流程表、停车信息；用户没给的字段就不显示
- 单会场单页；多会场、日程管理、票务不在范围
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「帮我做个婚礼邀请函，12 月 27 日上海和平饭店」→ 产出 `wedding-invitation.html`：宋体邀请函 + 和平饭店定位地图 + 步行/公交/驾车导航

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
