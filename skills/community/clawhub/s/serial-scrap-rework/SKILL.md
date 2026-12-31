---
name: serial-scrap-rework
display_name: "返修循环良率与工位负荷"
version: "1.0.0"
description: "Solve expected station visits, repeat loads, yield and scrap for fixed routing shares."
description_zh: "按固定路由测算返修回流、合格与报废出口，定位回访负荷峰值。"
---
# 返修循环良率与工位负荷

适用于固定转移比例下的批次负荷估算。仅供辅助测算，不构成最终审计结论。

## 使用示例

在技能目录执行，将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "stations": [
    {"id":"初检","input":90,"q":[0,1],"pass":0,"scrap":0},
    {"id":"复检","input":0,"q":["0.1",0],"pass":"0.855","scrap":"0.045"}
  ],
  "scrap_limit":"0.05"
}
```

两站各访问 100 次，回访各 10 次。合格 85.5，报废 4.5，报废率 0.05，WARNING，退出 0。
内置演示超限，严格模式退出 2。

--demo 和 --input 路径必选其一。--format 可选 json（默认）或 md。
--strict-exit 仅使 CRITICAL 返回 2。其他有效执行返回 0，输入或参数错误写入标准错误并返回 1。
-h 或 --help 显示帮助。

## 输入

UTF-8 JSON 对象，允许 BOM，拒绝重复键和多余字段。数值可用 JSON 数字或同形字符串，
整数部分最多 30 位，小数最多 18 位，不接受前导零、指数、布尔值、非有限数及负值。负零按零处理。

|字段|含义与边界|
|---|---|
|stations|必填，按路由列顺序排列的 1 至 32 个工位对象|
|stations[].id|必填，唯一且区分大小写，1 至 48 字符，首位为英文字母、ASCII 数字、下划线或汉字（U+4E00 至 U+9FFF），后续字符还允许连字符 `-`|
|stations[].input|必填，该站外部投入量，允许小数，全批合计须大于零|
|stations[].q|必填，长度等于工位数，依次表示从本站到各站的比例，含本站|
|stations[].pass、stations[].scrap|均必填，本站合格退出、报废退出比例|
|scrap_limit|可选，批次报废率上限，默认 0.05，默认和自定义值均为拟议 / PENDING_POLICY_PARAM|

字段名和字符串值均不允许包含控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括经 JSON 转义的控制字符。
所有比例均在闭区间 [0,1]。每行 q 之和加 pass 加 scrap 必须精确等于 1。
拒绝奇异系统，包括无投入的封闭循环。

## 计算与边界

以外部投入行向量 b 和路由矩阵 Q 建立 v(I−Q)=b。对转置方程按列选绝对值最大主元消元。
令 N=(I−Q) 的逆矩阵。首次到达 j 后平均共访问该站 Njj 次，故回访量为 vj−vj/Njj。
正常首次转入不计回访。各站合格及报废量分别为访问量乘对应出口比例。
合计出口与投入在舍入前精确核对，失衡拒绝输出。按未舍入报废率判定。

|报废率与上限|status|严格退出码|
|---|---|---|
|小于|OK|0|
|等于|WARNING|0|
|大于|CRITICAL|2|

## 输出

JSON 顶层字段如下。数值均为普通十进制字符串，投入和上限保留精确值，
计算结果按 ROUND_HALF_UP 保留最多六位小数，去除无意义尾零。各项独立舍入，展示值相加可能有尾差。

|字段|含义|
|---|---|
|title、disclaimer、policy|标题、辅助声明、拟议 / PENDING_POLICY_PARAM|
|scrap_limit、status|采用的报废率上限和判定|
|total_input、good、scrap|总投入、合格总量、报废总量|
|yield_rate、scrap_rate|合格总量、报废总量分别除以总投入|
|balance_gap|投入减合格再减报废|
|peak_revisits、peak_ids|最大回访量及按未舍入回访量确定的并列工位 ID 数组，按输入顺序排列，无回访时为零及空数组|
|stations|工位对象数组，按输入顺序返回 id、input、visits（访问量）、revisits（回访量）、good（合格量）、scrap（报废量）|

Markdown 展示同一结果。峰值摘要和工位表均用行内代码原样显示每个工位 ID（如 `__A__`），并列工位用顿号分隔。无回访时摘要显示“回访峰值 0，工位 无。”。

模型假定每次到站的路由与历史无关。期望量可为小数，未考虑工时、排队、产能及返修次数上限。

## 资源索引

- engine.py 提供离线计算与命令行报告。
- test_engine.py 使用标准库在当前进程内验证计算和命令行行为，不启动子进程。
