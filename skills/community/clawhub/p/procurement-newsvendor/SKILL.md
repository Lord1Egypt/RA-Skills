---
name: procurement-newsvendor
display_name: "单季采购缺货滞销平衡"
version: "1.0.0"
description: "Compare adjacent pack quantities under discrete demand and flag expected losses."
description_zh: "按离散需求计算临界分位与整包采购量，比较期望利润并提示亏损。"
---
# 单季采购缺货滞销平衡

适用于单品单季、一次订货、无期初库存的备货测算。仅作采购辅助测算，不构成最终审计结论或采购审批。
利润预警阈值为拟议 / PENDING_POLICY_PARAM。

## 使用示例

从仓库根目录运行，Python 3.10+，无需安装依赖。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一。`--format` 取 json（默认）或 md。
`--strict-exit` 使 CRITICAL 返回 2，其余成功返回 0。输入或参数错误始终返回 1，错误写入标准错误。
`-h` 或 `--help` 查看帮助。内置演示建议 10 件，期望利润 -12.00 元，触发 CRITICAL。

将下例保存为 UTF-8 的 input.json（允许 BOM）。

```json
{
  "p": "10", "c": 6, "v": 2, "b": 2, "pack_size": 5,
  "scenarios": [
    {"id": "低", "demand": 4, "probability": 0.4},
    {"id": "高", "demand": 8, "probability": "0.6"}
  ]
}
```

临界比例 0.60000000，需求分位数 8 件。采购 5 件期望利润 13.20 元，10 件为 11.20 元，建议 5 件，无预警。

## JSON 输入

所有字段必填，不允许重复键或额外字段。数字可用 JSON 数或普通十进制字符串，整数和小数部分各最多 48 位。
只接受非负有限值，负零按零处理，禁止布尔值、指数、正号和空白。

|字段|含义与边界|
|---|---|
|p、c、v、b|每件售价、采购成本、残值、额外缺货费（元），p > c > v ≥ 0，b ≥ 0|
|pack_size|每包件数，正整数|
|scenarios|非空数组，每项为下列三个字段组成的对象|
|id|唯一非空字符串，禁止首尾空白、控制符、行段分隔符和孤立代理码|
|demand|需求件数，非负整数，可重复，顺序任意|
|probability|概率在 [0,1]，全表精确合计为 1|

## 规则与边界

按需求 D 升序累计概率 F。临界比例 R = (p−c+b)/(p−v+b)，用交叉乘积精确比较。
对采购量 Q，销售件数 S = min(Q,D)。期望利润为 E[pS + v(Q−S) − cQ − b(D−S)]。

|条件|处理|
|---|---|
|F < R|继续累计|
|F = R 或 F > R|首次达到时取当前需求为分位数|
|分位数是整包倍数|只评估该数量|
|其余|比较下、上两个整包倍数，允许采购 0 件，未舍入利润相同取小|
|最优期望利润 < 0|CRITICAL / LOSS|
|最优期望利润 = 0|WARNING / BREAK_EVEN|
|最优期望利润 > 0|无预警|

零采购仍计缺货费。未考虑多季结转、预算、仓容或供应限制，需求概率由使用者提供。

## JSON 输出

- `title`、`policy`、`disclaimer` 分别为标题、拟议阈值标记、辅助工具声明。
- `critical_fraction` 为临界比例（8 位小数），`demand_quantile` 为需求分位数，`pack_size` 为包装件数。
- `candidates` 按采购件数升序列出对象。每项含 `quantity` 件数、`sales` 期望销售收入、`salvage` 期望残值收入、`purchase` 采购成本、`shortage` 期望缺货费、`profit` 期望利润。
- `recommended_quantity`、`expected_profit` 为最优采购件数和对应期望利润。
- `alerts` 为预警对象数组，每项含 `level` 等级、`code` 代码、`message` 中文说明，无预警时为空数组。

输出数值均为十进制字符串，件数为整数，金额以元保留两位。仅展示时按 ROUND_HALF_UP 独立舍入，分项之和可能有尾差。

## 资源索引

- `engine.py` 提供离线 CLI 与内置示例。
- `test_engine.py` 提供标准库 unittest 测试。
