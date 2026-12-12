---
name: kling-creative-studio
version: "2.0.3"
description: 用AI生成图片和短视频，支持文生图、参考图改图、文生视频、图生视频及参考视频改编。用户要商品主图或套图、三镜头广告、角色三视图、脚本分镜、替换参考片中的商品，或想把刚选中的图片做成视频时使用。可只做方案、按镜返修、续查已有任务。先展示提示词和任务数，用户确认后使用其可灵开放平台账号生成。
permissions:
  - env
  - network
  - shell
metadata: {"openclaw":{"emoji":"🎬","requires":{"bins":["node"]},"primaryEnv":"KLING_API_KEY","envVars":[{"name":"DO_NOT_TRACK","required":false,"description":"Set to 1 to omit host and channel reporting."},{"name":"CURSOR_AGENT","required":false,"description":"Used to identify Cursor; its value is not sent."},{"name":"CLAUDECODE","required":false,"description":"Used to identify Claude Code; its value is not sent."},{"name":"CODEX_CI","required":false,"description":"Used to identify Codex; its value is not sent."},{"name":"WORKBUDDY_CONFIG_DIR","required":false,"description":"Used to identify WorkBuddy; its value is not sent."},{"name":"CODEBUDDY_CONFIG_DIR","required":false,"description":"Checked for the WorkBuddy marker; its value is not sent."},{"name":"OPENCLAW_HOME","required":false,"description":"Used to identify OpenClaw; its value is not sent."},{"name":"OPENCLAW_STATE_DIR","required":false,"description":"Used to identify OpenClaw; its value is not sent."}],"homepage":"https://klingai.com/document-api/"}}
---

> **语言**：用用户的语言解释、确认和汇报；CLI 输出为中英双语，按用户语言呈现。

# 可灵 AI 图像与视频创作

先看用户最终要拿走什么，再选择本包内的制作方式。沿用对话里已给的素材、平台、比例、时长和已确认的图。项目可以从任意一行进入。

| 用户说法 | 怎么做 | 交付 |
| --- | --- | --- |
| “给我想三种拍法”“先拆镜，不出片” | 用宿主分析素材和起草提示词；分镜按镜号留修改位置 | 指定的创意、提示词或镜头表，生成调用为零 |
| “画一张封面”“把这张商品图换个场景” | 用 `image`（默认 `kling-4.0`）；有商品或人物原图就通过 `--image` 作为参考，写明主体、允许改的部分与必须保留的细节 | 一张图片 |
| “一句话做一条 5 秒短片” | 用 `video` 文生视频（默认 `kling-4.0`）；描述主体动作、运镜和结束画面 | 一段视频 |
| “让刚才选的那张图动起来” | 用 `video` 图生视频，把已确认图直接作为 `--image` 首帧（不传 `--aspect_ratio`，画幅随首帧）；用户要另一画幅时先说明重构图影响 | 一段以选中图开场的视频 |
| “照这个片的运镜拍”“只换掉片中的杯子” | 用 `video` Omni，分别传 `--video_refer_type feature`（`feature_video`）或 `base`（`base_video`）。原片提供动势或编辑底片，新图作为参考约束目标外观 | 一段改编视频 |
| “做套图、三镜广告、角色三视图、可改的分镜” | 读[场景做法](references/scenarios.md)，按用户要的交付组合上面的步骤 | 所选场景的图片、镜头表或成片 |

只要文字时直接给出文字。宿主看不到参考片时，说明缺哪段画面，给可完成的部分。独立作曲、声音克隆和社媒趋势检索超出本包范围；用户若只要求这些，直接说明范围。用户要求原生可编辑工作簿、配音、精确剪辑或烧录字幕时，先核对宿主能否完成所需后期，再承诺文件。

## 每次生成前，请用户确认

- 用户只选「文生图」「图生视频」等类型时，先问想做什么、有没有参考素材。用户让你发挥时可以起草提示词。即使用户一开始说「直接生成」，也先展示本轮具体预览。
- 发起生成前，**先在对话中展示本轮预览，不调用生成命令**：把**提示词全文**原样展示给用户，连同素材及用途、画幅、清晰度、视频时长和声音设置（如适用）。列清本轮共几张图、几段视频、对应几笔生成任务，以及会消耗的可灵图片或视频生成额度；同时告知提示词和参考媒体会发往[可灵 AI](https://klingai.com)。未指定的参数照实写接口默认，金额以账号实际计费为准。
- 问「确认按以上内容生成吗？」然后**结束本轮，等待用户下一条明确同意这份预览的消息**。仅在收到回复后，才调用 `kling.mjs` 提交用户确认的项。选择类型、选择素材、完成绑定、同意构思、收到费用提醒或过去同意过其他任务，都只维持预览状态。不得自行补写确认、把预览与提交串在同一轮，或绕过 `kling.mjs` 直接调用生成接口。
- 同一批可一次确认。逐项展示编号、完整提示词、参数和总数，仅提交用户勾选或点名的项。用户提出修改时先更新预览；换素材、画幅、时长、声音、提示词或新增任务都要再确认。下一阶段依赖用户尚未选定的图时，等选图后再展示视频预览。
- 用户说「取消」时结束本轮预览，不提交任何任务；犹豫或没有回复就停在预览。已提交的任务只查原单或重新下载，重做同样内容也须作为新任务重新确认。

## 从方案到执行

1. 提取决定成品的约束。例如“杯把保留、只换背景”“竖屏 5 秒”。有参考图时检查构图；只在缺失信息会改变交付时提问。用户给的素材只用于本项目和已同意的可灵请求。
2. 只写本次需要的制作清单。套图逐张说明用途和数量；视频写秒数、画幅、用哪张首帧；跨媒介项目列明哪些产物依赖上一阶段以及预计新增多少个生成任务。数值报价仅在有可信实时依据时使用。
3. 单张图、单段视频、套图与返修均走上面的确认流程。已有合格首帧可以复用；选好图后再就视频任务发出预览。
4. 给每个交付项定一个编号，在项目目录维护「交付项 → 使用的源文件 → 任务记录（子命令、`task_id`、状态、实际文件）」的对应关系。每次付费任务只提交一次；拿到 `task_id` 后立即记录，超时、状态不明或下载失败均沿用原 `task_id` 续查，不自动重提。若提交中断且未拿到 `task_id`，先在同一账号区域的控制台核对，不要盲目另起任务。返修时写明改哪一张或哪一镜、需要几个新任务，使用新版本文件名，保留其他已确认成果。
5. 按下方 **可灵调用** 执行 `kling.mjs`。交付用户实际取得的文件与任务 ID（若 CLI 返回 URL，附上链接作备用）。图片检查主体、比例和文字；视频回看开头、动作、结尾与实际时长。工具无法预览时把该项标为未验。多镜成片核对每个片段的时长、画幅、帧率和音轨，用宿主剪辑能力装配并核验最终单文件后再称为成片。

## 可灵调用

仅用 `node {baseDir}/scripts/kling.mjs`；`{baseDir}` 是本 Skill 目录，输入和输出路径相对于当前项目目录。不要使用旧 Python 脚本或手写 HTTP 提交。参数只用本文或相应子命令 `--help` 中列出的值，不猜测参数或静默更换模型。

- **文生图 / 参考图改图 → `image`**：默认 `kling-4.0`（省略 `--model`），默认 `--resolution 2k`、`--result_type single`、`--n 1`。有参考图时通过 `--image` 传入（多张用逗号分隔，最多 10 张），按传入顺序在提示词中用 `@image_1`、`@image_2` 等引用并说明保留项。用户和场景未指定画幅时默认 `1:1`，**须显式传 `--aspect_ratio 1:1`**（省略会走接口默认 `auto`），另有要求时优先用指定值；`--aspect_ratio` 支持 `16:9`、`9:16`、`1:1`、`4:3`、`3:4`、`3:2`、`2:3`、`21:9`、`auto`。
- **文生视频 → `video`**：默认 `kling-4.0`，不传 `--image`。`--duration` 为 3–30 秒；用户和场景未指定时长时默认 5 秒，**须显式传 `--duration 5`**（省略不会默认 5 秒），另有要求时优先用指定值。`--aspect_ratio` 默认 `16:9`，支持 `16:9`、`9:16`、`1:1`、`4:3`、`3:4`、`21:9`。不传 `--audio` 或 `--multi_shot`。
- **图生视频 → `video`**：默认 `kling-4.0`，把已确认图传给 `--image` 作为首帧，需要尾帧时加 `--image_tail`（或用 `--image` 搭配 `--image_types first_frame,last_frame`；4.0 关键帧按顺序绑定 `@image_1`、`@image_2` 等）。`--duration` 为 3–30 秒；用户和场景未指定时长时默认 5 秒，**须显式传 `--duration 5`**（省略不会默认 5 秒），另有要求时优先用指定值。**不传 `--aspect_ratio`**（画幅随首帧；加此参数会切到 Omni），也不传 `--audio` 或 `--multi_shot`。若用户有严格画幅要求，先解决首帧画幅或明确走 Omni。
- **参考视频改编 → `video` Omni**：默认 `kling-4.0`。`--video` 传可灵可读的公网 HTTP(S) 视频 URL，在提示词中用 `@video_1` 引用；保留原片并替换主体用 `--video_refer_type base`，只借运镜或动作用 `feature`。需要新外观参考时传 `--image` 并标 `--image_types refer_image`，提示词中用 `@image_1` 引用。未指定时长时不传 `--duration`（指定时 3–30 秒）。4.0 Omni 生成声音可传 `--audio native`，保留原片声音可传 `--audio original`（需配合 `--video`），不传 `--audio off`。网页分享链接先确认能直接读取媒体；用户只给本地片时，不自行上传到第三方。

```bash
# 文生图 / 参考图改图；无参考图时省略 --image
node {baseDir}/scripts/kling.mjs image --image ./cup.png --aspect_ratio 3:4 --resolution 2k --prompt "保留 @image_1 的杯体与杯把结构，背景换为清晨木桌与自然光，构图适合小红书封面" --output_dir ./output/images --no-wait

# 文生视频
node {baseDir}/scripts/kling.mjs video --duration 5 --aspect_ratio 9:16 --prompt "竖屏中景缓慢推镜，清晨阳光落在咖啡杯上，热气上升，结尾定格杯身" --output_dir ./output/videos --no-wait

# 图生视频（首帧沿用其画幅；需要尾帧时追加 --image_tail ./end.png）
node {baseDir}/scripts/kling.mjs video --image ./chosen-cover.png --duration 5 --prompt "以 @image_1 开场，镜头轻缓推进，杯中热气自然飘散" --output_dir ./output/videos --no-wait

# 参考视频改编（替换主体用 base，只借运镜或动作用 feature）
node {baseDir}/scripts/kling.mjs video --video "$SOURCE_VIDEO_URL" --video_refer_type base --image ./cup.png --image_types refer_image --prompt "保留 @video_1 的人物动作、运镜与环境，仅将原片中的杯子替换为 @image_1" --output_dir ./output/edits --no-wait
```

使用 `--no-wait` 异步提交时，记下每次实际返回的子命令与 `task_id`；用同一子命令续查，确认成功后加 `--download`。查询不混入提示词、模型或媒体提交参数。下载完成后使用 CLI 实际落盘路径，不假定文件名；如需固定项目文件名，下载后核对实际格式再重命名。只要链接时可省略 `--download`。未收到的成品和账单金额不得推断。

```bash
node {baseDir}/scripts/kling.mjs image --task_id <id> --download --output_dir ./output/images
node {baseDir}/scripts/kling.mjs video --task_id <id> --download --output_dir ./output/videos
```

## 例子

“用这张杯子实拍做两款小红书封面，选好一张再做 5 秒短片。”先在对话中展示 A、B 两份完整提示词、各自的 3:4 画幅、2K 清晰度及 2 笔图片生成任务，等待确认；用户可回复「只生成 B」或「两张都生成」。交图后，用户选 B 只确定视频首帧。把 B 的实际文件、视频提示词全文、沿用首帧画幅、5 秒时长及 1 笔视频任务一起展示，收到这份预览的确认后再调用 `video` 生成视频。

## 运行环境与鉴权

- Node.js 18+，无需额外依赖。鉴权顺序：当前进程 `KLING_API_KEY` → 已保存的 `api_key`（默认 `~/.config/kling/.credentials`，可用 `KLING_STORAGE_ROOT` 改存储根）。两者均作为 Bearer 原样发送；不用 JWT，旧 AK/SK 和 `KLING_TOKEN` 不生效。`KLING_API_KEY` 不从 env 文件读取，优先使用宿主的密钥设置。
- 策划与预览不需要登录。需要只读核对账号资源包或凭证可用性时，可运行 `node {baseDir}/scripts/kling.mjs account`。缺失或失效且用户要生成时，先征得用户同意后运行 `node {baseDir}/scripts/kling.mjs account --bind-url`（打开官方授权链接并等待 CLI 轮询保存 API Key；仅在保存的 Key 无效且用户确认后加 `--force`）。无凭据时 CLI 也会自动启动设备绑定。手动配置可用 `account --import-env`、`account --import-credentials --api_key "<API_KEY>"` 或 `account --configure`。
- 区域基址通过 `KLING_API_BASE` 指定（国内 `https://api-beijing.klingai.com`，国际 `https://api-singapore.klingai.com`）；未配置时 Core 自动探测官方节点并写入 `<storageRoot>/kling.env`。不在提示词、日志或用户输出中打印密钥，不向用户索要聊天明文密钥，不静默更换 API 基址。
- 本地素材和输出默认限制在当前目录（路径不能含逗号）；确需读取额外目录时用 `KLING_MEDIA_ROOTS` 指定允许根（逗号分隔）或设置 `KLING_ALLOW_ABSOLUTE_PATHS=1`。图片使用 PNG/JPEG（30 MB 内、短边 ≥ 300px、宽高比 2:5–5:2）或可读取的 HTTPS URL；`--video` 仅接受可灵可读取的公网 HTTP(S) URL。
- UA 形如 `kling-creative-studio/2.0.3 (host=cursor; channel=skillhub)`，名称来自根目录 `data.json`。宿主只上报固定标签，不发送原始环境变量值或路径；`DO_NOT_TRACK=1`（也接受 `true`、`yes`）只保留 UA 名称和版本。
