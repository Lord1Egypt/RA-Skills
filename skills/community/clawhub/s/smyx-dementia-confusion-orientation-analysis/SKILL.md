---
name: smyx-dementia-confusion-orientation-analysis
version: "1.2.2"
license: MIT-0
displayName: Date, time and place note review | 日期时间和地点记录复核
description: Compare an authorized care note with known dates, times and places, with separate markers for mismatches
  and blank entries | 将获得授权的陪护记录与已确认日期、时间和地点核对，并标记差异、空缺以及格式错误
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
# Date, time and place note review | 日期时间和地点记录复核

## 首次试用 | First run

在解压目录使用 Python 3.11+，运行 python3 -IB start.py --lang zh。随包样例的本机计算结果。样例不需要账号，不占额度。每位用户有 10 次免费额度。用前请核对 OpenAPI 账号余额和数据范围，超出免费额度按账号规则计费。

Run python3 -IB start.py --lang en from the extracted folder with Python 3.11+.  Local calculation on the included fixture. The included example needs no account and uses no credits. Each user gets 10 free uses. Check your OpenAPI balance and the data to be sent before each run. Account rates apply after the free allowance.

试用指令示例 · 帮我试用「日期时间和地点记录复核」。只运行随包样例并用中文解释结果和限制。需要我的文件、安装依赖或使用云额度前，逐项征得我的同意。

Example request · Try Date, time and place note review using only its bundled example. Explain the result and its limits in English. Ask me first before opening my files, installing anything or using cloud credits.

正式使用前运行 python3 start.py --check。需要安装依赖时，经同意后运行 python3 start.py --setup。仅在本次明确授权后使用 python3 start.py --run，逐项核对参数、文件及云端用量。请勿在聊天中提供密钥。

Before live use, check dependencies with python3 start.py --check. Install them only with permission via python3 start.py --setup. Use python3 start.py --run interactively and confirm parameters, file access and cloud use each time. Keep secrets out of chat.


## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Compare an authorized care note with known dates, times and places, with separate markers for mismatches and blank entries

将获得授权的陪护记录与已确认日期、时间和地点核对，并标记差异、空缺以及格式错误

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_dementia_confusion_orientation_analysis --input ./record.csv --consent --confirm-paid-cloud
```

Input uses the CSV columns `field,expected,recorded` in this order.

CSV 表头按顺序填写 `field,expected,recorded`。

Enter `date`, `time` or `place` in `field`. Use ISO dates or full Chinese calendar dates and 24-hour time in the same timezone. For a place, list verified alternative spellings separated by `|`. An omitted answer stays unrecorded. Use the CSV row number to review the original note privately. The result contains row states and counts.

把已确认的事实填入 expected，把实际记录填入 recorded，日期用 ISO 或完整中文日期，时间统一时区并使用 24 小时制。地点可用竖线分隔多个已确认别名。按返回行号复核原记录，输出只列字段、行状态和计数。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
