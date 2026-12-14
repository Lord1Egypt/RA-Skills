---
name: smyx-litter-box-usage-monitor-analysis
version: "1.0.27"
license: MIT-0
displayName: "Litter Tray Occupancy View | 猫砂盆有猫画面复核"
description: "Review whether a cat is visible inside a selected litter tray or its entrance. | 框选猫砂盆内部或入口，复核用户已授权照片或视频画面中是否可见猫。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Litter Tray Occupancy View | 猫砂盆使用画面观察

Use a downloadable input and recorded result in the [reproducible example](https://lifeemergence.com/skills/litter-tray/).

[下载样例输入并查看实测输出](https://lifeemergence.com/skills/litter-tray/)。

Review whether a cat is visible in a user-selected view of a litter tray. 检查用户框选的猫砂盆内部或入口是否可见猫。

Use Python 3.11 or newer and one of the supported formats, JPEG, PNG, WebP, MP4, MOV, AVI. Install Ollama and the model before selecting media. Obtain explicit approval to read the selected files. Run the command from the installed skill directory.

使用 Python 3.11 或更高版本，支持 JPEG, PNG, WebP, MP4, MOV, AVI。 选片前安装 Ollama 和模型。 读取所选素材前先取得本次明确同意，从技能安装目录运行。

```sh
python -m pip install -r requirements.txt
ollama pull qwen3-vl:2b-instruct
python -m scripts.smyx_litter_box_usage_monitor_analysis --input ./clip.mp4 --consent --region 10 10 90 90
```

Use dated sequential observations to review time spent in the tray. 使用频次和时长请结合连续时间记录。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
