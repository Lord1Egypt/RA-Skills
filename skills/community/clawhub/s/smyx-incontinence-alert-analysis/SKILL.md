---
name: incontinence-alert-analysis
version: 1.2.1
license: MIT-0
displayName: Color-change wetness indicator strip review | 尿湿显色条颜色复核
description: Read the visible blue or yellow color of a selected indicator strip on an absorbent care product |
  读取吸收性护理用品上用户框选显色条的蓝色或黄色状态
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
# Color-change wetness indicator strip review | 尿湿显色条颜色复核

## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Read the visible blue or yellow color of a selected indicator strip on an absorbent care product

读取吸收性护理用品上用户框选显色条的蓝色或黄色状态

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.incontinence_alert_analysis --input ./record.jpg --consent --region 4,6,95,95 --confirm-paid-cloud
```

Choose a single JPEG or PNG.

Use a close-up of a known blue-and-yellow color-change indicator strip on the product. Crop out the person and use neutral lighting. Select a rectangle following the strip in left, top, right, bottom image percentages. Follow the product instructions to interpret the reported color. If the result is inconclusive, inspect the stripe directly or retake the image. Install the image dependency with `python3 -m pip install -r requirements.txt`.

仅拍摄已确认使用蓝黄显色条的护理用品局部，避免拍到使用者。按左、上、右、下百分比沿显色条框选狭长区域。输出蓝色可见、黄色可见或颜色证据不足，按产品说明解读。光照偏色或条纹被遮挡时可重新拍摄。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
