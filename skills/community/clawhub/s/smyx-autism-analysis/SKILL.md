---
name: "autism-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Repeated movement observation log | 重复动作观察记录"
description: "Summarize manually counted repetitions by timestamp and observation context | 按时间段和场景汇总人工标注的重复动作次数"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Repeated movement observation log | 重复动作观察记录

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected file.

从安装目录使用 Python 3.11 或更高版本运行。读取所选文件前取得用户本次明确同意。

```sh
python3 -m scripts.autism_analysis --input ./counts.csv --consent
```

Use a CSV with columns `start_s,end_s,context,repetitions`. Record ordered, non-overlapping windows of at least one second each. Assign each window to `structured_activity`, `free_activity` or `transition` and enter a whole number of visible repetitions. Use zero only for a reviewed window with no repetitions.

CSV 表头为 `start_s,end_s,context,repetitions`。按时间顺序填写不重叠、每段至少一秒的区间，选择结构化活动、自由活动或过渡场景的上列标签，并填写人工确认的整数次数。已复核且无重复动作的区间填零。

Output includes totals and rates for reviewed time and each observed context. Gaps in the input remain unreviewed.

输出包括已复核时段的总次数和按场景统计的次数及频率。缺少记录的间隔保留为未复核。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
