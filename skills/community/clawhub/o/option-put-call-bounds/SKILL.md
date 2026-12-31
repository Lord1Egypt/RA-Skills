---
name: option-put-call-bounds
display_name: "欧式期权平价价差核验"
version: "1.0.0"
description: "Check executable European put-call parity gaps after dividends and fees."
description_zh: "核对同到期日、同行权价的欧式期权与现货双边报价，提示扣费后的正价差。"
---
# 欧式期权平价价差核验

用于复核同一标的、同一时点、相同计价单位的欧式看涨与看跌期权及现货报价。
仅作辅助核验，不构成最终审计结论或投资建议，不保证成交。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input quotes.json --format json
```

必须二选一使用 `--demo` 或 `--input <路径>`。仅 `--input -` 读取标准输入。`--input ./-` 和指向名为 `-` 的文件的绝对路径均读取文件，读取失败时返回 1，不回退到标准输入。
`--format json|md` 默认 md。有效输入默认返回 0，启用 `--strict-exit` 时任一 CRITICAL 返回 2，其余返回 0。
参数或输入错误向标准错误流报告并返回 1，整批不出报告。演示 A 正常，B、C 分别触发两个方向的告警。

以下为 quotes.json 的完整内容。

```json
{
  "quotes": [{
    "id": "B",
    "call": {"bid": 5, "ask": "5.2", "strike": 100, "expiry": "2030-06-21"},
    "put": {"bid": 4, "ask": "4.2", "strike": 100, "expiry": "2030-06-21"},
    "spot": {"bid": 100, "ask": "100.2"},
    "d": "0.99",
    "dividend_pv": 1,
    "fees": "0.1"
  }]
}
```

示例合成买价为 99.8000，预付现货卖价为 99.2000。卖合成、买现货扣费后为 0.5000，反向为 -1.3000。

## 输入与边界

UTF-8 JSON（可带 BOM），顶层仅含非空数组 `quotes`。每项严格使用示例全部字段，拒绝重复键和额外字段。
数值可为 JSON 数字或相同写法的字符串，整数部分 1 至 30 位，小数部分如有则 1 至 18 位。
仅接受普通 ASCII 十进制，无多余前导零、空白、正号或指数，负零归零。拒绝布尔值、非有限值、控制字符及行段分隔符。

|字段或判据|合法边界及处理|
|---|---|
|id|批内唯一，区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|call、put|各含 bid、ask、strike、expiry。行权价 K > 0 且数值相等，到期日为相同有效 YYYY-MM-DD 字符串|
|spot|仅含 bid、ask，现货 bid > 0|
|三组 bid、ask|0 ≤ bid ≤ ask，允许相等，倒挂报错|
|d|折现因子 > 0，允许大于 1|
|dividend_pv|到期前股息现值，0 至现货 bid，含两端|
|fees|每单位组合总费用 ≥ 0，两个方向各自计算时均扣一次|
|净差 < 0 或 = 0|不告警|
|净差 > 0|CRITICAL，阈值 0 为拟议 / PENDING_POLICY_PARAM|

## 计算和输出

JSON 根字段为 `title`、`policy`（拟议 / PENDING_POLICY_PARAM）、`threshold`（字符串 "0"）、`disclaimer` 及两个数组。
`results` 按输入顺序逐项返回 id、expiry、strike、d、dividend_pv、fees 和下表字段。C、P、S 分别代表看涨、看跌、现货。

|字段|每单位计算式|
|---|---|
|kd|K × d|
|synthetic_bid|C.bid − P.ask + kd|
|synthetic_ask|C.ask − P.bid + kd|
|prepaid_spot_bid、prepaid_spot_ask|S.bid、S.ask 各减 dividend_pv|
|sell_synthetic|synthetic_bid − prepaid_spot_ask − fees|
|sell_spot|prepaid_spot_bid − synthetic_ask − fees|

`alerts` 仅列正净差，无则为空数组。每项含 id、level（CRITICAL）、direction（sell_synthetic 或 sell_spot）、gap、exact_gap。
所有输出数值为普通十进制字符串。判定用精确值，上表字段及 gap 在输出时按 ROUND_HALF_UP 保留四位，其他数值及 exact_gap 去掉小数末尾零。
Markdown 按同一口径列示告警与逐项明细。

调用前自行确认欧式属性、标的、报价同步性、合约乘数及费用覆盖范围。工具不校验市场深度、借券条件、资金可得性或实际成交。

## 资源索引

- `engine.py` 负责输入校验、计算及报告。
- `test_engine.py` 提供边界、命令行及示例回归测试。
