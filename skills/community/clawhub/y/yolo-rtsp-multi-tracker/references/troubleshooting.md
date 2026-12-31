# 排障与常见问题（FAQ）

> 这份文档回答「出问题了怎么办」。运行日志用中文，报错会尽量给出
> **原因 + 下一步怎么做**；正文按「启动 → 运行 → 结果 → 反模式」分组。

## 一、启动阶段

### Q1: 启动报「settings.json 解析失败」怎么修？

日志给出行号、列号与该行内容，例如：

```
[ERROR] settings.json 解析失败: ...\settings.json
[ERROR]   语法错误: Expecting value（第 12 行第 5 列）
[ERROR]   该行内容: "cameras": [ ,
```

常见原因（按频率）：

1. **多余逗号**——数组/对象最后一个元素后面不能有逗号。
2. **混入注释**——JSON 不支持 `//` 或 `#`，说明文字请写进 `_注释` 字段
   （settings.json 自带示例已演示写法）。
3. **中文全角引号** `“…”` 冒充了英文 `"`。
4. 文件不是 UTF-8 编码（会报「编码错误」）——用记事本「另存为」选 UTF-8。

修复：把内容粘贴到任意 JSON 校验工具（如 jsonlint）即可定位。

### Q2: 启动报「配置校验未通过」是什么意思？

服务启动时会一次性检查 settings.json 的常见错误并逐条列出：

| 报错 | 含义 / 怎么改 |
|---|---|
| `摄像头 'x' 缺少 source` | cameras[].source 为空；填 RTSP 地址、摄像头索引或视频文件 |
| `摄像头 id 重复` | 每个摄像头 id 必须唯一（轨迹与事件都靠它区分） |
| `links[i].from='x' 不是已配置的摄像头 id` | 拓扑链接引用了不存在的摄像头，改成 cameras 里出现过的 id |
| `transit_sec=[30, 5] 顺序反了` | 应为 `[最小秒, 最大秒]` |
| `reid_threshold 超出范围` | 需在 (0, 1]，默认 0.45 |
| `api_server.port 无效` | 需为 1~65535 的整数 |

「配置提示」级别的警告（未标定位置、平面图缺失等）不影响启动，但建议按提示处理。

### Q3: 报「Agent 工具 API 启动失败: 端口被占用」

8765 端口已被其他程序使用。两种处理：

- 改 `settings.json` → `api_server.port`（如 8766）；
- 或找出占用者关闭：Windows `netstat -ano | findstr 8765` 查 PID，任务管理器结束。

### Q4: 模型下载失败 / 内网访问不了国外资源怎么办？

`python scripts/setup_model.py` 的下载由 ultralytics 官方资产机制完成（脚本不含 URL）。
失败时走离线流程：

1. 在任何能联网的机器上获取与本机 **ultralytics 版本配套**的官方 `yolo26n.pt`；
2. 放进 `scripts/` 目录；
3. `python scripts/setup_model.py --check` 校验 SHA-256 指纹，`[OK]` 即完成。

也可用 `--from <本地路径或目录>` 从已下载的副本/缓存目录导入并自动校验。

### Q5: 首次运行很慢是卡住了吗？

torchreid 首次会下载并缓存 OSNet 权重；之后启动很快。无网环境会自动退化为
torchvision resnet18 方案（精度略降，启动日志有 warning），不影响使用。

## 二、运行阶段

### Q6: 日志出现「视频源不可用」——后面的原因分析怎么读？

服务会对失败的地址做一次网络探测并给出结论，直接对照处理：

| 日志结论 | 含义 | 处理 |
|---|---|---|
| 域名解析失败 | 主机名写错或 DNS 不通 | 内网摄像头建议直接填 IP |
| 网络连接超时 | 主机 3 秒无响应 | 查同网段/防火墙/VPN，确认摄像头在线 |
| 连接被拒绝 | 主机在但端口没开 | 确认 RTSP 端口（默认 554）与服务已启动 |
| 网络可达，但流打不开 | 路径/账号/并发问题 | 核对流路径与用户名密码；关掉其他占用连接的播放器 |

### Q7: 摄像头断电/断网后服务会怎样？

自动重连：1 秒起步、指数退避至最多 30 秒，恢复后自动继续，无需手工重启。
日志首次给完整提示，之后每 10 次重试提示一次，不会刷屏。

### Q8: 画面卡住但没有任何日志，怎么办？

三层保护已内置：

1. **FFMPEG 读超时**——默认 `OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;tcp|timeout;5000000`
   （启动时自动设置，仅在用户未自行设置环境变量时生效），断网后 `read()` 最多阻塞约 5 秒即失败。
2. **停滞看门狗**——连接看似正常但超过 10 秒没有新帧 → 记 warning 并请求重建连接。
3. **健康心跳**——每 30 秒保底输出一行各摄像头状态：

```
健康心跳 | hall: 正常（最后帧 0.3s 前） | yard: reconnecting（已重连 3 次）
```

### Q9: 摄像头只支持 UDP（或需要自定义 FFMPEG 参数）？

默认强制 `rtsp_transport;tcp`。因 `setdefault` 不覆盖用户环境变量，启动前自行设置即可
（PowerShell）：

```powershell
$env:OPENCV_FFMPEG_CAPTURE_OPTIONS="rtsp_transport;udp|timeout;5000000"
python scripts/run.py --mode tracking
```

### Q10: 摄像头地址里的密码会出现在日志或接口里吗？

不会。日志与 `/api/status` 中的地址统一脱敏为 `rtsp://***@host:554/...`。

## 三、结果阶段

### Q11: 同一个人被分成多个 global_id / 两个人合成一个？

调参问题，见 [tuning.md §1](tuning.md)：`tracking.reid_threshold`（0.35~0.55 区间）、
拓扑 `transit_sec` 窗口；同时确认 ReID 后端（启动日志里 torchreid 还是 resnet18）
与画面中人员大小（< ~60px 高时特征噪声大）。

### Q12: analyze 返回的 `trajectory_image` 为空？

- 未安装 Pillow（启动日志有 warning「轨迹图渲染不可用」）→ `pip install Pillow`；
- 平面图缺失 → 会自动使用**网格占位图**；放一张 `scripts/floor_plan.jpg` 更直观。

### Q13: 轨迹点位置明显不对？

用 `python scripts/calibrate_positions.py` 交互式标定每个摄像头的平面位置与朝向，
按输出更新 `trajectory.camera_positions`；运行期间打开
`scripts/trajectories/trajectory_live.png` 实时核对。

### Q14: `include_vlm=true` 没有任何语义标注输出？

VLM 需要先在 `settings.json` → `vlm` 中配置（enabled / endpoint / model 等，
见 [configuration.md](configuration.md)）。未配置时该步骤安全跳过，轨迹图照常生成，
Agent 可以直接看图判断，不影响主流程。

## 四、反模式（别这样做）

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 用 4K 主码流做追踪 | 解码吃掉大部分 CPU，帧率下跌 | 用摄像头的 720p 子码流 |
| `reid_threshold` 调到 0.7+ / 0.2- | ID 碎裂 / 串人严重 | 0.35~0.55 区间微调（见 tuning.md） |
| `analyze` 一次查一整天 | 事件量大、响应慢 | 先用窄窗口 `since/until` 定位，再逐段分析 |
| 同一端口跑两个实例 | 第二个实例启动失败 | 改 `api_server.port` 或使用不同 settings 文件 |
| 手动编辑 `trajectories/events/*.jsonl` | 事件源被破坏，查询错乱 | 归档请整体复制文件，不改内容 |
