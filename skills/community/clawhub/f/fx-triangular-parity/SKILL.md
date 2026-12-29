---
name: fx-triangular-parity
display_name: "外汇三角交叉报价偏差核验"
version: "1.0.0"
description: "Compare direct and synthetic two-way quotes and value positive gaps in C."
description_zh: "对齐三组外汇买卖报价，核验双向偏差、倒挂及币种衔接，按 A 数量估算正差。"
---
# 外汇三角交叉报价偏差核验

用于同一时点报价复核。仅作辅助核验，须人工复核，不构成最终审计结论或交易建议。
不验证实际币种注册、时间同步或可成交性，未计费用、滑点及成交深度。

## 使用示例

在仓库根目录运行，需 Python 3.10+。将下方输入保存为 quotes.json。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input quotes.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0。启用 `--strict-exit` 后，存在 CRITICAL 退出 2，否则退出 0。
参数或输入无效时退出 1，错误写入标准错误。使用 `-h` 或 `--help` 查看帮助。

```json
{
  "size_a": "100000",
  "ab": {"pair": "AAA/BBB", "bid": "1.10", "ask": "1.101"},
  "bc": {"pair": "BBB/CCC", "bid": "7.20", "ask": "7.201"},
  "ac": {"pair": "AAA/CCC", "bid": "7.93", "ask": "7.94"}
}
```

示例与演示相同。合成买卖价为 7.92 和 7.928301。
两项 gap 依次为 0.001699 和 -0.02，value_c 为 169.90 和 0.00。
触发 DIRECT_BID_GAP，第二条命令退出 2。

## JSON 输入

UTF-8 对象，可带 BOM。示例各层字段全部必填，不接受额外字段或重复键。
ab、bc、ac 为固定报价标识，依次代表 A/B、B/C、A/C。
每条 pair 为两个三位 ASCII 大写字母代码以 / 连接，表示每单位左币对应的右币数量。
bid 为买价，ask 为卖价，size_a 为 A 数量。
所有数值均须为正十进制 JSON 数或同形字符串，整数部分 1 至 30 位，无多余前导零，
可带 1 至 18 位小数。不接受空白、布尔值、指数、非有限数或控制字符。正负零均按零拒绝。

## 规则与边界

判定参数标记为拟议 / PENDING_POLICY_PARAM。无可配置容差。

|核验项|小于|等于|大于|
|---|---|---|---|
|单组 bid 与 ask|通过|通过|CROSSED_QUOTE|
|直接 bid 与合成 ask|无告警|无告警|DIRECT_BID_GAP|
|合成 bid 与直接 ask|无告警|无告警|SYNTHETIC_BID_GAP|

三币须互异且方向和中间币须匹配，否则触发 CURRENCY_MISMATCH。
倒挂或币种冲突时汇总冲突并暂停计算。所有告警均为 CRITICAL。
合成 bid = ab.bid × bc.bid，合成 ask = ab.ask × bc.ask。
按表中后两行顺序取左减右得 gap，保留精确值。
value_c = max(gap, 0) × size_a，以 C 计，仅最终金额按 ROUND_HALF_UP 保留两位。
即使金额显示为 0.00，正价差仍告警。

## JSON 输出

|字段|类型与含义|
|---|---|
|policy、disclaimer|字符串，参数标记和辅助核验声明|
|size_a|规范化数量字符串|
|quotes|对象，ab、bc、ac 各含 pair、bid、ask 字符串|
|synthetic|对象，含 pair、bid、ask 字符串，冲突时为 null|
|checks|两项对象数组，各含 code（方向代码）、label（中文公式）、gap（C/A）、value_c（C），均为字符串，冲突时整个数组为 null|
|alerts|对象数组，每项含 level、code、message 字符串，无告警时为空数组|

除 value_c 外，数值均为去除无意义小数尾零的定点字符串。

## 资源索引

- `engine.py` 离线命令行引擎及内置演示
- `test_engine.py` 标准库单元与命令行测试
