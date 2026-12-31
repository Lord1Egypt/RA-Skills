---
name: variance-swap-fixings
display_name: "方差互换定盘结算核验"
version: "1.0.0"
description: "Check scheduled closes, capped annualized variance and a reported long variance swap settlement offline."
description_zh: "按应定盘清单核对收盘价，复算封顶年化方差与多头结算差额。"
---
# 方差互换定盘结算核验

适用于定盘数据交接和结算对账。仅供辅助核验，不构成最终审计结论或结算指令。
参数及阈值（含上限、容差和演示值）均为拟议 / PENDING_POLICY_PARAM，使用前须核实合约口径。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为 input.json（UTF-8，可带 BOM）。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。可选 `--format json|md` 默认 md。
输入或参数错误返回 1，错误写入标准错误。有效输入默认返回 0。
启用 `--strict-exit` 后有 CRITICAL 返回 2，其余返回 0。演示同时触发封顶和结算冲突。

```json
{
  "expected_dates": ["2026-04-10", "2026-04-13", "2026-04-14"],
  "fixings": [
    {"date": "2026-04-10", "close": 100},
    {"date": "2026-04-13", "close": "101"},
    {"date": "2026-04-14", "close": 97}
  ],
  "annualizer": 252,
  "strike": "0.04",
  "cap": "0.09",
  "notional": 1000000,
  "reported_settlement": "50000.01",
  "tolerance": "0.01"
}
```

示例有 2 期收益，封顶后方差 0.09，应结 50000，差额 0.01 等于容差，仅有 CAP_APPLIED，返回 0。

## 输入约束

根对象和定盘对象均禁止重复或额外字段。除 tolerance 外均必填。
数值接受 JSON 数字或普通十进制字符串，格式为 `-?[0-9]{1,30}([.][0-9]{1,18})?`。
拒绝布尔值、空值、指数、非有限数和带空白或控制字符的字符串。负零按零处理。

|字段|含义与范围|
|---|---|
|expected_dates|至少两项的严格递增日期数组，日期即唯一 ID，格式 YYYY-MM-DD|
|fixings|与清单等长的对象数组，date 逐项对应，close 为正收盘价|
|annualizer|正年化因子|
|strike、cap|非负方差执行价、非负方差上限，均用方差小数单位|
|notional|正名义本金，按每单位方差计价|
|reported_settlement|有符号报送金额，须为 0.01 的整数倍|
|tolerance|同币种非负容差，须为 0.01 的整数倍，默认 0|

## 计算与边界

逐期计算 r = ln(本次收盘价 / 上次收盘价)，对 r² 求和。
年化方差 V = 平方和 × annualizer / 收益期数，收益期数为定盘数减一。
结算方差 = min(V, cap)。多头应结 = (结算方差 − strike) × notional，正收负付。
Decimal 工作精度 160 位，展示和金额舍入采用 ROUND_HALF_UP。先将应结舍入到分，
再计算差额 = 报送 − 应结。展示用的收益和方差不回代。

|比较|小于|等于|大于|
|---|---|---|---|
|V 与 cap|沿用 V|沿用 V|封顶并报 WARNING / CAP_APPLIED|
|差额绝对值与 tolerance|通过|通过|CRITICAL / SETTLEMENT_CONFLICT|

## 输出

JSON 根对象包含下列全部字段。return_count 为整数，其余数值用无指数、去尾零字符串表示。
Markdown 展示相同核对结果和逐期明细。

- title、policy、disclaimer 为标题、参数状态和辅助核验声明。
- annualizer、strike、cap、notional、tolerance、reported_settlement 为实际采用的输入值。
- fixings 为数组，每项含 date、close、log_return（对数收益）、squared_return（收益平方），首项后两者为 null。
- return_count、sum_squared_returns、uncapped_variance、realized_variance 分别为收益期数、平方和、封顶前年化方差、结算方差。收益、平方、平方和及两种方差展示至多 12 位小数。
- calculated_settlement、difference 为应结和差额。
- alerts 为数组，每项含 level、code、message（中文说明），无预警时为空数组。

仅按给定清单判断缺失，无法识别清单本身的遗漏。日期可跨休市日，每期等权。
不查询行情、不调整公司行动、不推断合约条款或验证报送来源。

## 资源索引

- `engine.py` 离线 CLI，Python 3.10+ 标准库。
- `test_engine.py` 计算边界、输入校验、文档示例与命令行测试。
