---
name: smyx-anxiety-behavior-recognition-analysis
version: 1.2.1
license: MIT-0
displayName: Activity pause and resume review | 活动停顿与恢复复核
description: Find pauses bracketed by activity in a manually marked recording timeline | 从人工标注的录像时间线中查找活动之间的停顿和恢复
metadata:
  processing-mode: signed-openapi-review
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins:
      - python3
      env:
      - SMYX_OPENAPI_ACCESS_KEY
      - SMYX_OPENAPI_SECRET_KEY
    primaryEnv: SMYX_OPENAPI_SECRET_KEY
---
# Activity pause and resume review | 活动停顿与恢复复核

## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Run with Python 3.11 or later from the installation directory after obtaining explicit approval to read the selected files.

从安装目录使用 Python 3.11 或更高版本运行。读取所选文件前，取得用户本次明确同意。

```sh
python3 -m scripts.smyx_anxiety_behavior_recognition_analysis --input ./activity.csv --min-pause-s 0.5 --consent --confirm-paid-cloud
```

Use a CSV with columns `start_s,end_s,state`. Mark reviewed windows as `activity`, `pause`, or `unusable`. Order the intervals without overlap. Use a minimum pause duration between 0.1 and 120 seconds.

CSV 表头为 `start_s,end_s,state`。按时间顺序填写互不重叠的区间，标注活动、停顿或画面不可用。最短停顿时间可设为 0.1 至 120 秒。

The output counts a pause only when it directly follows and is followed by visible activity. Consecutive pause marks are merged. An unreviewed interval or unsupported view breaks the sequence. Use the returned timestamps to check the original recording.

只有活动期间出现停顿，且停顿后连续恢复活动，才计入结果。相邻停顿会合并。标注缺口或取景不可用会断开序列。请按时点回看录像。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
