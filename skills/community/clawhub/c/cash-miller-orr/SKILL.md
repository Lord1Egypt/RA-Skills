---
name: cash-miller-orr
display_name: "随机现金余额调拨边界"
version: "1.0.0"
description: "Compute Miller-Orr cash limits and transfers for independent balance scenarios."
description_zh: "根据日现金流方差、单次费用与日利率测算现金回归点，检查余额是否越界。"
---
# 随机现金余额调拨边界

适用于日常现金头寸复核、调拨前试算和参数敏感性分析。所有边界均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，不构成最终审计结论或实际调拨指令。各场景相互独立，不估计方差、不验证资金可得性、不执行交易。

## 使用示例

从仓库根目录运行，`--demo` 与 `--input` 必选其一。`--format` 取 json 或 md，默认 md。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input cases.json --format json --strict-exit
```

将以下内容保存为 UTF-8 的 cases.json（可带 BOM）。

```json
{
  "cases": [
    {"id":"base","V":20000000,"F":10,"r":"0.00015","L":50000,"B":80000}
  ]
}
```

该例严格模式返回 0，JSON 输出如下。

```json
{
  "title": "随机现金余额调拨边界",
  "policy": "拟议 / PENDING_POLICY_PARAM",
  "disclaimer": "仅作辅助测算，不构成最终审计结论或实际调拨指令。",
  "results": [
    {
      "id": "base",
      "floor": "50000.00",
      "balance": "80000.00",
      "d": "10000.00",
      "target": "60000.00",
      "ceiling": "80000.00",
      "action": "HOLD",
      "amount": "0.00",
      "level": "OK"
    }
  ]
}
```

## 输入约定

根对象仅含 cases 数组（1 至 1000 条）。每条仅含以下必填字段，拒绝重复键。

|字段|含义与范围|
|---|---|
|id|唯一且区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|V|日净现金流方差（元²），非负|
|F|每次调拨固定费用（元），非负|
|r|日利率，正数，用小数比率表示|
|L|最低现金余额（元），非负|
|B|当前现金余额（元），非负，不处理透支|

数值接受普通 JSON 十进制数字或同形字符串，整数部分最多 36 位，小数最多 18 位。
禁止前导多余零、正号、空白字符串、科学计数、布尔值和非有限数。负零按零处理。
字段名及字符串值均不允许含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义解码后的控制字符。

## 规则与输出

以 Decimal 有界二分求 d = ∛(3FV/(4r))，等价比较 4r(3d)³ 与 81FV。
在 3d 的十进制网格（步长 10⁻¹⁸ 元）上最多二分 164 次，精确命中即返回，否则取相邻格点中点。
输入精度保证边界比较点及半分舍入点都在该网格上。回归点 T = L+d，上限 H = L+3d。

|条件|action|amount（元）|level|
|---|---|---|---|
|B < L|IN 调入|T−B|CRITICAL|
|L ≤ B ≤ H 且 d > 0|HOLD 不调拨|0|OK|
|B = L = H（F 或 V 为零）|HOLD 不调拨|0|WARNING|
|B > H|OUT 调出|B−T|CRITICAL|

输出 title 为标题，policy 为全部阈值状态，disclaimer 为辅助声明。results 按输入顺序返回 id、
floor（L）、balance（B）、d、target（T）、ceiling（H）及表中三项，均为字符串。
先判断再独立按 ROUND_HALF_UP 保留两位金额。显示值相等仍可能越界，微额调拨可能显示 0.00。

正常输出返回 0。加 `--strict-exit` 后，任一 CRITICAL 返回 2（演示包含越界），仅 WARNING 或 OK 仍返回 0。
参数、文件或数据错误返回 1，错误写入标准错误流，不输出部分结果。

## 资源索引

- `engine.py` 提供离线计算、演示及中文 Markdown 和 JSON 报告。
- `test_engine.py` 在同一进程内测试脚本入口，覆盖边界、输入校验、文档示例与命令行退出码。
