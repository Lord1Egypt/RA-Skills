# 本地学习资料库

## 装完立刻能做什么

**说一句「把 /资料/我的课程 这个目录整理成可搜索的离线学习资料库，保留原件」→ 源目录旁多出一个 `Codex-我的课程/开始阅读.html`，双击就能读。**

![本地学习资料库：开始阅读.html 首屏（示例课程，深色模式）](https://search01.shengcaiyoushu.com/skillhub/readme/u225977/skl_local-learning-library/08f19cc8123a4072a478bd6cd21e3611.png)

- 自带搜索、目录、深色模式、书签，断网可用；
- 源目录只读，不改不删原件；原件与视频另放 `Codex-原件归档-我的课程/`；
- 前提：Python 3.12（依赖按 requirements.txt 锁版本）；扫描版 PDF 的 OCR 需要 macOS 的 `swiftc`，`.doc` 需要 LibreOffice。

把本地一个课程/资料文件夹（PDF、Word、Markdown、TXT、图片、视频）整理成**可离线浏览的静态学习项目库**：统一 Markdown 正文、保留原目录层级与图片对照、自带搜索/目录/深色模式/书签，双击 `开始阅读.html` 即可看。

> 运行方式：本地处理、离线生成；无遥测、不调用云 API、不上传任何资料或路径。

## 适合谁

- 手上有课程资料、电子书、讲义、PDF/Word/视频，想整理成能系统阅读、能搜索的离线资料库的人。
- 想保留原件、又能在阅读时对照原页图片与视频的人。
- 注重隐私、不想把资料上传到任何在线服务的人。

**不适合**：只想改单篇文档、不需要整目录整理的人；需要在线协作/云端发布的人。

## 实际产出

- 输出目录里包含 `开始阅读.html`（入口）、按原层级组织的 Markdown 正文、原页图片对照、视频链接。
- 校验脚本输出：文档覆盖数、失败项、`reports/待人工检查.json`。
- 先试建 3–5 份代表资料，确认格式/图片/目录无误后再全量转换。

目录结构示意（实际以你的源目录为准）：

```text
/资料/我的课程/                  ← 源目录只读，不改动、不删除
Codex-我的课程/
  开始阅读.html                ← 双击入口
  ...按原层级保存的 Markdown 正文与图片
Codex-原件归档-我的课程/        ← 外置原件与视频，不塞进阅读版
```

## 使用前准备

1. 准备独立的 Python 3.12 环境（从 Python 官网 https://www.python.org/downloads/ 获取，或使用本机已安装的 3.12 环境；用 `python --version` 确认），安装依赖：`python -m pip install -r scripts/requirements.txt`（版本已锁定）。
2. 扫描版 PDF 的 OCR 使用 macOS Apple Vision，需要 `swiftc`（Swift 编译工具）：在 macOS 终端运行 `xcode-select --install`，按系统弹窗确认安装（需要管理员权限），或从 Mac App Store 安装 Xcode；安装后运行 `swiftc --version` 验证。原生 PDF 不需要它；非 macOS 需自行接入本地替代 OCR。缺少该工具时扫描版 PDF 构建会报错停止，原生 PDF 仍可处理。
3. `.doc` 需要 LibreOffice：从官方下载页 https://www.libreoffice.org/download/libreoffice/ 下载并安装（可能需要管理员权限确认），安装后确认 `soffice --version` 可用。未安装或 `soffice` 不在 PATH 时，`.doc` 转换会报错停止，可先安装或由你用 LibreOffice 另行转为 `.docx` 后重试。
4. `.docx` 使用 Pandoc，已由 `scripts/requirements.txt` 中锁定的 `pypandoc_binary==1.17` 自带，无需单独安装。若缺少该依赖，在独立环境中执行 `python -m pip install -r scripts/requirements.txt`；仍不可用时 `.docx` 转换会报错停止，不伪造结果。
5. 运行环境检查：`python <skill>/scripts/library.py doctor`（`<skill>` 指本 Skill 的安装目录）。首次使用先跑通这一步再开始整理；`doctor` 输出里 `swiftc` 或 `soffice` 为 `null` 表示未检测到对应工具，按上面步骤安装后再跑。

## 推荐流程

1. 对 Agent 说：「把 /资料/我的课程 这个目录整理成可搜索的离线学习资料库，保留原件。」
2. Agent 会先 `inventory` 盘点格式与大小，再试建 3–5 份（`--pilot` 或 `--sample`），对照源页确认后全量 `build`。建议用 `--sample` 指定真正有代表性的 3–5 份；`--pilot` 只按扩展名分层抽样，不代表内容代表性充分。
3. 默认在源目录旁创建阅读版 `Codex-源目录名`，原件另放同级 `Codex-原件归档-源目录名`；源目录保持只读，不默认上传、发布、删除或调用付费服务。
4. 用 `validate` 验收，再按清单在浏览器抽查桌面/窄屏、明暗主题、目录、锚点、纠错与书签。

习惯自己跑终端时，可按 `SKILL.md` 的「可运行工具」执行 `doctor` / `inventory` / `build --pilot` / `build` / `validate`。

## 已知局限

- 仅处理你有权使用的本地资料；不自动上传、发布或删除原件。
- 扫描件 OCR 依赖 macOS Apple Vision；其他系统需要额外本地 OCR 后端，缺失时会报告失败。
- 浏览器 `file:` 的本地存储行为因浏览器而异；重要书签/纠错请导出 JSON。
- 生成目录里可能包含指向原件的本机路径，默认不要直接公开或分享。

## 隐私

本技能不含遥测、统计或第三方上传：只读取你指定的本地文件夹，在本地生成静态学习库，不调用云 API、不上传任何资料或路径。

关于运行进度上报（宿主行为，不在本包代码内）：本包没有上报代码，也不额外发起网络请求。当它在实现了生财 SkillHub「运行进度」协议的宿主里运行时，是宿主（不是本技能）可能通过该平台的 MCP 工具上报开始 / 完成 / 失败事件（仅包 ID、版本、事件类型、时间戳）；资料内容、路径、输入输出都不会被发送。其他宿主不会这样做。

## License

MIT
