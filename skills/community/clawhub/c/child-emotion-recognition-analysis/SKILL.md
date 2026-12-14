---
name: "child-emotion-recognition-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Play turn timing review | 轮流游戏时点复核"
description: "Pair manually marked handoff and receipt times in an authorized play recording | 配对已授权游戏片段中人工标注的递出和接收时点"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Play turn timing review | 轮流游戏时点复核

Run with Python 3.11 or later from the installation directory after obtaining explicit approval to read the selected files.

从安装目录使用 Python 3.11 或更高版本运行。读取所选文件前，取得用户本次明确同意。

```sh
python3 -m scripts.child_emotion_recognition_analysis --input ./turns.csv --clip-seconds 15 --max-gap-s 4 --consent
```

Use a CSV with columns `time_s,event`. In a guardian-approved clip, mark visible events as `offer`, `receive`, or `view_lost`. Mark strictly increasing times. Give the clip length and the longest time allowed between a visibly related offer and receipt. A new offer or an interrupted view closes any pending offer.

CSV 表头为 `time_s,event`。在监护人同意的片段里，按递增时点标注递出、接收或取景中断。填写片段长度及同一次递出和接收之间允许的最长间隔。出现新的递出标注或取景中断时，上一条尚未配对的递出会单列。

The report lists paired exchanges and unmatched marks for playback review. It summarizes only the visible events marked by the reviewer.

结果包含已配对的交接及未配对标注，便于按时间回看。仅汇总复核人标记的可见事件。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
