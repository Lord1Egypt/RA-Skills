---
name: feature-flag-debt-overlap
display_name: "特性开关（Feature Flag）僵尸清理、灰度规则冲突重叠与技术债合规审计器"
version: "1.0.0"
description: "Audit offline flag registries for stale releases, rule conflicts, dependency cycles and unsafe fallbacks."
description_zh: "离线检查开关技术债、灰度冲突、前置环路与高风险回退配置。"
---
# 特性开关审计

用于发布前规则复核、清理工单盘点和应急开关巡检。本工具仅作辅助筛查，非最终审计结论。
仅处理脱敏注册表快照，不连接平台或更改开关。

## 使用示例

从仓库根目录执行。输入源二选一，`--format` 可选 json 或 md（默认 md），
`--strict-exit` 可选。参数、文件或数据无效返回 1，错误写入标准错误。
成功生成报告返回 0，严格模式下存在 CRITICAL 返回 2。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input flags.json --format json --strict-exit
```

将下例保存为 UTF-8 的 flags.json。预期 1 个开关，0 个告警，退出 0。

```json
{
  "as_of": "2025-01-31",
  "policy": {"full_days": 30, "zero_days": 90},
  "flags": [{
    "id": "layout", "kind": "release", "rollout_pct": 100,
    "rollout_since": "2025-01-01", "evaluations_30d": 12,
    "owner": "team_a", "ticket": "cleanup", "expires_on": "2025-02-01",
    "prerequisites": [], "isolated": true, "fallback": "base",
    "variants": [{"id": "base", "pct": "40.1"}, {"id": "new", "pct": "59.9"}],
    "rules": [
      {"id": "pilot_a", "env": "live", "segment": "pilot", "start_pct": 0, "end_pct": 20, "value": "new"}
    ]
  }]
}
```

## 输入约定

拒绝重复键和未列字段。日期使用 YYYY-MM-DD。标识符区分大小写，匹配
`[A-Za-z][A-Za-z0-9_-]{0,63}`。数值可为普通十进制 JSON 数字或字符串，
整数部分最多 18 位，最多 6 位小数，不接受指数、布尔或非有限值。负零归零。
百分数范围为 0 到 100，天数和调用数均为非负整数。

- 根对象必填审计日 as_of 和非空数组 flags。可选对象 policy 的两个字段均可省略，见下表。
- 每项必填全局唯一标识 id、类型 kind（release 临时、permanent 长期、operational 运维、payment 支付）、
  当前基准比例 rollout_pct、该比例连续生效首日 rollout_since（不晚于审计日）、近 30 天调用数 evaluations_30d。
- 可选责任组 owner、清理工单 ticket、回退默认值 fallback 均为标识符，expires_on 为清理到期日。
  这四项缺省、null 或空白字符串视为未提供。可选 isolated 为布尔值，默认 false。
- 可选 prerequisites 是不重复的已登记开关 id 数组，默认空。允许前向引用，自引用按环处理。
- 可选 variants 为至少两项的数组，每项必填开关内唯一标识 id 和权重 pct。未给出则不核验权重。
- 可选 rules 默认空数组，按输入顺序首条命中。每项必填开关内唯一标识 id、环境标识 env、
  人群标识 segment（或全体 `*`）、百分桶 start_pct 和 end_pct（左闭右开，起点严格小于终点）、
  覆盖值标识 value（有 variants 时必须引用其 id）。

## 判定边界

所有策略阈值均为 **拟议 / PENDING_POLICY_PARAM**。按自然日相减，独立核验基准比例、变体权重和定向覆盖。

|条件|级别与代码|
|---|---|
|release 恰为 100% 且持续天数 > full_days（默认 30），或恰为 0% 且 > zero_days（默认 90）。等于或低于期限不报|WARNING STALE_RELEASE|
|固定 30 天调用为 0，正数不报|WARNING NO_EVALUATIONS|
|缺责任组，或 release 缺工单、到期日|WARNING MISSING_OWNER、MISSING_TICKET、MISSING_EXPIRY|
|已填到期日早于审计日，当天不报|WARNING EXPIRED|
|同环境前序规则并集全部或部分覆盖，端点相接不算重叠|WARNING SHADOWED、PARTIAL_OVERLAP|
|跨环境同一人群和百分桶实际命中不同值，每对规则给出首个冲突区间样例|CRITICAL ENV_CONFLICT|
|前置依赖成环，每个环内成员报告一次|CRITICAL PREREQUISITE_CYCLE|
|变体合计小于或大于 100%，合计相等不报|CRITICAL VARIANT_SUM|
|operational 或 payment 未给回退值、未声明隔离为 true|CRITICAL MISSING_FALLBACK、NO_ISOLATION|
|提供变体且已填回退值不属于变体|CRITICAL INVALID_FALLBACK|

## 输出与限制

JSON 对象含 title、as_of、disclaimer 字符串，policy 对象含 status（策略标签）、
full_days、zero_days、evaluation_days（固定 30）。total_flags 为登记数，debt_flags 为至少有一条告警的
去重开关数，二者给出精确分母和分子。debt_ratio_pct 为分子乘 100 除以分母，
Decimal ROUND_HALF_UP 保留最多六位小数。输出数值均为无指数十进制字符串。
alerts 数组每项含 flag_id、level、code、message 四个字符串。Markdown 展示同一快照的策略、占比和风险明细。

比例代表输入清单，需提供完整代码库清单才能反映整体。假设命名人群互斥、各环境分桶一致，
星号还覆盖其余人群。未命中的环境不参与比较。主动设置的环境差异需人工复核。
不验证遥测完整性、工单真实性、实际隔离效果或回退行为。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 和内置演示。
- `test_engine.py` 提供边界、文档示例与独立进程测试。
