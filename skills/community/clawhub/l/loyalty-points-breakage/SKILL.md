---
name: loyalty-points-breakage
display_name: "会员积分到期与兑换负债"
version: "1.0.0"
description: "Replay one offline loyalty ledger and estimate exposure under supplied breakage scenarios."
description_zh: "单会员积分按批次回放兑换、冲正与到期，识别负余额，测算不同失效率下的兑换敞口。"
---
# 会员积分到期与兑换负债

适用于单会员对账、过期积分复核和兑换敞口敏感性分析。离线运行，仅作辅助工具，不构成最终审计或入账依据，须经专业人员复核。
全部业务规则、阈值和情景参数均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 UTF-8 的 ledger.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input ledger.json --format json --strict-exit
```

```json
{
  "as_of": "2026-03-01T00:00:00Z",
  "unit_value": "0.025",
  "lots": [
    {"id":"A","issued_at":"2026-01-01T00:00:00Z","expires_at":"2026-02-01T00:00:00Z","points":80},
    {"id":"B","issued_at":"2026-01-15T00:00:00Z","expires_at":"2026-12-01T00:00:00Z","points":50}
  ],
  "events": [
    {"id":"R","type":"redeem","at":"2026-01-20T00:00:00Z","points":90},
    {"id":"V","type":"reverse","target":"R","at":"2026-02-01T00:00:00Z","points":20}
  ],
  "scenarios": [{"id":"基准","breakage":0},{"id":"模拟","breakage":"0.3"}]
}
```

示例先扣 A 的 80 分及 B 的 10 分。冲正退回 B 的 10 分，A 的 10 分失效。期末可用 50 分，两项敞口分别为 1.25、0.88 元，仅警告，退出 0。
内置演示另含超兑，严格模式退出 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0，指定 `--strict-exit` 时有 CRITICAL 退出 2，无告警或仅 WARNING 退出 0。
参数、文件或输入无效时错误写入标准错误，退出 1。

## JSON 输入

字段严格匹配，不接受重复键。字段名和字符串值禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后得到的控制字符。三个数组各最多 1000 项，仅 scenarios 必须非空。
所有 id 全局唯一，target 引用原单。标识区分大小写，限 1 至 64 个 ASCII 字母、数字、下划线、连字符或汉字（U+4E00 至 U+9FFF）。
时间一律用 UTC 的 YYYY-MM-DDTHH:MM:SSZ。数值用 JSON 数字或普通十进制字符串，整数部分最多 30 位，小数最多 8 位，两种形式均禁止多余前导零、科学计数法、前置正号或数值内空白。负零按零处理。积分按数值判断是否为正整数，允许 `10.00`。

|对象|必填字段及约束|
|---|---|
|根|as_of 截止时刻，unit_value 非负元/分，lots、events、scenarios 数组|
|lots 项|id、issued_at 发放时刻、expires_at 到期时刻、points 正整数。发放早于到期且不晚于截止，数组可乱序|
|events 项|id、type（redeem 兑换或 reverse 冲正）、at、points 正整数。仅 reverse 另必填 target。按时间非降序且不晚于截止，同秒按输入顺序|
|scenarios 项|id、breakage 失效率比例，闭区间 [0,1]|

## 回放边界与限制

|条件|处理|
|---|---|
|时刻早于发放、等于发放、达到或超过到期|依次为不可用、可用、剩余全部过期。截止时刻也结算|
|兑换小于、等于、大于可用量|依到期升序再按 id 的 Unicode 码点升序扣减，分别为有余、用尽、超出部分记缺口并触发 CRITICAL|
|冲正小于、等于、大于原单未冲量|部分冲正、全部冲正、输入无效。只允许引用在先兑换|
|冲正早于到期、等于或晚于到期|原单分摊逆序撤销，先抵该单缺口。有效部分回原批次，已到期部分转入过期并逐批警告|
|失效率为 0、介于两端、为 1|全额、按比例折减、零敞口|

净余额为可用减未冲缺口。后发积分不自动清偿旧缺口，缺口仅由原单冲正消除。历史告警保留。
敞口按可用积分 × 每分价值 × (1 − 失效率) 汇总后以 Decimal ROUND_HALF_UP 保留两位。缺口单列，需另行核对。
不跨账户抵销，不推断历史失效率，不支持撤销发放或多币种混算。

## JSON 输出

所有数值为十进制字符串，积分无小数，敞口固定两位。数组按输入顺序，批次按扣减优先级，告警按触发顺序。

|对象|字段|
|---|---|
|根|title、policy、disclaimer、as_of、unit_value、available 可用、shortfall 未冲缺口、balance 净余额、lots、events、scenarios、alerts|
|lots 项|id、issued_at、expires_at、points 发放量、available、expired 累计过期、redeemed 净兑换。后三项之和等于发放量|
|events 项|id、type、at、target（兑换为 null）、points 本次兑换或冲正的原始总量、parts 分摊数组、balance 事件后净余额|
|parts 项|lot_id（缺口相关为 null）、action（use 扣减、shortfall 新增缺口、clear_gap 抵缺口、restore 退回、forfeit 冲正失效）、points|
|scenarios 项|id、breakage、exposure 兑换敞口（元）|
|alerts 项|level、code（CRITICAL 对应 NEGATIVE_BALANCE，WARNING 对应 EXPIRED_REVERSAL）、event_id、points 本次超兑或该批失效量|

## Markdown 输出

报告列出截止时刻、每分价值、可用积分、未冲缺口和净余额，并展示风险提示、批次结存、回放明细和情景敞口。所有标识均用行内代码显示，保留 `S` 与 `__S__` 等标识的差异。兑换无原单时显示“—”，缺口分摊显示“账户”。JSON 中的标识保持原值。

## 资源索引

- `engine.py` 离线命令行引擎，Python 3.10+ 标准库。
- `test_engine.py` 边界、回放、文档示例和命令行回归测试。
- `SKILL.md` 输入输出约定与示例。
