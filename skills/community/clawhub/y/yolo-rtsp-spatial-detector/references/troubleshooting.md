# 排障与常见问题（FAQ）

> 这份文档回答「出问题了怎么办」。运行日志用中文，报错会尽量给出
> **原因 + 下一步怎么做**；正文按「启动 → 运行 → 检测结果 → 反模式」分组。

## 一、启动阶段

### Q1: 启动报「settings.json 解析失败」怎么修？

日志给出行号、列号与该行内容，例如：

```
[ERROR] settings.json 解析失败: ...\settings.json
[ERROR]   语法错误: Expecting value（第 8 行第 3 列）
[ERROR]   该行内容: "scenarios": [ ,
```

常见原因（按频率）：

1. **多余逗号**——数组/对象最后一个元素后面不能有逗号。
2. **混入注释**——JSON 不支持 `//` 或 `#`，说明文字请写进 `_注释` 字段
   （settings.json 自带示例已演示写法）。
3. **中文全角引号** `“…”` 冒充了英文 `"`。
4. 文件不是 UTF-8 编码（会报「编码错误」）——用记事本「另存为」选 UTF-8。

修复：把内容粘贴到任意 JSON 校验工具（如 jsonlint）即可定位。

### Q2: 报「未配置视频源」怎么办？

三种给视频源的方式（任选其一）：

- `settings.json` → `rtsp_url`（推荐，写完即用）；
- `python scripts/main.py --rtsp "rtsp://..."`；
- `python scripts/main.py --source 0`（本机摄像头）或 `--source demo.mp4`（视频文件调试）。

### Q3: ONNX 模式报「模型不存在」或提示导出失败？

ONNX 产物不随包分发，需要本地生成一次：

```bash
python scripts/setup_model.py --onnx          # .pt（缺失则获取）→ 本地导出 → 语义指纹校验
python scripts/setup_model.py --onnx --check  # 仅校验现有 .onnx（不联网）
```

导出需要完整依赖（ultralytics + torch + onnx）；**运行时**的 ONNX 轻量部署只装
`opencv-python numpy onnxruntime` 即可，无需 torch。

### Q4: 模型下载失败 / 内网访问不了国外资源怎么办？

`python scripts/setup_model.py` 的 `.pt` 下载由 ultralytics 官方资产机制完成
（脚本不含 URL）。失败时走离线流程：

1. 在任何能联网的机器上获取与本机 **ultralytics 版本配套**的官方 `yolo26n.pt`；
2. 放进 `scripts/` 目录；
3. `python scripts/setup_model.py --check` 校验 SHA-256 指纹，`[OK]` 即完成。

也可用 `--from <本地路径或目录>` 从已下载的副本/缓存目录导入并自动校验。

### Q5: 日志出现「backend=onnx 但 model_path 不是 .onnx」？

`settings.json` 里 `backend` 与 `model_path` 不匹配：`backend: "onnx"` 应配
`yolo26n.onnx`；不确定时用 `backend: "auto"`（按后缀自动识别）。

## 二、运行阶段

### Q6: 日志出现「视频流读取失败」——后面的原因分析怎么读？

首次断流时服务会对地址做一次网络探测并给出结论，直接对照处理：

| 日志结论 | 含义 | 处理 |
|---|---|---|
| 域名解析失败 | 主机名写错或 DNS 不通 | 内网摄像头建议直接填 IP |
| 网络连接超时 | 主机 3 秒无响应 | 查同网段/防火墙/VPN，确认摄像头在线 |
| 连接被拒绝 | 主机在但端口没开 | 确认 RTSP 端口（默认 554）与服务已启动 |
| 网络可达，但流打不开 | 路径/账号/并发问题 | 核对流路径与用户名密码；关掉其他占用连接的播放器 |

### Q7: 断流后进程会不会退出？

不会——自动重连，1 秒起步、指数退避至最多 30 秒；恢复后继续检测，无需重启。
日志首次给完整提示，之后每 10 次重试提示一次，不会刷屏。

### Q8: 画面卡住但没有任何日志，怎么办？

默认已内置 FFMPEG 读超时：
`OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;tcp|timeout;5000000`
（启动时自动设置，仅在用户未自行设置环境变量时生效），断网后 `read()` 最多阻塞
约 5 秒即返回失败，随后进入重连流程并打印归因日志。

**注意**：如果你自己设置了 `OPENCV_FFMPEG_CAPTURE_OPTIONS`，请保留
`timeout;5000000` 这一项，否则可能重新出现「卡死无日志」。

### Q9: 摄像头只支持 UDP（或需要自定义 FFMPEG 参数）？

默认强制 `rtsp_transport;tcp`。因 `setdefault` 不覆盖用户环境变量，启动前自行设置即可
（PowerShell）：

```powershell
$env:OPENCV_FFMPEG_CAPTURE_OPTIONS="rtsp_transport;udp|timeout;5000000"
python scripts/main.py
```

### Q10: 摄像头地址里的密码会出现在日志里吗？

不会。日志中的地址统一脱敏为 `rtsp://***@host:554/...`。

## 三、检测结果阶段

### Q11: 从不触发 / 误触发太多，调什么？

- 全局 `conf_threshold`（默认偏低以便带出被遮挡的承载面），场景内用
  `min_conf` 单独把关主体质量；
- 几何阈值 `surface_ratio` / `margin_x_ratio` 按机位角度调整；
- 详细方法与调试清单见 [tuning.md §2/§3](tuning.md)。

### Q12: 触发太频繁、截图堆满目录？

给场景加 `cooldown`（秒），或命令行 `--cooldown 10`；多个场景互不干扰、各自冷却。

### Q13: 截图和事件在哪里？pending / reviewed 是什么？

`output_dir`（默认 `./captures`，相对工作目录）下：

- `capture_<时间戳>.jpg` / `_annotated.jpg`——每次触发的原始帧与标注帧；
- `pending/<event_id>.jpg|.json`——等待 Agent 复核（红框=主体，蓝框=承载面）；
- `reviewed/<event_id>.json`——Agent 写回的复核结论（可选）。

完整流程与字段见 [agent-review.md](agent-review.md)。

## 四、反模式（别这样做）

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 用 4K 主码流跑实时检测 | 解码+推理跟不上，触发延迟 | 用摄像头 720p 子码流 + `--frame-skip 1` |
| 写场景前不先 `--list-classes` | 类名拼错，场景静默不生效（启动只有 warning） | 先打印能力表再写 `scenarios` |
| 生产机为 ONNX 部署安装 torch | 多几十 GB 依赖，纯属浪费 | ONNX 模式只需 `opencv-python numpy onnxruntime` |
| 把 `settings.json` 当普通文本乱注释 | 解析直接失败、服务起不来 | 注释只放 `_注释` 字段内 |
| 期望技能直接通知用户 | 本技能只落盘截图，不做通知 | Agent 按 [agent-review.md](agent-review.md) 复核后再决定 |
