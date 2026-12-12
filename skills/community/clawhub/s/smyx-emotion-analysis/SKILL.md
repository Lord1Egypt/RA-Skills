---
name: "emotion-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Personal mood diary review | 本人心情日记复核"
description: "Summarize a person’s voluntary diary labels by day, including gaps in the selected date range | 按天汇总本人主动填写的心情标签，并标出所选日期范围内没有记录的日期"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Personal mood diary review | 本人心情日记复核

Summarize a person’s voluntary diary labels by day, including gaps in the selected date range

按天汇总本人主动填写的心情标签，并标出所选日期范围内没有记录的日期

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.emotion_analysis --input ./record.csv --consent --from-date 2026-12-01 --to-date 2026-12-04
```

Input uses the CSV columns `date,label` in this order.

CSV 表头按顺序填写 `date,label`。

Choose a date range covering up to 31 days. Use one of `calm`, `pleasant`, `neutral`, `tense`, `low` and `other` for each voluntary entry. Multiple entries on a day are counted separately. The report echoes only the dates and selected label counts.

指定最多 31 天的日期范围。每条自填记录选一个上列标签。同一天多次记录分别计数。结果只包含日期、标签计数及未记录日期。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
