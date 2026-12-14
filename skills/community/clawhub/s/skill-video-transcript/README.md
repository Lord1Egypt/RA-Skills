# Video to Bilingual Transcript

把访谈/播客/演讲视频整理成“**一个视频一个文件夹**”：完整分人逐字稿（原语言＋中文翻译）和基于稿件的内容总结，并保留可复核的 ASR 时间戳与逐秒画面。支持本地视频/音频文件（推荐，最稳）和公开视频链接两种输入。

这是一个可移植的 OpenCode Skill，不依赖公司电脑上的路径、浏览器登录状态或本会话的临时工具。

## 能做什么

- 输入本地视频/音频文件：直接进入转写与抽帧流程，不依赖任何视频平台。
- 输入公开博主主页：获取公开页面暴露的作品列表，交给用户选择。
- 输入单条公开视频：在独立临时浏览器里公开播放，捕获真实音轨和视频流。
- 本地语音识别：`faster-whisper`，保留逐句与逐词时间戳。
- 逐秒抽帧：用画面硬字幕、人物口型和麦克风归属校对文字并区分说话人。
- 按固定结构渲染：
  - `完整逐字稿.md`
  - `内容总结.md`
- 所有原始材料留在同一视频文件夹：`metadata.json`、`report.json`、`transcript.json`、逐秒帧、contact sheet。

## 不能做什么

- 不读取用户浏览器的 Cookie、不导入用户浏览器配置、不要求账号密码。
- 不绕过登录、验证码、地区限制或平台风控。公开页面要求登录时，Skill 会停止并说明原因。
- 不靠标题、简介、评论或外部资料编造逐字稿。
- 不自动把博主当成采访者或受访者；分人必须依据画面。
- 不自动核实受访者自述的财富、身份、军商人脉或商业成就。

## 安装

要求 Python 3.10+。

```sh
cd video-transcript
python -m pip install -r scripts/requirements.txt
python -m playwright install chromium
```

如果电脑已经安装 Google Chrome，可以在配置里设：

```json
"browser": { "channel": "chrome" }
```

这样通常不需要额外下载 Playwright 的 Chromium。

首次使用 ASR 会下载 Whisper 模型；模型大小由 `config.json` 的 `asr.model` 决定。中国大陆网络可先设置：

```powershell
$env:HF_ENDPOINT = "https://hf-mirror.com"
```

也可以把已经下载好的 faster-whisper 模型目录填进 `asr.model`，避免重复下载。

## 安装成 OpenCode Skill

把**整个 `video-transcript` 目录**复制到以下任一位置：

- 全局：`~/.config/opencode/skills/video-transcript`
  - Windows 通常对应 `C:\Users\<你的用户名>\.config\opencode\skills\video-transcript`
- 项目：`<项目>/.opencode/skills/video-transcript`

目录名就是 Skill ID。复制后重启不是必须的；OpenCode 会监视配置和 Skill 变化，必要时执行 `/reload`。

该 Skill 不修改任何全局配置，也不写死本机路径。

## 配置

```sh
copy config.example.json config.json   # Windows
cp config.example.json config.json     # macOS / Linux
```

至少修改：

- `output_root`：所有作品的输出根目录。相对路径会按配置文件所在目录解析。
- `browser.channel`：`chrome` 或留空使用 Playwright Chromium。
- `browser.headless`：`false` 方便观察公开页面，服务器可设 `true`。
- `asr.model`：`small`、`medium`，或本地模型目录。
- `asr.language`：默认 `auto`。已知语言时填写准确代码，可减少误判。

`paths` 中的中文文件名是交付文件名，可按需要修改。

## 手动执行

先列出公开主页作品：

```sh
python scripts/video_tool.py author \
  --url "https://www.douyin.com/user/..." \
  --config config.json
```

选择单条视频后（本地文件可跳过 author/fetch，直接把文件放进 `<视频文件夹>/media/`，从 `transcribe` 开始）：

```sh
python scripts/video_tool.py fetch \
  --url "https://www.douyin.com/video/..." \
  --config config.json
```

`fetch` 会打印视频文件夹和 `metadata.json` 路径。随后：

```sh
python scripts/video_tool.py transcribe \
  --media "<视频文件夹>/media/audio.mp4" \
  --out "<视频文件夹>/evidence" \
  --config config.json

python scripts/video_tool.py frames \
  --media "<视频文件夹>/media/video.mp4" \
  --out "<视频文件夹>/evidence" \
  --config config.json

python scripts/video_tool.py scaffold \
  --video-dir "<视频文件夹>" \
  --config config.json
```

补全 `report.json` 中的每个 `speaker`、`original`、`chinese` 与总结字段，然后：

```sh
python scripts/video_tool.py render \
  --report "<视频文件夹>/report.json" \
  --config config.json
```

完整的人工校对步骤、硬性规则与最终检查表在 `SKILL.md` 和 `references/quality-checklist.md`。OpenCode 加载 Skill 后会按这些流程执行。

## 目录示例

```text
输出根目录/
  作者作品列表/
    author_videos.json
    author_page.html
    author_page.png
  视频标题-7707037598102899977/
    metadata.json
    report.json
    完整逐字稿.md
    内容总结.md
    media/
      audio.mp4
      video.mp4
    evidence/
      transcript.json
      transcript.txt
      page.html
      page.png
      frames/frame_0000s.jpg ...
      contact_sheets/contact_sheet_0001.jpg ...
```

## 已验证与已知限制

- 使用独立临时 Chrome 会话成功捕获一条公开视频：104.86 秒、独立 AAC 音轨、H.264 视频流，完整下载并通过 PyAV 校验。
- 本地 ASR、105 张逐秒帧、9 张 contact sheet、结构化报告校验与 Markdown 渲染均已实际运行通过。
- 部分平台的公开主页可能返回 HTTP 200 但作品接口响应体为 0 字节，页面显示“服务异常，重新刷新拉取数据”。这是平台公开访问限制，不是脚本把数据解析错了。此时 Skill 会保留证据并明确报告失败，不会把页脚推荐视频冒充该博主作品。可直接提供视频链接或本地文件，或在公开主页正常显示作品时重试。
- 签名媒体 URL 会过期，且脚本**不保存 URL**。需要重新下载时重新运行 `fetch`。
- 视频画面可能只是平台压缩后的低分辨率版本；遇到听不清的词，以音轨为主、画面硬字幕为辅，无法确认就标记 `[听不清]`，不要猜。

## 交付与复制

交付目录自身即可复制到另一台电脑。另附同名 `.zip` 便于拷贝。复制后只需在新电脑安装 Python 依赖并配置 `config.json`。

## 获取完整版（付费增强）

本仓库为完整可用版本。如需**批量博主主页处理、离线成品门户、继续更新**等增强能力，可在 SkillPay 购买同款工具（¥9.9 买断，支付宝担保）：

👉 https://skillpay.alipay.com/creator/shelf/product?productId=P0806000215813353&merchantId=2088912994666596

同系列工具（本地视频字幕 SRT / 播客双语逐字稿 / 英语精听材料 / 视频金句切片）见作者主页。
