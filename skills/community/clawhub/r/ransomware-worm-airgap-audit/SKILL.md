---
name: ransomware-worm-airgap-audit
display_name: "防勒索不可变备份（WORM Object-Lock）、气隙隔离与洁净室全量恢复时长预算审计器"
version: "1.0.0"
description: "Audit declared WORM controls, air-gap freshness and cumulative clean-room restore deadlines."
description_zh: "适用于防勒索备份方案评审、隔离边界核对与分层全量恢复 RTO 预算复核。"
---
# 使用示例

在技能目录以 Python 3.10+ 运行。将以下模拟输入保存为 `case.json`。

```json
{
  "lock_mode": "COMPLIANCE", "retention_days": 45,
  "identity_isolated": true, "account_isolated": true, "independent_mfa": true,
  "copy_age_days": 7, "drill_age_days": 90,
  "policy": {"dwell_days": 45, "max_copy_days": 7, "max_drill_days": 90},
  "effective_restore_gbps": 10,
  "tiers": [
    {"id": "P0", "tb": 9, "scan_hours": "0.5", "boot_hours": "0.5", "rto_hours": 3},
    {"id": "P1", "tb": 18, "scan_hours": 1, "boot_hours": 0, "rto_hours": 8}
  ]
}
```

```bash
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例输入应为 OK，得分 100，全量 27 TB，纯传输 21600 秒即 6 小时，累计完成分别为 3 和 8 小时。
内置模拟有红线和预警。`--input` 与 `--demo` 必选其一，`--format` 选 json（默认）或 md。
有效输入默认退出 0，`--strict-exit` 下 CRITICAL 退出 2，OK/WARN 退出 0。参数或输入错误退出 1，错误写入标准错误流。帮助用 `-h` 或 `--help`。

## 输入契约

UTF-8 JSON 对象，拒绝重复键、未知字段。除 policy 及其子项外均必填。字段名和字符串值均不可含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后也不接受。字符串外允许 JSON 规定的空白。

数值可用普通十进制 JSON 数或十进制字符串。两者均须非负，整数部分 1 至 24 位，小数部分可省略，若有则为 1 至 12 位。禁止指数、布尔值及非有限值。天数可含小数。负零按 0 处理，要求正数的字段不接受零。
字符串须完整匹配 `-?[0-9]{1,24}(?:\.[0-9]{1,12})?`，允许前导零并计入整数位数，不允许空白或加号。例如 `copy_age_days` 填 `"007"` 输出 `"7"`，不带引号的 `007` 不符合 JSON 数字语法，退出 1。

|字段|含义及约束|
|---|---|
|lock_mode|严格枚举 COMPLIANCE、GOVERNANCE、NONE|
|retention_days|申报锁定天数|
|identity_isolated / account_isolated / independent_mfa|分别为生产域身份隔离、独立账户且不共享根凭据、独立 MFA 的布尔值|
|copy_age_days / drill_age_days|最近可用离线气隙副本、最近成功洁净室全量演练距今天数，各自无记录填 null|
|policy|可选对象，dwell_days 驻留期下限默认 30，max_copy_days 副本上限默认 7，max_drill_days 演练上限默认 90，均须正数|
|effective_restore_gbps|全程共享的有效恢复吞吐，正数|
|tiers|1 至 1000 个对象，按优先级从高到低串行执行|
|tiers[].id|区分大小写的唯一标识，1 至 64 个 ASCII 字母、数字、下划线或连字符|
|tiers[].tb / scan_hours / boot_hours / rto_hours|本层正数据量、扫描小时、启动小时、从事故起算的正合同期限小时，期限依次非递减|

## 规则与边界

全部策略阈值与评分规则均为拟议 / PENDING_POLICY_PARAM。合同期限按输入复核。驻留期下限由使用方按适用场景提供，默认值不代表实测中位数。

|条件|结果|
|---|---|
|COMPLIANCE / GOVERNANCE / NONE|模式通过 / GOVERNANCE_BYPASS / NO_LOCK，NONE 且正保留期另报 LOCK_CONFLICT|
|保留天数 < 下限 / ≥ 下限|SHORT_LOCK / 通过|
|三项隔离控制各自为 false|依次对应 SHARED_IDENTITY、SHARED_ACCOUNT、MFA_BOUNDARY|
|副本或演练年龄 ≤ 各自上限 / > 上限|每项得 50 分 / 该项 0 分并 WARN（STALE_COPY 或 STALE_DRILL）|
|无副本 / 无演练|该项 0 分，NO_COPY / WARN 级 NO_DRILL|
|累计纯传输 > RTO / 仅计入附加时间后超时 / 累计完成 ≤ RTO|PHYSICAL_RTO / TOTAL_RTO / 通过|

未标 WARN 的告警均为 CRITICAL。两项新鲜度合计 0 至 100 分，不能抵消红线。
十进制 TB × 8000 ÷ Gbps 得传输秒数，再除 3600 得小时。累计完成为截至本层的累计传输、扫描和启动之和。
用交叉乘法精确比较期限，计算时长仅在展示时按 ROUND_HALF_UP 保留最多 12 位小数，极小值可能显示为 0。

## JSON 输出

所有数值均为十进制字符串，去除整数部分的多余前导零和小数部分的尾零。Markdown 按相同结果生成中文摘要和分层表。表格及 PHYSICAL_RTO、TOTAL_RTO 告警中的层级 ID 均以行内代码原样显示，保留下划线等字符。JSON 中的 ID 及告警消息不添加 Markdown 标记。

- title、disclaimer、policy_tag 分别为标题、辅助声明及拟议标记。policy 含补齐默认值后的三个同名子项。
- lock_mode、retention_days、identity_isolated、account_isolated、independent_mfa、copy_age_days、drill_age_days、effective_restore_gbps 回显规范化输入，布尔及 null 保持原类型。
- readiness_score 为新鲜度得分。status 按 CRITICAL、WARN、OK 取最高级。alerts 为数组，每项为 level、code、message 三个字符串。
- total_tb、physical_seconds、physical_hours、overhead_hours、total_hours 依次为总量、纯传输秒及小时、附加小时、全量完成小时。
- tiers 每项含 id、tb、scan_hours、boot_hours、rto_hours，另含本层 transfer_hours、累计 completion_hours 和布尔 meets_rto。

本工具仅辅助核算申报数据，未验证实际配置与演练证据，不构成最终审计结论。假定吞吐恒定且操作无重叠，不估算存储容量、日志链或实际感染状态。

## 资源索引

- `engine.py` 提供离线 CLI 与内置模拟。
- `test_engine.py` 提供标准库单元测试、文档示例及同进程 CLI 验证，不启动子进程。
