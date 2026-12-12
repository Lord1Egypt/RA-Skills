---
name: smyx-cage-cleanliness-detection-analysis
version: 1.0.26
license: MIT-0
displayName: Animal Enclosure Bedding View | 圈舍垫料画面观察
description: Review visible bedding or floor material in a selected animal enclosure image. | 复核授权圈舍画面中可见的垫料和地面材质。
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Animal Enclosure Bedding View | 圈舍垫料画面观察

Review visible bedding or floor material in a selected animal enclosure image. 复核授权圈舍画面中可见的垫料和地面材质。

Use Python 3.11 or newer and one of the supported formats, JPEG, PNG, WebP, MP4, MOV, AVI. Install Ollama and the model before selecting media. Obtain explicit approval to read the selected files. Run the command from the installed skill directory.

使用 Python 3.11 或更高版本，支持 JPEG, PNG, WebP, MP4, MOV, AVI。 选片前安装 Ollama 和模型。 读取所选素材前先取得本次明确同意，从技能安装目录运行。

```sh
python -m pip install -r requirements.txt
ollama pull qwen3-vl:2b-instruct
python -m scripts.smyx_cage_cleanliness_detection_analysis --input ./clip.mp4 --consent
```

Check the enclosure directly for moisture, odor or cleaning needs. 潮湿、气味或清理需求请到现场检查。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
