# getCurrentInfo API

## 描述

获取 Meteor Master AI 的当前信息，包括：工作模式、分析状态、当前文件/直播信息、媒体服务器端口、版本信息，以及当前实例支持的 API 方法列表。

**建议每次会话先调用本接口**，用 `appVersion` / `bridgeProtocolVersion` / `minCliVersion` / `minSkillVersion` 自检版本是否满足要求。

## 命令

```bash
mma post --method getCurrentInfo
```

无请求参数，`--data-file` 可以省略（省略等价于 `{}`）。

## 请求参数

无。

## 响应格式

```json
{
  "success": true,
  "message": "Request completed",
  "data": {
    "uuid": "17ff364f",
    "mode": 1,
    "workingStatus": 0,
    "path": "C:/path/to/video.mp4",
    "pathInfo": {},
    "liveMetaData": {},
    "videoMetaData": {
      "codec_name": "hevc",
      "width": 1920,
      "height": 1080,
      "pix_fmt": "yuv420p",
      "avg_frame_rate": "12/1"
    },
    "imageList": [
      {
        "id": "a1b2c3",
        "source": "C:/path/to/image1.raw",
        "preview": "C:/path/to/image1.jpg",
        "thumb": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ..."
      }
    ],
    "recordFolderPath": "C:/path/to/record/folder",
    "haveMask": true,
    "starMapData": {
      "aspectRatio": 1.7777777777777777,
      "azimuth": 29.098903781765063,
      "cameraRotationZ": 0,
      "cameraType": "normal",
      "elevation": 17.289377736521303,
      "fisheyeStrength": 0.5,
      "focalLength": 20,
      "latitude": "28",
      "longitude": "100",
      "shootTime": "2026-01-13T04:47:19.553Z"
    },
    "totalNum": 42,
    "useTime": 4,
    "currentVideoTime": 60,
    "playing": true,
    "isMuted": false,
    "mediaServerRTMPPort": 5000,
    "mediaServerHTTPPort": 7000,
    "appVersion": "5.15.0",
    "bridgeProtocolVersion": "2.0.0",
    "minCliVersion": "2.0.0",
    "minSkillVersion": "2.0.0",
    "supportMMABridgeMethods": [
      "getCurrentInfo",
      "getFilterList",
      "getDataList",
      "getDataDetail",
      "exportTrackImg",
      "exportGroupVideo",
      "deleteGroup",
      "collect",
      "incollect",
      "adjustResult",
      "addResult",
      "analyzeVideoFile",
      "analyzeImageFolder",
      "analyzeLiveStream",
      "stopAnalyze",
      "getStatus",
      "getStatistics",
      "getDiagnostics",
      "stopVideoAnalysis",
      "stopImageAnalysis",
      "setPlayback",
      "seekVideo",
      "getCameras",
      "analyzeCamera",
      "getLiveSources",
      "saveLiveSource",
      "deleteLiveSource",
      "testLiveSource",
      "getProjectInfo",
      "saveProject",
      "getTimerStatus",
      "setTimerConfig",
      "startTimer",
      "stopTimer"
    ],
    "msg": "查询成功",
    "summary": "获取MMA实例的当前状态信息，包括工作模式、分析状态、视频信息、直播数据等，但不包括具体识别结果的详细数据。"
  }
}
```

## 响应字段说明

- `success` (布尔值): 表示请求是否成功
- `message` (字符串): 状态消息
- `data` (对象): 包含实际信息
  - `uuid` (字符串): 当前 MMA 实例的唯一标识符
  - `mode` (整数): 当前所在的模式（输入源选择）
    - 0: 开始界面
    - 1: 分析视频模式
    - 2: 分析直播模式
    - 3: 分析摄像头模式
    - 4: 分析图片序列模式
    - 5: 向 MMA 推流模式
  - `workingStatus` (整数): 当前工作状态
    - 0: 初始状态
    - 2: 视频读取完毕（就绪，等待开始分析）
    - 3: 分析中
    - 4: 分析已结束
    - 5: 直播分析中
  - `path` (字符串): 当前输入路径
    - mode=1 时为视频文件的路径
    - mode=4 时为图片序列文件夹的路径
  - `pathInfo` (对象): 直播 / 摄像头 / 推流相关信息（mode=2/3/5 时有值），包含 `title`、`path`、`useProxy`、`httpProxy`、`mark`、`longitude`、`latitude`、`defaultMaskPath`、`autoConnectThis`、`actionAfterAutoConnect`、`otherArg` 等字段；其中 `starMapData` 是记录在配置文件中的默认星图参数（以 `data.starMapData` 为准）
  - `liveMetaData` (对象): 直播流元数据（由 ffprobe 读取；字段随流来源而定，直播时长为 0）
  - `videoMetaData` (对象): 本地视频元数据（由 ffprobe 读取的原始字段，如编码、宽高、像素格式、帧率、时长等）
  - `imageList` (数组): 图片序列列表（mode=4 时有效）
    - `source` (字符串): 原始图片文件路径
    - `preview` (字符串): JPG 格式预览图路径
    - `thumb` (字符串): 缩略图（base64 data URL）
  - `recordFolderPath` (字符串): 点击开始监控直播后指定的缓存文件夹路径
  - `haveMask` (布尔值): 是否设置了蒙版
  - `starMapData` (对象): 夜空标定后的相机参数（`aspectRatio` / `azimuth` / `cameraRotationZ` / `cameraType` / `elevation` / `fisheyeStrength` / `focalLength` / `latitude` / `longitude` / `shootTime`）
  - `totalNum` (整数): 当前分析出来的流星结果总数
  - `useTime` (数字): 分析耗时，单位秒
  - `currentVideoTime` (浮点数): 当前播放时间（秒）
  - `playing` (布尔值): 当前是否在播放
  - `isMuted` (布尔值): 当前是否静音
  - `mediaServerRTMPPort` (整数 | 空字符串): 媒体服务器 RTMP 接收端口的**真实值**。外部视频流经 ffmpeg 转码后推送到 `rtmp://localhost:{mediaServerRTMPPort}/live/MeteorMaster`；媒体服务器尚未启动时该字段为空字符串 `""`
  - `mediaServerHTTPPort` (整数 | 空字符串): 媒体服务器 HTTP 输出端口的**真实值**，直播画面经 `http://localhost:{mediaServerHTTPPort}/live/MeteorMaster.flv` 输出；媒体服务器尚未启动时该字段为空字符串 `""`
  - `appVersion` (字符串): Meteor Master AI 应用版本号
  - `bridgeProtocolVersion` (字符串): 协议版本，当前为 `"2.0.0"`
  - `minCliVersion` (字符串): 服务端要求的最低 CLI 版本，当前为 `"2.0.0"`
  - `minSkillVersion` (字符串): 服务端要求的最低 skill 版本，当前为 `"2.0.0"`
  - `supportMMABridgeMethods` (数组): 当前 MMA 版本支持的 MMABridge 方法名（基础 15 个 + P0/P1 新增 19 个 + P2 新增 18 个 + Phase 3 新增 10 个 + 定时任务日志 2 个 + 定时计划 2 个 = 66 个；与 `api_spec.md` 的方法表一致。上面示例只列到 P0/P1，实际以返回值为准）
  - `msg` (字符串): 状态消息，"查询成功"
  - `summary` (字符串): 接口摘要

## 错误码

| code | 触发条件 |
|---|---|
| `INTERNAL_ERROR` | 未预期异常（很少见） |

## 注意事项

1. 本接口无参数；`--data-file` 可省略
2. 媒体端口在**媒体服务器启动后**才是整数；应用刚启动、还没开始任何直播/推流分析时可能是空字符串 `""`
3. `supportMMABridgeMethods` 可用于发现当前 App 支持的方法；如果某个方法不在其中，说明需要升级 App
