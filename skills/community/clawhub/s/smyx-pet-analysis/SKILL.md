---
name: pet-analysis
version: "999.999.1017"
license: "MIT-0"
displayName: Pet Appearance and Activity Review | 宠物外观与活动观察
description: Describe a pet's visible appearance and activity in an approved MP4 clip. | 查看获准使用的 MP4 片段，描述宠物可见的外观和活动。
metadata:
  processing-mode: signed-openapi-video
  retention-policy: default-discard-one-month-max
---

# Pet Appearance and Activity Review | 宠物外观与活动观察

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
