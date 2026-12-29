---
name: csa-variation-margin
display_name: "双向变动保证金追缴复核"
version: "1.0.0"
description: "Review signed variation margin transfers by netting set using decimal arithmetic."
description_zh: "按净额集汇总估值，复核双向阈值、最低划转额和按手取整后的收付金额。"
---
# 双向变动保证金追缴复核

适用于单币种 CSA 估值快照的逐集复算。仅供辅助复核，不构成最终审计结论或划款指令。

## 使用示例

在仓库根目录运行。将下列 JSON 保存为 input.json。

```json
{
  "sets": [
    {
      "set_id": "A",
      "currency": "CNY",
      "marks": [120, "-20.5"],
      "collateral": 12,
      "receive_threshold": 10,
      "post_threshold": 8,
      "minimum": 20,
      "lot_size": 5
    }
  ]
}
```

```text
python -X utf8 scripts/engine.py --input input.json --format json
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例敞口 99.5，目标 89.5，原始缺口 77.5，按 5 取整后收取 80，等级 CRITICAL，参数为拟议 / PENDING_POLICY_PARAM。
第一条命令退出 0，第二条退出 2，第三条退出 0。

- 必选其一，`--demo` 使用内置数据，`--input <path.json>` 读取 UTF-8 文件，`--input -` 读取标准输入。
- `--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
- 有效输入默认退出 0。启用 `--strict-exit` 后仅 CRITICAL 退出 2。无效输入或参数退出 1，错误写入标准错误流。

## 输入

根对象仅含非空数组 `sets`。各项字段如下，禁止重复键及额外字段。

|字段|类型与约束|
|---|---|
|set_id|唯一非空字符串，区分大小写，限 Unicode 字母、数字、下划线、点、短横线|
|currency|三个大写英文字母，整批相同，适用于集内全部金额|
|marks|非空有符号估值金额数组，正值为我方应收|
|collateral|有符号已有担保品，正为已收，负为已付|
|receive_threshold、post_threshold|非负收取、缴付阈值|
|minimum|非负最低划转额，双向共用|
|lot_size|严格为正的每手金额|
|thresholds_confirmed|唯一可选字段，布尔值，默认 false。true 表示输入方已确认本集参数|

金额接受普通十进制 JSON 数字或同格式字符串，整数和小数部分各限 60 位。
仅允许 ASCII 数字、可选前导负号及小数点，整数部分必填，除单个零外不可有前导零。
拒绝布尔值、指数、非有限值及空白。无默认金额，未确认参数统一标注“拟议 / PENDING_POLICY_PARAM”。

## 规则与边界

逐集计算 E = sum(marks)，目标 = max(E − receive_threshold, 0) − max(−E − post_threshold, 0)。
原始缺口 = 目标 − collateral。全程使用 Decimal，不跨集抵销。

|条件|结果|
|---|---|
|E 在闭区间 [−post_threshold, receive_threshold] 内|目标为零，已有担保品仍计入缺口|
|缺口绝对值低于 minimum|调整金额为零|
|缺口绝对值等于或超过 minimum|缺口除以 lot_size，以 ROUND_HALF_UP 取整后乘回 lot_size，恰好半手向远离零方向取整，不再检查 minimum|
|调整金额非零|CRITICAL，提示人工核对收付，不认定违约|
|调整金额为零|参数未确认时 WARNING，已确认时 OK|

## 输出

JSON 根字段为 `title`（标题）、`disclaimer`（辅助声明）、`currency`（币种）、
`level`（取最严重等级 CRITICAL > WARNING > OK）、`sets`（输入顺序）。
每项保留 set_id、collateral、receive_threshold、post_threshold、minimum、lot_size，另含以下字段。

|字段|含义|
|---|---|
|exposure、target、gap、transfer|敞口、目标、原始缺口、最终有符号调整金额|
|direction|正 RECEIVE 收取，负 POST 缴付，零 NONE 无需调整|
|policy|CONFIRMED 或 拟议 / PENDING_POLICY_PARAM|
|level|该集等级|

所有输出金额为普通十进制字符串，去掉小数末尾零，负零统一为 "0"。Markdown 展示追缴与参数两表。
工具不校验币种是否实际发行，不核实协议、行情和确认状态，不换汇，不执行划款。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库命令行引擎。
- `test_engine.py` 提供边界、输入校验及命令行回归测试。
