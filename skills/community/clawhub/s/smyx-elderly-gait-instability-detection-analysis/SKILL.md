---
name: "smyx-elderly-gait-instability-detection-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Recorded Step Cadence Review | 已核对步行动作节奏复核"
description: "Compute cadence and typical step interval from reviewed timestamps. | 从已核对的脚落地时点计算步行节奏和步间隔。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Recorded Step Cadence Review | 已核对步行动作节奏复核

Compute cadence and typical step interval from reviewed timestamps.

从已核对的脚落地时点计算步行节奏和步间隔。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_elderly_gait_instability_detection_analysis --input ./record.csv --consent
```

Input uses the CSV columns `elapsed_s` in this order.

CSV 表头按顺序填写 `elapsed_s`。

填写同一连续片段的至少三个实际落脚时点，可另提供首末落脚间实测距离。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
