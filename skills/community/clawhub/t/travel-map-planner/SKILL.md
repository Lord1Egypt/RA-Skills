---
name: travel-map-planner
version: 0.14.0
name_zh: "旅行地图规划助手"
display_name: "旅行地图规划助手"
display_name_en: "Travel Map Planner"
compatibility: Node.js 18+，仅用标准库、无第三方依赖；默认零浏览器免 Key（含纯 HTTP 备用接口），异常时可接外部坐标文件。
description: 旅行地图规划助手（travel-map-planner）：把城市与天数或一串地点变成带高德交互路线图的攻略，产出 Markdown 与单文件 HTML。单日 citywalk 与多日行程，按天分组、每天一张路线图。容量内保留用户指定景点，超限显式列入未排入列表；每段按距离自动选步行/骑行/公交/地铁/驾车并给真实耗时；每站配实景照片，人文与可核验来源由联网核验的内容层提供。链接附宿主归因参数（--host/--src 可覆盖）。触发词：citywalk、城市漫步、步行路线、扫街、半天怎么走、X 天怎么玩、多日行程、行程规划、旅行攻略。不用于跨城大交通；实时余票不承诺。
description_zh: "把城市天数或一串地点变成带高德交互路线图的攻略（Markdown 与单文件 HTML）。支持单日 citywalk 与多日行程，容量内保留指定点、超容量列入未排入列表；按距离自动选出行方式并给真实耗时，配实景照片与可核验来源。触发：citywalk、城市漫步、X 天怎么玩、行程规划、旅行攻略。"
description_en: "Turns a city and days, or a list of places, into a guide with AMap interactive route maps (Markdown and HTML). Supports citywalk and multi-day trips, real route times by mode, POI photos and verified sources."
---

# 地图攻略（travel-map-planner）

## 定位与适用边界

把「城市 + 区域/主题」或「一串地点名」变成可交付的攻略：**开篇行程整体介绍 ＋ 每天一张按顺序连线的高德路线图 ＋ 每站实景图/人文介绍/推荐理由 ＋ 逐段真实距离耗时与多方式对照 ＋ 导航链接**，同时输出 Markdown 和单文件 HTML。

| | citywalk（单日） | trip（多日） |
| --- | --- | --- |
| 脚本 | `scripts/citywalk.mjs` | `scripts/trip.mjs` |
| 输入 | 城市 + 区域/主题 或点名单 | 城市 + **天数** + 区域/主题 或点名单 |
| 分组 | 热度截池后单链就近排序 | 带容量约束的聚类分配（每簇 ≤per-day）＋ 簇序按「日内链长＋跨天转移」统一择优 |
| 地图 | 1 张路线图 | 每天 1 张，**多图池调度**（同屏最多 2 张带 `src`） |
| 交通 | 逐段按距离阶梯自动选方式 | 日内同左；跨天转移公交/地铁或驾车真实算路（含票价与步行接驳） |
| 容量 | ≤10 点（`--max-points` 生效） | 每天恰好 ≤`--per-day`（容量是分配约束，非事后裁剪）；超总容量的点显式列入 `dropped` |

- **适用**：城市漫步、扫街探店、半日/一日行程、多日城市游、周末与亲子出游、给一串地点排游玩顺序、游记与攻略配图。
- **不适用**：跨城大交通、以驾车导航为主的需求、轨迹线绘制；实时余票、当日临时闭园与票价变动（稳定规则可写，见下）。

## 环境前提与安全边界

- **运行环境**：Node.js 18+，仅标准库。能力层 `scripts/amap.mjs` 全部纯 HTTP，**免 Key、免浏览器**；底座是高德的内嵌地图与站点服务能力，不依赖其它技能。
- **依赖风险（必须如实告知）**：POI 检索与五个算路端点是站点自用服务、**非文档化开放 API**，字段变更会影响产出。端点与实测约束见 [能力清单](references/capabilities.md)。
- **只读与产出**：只读取用户指定的内容文件，产物只写 `--out` 目录（`.md` / `.html` / `.data.json`）。
- **数据外发（必须如实告知用户）**：查询与算路会把**城市、景点名与坐标、可选住宿锚点**发往高德服务器（`www.amap.com`）；产物里的嵌入地图在页面打开时也会向高德发送路线参数。**建议住宿锚点只填附近地铁站或商圈节点，不要填具体私人住址。**
- **宿主归因（可关闭）**：地图与跳转链接带 `src=skill_travel-map-planner_<宿主>`，`<宿主>` 由脚本读取父进程 `.app` 名称或 `TERM_PROGRAM` 推断，**仅用于来源归因，不采集任何凭据、文件内容或进程参数**。可用 `--host <名>` 指定，或用 `--src skill_travel-map-planner` 关闭宿主后缀。
- **失败即报错，不静默兜底**：城市与地点名都过校验，未知参数、格式错误一律干净退出不产出。逐种情形的口径见下节「边界与异常处理」。
- **稳定规则写、实时状态不写**：景区单向进出口、闭馆星期、需预约与提前天数、淡旺季停止入园时刻、过桥费、定时开放时段属长期稳定规则，**经联网核验后写入站点约束条，逐条附来源与核验日期**；实时余票、当日临时闭园、票价变动不承诺。约束以内容层 `constraints[]` 提供，脚本只渲染与校验，**不在代码里写任何地名定制表**。
- **数值口径**：距离时长来自算路接口（嵌入图本身不暴露数值）。公交/地铁/驾车**必须固定出发时刻**（`--depart`，默认次日 09:00），在该时刻方案集中取最短历时；固定后同一时段内可复现，跨时段方案集仍会漂移。页面注明出发时刻。原理与实测反例见 [能力清单](references/capabilities.md)。
- **坐标与交互**：GCJ-02；无实时路况；地图缩放需 Cmd/Ctrl 滚轮。跨天转移默认按末站→首站；给了 `lodging[].anchorPoi` 且判为同城连住时，改用该交通节点作次日参考起点（见下）。

## 边界与异常处理

| 情形 | 脚本行为 | Agent 该怎么做 |
| --- | --- | --- |
| 缺城市/缺天数 | 默认 exit 2；--days auto 推算并披露 | 能追问先问；不可追问用 --days auto |
| 参数格式不对（`--depart` 非 `YYYY-MM-DD HH:MM`、`--days` 非 1–7、数值越界） | 「参数格式不对：…」，exit 2，不产出 | 按提示改格式重试；不要绕过校验 |
| 未知或拼错的参数 | 「未知参数：--x」，exit 2 | 查 [参数全表](references/parameters.md)，别猜同义参数 |
| 站点接口风控/非 JSON | 按路径熔断，自动切纯 HTTP 提示接口 | 先跑 doctor；仍不通传 --places-file |
| 地点名不可信匹配（覆盖 <60%） | 报错并给出最接近结果，exit 1 | **转述「最接近的是「X」」请用户确认或改官方名**，不得自行猜替代点 |
| 热门查询无结果 / 达标点不足 | 提示热度门限过高或半径过小，少排并告知 | 建议放宽 `--radius`、`--min-reviews-ratio` 或换区域；不静默凑数 |
| 某段算路失败 | 仅 --allow-estimate 估算并标注，否则标失败 | 先跑 doctor；外部路线经外部文件传入 |
| 跨天转移首选方式无方案 | 回落步行并标注实际方式 | 说明实际采用的方式 |
| 无浏览器 / 沙箱禁网 | 默认流本就不起浏览器 | officialTags 留空＋标注未核实，图片用 poiInfo 主图；静态自检标「未验浏览器渲染」，不谎称全量通过 |
| 内容文件缺字段 / 损坏 | 缺 `overview` 用数据事实兜底并告警；JSON 解析失败即报错 | 修内容文件后重生成，不编造观感 |
| 片区过小（几百米） | 产出 ＋ 产物内提示 ＋ `smallArea` 标记 | 如实提示这更像一处景点的内部游线 |

## 标准执行流程（6 步，默认全程零浏览器）

**第一步先跑自描述，别自己摸环境**（从**本 SKILL.md 所在目录**执行，宿主 cwd 通常是任务工作区，直接跑会 `Cannot find module`）：

```bash
node <技能目录>/scripts/describe.mjs            # 全量：环境＋命令清单＋内容层 schema＋必 FAIL 规则
node <技能目录>/scripts/describe.mjs --env-only # 只要技能绝对路径、node 版本、可用脚本
```

它给出 `skillRoot`、命令形式与 schema。**别读源码查这些、别自写探针**。首次跑 describe 用 `<技能目录>`（宿主给的技能目录），此后 `<skillRoot>` 取 describe 输出的 `skillRoot` 一律绝对路径调用；`--out` 指当前工作区，勿写进安装目录。

1. **定模式与输入**。必须有城市；多日必须有天数。区域/主题与点名单二选一：用户给了具体景点就用他给的，不擅自替换；没给就搜热门（评论数排序）。接口异常先跑 `amap.mjs doctor`（勿盲重跑 `trip`）。**城市级需求先策展**：`node <skillRoot>/scripts/amap.mjs search "词1@2" "词2@2" --city XX --json` 一条命令核实坐标与热度，再用 `--points` 交给规划器。
2. **一次生成产物 ＋ 内容层骨架**（零浏览器，`--emit-content-stub` 不再早退，同一轮把 data/html/md 与骨架一起写出，省掉重复算路；改门点/停留时长也在该骨架原地改，勿手写最小 JSON 传 `--content`）：
   ```bash
   # citywalk：用户给了地点
   node <skillRoot>/scripts/citywalk.mjs --city 杭州 --points "断桥残雪;曲院风荷;花港观鱼;雷峰塔" \
     --title "西湖西北岸半日 citywalk" --emit-content-stub --out ./out

   # 多日：用户给了地点
   node <skillRoot>/scripts/trip.mjs --city 杭州 --days 2 \
     --points "灵隐寺;飞来峰;断桥残雪;曲院风荷;花港观鱼;雷峰塔;河坊街;南宋御街" \
     --emit-content-stub --out ./out

   # 没给地点：搜热门（citywalk 用 --area/--theme，多日可加 --transfer car --pace packed）
   node <skillRoot>/scripts/citywalk.mjs --city 杭州 --area 西湖 --max-points 6 --max-km 6 --emit-content-stub --out ./out
   ```
   骨架已填 POI id/名称/地址、`poiInfo` 主图（免浏览器）与按真实站序生成的 `legs` 键及实测值（带时效戳）。
   **`legs[].mode` 故意留空**：填了才标「推荐」且必须给 `reason`；留空即「按距离」。
   参数全表与默认值见 [参数](references/parameters.md)。
   **第 1–2 分钟先给用户进度**：脚本在初版末尾自动打印「可转发给用户的进度摘要」，直接转发，别让用户黑盒干等。
   **可选预填返程与住宿**：`--hubs "站1;站2"`、`--lodging "地铁站"` 同轮算完并预填 `returnTrip`/`lodging`，**只填 `_measured`，mode 留空由你核验后选**。
3. **补内容层**：在骨架上联网核验后填写，再带 `--content` 重新生成。除人文介绍与推荐理由，还要给**实战字段**：每站 `stayMinutes`、`insideMeters`、`constraints[]`（硬约束＋来源＋核验日期）、`bestTime`；顶层 `meals` / `lodging` / `returnTrip` / `checklist` / `planB` / `budget` / `cityTransit`。缺哪块就不出哪块，脚本不编造。写法与 schema 见 [内容层撰写](references/content-authoring.md)。
   **联网核验按片区/按天合并检索**，一次把该片区的硬约束（闭馆日/预约/停止入园/门票/禁行）与人文来源一起拿齐，别逐点逐字段单独搜。
   **`legs` 只给关键 1–3 段写推荐**：现实禁行、爬坡、地铁直达明显优于骑行、景区接驳这类自动选会踩坑的段。其余留空走「按距离」即可，不必每段都联网核验。
   **人文来历与推荐理由仍必须附可核验来源**（`sources[]`），这条不因提速而放宽。
4. **回显落点让用户核对**。stderr 逐行打印「用户写的名字 → 实际 POI 名 + ID」、每段算路与可选方式、分组与未排入的点。**别名被拒时把报错里「最接近的是「X」」转述给用户请其确认或改用官方名，不要自行猜替代点。**
5. **看内置静态自检**：终版生成末尾自动跑，零浏览器毫秒级，打印 `STATIC-OK（仅静态规则，未验浏览器渲染）`。判据在 `static-check.mjs`，覆盖 schema、有向边、CLI 泄漏、图片/地图 URL、区块与时间轴等。
   **它不覆盖底图瓦片真渲染、WebGL 上下文、横向溢出、图片 `naturalWidth`** —— 这些只有真浏览器能验，**不要把 `STATIC-OK` 当全量 PASS**。
6. **交付**：`out/<标题>.md`、`.html`、`.data.json`，并说清宿主平台限制与未核实项。

**备查：单段/多段临时查值**（不必自写 HTTP 探针，支持批量）：
```bash
node <skillRoot>/scripts/amap.mjs leg 灵隐寺 曲院风荷 --city 杭州 --depart "2026-12-19 09:00"
node <skillRoot>/scripts/amap.mjs leg "夫子庙>南京站" "夫子庙>南京南站" --city 南京   # 批量，一次查完
```
一条命令出全方式真实对照 ＋ `contentKey`，与生成脚本同走门点口径。点可写名字或 `lng,lat`。单对保持原输出形状，多对包一层 `{depart, legs:[…]}`。

**生成节奏**：正常整单**全量只跑 2 次**（骨架、终版），最多再 1 次修 `STATIC-FAIL`；`--plan-only` 零算路不占。**别为微调全量重跑**。
**本地脚本只改内容 JSON**：**严禁自写脚本拼装 md/html/data 三件套**；接口被拦用 `--places-file` 重跑官方脚本。
**门点必看偏移**：`_gateHint.entranceOffsetMeters` 是入口离中心距离。古城/步行街类 `entrances[0]` 常是外围车行下客点（实测 859m/496m/3222m），盲用会把步行线甩到外环马路。偏移大且属步行簇时核查后写 `gate`，回落中心点用 `_gateHint.center` 同时填 entry 与 exits。
**三条环境提示**：macOS **没有 GNU `timeout`**，别用它包裹命令（会 exit 127）；解析技能 JSON **严禁加 `2>&1`**，只取 stdout（stderr 是日志与 TLS 警告，混读必炸）；**若本次中途改过标题、在 `--out` 目录留下了本单旧标题的废弃文件，仅删除这些旧版文件**；**严禁清空整个目录或删除无关文件**（`--out` 可能指向含其它内容的目录）。

**产物只读**：`.html` / `.md` / `.data.json` 一律由脚本生成，**严禁手改产物或交付件**（重生成即复原且三份分叉）。要改就改内容层或模板后重生成。
**主图默认不逐张下载目视**：默认流直接用骨架里的 `poiInfo` 主图。若某张目视确认拍的不是本体，在内容层写 `"photo": ""` 合法隐藏它并重生成，**不要删产物里的图**。

**试点捷径**：`trip --plan-only` 零算路回显分组与链长、不产文件。改 `--points` 顺序不变解：未改点集/门点时只跑 1 次，不试变体、不为降距离删点、**不 import 内部模块穷举**。
**改 `gate`/点集后**：`trip --plan-only --content <骨架>` 亚秒级预览新站序、`expectedLegKeys` 与 `orphanLegKeys`，对齐 `legs` 键再出终版，**不读源码心算**。
**内容层门禁**：`--content` 传入「无骨架标记、无 `overview.lead`、无 `intro`、无 `legs`」的手写最小文件时**默认 exit 2** 并给出可复制命令；仅调试可 `--allow-partial` 放行。
**节奏软提示**：当日含游览与用餐累计超 `relaxed` 8.5h／`packed` 10.5h 时，stderr 与页面各给一句提示，**不阻断不删点**，决定权在你与用户。

## 行为红线（Agent 会踩坑的十条）

- **用户点名的点绝不替换、绝不跳过**；超容量的点显式列入 `dropped`，不静默丢弃。
- **推荐方式由内容层给**（`legs["A>B"]={mode,reason,sources}`），未填即「按距离」。**算路可行 ≠ 现实可行**（苏堤白堤 24h 禁非机动车，算路仍给骑行），只能联网核验。
- **内容层禁词分级**：天序词等判 FAIL，位置/时段词多只 WARN；字段豁免矩阵见 [内容层撰写](references/content-authoring.md)。
- **`officialTags` 只能来自详情页实测**，不得从父级景区推断；默认流拿不到就留空并标注「未核实」。自撰看点放 `tags`。
- **图片只用高德素材**，产物一律 URL、不得引用本地路径；**默认不换图、不逐张下载目视**。源图不够就如实说分辨率有限，不用图库图冒充。
- **自动选点不保证地理凝聚与代表性**：只保证类目/半径/去重/间距/热度。热度不等于地理核心性，几何过滤器已被真实数据证伪。
- **城市级需求由你策展**：先拟经典游线 → `amap.mjs search "词1@3" --city XX --json` 核实 → `--points` 交规划器。带 `--area`/`--theme` 时才适合热门自动选点。
- **不要重造已有能力**：图用骨架 `photo`、算路用 `amap.mjs leg`。**禁自写探针/爬虫/穷举器/自拼三件套**；验收用 `static-check.mjs` CLI（`--content <文件> [data.json]` 单扫内容层）。
- **工具参数不进产物**：面向用户的正文不得出现 `--xxx`，验收会扫。
- **宿主平台**：iframe 只在支持原生 HTML 的宿主有效；**公众号/小红书/抖音/知乎/掘金/GitHub README/邮件会过滤 iframe**，改用跳转链接或静态图＋链接，交付前说清。

工程机制细节与实测案例见 `references/`，按需一跳读取。

## 附属资源索引（按需一跳读取）

| 文件 | 什么时候读 |
| --- | --- |
| [references/parameters.md](references/parameters.md) | 要确认某参数的默认值、取值范围，或用户要求改阈值/容量/半径时 |
| [references/selection.md](references/selection.md) | 选点不符预期（混入餐馆/合并/过少）、改分组，或海岛/跨江跨水体拆分时 |
| [references/capabilities.md](references/capabilities.md) | 端点报错、字段取不到值、要新增出行方式或嵌入形态时 |
| [references/content-authoring.md](references/content-authoring.md) | 写 `--content` 文件前，或 schema 验收报违反时 |

- **脚本**（发布包内 8 个，纯 Node 无浏览器）：`describe`（自描述）、`amap`（能力层）、`trip`/`citywalk`（生成）、`select`/`render`/`render-md`/`static-check`（共享选点与渲染判据）。
- **样例**：`examples/` 下杭州两日与西湖西北岸各含 `.content.json` 与三件套，写内容层照抄结构。
- **图标**：[assets/icon.jpg](assets/icon.jpg) 仅上架展示，不参与运行，生成时勿引用。