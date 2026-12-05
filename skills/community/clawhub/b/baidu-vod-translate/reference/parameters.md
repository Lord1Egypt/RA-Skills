# 视频翻译完整参数

来源：`scripts/translate.py` 的 argparse 定义。所有参数均为可选参数（`--` 开头），**没有位置参数**。

## 操作类型（互斥使用）

| 参数 | 说明 |
|---|---|
| `--video PATH [PATH ...]` | 本地视频路径，支持多个 |
| `--netdisk PATH` | 网盘视频路径（需 bdpan CLI 已登录） |
| `--query TASK_ID` | 查询单个任务（需配合 `--project-id`） |
| `--list-tasks` | 查询任务列表（需配合 `--project-id`） |
| `--list-projects` | 查询项目列表 |
| `--delete-project PROJECT_ID` | 删除项目 |
| `--update-task TASK_ID` | 修改任务字幕（需 `--update-type` + `--new-subtitle-file`） |

## 语言

`--source` / `--target`，取值：`zh` `zh-TW` `en` `ja` `ko` `de` `fr` `ru` `th` `ar` `es` `pt`。
处理视频时两者必填。**不支持 auto / 自动识别。**

## 翻译类型

| 参数 | 默认 | 说明 |
|---|---|---|
| `--subtitle` | `True` | 字幕翻译，默认开启，无需显式传 |
| `--speech` | 关 | 语音翻译（配音） |

## 字幕来源与烧录

| 参数 | 默认 | 说明 |
|---|---|---|
| `--subtitle-source ocr\|asr\|user` | `ocr` | 字幕识别方式 |
| `--subtitle-file PATH` | 无 | `user` 模式下的对白字幕（SRT） |
| `--intro-subtitle-file PATH` | 无 | `user` 模式下的介绍字幕（SRT） |
| `--no-burn-subtitle` | 关 | 不烧录，只产出 SRT |
| `--no-erase-subtitle` | 关 | 不擦除原字幕（保留双语） |

## OCR 区域

| 参数 | 默认 | 说明 |
|---|---|---|
| `--ocr-areas X,Y,W,H[,START,END]...` | 无 | 识别区域，可多组；时间范围单位为秒 |
| `--ocr-region-iou 0\|1` | `1` | `1` 完全覆盖才识别，`0` 有交集即识别 |
| `--text-types dialog\|castName\|castDescription\|other...` | 无 | 限定识别的字幕类型 |

## 原字幕擦除

| 参数 | 默认 | 说明 |
|---|---|---|
| `--erase-mode global\|dialog\|manual` | `global` | 擦除模式 |
| `--erase-areas X,Y,W,H[,START,END]...` | 无 | 擦除区域，可多组；时间范围单位为秒 |
| `--erase-model v3\|v4` | `v4` | 擦除模型 |

`--no-erase-subtitle` 时以上配置不生效。

## 字幕样式

不传时使用括号内默认值，最终以 `fontConfig.dialog` 下发。

| 参数 | 默认 | 说明 |
|---|---|---|
| `--font-family Hei\|Song\|Kai` | `Hei` | 黑体 / 宋体 / 楷体 |
| `--font-size PX` | 无 | 字号（像素） |
| `--font-color #RRGGBBAA` | `#FFFFFFFF` | 字体颜色 |
| `--font-outline-color #RRGGBBAA` | `#000000FF` | 描边颜色 |
| `--font-outline-thickness PX` | `1` | 描边宽度 |
| `--font-bold` / `--font-italic` | 关 | 加粗 / 斜体 |
| `--font-underline` / `--font-strike-out` | 关 | 下划线 / 删除线 |
| `--font-alignment left\|center\|right` | `center` | 对齐 |
| `--font-spacing PX` | `0` | 字间距 |
| `--font-line-spacing N` | `0` | 行间距（字号倍数） |
| `--font-bg-color #RRGGBBAA` | `#00000000` | 字幕区域背景 |
| `--font-text-bg-color #RRGGBBAA` | `#00000000` | 逐行背景 |
| `--font-padding PX` | `0` | 区域内边距 |

## 配音

| 参数 | 默认 | 说明 |
|---|---|---|
| `--tts-type VOICE_CLONE\|AI_DUB` | 无 | **仅在 `--speech` 时生效** |
| `--voice-id ID` | 无 | `AI_DUB` 时指定音色 |

## 项目 / 任务管理

| 参数 | 默认 | 说明 |
|---|---|---|
| `--project-id ID` | 无 | 查询任务时必填 |
| `--project-type ShortSeries\|Ecommerce` | `ShortSeries` | 项目类型 |
| `--media-id ID` | 无 | 按媒资筛选 |
| `--project-name NAME` | 无 | 项目名称筛选 |
| `--marker CURSOR` | 无 | 分页游标 |
| `--max-size N` | `10` | 每页数量 |
| `--update-type sourceSubtitle\|targetSubtitle` | 无 | 配合 `--update-task` |
| `--new-subtitle-file PATH` | 无 | 配合 `--update-task` |

## 输出

| 参数 | 默认 | 说明 |
|---|---|---|
| `--output-dir DIR` | `./output` | 输出目录 |
| `--upload-netdisk` | 关 | 上传结果到网盘 |
| `--netdisk-dir DIR` | `translated` | 网盘目标目录 |
| `--no-wait` | 关 | 不等待任务完成 |
| `--debug` | 关 | 调试输出 |