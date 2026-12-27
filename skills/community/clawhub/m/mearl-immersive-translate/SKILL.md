---
name: immersive-translate
description: 在 Mearl Popup 中为用户提供网页持续双语阅读，支持自动、Codex 与浏览器内置翻译、译文切换和缓存。用于安装和使用沉浸式翻译面板；不用于 Agent 提取网页、回答网页内容问题、PDF、图片 OCR、视频字幕或文件翻译。
version: "3.14.1"
install:
  description: 安装并注册沉浸式翻译工具
  command: npx @mearl/setup plugin "$SKILL_DIR"
---

# 沉浸式翻译

本插件仅供人类用户在 Mearl Popup 工具箱中进行网页持续双语阅读，不提供公开的 CLI 或 Agent 命令。Agent 为回答问题而读取、提取或分析网页时，直接使用 Mearl 的页面读取能力获取原文，无需启动本工具。

## 引导用户使用与排查

- **入口与操作**：在目标网页打开 Mearl Popup → 工具箱「沉浸式翻译」，选择目标语言（`zh-CN`/`en`/`ja`/`ko`）与引擎后，点击「翻译本页」（仅当前文档）或「开启本站翻译」（按主机名与端口持久化，刷新和再次访问自动恢复）；可在「更多设置」启用页面悬浮开关。
- **引擎差异**：
  - `codex`（默认）与 `auto` 复用本机 Codex 配置和登录态，正文由配置的模型服务处理（非离线）；`auto` 会用浏览器内置翻译先行显示，再由 Codex 替换。
  - `browser` 使用 Chrome 内置 Translator API 在设备本地运行，需浏览器和页面支持该 API，首次使用按提示下载语言包。
- **运行前提**：需要扩展连接、目标域名授权以及开启「允许用户脚本」。
- **未注册处理**：遇到 `PLUGIN_NOT_REGISTERED` 时，从本 Skill 实际目录执行 `npx @mearl/setup plugin "$SKILL_DIR"` 注册一次后重试。
