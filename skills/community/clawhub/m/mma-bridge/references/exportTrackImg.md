# exportTrackImg API

## 描述

导出指定流星轨迹的轨迹图。`filePath` 传目录时自动生成文件名；传 `.jpg`/`.jpeg` 文件时直接作为输出路径。导出为异步任务，接口会立即返回已提交状态。

## 命令

```bash
mma post --method exportTrackImg --data-file <filePath>
```

## 请求参数

| 参数名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| id | 字符串 | 是 | 流星结果的 ID（通过 `getDataList` 获取） |
| filePath | 字符串 | 是 | **原始绝对路径**：目录，或 `.jpg`/`.jpeg` 文件路径。**不要做 URI 编码**；相对路径会被拒绝 |
| addRedRectToImg | 布尔值 | 否 | 是否在轨迹图上添加红色矩形框；默认从设置中读取 |

## 示例

```bash
# 导出到指定目录（自动生成文件名）
echo '{"id": "1769618931207054146177863687894316", "filePath": "C:/Users/username/output"}' > data.json
mma post --method exportTrackImg --data-file data.json

# 导出到指定 jpg 文件路径 + 添加红色矩形框
echo '{"id": "1769618931207054146177863687894316", "filePath": "C:/Users/username/output/track.jpg", "addRedRectToImg": true}' > data.json
mma post --method exportTrackImg --data-file data.json

# 指定端口
echo '{"id": "1769618931207054146177863687894316", "filePath": "C:/Users/username/output"}' > data.json
mma post --method exportTrackImg --port 9000 --data-file data.json
```

## 响应格式

成功：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "finalFilePath": "C:/Users/username/output/流星轨迹_2026-03-15.jpg",
    "msg": "导出中...",
    "summary": "已经提交导出任务了，请稍候前往C:/Users/username/output/流星轨迹_2026-03-15.jpg查看，通常导出轨迹图不会超过5秒"
  }
}
```

id 不存在：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "id 不存在：1769618931207054146177863687894316",
  "data": null
}
```

filePath 不是绝对路径：

```json
{
  "success": false,
  "code": "INVALID_PARAMS",
  "message": "参数错误：filePath 必须是绝对路径（原始路径，不要做 URI 编码）",
  "data": null
}
```

## 响应字段说明

- `finalFilePath` (字符串): 最终导出文件的完整路径
  - `filePath` 是目录时，自动生成文件名：`流星轨迹_yyyy-MM-dd.jpg`（本地时间；英文界面为 `Meteor_yyyy-MM-dd.jpg`）
  - `filePath` 是 `.jpg`/`.jpeg` 时，直接使用该路径
- `msg` (字符串): 状态消息，"导出中..."
- `summary` (字符串): 操作摘要，包含最终路径与预计时间

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 缺 `id`/`filePath`；`id` 不是字符串；`filePath` 不是字符串 / 不是绝对路径；`addRedRectToImg` 不是布尔值；包含未知参数 |
| `NOT_FOUND` | 该 `id` 不存在 |
| `NO_DATA` | 软件停留在首页（mode=0），没有可查询的数据 |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. `filePath` 必须是**原始绝对路径**（Windows 如 `C:/Users/username/output`，macOS 如 `/Users/username/output`）；服务端**不做 `decodeURIComponent`**，`%20` 等字符按字面处理
2. 目录路径下自动生成的文件名使用**本地日期** `yyyy-MM-dd`，不依赖系统全局日期补丁
3. 服务端**不检查目标目录是否存在**：目标目录不存在时导出会失败，请先自行创建目录
4. 导出是异步任务，提交后立即返回；通常 5 秒内完成，可稍后检查 `finalFilePath` 是否存在
5. 必须确保 MMA 不在首页（mode=0）状态，否则返回 `NO_DATA`
6. `addRedRectToImg` 不传时使用系统设置中的默认值
