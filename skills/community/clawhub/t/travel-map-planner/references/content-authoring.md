# 内容层撰写指南

脚本管数据，Agent 管人文。**脚本不编造景点介绍。**

## 文件结构

```json
{
  "overview": {
    "lead": "整条行程的导语（≥40 字，验收会量）",
    "points": [{ "label": "分组依据", "text": "为什么这么分天" }]
  },
  "points": {
    "<POI ID>": {
      "intro": "人文来历，联网核验后写",
      "why": "为什么值得去（只写不随路线变化的内在理由）",
      "officialTags": ["逐条实测自该点详情页的官方标签"],
      "tags": ["撰写者归纳的看点词，页面单独标注"],
      "photo": "https://store.is.autonavi.com/showpic/<hash>?operate=merge&w=1600&h=900&position=5",
      "gate": { "entry": {"lng":116.397,"lat":39.917,"name":"午门"}, "exits": [{"lng":116.397,"lat":39.928,"name":"神武门"}] },
      "stayMinutes": 90,
      "insideMeters": 1500,
      "bestTime": "傍晚登塔看夕照，入夜看亮灯",
      "constraints": [
        { "kind": "booking", "days": 1, "text": "须实名预约，每日 8:00 放号，可约未来 7 日", "source": {"title":"…","url":"https://…"}, "checkedAt": "2026-12-17" },
        { "kind": "cutoff", "time": "17:00", "closeTime": "17:15", "months": [11,12,1,2,3], "text": "淡季开放 8:00–17:30，17:00 停止入园、17:15 清场", "source": {"title":"…","url":"https://…"}, "checkedAt": "2026-12-17" },
        { "kind": "closed", "weekdays": [1], "text": "周一闭馆（法定节假日除外）", "source": {"title":"…","url":"https://…"}, "checkedAt": "2026-12-17" },
        { "kind": "entry", "text": "午门唯一入口，神武门/东华门出，不可折返", "source": {"title":"…","url":"https://…"}, "checkedAt": "2026-12-17" },
        { "kind": "fee", "amount": "40 元", "text": "成人票 40 元", "source": {"title":"…","url":"https://…"}, "checkedAt": "2026-12-17" },
        { "kind": "vehicle", "text": "大桥禁摩、禁非机动车", "source": {"title":"…","url":"https://…"}, "checkedAt": "2026-12-17" },
        { "kind": "schedule", "text": "浮桥 16:30 拆开、次日 9:00 接回；20:00 灯光秀", "source": {"title":"…","url":"https://…"}, "checkedAt": "2026-12-17" }
      ],
      "sources": [{ "title": "来源标题", "url": "https://…", "tier": "证据等级（可选）" }]
    }
  },
  "meals": [{ "slot": "晚餐", "minutes": 60, "area": "河坊街 · 南宋御街", "text": "小吃集中在这两条街…" }],
  "lodging": [{ "area": "湖滨 / 龙翔桥片区", "anchorPoi": "龙翔桥地铁站", "why": "地铁直达，两个方向都顺，跨天不必横穿全城" }],
  "returnTrip": [{ "to": "杭州东站", "mode": "公交/地铁", "minutes": 35, "note": "实测 10.2 公里；赶高铁再留 40 分钟安检", "checkedAt": "2026-12-17" }],
  "checklist": [{ "text": "提前 1 天预约…", "source": {"title":"…","url":"https://…"}, "checkedAt": "2026-12-17" }],
  "planB": [{ "when": "下雨", "swap": "湖岸段换室内展馆", "why": "湖岸无遮蔽；出发前确认当日开放" }],
  "budget": [{ "item": "门票", "low": 0, "high": 40, "unit": "元", "note": "口径说明", "source": {"title":"…","url":"https://…"} }],
  "cityTransit": { "lines": [{ "line": "地铁 1 号线 · 龙翔桥站", "use": "西湖东岸最近的一站" }], "note": "出站口以现场指示为准" },
  "legs": {
    "<起点POI ID>><终点POI ID>": {
      "mode": "walk|ride|bus|car|motor",
      "reason": "推荐这种方式的理由",
      "sources": [{ "title": "…", "url": "https://…" }],
      "forbidModes": ["ride"],
      "modeLabel": "轮渡"
    }
  }
}
```

缺 `overview` 时脚本用数据事实兜底并告警，不编造观感。

## officialTags 与 photo 的来源（默认流零浏览器）

**默认流**：`photo` 由生成脚本从 `poiInfo` 主图直接填进骨架；`officialTags` 纯 HTTP 拿不到，**留空并在交付时标注「未核实」**，这是如实降级。

- **分类位与标签位是两回事**：灵隐寺分类是「寺庙」、标签为空数组。此时 `officialTags` 可以只写分类词，但**绝不能借父级景区（西湖整片）的标签填充**。
- `verified:false` 的点 **`officialTags` 留空**，并在交付消息里标注「官方标签未核实」。脚本已内置一次重试，不要再反复重试或自己写爬虫。
- `photo` 直接抄进内容层同名字段即可换图。**默认用主图**：`photoCandidates` 里虽有更大的图，但实测多数拍的不是本体（断桥候选是西湖日落、河坊街候选是星巴克），**换图前必须目视确认拍的是该地点**。`lowRes` 列表里的点主图分辨率就是不够，**如实告知，不外取网图冒充**。

## 内容层禁词与校验口径（与 `scanContent` 实现逐字段一致）

**先分清两层「失败」，不要混为一谈**：

- **进程硬阻断（`exit≠0`、不产出三件套）只有 3 种**：① 半成品内容层门禁（无骨架标记且缺 `overview.lead`/`intro`/`legs`，`exit 2`，`--allow-partial` 豁免）；② 标了 `kind:"entry"` 单向约束却缺相距 >50m 的 `gate.entry`/`gate.exits`（`exit 1`）；③ `--content` 文件不存在或 JSON 解析失败。
- **自检 `STATIC-FAIL`（`static-check.mjs` CLI 退出 1）**：`trip`/`citywalk` 终跑末尾跑 `staticReport` **只报不阻断**（产物照写、进程 `exit 0`、stderr 打 `STATIC-FAIL` 与 `✗`），但既然标了 `STATIC-FAIL` 就必须修内容层重跑到 `STATIC-OK`。`scanContent` 的 `issues`/`arrowIssues`、产物 `orphanLegKeys`（孤儿 `legs` 键）以及 HTML/MD 结构断言（CLI 参数泄漏、缺区块、图片/地图 URL 问题等）都属于这一层。
- **只报 `WARN`（不判 `STATIC-FAIL`）**：词表里的高歧义词与承接句式，交你复核语义，机器绝不因它们拒绝过闸（防止为过闸删掉「第一批国家级…」里的「夜间」、改掉「象征公路的起点」这类官方称号或真实地理事实）。

**已扫字段全集**（词表只扫这些字符串字段；**未列字段一律不扫词表**）：
`overview.lead`、`overview.points[].text`、`points[].why`、`points[].intro`、`points[].bestTime`、`planB[].when`/`swap`/`why`、`meals[].text`、`lodging[].why`、`returnTrip[].note`、`checklist[].text`。
**不扫词表的字段**（写了也不触发词表 WARN/FAIL）：`tags`、`officialTags`、`constraints[].text`、`cityTransit`、`budget`、各 `id`/`label`/`anchorPoi` 等（但 HTML/MD 结构自检另算）。

**6 行词表与有向边对照表**（与 `describe.mjs` 输出 `contentWordingRules.rows` 同源）：

| # | 判据（正则/词） | 扫描范围 | 结果级别 | 豁免 / 不查范围 |
| --- | --- | --- | --- | --- |
| 1 | 天序词：`Day N`（不分大小写）、`第N天/第N站`、`第X天/第X站`（X 为一~十） | 全部已扫字段 | `issues` → `STATIC-FAIL` | 已扫字段内无豁免（「第八市场」不带「天/站」不命中） |
| 2 | 相对天数词：`次日`、`隔天`、`前一天`、`头一天`、`最后一天` | `overview.lead`、`overview.points[].text`、`why`、`intro`、`bestTime` | `issues` → `STATIC-FAIL` | `planB.*`、`meals[].text`、`lodging[].why`、`returnTrip[].note`、`checklist[].text` **豁免**（可写「次日」） |
| 3 | 时段词：`上午/下午/傍晚/清晨/晚上/夜间/黄昏` | `overview.lead`、`overview.points[].text`、`why`、`intro` | 仅 `warns`（WARN） | `bestTime` 及第 2 行豁免字段不查（`allowTime`） |
| 4 | 位置词：`起点/终点/首站/末站/开头/收尾/压轴/后半段/前半段` | 全部已扫字段 | 仅 `warns`（WARN） | 已扫字段内无豁免（`allowTime` 只豁免时段词，不豁免位置词） |
| 5 | 承接句式：`从…走到这里/此处`、`看完…接着`、`逛完…去`、`离开…后`、`上一站/下一站`、`再往…走` | 全部已扫字段 | 仅 `warns`（WARN） | 已扫字段内均只 WARN |
| 6 | 文本含 `X→Y` 或 `X->Y`（`X`/`Y` 为 **2–12 字**、不含空白与标点/括号的中文等片段），`X`/`Y` 与站点名互相包含命中，但不是本次相邻有向边 | 全部已扫字段（站点标签非空时） | `arrowIssues` → `STATIC-FAIL` | 单扫 `--content` 未传 `data.json`（无站序边集合）时不查 |

**写内容前 0.1 秒自查，不用猜词表、不用读源码**（零网络、零浏览器）：
```bash
node <skillRoot>/scripts/static-check.mjs --content <content.json>                # 查词表 issues/warns
node <skillRoot>/scripts/static-check.mjs --content <content.json> <data.json>    # 再查 X→Y 相邻边与孤儿 legs 键
```
退出码：`0` = `STATIC-OK`；`1` = `STATIC-FAIL`（`issues`/`arrowIssues` 非空）；`2` = 用法或文件错误。`warns` 与 `notes` 不影响退出码；`notes` 会提示「填了 `mode` 但没写 `reason`」（生成脚本对这种情况只按「按距离」处理、不标推荐，也不判 FAIL）。也可在跑 `--emit-content-stub` 前先看已有产物 `data.json` 做一次预检；**不要自写脚本复刻这些正则**。

**为什么天序词直接 FAIL、其它只 WARN**：位置叙述由脚本按实际站序拼接（第几站、地图标记、到下一站距离），写死天序重跑必过期；而时段/位置通用词常是官方称号或地理事实，只报 WARN 防误伤。

## 写 `why` 的纪律

- 不得引用页面已不展示的评分/评价数做 superlative。
- 不得写死站序与段距。
- 不得把自撰词放进 `officialTags`（那是官方标签位，自撰词放 `tags`）。
- 理由落在官方标签与可核验史实上。

**实测教训**：曾把西湖整片景区的标签（佛教文化圣地/沉浸式赏景/静谧园林）误挂到灵隐寺——灵隐寺详情页官方标签实际只有「寺庙」。每个点的 `officialTags` 必须逐点抓详情页核对，**不能从相邻或父级景区推断**。

## 段推荐为什么要联网核验

算路接口只回答「这么走可行」，不回答「现实里允许不允许」。

**实测**：苏堤、白堤自 2018-05 起 24 小时禁止一切非机动车，算路仍会给出骑行方案。所以推荐必须带联网核验的理由与来源链接，不能只看距离。

段推荐按 POI 对索引，描述两点间走法、与站序无关，**重跑分组变化也不会过期**。未提供推荐的段页面标「按距离」。注意：`legs` 的键（`起点POI ID>终点POI ID`）对应的是本次**真实相邻段**；若改 `gate` 导致站序变化，旧骨架里的 `legs` 键可能成为孤儿键（不渲染且判 `STATIC-FAIL`），改完门点先用 `trip --plan-only --content <骨架>` 拿 `expectedLegKeys` 对齐（见 [parameters](parameters.md)）。

### 现实禁行与轮渡展示（零地名表可选字段）

- **`legs[key].forbidModes` 与车辆禁行过滤**：段对象可写 `"forbidModes": ["ride"]`（可选枚举 `walk`/`ride`/`bus`/`car`/`motor`），点位 `constraints[]` 的 `kind:"vehicle"` 项也可带 `forbidModes`。脚本会从该段的**「其它方式」对照与卡片后缀「也可…」里过滤掉这些方式**（`roleNote`、HTML 对照行、MD 表格「另有 N 种方式可选」同步按过滤后数量显示），不改自动选中的主方式。
- **`kind:"vehicle"` 约束的自动文本兜底**：没写 `forbidModes` 时，起终点 `kind:"vehicle"` 约束的 `text` 会按**分句**自动识别（按句号/分号/逗号/问号/叹号/换行与「但」断句，句内须含「禁」）：
  - 句内含 `非机动车|自行车|骑行|单车` → 过滤 `ride`；
  - 句内剔除「非机动车」后仍含 `机动车` → 过滤 `car` 与 `motor`（所以「禁止非机动车」不会误伤汽车）；
  - 句内含 `禁摩` → 过滤 `motor`。
  非 `vehicle` 的 `kind` 约束文本不触发上述自动过滤。若文本写法复杂怕歧义，直接写显式 `forbidModes` 最稳。
- **`modeLabel`（轮渡等跨水接驳展示标签）**：`legs[key]` 写 `"modeLabel": "轮渡"` 后，**即使 `mode` 留空也生效**：该段主方式标签显示为「轮渡」（日卡「N 段」构成也单列为「轮渡 N 段」而不再混称步行段），并且**该段不计入 `walkMetersOf` 步行里程/步数**（抬头步行合计与体力步数同步不含这段船程）。同时它也不再触发「长步行暴走」软提示。
  - **注意数值来源与候船时间**：`modeLabel` 只改展示标签与非纯步行口径，段后米数/分钟数仍取算路接口返回值（高德 `walk` 会把轮渡段算进去，但其分钟数未必含候船与上下码头排队）。因此轮渡段务必在站点 `intro`/`constraints` 或交通说明里补明**上下船码头、班次间隔与建议预留候船时间**（附来源），不要让读者以为 23 分钟就能直达。
  - `modeLabel` 不会覆盖备选方式名称，`nav` 导航链接仍指向真实算路方式。

## 参考样例

`examples/西湖西北岸.content.json`（单日，3 条段推荐）与 `examples/杭州两日.content.json`（多日，4 条段推荐）是可直接对照的完整实例。

## 实战字段怎么写（P0/P1/P2 的落点）

- **`stayMinutes` / `insideMeters`**：停留是建议值，内部步行量是**估算**，页面会写「景区内部约 X」。不给就只算段间步行，并如实标注「实际会更多」——评审实测北京篇只标 6.9 公里而真实近 18–20 公里，就是漏了这一项。
- **`constraints[].kind` 是通用枚举**，不是地名表：`entry` 单向进出口 / `closed` 闭馆星期 / `booking` 预约 / `cutoff` 停止入园 / `fee` 费用 / `schedule` 定时时段 / `vehicle` 通行限制。换个城市换个景区同样适用。
  - `kind:"vehicle"`（通行限制）除渲染约束条外，还参与段级「其它方式」禁行过滤（可带 `forbidModes`，规则见上文「现实禁行与轮渡展示」）。
  - `cutoff.time`（`"HH:MM"`）与 `closed.weekdays`（`0=周日`）会被脚本用来做**时刻冲突判定**，所以必须给准。
  - `booking.days` 会渲染成「需预约·提前N天」。
  - **每条都要 `source` 与 `checkedAt`**，否则读者无法复核，等于没核验。
  - **来源优先级**：`closed`/`cutoff`/`booking`/`fee` 等行前硬规则优先引用景区官网、官方公众号公告、政务网或权威媒体；若仅检索到 OTA/社区笔记等聚合来源，**仍须如实写入并附该链接（宁可带限定词写下，绝不因缺官方源而漏写闭馆/停检）**，同时在 `text` 中注明「参考口径，以景区当日公告为准」。
- **稳定规则可写、实时状态不写**：单向游览、周一闭馆、需预约、停止入园时刻、过桥费、拆桥时段属长期规则；实时余票、当日临时闭园、票价变动不承诺。
- **`returnTrip.minutes` 用真实算路取**，别猜：`node scripts/amap.mjs` 或直接用能力层 `leg()` 算「末站→机场/高铁站」，并在 `note` 里留安检与候车余量。
- **`meals` / `lodging` / `planB` 是建议不是核验事实**，不要编造门店评分或营业状态；写品类与街区，具体门店让读者当日复核。
- **`budget` 是区间估算**，在 `note` 里写明口径（含不含大交通与住宿）。

## 内容层写作纪律（补充）

- **避免跨站参照句式**：如「从宫殿与坛庙走到这里」——那些点可能在别的天，重排就穿帮（机器按第 5 行报 `WARN` 交你复核，不判 FAIL，但写作上应改成与站序无关的表述）。
- **方位与史实未经核验**：如「国子监与西侧孔庙相邻」实际写反（孔庙在东、国子监在西，人民日报与北京日报一致）。方位、朝向、左右这类词必须查权威来源。
- **机械复读句式**：每个点都用「官方标签里的……」开头。`why` 要写该点独有的内在理由。


## 本轮新增字段的写法

- **`gate`**：单向景区给 `entry` 与 `exits`（可多个）。不给则脚本自动取接口 `entrances/exits`，都没有就用中心点。**这是零地名表表达单向性的唯一手段**——排序与算路都用「出口→入口」。**一切预填（含 `gate`/`stayMinutes`）都必须在 `--emit-content-stub` 产出的骨架 JSON 上原地修改；勿手写只含局部字段的新 JSON 传给 `--content`，会被门禁拒绝。**改完 `gate` 想先确认链序，用 `trip --plan-only --content <骨架>`（零算路、不产文件，返回精确 `groups` 顺序、`expectedLegKeys` 与失效的 `orphanLegKeys`）。
- **`cutoff.closeTime` / `cutoff.months`**：清场时刻与生效月份。缺 `months` 则全年适用；给了月份而出发月不在其中会告警，避免拿冬季 17:00 去判 7 月行程。
- **`lodging[].anchorPoi`**：住宿片区里的**真实交通节点名**（地铁站/枢纽），脚本 `findPoi` 落在路网点上作跨天参考起点。**不要给片区质心**——可能落水面或园内。
- **`meals[].minutes` / `slot`**：用餐时长与餐次。`slot` 取 早餐/午餐/晚餐/夜宵 才会被插进时间轴；也可给 `afterId` 指定在哪站之后。不插用餐的时间轴是假的。
  **插入时刻（脚本内置，此前只在源码里，害 Agent 去 grep）**：早餐 **8:00**、午餐 **11:30**、晚餐 **17:30**、夜宵 **21:00**。给了 `afterId` 则按该站之后插，不按时钟。`meals[].area` 与 `afterId` 的插入与过滤规则为纯几何/字符串匹配，没有额外禁词。

## 从 SKILL 正文下沉的工程机制与实测案例

- **内容层分工**：脚本出实景主图、坐标地址、路线与逐段距离时长、分组、位置叙述；Agent 出 `overview`、`intro`、`why`、`officialTags`、`tags`、`sources`。评分与评价数**仅用于内部热度排序，不在页面展示**。
- **时间轴与体力预算**：按出发时刻 ＋ 每站建议停留 ＋ **采用方式**段耗时推时间轴，用餐作为节点插入。**步数只算真步行**：步行段全长 ＋ 公交/地铁换乘接驳 ＋ 景区内部量；骑行/公交/驾车里程单列，显式写了 `modeLabel` 的接驳段（如轮渡）不计入 `walkMetersOf`，绝不把坐船或坐车里程冒充步行。头部步行合计、体力框同走 `walkMetersOf`/`dayLoad` 口径。
- **约束冲突机器判定**：到达晚于 `cutoff.time`、出发日命中 `closed.weekdays`、离站晚于 `closeTime`（清场）、约束 `months` 与出发月不符，一律标红并写进 `data.conflicts`，页面可见。通用时刻算术，事实来自内容层。
- **带片区的餐次只在匹配当天出现**：`meals[].area` 的专名若不在当日任何站点名/地址中，退化为「就近用餐」——否则会在雷峰塔门口叫人去 5 公里外的灵隐吃午饭。
- **步数分档**：给了 `insideMeters` 才报 ±12% 区间；未给则只报下界「段间至少约 X 步（未计景区内部）」，不给带上限的伪区间。
- **有向边与词表判据**：统一以上方「内容层禁词与校验口径」的 6 行对照表和 `static-check.mjs --content` 实测结果为准（与 `static-check.mjs` `scanContent` 同一实现，不再在多处各写一套词表口径）。
- **官方标签上限 4 个**：19 个全列是噪音。**不硬取前 4**——被 `bestTime`/`why`/`intro` 引用的标签优先保留，其余按内容层顺序补齐（否则会把正在引用的「夜景」截掉）。
