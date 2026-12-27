---
name: local-vlog-production
description: 在使用者的本地工作区制作 Vlog、原声纯享版、照片段落和封面。实际阅片、确认故事后，按章节同步交付分镜脚本和可播放的 HTML 选材页，并按题材剪辑与交付。适用于本地影像制作和修订，用户要求时输出可供其他写作者使用的审片交接单。
metadata:
  version: "2.0.1"
  openclaw:
    requires:
      anyBins: [python, python3]
      bins: [ffmpeg, ffprobe]
    emoji: "🎬"
---

# 本地 Vlog 制作 2.0.1

本版使用当前含 workspace_config.json 的独立本地工作区。首次使用先看[安装与初始化](references/first-run.md)，不要重复初始化或覆盖旧工作区。使用已有工作区可直接运行技能的 scripts/ 下的工具。

## 接续与分工

先核对本轮要求、作品、当前版本和授权范围。按工作区 AGENTS.md 读取长期记忆、README、WORKFLOW、workspace_config.json、workspace_state.json、capability_report.md；续作查 brief.md、notes.md、state.json、decisions.md。缺项按实际说明，优先当次用户要求与可追溯证据。环境报告可能是旧作快照，不能用它替代本次验证。

主会话控制故事、版本和写入。小改直接完成。批量素材、跨设备或重要修订按[分工和思考等级](references/session-roles.md)选用子会话，盘点 low，原声 medium，审片、文案、独立复核 high。按任务显式设置，宿主不支持时分步处理。子会话只在指定范围只读检查，避免并发解码或重复计费。

原件入口为 `素材/`，直接子目录定义主题。仅按指定主题和用户给出的文件操作，不追随链接或目录联接，不为归类移动原片。跨作品引用固定来源版本、路径及指纹。创作素材、转写、轨迹和工程记录均为私人数据，默认不外传。不自动付费、发布、上传、删除或重开已锁定作品。

## 根据当前阶段执行

1. **盘点与实际审阅**。按[审阅和工具选择](references/media-capabilities.md)核对素材、时钟和声音。照片按画面与本人补述定位，文件名和元数据只作线索，记录冲突。先全貌再查重点，试听关键原句及回应。视频理解可选，传入本地路径可能上传文件，须在授权范围内使用。抽帧、连续观看、转写、试听与程序检测分项记载。
2. **文字故事**。先交付有依据的大纲，按[故事与修改规则](references/story-and-edit.md)记录具体版本的确认或明确跳过。只有用户明确要求文字交接时才按[审片交接](references/review-handoff.md)整理供其他写作者使用的资料。未确认故事前可继续独立核实事实，不提前配音或剪辑。
3. **分镜与选材**。按[同版交付](references/storyboard-review.md)从一份数据生成脚本、可播放 HTML 和选材 JSON。用[缓存与源文件校验](references/preview-cache.md)复用有效预览，独立原声分别记录入出点。现场声先定完整句，修改事实同步核对引用处。改脚本重查镜头，换镜复核移出与移入两段，保护用户原句。实际打开试播并检查导出。只要文字时服从本轮范围。
4. **粗剪**。用户只要脚本则停在对应阶段。已授权继续时无需新增分镜批准门。用 `scripts/sound_cues.py 分镜选材.json 新声音清单.json` 复核已选声画和顺序。清单只按直切累计，叠化、变速、跨镜环境声与最终时间线再对齐。独立原声替换同期声，避免叠音。交付标明版本的粗剪，确认后才开始精剪，明确跳过按用户指令记载。
5. **精剪与交付**。按[声音、画面和保护规则](references/finishing.md)处理配音、配乐、调色、防抖、封面和工程记录。按[质检说明](references/quality-review.md)区分技术扫描、内容异常和实际观看试听。逐镜看听，核对带字幕和净版差异。交成片、字幕、封面、短文案、检查报告和工程快照，按实际需求取舍。用户确认完成才锁定。

## 通用渲染器

使用通用 JSON 时间线时先运行 `python tools/render_timeline.py --workspace-root <工作区> --timeline <相对路径> --validate-only`。这里的工具路径以技能目录为准。正式写出时将验证参数换成 `--output <新相对路径.mp4>`。按[资源限制与验收](references/quality-review.md)处理异常。已锁定作品保持原状。

## 按需使用

- 剪辑前读[故事与修改规则](references/story-and-edit.md)，区分叙事片和原声纯享版。递进蒙太奇只在当前作品明确要求时启用。
- 多站地图、动作连拍、片尾呼应封面、跨日接镜或方案对比见[可选手法](references/optional-edits.md)。新作保存公共样式快照。制作照片入场、画面艺术字或独立文字页时读[视觉参数](references/visual-presets.md)，不自动改旧片。
- 新制图片优先内置 imagegen，原创配乐或音效按当前可用的 Sound 与用户选择处理。可选服务不可用时保留可执行的本地路线。专用音色、付费或保存音色按授权执行，不能用技术安装代替试听。
- 公开版的依赖和渲染入口见[可移动工作区](references/portable.md)。
