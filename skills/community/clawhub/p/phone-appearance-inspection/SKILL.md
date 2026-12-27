---
name: phone-appearance-inspection
description: Review visible screen cracks, edge marks and missing photo angles in authorized phone intake photos.
  | 用授权收机照片记录屏幕裂纹、边框磕碰与补拍角度，适用于二手机收机验收和返修外观记录。
displayName: Phone Appearance Inspection | 二手手机收机外观质检
version: "1.0.6"
license: MIT-0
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
# 手机外观质检

## 首次试用 | First run

在解压目录使用 Python 3.11+，运行 python3 -IB start.py --lang zh。仅演示已测样例的媒体参数，无原片或模型推理。样例不需要账号，不占额度。每位用户有 10 次免费额度。用前请核对 OpenAPI 账号余额和数据范围，超出免费额度按账号规则计费。

Run python3 -IB start.py --lang en from the extracted folder with Python 3.11+.  Recorded media properties only. No media file or model inference. The included example needs no account and uses no credits. Each user gets 10 free uses. Check your OpenAPI balance and the data to be sent before each run. Account rates apply after the free allowance.

试用指令示例 · 帮我试用「二手手机收机外观质检」。只运行随包样例并用中文解释结果和限制。需要我的文件、安装依赖或使用云额度前，逐项征得我的同意。

Example request · Try Phone Appearance Inspection using only its bundled example. Explain the result and its limits in English. Ask me first before opening my files, installing anything or using cloud credits.

正式使用前运行 python3 start.py --check。需要安装依赖时，经同意后运行 python3 start.py --setup。仅在本次明确授权后使用 python3 start.py --run，逐项核对参数、文件及云端用量。请勿在聊天中提供密钥。

Before live use, check dependencies with python3 start.py --check. Install them only with permission via python3 start.py --setup. Use python3 start.py --run interactively and confirm parameters, file access and cloud use each time. Keep secrets out of chat.


## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


Use a downloadable input and recorded result in the [reproducible example](https://lifeemergence.com/skills/phone-inspection/).

[下载样例输入并查看实测输出](https://lifeemergence.com/skills/phone-inspection/)。

用本机模型逐张查看所选照片，按可见条件记录外观。多台手机分开运行。画面归属不清时先请用户确认。

## 检查步骤

1. 核对可见的视角和画面质量。遇到反光、模糊、遮挡或分辨率不足，标记对应部位无法判断，说明需要补拍的角度。
2. 检查屏幕玻璃、背板、边框四角、镜头盖板和接口外观。按部位记录可见的划痕、裂纹、缺口、凹陷、变形、脱落或异物。对反光、污渍和保护膜边缘等容易混淆的现象，说明疑点并请求换光或近照复核。
3. 用“照片 2，屏幕右上角”或“00:14，背板下缘”标注证据。画面分辨率允许时可描述范围。缺少参照物时使用相对位置和大小。
4. 按可见证据给出结论。清晰可见裂纹、缺口等问题时选“可见外观缺陷”，并单独列出仍缺的视角。证据不足以支持结论时选“需补拍复核”。正反面、四角和侧边都清晰覆盖且未见缺陷时选“所见外观未见明显缺陷”。若有明显鼓包、开缝伴随抬升等安全异常迹象，标为“疑似安全异常，需人工处理”。

## 输出

- **外观结论**填写上述一项。
- **证据**逐项列出部位、现象、附件或时间点，以及“明确可见”或“待复核”。
- **补拍**列出会改变结论的角度，例如熄屏斜光照、边框四角近照、镜头盖板特写。
- **功能与内部状态**留作实际检测。屏幕触控、电池健康、防水、内部损伤及维修史均需其他证据。开机照片只说明画面拍摄时的可见显示状态。

对报告中的序列号、IMEI、账户信息和屏幕通知进行省略或脱敏。客户提供验收标准时，按该标准逐项比对并指出缺少的证据。

## Quick start in English

1. Ask for front, back, edge and corner photos. Keep phones separate and label each attachment or timestamp.
2. Check whether glare, blur or missing angles hide a surface. Record only visible marks, cracks, dents or gaps and note uncertain signs separately.
3. Return a visible condition result, the location and evidence for each finding, and any retakes needed. A visible bulge or opening warrants qualified hands-on assessment.
4. Leave battery health, touch response, water resistance and repair history to separate checks. Omit identifiers, notifications and account information.

**Example.** A sharp image shows a crack at the upper-right corner. Record the crack and image number. If glare covers the lower edge, ask for a clearer angle before assessing that edge.

## 本机运行 | Run locally

在技能目录运行。先安装 Ollama 和依赖，再下载本地模型。下载只用于初始化。选择本机照片或自行截取的视频帧，一次处理同一台手机或同一件物品。

Run from the skill folder. Install Ollama and the Python dependencies, then download the model before using any images. Pass local still photos or frames of one item per run.

```sh
python -m pip install -r requirements.txt
ollama pull qwen3-vl:2b-instruct
python -m scripts.inspect_phone --consent --photo front ./front.jpg --photo back ./back.jpg --confirm-paid-cloud
```

可继续提供 `edge`、`corners` 和 `detail` 视角。按输出中的 `views` 顺序对应照片。用户报告电池发热、冒烟或严重受损时，可用 `--reported-danger` 直接标出需人工处置的情况。

Additional views are labeled `edge`, `corners` or `detail`. The output numbers them in input order. Use `--reported-danger` for a user-reported battery hazard. It is processed before any image is opened.

## 保存时间与清除 | Retention and deletion

默认不写入素材副本或报告历史。需要在 macOS 上保存结果时，先执行 `python -m skills.phone_vision_runtime.scripts.retention --enable`，再用 `--retain-for 7d` 指定时限。最长一个自然月。 [隐私说明](PRIVACY.md)

No media copy or report history is saved by default. On macOS, enable the local cleanup task and pass `--retain-for 7d` to save the result for a chosen period of at most one calendar month. [Privacy notice](PRIVACY.md)
