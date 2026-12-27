---
name: psychology-analysis
version: 1.2.1
license: MIT-0
displayName: Activity and interaction clip log | 日常活动和互动片段记录
description: Summarize a reviewer’s timestamps for visible activity, pauses and interaction | 汇总人工标注的可见活动、停留和互动片段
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
# Activity and interaction clip log | 日常活动和互动片段记录

## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected file.

从安装目录使用 Python 3.11 或更高版本运行。读取所选文件前取得用户本次明确同意。

```sh
python3 -m scripts.psychology_analysis --input ./observations.csv --consent --clip-seconds 18 --confirm-paid-cloud
```

Use a CSV with columns `start_s,end_s,state`. Label each reviewed interval as `activity`, `pause`, `interaction` or `unusable`. Enter the full clip length in seconds. Mark intervals in chronological order and give each interval one label. Choose interaction when the same interval includes activity and visible interaction.

CSV 表头为 `start_s,end_s,state`。填写片段总秒数，按时间为已复核区间标注活动、停留、互动或画面不可用的上列标签。每段选一个标签，活动和可见互动同时发生时标记为互动。

The output includes a timeline and duration totals. Unlabeled time, including before the first and after the last label, is reported as unreviewed.

结果包含时间线和各类时长。首条标注之前、末条标注之后及中间的空白都计入未复核时长。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
