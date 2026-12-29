---
name: pet-analysis
version: "999.999.1018"
license: "MIT-0"
displayName: Pet Appearance and Activity Review | 宠物外观与活动观察
description: Describe a pet's visible appearance and activity in an approved MP4 clip. | 查看获准使用的 MP4 片段，描述宠物可见的外观和活动。
metadata:
  processing-mode: signed-openapi-video
  retention-policy: default-discard-one-month-max
---

# Pet Appearance and Activity Review | 宠物外观与活动观察

## 首次试用 | First run

在解压目录使用 Python 3.11+，运行 python3 -IB start.py --lang zh。仅演示已测样例的媒体参数，无原片或模型推理。样例不需要账号，不占额度。每位用户有 10 次免费额度。用前请核对 OpenAPI 账号余额和数据范围，超出免费额度按账号规则计费。

Run python3 -IB start.py --lang en from the extracted folder with Python 3.11+.  Recorded media properties only. No media file or model inference. The included example needs no account and uses no credits. Each user gets 10 free uses. Check your OpenAPI balance and the data to be sent before each run. Account rates apply after the free allowance.

试用指令示例 · 帮我试用「宠物外观与活动观察」。只运行随包样例并用中文解释结果和限制。需要我的文件、安装依赖或使用云额度前，逐项征得我的同意。

Example request · Try Pet Appearance and Activity Review using only its bundled example. Explain the result and its limits in English. Ask me first before opening my files, installing anything or using cloud credits.

正式使用前运行 python3 start.py --check。需要安装依赖时，经同意后运行 python3 start.py --setup。仅在本次明确授权后使用 python3 start.py --run，逐项核对参数、文件及云端用量。请勿在聊天中提供密钥。

Before live use, check dependencies with python3 start.py --check. Install them only with permission via python3 start.py --setup. Use python3 start.py --run interactively and confirm parameters, file access and cloud use each time. Keep secrets out of chat.


Review visible features and actions, such as approaching a bowl or drinking. The result has two text fields. `观察` describes visible details and `待核实` lists details that need another view or human review.

查看宠物是否出现、是否靠近水碗、是否可见饮水等画面细节。结果包含「观察」和「待核实」，分别记录可见信息及需要补拍或人工复核的事项。

## Run | 使用方法

Use Python 3.9 or newer and a Life Emergence OpenAPI account with access to the analysis service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` in the process environment. Explain the transfer and wait for the user's explicit approval for the selected MP4 before running the command. The file limit is 20 MiB. Run from the installed skill folder.

使用 Python 3.9 或更高版本及有分析权限的生命涌现 OpenAPI 账号。把签名凭据配置到进程环境变量中。先告知用户所选 MP4 会发送到生命涌现视频分析服务，得到本次明确同意后再执行。文件上限为 20 MiB。从安装目录执行。

```sh
python -m scripts.pet_analysis --input ./clip.mp4 --consent
```

Use the output to review the selected clip. For continuous activity or quantities such as water intake, use additional recordings or direct measurements.

输出用于回看指定片段。若需判断持续活动或饮水量，结合连续记录或直接测量复核。 [隐私和数据处理说明](PRIVACY.md)
