---
name: api-sunset-deprecation-track
display_name: "API 废弃日落窗口（Sunset/Deprecation）、下游调用方迁移进度与强制下线爆炸半径审计器"
version: "1.0.0"
description: "Audit API retirement notices, consumer traffic and shutdown readiness offline."
description_zh: "离线核验废弃通知、日落窗口和调用方流量，生成逐接口下线决策与联络顺序。"
---
# API 日落与迁移审计

适用于 REST、GraphQL、gRPC 版本退役前复核。仅为辅助工具，不构成最终审计结论或下线授权。
不连接服务、不发通知、不执行下线，不检查模式差异或错误响应设计。

## 使用示例

在本目录运行 Python 3.10+。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input 路径` 必选其一。重复指定 `--input`（包括相同路径）在读取前报错。
`--format json|md` 默认 json。以下退出码适用于两种格式。

|情况|默认|启用 `--strict-exit`|输出|
|---|---:|---:|---|
|无告警或仅有 WARNING|0|0|标准输出为报告|
|存在 CRITICAL|0|2|标准输出为报告|
|同一接口同一调用方的有效分片之间 tier 冲突|1|2|仅标准错误，停止汇总|
|参数、文件、JSON、字段类型、范围或其他输入错误|1|1|仅标准错误|

演示严格模式返回 2。下例返回 0，通知恰好 90 天，剩余 0 天，估算迁移率 100.00%，GO。

```json
{
  "as_of": "2026-04-01T00:00:00Z",
  "policy": {"external_notice": 90, "external_freeze": 30},
  "endpoints": [{
    "id": "catalog-v1", "protocol": "GraphQL", "scope": "external",
    "Deprecation": "@1767225600",
    "Sunset": "Wed, 01 Apr 2026 00:00:00 GMT",
    "Link": "</catalog-v2>; rel=\"successor-version\"",
    "traffic": [
      {"id":"part-a","consumer_app":"reader","tier":1,"calls_7d":0,"calls_30d":0}
    ]
  }]
}
```

## 输入约定

UTF-8 JSON 对象，可带 BOM。拒绝重复键、额外字段，以及字符串中的 C0、DEL、C1
（U+0000–001F、U+007F–009F）、行与段分隔符（U+2028、U+2029）和孤立代理码，转义后也会检查。
除 policy 及三个头值可省略外，字段必填。所有 ID 和 consumer_app 区分大小写，
须匹配 `[A-Za-z0-9][A-Za-z0-9_.-]{0,79}`。请仅输入脱敏标识。

- as_of 为有效 UTC 秒级时间 `YYYY-MM-DDTHH:MM:SSZ`（年 0001–9999，秒 00–59），
  endpoints 为非空废弃接口数组。
- policy 可逐项覆盖。全部门限和决策规则均为 **拟议 / PENDING_POLICY_PARAM**。
  external_notice、internal_notice 默认 90、30 天，external_freeze、internal_freeze 默认 30、14 天。
  可将 external_notice 改为 180。各范围须满足 0 < 冻结期 ≤ 通知期。
- 接口 id 全局唯一，protocol 取 REST、GraphQL、gRPC，scope 取 internal、external。
  按统一网关导出的单值核验。头值须为字符串，类型错误或包含禁用字符为输入错误。
  缺失、空串或头格式不合规产生 CRITICAL。
  - Deprecation 采用 RFC 9745 结构化日期，@ 后接可带负号的 1 至 15 位 Unix 秒。
  - Sunset 按 RFC 8594 发送端 IMF-fixdate 格式，见上例。年份限 1900–9999，
    校验实际日历和星期。英文星期、月份缩写和 GMT 区分大小写，空格固定，日、时、分、秒各两位。
    仅在内置 NIST 正闰秒表所列日期允许 `23:59:60 GMT`（共 27 次，首末为 1972-06-30、2016-12-31）。
    先按原日期校验星期，再按次日 00:00:00 的 Unix 秒计算，保留原头值。新增闰秒需更新离线表。
    两个时间头均有效时，日落早于废弃为输入错误。允许提前声明未来废弃时间。
  - Link 只接收单个 `<目标>; rel="successor-version"`，分号两侧可有空格，rel 键忽略大小写。
    目标为根相对路径或小写 https 方案加域名和路径，域名各段限 1 至 63 位字母数字及内部连字符。
    每个路径段限 ASCII 字母数字和 `_~.-`，首位不可为点。约定末段为目标 ID，不能等于当前 id。
    请先拆分多链接并去掉其他参数。不验证资源可达性、替代兼容性或域名归属。
- traffic 为该接口截至 as_of 的完整调用方清单，含零调用记录。
  每行 id 是接口内唯一的互斥流量分片，consumer_app 是调用方，tier 为 1/2/3（1 最高）。
  同接口同调用方的 tier 必须一致，`reader` 和 `Reader` 分别汇总。重复分片 ID 或 tier 越界为输入错误。
  calls_7d、calls_30d 是过去 7、30 天调用量，
  窗口为左开右闭，须 0 ≤ calls_7d ≤ calls_30d。按接口和调用方分别求和，两个窗口不能相加。
- 数量、等级、策略天数为整数值，可用 JSON 数或十进制字符串，整数部分 1 至 40 位，
  可附加小数点和 1 至 40 个零。字符串允许前导零。负零按零处理，仍须满足字段范围。
  两种写法均拒绝布尔、科学计数法、非有限数、数值内的空白或正号。

## 规则与边界

|条件|结果|
|---|---|
|头格式错误或缺失（含 1900 年前的日落、非法闰秒）|DEPRECATION_INVALID / SUNSET_INVALID / LINK_INVALID，CRITICAL|
|0 ≤ 日落减废弃 < 最短通知期|NOTICE_SHORT，CRITICAL；等于或大于最短通知期通过|
|traffic 为空|NO_EVIDENCE，CRITICAL，迁移率未知|
|日落减审计时点 > 0|WAIT，WARNING，到期前禁止下线|
|30 天调用 > 0 且 Tier-1 剩余时间 ≤ 冻结期（含逾期）|TIER1_FREEZE，CRITICAL|
|其余活跃调用方剩余时间 ≤ 0|DUE_ACTIVE，CRITICAL|
|其他活跃调用方（含日落未知）|ACTIVE，WARNING|
|无任何告警|GO，否则 NO-GO，包括仅 WARNING|

迁移率 = 30 天零调用的调用方数 / 去重调用方数 × 100。零流量不能证明迁移已完成。
结果依赖清单及窗口覆盖完整性，不能识别遗漏或重叠分片。通知期以声明时间差估算，不验证实际送达。
按 Unix 秒比较，1 天为 86400 秒，不累计历史闰秒。展示天数和比例按 Decimal ROUND_HALF_UP 舍入。
任一时间头无效时通知天数未知，不判断 NOTICE_SHORT。日落无效时剩余时间也未知，
跳过 WAIT、TIER1_FREEZE 和 DUE_ACTIVE，活跃调用方仍列为 ACTIVE。

## JSON 输出

- 顶层 as_of、policy_tag、policy（四项生效天数）、disclaimer、endpoints、outreach。
  所有数值为十进制字符串，整数无小数，未知时间、比例或目标为 null。
- endpoints 按输入顺序，每项含 id、protocol、scope、headers（Deprecation、Sunset、Link 原值，缺失为空串）、
  successor（目标地址）、notice_days、days_remaining（两个天数字段保留六位，逾期剩余天数为负）、
  calls_7d、calls_30d、migrated（估算已迁移数）、active（受影响数）、migration_pct（两位）、
  consumers、alerts、decision。
- consumers 按 consumer_app 升序，每项为 consumer_app、tier、calls_7d、calls_30d。
  alerts 每项为 level、code、consumer_app（接口级为 null）、message。
- outreach 仅列活跃组合，含 consumers 每项的全部字段及 endpoint、remaining_seconds、level、code。
  先 CRITICAL，再按等级数字升序、剩余秒升序（未知优先）、7 天和 30 天调用量依次降序、
  接口及调用方 ID 升序排列。

## 资源索引

- `engine.py` 离线 CLI、演示数据和报告渲染。
- `test_engine.py` 边界、输入校验与命令行回归测试。
