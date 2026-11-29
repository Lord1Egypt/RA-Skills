---
name: openclaw-security-toolkit
slug: openclaw-security-toolkit
displayName: OpenClaw Security Toolkit（安全管家）
version: 1.2.1
summary: 审计 OpenClaw 本地配置、扫描暴露密钥（含阿里云/腾讯云/企业微信等国内服务）、管理访问权限并生成安全报告。纯本地运行，不联网、不上传任何数据；支持配置回滚、环境自检与 CI 集成。
description: 当用户需要对 OpenClaw 做安全自查时使用：安全审计、配置检查、密钥泄露扫描、令牌强度与轮换、设备与频道权限检查、安全加固、生成报告。触发词：安全审计、扫密钥、检查配置、令牌轮换、权限检查、安全加固、安全报告。不用于代码调试、架构评审或翻译。
tags:
  - OpenClaw
  - 安全审计
  - 密钥扫描
  - 访问控制
  - 安全加固
  - 国内云服务
license: MIT
homepage: https://github.com/hkall/openclaw-security-toolkit
---

# OpenClaw Security Toolkit

本地安全管家：审计配置、扫描暴露密钥、检查访问权限、管理令牌、生成报告。

> 本 Skill 完全在本机运行，使用 Python 标准库，无外部依赖、无网络请求、不上传任何配置或密钥内容。

## 30 秒快速开始

```bash
# 1) 把 SKILL_DIR 设为技能实际所在目录（把 {baseDir} 替换为真实路径）
SKILL_DIR=/path/to/openclaw-security-toolkit

# 2) 快速状态
python3 "$SKILL_DIR/scripts/main.py" status

# 3) 完整审计并输出 JSON（stdout 是纯 JSON，可直接管道给 jq）
python3 "$SKILL_DIR/scripts/main.py" audit --format json

# 4) 密钥扫描（--deep 会包含 credentials/ 与 workspace/）
python3 "$SKILL_DIR/scripts/main.py" scan --deep
```

> Agent 调用时，把 `{baseDir}` 替换为技能包的绝对路径；上面用 `SKILL_DIR` 变量是为了让命令可直接复制运行。

## 目录导航（按需阅读，不必一次读完）

| 想做什么 | 读哪里 |
|---|---|
| 只看怎么用 | 本文件「命令参考」 |
| 判断该不该用 | 本文件「能力边界」与「触发规则」 |
| 出错了怎么办 | `references/error-handling.md` |
| 常见疑问与反模式 | `references/faq.md` |
| 安全配置建议 | `references/security-best-practices.md` |
| 看报告长什么样 | `examples/sample-report.md` |
| 加固/轮换后想撤销 | 本文件「回滚与环境自检」 |
| 按角色快速上手 | 本文件「按角色使用」 |

## 能力边界

| 能做 | 不能做 |
|---|---|
| 读取并审计本机 `~/.openclaw/openclaw.json` | 不扫描云端、远程主机或 SSH 另一端的配置 |
| 扫描 `~/.openclaw/` 下的 `.env`、`credentials/`、`workspace/` | 不扫描整个磁盘（仅 `--path` 显式给出的路径） |
| 检测 OpenAI/飞书/阿里云/腾讯云/企业微信/钉钉/微信支付等密钥 | 不保证识别所有私有或新出现的密钥格式 |
| 检查令牌长度与熵、给出轮换建议、执行轮换 | 不替代身份提供商，不管理外部服务 API Key 的生命周期 |
| 检查设备配对、频道 allowFrom、执行审批、插件白名单 | 不自动删除设备、不修改频道权限、不改动网关绑定地址 |
| 生成 table / JSON / Markdown 报告 | 不自动上报、不发送邮件或消息到外部 |
| 自动修复「认证模式」与「令牌强度」两项 | 不保证修复后网关立即可用，仍需 `openclaw gateway restart` |

**输入与规模约束**：单文件建议不超过 20 MB；`--deep` 扫描目录建议不超过 10,000 个文本文件。超出规模时请缩小 `--path` 范围，工具会对无法读取的部分明确标记「检查未完成」，而不是跳过。

## 按角色使用（分层阅读）

**Level 1 · 只看结果（所有人）**：`status` → `audit --format json` → 把报告交给 Agent 解读。

**Level 2 · 开发者自查**：只需只读命令，不需要 OpenClaw 也可扫指定目录：
```bash
python3 "$SKILL_DIR/scripts/main.py" scan --path ./myproject --format json
python3 "$SKILL_DIR/scripts/main.py" --list-rules
```
关注 `scan` 的掩码指纹与 `evidence`，不要修改 `~/.openclaw/`。

**Level 3 · 管理员加固**：先体检，再干跑，再写入，最后可回滚：
```bash
python3 "$SKILL_DIR/scripts/main.py" doctor --format json
python3 "$SKILL_DIR/scripts/main.py" harden --dry-run
python3 "$SKILL_DIR/scripts/main.py" harden --fix
python3 "$SKILL_DIR/scripts/main.py" token rotate --yes
python3 "$SKILL_DIR/scripts/main.py" token restore --list
python3 "$SKILL_DIR/scripts/main.py" token restore --latest
openclaw gateway restart
```

**Level 4 · CI / 定时任务**：`--format json` + 退出码 `0/1/2/3/4`；`2` 表示检查不完整，**不能当作通过**。
```bash
python3 "$SKILL_DIR/scripts/main.py" doctor --format json || exit 3
python3 "$SKILL_DIR/scripts/main.py" audit --format json > audit.json
rc=$?
case "$rc" in 0) echo PASS;; 1) echo "发现风险";; *) echo "结果不可判定";; esac
exit "$rc"
```
本工具只提供 CLI 与退出码契约，不内置 HTTP API、Webhook 或事件回调；需要自动化请用上述 cron / CI 方式编排。

## 回滚与环境自检

所有写操作（`token rotate --yes`、`harden --fix`、`audit --fix`）都会把原配置备份为 `~/.openclaw/openclaw.json.bak-<20 位时间戳>`，权限 0600。回滚是一等命令，不必手写 `cp`：

```bash
python3 "$SKILL_DIR/scripts/main.py" token restore --list
python3 "$SKILL_DIR/scripts/main.py" token restore --latest
python3 "$SKILL_DIR/scripts/main.py" token restore --from openclaw.json.bak-20261129103000
```

`--from` 只接受备份文件名（拒绝路径与 `..`），回滚前会再备份当前配置，防止误操作丢失现状。恢复后需 `openclaw gateway restart`。

`doctor` 在写操作前检查 Python 版本、技能配置、规则数量、OpenClaw 配置可读性、文件权限、HOME 可写与备份通道，输出结构化 JSON；失败项列出在 `failed`，退出码 2 表示环境不完整。

## 触发规则

**显式调用**：`openclaw-security audit`、`scan`、`token rotate` 等 7 个子命令。

**自然语言触发示例**：

- “帮我检查一下 OpenClaw 的配置安全”
- “扫一下有没有 API Key 泄露”
- “令牌是不是太弱了，轮换一下”
- “看看有没有陌生设备配对”
- “生成一份安全报告”

**不应触发**：代码调试、架构评审、翻译、通用编程问题、与本工具无关的密钥（如 Git 凭据）管理。

**自动化场景**：退出码可被 CI 直接消费——`0` 安全、`1` 发现风险、`2` 检查不完整、`3` 配置错误、`4` 用法错误。可在定时任务中执行 `audit --format json`，并在退出码非 0 时告警。

## 命令参考

| 命令 | 作用 | 常用参数 |
|---|---|---|
| `status` | 快速分数概览 | `--format json` |
| `audit` | 8 类配置与访问检查 | `--deep`、`--fix` |
| `scan` | 密钥扫描（17 条内置规则） | `--deep`、`--pattern <正则>`、`--path <路径>`（可重复）、`--list-rules` |
| `access` | 设备/频道权限清单 | `list` / `devices` / `users` |
| `token` | 令牌状态、轮换与回滚 | `status`、`rotate --yes`、`--length 32`、`restore --latest`、`restore --from <名>`、`list-backups` |
| `report` | 汇总审计 + 扫描报告 | `--format json\|md\|table`、`-o <文件>` |
| `harden` | 加固检查与修复 | `--fix`、`--dry-run` |
| `doctor` | 环境与配置自检（写操作前建议先跑） | `--format json` |

公共参数 `--format / --lang / --quiet / --verbose / --output` 在子命令前后都可用。

## 输出与退出码

- `--format json`：stdout 为**纯 JSON**，横幅与诊断信息走 stderr，可直接 `| jq`。
- `--format md`：Markdown 报告；`--format table`：终端表格（默认）。
- 所有格式都支持 `-o <文件>` 落盘；报告中的密钥仅以掩码 + SHA-256 前 12 位指纹呈现，**绝不出现完整值**。
- 退出码：`0` 正常；`1` 发现风险；`2` 检查不完整（结果不可判定为安全）；`3` 配置错误；`4` 用法错误。

## 异常处理（摘要）

配置文件缺失或损坏、路径不存在、正则无效、权限不足时，工具会产出带 `incomplete: true` 的条目并显著提示，**不会静默输出「未发现安全问题」**。完整分类表、降级策略与「未完成项声明模板」见 `references/error-handling.md`。

## 安全与权限声明

- 只读操作：审计、扫描、状态、报告、访问清单。
- 写操作：`token rotate --yes`、`harden --fix`、`audit --fix`，会修改 `~/.openclaw/openclaw.json`；执行前自动备份为 `openclaw.json.bak-<时间戳>`（权限 0600），采用原子替换，失败不影响原文件。可用 `token restore --latest` 一键回滚。
- 生成的报告与终端日志可能包含敏感文件路径和密钥指纹，请按敏感材料保管。
- 原始项目作者：hkall（ClawHub），许可 MIT。本版本由 SkillHub 社区维护，保留原始致谢。

## 版本

v1.2.1 — 移除包内 Python 字节码（`.pyc`/`.pyo`/`.pyd`），满足 ClawHub 安全扫描要求；功能与 v1.2.0 一致。
v1.2.0 — 新增一键回滚（`token restore`）、环境自检（`doctor`）、18 个隔离单元测试；修复 `token.py` 与标准库同名导致的 import 冲突、argparse 用法错误退出码、配置错误时 JSON 输出不纯净；SKILL.md 增加按角色分层指南与自动化契约。
v1.1.0 — 修复密钥明文泄露、CLI 参数失效、JSON 输出污染；补齐异常可见性、国内密钥规则、FAQ 与错误处置文档。
