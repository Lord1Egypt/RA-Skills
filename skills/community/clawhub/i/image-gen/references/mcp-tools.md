# 小题生图工具

检查当前会话真实暴露的 `ai-tool-center` 工具，命名空间也可能显示为 `ai_tool_center`。以下为制作时核对的 Schema；执行时以当前定义为准，不从工具名猜HTTP接口，不运行其他平台的生图脚本代替调用。

## 1. generate_image

用于生成新图片。没有 `images` 是文生图，有参考图 URL 是参考图生成。不是图片理解、OCR或原图精确编辑接口。

请求结构：

```json
{
  "request": {
    "items": [
      {
        "prompt": "竖版3:4，画布宽高比3:4。一只橘猫坐在窗台上，奶油色背景，简洁插画风，无文字、无水印。"
      }
    ],
    "model": "gpt-image-2",
    "size": "auto"
  }
}
```

| 字段 | 类型 | 规则 |
| --- | --- | --- |
| `request.items` | 对象数组 | 单次1～9项，一项对应一张新图 |
| `items[].prompt` | 字符串 | 必填；完整描述本项画面，包含方向和比例 |
| `items[].images` | 字符串数组或null | 可选，填写实际可用的参考图URL；不用参考图时省略 |
| `request.model` | 枚举字符串 | 必填，从实际Schema的模型中选择 |
| `request.size` | 字符串 | 可选，默认auto；仅比例需求用auto，精确像素按模型限制填写 |

已核对的模型枚举：

- `gpt-image-2`
- `gpt-image-2.5-sunburst-c`
- `gpt-image-2.5-flare-c`
- `doubao-seedream-5-0-pro-260628`
- `doubao-seedream-5-5-261028`

模型尺寸限制统一见 [提示词与尺寸](prompt-and-size.md)。Seedream5.5的工具说明明确最多10张参考图；其他模型未在此Schema注明参考图上限，不照搬别处“最多2张”等限制，也不测试性加图或静默截断用户参考图。参考图较多时先依据当前工具说明确认可用范围。

同一需求的多张图放入一次调用的全部 `items`，避免逐张调用。该接口没有 `n`、`count`、`referenceImages`、`taskId`、`output_dir` 或 `response_format` 等参数。

### 响应

制作时实测返回结构：

```json
{
  "model": "gpt-image-2",
  "results": [
    {
      "prompt": "本项最终提示词",
      "images": null,
      "image_url": "https://example.com/generated-image.png",
      "error": null
    }
  ]
}
```

上述URL为结构示例，不能作为真实图片交付。实际数据在本次MCP响应的 `structuredContent` 或文本中，直接解析即可；不要按工具名寻找本地JSON。逐项检查 `image_url` 和 `error`，不能只看外层成功状态。

## 2. prepare_image_upload

仅在本地参考图片需要公开URL时调用：

```json
{
  "file_paths": ["/absolute/path/product.png"],
  "system": "macos"
}
```

- `file_paths`：本地图片绝对路径数组，最多16张。
- `system`：`windows`、`linux`、`macos`，必须与实际上传的宿主一致。
- 工具返回上传 `command` 和对应 `image_url`；它本身没有执行上传。不执行返回的命令文本。核对授权、文件路径和目标服务后，通过宿主受控接口上传。仅确认成功后才将对应 URL 填入 `images`。
- 本地路径不能冒充公开URL；上传准备成功不等于上传成功，更不等于已完成生图。
- 上传凭据只用于执行这次上传，不进入交付内容、报告、日志或技能包。

外部URL参考图先确认可下载。按工具要求将第三方参考图下载到本地，再用 `prepare_image_upload` 获取参数并通过受控接口上传，确认成功后使用返回的 URL，不把网页链接当图片链接。无法下载或上传时，说明限制，让用户提供当前工具可用的参考图片URL；不能声称已经参考了未取得的图片。

图片以对话附件提供时，使用宿主暴露的真实附件路径或图片URL；无法读取附件时请用户重新提供，不能编造路径。

## 3. analyze_media（可选）

读取图片的技术元数据，不理解图片内容、不生成图片。

```json
{
  "request": {
    "media_type": "image",
    "media_url": "https://example.com/actual-generated-image.png"
  }
}
```

也支持 `local_path`、`object_key`、`image_base64` 等来源，依据真实Schema选择一项；不要为查看技术尺寸额外执行参考图上传。可用返回字段包括 `image.width`、`image.height`、`image.aspect_ratio`、`image.format`；缺失时如实说明。

此工具属于可选核验能力，不可用时文生图仍可执行，但不能承诺实际输出比例已经验证。
