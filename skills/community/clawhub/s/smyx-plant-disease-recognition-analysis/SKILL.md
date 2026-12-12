---
name: plant-disease-recognition-analysis
version: 1.0.29
license: MIT-0
displayName: Plant Leaf Mark Review | 叶片斑痕观察
description: Check selected leaves for contrasting spots and missing tissue. | 查看所选叶片的斑痕与缺损。
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Plant Leaf Mark Review | 叶片斑痕观察

Check selected leaves for contrasting spots and missing tissue. 查看所选叶片的斑痕与缺损。

Use Python 3.11 or newer. Supported formats are MP4, MOV, AVI, JPEG, PNG, or WebP. Install Ollama and download the model before selecting media. Ask for explicit approval to process the selected local file or files before running. Run from the installed skill directory.

使用 Python 3.11 或更高版本。支持 MP4, MOV, AVI, JPEG, PNG, or WebP。 模型版需要安装 Ollama，并在选片前准备好模型。 在运行前取得用户对本次所选本机素材的明确同意，从技能安装目录执行。

```sh
python -m pip install -r requirements.txt
ollama pull qwen3-vl:2b-instruct
python -m scripts.plant_disease_recognition_analysis --input ./clip.mp4 --consent
```

Compare a dated close-up from each side of the leaf before drawing any conclusions about its cause. 从叶片正反两面补拍近照，并结合日期和田间情况复核。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
