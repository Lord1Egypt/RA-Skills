# 参数全表

默认值逐条取自脚本实际读取处，不是设计意图。两脚本各自只认自己表里的参数，传了对方独有的参数会被当作未知参数报错退出（exit 2）。

## 两模式共有

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--city` | **必填** | 城市名。只认行政区解析结果，见「输入校验」 |
| `--points` | 无 | `"名1;名2"`（中英文分号均可）。给了就用，不擅自替换或跳过 |
| `--area` | 无 | 区域名，用于热门搜索与半径判定 |
| `--theme` | `景点` | 搜索主题词，如 `咖啡`/`博物馆`/`书店` |
| `--content` | 无 | 内容层 JSON 路径（人文介绍、推荐理由、段推荐） |
| `--places-file` | 无 | 外部坐标与候选点 JSON 路径。传了即跳过城市解析与 POI 检索接口，候选点带坐标直接进官方分组/排序/算路/渲染（schema 见下节） |
| `--route-data` | 无 | 外部实查路线 JSON（数组或 `{routes:[...]}`），按方向补各段距离/时长/来源链接（T2 通道，与坐标文件内 `routes` 合并） |
| `--allow-estimate` | **关闭** | 显式布尔开关：只有带上它才允许 T3 几何估算（默认绝不静默估算）。估算段在 data/HTML/MD 全部标「估算」 |
| `--title` | 无 | 产物标题，决定文件名 |
| `--out` | citywalk `./citywalk-out`；trip `./trip-out` | 产物目录 |
| `--depart` | 次日 09:00:00 | 出发时刻 `"YYYY-MM-DD HH:MM[:SS]"`。公交/地铁/驾车方案集随时刻变化，必须固定 |
| `--mode-ladder` | `walk:3000,ride:8000,bus:30000,car` | 距离→方式阶梯，末项可省阈值 |
| `--radius` | citywalk 区域 3000 / 城市 10000；trip 区域 5000 / 城市 15000 | 热门候选过滤半径（米）。**两模式默认不同** |
| `--min-gap` | 150 | 相邻点最小间距（米）。实际生效值按片区自适应下调，见 selection.md |
| `--min-reviews` | 20 | 热度绝对下限（评论数） |
| `--min-reviews-ratio` | 0.05 | 热度相对分位，以池内中位数为上限 |
| `--src` | 无 | 整体改写归因值 |
| `--host` | 自动探测 | 指定宿主名，拼进 `src=skill_travel-map-planner_<宿主>` |

## citywalk 独有

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--max-points` | 热门 6 / 点名 10 | 站点数上限，硬上限 10。给了 `--points` 点名时默认放到硬上限 10，避免把用户指定的点静默截断；显式传值则按用户给的来 |
| `--max-km` | 无 | 总里程上限（公里）。加入下一点会超出即停止收链 |
| `--start` | 无 | 起点锚点名。定位失败则回落到热度最高的点起算 |

## trip 独有

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `--days` | **必填**（支持 `auto`） | 天数，取值夹到 1–7；传 `--days auto` 时按 `ceil(候选点数/perDay)` 推算（夹 1–7，候选为空默认 2），产物抬头与 `data.daysBasis` 写明「未指定天数，暂按 N 天规划」 |
| `--per-day` | 4（`--pace packed` 时 6） | 每天点数上限，硬上限 10。作为分配约束而非事后裁剪 |
| `--pace` | relaxed | `packed` 提高每天点数 |
| `--transfer` | bus | 跨天转移方式，`bus` 或 `car`（非 car 一律按 bus） |
| `--same-city-km` | 25 | 相邻两天点集质心距 ≤ 此值视为同城连住，转移改用住宿锚点作参考起点。是几何启发式阈值，不是地名规则 |

## 试点与门禁开关（两生成脚本共有）

| 参数 | 作用 |
| --- | --- |
| `--plan-only` | `trip`：回显分组、`dayChainMeters`、`planCost` 与 `groups`（含每点 `kmFromCenter`），**零算路、不产任何文件**。规划器对输入顺序完全不变（`orderInvariant: true`），**未改点集/门点时只跑 1 次**，不要试变体或 import 内部模块穷举。**改了 `gate` 或点集**：用 `trip --plan-only --content <骨架.json>` 亚秒级预览新站序，JSON 另附 `expectedLegKeys`（各天相邻 `fromId>toId` 键数组，与正式跑链序完全一致）与 `orphanLegKeys`（原 `content.legs` 中在新站序下失效的键），对齐 `legs` 键再出终版。`citywalk --plan-only` 只看选点候选池（未算路，正式站序以生成时为准，不输出 `expectedLegKeys`） |
| `--allow-partial` | 放行「手写最小内容层」（默认 exit 2 阻断），仅调试用 |
| `--hubs "站1;站2"` | trip 独有。同一轮算完各枢纽返程并预填骨架 `returnTrip._measured`（**mode 留空**，由你核验后选定） |
| `--lodging "地铁站"` | trip 独有。解析住宿锚点并预填骨架 `lodging[].anchorPoi` 与 `_resolved`（area/why 仍需核实） |

## 内容层骨架与单段查值

| 命令 | 作用 |
| --- | --- |
| `trip/citywalk --emit-content-stub [--detail detail.json]` | **默认流推荐**：同一轮把 data/html/md 与骨架一起写出（不再早退，零浏览器）。不传 `--detail` 时 `photo` 从 `poiInfo` 主图回填 |
| `amap.mjs leg <点A> <点B>` 或 `leg "A>B" "C>D"` | 全方式真实对照 ＋ `contentKey`，**支持批量**。点可写名字或 `lng,lat`；单对保持原形状，多对包 `{depart, legs:[…]}` |

**不要自写算路探针、不要手动下载图片、不要自建 stub**——这三件事技能都已提供。

## 配额与门点

- `--per-day` 数的是**联游组**：相邻 <400m 的点合成一个配额单位（`UNIT_GAP`），点全部保留。
- 门点坐标优先取内容层 `gate.entry` / `gate.exits`，其次取接口 `entrances/exits`，都无则用中心点。
- 标签上限 `TAG_MAX = 4`，被本文引用的标签优先。

## 长度预算不是独立参数

单段长度预算由**阶梯里步行档的阈值**推导（默认 3000 米），没有 `--max-leg` 这个参数。要放宽或收紧步行范围，改 `--mode-ladder` 的 `walk:` 阈值。

- trip：作为分组惩罚项（软约束），超预算段保留并如实列出。
- citywalk：仅**热门自动选点**时，若该段直线距离 > 步行阈值×2 且池内还有替代点，才跳过该点。用户点名的点一律保留。

## 从 SKILL 正文下沉的工程机制与实测案例

- **出行方式按距离阶梯自动选**：默认 ≤3km 步行、≤8km 骑行、≤30km 公交/地铁（无方案回落摩托）、更长驾车，可用 `--mode-ladder` 自定义。五种方式都有实测端点。同时给出**多方式对照**：按「值得考虑」的距离带算出各可行方式的真实距离时长（不给 300 米推荐驾车、不给 30 公里推荐步行），页面列出并各带走法链接。
- **跨天转移锚点**：相邻两天点集质心距 ≤`--same-city-km`（默认 25）视为同城连住，转移改用内容层 `lodging[].anchorPoi` 指定的**真实交通节点**（不取片区质心，质心可能落水面），文案标「次日出发参考」并说明 ±5–10 分钟误差；超阈值按跨城处理。
- **摩托只作兜底**：公交/地铁有方案就不列摩托（城市核心区与跨江跨海通道普遍禁摩）；仅公交/地铁无方案且超骑行带时列出。

## 外部坐标与路线文件（站点风控降级核心）

当 `www.amap.com` 的 POI 主检索接口（`poiInfo`）返回非 JSON 风控验证页时，脚本先按接口路径熔断并自动尝试**纯 HTTP 免 Key 备用通道 T1a**：城市解析走 `/ssr/api/getDistrict`，POI 检索走 `/service/poiTips`（仍会尽力给真实算路与连线地图）。

若 T1a 也被风控（`doctor` 显示 `mode = "offline"`）或算路接口不可用，此时 **Agent 用 `web_search` 查景点公开坐标与路线数值出处**（WorkBuddy 等环境实测 `web_search` 可用），写外部坐标 JSON 喂给官方 `trip.mjs` / `citywalk.mjs`——三件套、`embed/dir` 连线图、分组与 `static-check` 全部仍由官方脚本生成，绝不需要外部 API Key 或浏览器。

### `--places-file` 完整 schema

```json
{
  "coordSystem": "gcj02",
  "coordSource": "https://公开坐标来源页面",
  "city": { "name": "绍兴", "adcode": "330600", "lng": 120.58, "lat": 30.0, "coordSystem": "gcj02" },
  "points": [
    { "name": "鲁迅故里", "lng": 120.5764, "lat": 29.9939, "address": "鲁迅中路", "photo": "https://example.com/pic.jpg", "id": "可选原POI_ID" }
  ],
  "routes": [
    { "from": "鲁迅故里", "to": "沈园", "mode": "walk", "meters": 1100, "minutes": 16, "source": "https://example.com/route" }
  ]
}
```

规则（机器强校验，违反直接报错退出）：
- **`coordSystem` 必填**：`gcj02` / `wgs84` / `bd09`（可写在顶层统一默认，也可逐点覆盖）。脚本内置 WGS-84→GCJ-02 与 BD-09→GCJ-02 纯数学转换；**缺 `coordSystem` 或非法值直接报错**，绝不混坐标系画偏几百米。
- **`coordSource` 必填**：每个点的公开坐标出处链接或明确出处说明（可顶层统一给）。缺了直接报错，防止把无出处坐标冒充官方来源。
- 坐标来源合规：坐标属地理位置事实。若从百度系网页取的坐标须标 `bd09`；OSM/网页经纬度多为 `wgs84`；高德来源标 `gcj02`。
- **`id` 稳定性**：不给 `id` 时按点名哈希生成稳定 ID（与数组顺序无关），因此骨架与 `--content` 终版用**同一个文件**即可保证 ID 与 `legs` 键一致。合成 ID 不会拼进 `/place/{id}` 详情路径（页面自动改指坐标导航链接）。
- **图片 `photo`**：仅接受 `https://`（`http` 自动转 https，非 https 置空）；缺失时模板自然不渲染图并注明照片来自外部文件，不伪造图 URL。HTML 图注只对非高德图床标「实景图（外部来源）」。
- **与 `--points` / `--area` / `--theme` / `--max-points` / `--max-km` 的关系**：
  - 同时给 `--points`：在文件点位里按名字精确匹配（无精确再取名称覆盖 ≥0.8 的最佳项），**匹配不到绝不拿别的点顶替**，点名点按坐标就近串联，不静默跳过。
  - 不给 `--points`：文件 `points` 作为候选池走官方 `buildPool` 去重/间距/容量流程；未显式传 `--radius` 时不套用默认半径误删候选；外部坐标与官方 API 均不含评论数，**跳过评论数热度门限**。
- **单轮缺天数**：`--days auto` 按 `ceil(候选点数 / perDay)` 推算（夹 1–7），`data.daysBasis` 写明 `auto（用户未指定天数，暂按 N 天规划）`，页面边界同步披露。

### `--route-data` / `routes`（T2 外部实查路线）

- `mode` 取值 `walk` / `ride` / `bus` / `car`；`meters`、`minutes` 必须为非负数字；`source` 填来源链接（HTML 段旁自动附「路线来源」跳转链接）。
- 匹配优先级在单段内低于 T0 站点算路实测、高于 T3 几何估算：`from`/`to` 写**点名、label 或 POI ID**均可（步行/骑行/驾车允许反向复用匹配，公交只正向匹配）。未匹配到该方式的外部路线时不伪造该方式数值。

## 通道预检（doctor）与独立自检 CLI

1. **通道预检**（约 3–5 秒，4 个接口并发探测，勿反复全量重跑 `trip`）：
   `node <skillRoot>/scripts/amap.mjs doctor --city <城市>`
   - 探测四个纯 HTTP 接口：`district`（`/ssr/api/getDistrict`）、`poiInfo`（`/service/poiInfo`）、`poiTips`（`/service/poiTips`）、`route`（步行算路），输出各自 `ok` / `ms` / `code`。
   - 汇总 `mode`：`T0`（主检索与算路都可用）/ `T1a`（POI 主检索不可用，但行政区或位置提示接口可用，脚本自动降级）/ `offline`（POI 检索全不可用，需 `--places-file` 外部坐标）。`nextSteps` 给出当前环境该带的参数组合。全程零浏览器、免 Key。
2. **接口非 JSON 报错处理**：`getJson` 一旦收到非 JSON（HTML 验证页等）会按「域名 + 接口路径」熔断该路径并在报错中提示停重试、跑 `doctor`；**不同路径互不误伤**（`poiInfo` 被拦不影响 `getDistrict` 与 `poiTips`）。
3. **独立静态自检 CLI**（无需 `import` 内部模块）：
   - 全量自检：`node <skillRoot>/scripts/static-check.mjs <html文件> <data.json> [content.json] [--md <md文件>]`
     - `STATIC-OK` 退出码 `0`；`STATIC-FAIL`（含内容层站序断言如「第2站」、孤儿 `legs` 键、CLI 参数泄漏等）退出码 `1`，stdout 输出 `{ok, verdict, issues, warns, counts}`。
   - 单扫内容层（0.1 秒、不读 html/md）：`node <skillRoot>/scripts/static-check.mjs --content <content.json> [data.json]`
     - 输出 `{ok, verdict, scope:"content", issues, arrowIssues, warns, notes, arrowChecked}`；`ok:true` 退出码 `0`，`STATIC-FAIL` 退出码 `1`，用法/文件错误退出码 `2`。
     - 不传 `[data.json]` 时查词表（词表范围与豁免矩阵见 [内容层撰写](content-authoring.md) 的 6 行表）；同时传产物 `data.json` 会一并校验 `X→Y` 相邻边与孤儿 `legs` 键（`arrowChecked:true`）。
   - **区分生成脚本与独立 CLI 的退出码**：`trip`/`citywalk` 终跑对 `STATIC-FAIL` **不 exit 阻断**（三件套照写、exit 0、stderr 打 `✗`），看到 `STATIC-FAIL` 仍须修内容层重跑到 `STATIC-OK`；`static-check.mjs` CLI 遇 `STATIC-FAIL` 则以退出码 `1` 返回，适合单轮内自查。
