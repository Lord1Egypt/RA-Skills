---
name: smoking-detection-analysis
version: 1.2.1
license: MIT-0
displayName: Visible cigarette photo review | 照片可见卷烟复核
description: Review a selected local photograph for a directly visible cigarette | 复核本机所选照片中的可见卷烟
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
# Visible cigarette photo review | 照片可见卷烟复核

## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Review a selected local photograph for a directly visible cigarette

复核本机所选照片中的可见卷烟

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.smoking_detection_analysis --input ./record.jpg --consent --vision-port 11434 --confirm-paid-cloud
```

Choose a single JPEG or PNG.

Choose one clear JPEG or PNG in which the cigarette, if present, is large enough to inspect. Obtain approval for this local review and use an Ollama process on the same computer with cloud mode disabled. Install the image dependency with `python3 -m pip install -r requirements.txt` and load the documented [Qwen2.5-VL 3B](https://ollama.com/library/qwen2.5vl:3b) manifest `fb90415cde1ef08aa669ae74b082d49b158729b6db1ab183c941417d507e71a1`. Return the visible-object finding and request a clearer photograph when the result is unclear.

选择一张目标清楚的 JPEG 或 PNG，取得本次明确同意后，使用同一电脑上关闭云端模式的 Ollama。本技能读取公开说明中校验过的模型版本，返回可见卷烟、未见卷烟或证据不足。结果用于回看原图。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
