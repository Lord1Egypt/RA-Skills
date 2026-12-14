---
name: "smyx-dementia-confusion-orientation-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Date, time and place note review | 日期时间和地点记录复核"
description: "Compare an authorized care note with known dates, times and places, with separate markers for mismatches and blank entries | 将获得授权的陪护记录与已确认日期、时间和地点核对，并标记差异、空缺以及格式错误"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Date, time and place note review | 日期时间和地点记录复核

Compare an authorized care note with known dates, times and places, with separate markers for mismatches and blank entries

将获得授权的陪护记录与已确认日期、时间和地点核对，并标记差异、空缺以及格式错误

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_dementia_confusion_orientation_analysis --input ./record.csv --consent
```

Input uses the CSV columns `field,expected,recorded` in this order.

CSV 表头按顺序填写 `field,expected,recorded`。

Enter `date`, `time` or `place` in `field`. Use ISO dates or full Chinese calendar dates and 24-hour time in the same timezone. For a place, list verified alternative spellings separated by `|`. An omitted answer stays unrecorded. Use the CSV row number to review the original note privately. The result contains row states and counts.

把已确认的事实填入 expected，把实际记录填入 recorded，日期用 ISO 或完整中文日期，时间统一时区并使用 24 小时制。地点可用竖线分隔多个已确认别名。按返回行号复核原记录，输出只列字段、行状态和计数。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
