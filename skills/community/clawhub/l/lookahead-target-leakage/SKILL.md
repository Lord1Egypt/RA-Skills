---
name: lookahead-target-leakage
display_name: "训练特征时点穿越排查"
version: "1.0.0"
description: "Check offline supervised features against prediction cutoffs, held-out folds and label maturity."
description_zh: "离线检查训练特征的观测、发布、编码成员和标签成熟时点，统计污染行比例。"
---
# 训练特征时点穿越排查

适用于监督学习训练前复核、历史回放和折外目标编码检查。仅作离线辅助排查，不构成最终审计结论，须由专业人员复核。
所有规则与阈值（包括默认值）均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在本技能目录使用 Python 3.10+。将下例保存为 UTF-8 文件 `input.json`，可带 UTF-8 BOM。

```json
{
  "min_lead_seconds": 60,
  "labels": [
    {"id":"L1","fold":"B","mature_at":"2025-02-01T10:00:01Z"}
  ],
  "rows": [
    {
      "id":"R1","fold":"A","cutoff":"2025-02-01T10:00:00Z",
      "features":[
        {"id":"访问量","observed_at":"2025-02-01T09:00:00Z","published_at":"2025-02-01T09:59:00Z"},
        {"id":"转化编码","observed_at":"2025-02-01T09:00:00Z","published_at":"2025-02-01T09:30:00Z","members":["L1"]}
      ]
    }
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

首条命令返回 2，污染率为 100.00%，转化编码命中 IMMATURE，最早可用时间为 2025-02-01T10:00:01Z。
生成报告时，`--demo` 与 `--input 文件` 必选其一。可选 `--format json|md`，默认 md。单独使用 `-h` 或 `--help` 输出帮助并返回 0。

|结果|默认退出码|`--strict-exit` 退出码|输出|
|---|---:|---:|---|
|通过或仅有 WARN|0|0|标准输出为完整报告|
|至少一项 CRITICAL|0|2|标准输出为完整报告|
|同一样本折声明冲突或同一特征跨行编码类型冲突|1|2|标准输出为空，标准错误以 `[ERROR] 值冲突` 开头|
|参数错误、文件读取失败或输入无效|1|1|标准输出为空，标准错误以 `[ERROR]` 开头|

输入无效优先于值冲突。输入其余部分有效时，按行及行内特征顺序报告首个值冲突，每行先检查折声明。两种报告格式的退出规则相同。

## JSON 输入

只允许下列字段，除注明可选外均必填。所有数组非空，对象键不得重复。
字符串中禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括经 JSON 转义写入的字符。
标识符区分大小写，限 1 至 64 个英文字母、数字、基本汉字（U+4E00 至 U+9FFF）、下划线、点或短横线。
时间均为有效 UTC 整秒字符串 `YYYY-MM-DDTHH:MM:SSZ`。

|位置|字段与约束|
|---|---|
|根对象|rows 行数组，labels 可选标签数组，min_lead_seconds 可选预警提前秒数，默认 0|
|rows[]|id 唯一行标识符，fold 当前留出折标识符，cutoff 预测截止时间，features 特征数组|
|features[]|id 行内唯一特征标识符，observed_at 观测时间，published_at 原始数据发布时间，可选 members 标签 ID 数组|
|labels[]|id 唯一标签样本标识符，fold 样本所属折标识符，mature_at 标签成熟时间|

members 存在表示目标编码，成员不得重复且必须在 labels 中声明。同一特征跨行编码类型须一致。
标签与行共用样本编号，若同 ID 则折须一致。不同样本可以同折。每行留出一个完整折。
min_lead_seconds 接受非负整数值的普通十进制数或同形字符串，可带全零小数部分，负零归零。
不接受布尔值、指数、非有限值、前导加号、多余前导零及空白。

## 判定边界

|条件|处理|
|---|---|
|同一 ID 的行与标签声明不同折|值冲突，即使特征未引用该标签也检查|
|同一特征 ID 在部分行有 members、部分行无 members|值冲突，与行顺序无关|
|发布时间早于观测|输入无效，相等允许|
|观测、发布分别与截止比较|晚于分别报 OBSERVED_LATE、PUBLISHED_LATE，早于或等于通过|
|成员折等于留出折|HELD_OUT，包括自身和同折其他样本|
|成员标签成熟晚于截止|IMMATURE，早于或等于通过|
|该特征值无上述严重风险，截止减可用时间小于预警提前秒数|SHORT_LEAD（WARN），相等或更大通过|

OBSERVED_LATE、PUBLISHED_LATE、HELD_OUT 和 IMMATURE 均为 CRITICAL，可同时命中。假定编码在预测时按需生成，逐值最早可用时间取发布时间与全部成员成熟时间的最大值。
含留出折成员时须重算，时间为 null。特征汇总给出所覆盖行全部可用的最早时间，取逐值最大值，任一须重算则为 null。
任何 CRITICAL 使该行污染，同一行只计一次。全局分母为全部行数，单特征分母为其覆盖行数。
百分数用 Decimal 和 ROUND_HALF_UP 保留两位。预警不改变可用时间和污染率。

## JSON 输出

|位置|字段|
|---|---|
|根对象|title 标题、policy 规则标记、disclaimer 复核声明、min_lead_seconds 规范整数字符串、summary 汇总对象、features 特征数组、details 明细数组|
|summary|rows 行数、contaminated_rows 污染行数（均为整数）、contaminated_pct 百分数字符串（不含百分号）|
|features[]|feature_id、earliest_usable_at 及与 summary 同名的三个统计字段|
|details[]|row_id、feature_id、cutoff、earliest_usable_at、alerts 告警数组（通过时为空）|
|alerts[]|level（CRITICAL 或 WARN）、code、member（涉事标签 ID 或 null）、message 中文说明|

特征按首次出现排序，明细按输入顺序。earliest_usable_at 为 UTC 时间字符串或 null。

## Markdown 输出

报告包含污染行统计、特征汇总和逐行排查。行 ID、特征 ID 和告警中的成员 ID 均使用行内代码，保留下划线等原始字符。例如 `F` 与 `_F_` 显示为两个不同的标识符。可用时间为 null 时显示“须重算”，无告警时显示“通过”。

## 局限

只检查提供的记录，无法验证成员清单完整性、时间来源及实际编码计算耗时，也不推断未声明的标签依赖。

## 资源索引

- `engine.py` 离线命令行引擎，支持 `-h` 或 `--help`。
- `test_engine.py` 标准库单元测试与 CLI 回归检查。在本目录运行 `python -X utf8 -B -m unittest test_engine`。测试在当前进程调用 CLI，使用内存模拟输入文件并捕获输出，不启动子进程或创建临时文件。
