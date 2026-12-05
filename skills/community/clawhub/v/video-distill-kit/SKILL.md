---
name: video-distill-kit
description: "把短视频（视频号/抖音/B站/本地文件）完整蒸馏成结构化内容：逐字稿转写、视频画面页文字提取、萃取卡产出，可选推入 ima 知识库。触发场景：用户给一个视频链接或本地视频文件，要求'蒸馏/萃取这个视频''提取逐字稿''视频转文字/成卡'。"
description_zh: "短视频完整蒸馏：逐字稿+画面页+萃取卡（视频号/抖音/本地）"
description_en: "Distill short videos into transcripts, on-screen text and structured notes"
version: 1.0.0
author: dzz-777
display_name: "视频蒸馏器"
display_name_en: "Video Distiller"
examples_zh:
  - "蒸馏这个视频，我要逐字稿和萃取卡"
  - "把这个抖音链接的视频转成文字，顺便提一下画面里的要点"
  - "萃取这条视频号视频，出一张可入库的知识卡"
examples_en:
  - "Distill this video: transcript plus a structured note card"
  - "Turn this Douyin link into text and extract on-screen key points"
  - "Extract this video into a knowledge card ready for my knowledge base"
allowed-tools: Read,Write,Bash,Glob,Grep,AudioTranscribe,ViewImage,DeferExecuteTool,TaskOutput,TaskStop
triggers:
  - 蒸馏这个视频
  - 视频蒸馏
  - 提取逐字稿
  - 视频转文字
  - 视频萃取成卡
  - 视频号视频提取
  - 抖音视频提取
metadata:
  requires:
    bins:
      - ffmpeg  # ~/.local/bin/ffmpeg（静态版已装）
    tools:
      - AudioTranscribe  # WorkBuddy 内置转写（中文+方言+说话人分离）
  external_tools:
    douyin_downloader: "TikTokDownloader（需自行克隆，抖音链接下载，见 references/tiktok-downloader-setup.md）"
    wx_channels: "wx_video_download（视频号下载，需用户手动运行，见 references/wechat-channels-manual.md）"
---

# 视频蒸馏器（Video Distiller）

把一个短视频变成三样东西：**逐字稿**（说什么）、**画面页文字**（展示什么）、**萃取卡**（值什么）。

## 总流程（五步）

```
获取视频 → 抽音频转写 → 抽帧读画面 → 蒸馏成卡 → (可选)推 ima
```

## 第 1 步：获取视频（三条路，按来源自动选）

**路 A：本地文件** —— 用户直接给了 .mp4/.mov 路径，跳到第 2 步。

**路 B：抖音/TikTok/B站链接** —— 用 TikTokDownloader 下载：

```bash
cd <TikTokDownloader目录>   # 首次使用先 git clone 到本地任意目录
python3 main.py   # 用本机任一 Python 3.10+ 环境;WorkBuddy 用户可直接用内置环境
# 交互菜单选"单作品下载"，粘贴链接；输出目录默认 ./Downloads
```

- 首次使用需配置 cookies：参照 `references/tiktok-downloader-setup.md`（约 2 分钟）。
- 若交互菜单不便脚本化，退化方案：提示用户把视频手动保存后走路 A。

**路 C：视频号链接/名称** —— 视频号有加密，需用户手动操作（约 1 分钟/个）：

1. 让用户打开视频号下载器 wx_video_download（首次需右键→打开，装证书按提示输密码）
2. 微信 PC 端打开目标视频，播放器下方出现"下载"按钮 → 点击
3. 用户告诉我下载文件路径（默认在工具同目录），继续第 2 步

详细图文见 `references/wechat-channels-manual.md`。

## 第 2 步：抽音频 + 转写（产出逐字稿）

```bash
FF=~/.local/bin/ffmpeg
$FF -y -i "视频.mp4" -vn -ac 1 -ar 16000 -b:a 64k /tmp/vd_audio.wav
```

然后用 **AudioTranscribe** 工具（DeferExecuteTool 调用）转写 `/tmp/vd_audio.wav`：

- 中文视频直接转写；有方言也能识别；勾选说话人分离（访谈/对话类视频必开）。
- 产出：`逐字稿.md`（带时间戳更佳）。

降级：若 AudioTranscribe 不可用，检查视频是否自带字幕流：
`$FF -i 视频.mp4` 看 Stream 里有无 subtitle，有则 `$FF -i 视频.mp4 -map 0:s:0 字幕.srt` 直接提取。

## 第 3 步：抽帧读画面（产出画面页文字）

```bash
# 先看时长
$FF -i 视频.mp4 2>&1 | grep Duration
# 均匀抽帧：每 5 秒 1 帧（短视频 3-8 分钟 → 36-96 帧，太多就调大间隔）
mkdir -p /tmp/vd_frames
$FF -y -i 视频.mp4 -vf "fps=1/5,scale=1280:-1" /tmp/vd_frames/frame_%03d.jpg
```

然后用 **ViewImage** 分批读帧（每次 3-5 张），只提取**画面里展示的内容**：

- PPT/图文页/字幕卡/演示界面 → 转成文字记录
- 纯人像口播帧 → 跳过（逐字稿已覆盖）
- 相邻重复帧 → 合并

产出：`画面页文字.md`（按时间顺序，标注"[约 02:15] 展示了 XX 页面"）。

## 第 4 步：蒸馏成卡

按 `references/note-card-template.md` 产出一张视频萃取卡，原则：

- **元层归类**先行：【领域；用途】
- 区分**事实**（视频里说的/展示的）与**判断**（我的归纳）——不把 AI 结论当真理
- 记录反常识点与可行动项
- 标注信源：视频标题/作者/链接/时长/日期

## 环境降级说明

第 5 步推 ima 依赖 ima-mcp 工具；**环境没有 ima-mcp 时跳过该步即可**，前四步（转写/画面/成卡）完全不依赖它，正常交付。

## 第 5 步：(可选) 推 ima —— 必须先获用户确认

用户说"推库/入 ima"才执行：`create_media` → COS 上传 → `add_knowledge`。
**铁律：外部写库前必须用户确认，绝不自动推。**

## 产出物规范

在用户当前任务夹（无任务夹则建 `桌面/WorkBuddy/任务_日期_视频蒸馏_标题/`）下产出一套：

```
逐字稿.md          # 第 2 步产出
画面页文字.md       # 第 3 步产出
萃取卡_标题.md     # 第 4 步产出（核心交付物）
```

成品放任务夹根目录（不是深层 output/ 目录）。

## 边界与诚实声明

- 视频号下载必须用户手动参与（平台加密所致），skill 无法全自动——不假装能。
- 抖音下载依赖 cookies 且平台反爬多变，失败时如实告知并给替代路径。
- 转写准确率约 95%+（普通话），专有名词可能有误——萃取卡中存疑处标注 `[?]`。
- 下载他人内容仅限个人学习蒸馏，不得商用分发原片。
