# getDataDetail API

## 描述

根据数据 ID 获取单条流星检测数据的详细信息。返回 `result` 表的全部字段（含 PR2 新增的 8 个过滤/时间字段），`target` / `exif` / `video_size` / `filterMeta` 已解析为数组/对象，媒体字段原样内联（不再转换成临时文件）。

★ 默认**查不到被自动过滤器留存的过滤行**（`filterState = 1`，返回 `NOT_FOUND`）；要回看必须传 `withFiltered: true`。

## 命令

```bash
mma post --method getDataDetail --data-file <filePath>
```

## 请求参数

```json
{
  "id": "12345",
  "withFiltered": false
}
```

## 参数说明

- `id` (字符串, 必需): 数据的唯一标识符，通过 `getDataList` 获取
- `withFiltered` (布尔值, 可选): 默认 `false`。`false` 时过滤行（`filterState = 1`）返回 `NOT_FOUND`；`true` 时放行过滤行（带 `filterState: 1`、`filterMeta` 等字段）。非法类型返回 `INVALID_PARAMS`
- `withMedia` (布尔值, 可选): 默认 `true`；传 `false` 时去掉 `preview` / `thumb` / `largePreview` / `trackImg` / `source`
- `fields` (字符串数组, 可选): 字段投影（`id` 总会保留），最多 100 个

## 示例

```bash
echo '{"id": "12345"}' > data.json
mma post --method getDataDetail --data-file data.json

# 指定端口
mma post --method getDataDetail --port 9000 --data-file data.json
```

## 响应格式

成功时 `data` 就是**数据行本身**（不再套一层 `data.data`）：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "id": "12345",
    "preview": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ...",
    "previewThread": 1,
    "trackImg": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ...",
    "trackImgStatus": 2,
    "trackImgOutputPath": "C:/path/to/output/流星轨迹_2025-12-09.jpg",
    "trackImgError": "",
    "exif": {
      "camera": {
        "make": "Canon",
        "model": "EOS 6D"
      },
      "exposure": {
        "exposureTime": 30,
        "iso": 3200,
        "aperture": 2.8
      }
    },
    "readExifStatus": 2,
    "recordFilePath": "C:/path/to/record/2025-12-09_20-30.mp4",
    "collect": 1,
    "outputStatus": 2,
    "outputFilePath": "C:/path/to/output/meteor_001.mp4",
    "outputName": "meteor_001.mp4",
    "basetime": 1733721600000,
    "status": 1,
    "captureImageError": "",
    "actionGroupID": 1733721600000,
    "start_frame": 1000,
    "start_time": "00:06:57.000",
    "end_frame": 1050,
    "end_time": "00:06:59.700",
    "loadFrom": "live",
    "target": [
      {
        "class": 0,
        "pt1": [100, 200],
        "pt2": [300, 400],
        "score": 0.95,
        "relative_brightness": 0.8,
        "aesthetic_score": 0.7,
        "meteorShower": [
          {
            "radiant": {
              "IAUNo": "4",
              "name": "Geminids",
              "nameCN": "双子座流星雨"
            }
          }
        ]
      }
    ],
    "video_size": [1920, 1080],
    "source": "C:/path/to/source.raw",
    "sourceFileName": "IMG_0001.jpg",
    "thumb": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ...",
    "largePreview": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ...",
    "width": 1920,
    "height": 1080,
    "originTimeForStarMap": "2025-12-09T20:30:15.000Z",
    "sortkey0": 1733721600000,
    "sortkey1": 0.95,
    "sortkey2": 223.6,
    "sortkey3": 1,
    "sortkey4": 2.7,
    "sortkey5": 0.8,
    "sortkey6": 0.7,
    "sortkey7": 1733721612345,
    "detectedAt": 1733721612345,
    "bigestTargetBase64Path": "C:/path/to/biggest_target.jpg",
    "previewStrategy": "cameraJpg"
  }
}
```

id 不存在时：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "id 不存在：12345",
  "data": null
}
```

## 响应字段说明

- `success` (布尔值): 表示请求是否成功
- `message` (字符串): 状态消息
- `data` (对象): 单条数据行（`result` 表全部字段）
  - `id` (字符串): 结果唯一标识符
  - `preview` / `thumb` / `largePreview` / `trackImg` / `source`（字符串）: 媒体字段，**原样内联**。是 data URL 就返回 data URL；是文件路径就返回路径
  - `exif` (对象): EXIF 信息（无数据时为 `{}`）
  - `target` (数组): 检测目标数组（`class` / `pt1` / `pt2` / `score` / `relative_brightness` / `aesthetic_score` / `meteorShower` 等）
  - `video_size` (数组): 视频尺寸 `[width, height]`（无数据时为 `[]`）
  - `trackImgStatus` (整数): 0未生成 1生成中 2成功 3失败 4已存储到硬盘
  - `readExifStatus` (整数): 0未读取 1读取中 2完成 3失败
  - `outputStatus` (整数): 0未导出 1导出中 2已导出
  - `collect` (整数): 0未收藏 1已收藏
  - `recordFilePath` / `trackImgOutputPath` / `outputFilePath` / `outputName` / `sourceFileName` / `bigestTargetBase64Path`（字符串）: 相关文件路径
  - `basetime` / `actionGroupID` / `detectedAt`（整数）: 时间相关字段（epoch ms）
  - `start_frame` / `end_frame`（整数）: 开始/结束帧号
  - `start_time` / `end_time` / `originTimeForStarMap`（字符串）: 时间字段
  - `sortkey0`–`sortkey7`（数字）: 排序字段
  - `width` / `height`（整数）: 画面尺寸
  - `status` / `previewThread` / `loadFrom` / `previewStrategy`（整数/字符串）: 状态类字段
  - `trackImgError` / `captureImageError`（字符串）: 错误信息
  - **过滤 / 时间字段（PR2）**: `filterState`（0 正常 / 1 被自动过滤器留存）、`filterReason`（`USER_RULE`）、`filterMeta`（已解析对象；空值/解析失败为 `null`；`filterState=0` 且 `filterMeta.rejected` 非空 = 部分 target 被拒的正常行）、`filteredAt` / `restoredAt`（epoch ms，0=未过滤/未恢复）、`eventTimeMs`（绝对事件时刻 epoch ms，0=未知）、`eventOffsetMs`（片段内偏移，恒有值）、`eventTimeRefMs`（时间基准，0=未知；ref>0 时 `eventTimeMs = eventTimeRefMs + eventOffsetMs`）
  - ★ **只返回 `result` 表中真实存在的列**；数据库里没有的派生字段不会出现，旧库遗留列 `bigestTargetBase64` 在读取时被删除

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 缺 `id` / `id` 不是字符串 / `withFiltered` 非布尔值 / 包含未知参数 |
| `NO_DATA` | 软件停留在首页（mode=0），没有可查询的数据 |
| `NOT_FOUND` | 该 `id` 不存在；或该行是过滤行（`filterState = 1`）且未传 `withFiltered: true` |
| `INTERNAL_ERROR` | 未预期异常 |

## 注意事项

1. `id` 必须通过 `getDataList` 接口获取
2. 媒体字段是**内联**的（data URL 或路径），不再返回临时文件路径；直接解析即可使用
3. 如果软件处于首页（mode=0），返回 `success:false` + `code:"NO_DATA"`
4. 如果 `id` 不存在，返回 `success:false` + `code:"NOT_FOUND"`（毫秒级返回，不会是超时）
5. 过滤行（`filterState = 1`）默认按不存在处理：`exportTrackImg` / `exportGroupVideo` / `adjustResult` 等按 id 的方法对它们一律返回 `NOT_FOUND`；只能通过 `getDataList` / `getDataDetail` + `withFiltered: true` 读取
