# stopAnalyze API

## 描述

停止当前正在进行的直播 / 摄像头 / 推流分析。**只适用于 mode=2/3/5**；视频分析（mode=1）和图片序列分析（mode=4）不支持。

## 命令

```bash
mma post --method stopAnalyze
```

无请求参数，`--data-file` 可以省略（省略等价于 `{}`）。

## 请求参数

无。

## 前置条件

- 当前软件必须在直播分析模式（mode=2）、摄像头分析模式（mode=3）或推流模式（mode=5）

## 响应格式

成功：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "data": "stopped",
    "msg": "已停止分析",
    "summary": "已停止直播/摄像头/推流分析",
    "suggested_actions": []
  }
}
```

当前模式不允许停止：

```json
{
  "success": false,
  "code": "MODE_NOT_ALLOWED",
  "message": "当前状态不允许停止分析，必须在直播分析模式（mode=2）、摄像头分析模式（mode=3）或推流模式（mode=5）下才能停止分析",
  "data": null
}
```

## 响应字段说明

成功时 `data`：

- `data` (字符串): 固定为 `"stopped"`
- `msg` (字符串): "已停止分析"
- `summary` (字符串): "已停止直播/摄像头/推流分析"
- `suggested_actions` (数组): 空数组

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 包含未知参数（本接口不接受任何业务参数） |
| `MODE_NOT_ALLOWED` | 当前不在 mode=2/3/5 |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. 此接口只适用于直播/摄像头/推流分析模式的停止
2. 视频分析模式（mode=1）和图片序列分析模式（mode=4）不支持此接口
3. 停止操作会同时停止录像和分析
4. 本接口无参数，直接 `mma post --method stopAnalyze` 即可
