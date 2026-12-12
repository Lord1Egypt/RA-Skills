---
name: crawl-analysis
version: 1.0.28
license: MIT-0
displayName: Reptile Body and Posture Review | 爬宠体态观察
description: Review visible reptile body shape in selected media. | 复核所选画面中的爬宠体态。
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Reptile Body and Posture Review | 爬宠体态观察

Review visible reptile body shape in selected media. 复核所选画面中的爬宠体态。

Use Python 3.11 or newer. Supported formats are MP4, MOV, AVI, JPEG, PNG, or WebP. Install Ollama and download the model before selecting media. Ask for explicit approval to process the selected local file or files before running. Run from the installed skill directory.

使用 Python 3.11 或更高版本。支持 MP4, MOV, AVI, JPEG, PNG, or WebP。 模型版需要安装 Ollama，并在选片前准备好模型。 在运行前取得用户对本次所选本机素材的明确同意，从技能安装目录执行。

```sh
python -m pip install -r requirements.txt
ollama pull qwen3-vl:2b-instruct
python -m scripts.crawl_analysis --input ./clip.mp4 --consent
```

Review the source clip for posture details and changes across time. 姿势和动作变化可结合原视频复核。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
