---
name: kanban-loop-cards
display_name: "看板循环卡数与在途量测算"
version: "1.0.0"
description: "Calculate loop demand, minimum whole cards and surplus with adjacent capacity checks."
description_zh: "按小时需求、补货与返回时长、缓冲比例和箱容量测算闭环在途量，核对相邻整卡覆盖量。"
---
# 看板循环卡数与在途量测算

适用于调整补货频次、标准箱容量或缓冲比例时的配卡复核。一卡对应一满箱。
缓冲比例及未确认参数均为 **拟议 / PENDING_POLICY_PARAM**。
仅供辅助测算，须人工复核，不构成最终审计结论。假设需求速率恒定，不预测波动、缺货概率或实际库存。

## 使用示例

在技能目录内使用 Python 3.10+。输入源 `--demo` 和 `--input <path.json>` 二选一。
可选 `--format json|md` 默认 json，可选 `--strict-exit` 开启红线退出码。`-h` 或 `--help` 显示帮助。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

将以下示例保存为 UTF-8 的 input.json。

```json
{
  "loops": [
    {"id":"A","hourly_demand":36,"refill_hours":"1.5","return_hours":0.5,"buffer_fraction":"0.15","bin_size":20}
  ]
}
```

示例闭环 2 小时，在途 72 件，含缓冲需求 82.8 件。4 卡仅覆盖 80 件，最少 5 卡覆盖 100 件，余量 17.2 件。严格模式退出 0。内置演示另含零箱容量及负时长，严格模式退出 2。

## JSON 输入

顶层仅含非空数组 `loops`。每项为对象，下表字段全部必填，拒绝重复键和额外字段。

|字段|含义与约束|
|---|---|
|id|区分大小写的唯一字符串，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|hourly_demand|每小时需求量，非负|
|refill_hours|补货小时数，非负|
|return_hours|返回小时数，非负|
|buffer_fraction|非负缓冲比例，0.15 表示 15%，不设业务上限|
|bin_size|每箱容量，正数，可按重量等连续单位计量，与需求单位一致|

数值接受 JSON 数字或同形字符串。仅允许可选负号、1 至 30 位 ASCII 整数和可选的 1 至 12 位小数，禁止多余前导零、空白、指数、非有限值、布尔值和控制字符。负零归零。

## 规则与边界

闭环小时为补货与返回时长之和。在途量为小时需求乘闭环小时，含缓冲需求 T 为在途量乘 (1 + 缓冲比例)。
令 B 为箱容量，k 为 T 整除 B 的商。依次比较 k 和 k+1 张卡的容量，取首个覆盖 T 的卡数。余量为所选容量减 T。

|条件|处理|
|---|---|
|T = 0|0 卡，仍校验 0 与 1 卡|
|T = k × B|k 卡，余量 0|
|k × B < T < (k+1) × B|k+1 卡，余量大于 0 且小于 B|
|B = 0 或任一时长 < 0|逐字段报 CRITICAL，暂停该行，继续其他行|
|需求、比例或容量为负，ID 重复或格式错误|整批输入无效|

全程 Decimal，先精确判定再按 ROUND_HALF_UP 显示至多六位小数，去掉小数末尾零。微小差额可能显示为 0，覆盖以 covers 为准。

## JSON 输出

- 顶层字符串 `title`、`policy`、`disclaimer` 分别为标题、拟议标记和人工复核声明。
- `results` 按输入顺序排列，每项含 `id` 与 `status`。CRITICAL 项仅含这两个字段。
- OK 项另含 `loop_hours` 闭环小时、`in_transit` 在途量、`buffered_demand` 含缓冲需求、`min_cards` 最少卡数、`capacity` 所选覆盖量、`surplus` 余量及 `candidates` 数组。
- `candidates` 按升序含两项，每项含 `cards` 卡数、`capacity` 容量及布尔值 `covers`。所有输出数值均为十进制字符串。
- `alerts` 为数组，每项含字符串 `id`、`level`（CRITICAL）、`field`（bin_size、refill_hours 或 return_hours）、`message`。无红线时为空数组。

报告写入标准输出。正常退出 0，严格模式遇 CRITICAL 退出 2。参数、文件或输入无效时错误写入标准错误并退出 1。

## 资源索引

- `engine.py` 提供离线 CLI、内置演示及两种报告。
- `test_engine.py` 包含边界、输入校验和 CLI 回归测试。
