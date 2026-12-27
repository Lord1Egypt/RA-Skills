---
name: smyx-elderly-loneliness-depression-analysis
version: "1.2.2"
license: MIT-0
displayName: Companion check-in schedule review | 陪伴联系日程复核
description: Compare planned companion check-in windows with voluntarily logged contact timestamps | 将事先约定的陪伴联系时间窗与自愿记录的实际联系时间进行核对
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
# Companion check-in schedule review | 陪伴联系日程复核

## 首次试用 | First run

在解压目录使用 Python 3.11+，运行 python3 -IB start.py --lang zh。随包样例的本机计算结果。样例不需要账号，不占额度。每位用户有 10 次免费额度。用前请核对 OpenAPI 账号余额和数据范围，超出免费额度按账号规则计费。

Run python3 -IB start.py --lang en from the extracted folder with Python 3.11+.  Local calculation on the included fixture. The included example needs no account and uses no credits. Each user gets 10 free uses. Check your OpenAPI balance and the data to be sent before each run. Account rates apply after the free allowance.

试用指令示例 · 帮我试用「陪伴联系日程复核」。只运行随包样例并用中文解释结果和限制。需要我的文件、安装依赖或使用云额度前，逐项征得我的同意。

Example request · Try Companion check-in schedule review using only its bundled example. Explain the result and its limits in English. Ask me first before opening my files, installing anything or using cloud credits.

正式使用前运行 python3 start.py --check。需要安装依赖时，经同意后运行 python3 start.py --setup。仅在本次明确授权后使用 python3 start.py --run，逐项核对参数、文件及云端用量。请勿在聊天中提供密钥。

Before live use, check dependencies with python3 start.py --check. Install them only with permission via python3 start.py --setup. Use python3 start.py --run interactively and confirm parameters, file access and cloud use each time. Keep secrets out of chat.


## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Compare planned companion check-in windows with voluntarily logged contact timestamps

将事先约定的陪伴联系时间窗与自愿记录的实际联系时间进行核对

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_elderly_loneliness_depression_analysis --input ./record.csv --consent --as-of 2026-12-04T12:00+08:00 --confirm-paid-cloud
```

Input uses the CSV columns `window_start,window_end,contact_at` in this order.

CSV 表头按顺序填写 `window_start,window_end,contact_at`。

Use ISO timestamps with explicit timezone offsets. Enter one planned window per row in chronological order. Assign a recorded contact only once and leave the field blank when the record is unavailable. Supply the review cutoff with `--as-of`. Results show contact within the planned window, outside it, still unrecorded, or upcoming.

按时间顺序为每次预约填写起止时间，均使用含时区的 ISO 时间。把实际记录时间填入 contact_at，缺记录则留空。每次联系只填一行。用 --as-of 给出核对截止时点。输出区分按约联系、时段外联系、待补记录和未到期。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
