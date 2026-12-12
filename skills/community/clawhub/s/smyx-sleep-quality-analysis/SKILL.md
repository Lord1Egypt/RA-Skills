---
name: "sleep-quality-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Recorded Rest Diary | 休息日记时长复核"
description: "Summarize time in bed, logged wake periods and observed rest durations from a diary. | 汇总休息日记中的在床时间、记录到的清醒区间和由此计算的休息时间。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Recorded Rest Diary | 休息日记时长复核

Summarize time in bed, logged wake periods and observed rest durations from a diary.

汇总休息日记中的在床时间、记录到的清醒区间和由此计算的休息时间。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.sleep_quality_analysis --input ./record.csv --consent
```

Input uses the CSV columns `date,in_bed_min,awake_in_bed_min,awake_periods` in this order.

CSV 表头按顺序填写 `date,in_bed_min,awake_in_bed_min,awake_periods`。

同一晚只录入一行。时长采用用户明确记录的分钟数，清醒次数来自同一份记录。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
