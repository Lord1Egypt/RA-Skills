---
name: "infant-sleep-monitoring-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Infant Sleep Diary Intervals | 婴儿睡眠日志时段复核"
description: "Summarize caregiver-recorded awake, asleep and unobserved time within a supplied review window. | 基于照护者填写的记录，汇总指定观察窗内的清醒、睡眠和未观察时长。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Infant Sleep Diary Intervals | 婴儿睡眠日志时段复核

Summarize caregiver-recorded awake, asleep and unobserved time within a supplied review window.

基于照护者填写的记录，汇总指定观察窗内的清醒、睡眠和未观察时长。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.infant_sleep_monitoring_analysis --input ./record.csv --consent --window-seconds 3600
```

Input uses the CSV columns `start_s,end_s,state` in this order.

CSV 表头按顺序填写 `start_s,end_s,state`。

state 为 asleep、awake 或 unobserved。输入照护者核对的时间段与总观察时长，未记录的间隙计为缺失。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
