---
name: idempotency-replay-effects
display_name: "分布式交易幂等与重复执行核查"
version: "1.0.0"
description: "Replay offline attempts by scoped token and count excess committed inventory movements."
description_zh: "按操作、调用域和令牌回放离线交易，定位指纹冲突、重复提交和未决请求。"
---
# 分布式交易幂等与重复执行核查

适用于重试排查和库存对账。仅作辅助核查，须经专业复核，不构成最终审计结论。
全部判定规则、有效期和输入限制均标记为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录使用 Python 3.10+。下列重叠请求保存为 UTF-8 的 input.json（可带 BOM）。

```json
{
  "as_of": 12,
  "ttl": 10,
  "attempts": [
    {"id":"A","operation":"出库","caller_scope":"域甲","token":"T","fingerprint":"F","start":0,"end":6,"status":"COMMITTED","movements":[{"item":"物料甲","quantity":"2.50"}]},
    {"id":"B","operation":"出库","caller_scope":"域甲","token":"T","fingerprint":"F","start":1,"end":3,"status":"COMMITTED","movements":[{"item":"物料甲","quantity":1}]}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件中 B 首次提交，A 重复提交，物料甲超额 2.5，严格模式返回 2。
`--demo` 与 `--input PATH` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 可选，开启后任一 CRITICAL 返回 2，否则正常报告返回 0。
输入或参数错误返回 1，错误写入标准错误。`-h` 或 `--help` 查看帮助。

## 输入结构

对象字段均必填，拒绝重复键和额外字段。时间为同一原点的秒数。
数值可用 JSON 数字或同格式字符串，整数部分最多 30 位，小数部分最多 6 位。
拒绝前导加号、多余前导零、指数、非有限值和布尔值。负零归零。
标识区分大小写，限 1 至 128 个 Unicode 字母数字、下划线、点、冒号或短横线。
字段名和字符串值均不允许控制字符（U+0000–U+001F、U+007F–U+009F），包括经 JSON 转义后解码出的控制字符。

|层级|字段|约束|
|---|---|---|
|根|as_of, ttl|非负截止时间、正有效期|
|根|attempts|1 至 100000 个尝试，按 start 全局非递减排列|
|尝试|id|全局唯一标识|
|尝试|operation, caller_scope, token|三个标识组成分组键|
|尝试|fingerprint|上游提供的请求指纹标识|
|尝试|start, end|0 ≤ start ≤ as_of，完成时 start ≤ end ≤ as_of|
|尝试|status|COMMITTED 实际提交，FAILED 失败，IN_FLIGHT 在途且仅此状态 end 为 null|
|尝试|movements|移动对象数组，允许空，仅实际提交可非空|
|移动|item, quantity|物料标识、正移动量，同次提交内物料唯一|

## 回放与边界

每组首次开始建立固定窗口，期限从窗口首条 start 起算，重试不续期。
按事件时间回放，同刻按输入顺序，同一尝试先开始再完成。失败仍占用窗口。
同窗最多允许一次实际提交，按完成先后选首笔，后续每笔全部移动量按物料累加。
采用 Decimal，精度 50，ROUND_HALF_UP，输入范围内精确累加，无中间舍入。

|条件|判定|
|---|---|
|start 小于到期时刻|沿用窗口，指纹不同于首条则 CRITICAL FINGERPRINT_CONFLICT|
|start 等于或大于到期时刻|新窗口，可重新使用令牌|
|提交时间小于到期时刻|正常按原窗口计次|
|提交时间等于或大于到期时刻|WARNING LATE_COMMIT，仍按原窗口计次|
|同窗第二次及以后提交|CRITICAL REPEATED_COMMIT，与指纹告警可并存|
|在途且截止早于到期|WARNING IN_FLIGHT|
|在途且截止等于或晚于到期|WARNING EXPIRED_IN_FLIGHT|

## Markdown 输出（默认）

报告列出截止时间、有效期、重复提交次数、幂等窗口、超额库存移动量和核查提示。
窗口表的“首提交”列用行内代码显示实际提交的 ID，包括合法 ID `无`。
窗口内尚无提交时显示普通文本“（未提交）”，对应 JSON 的 `first_commit: null`。全角括号不属于合法标识字符。

## JSON 输出

- `title, policy, disclaimer` 分别为标题、拟议标记和辅助核查声明。
- `as_of, ttl, repeated_commits` 为截止秒、有效秒和重复提交次数。所有输出数值均为无指数、无多余小数零的字符串。
- `windows` 按开窗顺序排列。每项含 `operation, caller_scope, token`，首条 ID `anchor`、首指纹 `fingerprint`、起止秒 `start, expires`、首提交 ID `first_commit`（无则 null）、输入顺序的 ID 数组 `attempts`。
- `in_flight` 为未完成 ID 数组。`excess_by_item` 为物料到超额量的对象，仅列有超额的物料。
- `alerts` 为事件顺序的数组，每项含 `level, code`（见边界表）、事件秒 `at`、窗口首条 ID `anchor`、本次尝试 `id, fingerprint`。在途告警时间取截止秒。

## 资源索引

只处理离线快照。须排除缓存响应和重复采集，确保同物料单位一致。统计移动绝对量，不抵销反向移动。
不推断跨窗口业务重复、缺失日志或同刻真实先后，不验证上游指纹。冲突时超额量依赖首提交假设。

- `engine.py` 提供校验、回放和报告。
- `test_engine.py` 在进程内验证命令行入口，用内存字节流模拟输入文件，不创建临时文件或启动子进程。
