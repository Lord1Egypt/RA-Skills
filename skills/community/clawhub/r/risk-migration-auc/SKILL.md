---
name: risk-migration-auc
display_name: "信用评级违约排序效力核算"
version: "1.0.0"
description: "Compute tied-pair AUC and accuracy ratio from ordered credit grades."
description_zh: "按评级汇总违约与未违约样本，核算排序效力并检查拟议下限。"
---
# 信用评级违约排序效力核算

适用于已有同一观察期、同一违约口径的分级计数，需要检验风险排序或复核边界的场景。
仅作辅助核算，不构成最终审计结论或授信建议。无法验证输入顺序、样本独立性、口径或评级校准情况。

## 使用示例

在本目录使用 Python 3.10+。将下列 UTF-8 JSON 保存为 `input.json`（可带 BOM）。

```json
{
  "grades": [
    {"id": "低", "defaults": 1, "survivors": 3},
    {"id": "高", "defaults": "3.00", "survivors": 1}
  ],
  "min_auc": "0.70"
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

首例正确 9 对，同级 6 对，总计 16 对，AUC 为 0.750000，AR 为 0.500000，状态 OK。
内置演示低于拟议下限 0.80，后两条命令分别返回 0 和 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 可选。`-h` 或 `--help` 显示帮助。参数、文件或数据无效返回 1，仅向标准错误输出带 `[ERROR]` 前缀的错误信息，不输出报告或回溯。

## 输入约束

对象禁止重复键、额外字段。除 min_auc 外均必填。

|位置|字段|规则|
|---|---|---|
|根对象|grades|非空对象数组，风险从低到高，以数组位置为准，不按名称重排|
|根对象|min_auc|闭区间 [0,1]，默认 0.5，默认及自定义均为拟议 / PENDING_POLICY_PARAM|
|每级|id|区分大小写的唯一非空字符串，无首尾空白、C0、DEL、C1、行或段分隔符、孤立代理码位|
|每级|defaults、survivors|违约、未违约非负整数，允许空等级，两类各自总数必须大于零|

数值接受 JSON 数字或匹配 `-?[0-9]+(\.[0-9]+)?` 的字符串。允许整数等值小数和负零。
JSON 数字和数字字符串均拒绝科学计数法（`e` 或 `E`）。拒绝布尔值、非有限值和带空白的数字字符串。
对解码后的 id 检查控制字符，包括 U+0000–U+001F、U+007F–U+009F，即使使用 JSON 转义也拒绝。

## 规则与输出

每级正确配对为本级违约数乘此前各级未违约数之和，同级配对为本级两数之积。
记两列合计为 W 和 T，跨类总对数 N 为两类总人数之积。
AUC = (W + T/2) / N，AR = 2 × AUC − 1。以 2W + T 与 2N × min_auc 精确比较。
两项指标独立按 ROUND_HALF_UP 保留六位，舍入后的零不带负号。

核算在局部 Decimal 上下文中按输入位数设置精度，指数范围使用当前实现的 `MIN_EMIN` 至 `MAX_EMAX`。
例如，AUC 为零且下限为小数点后 1,000,100 个零再接 1 时，状态为 CRITICAL。
单级两类计数均为 10 的 500,000 次方时，总对数为 10 的 1,000,000 次方，AUC 为 0.500000，AR 为 0.000000，默认下限下为 WARNING。
超长输入仍受 Decimal 实现和可用内存限制。

|未舍入 AUC 与拟议下限|status|普通退出码|严格退出码|
|---|---|---|---|
|小于|CRITICAL|0|2|
|等于|WARNING|0|0|
|大于|OK|0|0|

JSON 输出为对象，除 grades 外所有字段值均为字符串，计数使用无小数位的十进制字符串。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议 / PENDING_POLICY_PARAM、辅助核算声明|
|min_auc、status|实际采用的下限（普通十进制字符串，零统一为 `"0"`）与比较状态|
|grades|原顺序明细数组，每项含 id、defaults、survivors、correct_pairs、tied_pairs|
|defaults、survivors|违约与未违约总数|
|correct_pairs、tied_pairs、total_pairs|W、T（折半前）、N|
|auc、accuracy_ratio|AUC 与 AR，范围分别为 [0,1] 和 [-1,1]|

## 资源索引

- `engine.py` 提供离线核算及中文 Markdown、JSON 报告。
- `test_engine.py` 在进程内验证核算、脚本入口和退出码，使用内存模拟输入文件，无需临时文件或子进程。
