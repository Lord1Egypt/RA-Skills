---
name: Mcporter Railway Query
description: 通过 mcporter CLI 查询中国铁路票务信息。适用于用户想要查询车票、查看列车时刻表、查询座位可用性或规划中国城市之间的铁路旅行。支持按日期、时间范围、车次类型进行筛选，并对结果进行排序。车次字头遵循 2026 版《列车车次编排规定》，涵盖 X/G/T/K/D/C/S/Z/N/V/Y 各类旅客列车。
version: 2.0.1
license: MIT
---

# mcporter Railway Ticket Query

使用 mcporter 命令行工具查询 12306 中国铁路车票信息。

## Prerequisites

1. 安装 mcporter CLI
2. 配置 12306 MCP 服务器
3. 确认 mcporter.json 配置路径（默认 ~/.mcporter/mcporter.json）

## Quick Start

### 1. 使用快捷脚本查询

```bash
# 查询下午班次 (12:00-18:00，不按车次类型筛选，返回全部车次)
./scripts/query-afternoon.sh 2026-02-18 SHH KYH

# 查询全天班次（不按车次类型筛选，返回全部车次）
./scripts/query-tickets.sh 2026-02-18 AOH HZH

# 查询车站代码
./scripts/get-station-code.sh "上海虹桥"

# 【按具体车站精确查询】县级站/多站城市必用这个（见下方"两套服务端"说明）
./scripts/query-station-exact.sh 江阴 上海 2026-12-11
```

### 2. 直接 mcporter 命令

```bash
# 基础查询
mcporter call 12306.get-tickets \
  date="2026-02-18" \
  fromStation="AOH" \
  toStation="HZH" \
  trainFilterFlags="GD" \
  --config ~/.mcporter/mcporter.json

# 下午班次
mcporter call 12306.get-tickets \
  date="2026-02-18" \
  fromStation="AOH" \
  toStation="HZH" \
  trainFilterFlags="GD" \
  earliestStartTime=12 \
  latestStartTime=18 \
  sortFlag="startTime" \
  --config ~/.mcporter/mcporter.json
```

## 车次编号规则（2026 版）

自 2026 年起执行新版《列车车次编排规定》（2014 版以来首次全面改革）。车次字头按速度等级划分：

| 类别 | 字头 | 最高时速 | 典型号段 |
|------|------|----------|----------|
| 高速动车 | X / G / T / K | 350+ / 350 / 300 / 200–250 km/h | X1–X9998、G1–G9998 等 |
| 动集 | D | ≤200 km/h | D1–D9998 |
| 城际 | C | ≤200 km/h | C1–C2998 |
| 市郊（域） | S | ≤160 km/h | S1–S2998 |
| 普速 | Z / N / V | 160 / 140 / 120 km/h | Z1–Z1998 等 |
| 旅游 | Y | — | Y1–Y998、Y1001–Y9998 |

- 新增 **X 字头**（读"新"）：350 km/h 以上复兴号；**T/K 由普速字头改为动车字头**；原普速 T→N、K 及无字头→V。
- 单双数看方向：上行（开往北京/支线到干线）为双数，下行为单数。
- 完整字头含义、号段、新旧车次对照及实施进度见 [train-numbering.md](references/train-numbering.md)。

> ⚠️ 接口的 `trainFilterFlags` 沿用旧版语义，与新车次字头不完全对应。查某类车次时优先留空（不筛选）取全部，再按车次首字母分类，详见参考文档第六节。

## 两套 MCP 服务端：按城市 vs 按车站（重要）

配置中有两个服务端，查询结果粒度不同，务必按场景选择：

| 服务端 | 工具 | 粒度 | 适用场景 |
|--------|------|------|----------|
| `12306`（12306-mcp） | `get-tickets` | **按城市聚合** | 城市间泛查；返回同城所有车站车次，速度快 |
| `china-rail`（China Rail MCP） | `search_trains` | **精确按车站** | 指定具体车站/县级站（如江阴、张家港）；`scope=station` 只返回真正经停该站的车次 |

- **县级站/多站城市的本站时刻必须用 `china-rail`**。例如 `12306` 查"江阴→上海"实际返回无锡车次（江阴在 12306 归属无锡市），会误事。
- 精确查询示例：`mcporter call china-rail.search_trains from="江阴" to="上海" date="2026-12-11" scope="station"`。
- 用户只说城市名时，用 `china-rail` 的 `scope="city"`（默认 station，城市需显式指定），不要硬限定到某个车站。
- 交叉验证：`get_train_details trainNumber=... date=...` 可查车次完整经停站，核对某站实际到发时刻。
- China Rail MCP 部署在 `~/github/china-rail-mcp`（配置见 `~/.mcporter/mcporter.json` 的 `china-rail` 项）。

## Workflow

### Step 1: 获取车站代码

不知道车站代码时：

```bash
mcporter call 12306.get-station-code-of-citys \
  citys="上海|杭州" \
  --config ~/.mcporter/mcporter.json
```

或查看参考表 [station-codes.md](references/station-codes.md)

### Step 2: 查询车票

```bash
mcporter call 12306.get-tickets \
  date="YYYY-MM-DD" \
  fromStation="出发站代码" \
  toStation="到达站代码" \
  [可选过滤参数] \
  --config ~/.mcporter/mcporter.json
```

### Step 3: 解析结果

- 有票: "**有票**" 或显示剩余票数 "剩余X张票"
- 无票: "无票"
- *票: 特殊标记票

## Parameters Reference

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| date | string | 必填 | 日期格式 YYYY-MM-DD |
| fromStation | string | 必填 | 出发站代码 (如 SHH) |
| toStation | string | 必填 | 到达站代码 (如 KYH) |
| trainFilterFlags | string | "" | 车次筛选标志，正则 `^[GDZTKOFS]*$`、最多 8 位。G=高铁/城际, D=动车, Z=直达特快, T=特快, K=快速, O=其他, F=复兴号, S=智能动车组；**空值=不筛选，返回全部车次**。注意：这些标志沿用 2014 版语义，与 2026 版新车次字头不完全对应（见 [train-numbering.md](references/train-numbering.md) 第六节） |
| earliestStartTime | number | 0 | 最早出发时间 (0-24) |
| latestStartTime | number | 24 | 最晚出发时间 (0-24) |
| sortFlag | string | "" | startTime/arriveTime/duration |
| sortReverse | boolean | false | 是否倒序 |
| limitedNum | number | 0 | 限制结果数量 |
| format | string | text | text/json/csv |

## Common Station Codes

| 城市 | 代码 | 城市 | 代码 |
|------|------|------|------|
| 上海 | SHH | 上海虹桥 | AOH |
| 杭州 | HZH | 无锡 | WXH |
| 江阴 | KYH | 南京南 | NKH |

完整列表见 [station-codes.md](references/station-codes.md)

## Troubleshooting

### mcporter not found
```bash
npm install -g mcporter
```

### 12306 MCP 未配置
创建 ~/.mcporter/mcporter.json 配置文件。

### 查询无结果
- 确认车站代码正确
- 确认日期格式为 YYYY-MM-DD

### 查询江阴（KYH）等县级市车站时必须用 china-rail
`12306.get-tickets` 按城市维度返回车次。江阴（KYH）在 12306 归属"无锡"市，
因此 `fromStation="KYH"` 与 `fromStation="WXH"` 返回**完全相同**的车次（都是无锡站的车），
拿不到江阴本站时刻，且 `get-train-route-stations` 查这些车次也不含江阴。
- 这是 12306-mcp 服务端按城市聚合的限制，不是脚本 bug。
- **解决**：改用 `china-rail.search_trains ... scope="station"`（或脚本 `query-station-exact.sh`），
  它会排除同城其他站，只返回真正经停指定站的车次。实测"江阴→上海"用此方式返回 3 趟真实车次。
- 检查 mcporter.json 路径

## Examples

更多查询示例见 [query-examples.md](references/query-examples.md)