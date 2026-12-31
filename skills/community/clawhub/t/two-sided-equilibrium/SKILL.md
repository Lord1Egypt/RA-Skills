---
name: two-sided-equilibrium
display_name: "双边平台交叉网络均衡"
version: "1.0.0"
description: "Solve linear buyer and seller participation, compare fee receipts and flag negative populations."
description_zh: "对比不同收费与交叉效应下的双边均衡规模和费用收入，识别负规模场景。"
---
# 双边平台交叉网络均衡

适用于双边平台在同一周期、币种和规模口径下进行收费方案试算。
参数与未确认阈值均为拟议 / PENDING_POLICY_PARAM。仅供辅助测算，不构成最终审计结论或定价建议。

## 使用示例

在仓库根目录运行，第三条命令使用下方示例保存的 case.json。

~~~bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
~~~

必须二选一指定 --demo 或 --input 路径，--input - 从标准输入读取 UTF-8 JSON，允许 BOM。
--format 可选 json 或 md，默认 md。--strict-exit 开启后有 CRITICAL 返回 2，否则成功返回 0。
演示含负规模，前两条命令分别返回 0、2。参数、文件或数据错误写入标准错误并返回 1。-h 或 --help 显示帮助。

~~~json
{
  "scenarios": [
    {
      "id": "独立", "buyer_intercept": 10, "seller_intercept": 8,
      "a": 0, "b": 0, "buyer_sensitivity": 1, "seller_sensitivity": 1,
      "buyer_fee": 2, "seller_fee": 3
    },
    {
      "id": "联动", "buyer_intercept": 10, "seller_intercept": 8,
      "a": "0.5", "b": 0.25, "buyer_sensitivity": 1, "seller_sensitivity": 1,
      "buyer_fee": 2, "seller_fee": 3
    }
  ]
}
~~~

示例返回 0。独立场景买卖规模为 8、5，费用收入 31.00 元。联动场景为 12、8，收入 48.00 元，单独居首。

## 输入约定

顶层对象仅含非空数组 scenarios。每个对象须且仅须包含以下字段，禁止重复键。

|字段|含义与边界|
|---|---|
|id|唯一且区分大小写的字符串，1 至 64 个 Unicode 字母、数字、下划线、点或短横线|
|buyer_intercept、seller_intercept|买卖方原始规模截距，均非负|
|a、b|卖方对买方、买方对卖方的交叉效应，允许负值|
|buyer_sensitivity、seller_sensitivity|每增加一元费用减少的对应方规模，均非负|
|buyer_fee、seller_fee|每名参与者在该周期支付的费用（元），均非负|

数值为普通十进制 JSON 数字或字符串，整数部分 1 至 30 位，可附 1 至 18 位小数。
只接受 ASCII 数字和可选前置负号、小数点。禁止布尔值、非有限数、指数、空白与控制字符。负零归零。

## 计算与边界

令 f、g 为买卖方费用。u = buyer_intercept − buyer_sensitivity × f，
v = seller_intercept − seller_sensitivity × g。联立 B = u + aS 与 S = v + bB，
得 B = (u + av)/(1 − ab)，S = (v + bu)/(1 − ab)。费用收入为 fB + gS。

|条件|处理|
|---|---|
|ab < 1|按正分母求解|
|ab = 1 或 ab > 1|整批拒绝|
|B 或 S < 0|逐侧 CRITICAL，保留代数结果，排除该场景|
|B、S 均 ≥ 0|含零仍参与比较，净截距为负本身不触发预警|

使用 Decimal，按分子符号判负、交叉相乘比较收入，不使用展示值判断。
展示用 ROUND_HALF_UP 保留两位小数，规模和净截距省略尾零。微小负值可能显示为 0。
模型只求静态代数解，不验证动态收敛，不截断负规模，不估计成本或利润。

## JSON 输出

顶层对象含以下字段。

- title、policy、disclaimer 为标题、拟议参数标记、辅助工具声明字符串。
- scenarios 按输入顺序列出对象。id 为原标识，u、v 为净截距，buyers、sellers 为均衡规模，fee_receipts 为费用收入（元）。数值均为十进制字符串，feasible 为可行性布尔值。
- highest_receipt_ids 为收入最高的可行场景标识数组，并列时按输入顺序全部保留，无可行项时为空。
- alerts 为预警对象数组，无预警时为空。每项含字符串 id、level（CRITICAL）、code（NEGATIVE_BUYERS 或 NEGATIVE_SELLERS）及中文 message。

## 资源索引

- engine.py 提供 Python 3.10+ 标准库命令行引擎与脱敏演示。
- test_engine.py 提供单元测试、文档样例与进程退出码验证。
- SKILL.md 说明输入输出、计算规则及限制。
