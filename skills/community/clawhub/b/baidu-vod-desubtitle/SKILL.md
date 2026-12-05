---
name: baidu-vod-desubtitle
description: 百度智能云VOD字幕擦除工具。支持从本地或网盘选取视频进行字幕擦除，支持全局/对白/自定义区域三种模式，支持批量处理文件夹中的视频，处理后可下载到本地或上传到网盘。当用户提及"字幕擦除"、"擦除字幕"、"去除字幕"、"去掉Logo"、"去水印"、"remove subtitles"、"remove watermark"时触发。百度智能云字幕擦除skill是付费使用，价格详见：https://cloud.baidu.com/doc/VOD/s/Zmheig5gv
---

# 百度智能云 VOD 字幕擦除

识别并擦除视频中的字幕 / Logo / 水印区域。

**付费服务，按处理时长计费。单个任务通常 5–15 分钟。**
**字幕擦除需要白名单权限**，未开通时报「权限不足」。

## 触发

字幕擦除 / 擦除字幕 / 去除字幕 / 消字幕 / 擦除 Logo / 去水印 / 去掉角标，或 remove subtitles、remove watermark。

## 硬性规则

1. **视频参数是 `--video`，不是位置参数。** `desubtitle.py video.mp4 ...` 会报 `unrecognized arguments`。
2. **不要前台同步等待。** 默认加 `--no-wait` 提交，拿到 task-id 后后台轮询。
3. **执行前必须让用户看到完整命令行并确认。** 付费且不可撤销。
4. **批量必须报费用。** N 个视频 = N 次计费，确认时明确写出数量。
5. **参数齐全时不要走完整问卷。** 展示命令 + 费用 → 一次确认 → 执行；只追问缺失项。提问用 AskUserQuestion，不可用时在回复里列编号选项。
6. **不要打印 AK/SK，也不要让用户贴进对话。** 只检查环境变量是否存在。
7. **`--time-range` 只能配合 `--mode manual` + `--areas` 使用。** `global` 模式单独给 `--time-range` 会被脚本拒绝。

## 执行前检查

按顺序执行，任一失败即停止并说明原因：

1. `BAIDU_VOD_AK` / `BAIDU_VOD_SK` 是否已设置（只判断存在，不打印值）。缺失 → 给控制台链接，让用户配置到 shell profile。
2. 视频路径存在、单文件 ≤ 5GB、格式受支持（见「限制」）。
3. 展示完整命令 + 「预计 X 分钟，按处理时长计费」（批量写「共 N 个视频，将产生 N 次计费」）→ 用户确认。
4. 加 `--no-wait` 提交，把脚本打印的查询命令原样转给用户。
5. 轮询任务状态；完成后确认输出文件存在且非空，把路径给用户。
6. 若返回「权限不足」→ 停止，给白名单开通入口，不要重试。

## 擦除方式

| 方式 | 参数 | 适用 |
|---|---|---|
| 全局擦除（默认） | `--mode global` | 综艺、广告、字幕位置不固定 |
| 对白擦除 | `--mode dialog` | 电影、剧集、访谈，只擦底部对白 |
| 自定义区域 | `--mode manual --areas "x,y,w,h"` | Logo、水印、角标、指定位置 |

`--areas` 可给多组，坐标单位为像素，格式 `x,y,宽,高`。
`--model v3|v4` 为擦除模型，默认 `v4`。

## 命令

```bash
python3 scripts/desubtitle.py --video <视频...> --mode <global|dialog|manual> [选项]
```

| 选项 | 默认 | 说明 |
|---|---|---|
| `--areas "x,y,w,h"...` | 无 | `manual` 模式必填，可多组 |
| `--time-range 开始ms 结束ms` | 无 | 仅 `manual` + `--areas` 可用 |
| `--model v3\|v4` | `v4` | 擦除模型 |
| `--output-dir DIR` | `./output` | 输出目录 |
| `--no-wait` | 关 | 提交后不等待，**默认应加** |
| `--upload-netdisk` / `--netdisk-dir DIR` | 关 / `desubtitled` | 结果回传网盘 |

完整参数：`reference/parameters.md`

## 输出

`{输出目录}/desubtitled_{原文件名}`，例如 `desubtitled_movie.mp4`。

## 任务管理

```bash
python3 scripts/desubtitle.py --list [--status READY|RUNNING|FINISHED|ERROR] [--media-id ID]
python3 scripts/desubtitle.py --query <任务ID>
python3 scripts/desubtitle.py --delete <任务ID> [<任务ID> ...]
```

## 批量与网盘

- 批量：`--video a.mp4 b.mp4 c.mp4`，同一份配置跑全部文件。逐个文件独立成败，把失败项单独列出，不要因一个失败重跑全部（重复计费）。
- 网盘输入：`--netdisk <网盘路径>`，需已安装并 `bdpan login` 的 bdpan CLI。

## 限制

- 单文件 ≤ 5GB。
- 格式：mp4/mpeg/mpg/dat/avi/mov/asf/wmv/navi/3gp/mkv/flv/f4v/rmvb/rmhd/webm/hddvd/blue-ray/qsv/ts/mxf。
- 需要白名单权限。