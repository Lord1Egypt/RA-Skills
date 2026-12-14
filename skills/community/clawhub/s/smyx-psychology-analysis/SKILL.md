---
name: "psychology-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Activity and interaction clip log | 日常活动和互动片段记录"
description: "Summarize a reviewer’s timestamps for visible activity, pauses and interaction | 汇总人工标注的可见活动、停留和互动片段"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Activity and interaction clip log | 日常活动和互动片段记录

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected file.

从安装目录使用 Python 3.11 或更高版本运行。读取所选文件前取得用户本次明确同意。

```sh
python3 -m scripts.psychology_analysis --input ./observations.csv --consent --clip-seconds 18
```

Use a CSV with columns `start_s,end_s,state`. Label each reviewed interval as `activity`, `pause`, `interaction` or `unusable`. Enter the full clip length in seconds. Mark intervals in chronological order and give each interval one label. Choose interaction when the same interval includes activity and visible interaction.

CSV 表头为 `start_s,end_s,state`。填写片段总秒数，按时间为已复核区间标注活动、停留、互动或画面不可用的上列标签。每段选一个标签，活动和可见互动同时发生时标记为互动。

The output includes a timeline and duration totals. Unlabeled time, including before the first and after the last label, is reported as unreviewed.

结果包含时间线和各类时长。首条标注之前、末条标注之后及中间的空白都计入未复核时长。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
