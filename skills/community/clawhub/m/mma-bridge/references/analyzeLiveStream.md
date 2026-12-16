# analyzeLiveStream API

## 描述

分析直播流。从已保存的直播地址列表（`livePathList.json`）中选择指定 `title` 的直播流，连接后自动开始分析。

## 命令

```bash
mma post --method analyzeLiveStream --data-file <filePath>
```

## 请求参数

```json
{
  "title": "我的直播"
}
```

## 参数说明

- `title` (字符串, 必填): 直播流的标题，用于从已保存的直播列表中查找
- 出现未知参数会返回 `INVALID_PARAMS`

## 前置条件

- 当前软件必须停留在**首页（mode=0）**，否则返回 `MODE_NOT_ALLOWED`
- 必须已在软件中「分析直播流」界面添加过直播地址（`livePathList.json` 存在且可读）

## 响应格式

成功（约 5 秒后自动开始分析）：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "data": "analyzing",
    "msg": "已启动直播流分析",
    "summary": "已选择直播流\"我的直播\"，即将开始分析",
    "suggested_actions": []
  }
}
```

未传入 / 传错 title：

```json
{
  "success": false,
  "code": "INVALID_PARAMS",
  "message": "参数格式错误：title 必须为非空字符串",
  "data": null
}
```

未找到指定标题的直播流（message 带可用标题列表）：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "未找到标题为\"xxx\"的直播流，可用标题：直播1, 直播2",
  "data": null
}
```

没有直播地址列表 / 读取失败：

```json
{
  "success": false,
  "code": "LIVE_LIST_MISSING",
  "message": "未找到可用的直播选项，请先在'分析直播流'中添加可用的直播地址",
  "data": null
}
```

## 响应字段说明

成功时 `data`：

- `data` (字符串): 固定为 `"analyzing"`
- `msg` (字符串): "已启动直播流分析"
- `summary` (字符串): 包含所选直播流标题
- `suggested_actions` (数组): 空数组

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 缺 `title` / 不是非空字符串 / 包含未知参数 |
| `MODE_NOT_ALLOWED` | 当前不在首页（mode≠0） |
| `LIVE_LIST_MISSING` | `livePathList.json` 不存在、读取失败或内容格式错误 |
| `NOT_FOUND` | `title` 不在已保存的直播地址列表中 |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. 连接成功后等待约 5 秒自动开始分析
2. 如果未传入 `title` 或未找到对应 `title`，会返回错误（`NOT_FOUND` 的 message 里带可用标题列表）
3. 直播地址需要事先在软件的「分析直播流」界面中添加
4. 支持 rtmp、srt、rtsp、http 协议的直播流地址
5. 当前已在分析中（mode≠0）时返回 `MODE_NOT_ALLOWED`
