---
name: spc-hotelling-t2
display_name: "多变量过程联合偏移监测"
version: "1.0.0"
description: "Monitor paired readings against a supplied covariance matrix and rank strict T² exceedances."
description_zh: "按给定均值、方差、协方差与控制限筛查成对读数，按超限量安排复核顺序。"
---
# 多变量过程联合偏移监测

适用于已有双指标基线的过程巡检。仅作过程监测辅助工具，不作为最终审核或放行依据。
控制限一律标为“拟议 / PENDING_POLICY_PARAM”。使用前需自行确认基线、量纲和控制限。
本工具不估计参数、不校准误报率，也不推断偏移原因。

## 使用示例

在技能目录下用 Python 3.10+ 运行。将以下内容保存为 `input.json`。

```json
{
  "mean_x": 10, "mean_y": "20.0",
  "a": 2, "b": 2, "c": 1, "control_limit": 2,
  "samples": [
    {"sample_id": "A", "reading_x": 10, "reading_y": 20},
    {"sample_id": "B", "reading_x": 12, "reading_y": 21},
    {"sample_id": "C", "reading_x": 13, "reading_y": 20}
  ]
}
```

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

示例文件的行列式为 3，A、B、C 的 T² 依次为 0、2、6。只有 C 超限，超限量为 4，排名数组为 `["C"]`。
`--demo` 和 `--input 路径` 必选其一。`--format` 可选 json 或 md，默认 md。
有效输入默认退出 0。启用 `--strict-exit` 后有 CRITICAL 退出 2，否则退出 0。
输入或参数无效时向标准错误输出提示并退出 1。`-h` 或 `--help` 查看帮助。

## 输入约束

UTF-8 JSON 对象，允许 BOM。示例中两层对象的字段均必填，拒绝重复键或额外字段。

- `mean_x`、`mean_y` 为参考均值，`a`、`b` 分别是对应的正方差，`c` 为有符号协方差。
- `control_limit` 为非负控制限。`samples` 是非空数组，每项包含唯一的 `sample_id` 及成对读数 `reading_x`、`reading_y`。
- ID 为区分大小写的非空字符串，禁止首尾空白、C0、DEL、C1、行分隔符、段分隔符和孤立代理码位。
- 数值接受 JSON 数字或普通十进制字符串，整数部分必填，可带前置负号和小数部分，各部分限 1 至 64 位 ASCII 数字。拒绝空白、布尔值、非有限数及指数写法。负零统一为零。

## 计算与边界

x = reading_x − mean_x，y = reading_y − mean_y，D = ab − c²。
T² = (bx² − 2cxy + ay²) / D。超限量取 T² 减控制限与零的较大值。

|条件|处理|
|---|---|
|a、b 或 D 任一 ≤ 0|输入无效|
|T² < 控制限|OK|
|T² = 控制限|OK|
|T² > 控制限|CRITICAL，参与排名|

判定和排序使用未舍入的分子与控制限乘 D 的差。超限量降序，同值按 ID 的 Unicode 码点升序。
仅 T² 和超限量按 ROUND_HALF_UP 最多显示六位小数。微小超限可能显示为 0，应以状态为准。

## 输出字段

JSON 根对象含以下字段。所有十进制结果均为去尾零的普通十进制字符串。

- `policy` 与 `disclaimer` 为控制限标记和辅助工具声明，`control_limit` 与 `determinant` 为控制限和 D。
- `sample_count` 与 `critical_count` 为整数，分别统计全部样本和超限样本。
- `results` 按输入顺序列出对象。每项含 `sample_id`、中心化值 `x` 和 `y`、统计量 `t2`、超限量 `excess`、状态字符串 `level`。
- `ranking` 为超限 ID 字符串数组，无超限时为空。Markdown 在明细表中显示从 1 起的名次。

## 资源索引

- `engine.py` 提供计算、校验和命令行报告。
- `test_engine.py` 包含边界、输入、文档示例与命令行回归测试。
