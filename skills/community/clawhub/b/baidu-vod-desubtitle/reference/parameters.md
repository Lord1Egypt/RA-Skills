# 字幕擦除完整参数

来源：`scripts/desubtitle.py` 的 argparse 定义。所有参数均为可选参数（`--` 开头），**没有位置参数**。

## 操作类型（互斥使用）

| 参数 | 说明 |
|---|---|
| `--video PATH [PATH ...]` | 本地视频路径，支持多个 |
| `--netdisk PATH` | 网盘视频路径（需 bdpan CLI 已登录） |
| `--query TASK_ID` | 查询单个任务 |
| `--list` | 查询任务列表 |
| `--delete TASK_ID [TASK_ID ...]` | 删除任务，支持多个 |

## 擦除参数

| 参数 | 默认 | 说明 |
|---|---|---|
| `--mode global\|dialog\|manual` | `global` | 擦除模式 |
| `--areas X,Y,W,H [X,Y,W,H ...]` | 无 | 擦除区域（像素），`manual` 模式必填，可多组 |
| `--time-range START_MS END_MS` | 无 | 时间范围（毫秒），**仅 `manual` + `--areas` 可用** |
| `--model v3\|v4` | `v4` | 擦除模型 |

`global` 模式单独指定 `--time-range` 会被脚本拒绝，需改用 `manual` 并给出 `--areas`。

## 任务列表筛选

| 参数 | 默认 | 说明 |
|---|---|---|
| `--media-id ID` | 无 | 按媒资 ID 筛选 |
| `--status READY\|RUNNING\|FINISHED` | 无 | 按状态筛选 |
| `--marker CURSOR` | 无 | 分页游标 |
| `--max-size N` | `10` | 每页数量 |

## 输出

| 参数 | 默认 | 说明 |
|---|---|---|
| `--output-dir DIR` | `./output` | 输出目录 |
| `--upload-netdisk` | 关 | 上传结果到网盘 |
| `--netdisk-dir DIR` | `desubtitled` | 网盘目标目录 |
| `--no-wait` | 关 | 不等待任务完成 |
| `--debug` | 关 | 调试输出 |

输出文件命名：`desubtitled_{原文件名}`。