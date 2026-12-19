---
name: autism-analysis
version: 1.2.1
license: MIT-0
displayName: Repeated movement observation log | 重复动作观察记录
description: Summarize manually counted repetitions by timestamp and observation context | 按时间段和场景汇总人工标注的重复动作次数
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
# Repeated movement observation log | 重复动作观察记录

## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected file.

从安装目录使用 Python 3.11 或更高版本运行。读取所选文件前取得用户本次明确同意。

```sh
python3 -m scripts.autism_analysis --input ./counts.csv --consent --confirm-paid-cloud
```

Use a CSV with columns `start_s,end_s,context,repetitions`. Record ordered, non-overlapping windows of at least one second each. Assign each window to `structured_activity`, `free_activity` or `transition` and enter a whole number of visible repetitions. Use zero only for a reviewed window with no repetitions.

CSV 表头为 `start_s,end_s,context,repetitions`。按时间顺序填写不重叠、每段至少一秒的区间，选择结构化活动、自由活动或过渡场景的上列标签，并填写人工确认的整数次数。已复核且无重复动作的区间填零。

Output includes totals and rates for reviewed time and each observed context. Gaps in the input remain unreviewed.

输出包括已复核时段的总次数和按场景统计的次数及频率。缺少记录的间隔保留为未复核。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
