---
name: "smyx-driver-blink-fatigue-detection-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Reviewed Eye Closure Timing | 眼睑闭合次数与时长核验"
description: "Compute duration and counts from fully observed, annotated eye-closure intervals. | 按已标注的闭合区间与连续观察时长计算次数和闭合时间。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Reviewed Eye Closure Timing | 眼睑闭合次数与时长核验

Compute duration and counts from fully observed, annotated eye-closure intervals.

按已标注的闭合区间与连续观察时长计算次数和闭合时间。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_driver_blink_fatigue_detection_analysis --input ./record.csv --consent --fully-observed-s 60
```

Input uses the CSV columns `start_s,end_s` in this order.

CSV 表头按顺序填写 `start_s,end_s`。

用同一时间基准和连续覆盖时长。连续观察期没有完整闭合事件时只填写表头。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
