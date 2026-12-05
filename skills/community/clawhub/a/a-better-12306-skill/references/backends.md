# 三个上游 12306 skill 的用法与差异

以下命令路径按 `rail.py setup` 的默认安装目录书写；换目录时替换前缀。

```bash
B=~/.local/share/12306-skill/backends
```

## 能力对照

| 能力 | rail.py（本 skill） | workbuddyskills | kirorab | Joooook |
|---|---|---|---|---|
| 直达余票 | ✅ 全席别 | ✅ 文本缺动卧列，JSON 有 `dynamic_sleeper` | ✅ 动卧/硬座同表 | ✅ F/S 过滤 |
| 复兴号/智能动车组 | ✅ 同次请求解析 | ❌ 未暴露 `dw_flag` | ❌ 未解析 `dw_flag` | ✅ `train_filter_flags=F/S` |
| 同城多站 | ✅ 城市码自动展开并显示实际站 | ✅ 城市码自动展开 | ⚠️ 城市名解析到主站，其余站需精确站名 | ✅ 城市站列表 |
| 经停站 | ✅ 只要车次号 | ✅ 需 from/to | ❌ | ✅ 只要车次号 |
| 中转换乘 | 委托 workbuddyskills | ✅ | ❌ | ✅ 查询（不含下单） |
| 登录/二维码 | 委托 | ✅ | ❌ | ❌ |
| 下单/中转下单 | 委托 | ✅ | ❌ | ❌ |
| 候补提交/取消/支付 | 委托 | ✅ | ❌ | ❌ |
| 订单/乘车人 | 委托 | ✅ | ❌ | ❌ |
| 支付参数 | 委托 | ✅ | ❌ | ❌ |
| 票价 | ✅（`--prices`/JSON） | ✅ | ❌ | ✅ JSON 含价格 |
| 输出 | text/Markdown/JSON | text/JSON | HTML/Markdown/JSON | text/csv/JSON |
| 依赖 | Python + requests | Python + requests | Node 18+ | Python + requests |

## workbuddyskills 12306-train-assistant

```bash
C=$B/workbuddyskills/skills/12306-train-assistant
python3 $C/client.py status
python3 $C/client.py left-ticket --date 2026-12-01 --from 北京南 --to 上海虹桥
python3 $C/client.py left-ticket --date 2026-12-01 --from 北京 --to 上海 --json
python3 $C/client.py route --train-code G1 --date 2026-12-01 --from 北京南 --to 上海虹桥
python3 $C/client.py transfer-ticket --date 2026-12-01 --from 深圳 --to 拉萨 --limit 10
python3 $C/client.py book --date 2026-12-01 --from 北京南 --to 上海虹桥 \
  --train-code G1 --seat second_class --passengers 张三 --dry-run
python3 $C/client.py order-pay --pay-channel alipay
python3 $C/client.py candidate-orders
```

要点：

- `left-ticket` 支持 `--endpoint queryG|queryZ`；`queryG` 失败可试 `queryZ`。
- 文本表头没有「动卧」列，但 JSON 的每行有 `dynamic_sleeper`（F 型动卧）。
- 登录态、Cookie 存在 `client.py` 同目录的 `cache/`，与 `rail.py` 互不影响。
- 中转/下单/候补依赖登录；`--dry-run` 只校验不提交。
- `route` 需要 `--from/--to` 用于解析 `train_no`；不知区间时用 `rail.py route` 更省参数。

## kirorab/12306-skill

```bash
K=$B/kirorab-12306-skill
node $K/scripts/stations.mjs 北京
node $K/scripts/query.mjs 北京南 上海虹桥 -d 2026-12-01 -f md
node $K/scripts/query.mjs 上海 杭州 -t G --depart 06:00-12:00 \
  --max-duration 1h --seat ze
node $K/scripts/query.mjs 北京 广州 --seat dw,yz --json
```

要点：

- 默认 HTML 写文件并打印路径；聊天场景用 `-f md` 或 `--json`。
- 席别代码：`swz,zy,ze,rw,dw,yw,yz,wz`。
- 城市名会解析到该城市「主站」（如 北京→BJP、上海→SHH），查同城其他站时写精确站名（北京南、上海虹桥）。
- 车站缓存 `data/stations.json`，7 天有效。
- `rw` 列显示软卧/动卧（有软卧取软卧，否则取动卧），不区分一等卧/二等卧。

## Joooook/12306-skill

```bash
J=$B/joooook-12306-skill
python3 $J/scripts/12306_apis.py list-tools
python3 $J/scripts/12306_apis.py get-stations-code-in-city --city "北京"
python3 $J/scripts/12306_apis.py get-tickets --date "2026-12-01" \
  --from_station "北京" --to_station "上海" --train_filter_flags "F" --format json
python3 $J/scripts/12306_apis.py get-interline-tickets --date "2026-12-01" \
  --from_station "成都" --to_station "广州" --limited_num 5
python3 $J/scripts/12306_apis.py get-train-route-stations \
  --train_code "G1" --depart_date "2026-12-01"
```

要点：

- `train_filter_flags` 支持 `G/D/Z/T/K/O/F/S`：`F`=复兴号，`S`=智能动车组。
- `format=csv|json|text`；票价在 JSON 的 `prices`。
- **已知问题（2026-11-30 实测）**：CLI 每次运行都会 `init()`，其中 `get_lc_query_path()` 访问 `https://kyfw.12306.cn/otn/lcQuery/init`；该地址现在 302 到登录页，导致所有命令在初始化阶段报
  `Error: get station name js file failed.`
  在其修复前，优先用 `rail.py` 的等价能力；若你本地已跳过这一步，则它的 F/S 过滤和经停查询仍可用。

## 选择建议（非排他）

- 只查票/看席别/看车型：`rail.py search` 一次搞定。
- 要价格 + 登录 + 下单/候补：workbuddyskills 后端。
- 想要 HTML 报告或 Markdown 表格：kirorab。
- 需要交叉验证 F/S 标记：Joooook（在其 init 问题修复后）。
- 任何后端返回异常时，都可以换另一个后端、浏览器或官方 App；不要用旧结果冒充当前余票。
