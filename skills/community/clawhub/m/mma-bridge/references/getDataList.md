# getDataList API

## 描述

根据筛选和排序条件获取流星检测数据列表。返回 `result` 表的全部字段（含 PR2 新增的 8 个过滤/时间字段），支持分页；`target` / `exif` / `video_size` / `filterMeta` 已解析为数组/对象，媒体字段原样内联。

## 命令

```bash
mma post --method getDataList --data-file <filePath>
```

## 请求参数

```json
{
  "isCollect": 1,
  "date": "2025-12-09",
  "type": [0],
  "meteorShower": ["4"],
  "orderBy": 0,
  "sort": "DESC",
  "pageSize": 10,
  "pageIndex": 1
}
```

| 参数名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| orderBy | 整数 | **是** | 排序字段编号 **0–7**，对应 `sortkey0`–`sortkey7`，从 `getFilterList` 的 `order.value[].command` 取得 |
| sort | 字符串 | **是** | 排序方向，只能是 `"ASC"` 或 `"DESC"` |
| pageSize | 整数 | 否 | 每页条数，**1–100**，默认 **10**（含 base64 媒体，建议小页翻页） |
| pageIndex | 整数 | 否 | 页码，从 **1** 开始，默认 1 |
| isCollect | 整数 | 否 | 收藏筛选：`0` 未收藏 / `1` 已收藏 |
| date | 字符串 | 否 | 日期筛选，格式 `yyyy-MM-dd`，值来自 `getFilterList` 的 `date.value[].timeShow`；**仅 mode=2/3/5 有效**，日期不存在时忽略该筛选 |
| type | 整数数组 | 否 | 结果类型筛选，元素范围 **0–6**（0 流星 1 飞机/卫星/火箭 2 红色精灵 3 闪电 4 丢弃的结果 5 虫子 6 其他）；不传或空数组表示全部。★ `getFilterList` 返回的 `type.value[].command` 是**字符串**，传入前必须用 `Number()` 转成数字，直接照抄字符串会返回 `INVALID_PARAMS` |
| meteorShower | 字符串数组 | 否 | 流星雨筛选，元素为 IAUNo（来自 `getFilterList` 的 `meteorShower.value[].IAUNo`） |
| withFiltered | 布尔值 | 否 | 默认 `false`：只返回正常结果（`filterState = 0`）。传 `true` 时**正常行 + 被自动过滤器留存的过滤行混排**（`filterState = 1`），`total_count` / 分页都是混排后的总数。过滤行字段见 `getDataDetail` / `docs/auto-filter-quarantine-plan.md` §10.2 |
| fields | 字符串数组 | 否 | 字段投影，例如 `["id","start_time","target"]`；只返回列出的字段（`id` 总会保留）。最多 100 个 |
| withMedia | 布尔值 | 否 | 默认 `true`；传 `false` 时去掉 `preview` / `thumb` / `largePreview` / `trackImg` / `source` |
| since | 数字 | 否 | 增量查询起始 epoch 毫秒，按 `sortkey7 >= since` 过滤 |
| until | 数字 | 否 | 增量查询结束 epoch 毫秒，按 `sortkey7 <= until` 过滤 |

`uuid` 由服务端自动注入/覆盖，不需要也不应该手动传。**除上表字段外出现其他参数会返回 `INVALID_PARAMS`**（包括未知参数、`orderBy`/`sort` 缺失、`pageSize` 超出 1–100 等）。

## 示例

```bash
echo '{"orderBy": 0, "sort": "DESC", "pageSize": 10, "pageIndex": 1}' > data.json
mma post --method getDataList --data-file data.json

# 指定端口 + 筛选流星类型
echo '{"type": [0], "orderBy": 1, "sort": "DESC", "pageSize": 20, "pageIndex": 1}' > data.json
mma post --method getDataList --port 9000 --data-file data.json

# 正常结果 + 被自动过滤器留存的过滤行混排
echo '{"orderBy": 0, "sort": "DESC", "pageSize": 10, "pageIndex": 1, "withFiltered": true}' > data.json
mma post --method getDataList --data-file data.json

# 只要少数字段、不要 base64 媒体（Web 看板推荐）
echo '{"orderBy": 0, "sort": "DESC", "pageSize": 20, "pageIndex": 1, "fields": ["id","start_time","outputStatus"], "withMedia": false}' > data.json
mma post --method getDataList --data-file data.json

# 增量：只要某时刻之后的新结果
echo '{"orderBy": 0, "sort": "ASC", "pageSize": 20, "pageIndex": 1, "since": 1730000000000}' > data.json
mma post --method getDataList --data-file data.json
```

## 响应格式

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "total_count": 42,
    "datalist": [
      {
        "id": "1769618931207054146177863687894316",
        "preview": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ...",
        "previewThread": 1,
        "trackImg": "C:/path/to/track.jpg",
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
    ],
    "pageIndex": 1,
    "pageSize": 10,
    "filters_applied": ["收藏", "结果类型", "归属流星雨"],
    "cost": "12ms",
    "msg": "查询成功",
    "summary": "这个接口根据请求的筛选和排序条件返回了具体的数据列表。",
    "suggested_actions": ["getDataDetail"]
  }
}
```

## 响应字段说明

- `success` (布尔值): 表示请求是否成功
- `message` (字符串): 状态消息
- `data` (对象): 包含实际信息
  - `total_count` (整数): 筛选后的**总条数**（不受分页影响）
  - `datalist` (数组): 当前页的数据；每条包含 `result` 表的**全部字段（42 列 + id）**
    - `id` (字符串): 结果唯一标识符
    - 媒体字段 `preview` / `thumb` / `largePreview` / `trackImg` / `source`：**原样内联**。是 data URL（`data:image/jpeg;base64,...`）就返回 data URL；是文件路径就返回路径
    - `exif` (对象): 已解析的 EXIF（无数据时为 `{}`）
    - `target` (数组): 已解析的检测目标数组（每个元素包含 `class` / `pt1` / `pt2` / `score` / `relative_brightness` / `aesthetic_score` / `meteorShower` 等字段）
    - `video_size` (数组): 已解析的视频尺寸，通常为 `[width, height]`（无数据时为 `[]`）
    - 时间 / 帧号：`start_time`、`end_time`、`start_frame`、`end_frame`、`basetime`、`actionGroupID`、`originTimeForStarMap`
    - 状态类：`trackImgStatus`（0未生成 1生成中 2成功 3失败 4已存储到硬盘）、`readExifStatus`（0未读取 1读取中 2完成 3失败）、`outputStatus`（0未导出 1导出中 2已导出）、`previewThread`、`status`、`collect`（0/1）、`loadFrom`、`previewStrategy`
    - 路径类：`recordFilePath`、`trackImgOutputPath`、`outputFilePath`、`outputName`、`sourceFileName`、`bigestTargetBase64Path`
    - 排序字段：`sortkey0`–`sortkey7`，以及 `sortkey7` 的来源字段 `detectedAt`（检出时间 epoch ms）
    - 错误信息：`trackImgError`、`captureImageError`
    - **过滤 / 时间字段（PR2）**：`filterState`（0 正常 / 1 被自动过滤器留存）、`filterReason`（`USER_RULE`）、`filterMeta`（已解析对象；空值/解析失败为 `null`；`filterState=0` 且 `filterMeta.rejected` 非空 = 部分 target 被拒的正常行）、`filteredAt` / `restoredAt`（epoch ms，0=未过滤/未恢复）、`eventTimeMs`（绝对事件时刻 epoch ms，0=未知）、`eventOffsetMs`（片段内偏移，恒有值）、`eventTimeRefMs`（时间基准，0=未知；ref>0 时 `eventTimeMs = eventTimeRefMs + eventOffsetMs`）
    - ★ **只返回 `result` 表中真实存在的列**；数据库里没有的派生字段不会出现，旧库遗留列 `bigestTargetBase64` 在读取时被删除
  - `pageIndex` (整数): 当前页码，从 1 开始
  - `pageSize` (整数): 当前每页条数
  - `filters_applied` (数组): 实际生效的筛选项，元素为 `"收藏"` / `"日期"` / `"结果类型"` / `"归属流星雨"`
  - `cost` (字符串): 查询耗时，如 `"12ms"`
  - `msg` (字符串): 状态消息，"查询成功"
  - `summary` (字符串): 接口摘要
  - `suggested_actions` (数组): 建议的后续操作，`["getDataDetail"]`

## 错误码

| code | 触发条件 |
|---|---|
| `INVALID_PARAMS` | 未知参数；`orderBy` 缺失/非整数/超 0–7；`sort` 缺失/非 ASC/DESC；`pageSize` 非 1–100 整数；`pageIndex` 非 ≥1 整数；`type` 元素非 0–6 整数；`meteorShower` 元素非非空字符串；`isCollect` 非 0/1；`date` 非 `yyyy-MM-dd`；`withFiltered` 非布尔值 |
| `NO_DATA` | 软件停留在首页（mode=0），没有可查询的数据 |
| `INTERNAL_ERROR` | 数据库查询异常等未预期错误 |

## 注意事项

1. `orderBy` 和 `sort` 是**必填**参数，不传会返回 `INVALID_PARAMS`；`orderBy` 是数字 0–7（不是字段名）
2. `pageSize` 最大 100（不是 500）；默认 10
3. `date` 只有 mode=2/3/5 有效；其他模式忽略该筛选
4. 响应含 base64 媒体字段，单页 100 条可能达到十余 MB；**建议用小页（默认 10）翻页**
5. 返回的每条数据字段与 `getDataDetail` 基本一致（`getDataDetail` 返回单行，本接口返回数组 + 分页元信息）
6. 默认看不到被自动过滤器留存的过滤行（`filterState = 1`）；要回看请传 `withFiltered: true`。过滤行的 `actionGroupID` 在 mode 1 为 `null`（没有场次），选了 `date` 筛选时查不到它们
