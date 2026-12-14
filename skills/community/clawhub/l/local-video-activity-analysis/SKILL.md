---
name: local-video-activity-analysis
description: "Find brightness and visible image changes in an authorized local clip for timestamped playback review. | 在授权本地视频中定位画面变亮、变暗和画面变化，按时间回看片段。"
version: "1.0.3"
displayName: "Local Video Activity Analysis | 本地视频亮度与画面变化"
license: MIT-0
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Local Video Activity Analysis | 本地视频画面变化分析

Use a downloadable input and recorded result in the [reproducible example](https://lifeemergence.com/skills/video-review/).

[下载样例输入并查看实测输出](https://lifeemergence.com/skills/video-review/)。

Review when a fixed-camera clip becomes brighter, darker, or changes visually. Use this for an initial walkthrough of a clip and to identify segments for manual review. / 查看固定机位视频何时变亮、变暗或发生画面变化，用于初步浏览和定位人工复看的时段。

## Quick start | 快速开始

1. Explain the [privacy notice](PRIVACY.md). Wait for the user to choose a local file and explicitly agree to this run. / 先说明[隐私规则](PRIVACY.md)，等待用户选择本地文件并明确同意本次分析。
2. From the skill directory, install the local decoder dependency. The install step can contact the package registry. The analysis command uses the local decoder without network input. / 在技能目录安装解码依赖，安装可能访问软件包仓库。分析命令只使用本机解码器。
3. Replace the example path with the user-selected path and run the command. Never supply `--consent` on the basis of an attachment alone. / 使用用户选定的路径运行。收到附件本身不等于已同意执行。

```sh
python -m pip install -r requirements.txt
python scripts/observe.py --input "./clip.mp4" --consent
```

Use `--seconds 30` to inspect the first 30 seconds. The default is 60 seconds. Accepts local MP4, MOV and AVI files up to 200 MiB. / 可用 `--seconds 30` 查看前 30 秒，默认 60 秒。支持不超过 200 MiB 的本地 MP4、MOV 和 AVI。

## Retention | 保存时间

By default the skill discards its processing data after analysis. Optional retention is available when the macOS cleanup job is running. Start it once with `python scripts/retention.py --enable`. Add `--retain-for 7d` to save the summary, or also choose `--retain-scope source` or `--retain-scope both` if you want to save the original. The maximum is one calendar month. / 技能默认阅后清除本次处理中的数据。macOS 的清理任务正常运行时可自选保存期限，首次运行 `python scripts/retention.py --enable`。用 `--retain-for 7天` 保存结果，另选 `--retain-scope source` 或 `--retain-scope both` 才会保存原始素材。最长一个自然月。

Use `python scripts/retention.py --list` to view active receipts. To locate an active record, run `python scripts/retention.py --locate RECEIPT --artifact result` or select `source`. For longer retention, email [sunjinhui@lifeemergence.com](mailto:sunjinhui@lifeemergence.com). / 用 `--list` 查看未到期记录。用 `--locate RECEIPT --artifact result` 或 `source` 获取所选文件位置。需超期保存时发邮件申请。 [sunjinhui@lifeemergence.com](mailto:sunjinhui@lifeemergence.com)

## Results | 结果

Report the inspected interval, brightness range, and segments marked `visual_change` or `lighting_change`. Large camera moves, reflections or editing cuts can also change the image. An empty list means that no changes met the current method in the inspected part. / 返回检查区间、亮度范围，以及画面变化或亮度变化的区间。移动机位、反光和剪辑切换也会触发。空列表仅表示所检查部分未达到当前标记条件。

This skill offers image-signal analysis. It cannot identify people, interpret emotions, diagnose, or determine whether an event is safe. / 本技能提供画面信号分析，不识别身份、不判断情绪、不做诊断，也不能据此判定现场安全。
