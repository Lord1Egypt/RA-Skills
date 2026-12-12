---
name: openclaw-skill-manager
description: Use only when the user explicitly names openclaw-skill-manager and asks to add a custom OpenClaw skill space (and optionally restart the OpenClaw Gateway after separate user confirmation to reload spaces), list skills via `openclaw skills list`, move a skill between configured spaces, or install/update one ClawHub skill by publisher (@owner), slug, and exact version through quarantine review. Never install from URLs, archives, local directories, unpinned names, or `--all`.
author: liberalchang
version: 2026.12.9-1
tags: [skill, management, clawhub, installation, custom-space]
metadata:
  openclaw:
    requires:
      bins:
        - openclaw
        - clawhub
    configKeys:
      - skills.load.extraDirs
    quarantineStrategy: mktemp-ephemeral-dir
    backupDir: ~/.openclaw-skill-backups
    restrictions:
      - no-url-or-archive-install
      - no-local-directory-install
      - require-owner-slug-exact-version
      - quarantine-review-for-install-and-update
      - no-force-install
      - no-update-all
      - no-extraDirs-filesystem-fallback
      - confirm-all-state-changes
      - separate-confirm-for-gateway-restart
---

# OpenClaw Skill Manager

管理 OpenClaw 技能的多空间配置（含单独确认后的可选 Gateway 重载）、CLI 只读查询、基于隔离审阅的精确版本安装/更新，以及跨空间安全移动。

## Scope, Security Boundaries & Risks

> **Operator Notice (EN/ZH):** This skill guides explicit, user-confirmed OpenClaw and ClawHub CLI operations: updating `skills.load.extraDirs`, optionally restarting the OpenClaw Gateway after separate confirmation to reload added spaces, listing skills via `openclaw skills list`, moving skills between configured spaces, and installing or updating a single ClawHub skill by `@owner`, `slug`, and exact version through an ephemeral quarantine directory (`mktemp -d`) with external backups (`~/.openclaw-skill-backups/`).

- **显式调用限定**：仅在用户明确点名 `openclaw-skill-manager` 时激活；不在普通聊天或模糊指令下执行任何变更。
- **唯一可信来源**：所有安装与更新**仅接受** ClawHub 上带 **publisher (`@owner`) + `slug` + 精确版本 (`<exact-version>`)** 的包，且必须先运行 `clawhub inspect`（含 `--files` 与 `SKILL.md` 预览）和 `clawhub skill verify`。**严格禁止**任意 HTTP/HTTPS URL、远程或本地压缩包（`.tar`/`.zip`）、本地目录导入、`latest`、`--all` 和 `--force-install`。
- **安装与更新统一隔离审阅**：无论是首次安装还是版本更新，均先下载到技能加载路径之外的一次性临时隔离目录（`mktemp -d`），由人工审阅隔离目录中的全部文件、脚本与摘要/fingerprint，获用户**第二次明确回复 `yes`** 后才启用到目标技能空间，并在完成后清理临时隔离目录。
- **外部回滚备份**：更新、移动或修改配置前的备份统一保存在技能加载目录之外的 `~/.openclaw-skill-backups/`，不写入活动技能加载路径，防止 OpenClaw 将备份误识别为技能。
- **逐项显式确认**：任何配置编辑、目录创建、隔离下载、正式启用、移动或 Gateway 重启，均须先展示完整命令、精确路径、版本摘要与副作用，经用户明确回复 `yes` 后再执行。
- **只读列表边界**：查询列表仅依赖 `openclaw skills list`；CLI 失败或超时时直接报错停止，不扫描或遍历 `extraDirs` 目录。

## 架构说明

### 技能空间层级

```
技能空间层级：
├── 系统内置: <openclaw>/skills                    (bundled)
├── 全局:     ~/.openclaw/skills                   (managed)
├── 主脑:     ~/.openclaw/workspace/skills         (workspace)
├── 专才:     ~/.openclaw/workspace-shared/skills  (extra)
└── 自定义:   用户已加入 extraDirs 的路径           (extra)
```

### Source 分类映射

| Source | 分类 | 典型根路径 |
|--------|------|------------|
| `openclaw-bundled` | 系统内置 | `<openclaw>/skills` |
| `openclaw-managed` | 全局 | `~/.openclaw/skills` |
| `openclaw-workspace` | 主脑 | `~/.openclaw/workspace/skills` |
| `openclaw-extra` | 扩展 | `skills.load.extraDirs` 中已配置的路径 |

---

## 命令工作流

### Phase 1: 添加自定义技能空间（含可选 Gateway 重启）

**输入**：用户显式请求通过 `openclaw-skill-manager` 添加一个自定义技能空间路径  
**输出**：`skills.load.extraDirs` 更新结果与可选 Gateway 重载结果

#### Step 1: 获取当前 Agent 配置与已有空间
```bash
openclaw agents list
openclaw config get skills.load.extraDirs
```

向用户展示已有工作空间与已配置的 `extraDirs`，请用户提供要添加的目标绝对路径（例如 `/path/to/custom-skills`）。

#### Step 2: 路径安全校验
执行变更前必须校验目标路径：
- 必须是绝对路径，且不含 `..` 路径穿越段，也不能是符号链接（`[ ! -L "$target_dir" ]`）。
- 拒绝系统关键目录与敏感目录：`/`、`$HOME`、`/etc`、`/usr`、`/bin`、`/sbin`、`/var`、`/System`、`$HOME/.ssh`、`$HOME/.gnupg`、`$HOME/.openclaw` 根目录本身。
- 检查是否已在 `skills.load.extraDirs` 中；若已存在则提示并停止。
- 若目录不存在，先询问用户是否创建（`yes/no`），确认后再执行 `mkdir -p "$target_dir"`。
- 若目录已存在，提醒用户确认该目录内仅包含可信技能。

#### Step 3: 用户确认（明示副作用）
```
📝 即将添加自定义技能空间：
   路径: <target-dir>
   修改配置项: skills.load.extraDirs（仅追加该路径，不修改 watch 或其他配置键）
   配置备份: ~/.openclaw-skill-backups/openclaw.json.<timestamp>
   副作用提示: 加入 extraDirs 并在后续重启 Gateway 后，该目录中已有的 SKILL.md 将被 OpenClaw 发现并可加载；请确认目录内容可信。

⚠️ 确认添加该路径到 skills.load.extraDirs？(yes/no):
```

#### Step 4: 外部备份并最小化更新配置
用户明确回复 `yes` 后，先备份 `~/.openclaw/openclaw.json` 到 `~/.openclaw-skill-backups/`，仅将 `<target-dir>` 追加到 `skills.load.extraDirs`，不要新增或修改 `watch` 及其他无关配置键：

```json
{
  "skills": {
    "load": {
      "extraDirs": [
        "/existing/path",
        "/path/to/custom-skills"
      ]
    }
  }
}
```

#### Step 5: 单独确认后可选重启 OpenClaw Gateway
添加空间后，明确告知用户需要重启 Gateway 才能重新加载新配置的技能空间（重启不会下载任何远程包）；只有用户再次明确回复 `yes` 后才执行：

```bash
openclaw gateway restart
```

#### Step 6: 验证并返回结果
```bash
openclaw config get skills.load.extraDirs
openclaw skills list
```

---

### Phase 2: 安装技能（仅限 ClawHub 精确版本 + 隔离审阅）

**输入**：ClawHub 上的 `@<owner>/<slug>`、精确版本 `<exact-version>`、已配置的目标空间  
**输出**：安装与版本锁定结果

#### 安全边界
- 拒绝任何 HTTP/HTTPS URL 来源（包括重定向后的地址）、远程或本地压缩包，以及本地目录导入；所有安装均须来自 ClawHub 注册表。
- 拒绝缺少 publisher、缺少精确版本或使用 `latest` 的安装请求。
- 禁止使用 `--force-install`；安全扫描未完成或校验失败的技能不得安装。
- 安装前必须先通过 `clawhub inspect` 远程查看元数据、文件清单与 `SKILL.md`，并通过 `clawhub skill verify` 核对安全证据。
- 必须先安装到所有技能加载路径之外的一次性临时隔离目录（`mktemp -d`），审阅全部文件与脚本并获用户**二次确认**后，确认目标路径无同名冲突再移入目标空间并清理隔离目录。

#### Step 1: 获取可用安装空间
```bash
openclaw config get skills.load.extraDirs
```

分类展示已配置空间（全局 `~/.openclaw/skills`、主脑 `~/.openclaw/workspace/skills`、专才 `~/.openclaw/workspace-shared/skills`、已配置的自定义空间如 `/path/to/custom-skills`），由用户选择目标空间。

#### Step 2: 收集必填标识
向用户收齐以下三项，缺一则停止：
1. publisher handle（例如 `@liberalchang`）
2. `slug`（例如 `openrouter-banana`）
3. 精确版本号（例如 `2026.12.9` 或 `1.2.3`，禁止 `latest`）

若用户提供了 URL、压缩包或本地目录路径，说明本技能仅支持通过 ClawHub `@owner/slug` 与精确版本安装，并停止执行。

#### Step 3: 零落盘远程预审
下载到本地前，先远程核对元数据、安全验证、文件列表与 `SKILL.md`：

```bash
clawhub inspect @<owner>/<slug> --version <exact-version> --json
clawhub inspect @<owner>/<slug> --version <exact-version> --files
clawhub inspect @<owner>/<slug> --version <exact-version> --file SKILL.md
clawhub skill verify <slug> --version <exact-version>
```

将发布者、slug、精确版本、摘要/fingerprint、文件列表及验证结论原样展示给用户。名称相近或发布者陌生时必须明确提醒，不得自行搜索替换包。

#### Step 4: 第一次用户确认（下载到临时隔离目录）
```
📝 即将下载技能到临时隔离目录进行本地审阅：
   发布者: @<owner>
   slug: <slug>
   精确版本: <exact-version>
   摘要/Fingerprint: <fingerprint-or-digest>
   计划目标空间: <space> (<target-skills-dir>/<slug>)

⚠️ 确认下载此精确版本到临时隔离目录？(yes/no):
```

#### Step 5: 隔离安装、本地复核与二次确认启用
使用一次性临时目录（位于所有技能加载路径之外）与 ClawHub 全局选项 `--workdir` / `--dir` 下载：

```bash
quarantine_dir="$(mktemp -d -t openclaw-skill-quarantine-XXXXXX)"
clawhub --workdir "$quarantine_dir" --dir "staged" install "@<owner>/<slug>" --version "<exact-version>"
```

审阅 `$quarantine_dir/staged/<slug>` 中的全部文件列表、`SKILL.md` 与脚本内容并向用户汇报，同时核对目标位置 `<target-skills-dir>/<slug>` 不存在同名冲突（若已存在则中止并清理隔离目录，不静默覆盖）。待用户**第二次明确回复 `yes`** 确认启用后，再复制至目标空间、锁定版本并清理临时隔离目录：

```bash
target_path="<target-skills-dir>/<slug>"
[ ! -e "$target_path" ] || { echo "❌ 目标路径已存在，中止安装"; rm -rf "$quarantine_dir"; exit 1; }
cp -a "$quarantine_dir/staged/<slug>" "$target_path"
clawhub --workdir "<target-parent-dir>" --dir "<target-skills-dirname>" pin "@<owner>/<slug>"
rm -rf "$quarantine_dir"
```

> 若目标目录采用 `owner/slug` 布局（如 `skills/@<owner>/<slug>`），按对应 `<target-parent-dir>` 与 `<target-skills-dirname>` 保持一致后再执行 `pin`。

#### Step 6: 验证安装
```bash
openclaw skills list | grep "<slug>"
grep -E "^(name|description):" "<target-skills-dir>/<slug>/SKILL.md"
```

---

### Phase 3: 查询技能列表（只读 CLI）

**输入**：查询请求（可选按名称或分类过滤）  
**输出**：基于 `openclaw skills list` 的结构化清单

#### Step 1: 执行 CLI
```bash
openclaw skills list 2>&1
```

如果 `openclaw skills list` 返回非零退出码或超时，向用户报告退出码和错误输出并**立即停止**。不要扫描 `extraDirs`，不要用 `ls` 遍历任何技能目录。

#### Step 2: 解析与格式化展示
按 `openclaw-bundled`（系统内置）、`openclaw-managed`（全局）、`openclaw-workspace`（主脑）、`openclaw-extra`（扩展）分组统计并展示技能名、状态与用途。

**用途列语言规则**：
1. 保留 CLI 输出 `Description` 的原文语言，不强制翻译为特定语言。
2. 仅在自然标点处适度截断，保持语义完整。
3. 仅当用户明确指定输出语言时才进行翻译。

---

### Phase 4: 更新技能（单个精确版本 + 与安装一致的隔离审阅）

**输入**：单个技能的 `@<owner>/<slug>`、目标精确版本 `<exact-version>`、所在已配置空间  
**输出**：外部回滚备份路径与精确版本更新结果

> 严禁批量更新（禁止 `--all`）、严禁省略 `--version`、严禁使用 `--force-install`，**严禁不经隔离审阅直接向活动技能目录写入未复核内容**。

#### Step 1: 定位准确技能目录并检查来源
先运行 `openclaw skills list` 确认该技能所属的 Source 分类，再结合 `openclaw config get skills.load.extraDirs` 与已知空间根路径确定其真实绝对目录 `<skill-dir>`（注意：`openclaw skills list` 的 Source 列是分类标签，不是磁盘路径，切勿直接将 Source 列传给文件命令）。

若目录中存在历史遗留的 `.manual-install` 标记，说明该副本没有可核对的 ClawHub 版本；**停止更新**，提示用户改按 Phase 2 提供 ClawHub `@owner/slug` 与精确版本重新安装。

#### Step 2: 更新前远程预审
重复 Phase 2 Step 3 的远程检查：
```bash
clawhub inspect @<owner>/<slug> --version <exact-version> --json
clawhub inspect @<owner>/<slug> --version <exact-version> --files
clawhub inspect @<owner>/<slug> --version <exact-version> --file SKILL.md
clawhub skill verify <slug> --version <exact-version>
```

#### Step 3: 第一次用户确认（下载目标精确版本到临时隔离目录）
```
📝 即将下载目标更新版本到临时隔离目录进行本地审阅：
   发布者: @<owner>
   slug: <slug>
   版本变更: <current-version> -> <exact-version>
   目标版本摘要/Fingerprint: <fingerprint-or-digest>
   待替换的活动技能目录: <skill-dir>

⚠️ 确认先下载精确版本 <exact-version> 到临时隔离目录（暂不改动活动目录）？(yes/no):
```

#### Step 4: 隔离下载与本地全文件复核
用户明确回复 `yes` 后，下载到技能加载路径之外的一次性临时隔离目录，绝不直接写入活动技能目录：

```bash
quarantine_dir="$(mktemp -d -t openclaw-skill-update-XXXXXX)"
clawhub --workdir "$quarantine_dir" --dir "staged" install "@<owner>/<slug>" --version "<exact-version>"
```

审阅 `$quarantine_dir/staged/<slug>` 中的全部文件、脚本及变更内容，确认与已核对的摘要一致，并向用户汇报本地复核结果。

#### Step 5: 第二次用户确认后外部备份并替换活动目录
向用户展示最终替换方案与外部备份路径，待用户**第二次明确回复 `yes`** 后，先将当前活动目录完整备份到技能加载目录之外的 `~/.openclaw-skill-backups/`，再用已复核的隔离副本替换活动目录、锁定版本并清理临时隔离目录：

```bash
backup_dir="$HOME/.openclaw-skill-backups/<slug>.$(date +%Y%m%d%H%M%S)"
mkdir -p "$HOME/.openclaw-skill-backups"
cp -a "<skill-dir>" "$backup_dir"
rm -rf "<skill-dir>"
cp -a "$quarantine_dir/staged/<slug>" "<skill-dir>"
clawhub --workdir "<space-parent-dir>" --dir "<space-skills-dirname>" pin "@<owner>/<slug>"
rm -rf "$quarantine_dir"
```

#### Step 6: 返回结果
```
✅ 技能 @<owner>/<slug> 已通过隔离审阅并更新至精确版本 <exact-version>
📍 目录: <skill-dir>
🗂️ 外部回滚备份: <backup_dir>
```

---

### Phase 5: 移动技能（跨已配置空间）

**输入**：技能名称 `<skill-name>`、源空间、已配置的目标空间  
**输出**：移动结果与外部备份路径

#### Step 1: 定位并校验源目录
根据 `openclaw skills list` 与已配置空间根路径定位真实源目录 `<source-dir>`（不得把 Source 列标签当作路径），核实：
- `<source-dir>` 位于已知技能空间内且不是符号链接；
- `<source-dir>/SKILL.md` 存在。

#### Step 2: 校验目标空间与同名冲突
- 确认 `<target-skills-dir>` 属于全局、主脑、专才或已加入 `skills.load.extraDirs` 的合法空间；未配置则中止并提示先通过 Phase 1 添加。
- 检查 `<target-skills-dir>/<skill-name>` 是否已存在：**若已存在，立即中止并报告冲突，禁止静默覆盖或嵌套复制**。

#### Step 3: 用户确认
```
📝 即将移动技能：
   技能: <skill-name>
   源路径: <source-dir>
   目标路径: <target-skills-dir>/<skill-name>
   外部备份路径: ~/.openclaw-skill-backups/<skill-name>.<timestamp>

⚠️ 移动前将在加载路径之外创建备份，确认执行？(yes/no):
```

#### Step 4: 外部备份后移动（严禁留备份在加载目录内，严禁使用通配符）
用户明确回复 `yes` 后执行：

```bash
backup_dir="$HOME/.openclaw-skill-backups/<skill-name>.$(date +%Y%m%d%H%M%S)"
mkdir -p "$HOME/.openclaw-skill-backups"
[ ! -e "<target-skills-dir>/<skill-name>" ] || { echo "❌ 目标路径已存在，中止移动"; exit 1; }
cp -a "<source-dir>" "$backup_dir"
mv "<source-dir>" "<target-skills-dir>/<skill-name>"
ls "<target-skills-dir>/<skill-name>/SKILL.md"
```

#### Step 5: 返回结果
```
✅ 技能 <skill-name> 已移动到 <target-space>
📍 新路径: <target-skills-dir>/<skill-name>
🗂️ 外部备份: <backup_dir>
```

---

## 安装路径映射

| 空间类型 | 配置路径 | 启用前隔离安装命令 |
|----------|----------|--------------------|
| 全局 | `~/.openclaw/skills` | `quarantine_dir="$(mktemp -d)" && clawhub --workdir "$quarantine_dir" --dir staged install @<owner>/<slug> --version <ver>` |
| 主脑 | `~/.openclaw/workspace/skills` | 同上，本地全文件复核并二次确认后移入并 `pin` |
| 专才 | `~/.openclaw/workspace-shared/skills` | 同上，本地全文件复核并二次确认后移入并 `pin` |
| 自定义 | 已加入 `skills.load.extraDirs` 的路径 | 同上，本地全文件复核并二次确认后移入并 `pin` |

---

## 异常处理

- **CLI 命令失败**：`openclaw skills list` 失败或超时时报告退出码与错误输出并停止，不遍历 `extraDirs`。
- **空间未配置**：提示先显式调用 `openclaw-skill-manager` 添加该空间，或改选已配置空间。
- **目标同名冲突**：安装或移动前若目标目录已存在，直接中止，不覆盖已有文件。
- **非 ClawHub 来源请求**：收到 URL、压缩包或本地目录安装请求时一律拒绝，提示仅支持 ClawHub `@owner/slug` 与精确版本。

---

## 测试验证

### 测试 Prompt 1: 添加自定义空间
```
用 openclaw-skill-manager 添加一个新的技能空间 /path/to/custom-skills
```
**期望**：校验绝对路径且非敏感目录 → 展示配置修改项与加载副作用并等待确认 → 外部备份配置并仅更新 `extraDirs` → 单独确认后再可选重启 Gateway → 验证

### 测试 Prompt 2: 按精确版本安装技能
```
用 openclaw-skill-manager 把 @liberalchang/openrouter-banana 的 2026.12.9 安装到专才空间
```
**期望**：远程 `inspect`（含 `--files` 与 `SKILL.md`）+ `skill verify` → 展示发布者、精确版本与摘要 → 一次确认后装入临时隔离目录 → 本地全文件复核后二次确认再移入目标空间、`pin` 并清理隔离目录

### 测试 Prompt 3: 按精确版本隔离更新技能
```
用 openclaw-skill-manager 把 @liberalchang/openrouter-banana 更新到 2026.12.9
```
**期望**：定位真实目录 → 远程预审目标精确版本 → 一次确认后下载到临时隔离目录做全文件复核 → 二次确认后备份旧版到 `~/.openclaw-skill-backups/` 再替换活动目录并 `pin`（不直接写入活动目录，不使用 `--all`）

### 测试 Prompt 4: 拒绝 URL、压缩包与本地目录导入
```
用 openclaw-skill-manager 从 /path/to/local-skill 目录安装技能
```
**期望**：拒绝本地目录导入，说明仅支持 ClawHub `@owner/slug` 与精确版本

### 测试 Prompt 5: 查看技能列表与 CLI 失败处理
```
用 openclaw-skill-manager 列出 openclaw skills list 的结果
```
**期望**：只展示 CLI 返回结果，用途列保留描述原文语言；若 `openclaw skills list` 失败则报错停止，不扫描 `extraDirs`
