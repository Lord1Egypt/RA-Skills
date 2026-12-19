---
name: infant-cry-analysis
version: 1.2.1
license: MIT-0
displayName: Infant Cry Sound Review | 婴儿录音哭声片段复核
description: Mark candidate crying sounds in a selected consented recording with an offline audio model. | 用本机模型在经授权的录音中标记可能的哭声片段，供照护者回听。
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
# Infant Cry Sound Review | 婴儿录音哭声片段复核

## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Mark candidate crying sounds in a selected consented recording with an offline audio model.

用本机模型在经授权的录音中标记可能的哭声片段，供照护者回听。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected WAV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 WAV 文件。

Set up the Python dependency separately with `python3 -m pip install -r requirements.txt`. Use a local copy of the [Google AI Edge YAMNet model](https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite).

安装包依赖由用户单独安装。将公开模型放到本机，并传入模型路径。分析命令在本机校验模型摘要，录音要求单声道 16 位 PCM、16 kHz，时长 0.5–90 秒。结果中的窗口时点是回听线索。

```sh
python3 -m scripts.infant_cry_analysis --input ./record.wav --consent --model ./yamnet.tflite --confirm-paid-cloud
```

Input uses a 16-bit PCM WAV recording.

输出窗口起点、声音标签和模型分值，片段可按这些时间点回听。适用于照护者主动选择的录音。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
