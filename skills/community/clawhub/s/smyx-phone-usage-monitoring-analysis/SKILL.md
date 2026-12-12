---
name: phone-usage-monitoring-analysis
version: 1.0.29
license: MIT-0
displayName: Handheld Phone Contact Review | 手持手机画面复核
description: Review whether an authorized image shows a hand clearly holding a smartphone. | 复核授权画面中是否清楚可见手持手机。
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Handheld Phone Contact Review | 手持手机画面复核

Review whether an authorized image shows a hand clearly holding a smartphone. 复核授权画面中是否清楚可见手持手机。

Use Python 3.11 or newer and one of the supported formats, JPEG, PNG, WebP, MP4, MOV, AVI. Install Ollama and the model before selecting media. Obtain explicit approval to read the selected files. Run the command from the installed skill directory.

使用 Python 3.11 或更高版本，支持 JPEG, PNG, WebP, MP4, MOV, AVI。 选片前安装 Ollama 和模型。 读取所选素材前先取得本次明确同意，从技能安装目录运行。

```sh
python -m pip install -r requirements.txt
ollama pull qwen3-vl:2b-instruct
python -m scripts.phone_usage_monitoring_analysis --input ./clip.mp4 --consent
```

Use dated clips to review actual usage intervals. 使用时长和行为频次请结合带时间的连续记录。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
