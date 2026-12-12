# 高德地图 MCP 使用要点

高德官方托管 MCP：`https://mcp.amap.com/mcp?key=<Key>`（Streamable HTTP，无状态）。坐标系 GCJ-02，格式一律 `经度,纬度`。

工具在不同客户端里可能带前缀（如 `mcp__amap-maps__maps_text_search`），下文用去掉前缀的名字。客户端按需加载工具时，先一次性加载要用的几个再调用。

> 隐私：这里的查询会把城市、景点和酒店名称、各站坐标、路线起终点发给高德。按 `SKILL.md`「隐私与外部服务」一节处理：只发查询必需的内容，第一次调用前告诉用户，出发地默认用城市、镇或车站级别的位置。

## 工具速查

| 工具 | 入参 | 关键返回 | 用途 |
| --- | --- | --- | --- |
| `maps_text_search` | `keywords`, `city`, `citylimit` | `pois[].id/name/address/typecode/photo` | 按名称找点。**不返回坐标** |
| `maps_around_search` | `keywords`, `location`, `radius`(米), `strategy`(1=扫街榜优先) | 同上 | 找某点附近的餐厅、咖啡、厕所、停车场 |
| `maps_search_detail` | `id` | `location`, `rating`, `cost`, `open_time`, `opentime2`, `business_area`, `type`, `photo` | 入选点必须调用，拿坐标、营业时间和景点配图 `photo` |
| `maps_geo` | `address`, `city` | `location` | 解析片区、地址、地标为坐标（如住宿区中心点） |
| `maps_regeocode` | `location` | 行政区划地址 | 反查坐标属于哪个区 |
| `maps_weather` | `city` | `forecasts[4]`：`date/dayweather/nightweather/daytemp/nighttemp` | 今天起 4 天预报 |
| `maps_distance` | `origins`(多个用 `\|` 分隔), `destination`, `type`(1 驾车/0 直线/3 步行) | `results[].distance`(米)/`duration`(秒) | 批量测距，排线首选，返回很轻 |
| `maps_direction_driving` | `origin`, `destination` | 路线步骤、距离、耗时 | 只看具体走法时用。**不返回过路费**，算高速费改用 `route_cost.py` |
| `maps_direction_walking` | `origin`, `destination` | 同上 | 100 km 内 |
| `maps_direction_bicycling` | `origin`, `destination` | 同上 | 500 km 内 |
| `maps_direction_transit_integrated` | `origin`, `destination`, `city`, `cityd` | 多方案 × 多段 | 地铁公交方案。返回很重，只取第一个方案的总耗时、换乘线路名、步行距离 |
| `maps_schema_personal_map` | `orgName`, `lineList[{title, pointInfoList[{name, lon, lat, poiId}]}]` | `amapuri://workInAmap/createWithToken?...` | 生成可导入高德 App 的行程卡 |
| `maps_schema_navi` | `lon`, `lat` | 唤起导航 URI | 单点导航，不是行程卡 |
| `maps_schema_take_taxi` | `slon/slat/sname`, `dlon/dlat/dname` | 唤起打车 URI | 单段打车 |
| `maps_ip_location` | `ip` | 城市 | 用户没说出发地时可辅助推断，需告知用户 |

## 常用调用链

**找景点并拿到可排线的数据**

1. `maps_text_search(keywords="灵隐寺", city="杭州", citylimit=true)`
2. 从结果中挑主体 POI（`typecode` 以 `11` 开头为风景名胜；排除"售票处""-天王殿"这类子点，除非用户要的就是它）
3. `maps_search_detail(id)` → 取 `location`、`rating`、`open_time`、`opentime2`、`cost`

**找某点附近的吃的**

1. `maps_around_search(keywords="杭帮菜", location="<点坐标>", radius="1500", strategy=1)`
2. 挑 2–3 家调用 `maps_search_detail` 看评分、人均和营业时间，选一家进行程，另一家写成备选

**一天的路程**

- 有序点列 P0(酒店)…Pn：步行段用 `maps_distance(origins="Pi", destination="Pi+1", type=3)`。
- 驾车段、20 km 以上打车段：用下面的 `route_cost.py` 批量查，同时拿到距离、耗时和过路费，不要再用 `maps_distance type=1`。
- 需要公交方案的段再调 `maps_direction_transit_integrated`。

## 高速费、打车费、公交票价：`scripts/route_cost.py`

驾车模式（默认）返回高速费和打车费估算 `taxi_cost_yuan`；`--mode transit --city <城市> [--cityd <到达城市>]` 返回公交、地铁或跨城高铁第一方案的每人票价 `fare_yuan`、耗时和线路名。MCP 的 `maps_direction_transit_integrated` 不带票价字段，要票价就用这个脚本。实测（2026-12-09）：杭州湖滨 → 灵隐打车约 ¥22、公交 ¥3；上海虹桥 → 杭州东 G231 ¥78。

高德 MCP 的驾车工具不返回过路费，本脚本直接调用高德 Web 服务 v5 驾车接口（`show_fields=cost`），返回官方计费结果（7 座及以下小客车）。

```bash
S="$SKILL_DIR/scripts"   # $SKILL_DIR = 本技能目录，见 SKILL.md「路径约定」
# 单段
python3 $S/route_cost.py --from 121.473701,31.230416 --to 120.160796,30.263346 --id 去程
# 批量：文件内容为 [{"id":"d1-3","from":"lon,lat","to":"lon,lat"}, ...]
python3 $S/route_cost.py --batch <临时文件>.json
```

| 参数 | 说明 |
| --- | --- |
| `--strategy` | 32 高德推荐（默认）/ 34 高速优先 / 35 不走高速 / 36 少收费 |
| `--cartype` | 0 燃油（默认）/ 1 纯电 / 2 插混 |

返回 `results[]`：`distance_m`、`duration_s`、`toll_yuan`、`toll_distance_m`、`toll_roads`、`alternatives`（另外最多 2 条备选路线的距离、耗时、过路费）。原样写入 leg 或自驾 `transport`。

实测（2026-12-08）：上海人民广场 → 杭州湖滨 180 km、约 2 小时 52 分、¥71（G60 沪昆高速、S2 杭甬高速）；备选里有 0 元方案，但约 4 小时 51 分。杭州市区内各段均为 0 元。

- 在工作区根目录运行。Key 只从环境变量 `AMAP_WEB_KEY` 读取，只发送给 `restapi.amap.com`；脚本不读取任何配置文件，不打印 Key，也不要在对话里输出它。`--check` 只报告是否已设置。未设置时的配置方法见 `connector-setup.md` 第二节。
- 批量模式内部串行、每次间隔约 0.35 秒并自动重试，不会触发 QPS 限流；不要同时开多个批量进程。
- 接口不考虑节假日免费通行和 ETC 折扣，交付时注明。
- 批量临时文件用 `mktemp` 放到工作区外，用完删除；不要把它留在 `outputs/`。

## 导航链接（渲染脚本自动生成）

用高德官方 URI API 生成"上一站 → 下一站"的路线规划链接，移动端装了高德 App 会直接唤起，未安装则打开网页版：

```
https://uri.amap.com/navigation?from=<lon>,<lat>,<名称>&to=<lon>,<lat>,<名称>&mode=<car|bus|walk|ride>[&policy=<N>]&coordinate=gaode&callnative=1&src=travel-agent
```

- leg 的 `mode` 映射：`walking→walk`、`bicycling→ride`、`transit→bus`、`driving/taxi→car`。
- `policy`：驾车 0 推荐 / 1 避免拥堵 / 2 避免收费 / 3 不走高速；公交 0 最佳 / 1 换乘少 / 2 步行少 / 3 不坐地铁。
- 微信、QQ 内置浏览器可能拦截唤起，Markdown 里已提示用户用系统浏览器打开。
- 不要用 `maps_schema_navi` 生成逐段导航：它只有终点、没有起点和方式，且返回的 `amapuri://` 在多数 Markdown 阅读器里点不开。

## 已知的坑

- **QPS 限流**：同一时刻并发超过约 3–4 个请求会返回 `CUQPS_HAS_EXCEEDED_THE_LIMIT`。每批最多并发 3 个，报错后等 1–2 秒重试，最多 3 次。并行派发多个 `poi-scout` 时也共享这个额度，片区超过 3 个就分两批派。
- `maps_text_search` / `maps_around_search` 不给坐标，必须再查 `maps_search_detail`。
- **配图 `photo`**：常见两种地址。`store.is.autonavi.com/showpic/...` 是高德图床，支持 https、无防盗链，可加 `?operate=merge&w=640&h=400&position=5` 服务端缩图（原图约 60 KB–1 MB，缩后约 30 KB），渲染脚本会自动处理；`aos-comment.amap.com/...` 是用户评论图，可能过期返回 404，所以交付前用 `--check-photos` 过滤。`photo` 为 `null` 时表示高德没有图，填 `""`。
- **营业时间分季节**：例如雷峰塔 `open_time` 返回 `08:00-19:00 08:00-20:00 08:00-17:30`，三段分别对应三个季节，真实规则在 `opentime2`（`11-01至03-15 ... 08:00-17:30 最晚进入17:00`）。写入行程时把 `open_time` 改成**出行日期适用的那一段**，否则校验脚本会按错误时段判断。
- **多段营业**：餐厅常见 `11:00-14:00 16:00-21:00`，校验脚本会逐段匹配，原样写入即可。
- **闭馆日写在 `opentime2`**：如"周一 全天不开放""周二 全天关闭"。行程 item 里保留 `opentime2`，校验脚本会据此拦截闭馆日安排。
- `open_time` 为空但 `opentime2` 有值时（如浙江省博物馆），从 `opentime2` 提取当天时段填入 `open_time`。
- 同名点很多（例如"富阳灵隐寺"），用 `citylimit=true` 并核对 `address`、`business_area`。
- `open_time` 有时是过期的活动期说明，和 `opentime2` 对不上时以 `opentime2` 为准，并在 `desc` 写"以景区当日公告为准"。
- `cost` 常为空字符串，表示无数据，不代表免费。
- `maps_schema_personal_map` 的 `lon`/`lat` 必须是数字，`poiId` 必填；每次调用生成新链接，旧链接作废。
- 行程卡的 `amapuri://` 不是 http(s) 链接：多数阅读器和聊天客户端会拦截点击，PC 上也打不开。**单独一行纯文本，前后各空一行**，让用户整行复制后到手机系统浏览器地址栏粘贴打开。不要写成 `[文字](amapuri://...)`，也不要放进代码块（有的客户端复制代码块会把 ``` 和语言标记一起带出来）。
- 行程卡**没有可用的 https 形式**，不要尝试改写（2026-12-08 真机实测均无法打开）：
  - `https://m.amap.com/applink/workInAmap/createWithToken?...`（高德通用链接域名 + 原路径）
  - `https://m.amap.com/applink/?schema=iosamap%3A%2F%2FworkInAmap...` 和 `androidamap://` 版本
  - `uri.amap.com` 也没有行程卡接口，它只支持标注、路线、搜索。
- 行程卡入参用 `render_itinerary.py --personal-map-payload` 生成，自动把出发地放在 Day1 第一站、返程终点放在最后一天最后一站。出发地和终点同样要有 `poiId`，只有城市或镇名时用 `maps_text_search` 查镇政府、车站等具体 POI。
- 单点在高德打开用官方 URI：`https://uri.amap.com/marker?position=<lon>,<lat>&name=<URL 编码名称>&coordinate=gaode&callnative=1`（渲染脚本自动加在每个站名上）。
