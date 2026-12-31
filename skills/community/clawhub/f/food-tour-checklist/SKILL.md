---
name: food-tour-checklist
version: 2.1.0
compatibility: "Node.js 22+；真实坐标拾取需要本机 Chrome/Chromium 或 AMAP_BROWSER"
display_name: 美食探店路线清单
display_name_en: Food Tour Checklist
description: "制作城市美食探店或特种兵打卡路线。根据城市与想吃的店生成必吃清单、高德地图与逐店导航；默认保留首站并按相邻站直线距离最近邻重排，用户要求原序时保留。输出 HTML 与 Markdown。"
description_zh: "制作城市美食探店或特种兵打卡路线。根据城市与想吃的店生成必吃清单、高德地图与逐店导航；默认保留首站并按相邻站直线距离最近邻重排，用户要求原序时保留。输出 HTML 与 Markdown。"
description_en: "Food tour checklist: turn a city and a list of food stops into a tasting route, keeping the first stop and ordering the rest by straight-line nearest neighbor unless told otherwise. Generate an Amap route map, segment directions, per-stop navigation and an HTML plus Markdown food checklist."
allowed-tools:
  - Read
  - Bash(node scripts/render.mjs *)
  - Bash(node *scripts/render.mjs *)
---

# 美食探店路线清单（food-tour-checklist）

把想吃的店按顺路程度排好，输出可交互路线地图与可勾选打卡清单。

**food-tour-checklist** 服务「城市特种兵吃喝」场景：用户给出城市和想拔草的店/小吃街（每店可带必吃项），脚本默认保留首站、其余按相邻站直线距离最近邻重排，用内置地图工具生成高德路线地图与逐店导航链接，产出可勾选的打卡清单 HTML 与 Markdown；勾选状态保存在浏览器 localStorage。

## 触发场景

- 「美食探店路线」
- 「特种兵旅游」
- 「美食打卡地图」
- 「小吃街路线」
- 「吃货攻略」
- 「探店地图」
- 「城市美食路线」

- 用户说「特种兵吃遍 XX」「这几家店帮我排个顺序」「美食打卡路线」
- 需要一条路线图 + 一张可勾选的必吃清单
- 2-6 家店、同城半日到一日；多日行程转 travel-map-planner

## 内置地图能力（快速开始）

本技能自带高德嵌入地图工具集，直接调用本目录脚本即可完成：真实坐标拾取、嵌入 URL 生成、HTTP 校验与多图池调度。**无需预装其他技能、无需 API Key、无需 SDK。**

```bash
node scripts/render.mjs --input sample_input.json --out out/
node scripts/render.mjs --city 西安 --stop "洒金桥|肉丸胡辣汤、甑糕" --stop "回民街|腊牛肉夹馍" --stop 永兴坊 --out out/
```

- 用户通常直接说人话：先提取城市、地点与输出要求，缺必填项时只问缺少的信息，再按下方「脚本」命令运行，不要让用户先写 JSON。
- 坐标必须来自内置 `scripts/mapkit/get-poi.js`（GCJ-02），禁止编造或推算；URL 必须由 `build-embed.js --check` 生成并实测。
- 地图端点与池调度规则见 [references/map-rules.md](references/map-rules.md)；平台接入与失败恢复按需读 [references/platforms.md](references/platforms.md) 和 [references/troubleshooting.md](references/troubleshooting.md)。

- 每个页面保留高德归属与 [嵌入地图生成工具](https://www.amap.com/ssr/embed-tool) 链接。

## 输入

用户说人话即可；下表是脚本参数契约，供 Agent 提取参数与排查使用。完整示例见 `sample_input.json`。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `city` | string | 是 | 城市名，如 西安 |
| `title` | string | 否 | 路线标题 |
| `mode` | string | 否 | walk（默认）/ ride / bus |
| `stops` | object[] | 是 | Agent 必须提供至少 2 站的数组；每站支持 name、可选 lng/lat（成对）、eat、address、businessStatus。名称与坐标必须来自用户或地图工具，脚本不会补造餐厅或营业状态 |
| `stops[].name` | string | 是 | 店名 / 美食街区名，由用户或 Agent 提供；脚本不虚构 |
| `stops[].eat` | string | string[] | 否 | 这一站的必吃项（用户提供或联网核验后写） |
| `stops[].businessStatus` | string | 否 | 如实展示 Agent 提供的营业状态（如 营业中 / 已核实歇业）；缺失时页面与 Markdown 明确显示「营业状态未核实」，不推断、不补造 |
| `sort_by_coords` | boolean | 否 | 默认 true：保留首站，其余按相邻站直线距离最近邻重排；仅显式设为 false 时保留用户 / Agent 给定原序 |
| `slug` | string | 否 | 输出文件名 slug，默认 food-tour |

完整示例见 `sample_input.json`；字段缺失时先问用户，不要猜。

## 输出

- `<slug>.html`：美食打卡清单页（路线图 + 逐店卡片 + 可勾选必吃项 + 导航按钮）
- `<slug>.md`：Markdown 版打卡清单（含导航链接）
- 终端 JSON 摘要：落点、地图校验结果、文件路径

## 工作流

1. 确认城市与店单；先通过地图/商家官方渠道核实候选，再把实际店名、坐标和可核验状态写入 stops。用户只给「想吃 XX 小吃」时给 3-5 个真实候选并回显；未核实前不要调用脚本，也不要编造餐厅、必吃项、价格或营业状态。
2. 读取 Agent 提供的 stops 数组（至少 2 站），默认保留首站，其余按相邻站直线距离最近邻重排；用户明确要求原序时设 `sort_by_coords=false`。在输出中说明排序依据是直线距离，不等于真实步行里程。
3. businessStatus 有值时原样展示并保留其不确定性；缺失时在每张卡片和 Markdown 中标「营业状态未核实」，不得把地图检索成功等同于正在营业。
4. checkbox 使用稳定键写入 localStorage，重新打开页面时恢复；存储不可用时仍可勾选并更新进度。
5. 脚本用内置地图工具 `get-poi.js --batch` 取坐标；`build-embed.js --batch --check` 生成 1 条整图 `dir`（首站→末站，默认 walk）、相邻站分段 `dir` 与每站 1 条 `nav`（步行）。
6. 必吃项属内容层：用户提供或联网核验后写入，不要编造「必吃榜」或价格。
7. 交付 HTML + Markdown，提示实际步行距离以高德路线为准。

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

- 不评价「哪家最好吃」：只排列用户/Agent 给的店并展示用户/可核验的必吃项；未提供 stops 时先由 Agent 核实真实餐厅，不由脚本补造
- 排序用直线距离近似，页面必须写明「直线顺路，实际步行以高德路线为准」；默认不是原序，只有 sort_by_coords=false 才是原序
- localStorage 只保存勾选状态，不上传；隐私模式或存储被禁用时静默降级为当前页面内勾选
- 跨城 / 多日行程转 travel-map-planner
- 任何地图都必须由内置地图工具生成并 `--check` 实测过的 URL；页脚必须带 embed-tool 引导链接与高德嵌入地图归属

## 示例

- 用户说「西安特种兵一天吃洒金桥、回民街、永兴坊，怎么排」→ 产出 `xian-food-tour.html`：洒金桥 → 回民街 → 永兴坊 步行路线图 + 打卡清单

预期产物与必含项见 `expected_output.json`。

## 图标

- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。
