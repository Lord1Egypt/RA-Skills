# 五彩 (WuCai) Skill

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-brightgreen.svg)](https://opensource.org/licenses/MIT-0)

**五彩 (WuCai)** - 网页划线批注、全文剪藏与个人知识库管理 Skill。
**WuCai Highlight** - Web highlighter, annotation, full-text clipping, and personal knowledge base Skill.

本 Skill 遵循通用 `SKILL.md` 规范，适用于任何支持 Skills 的 AI Agent（OpenClaw、Claude Code、Codex 等）。Python 仅作为内置 helper 提供稳定命令与 JSON 输出，无需安装第三方依赖。

-----

## 🚀 安装 (Installation)

将本 Skill 目录放入你的 AI Agent 的 skills 目录，或通过所用 Agent 支持的 Skill 安装方式添加本仓库即可（例如在支持 ClawHub 的客户端中搜索 `wucai`）。

-----

## 🔑 核心配置流程 (Critical Setup Guide)

**⚠️ 必须完成以下 3 步，AI 才能正常访问您的五彩数据。**

### 第一步：确认您的账号区域 (Confirm Your Region)

五彩各区域（CN/EU/US）数据**物理隔离且不互通**。请根据您的注册区域，直接对 AI 发送指令：

| 您的账号区域 | 请直接对 AI 说： |
| :--- | :--- |
| **中国/亚洲 (CN)** | `帮我配置五彩，我在中国区域` |
| **欧洲 (EU)** | `Help me configure WuCai, I'm in EU region` |
| **美国 (US)** | `Help me configure WuCai, I'm in US region` |

### 第二步：获取 Agent Skill 专用 Token

AI 会根据区域回复您对应的获取链接。您也可以手动访问（需登录对应区域账号）：

  - **CN (中国区)**: [https://marker.dotalk.cn/#/personSetting/openapi](https://marker.dotalk.cn/#/personSetting/openapi)
  - **EU (欧洲区)**: [https://eu.wucainote.com/#/personSetting/openapi](https://eu.wucainote.com/#/personSetting/openapi)
  - **US (美国区)**: [https://us.wucainote.com/#/personSetting/openapi](https://us.wucainote.com/#/personSetting/openapi)

> **注意**：请拷贝页面中以 **`wct-`** 开头的 **Agent Skill 专用 Token**，不要错拷贝成普通 API Key。

### 第三步：绑定与验证 (Bind & Verify)

1. 在运行环境中配置 `WUCAI_API_TOKEN`（`wct-` 开头）；非 cn 区域再配置 `WUCAI_REGION=eu` 或 `us`（默认 `cn`）。具体环境变量配置方式取决于你的 Agent 宿主，可按宿主要求设置。
2. **验证连接**：对 AI 发送 `"看看今天的五彩划线"`。如果 AI 能够正常读出内容，即表示配置成功！

-----

## ✨ 核心能力 (Core Capabilities)

| 能力 (Capability) | 对应命令 (Command) | 说明 (Description) |
| :--- | :--- | :--- |
| **🔍 跨区域语义搜索** | `search-highlights`, `search-articles` | 跨文章精准定位标题、划线文本或个人批注。 |
| **📅 时间区间追溯** | `list-highlights`, `list-articles`, `list-diary` | 支持快捷键或自定义日期，回顾过去 **14 天内** 的知识增量。 |
| **✍️ 每日复盘与记录** | `append-diary`, `list-diary` | 快速向五彩日记追加灵感，或调取历史心路进行每日复盘。 |
| **🎯 精准内容问答** | `get-article`, `get-article-content` | 通过 URL 或 ID 获取划线上下文与剪藏全文，实现基于私有笔记的深度问答。 |
| **📥 知识流状态管理** | `set-status`, `trash`, `update-note` | 管理剪藏库的生命周期（Inbox, Later, Archive）与页面笔记。 |

-----

## 🧩 Helper 调用说明 (Helper Usage)

Agent 在 Skill 根目录通过内置 helper 执行命令：

```bash
python3 wucai_cli/cli.py <subcommand> [options] -o json
```

若环境已安装 `wucai-cli`（可选），也可以直接使用 `wucai <subcommand>`。更多命令与参数详见 `SKILL.md`。

-----

## 📋 常见问题 (FAQ)

  - **为什么提示 Token 无效？** 请确认 Token 是否以 `wct-` 开头；从普通 API 页面拷贝的 Key 无法使用。
  - **搜不到较早之前的划线？** 单次查询的最大时间跨度限制为 **14 天**。如需查询更久之前的内容，请指定具体日期（如：`看下 2025-11-20 的划线`）。
  - **区域设置错了怎么办？** 随时对 AI 说 `"将五彩区域切换为 eu"`（或 cn/us），并配置对应区域的 Token 即可。

-----

## 🔐 安全与隐私 (Security & Privacy)

  - **隐私隔离**: 笔记和日记是私密数据，AI 仅在您的明确指令下才会读取或搜索相关内容。
  - **零依赖执行**: 内置 helper 采用 Python 原生 `urllib` 实现，**无 requests 等第三方库依赖**，确保执行环境安全纯净。
  - **本地运行**: 所有 API 请求均在您的 Agent 本地环境触发，具备 15s 超时保护。

-----

## 📜 相关链接 (Links)

  - **官方网站 (Official)**:
      - 中文: [https://wucainote.com/docs/](https://wucainote.com/docs/)
      - Global: [https://wucainote.com/](https://wucainote.com/)
  - **问题反馈 (Feedback)**: [https://github.com/makediff/wucai-openclaw/issues](https://github.com/makediff/wucai-openclaw/issues)
  - **许可证 (License)**: MIT-0

-----

## License

MIT-0 (MIT No Attribution)
