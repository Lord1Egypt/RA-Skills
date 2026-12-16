# analyzeImageFolder API

## 描述

分析图片文件夹中的 jpg/jpeg 图片。传入文件夹路径，服务端读取所有 jpg/jpeg 文件后自动开始分析。

## 命令

```bash
mma post --method analyzeImageFolder --data-file <filePath>
```

## 请求参数

```json
{
  "folderpath": "C:/path/to/images"
}
```

## 参数说明

- `folderpath` (字符串, 必填): 图片文件夹的完整路径，支持中文路径，无需转义
- 出现未知参数会返回 `INVALID_PARAMS`

## 前置条件

- 当前软件必须停留在**首页（mode=0）**，否则返回 `MODE_NOT_ALLOWED`

## 支持的图片格式

- `jpg`
- `jpeg`

（不支持 png / raw 等其他格式）

## 响应格式

成功（约 2 秒后自动开始分析）：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "data": "analyzing",
    "msg": "图片分析中",
    "summary": "已加载10张图片，开始分析",
    "suggested_actions": []
  }
}
```

文件夹里没有 jpg/jpeg：

```json
{
  "success": false,
  "code": "NO_IMAGE",
  "message": "文件夹中没有找到jpg或jpeg格式的图片文件",
  "data": null
}
```

文件夹不存在：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "文件夹不存在：C:/path/to/images",
  "data": null
}
```

当前不在首页：

```json
{
  "success": false,
  "code": "MODE_NOT_ALLOWED",
  "message": "当前状态不允许分析图片，必须在首页（mode=0）时才能分析图片",
  "data": null
}
```

## 响应字段说明

成功时 `data`：

- `data` (字符串): 固定为 `"analyzing"`
- `msg` (字符串): "图片分析中"
- `summary` (字符串): 包含已加载的图片数量
- `suggested_actions` (数组): 空数组

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 缺 `folderpath` / 不是非空字符串 / 包含未知参数 |
| `MODE_NOT_ALLOWED` | 当前不在首页（mode≠0） |
| `NOT_FOUND` | 文件夹不存在 |
| `NO_IMAGE` | 文件夹内没有 jpg/jpeg 图片 |
| `INTERNAL_ERROR` | 读取文件夹异常等未预期错误 |

## 注意事项

1. 图片加载完成后等待约 2 秒自动开始分析
2. 只支持 jpg/jpeg；不支持 png、raw 等格式
3. 文件夹中未找到支持的图片文件时返回 `NO_IMAGE`
