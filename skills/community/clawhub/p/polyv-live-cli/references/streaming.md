# 推流操作

## 概述

推流命令用于管理直播推流操作，包括获取推流凭证、开始/结束直播、监控直播质量等。

## 获取推流凭证

### 基本使用

```bash
# 获取RTMP地址和推流密钥
<CLI> stream get-key -c <频道ID>

# 输出：
# RTMP地址: rtmp://push.polyv.net/live/
# 推流密钥: <频道ID>-****-****-****-************
```

表格输出会脱敏显示推流密钥。用户明确需要完整推流凭证时，使用 JSON 输出。

### JSON输出（完整推流凭证）

```bash
<CLI> stream get-key -c <频道ID> -o json

# {
#   "rtmpUrl": "rtmp://push.polyv.net/live/",
#   "streamKey": "<频道ID>-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
#   "fullRtmpUrl": "rtmp://push.polyv.net/live/<频道ID>-xxxx-xxxx..."
# }
```

推流密钥用于 OBS、FFmpeg 等推流端接入直播频道，只提供给可信推流端，不要发到公开渠道或日志。

## 开始和结束直播

### 开始直播

```bash
# 开始直播推流
<CLI> stream start -c <频道ID>

# 输出：
# ✅ 直播已开始
# 频道ID: <频道ID>
# 状态: 直播中
```

### 结束直播

```bash
# 结束直播
<CLI> stream stop -c <频道ID>

# 输出：
# ✅ 直播已结束
# 频道ID: <频道ID>
# 状态: 已结束
```

## 直播方式

直播方式是频道的推流方式（接口字段 `streamType`），后台「新建直播」「批量新建」和频道设置里的叫法对应如下：

| 后台的「直播方式」 | `--stream-type` | 说明 |
|------|------|------|
| 直播 | `client` | 客户端推流。新建出来的频道都是这一种 |
| 伪直播 | `disk` | 用录制好的视频以直播形式播放 |
| 拉流直播 | `pull` | 从 `--pull-url <拉流地址>` 拉流，可用 `--pull-stream-time <13位毫秒时间戳>` 指定开始拉流的时间 |
| 音频直播 | `audio` | 只有声音 |

`channel create` 和 `channel batch-create` 建出来的都是 `client`：公开的创建接口没有这个字段，批量新建也一样。要换成伪直播，建完后对每个频道切换一次：

```bash
# 切成伪直播，再读回 streamType
<CLI> stream type-update -c <频道ID> --stream-type disk --force
<CLI> channel get -c <频道ID> -o json

# 改回普通直播
<CLI> stream type-update -c <频道ID> --stream-type client --force

# 批量新建两场，其中第一场要伪直播：先一次建完，再单独切它
<CLI> channel batch-create --channels-json '[{"name":"批次一","newScene":"alone","template":"portrait_alone","linkMicLimit":1},{"name":"批次二","newScene":"topclass","template":"topclass"}]' --force -o json
<CLI> stream type-update -c <第一场的频道ID> --stream-type disk --force
```

- `channel batch-create --channels-json` 是 JSON 数组，每个元素是一场直播，字段和 `channel create` 的接口参数同名：`name`、`newScene`、`template` 必填，可选 `linkMicLimit`（连麦人数）等；一次最多 30 场。`-o json` 返回 `{"success": true, "result": [...]}`，`result` 数组里每场的 `channelId` 就是频道号。
- 接口成功和失败都返回空字符串，命令打印的 `Stream type updated successfully` 不能当证据。切换后用 `channel get -c <频道ID> -o json` 读 `streamType`，是 `disk` 才算切过去。
- 直播过程中不能修改直播方式（接口约束）。
- `--stream-type` 只收 `client`、`pull`、`thirdpull`、`disk`、`audio`，其它值在发请求前就被拒：`stream type must be one of: client, pull, thirdpull, disk, audio`（退出码 1）。
- 切到伪直播只改推流方式，要播的视频另外配置：`stream disk-video add`，`stream disk-video list` 查看。

## 直播状态

### 单次状态查询

```bash
<CLI> stream status -c <频道ID>

# 输出包含：
# 状态: 直播中
# 时长: 00:45:32
# 帧率: 30
# 码率: 2500 kbps
# 观看人数: 127
```

### 持续监控

```bash
# 监控模式（每5秒刷新）
<CLI> stream status -c <频道ID> -w

# 按 Ctrl+C 停止
```

### JSON输出

```bash
<CLI> stream status -c <频道ID> -o json

# {
#   "status": "live",
#   "duration": 2732,
#   "fps": 30,
#   "bandwidth": 2500,
#   "viewerCount": 127
# }
```

## 推送视频文件

### 基本推送

```bash
# 推送本地视频文件到频道
# 需要安装 FFmpeg
<CLI> stream push -c <频道ID> -f /path/to/video.mp4
```

### 带质量验证

```bash
# 推送并实时验证质量
<CLI> stream push \
  -c <频道ID> \
  -f video.mp4 \
  --verify \
  --verification-interval 5 \
  --quality-threshold 20
```

### 显示观众链接

```bash
# 推送时显示观众观看链接
<CLI> stream push -c <频道ID> -f video.mp4 --show-viewer-links
```

## 直播质量验证

### 基本验证

```bash
# 验证直播质量（60秒）
<CLI> stream verify -c <频道ID>

# 输出包含：
# ✅ 直播质量报告
# 验证时长: 60秒
# 平均帧率: 29.5
# 平均码率: 2450 kbps
# 质量评分: 95%
```

### 扩展验证

```bash
# 2分钟验证，每5秒检测一次
<CLI> stream verify -c <频道ID> -d 120 -i 5
```

### 保存报告

```bash
# 保存验证报告到文件
<CLI> stream verify -c <频道ID> -s report.json -o json
```

### 验证选项

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `-d, --duration` | 验证时长（秒） | 60 |
| `-i, --interval` | 检测间隔（秒） | 10 |
| `-t, --quality-threshold` | 帧率警告阈值 | 15 |
| `--show-viewer-links` | 显示观众链接 | false |
| `-s, --save-report` | 保存报告到文件 | - |
| `-o, --output` | 输出格式 | table |

## 实时监控面板

### 基本监控

```bash
# 实时监控面板
<CLI> stream monitor -c <频道ID>

# 面板显示：
# ┌─────────────────────────────────────┐
# │ 📺 直播监控面板                      │
# ├─────────────────────────────────────┤
# │ 状态: 🔴 直播中                      │
# │ 时长: 00:32:15                      │
# │ 帧率: 30 | 码率: 2500 kbps          │
# │ 观看人数: 127                        │
# └─────────────────────────────────────┘
```

### 启用告警

```bash
# 启用质量告警
<CLI> stream monitor -c <频道ID> -r 3 --alerts

# 以下情况会告警：
# - 帧率低于阈值
# - 码率波动较大
# - 直播不稳定
```

### 监控选项

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `-r, --refresh` | 刷新间隔（秒） | 5 |
| `--alerts` | 启用质量告警 | false |
| `-o, --output` | 输出格式 | table |

## 配合 OBS Studio 使用

### 步骤1：获取推流凭证

```bash
<CLI> stream get-key -c <频道ID> -o json
```

### 步骤2：配置 OBS

1. 打开 OBS Studio
2. 进入 **设置** → **推流**
3. 将 **服务** 设置为 "自定义"
4. 将 **RTMP地址** 复制到 **服务器** 字段
5. 将 **推流密钥** 复制到 **串流密钥** 字段
6. 点击 **确定**

### 步骤3：开始直播

```bash
# 在保利威平台开始直播
<CLI> stream start -c <频道ID>

# 在 OBS 中点击"开始推流"

# 监控直播状态
<CLI> stream status -c <频道ID> -w
```

### 步骤4：结束直播

```bash
# 先在 OBS 中停止推流

# 然后在保利威平台结束直播
<CLI> stream stop -c <频道ID>
```

## 配合 FFmpeg 使用

### 直接使用 FFmpeg 推流

```bash
# 先获取推流凭证
<CLI> stream get-key -c <频道ID> -o json

# 使用 FFmpeg 推流
ffmpeg -re -i video.mp4 \
  -c:v libx264 -c:a aac \
  -f flv "rtmp://push.polyv.net/live/推流密钥"
```

### 或使用内置推送命令

```bash
# 更简单 - CLI自动处理
<CLI> stream push -c <频道ID> -f video.mp4 --verify
```

## 直播状态说明

| 状态 | 说明 |
|------|------|
| `live` | 正在直播 |
| `waiting` | 频道已创建，未开始 |
| `stopped` | 直播已结束 |
| `error` | 直播出错 |

## 故障排除

### "FFmpeg not found"（未找到FFmpeg）

安装 FFmpeg：
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows
# 从 https://ffmpeg.org/download.html 下载
```

### "Channel must be in live state"（频道必须处于直播状态）

- 先开始直播：`<CLI> stream start -c <频道ID>`
- 确认频道已激活：`<CLI> channel get -c <频道ID>`

### 帧率过低警告

- 检查网络带宽
- 在编码器中降低视频质量
- 使用有线网络代替WiFi
