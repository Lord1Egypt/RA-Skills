---
name: ai-ship-guard
version: 1.0.0
description: AI 编程上线安全排雷器（防漏Key/防删测试）。100% 离线扫描本地源码目录与 Git Diff，30 秒揪出前端密钥裸奔、AI 偷偷删测试/注释断言假变绿、无确认删库/强删文件、无鉴权管理接口等 32 类高危埋雷行号，并直接输出可复制喂给 WorkBuddy / Cursor / Claude Code 的逐行修复指令包。
compatibility: workbuddy, skillhub, red-skill, clawhub, agent-skills-v1
---

# AI 编程上线安全排雷器（`ai-ship-guard`）

> **一句定位**：100% 免费开源、纯本地离线静态安全排雷器：直接扫描代码仓与 `git diff`，**自动抓出真实漏洞行号 + 输出可粘贴给 AI 助手的一键修复指令**。

## 适用场景

当你在用 WorkBuddy、Cursor、Claude Code 等 AI 编程助手写代码、修 Bug、准备合并 PR 或发布上线前，出现以下任一需求时触发本技能：
1. **防 AI 假绿测试**：AI 改完代码 CI 突然全绿，怀疑它悄悄删了测试文件、注释了核心 `assert/expect`、加了 `.skip/xfail` 或在脚本里写了 `|| true`；
2. **防刷爆信用卡（密钥裸奔）**：排查代码仓与前端代码是否残留大模型/云服务/支付 API Key、数据库明文密码或 `NEXT_PUBLIC_`/`VITE_` 前端泄露变量；
3. **防误删库与失控命令**：拦停缺少二次确认门禁的 `rm -rf`、`shutil.rmtree`、`DROP/TRUNCATE`、无 `WHERE` 删表、`shell=True` 与 `git push --force`；
4. **防裸奔管理接口与后门**：定位缺少服务端鉴权的 `/api/admin` 与 `DELETE` 路由、CORS `*`、跳过鉴权开关及关闭 TLS/JWT 验签。

---

## 执行工作流（3 步排雷 + 一键修复）

### 第 1 步：确定扫描范围（源码全仓 / Git Diff / 补丁文件）
向用户确认项目本地目录路径，或直接使用当前工作区目录：
- **发布前全仓体检**：使用 `--repo <项目路径>`；
- **审查 AI 刚改的变更（最推荐）**：使用 `--repo <项目路径> --git-diff`（或 `--git-diff --staged` 查暂存区、`--git-diff HEAD~1` 查最近一次提交）；
- **离线审查 PR 补丁**：使用 `--diff-file <patch路径>`。

### 第 2 步：执行纯本地确定性扫描脚本（严禁凭眼力肉眼估算）
调用随包附带的零外部依赖 Python 3.10+ 脚本：

```bash
# 1) 全仓 + 当前工作区 Git Diff 联合体检（推荐）
python3 scripts/ship_guard_scan.py --repo <你的项目目录> --git-diff --format markdown

# 2) 仅查待提交暂存区（适配 pre-commit 门禁）
python3 scripts/ship_guard_scan.py --repo <你的项目目录> --git-diff --staged --format markdown

# 3) 离线运行内置演示样例（零配置体验）
python3 scripts/ship_guard_scan.py \
  --repo examples/demo_vulnerable_app \
  --diff-file examples/sample_ai_fake_green.patch.txt \
  --format markdown

# 4) 输出机器可读 JSON（供 CI/自动化消费）
python3 scripts/ship_guard_scan.py --repo <你的项目目录> --format json --fail-on blocker
```

### 第 3 步：按红黄绿三灯裁定汇报并交付「一键修复指令包」
严格依据脚本返回的 `verdict` 字段向用户汇报（严禁省略红灯项或擅自修改用户源码）：

| 裁定等级 | 含义 | 退出码（默认 `--fail-on blocker`） | 下一步动作 |
|---|---|---:|---|
| 🔴 **`BLOCKED`** | 检出 ≥ 1 项红灯必改项（密钥裸奔 / AI 删测试或删断言 / 无确认高危删除 / 裸奔管理路由等） | `2` | **阻断上线**：逐项列出文件行号与脱敏片段，并直接给出报告第三节的「一键修复指令包」让用户复制修复，修复后必须复跑本脚本确认红灯归零 |
| 🟡 **`WARNING`** | 0 红灯，但存在 ≥ 1 项黄灯风险提示（如异常吞咽、`xfail`、Debug 开关、带确认提示的递归删除等） | `0` | 逐项请用户人工确认是否为预期行为，再决定是否放行 |
| 🟢 **`PASS`** | 静态规则 0 命中（注意核查报告中 `inline_ignore_markers` 行内豁免计数是否异常增多） | `0` | 可继续进入常规功能回归测试与人工 Code Review |

---

## 32 条内置规则覆盖维度（`rules/safety_rules_v1.json`）

1. **密钥与凭据泄露（`SEC-001` ~ `SEC-010`）**：主流大模型/云/GitHub/支付密钥、PEM 私钥、`NEXT_PUBLIC_`/`VITE_` 前端泄露、明文数据库连接串、硬编码密钥赋值；内置占位符白名单降误报，且扫描报告对疑似密钥自动中段打码防二次泄露。
2. **AI 假绿测试与吞错（`FGT-001` ~ `FGT-008`）**：Git Diff 删除测试文件、净删除/注释核心断言、`.skip`/`unittest.skip`/`pytest.mark.skip`、`xfail`、恒真假断言（`assert True`）、空异常吞咽、`|| true` / `continue-on-error`、`@ts-nocheck`。
3. **无确认破坏性操作（`DST-001` ~ `DST-007`）**：递归强制删除、`DROP`/`TRUNCATE`、无 `WHERE` 删表、`git push --force`/`reset --hard`、`shell=True`/`os.system`/`eval`/`exec`、非原子直写敏感配置、强制跳过确认参数。
4. **鉴权缺失与安全后门（`AUTH-001` ~ `AUTH-007`）**：CORS `*`、无服务端鉴权守卫的 `/api/admin` 与 `DELETE` 路由（带上下文鉴权中间件识别降误报）、调试跳过鉴权开关、关闭 TLS 校验、JWT 禁验签、生产 Debug 开关、`chmod 777`。

---

## 可选：接入本地 Git `pre-commit` 自动拦截

将随包模板 `templates/pre_commit_hook.sh` 复制到目标仓库 `.git/hooks/pre-commit` 并赋予可执行权限，即可在每次 `git commit` 前自动离线扫描暂存区：
```bash
cp templates/pre_commit_hook.sh /path/to/your-repo/.git/hooks/pre-commit
chmod +x /path/to/your-repo/.git/hooks/pre-commit
```

---

## 安全边界与免责声明

- **100% 本地离线**：本工具纯本地只读扫描源码与本地 `git diff`，**不发起任何网络请求、不读取系统环境变量明文、不执行被测代码、不上传任何项目文件**。
- **交付边界**：本工具仅作为上线前的纯本地静态模式匹配扫描与工程辅助工具，**不自动修改用户源码，不承诺“绝对无漏洞”或“替代专业渗透测试”**，最终上线安全性仍需结合动态测试与人工安全复核确认。
