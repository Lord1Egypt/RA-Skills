---
name: claims-triangle-chain-ladder
display_name: "已付赔款三角形与未决赔款准备金"
version: "1.0.0"
description: "Estimate unpaid claims from cumulative payments using paired chain-ladder factors and a supplied tail."
description_zh: "按配对列和计算发展因子，逐起源期估计最终赔款和未决准备金，可与账面准备金比较。"
---
# 已付赔款三角形与未决赔款准备金

适用于同一币种、同一发展间隔的累计已付数据复核。仅供辅助测算，不构成最终审计结论或精算意见。
尾因子与预警规则均为拟议 / PENDING_POLICY_PARAM，使用前须确认。预警不代表违规。

## 使用示例

在技能目录内运行，二选一指定 `--demo` 或 `--input`。输出默认 JSON，`--format` 可选 json 或 md。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

将以下内容保存为 UTF-8 编码的 `input.json`，与内置演示相同。

```json
{
  "triangle": [
    {"origin": "期甲", "paid": [100000, 150000, 180000]},
    {"origin": "期乙", "paid": [200000, 240000]},
    {"origin": "期丙", "paid": [120000]}
  ],
  "tail_factor": "1.05",
  "booked_reserve": 100000
}
```

示例发展因子为 1.3、1.2，逐行未决为 9000.00、62400.00、76560.00 元，合计 147960.00 元。
第二个因子只有一对观测，账面金额低于合计，故同时产生 WARNING 与 CRITICAL。

## 输入与边界

对象仅允许下列字段，拒绝重复键。数字可用 JSON 数字或十进制字符串，整数部分 1 至 30 位，
只接受 ASCII 数字、可选前置负号及可选小数部分。拒绝负值、布尔值、指数和非有限数，负零归零。

|字段或条件|规则|
|---|---|
|triangle|必填非空行数组，按起源从早到晚提供，实际观测长度非递增，可相等|
|每行 origin|必填唯一字符串，区分大小写，1 至 64 个英文字母、数字、汉字（U+4E00 至 U+9FFF）、下划线或短横线，作为标签，不解析日期|
|每行 paid|必填数组，1 至 120 列，至少一项观测。累计金额非递减，单位元，最多两位小数。未观测项仅可在末尾省略或填 null|
|最大数组长度|确定发展期数，至少两期。末列无人观测、缺少配对因子或任一配对分母为零均拒绝|
|tail_factor|必填，最多 12 位小数。小于 1 拒绝，等于 1 无尾部增长，大于 1 按比例放大|
|booked_reserve|可选账面准备金，元，最多两位小数。低于未决合计触发 CRITICAL / RESERVE_SHORTFALL，等于、高于或省略均不触发|
|配对行数|仅一行触发 WARNING / SINGLE_PAIR，两行及以上无此预警|

每个相邻期仅取两列均有观测的行，用下期合计除以本期合计。每行最新已付乘以所有剩余发展因子及一次尾因子，
得到最终赔款。使用 Decimal 保留分子与分母的乘积，最终赔款按 ROUND_HALF_UP 舍入至分，
减去最新已付得到该行未决，再逐行求和。假设历史发展模式延续，不处理增量输入、负向冲销或折现。

## 输出

JSON 根对象包含以下字段。金额为固定两位小数的字符串，因子为去尾零的十进制字符串，计数和期数为整数。

- `title`、`policy`、`disclaimer` 分别为标题、参数状态和辅助工具声明。
- `tail_factor` 为尾因子，`booked_reserve` 为账面金额，缺省输出 null。
- `factors` 为数组，每项含起始期 `age`（从 1 起）、配对数 `pairs`、两列合计 `current_sum` 和 `next_sum`、展示因子 `factor`（四舍五入至最多 12 位小数）。
- `origins` 按输入顺序输出，每项含 `origin`、最新期 `age`、最新已付 `latest_paid`、最终赔款 `ultimate`、未决 `unpaid`。
- `total_unpaid` 为未决合计。数组 `alerts` 每项含级别 `level`、代码 `code`、中文说明 `message`，无预警为空数组。

Markdown 展示相同测算与预警。输入或参数错误向标准错误输出提示并返回 1。
成功默认返回 0，启用 `--strict-exit` 后存在 CRITICAL 返回 2，正常或仅 WARNING 仍返回 0。

## 资源索引

- `engine.py` 提供离线 CLI、脱敏演示与中文报告。
- `test_engine.py` 覆盖测算、边界、输入校验和命令行退出码。
