---
name: store-locator-generator
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 门店到店指引生成器
display_name_en: Store Locator Page Generator
description: "制作咖啡馆、民宿、书店或工作室的到店指引页。兼容原 store 单店输入，也支持 stores 多门店列表；每家门店独立解析真实坐标、生成定位地图、周边检索 URL 和公交/步行/驾车导航，输出 HTML 与 Markdown。"
description_zh: "制作咖啡馆、民宿、书店或工作室的到店指引页。兼容原 store 单店输入，也支持 stores 多门店列表；每家门店独立解析真实坐标、生成定位地图、周边检索 URL 和公交/步行/驾车导航，输出 HTML 与 Markdown。"
description_en: "Build visit-guide pages for cafes, homestays, bookstores or studios. Accept the original store field or a stores list; resolve real coordinates, maps, nearby-search URLs and transit, walking or driving navigation for every location, in HTML and Markdown."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 门店到店指引生成器（store-locator-generator）

单店或多门店：生成真实定位、周边检索 URL 与公交/步行/驾车导航的到店指引页。

**store-locator-generator** 给线下门店做到店指引页：可传单个 store，也可传 stores 多门店列表。每个门店都用内置地图工具独立取真实坐标，并生成门店定位图、周边「地铁站」检索图、三种导航按钮；Markdown 必须包含每个门店的周边检索 URL。

## 触发场景

- 「到店指引」
- 「门店地图」
- 「门店位置」
- 「怎么到店」
- 「地址页」
- 「咖啡店地图」
- 「民宿位置」
- 「工作室地址」
- 「多门店导航」

- 用户说「给我的咖啡店做个地址页」「门店位置页」「民宿怎么到」「做个到店指引」
- 需要单店或多门店的真实定位地图 + 周边检索 URL + 一键导航
- 不承诺自动汇总所有门店的总览地图；每个门店独立展示定位与周边

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 杭州 --store "茑屋书店 天目里" --hours "10:00-22:00" --out out/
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
| `store` | string | 条件必填 | 单店 POI 名称；与 stores 二选一，兼容原输入 |
| `stores` | string[] | object[] | 条件必填 | 多门店列表；字符串按门店名解析，对象支持 name/hours/tags/transit，每店独立取坐标 |
| `hours` | string | 否 | 默认营业时间文案；stores[].hours 可覆盖 |
| `tags` | string[] | 否 | 默认门店标签；stores[].tags 可覆盖 |
| `transit` | string[] | 否 | 默认交通提示；stores[].transit 可覆盖 |
| `nearby_search` | string | 否 | 周边检索词，默认 地铁站 |
| `nearby_radius` | number | 否 | 周边检索半径（米），默认 1500 |
| `slug` | string | 否 | 输出文件名 slug，默认 store-locator |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：逐店到店卡片；每店真实定位图 + 周边检索图（池调度）+ 公交/步行/驾车导航 + 信息卡
- `<slug>.md`：逐店地址、营业时间、交通提示、三种导航链接、门店地图 URL 与周边检索 URL
- 终端 JSON 摘要：storeCount、每店落点坐标/POI/地址、nearbySearchUrl、navigationUrls、地图校验结果与文件路径

## 工作流

1. 确认 store 或 stores 与城市；同名门店多时先回显实际 POI 名称与地址让用户确认。stores 优先于 store。
2. 脚本用内置地图工具一次性解析所有门店坐标，绝不复用单店坐标冒充多店。
3. `build-embed.js --batch --check` 为每店生成 1 条 `place` + 1 条 `search` + 3 条 `nav`。
4. 所有定位与周边地图走池调度（`data-pool-frame` + `data-src`，同屏最多 2 张存活）。
5. 营业时间、标签与交通提示只写用户提供或可核验内容；不确定的写「以门店实际为准」。
6. 交付 HTML + Markdown；逐店核对 Markdown 中周边检索 URL 的数量等于门店数。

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

- 不提供自动汇总的「门店总览」地图；输出是逐店列表，不承诺单图聚合能力
- 不编造营业时间、电话、人均消费；用户没给的字段不显示
- 每个门店必须有独立真实坐标、地图和导航；不能复用其他门店的位置
- 周边检索是「以各门店为圆心搜关键词」，不代表全部结果
- Markdown 必须输出每个门店的周边检索 URL，不能只写「见 HTML」
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「给杭州天目里的茑屋书店做个到店指引页」→ 门店定位 + 周边地铁站检索 + 公交/驾车/步行导航
- 用户说「这两家店各生成一个到店卡片」→ stores 列表逐店解析坐标、地图、导航和周边检索 URL

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
