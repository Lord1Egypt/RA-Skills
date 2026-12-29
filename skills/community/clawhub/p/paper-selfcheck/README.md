# PaperShield (`@clip2md/paper-selfcheck`) — 定稿盾官方 ClawHub 旗舰技能

定稿盾（PaperShield）面向 **ClawHub / OpenClaw / Claude Code / Codex** 的官方学术论文送审前自检与国标 Word 排版 Skill。内置**零第三方依赖 Python 3 CLI**，同时支持**原生 Streamable HTTP MCP**。

Official PaperShield flagship skill for **ClawHub, OpenClaw, Claude Code, and Codex**. Ships with a **zero-dependency Python 3 stdlib CLI** and also works over **native Streamable HTTP MCP**.

---

## 核心能力 / Key Capabilities

- **免登录即时试测（No-Login Instant Trials）**：无需注册即可跨公开学术库（Crossref / OpenAlex / PubMed / AMiner）秒测 1~2 条参考文献真伪（`try-citations`）或排查单段论文摘要的 AIGC 模板痕迹（`try-aigc`）。
- **零文件 0 额度官方样稿（0-Quota Sample Rehearsal）**：配置令牌后可运行 `sample`，0 扣费预览完整段落级 AIGC 定位、假文献冲突证据与国标排版诊断。
- **无损 `.docx` 二进制上传槽位直传（Lossless `.docx` Upload Slot）**：`check-docx` 先在本地执行涉密标识预检，再通过签名上传槽位直传 `.docx` 原件，**绝不转为 Markdown**，完整保护 `m:oMath` 数学公式、行内图片、脚注与域代码。
- **`v1/v2` 改稿增量复检与国标双版导出（Recheck Diff & GB/T DOCX Export）**：复用 `project_id` 启用段落 SHA-256 增量缓存并通过 `compare` 量化改善幅度；定稿后调用 `export-docx` 按 `GB/T 7713.2-2022`（或非涉密实验性 `GB/T 9704-2012`）导出**洁净定稿版**与原生 **Word 修订对比版（Track Changes）** `.docx`。

---

## 快速安装 / Installation

```bash
# ClawHub / OpenClaw
clawhub install clip2md/paper-selfcheck
```

或直接将本目录复制到对应 AI 助手的 Skills 路径：
- **Claude Code**：`~/.claude/skills/paper-selfcheck`
- **Codex**：`~/.codex/skills/paper-selfcheck`
- **OpenClaw**：`<workspace>/skills/paper-selfcheck`

---

## 快速上手 / Quickstart

### 1. 免登录即时试测（无需令牌）

```bash
python3 scripts/papershield_cli.py try-citations \
  --text "[1] Vaswani A, Shazeer N. Attention Is All You Need[C]//NeurIPS. 2017." \
  --style gbt7714 --json

python3 scripts/papershield_cli.py try-aigc \
  --text "本研究基于 2022-2025 年公开语料对学术论文引文真实性开展实证统计分析，并评估不同核验策略的召回与误报表现。" \
  --json
```

### 2. 配置个人访问令牌（`0600` 本地加密权限，仅限 `stdin`）

前往 `https://paper.clip2md.cn/app/` 生成个人访问令牌（`psc_pat_...`）：

```bash
printf '%s' "$PAPERSHIELD_TOKEN" | python3 scripts/papershield_cli.py auth set --token-stdin
python3 scripts/papershield_cli.py auth status --json
```

凭证原子保存至 `~/.papershield/credentials.json`（目录 `0700`，文件 `0600`）。

### 3. 全流程常用命令

```bash
# 0 额度官方示例样稿演练
python3 scripts/papershield_cli.py sample --json

# 查询账号额度与透明价目（只读）
python3 scripts/papershield_cli.py quota --json

# 批量核验参考文献
python3 scripts/papershield_cli.py verify-citations --file refs.txt --style gbt7714 --json

# 分章节纯文本日检
python3 scripts/papershield_cli.py check-text --file abstract.txt --title "摘要日检" --json

# 本地 .docx 无损槽位直传自检
python3 scripts/papershield_cli.py check-docx --docx thesis_v1.docx --title "毕业论文初稿" --json

# 查询任务进度/结构化报告
python3 scripts/papershield_cli.py result --run-id <run_id> --wait-seconds 15 --json

# 改稿后对比 v1/v2 改善战果
python3 scripts/papershield_cli.py compare --project-id <project_id> --json

# 按 GB/T 7713.2-2022 冻结公式导出洁净版 + Word 修订对比版 .docx
python3 scripts/papershield_cli.py export-docx \
  --run-id <run_id> --profile GB_T_7713_2_2022 --enable-polish --json
```

### 4. 原生 Streamable HTTP MCP 接入

若客户端原生支持远程 Streamable HTTP MCP，可直接配置端点 `https://paper.clip2md.cn/mcp`（支持 OAuth 2.1 DCR + PKCE S256 或 Bearer `psc_pat_...` 令牌）。详细接入指南见 `https://paper.clip2md.cn/guides/workbuddy-paper-mcp`。

---

## 安全与合规边界 / Security & Compliance

- **涉密硬拦截**：CLI 在任何网络请求前于本地扫描文本与 `.docx` XML，命中 `绝密★` / `机密★` / `秘密★` 立即中止退出（退出码 `2`），服务端亦内存硬拦截。
- **合规透明**：严格遵循 `GB 45438-2025` 透明标识要求，仅用于学术自查、引文防幻觉核验与国标版式整理，不提供剥离 AI 标识或代写服务；原稿独立 **AES-256-GCM** 加密存储 168 小时自动销毁并支持随时一键粉碎（`SHRED-` 回执），不用于模型训练。
- **开源许可**：`MIT-0`
