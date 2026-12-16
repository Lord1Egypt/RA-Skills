# exportGroupVideo API

## 描述

导出指定流星轨迹对应的视频片段。导出为异步任务，接口会立即返回已提交状态；之后用 `getDataDetail` 轮询 `outputStatus` / `outputFilePath` 获取结果。

## 命令

```bash
mma post --method exportGroupVideo --data-file <filePath>
```

## 请求参数

| 参数名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| id | 字符串 | 是 | 流星结果的 ID（通过 `getDataList` 获取） |

## 示例

```bash
echo '{"id": "1769618931207054146177863687894316"}' > data.json
mma post --method exportGroupVideo --data-file data.json

# 指定端口
mma post --method exportGroupVideo --port 9000 --data-file data.json
```

## 响应格式

成功：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "msg": "导出中...",
    "summary": "已经提交导出任务了，请稍候调用getDataDetail接口来获取导出的状态(outputStatus)并获取导出的路径(outputFilePath)，如果长时间状态一直为0，则可能导出失败了。通常导出的过程不会超过30秒。",
    "suggested_actions": ["getDataDetail"]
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

## 响应字段说明

- `msg` (字符串): 状态消息，"导出中..."
- `summary` (字符串): 操作摘要，说明如何轮询导出状态
- `suggested_actions` (数组): 建议的后续操作，`["getDataDetail"]`

## 导出状态检查

导出任务提交后，用 `getDataDetail` 传入相同的 `id`，检查数据行中的 `outputStatus` 字段：

- `0`: 未导出
- `1`: 导出中
- `2`: 已导出（此时 `outputFilePath` 为导出后的视频文件路径）

`outputStatus` 长时间保持 `0`/`1` 说明可能导出失败，可以检查应用界面中的错误信息。

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 缺 `id` / `id` 不是字符串 / 包含未知参数 |
| `NOT_FOUND` | 该 `id` 不存在 |
| `NO_DATA` | 软件停留在首页（mode=0），没有可查询的数据 |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. 必须确保 MMA 不在首页（mode=0）状态，否则返回 `NO_DATA`
2. 导出是异步进行的，提交任务后会立即返回响应
3. 导出过程通常不超过 30 秒；通过 `getDataDetail` 的 `outputStatus` / `outputFilePath` 确认结果
4. 导出的视频文件保存在 MMA 的导出目录中，具体路径以 `outputFilePath` 为准
5. `outputStatus` 为 `1` 时不要重复提交导出（应用会忽略重复任务）
