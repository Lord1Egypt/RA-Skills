---
name: "diet-analysis"
version: "1.1.2"
license: "MIT-0"
displayName: "Meal Plate Observations | 餐盘画面记录"
description: "Review a meal clip for visible food and serving containers. Use a visible measurement for amounts. | 记录餐盘里可见的食物和盛放容器。有清晰称量数据时可记录份量。"
metadata:
  processing-mode: signed-openapi-video
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
      env: [SMYX_OPENAPI_ACCESS_KEY, SMYX_OPENAPI_SECRET_KEY]
    primaryEnv: SMYX_OPENAPI_SECRET_KEY
---

# Meal Plate Observations | 餐盘画面记录

Use a clearly framed plate or bowl. Record which items you can distinguish and which require a clearer view. For weights and ingredients, use the scale or the recipe.

选择餐盘或碗清晰入镜的片段。记录能辨认的餐品和需要补拍的部分。份量和配料由称量数据或食谱确认。

Run from the installed skill folder with Python 3.9 or later. Use a Life Emergence OpenAPI account and set `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` in the command environment. Inform the user which clip will be sent and get their explicit approval for the transfer. Use an MP4 of 3–60 seconds, up to 20 MiB.

在安装目录使用 Python 3.9 或更新版本运行。在命令环境设置生命涌现 OpenAPI 账号的 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。说明要传输的片段，经用户明确同意后提交。支持 3 至 60 秒、不超过 20 MiB 的 MP4。

```sh
python3 -m scripts.diet_analysis --input ./clip.mp4 --consent
```

Requests use the account’s Life Emergence OpenAPI analysis quota.

用量计入账号的生命涌现 OpenAPI 分析额度。

The result contains two text fields, `观察` for visible evidence and `待核实` for limits or details to review. [Privacy and data handling](PRIVACY.md)

结果包含「观察」与「待核实」两个文本字段，分别记录可见证据及需要复核的事项。 [隐私和数据处理](PRIVACY.md)
