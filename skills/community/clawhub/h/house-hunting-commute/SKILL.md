---
name: house-hunting-commute
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 租房通勤对比分析
display_name_en: House Hunting Commute Analyzer
description: "对比 2-4 个意向小区到公司的通勤地图。支持字符串或数组形式的 nearby_search 多类别周边检索，展示直线距离、导航入口，以及仅由用户填写并保存在本机浏览器的评分、备注和状态；输出 HTML 与 Markdown，不估算真实通勤时长、租金或房价。"
description_zh: "对比 2-4 个意向小区到公司的通勤地图。支持字符串或数组形式的 nearby_search 多类别周边检索，展示直线距离、导航入口，以及仅由用户填写并保存在本机浏览器的评分、备注和状态；输出 HTML 与 Markdown，不估算真实通勤时长、租金或房价。"
description_en: "Compare commute maps for 2-4 candidate neighborhoods. Support multi-category nearby_search as a string or array, show straight-line distances and navigation links, and persist only user-entered ratings, notes and statuses in local browser storage. HTML and Markdown are generated without estimating real commute times, rent or prices."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 租房通勤对比分析（house-hunting-commute）

输入 2-4 个意向小区和公司地址，生成多类别周边检索通勤对比页，并保存你自己的评分与备注。

**house-hunting-commute** 面向找房人群：输入公司地址与 2-4 个意向小区，为每个小区生成「小区 → 公司」通勤路线图（`dir`，默认 `type=bus`）和各类别周边检索图（`search`）。页面可填写评分、备注与状态，数据仅保存在本机浏览器 localStorage，不会上传或自动生成。

## 触发场景

- 「租房通勤」
- 「买房通勤」
- 「小区对比」
- 「通勤路线」
- 「通勤地图对比」
- 「周边配套」
- 「租房地图」
- 「通勤分析」

- 用户说「这几个小区到公司通勤怎么样」「帮我对比 XX 和 XX 的通勤」「看看周边有没有地铁/商超」
- 需要把多个小区的通勤路线与多类别周边配套放到一页对比
- 只做同城通勤对比；跨城搬迁/多日行程不适用

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 北京 --workplace 国贸 --community "望京新城|望京商圈、14号线" --community "天通苑|5号线" --mode bus --out out/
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
| `title` | string | 否 | 对比页标题 |
| `workplace` | string | 是 | 公司 / 工作地名称 |
| `mode` | string | 否 | 通勤方式：bus（默认）/ car / ride / walk |
| `communities[].name` | string | 是 | 意向小区名称；communities 必须为 2-4 个，脚本强制校验 |
| `communities[].highlights` | string[] | 否 | 该小区亮点标签（用户提供或联网核验后写） |
| `nearby_search` | string | string[] | 否 | 周边类别；字符串按一个类别处理，数组逐类生成独立 search 地图，默认 ["地铁站"] |
| `nearby_radius` | number | 否 | 周边检索半径（米），默认 1500；脚本校验为正数 |
| `slug` | string | 否 | 输出文件名 slug，默认 house-hunting |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：每个小区一张通勤路线图 + 每类别一张周边检索图，池调度；直线距离、亮点标签、用户判断表单（评分/备注/状态 localStorage）
- `<slug>.md`：Markdown 对比表，含每个类别独立的周边检索 URL、路线链接与口径说明；不复制个人判断
- 终端 JSON 摘要：落点、直线距离、nearbyCategories、地图校验结果、判断存储说明与文件路径

## 工作流

1. 确认公司地址与 2-4 个候选小区；脚本遇到少于 2 个或多于 4 个直接失败。小区名太泛时先回显实际 POI 让用户确认。
2. nearby_search 兼容字符串与字符串数组；字符串作为一个完整检索词，数组逐类去重后分别生成 search 地图，页面和 Markdown 展示实际类别。
3. 脚本用内置地图工具 `get-poi.js --batch` 解析公司 + 所有小区坐标；`build-embed.js --batch --check` 生成每个小区的 `dir` 与各类别 `search`。
4. 计算直线距离（Haversine）用于排序与对比，明确标注「直线距离，不等于真实通勤时长」。
5. 多图必须池调度（`data-pool-frame` + `data-src`，同屏最多 2 张存活），禁止给所有 iframe 直接写 src。
6. 用户可在页面填写 1-5 分评分、备注和考虑中/已入围/已排除状态；仅在 localStorage 可用时提示已保存，不可用时提示未保存。
7. 交付 HTML + Markdown；需要真实通勤时长时提示用户以高德路线页为准。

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

- communities 数量必须为 2-4；脚本强制校验，不静默裁剪或补造小区
- 页面只展示直线距离，绝不编造「通勤 35 分钟」这类时长或租金数字；用户提供的数字要标注「用户提供」
- 评分、备注与状态只能由用户填写，存入 localStorage，不上传、不预填、不伪造；存储不可用时明确提示
- nearby_search 数组逐类检索，不宣称一次多类别搜索已由地图服务实现
- 不做房价/学区/落户判断；超过 4 个小区时提示拆分批次
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「北京国贸上班，望京新城和天通苑怎么选，帮我对比通勤，再看看地铁和商超」→ 产出 2 个小区的通勤路线 + 地铁站/商超共 4 张周边检索图，Markdown 含各类别 URL

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
