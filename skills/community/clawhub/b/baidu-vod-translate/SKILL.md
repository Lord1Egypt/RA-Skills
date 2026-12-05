---
name: baidu-vod-translate
description: 百度智能云VOD视频翻译工具。支持字幕翻译和语音翻译（配音），支持用户上传字幕、自定义字幕样式，支持批量处理文件夹中的视频，处理后可下载到本地或上传到网盘。当用户提及"视频翻译"、"翻译视频"、"把视频翻译成XX语"、"视频配音"、"translate this video"、"dub this video"时触发。百度智能云视频翻译skill是付费使用，价格详见：https://cloud.baidu.com/doc/VOD/s/Zmheig5gv
---

# 百度智能云 VOD 视频翻译

把视频翻译成目标语言。两种方式可叠加：

- **字幕翻译**：OCR 识别原字幕（或 ASR / 用户上传 SRT）→ 翻译 → 擦除原字幕 → 烧录新字幕
- **语音翻译（配音）**：保留原声音色翻译配音（`VOICE_CLONE`）或用指定音色（`AI_DUB`）

**付费服务，按处理时长计费。单个任务通常 10–60 分钟。**

## 触发

视频翻译 / 翻译视频 / 把视频翻译成 X 语 / 字幕翻译 / 视频配音，或 translate、dub this video。

## 硬性规则

1. **视频参数是 `--video`，不是位置参数。** `translate.py video.mp4 ...` 会报 `unrecognized arguments`。
2. **不要前台同步等待。** 默认加 `--no-wait` 提交，拿到 task-id 后后台轮询。不加时脚本最多阻塞 30 分钟，前台调用必然超时。
3. **执行前必须让用户看到完整命令行并确认。** 付费且不可撤销。
4. **批量必须报费用。** N 个视频 = N 次计费，确认时明确写出数量。
5. **参数齐全时不要走完整问卷。** 展示命令 + 费用 → 一次确认 → 执行；只追问缺失项。提问用 AskUserQuestion，不可用时在回复里列编号选项。
6. **不要打印 AK/SK，也不要让用户贴进对话。** 只检查环境变量是否存在。
7. **源语言不支持自动识别**，必须明确给出（`--source` 无 auto 取值）。

## 执行前检查

按顺序执行，任一失败即停止并说明原因：

1. `BAIDU_VOD_AK` / `BAIDU_VOD_SK` 是否已设置（只判断存在，不打印值）。缺失 → 给控制台链接，让用户配置到 shell profile。
2. 视频路径存在、单文件 ≤ 5GB、格式受支持（见「限制」）。
3. 展示完整命令 + 「预计 X 分钟，按处理时长计费」（批量写「共 N 个视频，将产生 N 次计费」）→ 用户确认。
4. 加 `--no-wait` 提交，把脚本打印的查询命令原样转给用户。
5. 轮询任务状态；完成后确认输出文件存在且非空，把路径给用户。

## 命令

```bash
python3 scripts/translate.py --video <视频...> --source <源语言> --target <目标语言> [选项]
```

必填：`--video`（或 `--netdisk`）、`--source`、`--target`。

常用选项：

| 选项 | 默认 | 说明 |
|---|---|---|
| `--speech` | 关 | 开启配音（字幕翻译始终开启） |
| `--tts-type VOICE_CLONE\|AI_DUB` | 无 | 仅在 `--speech` 时生效 |
| `--voice-id ID` | 无 | `AI_DUB` 时指定音色 |
| `--subtitle-source ocr\|asr\|user` | `ocr` | 字幕来源 |
| `--subtitle-file a.srt` | 无 | `user` 模式必填 |
| `--no-burn-subtitle` | 关 | 只出 SRT，不烧录 |
| `--no-erase-subtitle` | 关 | 保留原字幕（双语） |
| `--erase-mode global\|dialog\|manual` | `global` | 原字幕擦除模式 |
| `--output-dir DIR` | `./output` | 输出目录 |
| `--no-wait` | 关 | 提交后不等待，**默认应加** |
| `--upload-netdisk` / `--netdisk-dir DIR` | 关 / `translated` | 结果回传网盘 |

完整参数（含 OCR 区域、字体样式、项目管理）：`reference/parameters.md`

## 输出

`{输出目录}/{原文件名去扩展}_{目标语言}.mp4`，例如 `video_en.mp4`。
加 `--no-burn-subtitle` 时只产出 SRT。

## 任务管理

```bash
python3 scripts/translate.py --list-projects
python3 scripts/translate.py --list-tasks --project-id <项目ID>
python3 scripts/translate.py --query <任务ID> --project-id <项目ID>
python3 scripts/translate.py --delete-project <项目ID>
python3 scripts/translate.py --update-task <任务ID> \
    --update-type sourceSubtitle|targetSubtitle --new-subtitle-file <新字幕.srt>
```

## 批量与网盘

- 批量：`--video a.mp4 b.mp4 c.mp4`，同一份配置跑全部文件。逐个文件独立成败，把失败项单独列出，不要因一个失败重跑全部（重复计费）。
- 网盘输入：`--netdisk <网盘路径>`，需已安装并 `bdpan login` 的 bdpan CLI。

## 限制

- 单文件 ≤ 5GB；字幕文件仅 SRT。
- 格式：mp4/mpeg/mpg/dat/avi/mov/asf/wmv/navi/3gp/mkv/flv/f4v/rmvb/rmhd/webm/hddvd/blue-ray/qsv/ts/mxf。
- 语言：zh / zh-TW / en / ja / ko / de / fr / ru / th / ar / es / pt。