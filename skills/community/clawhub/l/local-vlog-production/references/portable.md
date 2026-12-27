# 可移动工作区

## 首次安装与工作区

本目录是技能安装目录，不是用户素材工作区。ClawHub版不携带字体、音乐、模型、私人数据或预先生成的视频。首次制作且没有工作区时，先读 [first-run.md](first-run.md)，通过 `scripts/init_workspace.py --destination <用户指定的新目录>` 创建独立工作区；既有工作区不要重新初始化。工具运行依赖Python 3.10+、Pillow、NumPy、FFmpeg/ffprobe及可用中文字体；运行环境未通过检查时不得宣称就绪。

初始化只复制文本工具和模板，不安装软件、不下载文件、不联网、不更改全局设置。字体由用户提供或按官方来源另行取得并保留其许可。可选ASR仅加载已提供的本地模型。实际看图由当前Agent环境提供，不宣称所有环节完全离线。


## 可移植工具入口

先在已初始化的工作区运行工具，不以技能安装目录作为素材根。先读工作区 `使用指南.md`、`docs/工具命令.md` 和 `docs/时间线格式.md`。`tools/workspace.py` 建立作品与检查环境，`tools/review_board.py` 成对生成脚本和选材预览。`tools/prepare_previews.py` 生成或复用片段，`tools/sound_cues.py` 按所选镜头输出声画对照。`tools/media.py` 生成索引和抽帧联系表；`tools/transcribe.py` 可选本地转写；`tools/render_timeline.py` 渲染明确 JSON 时间线；`tools/qa.py` 做技术检查。这些工具不能代替实际看图、故事判断、听音和用户确认。先配置字体并运行 `tools/make_demo.py` 生成合成输入，再用 `examples/演示时间线.json` 检查环境，不把合成测试当真实素材审阅。

编写或修改时间线后先运行 `--validate-only`。渲染器只实现文档中列明的效果和输入模式，外部 AI 图像、HDR 转换、降噪和防抖等按需要另建可追溯派生文件，再引入时间线。公共预设是设计起点，具体作品的构图、台词、切点仍需 Codex 实际审阅后决定。


初始化后，技能内 scripts/prepare_previews.py、scripts/review_board.py 和 scripts/sound_cues.py 在工作区对应 tools/ 下的同名工具。既有工作区不重新初始化。
