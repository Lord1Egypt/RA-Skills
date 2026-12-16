# analyzeVideoFile API

## 描述

分析单条视频文件。传入视频文件路径，服务端先校验视频信息（容器/编码/时长），通过后自动开始分析。

## 命令

```bash
mma post --method analyzeVideoFile --data-file <filePath>
```

## 请求参数

```json
{
  "filepath": "C:/path/to/video.mp4"
}
```

## 参数说明

- `filepath` (字符串, 必填): 视频文件的完整路径，支持中文路径，无需转义
- 出现未知参数会返回 `INVALID_PARAMS`

## 前置条件

- 当前软件必须停留在**首页（mode=0）**，否则返回 `MODE_NOT_ALLOWED`

## 支持的视频格式

- 容器格式（ffprobe `format_long_name`）: `QuickTime / MOV`、`Matroska / WebM`
- 编码（`codec_name`）: `h264` 或 `hevc`
- **不支持** HEVC `yuv422p10le`（需要自行转成 h264 的 mp4）
- 无法获取视频时长时返回不支持

## 响应格式

成功（视频检查通过；约 2 秒后自动开始分析）：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "data": "analyzing",
    "msg": "视频分析中",
    "summary": "视频检查通过，已加载完成",
    "suggested_actions": []
  }
}
```

文件不存在：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "文件不存在：C:/path/to/video.mp4",
  "data": null
}
```

格式/编码不支持：

```json
{
  "success": false,
  "code": "UNSUPPORTED_VIDEO",
  "message": "视频编码不支持分析，当前视频编码为vp9，请自行将视频转换为h264编码的mp4格式",
  "data": null
}
```

当前不在首页：

```json
{
  "success": false,
  "code": "MODE_NOT_ALLOWED",
  "message": "当前状态不允许分析视频，必须在首页（mode=0）时才能分析视频",
  "data": null
}
```

## 响应字段说明

成功时 `data`：

- `data` (字符串): 固定为 `"analyzing"`
- `msg` (字符串): "视频分析中"
- `summary` (字符串): "视频检查通过，已加载完成"
- `suggested_actions` (数组): 空数组

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 缺 `filepath` / 不是非空字符串 / 包含未知参数 |
| `MODE_NOT_ALLOWED` | 当前不在首页（mode≠0） |
| `NOT_FOUND` | 文件不存在 |
| `UNSUPPORTED_VIDEO` | ffprobe 读取失败、无视频轨道、容器/编码/时长不支持 |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. 视频检查通过后等待约 2 秒自动开始分析
2. 如果视频格式或编码不支持，需自行转换为 h264 编码的 mp4 格式
3. 视频时长无法获取时也会返回 `UNSUPPORTED_VIDEO`
4. 视频分析不支持通过 `stopAnalyze` 停止（该接口只适用于直播/摄像头/推流）
