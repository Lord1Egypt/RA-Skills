---
name: "smyx-commuter-fatigue-care-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Commute timing and break review | 通勤时段与休息记录复核"
description: "Summarize logged travel, transfers and breaks, and flag travel spans that reach a user-selected review duration. | 核对已记录的出行、换乘和休息时段，标出达到自定义复核时长的连续出行。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Commute timing and break review | 通勤时段与休息记录复核

Summarize logged travel, transfers and breaks, and flag travel spans that reach a user-selected review duration.

核对已记录的出行、换乘和休息时段，标出达到自定义复核时长的连续出行。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_commuter_fatigue_care_analysis --input ./record.csv --consent --review-after-min 45
```

Input uses the CSV columns `start_s,end_s,state` in this order.

CSV 表头按顺序填写 `start_s,end_s,state`。

Use elapsed seconds and label the selected intervals travel, transfer or break. Use the threshold only as a review preference. Logged gaps remain visible. 通勤、换乘和休息分别标记；超过自定时长的连续出行单独列出。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
