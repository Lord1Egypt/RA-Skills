---
name: "smyx-child-nightmare-rollover-detection-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Nighttime position change log | 夜间体位变化复核"
description: "Summarize confirmed nighttime position changes and their timestamps from a manually reviewed state log. | 汇总人工确认的夜间体位变化次数及时间点。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Nighttime position change log | 夜间体位变化复核

Summarize confirmed nighttime position changes and their timestamps from a manually reviewed state log.

汇总人工确认的夜间体位变化次数及时间点。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_child_nightmare_rollover_detection_analysis --input ./record.csv --consent
```

Input uses the CSV columns `start_s,end_s,state` in this order.

CSV 表头按顺序填写 `start_s,end_s,state`。

Use back, left, right, stomach and obscured for directly observed states. Gaps and obscured intervals break a transition.

请只填写看清的体位。遮挡和缺失时间单独计入。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
