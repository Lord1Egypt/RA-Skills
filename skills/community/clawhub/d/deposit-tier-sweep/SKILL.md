---
name: deposit-tier-sweep
display_name: "多账户阶梯存款调拨优化"
version: "1.0.0"
description: "Reserve account floors, allocate cash by marginal daily rate, and report excess cash and estimated daily interest."
description_zh: "按账户保底与递减或持平的边际日利率分配现金，列示目标余额、分档日息与超额现金。"
---
# 多账户阶梯存款调拨优化

适用于同币种、单日、可按分自由调拨的边际分档计息场景。保底、档位及日利率均为拟议 / PENDING_POLICY_PARAM。
仅供辅助测算，不构成最终审计结论或调拨指令。请自行核实条款。工具不执行交易，不考虑费用、税、到账时差、复利或整笔跳档。

## 使用示例

在仓库根目录使用 Python 3.10+。将下列 JSON 保存为 input.json。

```json
{
  "available_cash": 60000,
  "accounts": [
    {"id": "A", "floor": 25000, "bands": [
      {"lower": 0, "upper": 20000, "daily_rate": "0.00012"},
      {"lower": 20000, "upper": 80000, "daily_rate": "0.00006"}
    ]},
    {"id": "B", "floor": 10000, "bands": [
      {"lower": 0, "upper": 70000, "daily_rate": "0.00009"}
    ]}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例保底合计 35000 元，余下 25000 元全部追加到 B。A、B 余额分别为 25000.00、35000.00 元，日息分别为 2.70、3.15 元，合计 5.85 元。超额为 0.00 元。
内置演示将现金改为 155000 元，超额 5000.00 元，合计日息 12.30 元。

必选其一 `--demo` 或 `--input 路径`（UTF-8，可带 BOM）。`--format` 可选 json（默认）或 md（中文报告）。`-h` / `--help` 显示帮助。
正常返回 0。指定 `--strict-exit` 时有 CRITICAL 返回 2，仍输出报告。参数、文件、JSON 或业务校验失败均返回 1，错误写入标准错误。

## JSON 输入

各层字段全部必填，拒绝额外字段、重复键。数组均非空。

|层级|字段|约束|
|---|---|---|
|根对象|available_cash, accounts|可用现金总额（含保底）、账户对象数组|
|账户|id, floor, bands|唯一标识字符串、保底金额、按余额升序的档位对象数组|
|档位|lower, upper, daily_rate|余额下界、上界、边际日利率（小数，0.01 表示 1%）|

id 仅含 Unicode 字母数字、下划线、点或短横线，不能为空，区分大小写。只用脱敏标识。
数值接受十进制 JSON 数字或字符串（可选负号、整数部分、可选小数点及小数部分，使用 ASCII 数字）。禁止布尔值、指数、非有限值、空白及控制字符。负零按零处理。
金额以元计，非负且小于 10 的 30 次方，最多 2 位小数。日利率在 [0,1] 内，最多 18 位小数。以上为输入格式与模型适用范围。

## 分配规则与边界

|条件|处理|
|---|---|
|首档下界非零、上下界不递增、相邻边界不相等|拒绝，包括空档和重叠|
|下一档利率小于、等于、大于前档|依次为接受、接受、拒绝，即使该档已被保底覆盖|
|保底小于、等于、大于末档上界|保留剩余容量、无剩余容量、拒绝|
|现金小于、等于、大于保底合计|拒绝、仅保底、分配余款|
|可行现金小于、等于、大于上限合计|部分配置、全部填满、全部填满且超额触发 CRITICAL|

先按余额顺序将每户保底分摊到各档，从档宽扣除已占用部分。剩余档位按日利率降序、id 的 Unicode 码点升序、下界升序填充，零利率档也参与。
各档日息等于（保底占用 + 追加）乘以该档日利率。账户及总日息均先累加精确值，再各自按 ROUND_HALF_UP 输出到分，展示值相加可能存在尾差。

## JSON 输出

|层级|字段与含义|
|---|---|
|根对象|title 标题、policy 拟议参数标记、disclaimer 辅助工具声明，均为字符串|
|根对象|available_cash 可用现金、allocated 已配置、excess_cash 未配置且未计息的超额、daily_interest 总日息|
|根对象|accounts 按 id 升序的账户数组、alerts 风险数组|
|accounts 元素|id、floor、balance 目标余额、daily_interest 账户日息、bands 按下界升序的全部档位数组|
|bands 元素|lower、upper、daily_rate、reserved 保底占用、added 追加、daily_interest 档位日息|
|alerts 元素|level 为 CRITICAL、code 为 EXCESS_CASH、message 为中文提示，均为字符串。无超额时数组为空|

金额统一为两位小数字符串，日利率为去除小数末尾零的十进制字符串。

## 资源索引

- `engine.py` 提供命令行、校验、计算与报告。
- `test_engine.py` 提供标准库 unittest 测试。
