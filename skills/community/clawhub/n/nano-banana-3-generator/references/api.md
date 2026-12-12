# API 参考

## 端点

```
POST https://tokenra.io/v1beta/models/gemini-nano-banana-3:generateContent
Authorization: Bearer YOUR_API_KEY
Content-Type: application/json
```

## 请求体顶层字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `contents` | Content[] | 是 | 请求内容，单轮请求传一个 Content |
| `generationConfig` | GenerationConfig | 否 | 生成配置，图像生成主要用 `responseModalities` 和 `imageConfig` |
| `safetySettings` | SafetySetting[] | 否 | 安全过滤配置，每个分类最多传一个设置 |
| `systemInstruction` | Content | 否 | 系统级指令，适合放全局风格、限制和角色设定 |
| `response_format` | string | 否 | **网关扩展字段，非 Gemini 官方字段。** 可选 `b64_json`（默认）或 `url`（返回图片 URL）。设为 `url` 时网关把图片上传到对象存储并以 `fileData.fileUri` 返回；该字段在转发给上游前剥离，不会污染上游请求。 |

## Content

| 字段 | 类型 | 说明 |
|---|---|---|
| `role` | string | `user` 或 `model`，单轮请求建议传 `user` |
| `parts` | Part[] | 内容片段列表 |

## Part

| 字段 | 类型 | 说明 |
|---|---|---|
| `text` | string | 文字提示词，图像生成时描述期望画面 |
| `inlineData` | Blob | 内联图片，适合传本地文件（base64 编码） |
| `fileData` | FileData | 文件 URI 引用，适合传 HTTPS URL |

**inlineData 格式：**
```json
{
  "inlineData": {
    "mimeType": "image/png",
    "data": "BASE64_IMAGE_DATA"
  }
}
```

**fileData 格式：**
```json
{
  "fileData": {
    "mimeType": "image/png",
    "fileUri": "https://example.com/reference.png"
  }
}
```

`mimeType` 可省略（省略时使用响应头 `Content-Type`）。当 `fileData.fileUri` 是 HTTP/HTTPS URL 时，网关自动下载图片并转为 `inlineData` 转发给上游。

## generationConfig

| 字段 | 类型 | 说明 |
|---|---|---|
| `responseModalities` | string[] | 图像生成必须包含 `IMAGE`；如需同时返回说明文字传 `["TEXT", "IMAGE"]` |
| `imageConfig` | ImageConfig | 图像输出配置 |
| `candidateCount` | integer | 返回候选数量，图像模型建议保持默认 |
| `temperature` | number | 随机性控制，值越高越发散 |

## imageConfig

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `imageSize` | string | `1K` | 清晰度：`1K`、`2K`、`4K`、`8K` |
| `aspectRatio` | string | 模型策略 | 画面比例（见下方列表）；`UPSCALE` 任务时省略 |
| `background` | string | — | `TRANSPARENT`（透明 PNG）、`OPAQUE`（纯色不透明）、`AUTO`（模型决定） |
| `task` | string | — | 特殊任务：`UPSCALE`（图片放大）、`SVG_LAYERING`（返回分层 SVG） |

**支持的 aspectRatio 值：**

`1:1` `4:5` `5:4` `3:4` `4:3` `2:3` `3:2` `9:16` `16:9` `7:3` `1:4` `4:1` `1:8` `8:1` `21:9`

目标不在列表里时，选最接近的比例并告知用户。

## Nano Banana 3 特有能力

| 能力 | 用法 |
|---|---|
| 透明背景 PNG | `imageConfig.background = "TRANSPARENT"` |
| 8K 高清 | `imageConfig.imageSize = "8K"` |
| 图片放大（超分辨率） | `imageConfig.task = "UPSCALE"`，只传图片，省略 `aspectRatio`，`imageSize` 可选 `2K`/`4K`/`8K` |
| 可编辑 SVG 分层 | `imageConfig.task = "SVG_LAYERING"`，返回分层 SVG 和 PNG 预览 |
| 遮罩编辑 | 在 `contents[].parts[].imageMetadata.referenceType` 中将底图标为 `BASE_IMAGE`、同尺寸二值 PNG 遮罩标为 `MASK`，白色区域为可编辑区，最高支持 2K |
| 拆层/抠图/视觉分析 | 在 `parts[].text` 中描述需要的图层、抠图对象或输出类型（如实例分割图、深度图） |

## 完整请求示例

**文生图（1:1，透明背景）：**
```json
{
  "contents": [
    {
      "role": "user",
      "parts": [
        {
          "text": "A smiling banana astronaut sticker, thick white outline, flat cartoon shading, centered."
        }
      ]
    }
  ],
  "generationConfig": {
    "responseModalities": ["IMAGE"],
    "imageConfig": {
      "aspectRatio": "1:1",
      "imageSize": "2K",
      "background": "TRANSPARENT"
    }
  }
}
```

**改图（inlineData）：**
```json
{
  "contents": [
    {
      "role": "user",
      "parts": [
        {
          "text": "Replace only the background with a sunlit cafe interior. Keep the subject exactly."
        },
        {
          "inlineData": {
            "mimeType": "image/jpeg",
            "data": "BASE64_IMAGE_DATA"
          }
        }
      ]
    }
  ],
  "generationConfig": {
    "responseModalities": ["IMAGE"],
    "imageConfig": {
      "imageSize": "2K"
    }
  }
}
```

## 响应格式

```json
{
  "candidates": [
    {
      "content": {
        "parts": [
          {
            "inlineData": {
              "mimeType": "image/png",
              "data": "BASE64_IMAGE_DATA"
            }
          }
        ]
      },
      "finishReason": "STOP",
      "safetyRatings": [...]
    }
  ],
  "usageMetadata": {
    "promptTokenCount": 10,
    "totalTokenCount": 10
  },
  "modelVersion": "gemini-nano-banana-3-...",
  "responseId": "..."
}
```

当 `response_format=url` 时，图片 part 格式为：
```json
{
  "fileData": {
    "fileUri": "<对象存储 URL>",
    "mimeType": "image/png"
  }
}
```

**finishReason 常见值：**

| 值 | 含义 |
|---|---|
| `STOP` | 正常完成 |
| `SAFETY` | 文本内容触发安全过滤 |
| `IMAGE_SAFETY` | 图片内容触发安全过滤 |
| `MAX_TOKENS` | 超出最大 token 限制 |
| `NO_IMAGE` | 模型未能生成图片 |

## 常见错误码

| HTTP | status | 常见原因 | 处理建议 |
|---|---|---|---|
| 400 | INVALID_ARGUMENT | JSON 格式错误、`contents` 为空、`imageConfig` 取值不支持 | 检查请求体，先用最小请求体验证 |
| 401 | UNAUTHENTICATED | 未传 API Key、Key 无效或已过期 | 检查 `Authorization: Bearer YOUR_API_KEY`；重新运行 `init` |
| 403 | PERMISSION_DENIED | Token 被禁用、用户无权限、分组未授权该模型 | 检查账号、Token 和模型访问授权 |
| 404 | NOT_FOUND | 模型 ID 不存在或站点未启用该模型 | 确认模型 ID 为 `gemini-nano-banana-3` |
| 429 | RESOURCE_EXHAUSTED | 触发限流、额度不足或余额不足 | 降低并发，检查额度和余额 |
| 500 | INTERNAL | 网关内部错误或响应编码异常 | 稍后重试，保留 `responseId` 用于排查 |
| 503 | UNAVAILABLE | 没有可用上游通道或上游临时不可用 | 稍后重试，或在后台检查通道健康 |
