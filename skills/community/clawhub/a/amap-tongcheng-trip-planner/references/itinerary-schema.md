# 行程 JSON 结构（itinerary.json）

`scripts/render_itinerary.py` 的输入，渲染结果只有一个 Markdown 文件。完整示例见 `assets/example-itinerary.json`。

保存位置：`outputs/<YYYYMMDD>-<城市>-<天数>日/itinerary.json`，例如 `outputs/20261212-杭州-3日/itinerary.json`。修改行程时就地更新这份文件。

## 顶层字段

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `title` | string | 是 | 行程标题，也是 Markdown 文件名，如"杭州 3 日慢游" |
| `city` | string | 是 | 目的地城市 |
| `start_date` | `YYYY-MM-DD` | 是 | 第一天日期 |
| `pace` | `relaxed` / `normal` / `packed` | 否 | 默认 `normal`，决定校验阈值 |
| `travelers` | object | 否 | `{adults, children, elderly, notes}`；人数也用于分摊高速费 |
| `base` | object | 整趟住一家时强烈建议 | 住宿基点 `{name, poi_id, lon, lat, address, note, price, booking_url}`，`price` 必填（每晚价格，标明是否参考价，见 `pricing.md`）。**必须有坐标**：每天首段、末段的导航链接以它为起终点。每晚住不同地方时改写 `days[].base`，顶层可不写 |
| `origin` | object | 有出发地时必需 | 出发地 `{name, lon, lat, poi_id}`，行程卡 Day1 的第一站。不写时取去程 transport 的 `from` |
| `return_to` | object | 否 | 返程终点，同上结构，行程卡最后一天的最后一站。不写时取返程 transport 的 `to` |
| `transport` | array | 否 | 大交通，见下 |
| `weather` | array | 否 | `[{date, day, night, temp}]`，只填 `maps_weather` 返回的日期 |
| `alerts` | array | 否 | `[{level: "info" / "warn", text}]` |
| `days` | array | 是 | 逐日安排，见下 |
| `budget` | object | 否 | `{currency, per_person, items: [{item, amount, note, source}]}`，`amount` 填数字；只有按 `pricing.md` 查遍仍无公开价、且 `note` 写明"已查：…"时才可为 `null`。**不要手动加高速费条目**，脚本会根据各段 `toll_yuan` 自动追加 |
| `packing` / `assumptions` / `tips` | string[] | 否 | 行李清单 / 规划假设 / 实用提示 |
| `amap` | object | 否 | `{personal_map_uri}`，来自 `maps_schema_personal_map` |
| `chengxin_md` | string[] | 否 | 同程结果 Markdown 文件名（相对 `itinerary.json` 所在目录），原样附在行程末尾 |
| `sources` | object | 否 | `{fetched_at, tools: [], notes}`，写进页脚 |

## transport[]

| 字段 | 必需 | 说明 |
| --- | --- | --- |
| `direction` | 是 | "去程" / "返程" / "中转" |
| `label` | 是 | 如"G7311 上海虹桥→杭州东"或"上海 → 杭州 自驾" |
| `depart`, `arrive` | 否 | `YYYY-MM-DD HH:MM` |
| `price`, `source` | 火车/飞机/汽车必填 | 票价按 `pricing.md`「大交通」查；`source` 写来源（同程、高德或网页） |
| `mode` | 自驾必需 | `driving`。火车、飞机不填 |
| `from`, `to` | 自驾必需 | `{name, lon, lat, poi_id}`，用于导航链接、高速费表和行程卡起终点。`poi_id` 缺失时行程卡会漏掉出发地/终点，校验会告警 |
| `distance_m`, `duration_s`, `toll_yuan`, `toll_distance_m`, `toll_roads` | 自驾必需 | 来自 `route_cost.py` |
| `policy` | 否 | 导航偏好，见下方 leg |

## days[]

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `date` | `YYYY-MM-DD` | 是 | 应等于 `start_date` + 序号 |
| `theme` | string | 否 | 当天主题 |
| `area` | string | 否 | 主要片区 |
| `base` | object | 多城市行程必需 | **当晚**住宿，结构同顶层 `base`。没写的天沿用顶层 `base`。最后一天返程不住宿时不写 |
| `items` | array | 是 | 按时间顺序的条目 |

## items[] 条目类型

**`poi`（景点） / `meal`（餐饮） / `hotel`（入住/回酒店）**

| 字段 | 必需 | 说明 |
| --- | --- | --- |
| `type` | 是 | `poi` / `meal` / `hotel` |
| `start`, `end` | poi、meal 必需 | `HH:MM`；hotel 可只填 `start` |
| `name` | 是 | 高德 POI 名称，也是导航链接里显示的站名 |
| `lon`, `lat` | poi、meal 必需，hotel 建议 | 数字，来自 `maps_search_detail.location` |
| `poi_id` | 推荐 | 高德 POI ID，生成行程卡时必需 |
| `cost` | poi、meal 必填 | 景点写门票（如 `"¥40/人（成人票）"`、`"免费（需预约）"`），餐饮写人均（如 `"¥74"`）；按 `pricing.md` 查，不写"待定" |
| `rating`, `open_time`, `opentime2`, `address` | 否 | 取自 `maps_search_detail` |
| `photo` | poi 必需 | 景点配图，原样填 `maps_search_detail` 的 `photo` 字段（http 也可以，渲染时自动转 https 并缩成 640×400）；高德没有图时填 `""` 表示已查过。只给景点渲染配图，餐饮和住宿不渲染 |
| `desc`, `tags`, `alt`, `booking_url` | 否 | 玩法说明 / 标签 / 备选 / 同程预订链接 |

**`leg`（两站之间的移动）**

| 字段 | 必需 | 说明 |
| --- | --- | --- |
| `mode` | 是 | `walking` / `bicycling` / `transit` / `driving` / `taxi` |
| `duration_s` | 是 | 秒 |
| `distance_m` | 否 | 米 |
| `toll_yuan` | `driving` 必需；`taxi` ≥ 20 km 必需 | 过路费（元），来自 `route_cost.py`，没有高速填 `0` |
| `fare_yuan` | `taxi`、`transit` 必需 | 打车填整车价（`route_cost.py` 的 `taxi_cost_yuan`），公交/地铁填每人票价（`route_cost.py --mode transit` 的 `fare_yuan`）；脚本自动汇总进预算 |
| `toll_distance_m`, `toll_roads` | 否 | 收费里程、收费道路名，来自 `route_cost.py` |
| `policy` | 否 | 导航偏好，写进高德导航链接。驾车：0 推荐 / 1 避免拥堵 / 2 避免收费 / 3 不走高速；公交：0 最佳 / 1 换乘少 / 2 步行少 / 3 不坐地铁 |
| `note` | 否 | 如"地铁 1 号线 龙翔桥 → 凤起路" |

leg 不需要写起终点：渲染脚本取它**前后最近的有坐标条目**作为"上一站 → 下一站"。前面没有就用**前一晚**的住宿（当天从酒店出发；Day 1 用当晚住宿），后面没有就用**当晚**的住宿（回酒店或去下一家酒店）。住宿取 `days[].base`，没写取顶层 `base`。所以 note 条目可以夹在中间，不影响导航链接。

多城市行程（如自驾环线、每晚换地方）：每天写自己的 `base`，换城市那天最后一段 leg 自动指向新酒店，第二天第一段从新酒店出发。渲染时「交通与住宿」按晚列出住宿（连住几晚合并），每天标题下写"今晚住"；行程卡每天以当晚酒店结束、次日从它开始。

**`note`（自由提示）**：`{type: "note", start?, text}`。

## 渲染结果

- 每个 leg 一行：方式、距离、耗时、高速费（驾车段无收费时写"无高速费"）、`🧭 导航：上一站 → 下一站` 链接。
- 导航链接格式：`https://uri.amap.com/navigation?from=lon,lat,名称&to=lon,lat,名称&mode=car|bus|walk|ride[&policy=N]&coordinate=gaode&callnative=1`。移动端装了高德会直接唤起 App，未安装则打开网页版。
- 有过路费或有未查询段时，生成「高速费用」表（逐段 + 合计），并在预算中追加"高速费"：`per_person=true` 时按人数分摊，否则记整车金额。
- 有 `amap.personal_map_uri` 时，顶部生成「整条行程导入手机高德」小节：链接单独一行纯文本供复制（不做成可点链接，`amapuri://` 会被阅读器拦截；也不放代码块，复制时会带上 ``` 标记），并列出行程卡每天的站点。
- `--personal-map-payload`：只输出 `maps_schema_personal_map` 的入参（出发地 → 各天站点 → 返程终点），不渲染。

## 校验规则（`--check-only`）

errors（必须修）：缺必需字段、`base` 不是对象、时间格式错误、`end` 不晚于 `start`、相邻条目时间重叠、poi/meal 缺坐标、当天是闭馆日、自驾大交通缺 `from`/`to` 坐标。

warnings（逐条处理）：
- **必须修**：驾车/长途打车段或自驾大交通"未查询过路费"；住宿缺坐标；多城市行程某晚没有住宿；leg"找不到前后坐标点，无法生成导航链接"；出发地或返程终点缺坐标 / 缺 `poi_id`。
- 酌情处理：缺 `poi_id`、时段不在营业时间内、景点离开晚于关门前 30 分钟、两站之间缺 `leg`、路程塞不进间隔、单段或全天超过节奏上限、日期不连续、行程卡链接格式不对、`chengxin_md` 文件不存在。

`open_time` 只填出行日期适用的时段（季节性营业见 `amap-tools.md`）；多段营业如 `11:00-14:00 16:00-21:00` 原样写入，脚本会逐段匹配。
