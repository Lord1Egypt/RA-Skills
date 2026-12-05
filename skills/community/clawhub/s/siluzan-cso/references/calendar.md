# calendar — 营销日历

> 对应网页 `/marketingCalendar`。只读 `GET /cso/v1/video/GetGlobalKeyDateEntries`，返回当前登录企业的营销节点。
>
> `--json-out` 纪律见 `references/core/agent-conventions.md`。

用户问节日、展会、大促、营销节点时先跑本命令。名称、日期、地区以本次结果为准，不要用常识补一条结果里没有的活动。

---

## 命令

```bash
# 默认：全球，从今天起到第 90 天。不含今天之前的节点
siluzan-cso calendar

# 要含本月已过的节点时，把开始日设到月初
siluzan-cso calendar --start 2026-12-01 --end 2026-12-31

# 全球不传 area。指定地区时，该地区和「全球」节点都会返回
siluzan-cso calendar --area 欧洲 --start 2025-11-22 --end 2027-02-09

# 只匹配节点名称和行业摘要，不搜 keywords 数组
siluzan-cso calendar --keyword 圣诞

# 只查某月。不另传日期时，不再套默认 90 天
siluzan-cso calendar --year-month 2026-12

siluzan-cso calendar --json-out ./snap-cso
```

| 参数 | 说明 |
| --- | --- |
| `--area` | `全球`、`亚洲`、`北美`、`欧洲`、`大洋洲`、`拉美`、`非洲`。`全球` 与不传相同，请求不带 `area`。指定地区时，地区命中或带「全球」的节点都会留下 |
| `--start` / `--end` | `YYYY-MM-DD`，必须成对。命中规则是节点区间与这两天有重叠：结束日不早于 `--start`，开始日不晚于 `--end`。都不传且没有 `--year-month` 时，默认今天起 90 天 |
| `--keyword` | 匹配名称加行业摘要（`Name` + `IndustryImpact`）。匹配不到 `keywords`、营销建议 |
| `--year-month` | `YYYY-MM`。与 `--start` / `--end` 同时传时，两个条件一起生效 |
| `--json-out` | 完整节点落盘。stdout 只有一行摘要 |

`--start` 与 `--end` 只给一个、开始晚于结束、或地区不在上表，命令直接失败，不会发请求。

---

## 字段

表格列：日期、名称、类型、地区、关键词。名称前可能带 emoji。地区列优先用 `region`，没有再用 `area`。关键词列只是摘要，完整内容在落盘文件。

`--json-out` 的结构是 `query`、`total`、`entries[]`。`query` 里空字符串表示这次没把该条件发给接口。

| 字段 | 说明 |
| --- | --- |
| `id` | 节点 ID |
| `name` | 名称。写入 `planning generate --key-events` 时用这个原文 |
| `type` | 类型，如节日、展会 |
| `date` / `end` | 开始日、结束日，`YYYY-MM-DD`。单日时 `end` 为空 |
| `region` / `area` | 活动地点、目标地区 |
| `description` | 节点说明 |
| `marketingTips` | 营销建议。写选题或排期时优先读这个 |
| `industryImpact` | 相关行业 |
| `targetMarkets` | 目标市场 |
| `keywords` | 关键词。`--keyword` 不搜这一列 |
| `recommendEarliestAdvanceDays` | 建议最早提前天数。`null` 时网页按 28 天 |
| `recommendLatestAdvanceDays` | 建议最晚提前天数。`null` 时网页按 14 天 |
| `isDefault` | 是否平台预置节点 |

内容规划只有在用户要按营销节点排期时才引用这里的 `name`，不要把查到的节点全部塞进 `--key-events`。见 `references/planning.md`。
