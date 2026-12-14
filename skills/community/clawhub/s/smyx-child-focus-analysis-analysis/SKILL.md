---
name: "smyx-child-focus-analysis-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Learning Step Sequence Review | 学习步骤与完成时间复核"
description: "Compare marked learning-task steps with the expected read, do and review sequence. | 按阅读、操作和复核三个已标注步骤检查完成顺序及时间。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Learning Step Sequence Review | 学习步骤与完成时间复核

Compare marked learning-task steps with the expected read, do and review sequence.

按阅读、操作和复核三个已标注步骤检查完成顺序及时间。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_child_focus_analysis_analysis --input ./record.csv --consent
```

Input uses the CSV columns `time_s,event` in this order.

CSV 表头按顺序填写 `time_s,event`。

Use start, read_done, activity_done, review_done, pause and resume. Each completed step is reported with its first observed time after the preceding step.

填写已观察到的步骤完成时点。未见步骤、提前标注及时间中断单独报告。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
