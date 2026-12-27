---
name: "smyx-fish-abnormal-swimming-detection-analysis"
version: "1.1.3"
license: "MIT-0"
displayName: "Aquarium Swimming Posture Review | 鱼缸游动姿态复核"
description: "Review a fixed-camera aquarium clip for visible fish posture, swimming direction and turns. | 复核固定机位鱼缸片段中可见的鱼体姿态、游动方向和转身。"
metadata:
  processing-mode: signed-openapi-video
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
      env: [SMYX_OPENAPI_ACCESS_KEY, SMYX_OPENAPI_SECRET_KEY]
    primaryEnv: SMYX_OPENAPI_SECRET_KEY
---

# Aquarium Swimming Posture Review | 鱼缸游动姿态复核

## 首次试用 | First run

在解压目录使用 Python 3.11+，运行 python3 -IB start.py --lang zh。仅演示已测样例的媒体参数，无原片或模型推理。样例不需要账号，不占额度。每位用户有 10 次免费额度。用前请核对 OpenAPI 账号余额和数据范围，超出免费额度按账号规则计费。

Run python3 -IB start.py --lang en from the extracted folder with Python 3.11+.  Recorded media properties only. No media file or model inference. The included example needs no account and uses no credits. Each user gets 10 free uses. Check your OpenAPI balance and the data to be sent before each run. Account rates apply after the free allowance.

试用指令示例 · 帮我试用「鱼缸游动姿态复核」。只运行随包样例并用中文解释结果和限制。需要我的文件、安装依赖或使用云额度前，逐项征得我的同意。

Example request · Try Aquarium Swimming Posture Review using only its bundled example. Explain the result and its limits in English. Ask me first before opening my files, installing anything or using cloud credits.

正式使用前运行 python3 start.py --check。需要安装依赖时，经同意后运行 python3 start.py --setup。仅在本次明确授权后使用 python3 start.py --run，逐项核对参数、文件及云端用量。请勿在聊天中提供密钥。

Before live use, check dependencies with python3 start.py --check. Install them only with permission via python3 start.py --setup. Use python3 start.py --run interactively and confirm parameters, file access and cloud use each time. Keep secrets out of chat.


Use a fixed camera showing the fish and aquarium reference points. Review visible movement and posture, including a side tilt when it is clear. Recheck unclear cases with a longer, uninterrupted view.

使用固定机位，拍清鱼体和鱼缸参照物。复核可见移动及体位，包括清楚可见的侧倾。画面不清时用连续长片段再次核对。

Run from the installed skill folder with Python 3.9 or later. Use a Life Emergence OpenAPI account and set `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` in the command environment. Inform the user which clip will be sent and get their explicit approval for the transfer. Use an MP4 of 3–60 seconds, up to 20 MiB.

在安装目录使用 Python 3.9 或更新版本运行。在命令环境设置生命涌现 OpenAPI 账号的 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。说明要传输的片段，经用户明确同意后提交。支持 3 至 60 秒、不超过 20 MiB 的 MP4。

```sh
python3 -m scripts.smyx_fish_abnormal_swimming_detection_analysis --input ./clip.mp4 --consent
```

Requests use the account’s Life Emergence OpenAPI analysis quota.

用量计入账号的生命涌现 OpenAPI 分析额度。

The result contains two text fields, `观察` for visible evidence and `待核实` for limits or details to review. [Privacy and data handling](PRIVACY.md)

结果包含「观察」与「待核实」两个文本字段，分别记录可见证据及需要复核的事项。 [隐私和数据处理](PRIVACY.md)
