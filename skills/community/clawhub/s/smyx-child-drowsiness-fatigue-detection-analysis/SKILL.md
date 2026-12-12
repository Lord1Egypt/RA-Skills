---
name: "smyx-child-drowsiness-fatigue-detection-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Eyelid observation timeline | 眼睑观察时间线"
description: "Summarize user-reviewed eyelid observations into supported closed intervals and gaps. | 根据人工确认的眼睑状态整理闭合时间段及观察缺口。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Eyelid observation timeline | 眼睑观察时间线

Summarize user-reviewed eyelid observations into supported closed intervals and gaps.

根据人工确认的眼睑状态整理闭合时间段及观察缺口。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_child_drowsiness_fatigue_detection_analysis --input ./record.csv --consent --max-gap-s 0.3
```

Input uses the CSV columns `time_s,state` in this order.

CSV 表头按顺序填写 `time_s,state`。

Mark each visible observation as open or closed. Use obscured when the eyelid is hidden. Both neighboring records must be closed and within the gap limit to contribute to a reported interval. These measurements support annotation review. 标为 open、closed 或 obscured，每次只记录可见现象。只汇总间隔未超过上限、且相邻两条都标为 closed 的区间。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
