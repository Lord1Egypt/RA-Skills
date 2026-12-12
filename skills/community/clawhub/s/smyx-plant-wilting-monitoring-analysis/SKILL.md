---
name: plant-wilting-monitoring-analysis
version: 1.0.29
license: MIT-0
displayName: "Plant Leaf Posture Review | 植物叶片下垂观察"
description: "Review a selected section for visibly drooping or supported leaf posture. | 复核所选植株区域内叶片是否呈现清晰可见的下垂形态。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Plant Leaf Posture Review | 植物叶片下垂观察

Review a selected section for visibly drooping or supported leaf posture. 复核所选植株区域内叶片是否呈现清晰可见的下垂形态。

## Local use | 本机使用

Install Python 3.11 or newer on macOS or Linux. Choose a file you have permission to use and explicitly approve the current run. / 在 macOS 或 Linux 上使用 Python 3.11 或更新版本，仅处理本次明确授权的本机素材。

The skill accepts local MP4, MOV, AVI and still JPEG, PNG or WebP files. / 支持本机 MP4、MOV、AVI 和静态 JPEG、PNG 或 WebP。 A video supplies one opening sample. / 视频使用开头一帧。

Install Ollama and download the model before selecting your media. / 先安装 Ollama 并下载本机模型。

Set `--region LEFT TOP RIGHT BOTTOM` as four percentages of the original media dimensions. / 用四个百分数指定待复核区域的左、上、右、下边界。

```sh
python -m pip install -r requirements.txt
ollama pull qwen3-vl:2b-instruct
python -m scripts.plant_wilting_monitoring_analysis --input ./clip.mp4 --consent --region 0 0 100 100
```

## Output | 输出

Read the JSON observation and review conditions. Review uncertain findings in the original file. Compare images from the same angle and time of day for changes. / 查看 JSON 中的观察和待复核项，必要时回看原始素材。对比同一角度、相近时间拍摄的画面复核变化。

[Privacy and local processing | 隐私和本机处理](PRIVACY.md)
