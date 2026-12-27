---
name: phone-e-waste-triage
description: Sort visible phones and parts from authorized photos and flag suspected battery damage for trained
  staff. | 根据手机、残件及外包装的照片或可读取的视频帧，做废旧手机回收分拣预检，识别整机、破损件和疑似电池安全异常，给出可见证据与复核需求。适用于回收站、仓库和退役设备预分拣。
displayName: Phone E-waste Triage | 手机废品分拣预检
version: 1.0.4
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
# 手机废品识别与分拣

## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


用本机模型逐件查看用户选定的照片。整机和部件分开运行，无法分开的区域留给人工复核。

## 分拣步骤

1. 查看可见的正反面、侧边和开缝部位，记录整机或零部件状态、外壳缺失、碎裂、变形及暴露的电池。用附件号或视频时间点支持每条判断。
2. 按以下顺序选择处置建议。

   | 分拣建议 | 判断依据 |
   | --- | --- |
   | 疑似安全异常，优先隔离并交专业人员 | 画面显示电池明显鼓胀、刺破、严重挤压、烧灼或疑似渗漏，或用户报告设备正在发热、冒烟。注明证据来源。 |
   | 残件或重损机，交人工分拣 | 明显缺壳、结构破碎、散件或严重机械变形，且所见证据未达到上一项。 |
   | 整机待检测 | 外观上仍为整机。玻璃碎裂时同时核对机身和边框的可见状态，由后续实测确定去向。 |
   | 资料不足，需补拍 | 无法确认是不是手机或手机零部件，关键区域遮挡，或仅见碎屏、缺少机身与边框视角。无法安全补拍时交人工核对。 |

3. 发现疑似电池安全异常时，停止操作并保持距离，按场地应急流程通知合格人员。若设备正在冒烟或起火，远离现场并联系当地应急服务。请求补图时，选能在不接触、不翻动疑似危险设备的情况下安全取得的视角。

## 输出

- **物品编号与分拣建议**逐件给出。
- **可见证据**列出部位、现象、附件或时间点。用户描述和画面所见分别注明。
- **复核需求**列出影响分拣的未知项，如电池是否仍在、能否开机或是否已有数据擦除记录。

将回收去向作为初筛结果。功能状态、残值、数据擦除完成情况和运输要求需要对应实测或回收方确认。报告省略个人信息、IMEI、序列号和屏幕通知。

## Quick start in English

1. Number each visible phone or part and cite the photo or frame. Mark obscured items for review.
2. Use the visible condition to select one of the four categories above. Clearly distinguish a user-reported safety issue from something visible in the image.
3. Escalate reported smoke or visible battery damage to trained staff. Do not ask the user to touch, open, charge or move a potentially unsafe device to get more images.
4. List unknowns such as power, data erasure or safe transport for the recycler to verify. Omit serial numbers and personal information.

When the glass is cracked, check both the body and an edge before routing a whole device for testing. Ask staff to review it when those views are unavailable.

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
