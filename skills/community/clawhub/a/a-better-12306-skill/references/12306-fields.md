# 12306 余票接口字段与实现备注

实测日期：2026-11-30；接口字段可能随 12306 前端改版变化。判断依据优先看官方前端脚本
`/otn/resources/merged/queryLeftTicket_end_js.js` 里的 `queryLeftNewDTO.* = da[i]` 赋值。

## 直达余票

请求：

```
GET https://kyfw.12306.cn/otn/leftTicket/{queryG|queryZ|queryA|queryO}
    ?leftTicketDTO.train_date=YYYY-MM-DD
    &leftTicketDTO.from_station=<telecode>
    &leftTicketDTO.to_station=<telecode>
    &purpose_codes=ADULT
```

- 先访问 `/otn/leftTicket/init` 拿 Cookie，再查余票。
- 返回 `data.result` 是 `|` 分隔的行，`data.map` 是电报码→站名。
- 不需要登录。频率过高会 302 到 `error.html` 或返回 HTML；`rail.py` 会轮换四个 endpoint 并提示降频。
- 城市码（如 `BJP`=北京、`SHH`=上海）会被 12306 展开为同城所有站；实测 `BJP→SHH` 结果含北京南/北京/北京丰台。

### 行字段（0 起）

| 索引 | 名称 | 说明 |
|---|---|---|
| 0 | secret_str | 下单/候补用 |
| 1 | button_text_info | 预订/候补按钮文案 |
| 2 | train_no | 内部车次号 |
| 3 | station_train_code | 显示车次（G1、D17、V599…） |
| 4/5 | start/end telecode | 始发/终到站 |
| 6/7 | from/to telecode | 查询区间上下车站 |
| 8/9 | start/arrive time | 发/到时刻 |
| 10 | lishi | 历时 HH:MM |
| 11 | canWebBuy | `Y` 可网订 |
| 12 | yp_info | 旧票价串 |
| 13 | start_train_date | 发车日期 |
| 20 | gg_num | 优选一等座（D） |
| 21 | gr_num | 高级软卧(6)/高级动卧(A) |
| 22 | qt_num | 其他 |
| 23 | rw_num | 软卧(4)/一等卧(I) |
| 24 | rz_num | 软座(2) |
| 25 | tz_num | 特等座(P) |
| 26 | wz_num | 无座(W) |
| 27 | yb_num | 前端未展示 |
| 28 | yw_num | 硬卧(3)/二等卧(J) |
| 29 | yz_num | 硬座(1) |
| 30 | ze_num | 二等座(O)/二等包座(S) |
| 31 | zy_num | 一等座(M) |
| 32 | swz_num | 商务座(9) |
| 33 | srrb_num | 动卧(F) |
| 34 | yp_ex | 该车次席别代码串，如 `9MOO`、`JOIO` |
| 35 | seat_types | 席别代码串（另一份） |
| 37 | houbu_train_flag | `1` 支持候补 |
| 39 | yp_info_new | 新票价串（见下） |
| 46 | dw_flag | 车型/车厢标记 |
| 48 | stopcheckTime | 经停校验 |
| 56 | sale_time | 起售时间 |

### dw_flag 解码

`dw_flag.split('#')`：

| 段 | 条件 | 含义 |
|---|---|---|
| [0] | `5` | 智能动车组 |
| [1] | `1` | 复兴号 |
| [2] | 以 `Q` 开头 | 静音车厢 |
| [2] | 以 `R` 开头 | 温馨动卧 |
| [5] | `D` | 动感号 |
| [6] | 非空且 != `z` | 支持选铺（值表示适用席别） |
| [7] | 非空且 != `z` | 老年优惠（值表示适用席别） |

示例：`5#1#Q0304#0#z#0#z#9MOW#102` → 智能动车组 + 复兴号 + 静音车厢 + 老年优惠(9/M/O/W)。

### 票价串 yp_info_new

重复的「席别代码 + 9 位数字」：前 5 位是票价×10，后 4 位是标记（以 3 开头常表示无座价）。
例：`9199500020M092900021O055300021O055303088`
= 商务座 ¥1995.0（20 张）、一等座 ¥929.0、二等座 ¥553.0、二等座段的无座价 ¥553.0。

## 车站数据

```
https://kyfw.12306.cn/otn/resources/js/framework/station_name.js
```

`station_names='@bjb|北京北|VAP|beijingbei|bjb|0|0357|北京|||@...'`

字段：`[1]` 站名、`[2]` 电报码、`[3]` 全拼、`[4]` 简拼、`[7]` 城市。
`rail.py` 缓存 7 天到 `~/.cache/12306-rail/stations.json`。

## 经停站

```
GET https://search.12306.cn/search/v1/train/search?keyword=G1&date=YYYYMMDD
GET https://kyfw.12306.cn/otn/queryTrainInfo/query
    ?leftTicketDTO.train_no=<train_no>&leftTicketDTO.train_date=YYYY-MM-DD&rand_code=
```

- 先按车次号搜到 `train_no`，再查经停；不需要 from/to。
- 每行字段：`station_name/station_no/arrive_time/start_time/arrive_day_diff/is_start` 等；没有单独的停留字段，停留用 `start_time - arrive_time` 计算。

## 中转

workbuddyskills 使用：

```
GET https://kyfw.12306.cn/lcquery/{queryG|queryZ}
    ?train_date=...&from_station_telecode=...&to_station_telecode=...
    &middle_station=...&result_index=0&can_query=Y&isShowWZ=N
    &purpose_codes=00&channel=E
```

先访问 `/otn/lcQuery/init` 预热。注意该 init 页面现在 302 到登录页，但 `/lcquery/*` 查询本身在未登录时仍可用（实测 2026-11-30）；不要因为 init 跳到登录页就判定中转不可用。

## 风控与稳定性

- 短时间连续查询会返回 `error.html` 或 HTML 而非 JSON；降低频率、换 endpoint、隔 30–60 秒再试。
- 不要用同一个会话高频轮询；查询类操作间隔 ≥1 秒更稳。
- 登录类操作（下单/候补）依赖 Cookie 与登录态，和查询会话分开管理更安全。
