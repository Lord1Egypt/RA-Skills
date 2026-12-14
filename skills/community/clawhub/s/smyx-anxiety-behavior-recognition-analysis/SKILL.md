---
name: "smyx-anxiety-behavior-recognition-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Activity pause and resume review | 活动停顿与恢复复核"
description: "Find pauses bracketed by activity in a manually marked recording timeline | 从人工标注的录像时间线中查找活动之间的停顿和恢复"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Activity pause and resume review | 活动停顿与恢复复核

Run with Python 3.11 or later from the installation directory after obtaining explicit approval to read the selected files.

从安装目录使用 Python 3.11 或更高版本运行。读取所选文件前，取得用户本次明确同意。

```sh
python3 -m scripts.smyx_anxiety_behavior_recognition_analysis --input ./activity.csv --min-pause-s 0.5 --consent
```

Use a CSV with columns `start_s,end_s,state`. Mark reviewed windows as `activity`, `pause`, or `unusable`. Order the intervals without overlap. Use a minimum pause duration between 0.1 and 120 seconds.

CSV 表头为 `start_s,end_s,state`。按时间顺序填写互不重叠的区间，标注活动、停顿或画面不可用。最短停顿时间可设为 0.1 至 120 秒。

The output counts a pause only when it directly follows and is followed by visible activity. Consecutive pause marks are merged. An unreviewed interval or unsupported view breaks the sequence. Use the returned timestamps to check the original recording.

只有活动期间出现停顿，且停顿后连续恢复活动，才计入结果。相邻停顿会合并。标注缺口或取景不可用会断开序列。请按时点回看录像。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
