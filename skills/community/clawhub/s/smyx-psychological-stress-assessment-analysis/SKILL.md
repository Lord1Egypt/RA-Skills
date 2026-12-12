---
name: "psychological-stress-assessment-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Self-reported score trend review | 自评压力记录趋势复核"
description: "Compare already recorded self-check scores over time using the same scale and known bounds. | 在量表及取值范围一致时复核已记录的自评得分和变化。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Self-reported score trend review | 自评压力记录趋势复核

Compare already recorded self-check scores over time using the same scale and known bounds.

在量表及取值范围一致时复核已记录的自评得分和变化。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.psychological_stress_assessment_analysis --input ./record.csv --consent --scale-min 0 --scale-max 100
```

Input uses the CSV columns `time_h,score` in this order.

CSV 表头按顺序填写 `time_h,score`。

Use one person’s authorized scores from the same measurement scale, with time in hours. Supply the two bounds using the known limits of that scale. The output describes the observed score changes. 仅输入本人同意的同一量表记录，输出首末、变化量及样本数。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
