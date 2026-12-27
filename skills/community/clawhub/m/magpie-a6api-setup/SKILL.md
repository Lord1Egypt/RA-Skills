---
name: magpie-a6api-setup
slug: magpie-a6api-setup
displayName: 天涯AI大模型接入助手
display_name: 天涯AI大模型接入助手
displayName_en: Tianya AI Model Access Assistant
display_name_en: Tianya AI Model Access Assistant
version: 1.2.1
description: >-
  把 OpenAI / Anthropic 兼容的大模型 API 接入本机 AI 客户端（Claude Code、Codex、OpenCode、Qoder、CodeBuddy、WorkBuddy 等）：
  注册领额度、建令牌、装 Magpie、一条导入链接完成配置、命令行连接与验收，附环境体检、密钥自检与报错排查。
summary: >-
  大模型接入手册：一条导入链接把兼容 API 的供应商填进 Magpie，一条命令给本机 AI 客户端接上；
  附环境体检、密钥自检、模型清单导出三个 Python 脚本和常见报错对照表。
description_zh: >-
  把兼容 OpenAI / Anthropic 接口的大模型 API 接进本机 AI 客户端（Claude Code、Codex、OpenCode、Qoder、CodeBuddy、WorkBuddy 等），
  含导入链接、命令行连接、环境体检、密钥自检、模型清单导出与报错对照。
description_en: >-
  Connect an OpenAI/Anthropic-compatible model API to local AI clients (Claude Code, Codex, OpenCode, Qoder, CodeBuddy, WorkBuddy)
  with an import link and CLI commands, plus health check, key self-test, model export and troubleshooting.
tags: [大模型接入, API接入, 客户端配置, Magpie, Claude Code, Codex]
icon: 🔌
author: 天涯
license: MIT
schema_version: "1.0"
text_language: zh-CN
---

# Magpie + A6API 接入（天涯AI大模型接入助手）

> v1.2.1：脚本改为跨平台 Python 3（仅标准库）；导入链接默认不带 Key（打开弹窗后粘贴）；模型清单改为实时拉取，不再内置快照；文档改为通用版。

## 一、这个技能管什么、不管什么

**管**：把一台电脑从零接到能跑通第一条对话，包含注册、安装、导入供应商、连接 Agent、验收、排错。

**不管**（必须提前讲清楚，否则会在别人电脑上翻车）：
- **不含任何 API Key**。每个使用者必须自己注册、自己拿 Key。
- **不代注册、不代充值**。免费额度由平台发放，规则会变，以平台页面为准。
- **不保证模型保真度**。A6API 是第三方聚合中转站，不是官方直连；模型能力、稳定性、可用性以自己实际体验为准，重要任务建议同时保留官方渠道。
- **不替人做合规判断**。分享的是“装法”，不是“账号”，请遵守所在地法律法规与平台条款。
- **隐私提醒**：使用第三方中转时，对话内容会经过服务商服务器。请勿发送公司机密、账号密码、个人隐私等敏感内容。

## 二、五步走（每步都有验收标志）

| 步 | 入口 | 动作 | 验收标志 |
|---|---|---|---|
| 1 注册领额度 | 浏览器打开 https://a6api.cc | 注册 → 控制台 → 免费 Token 页 | 能看到“今日可领 / 剩余次数” |
| 2 建令牌 | 控制台 → 令牌管理 → 新建 | 名称随便填（例：本机），额度按需 | 出现一串 `sk-` Key，**只显示一次，立刻存好** |
| 3 装 Magpie | 见下面“三条安装路径” | 装完启动，托盘出现图标 | `magpie ls` 能列出本机 Agent |
| 4 导入供应商 | 跑第 4 步的脚本拿到链接，打开后在弹窗里粘贴 Key | 核对名称/地址 → 点「添加」 | 供应商页出现 A6API，且能拉到模型 |
| 5 连接 Agent | `magpie <agent> <模型>` | 选哪个 Agent 就给它接上 | `magpie ls` 里该 Agent 显示 `magpie/...` |

### 第 3 步：三条安装路径（按平台选，不用全做）

| 平台 | 怎么装 | 备注 |
|---|---|---|
| Windows | 官网 https://usemagpie.ai 下载 Windows 版，**解压后双击即用，不需要安装** | 首次运行会为当前用户注册 `magpie://` 协议 |
| macOS / Linux | 官网安装脚本 `curl -fsSL https://usemagpie.ai/install.sh \| sh`（官方提供；介意管道执行可改用下面的 Go 安装，或去 GitHub Releases 下载） | 装完重开终端 |
| 任意带 Go 的机器 | `go install github.com/yetone/magpie@latest` | 开发者路线 |

装完验收：命令行跑 `magpie ls`，能列出 Claude Code、Codex、OpenCode 这类名字就是成功。

### 第 4 步：一条链接导入（推荐）

Magpie 支持 `magpie://import` 深链，**参数带上就直接把供应商填好，用户点一次「添加」即可**。链接由本机脚本生成，不发给任何人：

```text
python scripts/import-link.py
```

脚本只打印两条链接（网页版 `https://usemagpie.ai/import#...` 和应用版 `magpie://import?...`），**链接里不带 Key**；打开后在 Magpie 弹窗里粘贴第 2 步的 Key，核对名称和地址，再点「添加」。

如确需把 Key 一起写进链接（仅限本机快速导入），加 `--with-key`（从环境变量 `A6API_KEY` 读取，或 `--api-key sk-...`）：

```text
python scripts/import-link.py --with-key
```

⚠️ 带 Key 的链接会留在终端和浏览器历史里，仅限本机使用；公共页面、群聊、截图里绝不能出现。

**三个容易踩的坑：**

| 情况 | 结果 | 怎么办 |
|---|---|---|
| 填 `catalog=openai` | 只显示少量模型（来自 models.dev 的 OpenAI 目录） | 不填 catalog，让它自己从服务商拉 |
| 填 `catalog=openai,anthropic,google,…` 多个 | 部分版本会变成 0 个模型 | catalog **只填一个**，或干脆不填 |
| 不填 catalog | 自动从服务商拉清单，但**默认只暴露一部分** | 要更多：`magpie provider models a6api +<模型名>` 逐个加，或在供应商页勾选 |

### 第 4 步路线 B：一条命令（AI 代跑）

不想生成链接，也可以直接跑命令，效果相同（会写 `providers.json`，跑之前先跟用户确认；命令里的 Key 会留在终端历史里）：

```text
magpie provider add A6API url=https://a6api.cc/v1 anthropic=https://a6api.cc key=sk-你的Key balance=https://a6api.cc/v1/usage balance.path=$remaining
```

验收：`magpie providers` 里能看到 A6API 和它的模型数（输出含 Key 时请勿截图）。

### 第 4 步备选：手填（链接和命令都不方便时）

| 配置项 | 填什么 | 为什么 |
|---|---|---|
| 名称 | `A6API` | 便于后面按公司分组 |
| Chat / Base URL | `https://a6api.cc/v1` | **必须带 /v1**，不带会被拼成网页地址，返回一堆 HTML |
| Anthropic | `https://a6api.cc` | 给只认 Anthropic 协议的客户端用 |
| API Key | 第 2 步那串 Key | 鉴权 |
| 余额地址 / 字段 | `https://a6api.cc/v1/usage` / `$remaining` | 能直接看到还剩多少钱（必须与 Base URL 同域名） |
| 模型 | 点“拉取模型” | 数量随平台变化，以实际拉取为准 |

## 三、脚本怎么用（都在 `scripts/` 下，纯 Python 3 标准库，需 Python 3.8+）

```powershell
$env:A6API_KEY = 'sk-你的Key'

python .\scripts\check.py        # 环境体检
python .\scripts\verify.py       # 密钥自检（拉列表 + 真发一条，会消耗少量额度）
python .\scripts\list-models.py  # 导出当前 Key 可见的模型名到 models.txt / models.json
python .\scripts\import-link.py  # 生成导入链接（默认不带 Key）
```

四个脚本都是**先判断再动作**：网络错误、401/403/429 都会说清“卡在哪一步、下一步做什么”；请求统一带 User-Agent，可用环境变量 `MAGPIE_SKILL_UA` 覆盖；遇到 429 会按 Retry-After 自动退避重试。

## 四、各 Agent 怎么接（用命令，不手改配置）

Magpie 自带命令行，能直接看和改每个 Agent 的模型，**不用去翻多份配置文件**：

```powershell
magpie ls                     # 看本机认得哪些 Agent、各自现在用哪个模型、配置文件在哪
magpie providers              # 看有哪些供应商、各自的模型数
magpie <agent>                # 看某个 Agent 当前设置
magpie <agent> <模型全名>      # 给它接上，例如 magpie codex a6api/gpt-6.2-sol
magpie <agent> disconnect     # 拔掉，恢复它原来的设置
```

**接入前请先备份**：`magpie ls` 会显示每个 Agent 的配置文件路径，改之前把原文件复制一份（比如 `config.toml.bak`），万一要回退直接还原，或用 `magpie <agent> disconnect`。

`<agent>` 用 `magpie ls` 第一列的名字（小写）。常见落点（以 `magpie ls` 实际输出为准）：

| Agent | 配置文件落点 |
|---|---|
| Claude Code | `~\.claude\settings.json` |
| Codex | `~\.codex\config.toml` |
| OpenCode | `~\.config\opencode\opencode.jsonc` |
| Qoder | `~\.qoder\settings.json` |
| CodeBuddy | `~\.codebuddy\models.json` |
| WorkBuddy / WorkBuddy AI | `~\.workbuddy(-ai)\models.json` |
| OpenBot | `~\AppData\Roaming\OpenBot\openbot-custom-providers-v1.json` |

不想用命令，也可以点 Magpie 界面的 Agents 页，效果一样。

**为什么要绕一层网关**：Key 只在 Magpie 存一份，各 Agent 的 key 用 `magpie-<id>` 这种占位就行。以后换 Key、换供应商、加备用线路，只改 Magpie 一处。

## 五、常见报错对照表

| 现象 | 八成原因 | 处理 |
|---|---|---|
| 返回一大段 HTML / 解析失败 | 地址少了 `/v1` | 改成 `https://a6api.cc/v1` |
| 401 | Key 错、已删、带空格换行 | 重新复制，别带换行 |
| 403 / 余额不足 | 免费额度用完或未领 | 去免费 Token 页看今日额度 |
| 404 model not found | 模型名写错或渠道下架 | 跑 `list-models.py` 对照 |
| 429 | 请求太密或免费次数到顶 | 等一会儿（脚本已自动退避重试一次） |
| 点导入链接没反应 | Magpie 版本较旧，或协议没注册 | 升级到最新版；Windows 首次运行时自动注册 |
| 导入后模型是 0 个 | `catalog` 填了多个 | 只留一个，或不填，然后点“拉取模型” |
| `magpie` 命令找不到 | 没加进 PATH | 用全路径 `%LOCALAPPDATA%\Programs\magpie\magpie.exe` |
| 端口 3425 被占 | 上次 Magpie 没退干净 | 结束 magpie.exe 再启动 |
| 客户端能连但一直转圈 | 走了直连而不是网关 | Base URL 改成 `http://127.0.0.1:3425/v1` |

## 六、红线（写死，不许破）

1. **不在任何文件、截图、聊天记录里写完整 Key**；必须出现时打码成 `sk-****`。
2. **不把自己的 Key 打进链接发给别人**。链接里的 Key 就是机密；公共页面绝不能带 `key` 参数；共享 Key = 共享额度。
3. **不承诺“永久免费”**。免费额度是平台活动，随时会变。
4. 给别人装完，只在对方机器上留他自己的 Key。
5. **不把公司机密、个人隐私、账号密码发给中转模型**。

## 七、参考文件

- `docs/接入流程图-小白版.html` —— 通用版分步图解（双击用浏览器打开）
- `config.example.json` —— 常用地址与参数速查
- `scripts/*.py` —— 四个 Python 脚本（仅标准库）与共用工具 `net_util.py`
- `CHANGELOG.md` —— 更新日志
- 官方文档：接入 https://usemagpie.ai/docs/zh/integrate ｜ 导入链接 https://usemagpie.ai/docs/zh/import
