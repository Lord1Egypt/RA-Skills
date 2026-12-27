---
name: smyx-litter-box-usage-monitor-analysis
version: "1.0.29"
license: MIT-0
displayName: Litter Tray Occupancy View | 猫砂盆有猫画面复核
description: Review whether a cat is visible inside a selected litter tray or its entrance. | 框选猫砂盆内部或入口，复核用户已授权照片或视频画面中是否可见猫。
metadata:
  processing-mode: signed-openapi-review
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      env:
      - SMYX_OPENAPI_ACCESS_KEY
      - SMYX_OPENAPI_SECRET_KEY
    primaryEnv: SMYX_OPENAPI_SECRET_KEY
---
# Litter Tray Occupancy View | 猫砂盆使用画面观察

## 首次试用 | First run

在解压目录使用 Python 3.11+，运行 python3 -IB start.py --lang zh。仅演示已测样例的媒体参数，无原片或模型推理。样例不需要账号，不占额度。每位用户有 10 次免费额度。用前请核对 OpenAPI 账号余额和数据范围，超出免费额度按账号规则计费。

Run python3 -IB start.py --lang en from the extracted folder with Python 3.11+.  Recorded media properties only. No media file or model inference. The included example needs no account and uses no credits. Each user gets 10 free uses. Check your OpenAPI balance and the data to be sent before each run. Account rates apply after the free allowance.

试用指令示例 · 帮我试用「猫砂盆有猫画面复核」。只运行随包样例并用中文解释结果和限制。需要我的文件、安装依赖或使用云额度前，逐项征得我的同意。

Example request · Try Litter Tray Occupancy View using only its bundled example. Explain the result and its limits in English. Ask me first before opening my files, installing anything or using cloud credits.

正式使用前运行 python3 start.py --check。需要安装依赖时，经同意后运行 python3 start.py --setup。仅在本次明确授权后使用 python3 start.py --run，逐项核对参数、文件及云端用量。请勿在聊天中提供密钥。

Before live use, check dependencies with python3 start.py --check. Install them only with permission via python3 start.py --setup. Use python3 start.py --run interactively and confirm parameters, file access and cloud use each time. Keep secrets out of chat.


## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Use a downloadable input and recorded result in the [reproducible example](https://lifeemergence.com/skills/litter-tray/).

[下载样例输入并查看实测输出](https://lifeemergence.com/skills/litter-tray/)。

Review whether a cat is visible in a user-selected view of a litter tray. 检查用户框选的猫砂盆内部或入口是否可见猫。

Use Python 3.11 or newer and one of the supported formats, JPEG, PNG, WebP, MP4, MOV, AVI. Install Ollama and the model before selecting media. Obtain explicit approval to read the selected files. Run the command from the installed skill directory.

使用 Python 3.11 或更高版本，支持 JPEG, PNG, WebP, MP4, MOV, AVI。 选片前安装 Ollama 和模型。 读取所选素材前先取得本次明确同意，从技能安装目录运行。

```sh
python -m pip install -r requirements.txt
ollama pull qwen3-vl:2b-instruct
python -m scripts.smyx_litter_box_usage_monitor_analysis --input ./clip.mp4 --consent --region 10 10 90 90 --confirm-paid-cloud
```

Use dated sequential observations to review time spent in the tray. 使用频次和时长请结合连续时间记录。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
