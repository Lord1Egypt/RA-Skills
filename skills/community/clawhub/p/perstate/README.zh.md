# Perstate — Permanent State for Your Agents and Yourself

> perstate = **per**sonality + **state**
>
> 基于 git 原生知识图谱的个人与智能体持久 state。

---

## 前置条件

- **git** — 所有操作基于 git
- **SSH key**（推荐）— state 包含隐私知识，推荐走 SSH 协议接入仓库
- **标准 shell 环境** — 核心命令使用 Bash 和标准命令行工具；`perstate-view.sh` 具体使用 `awk`、`find`、`sort`、`xargs`、`base64`
- **`/perstate view` 额外要求** — 支持 WebGL 且可联网访问 `https://esm.sh` 的浏览器；生成的 HTML 直接通过 `file://` 打开，并在浏览器运行时导入固定版本 ESM 依赖

---

## 安装

通过 skills CLI 安装：

```bash
npx skills add graphwisdom/perstate
```

或通过 ClawHub 安装：

```bash
npm i -g clawhub
clawhub install @fanzhidongyzby/perstate
```

或手动克隆：

```bash
git clone git@github.com:graphwisdom/perstate.git ~/.agents/skills/perstate
```

ClawHub 安装后可能不保留脚本执行权限。`/perstate` 命令不变，无需 `chmod`。手动运行时，请从安装目录用 Bash 调用，例如 `bash scripts/perstate-info.sh --status`。在其他目录中，请将 `$SKILL_DIR` 设为包含 `SKILL.md` 的绝对路径。

---

## 快速开始

```bash
# 1. 初始化（首次需指定仓库地址，默认分支 main）
/perstate init git@github.com:<user>/<repo>.git + main

# 2. 绑定个人/Agent记忆到分支 main
/perstate switch main

# 3. 查看状态（默认操作，无副作用）
/perstate

# 4. 写入知识（扫描对话上下文自动提取洞察）
/perstate save [text]

# 5. 召回记忆
/perstate search <keyword>

# 6. 可视化
/perstate view

# 7. Fork 分支（从当前记忆复制出新 Agent 记忆）
/perstate fork agent-a

# 8. 清理过期数据（预览后确认执行）
/perstate prune 30d
```

---

## 设计哲学

1. **State 身份 = repo + branch** — 一个仓库用分支隔离多个 Agent 的 state，`main` 是个人默认分支。不需要为每个 Agent 创建独立仓库，分支即身份，天然隔离，可 merge / cherry-pick 交流知识。
2. **文件系统即图** — 实体是目录，关系是文件。`ls` 就是图查询，`grep` 就是全文搜索，`find` 就是反向遍历。无需图数据库，也没有权威的持久 JSON 图或索引；临时索引与 view payload 都是可重建的缓存/输出。一事一文件，单一事实来源。
3. **知识加工而非简单存储** — 写入不是 append，而是去重、消歧、合并。每次写入先查询已有图谱，决定新建还是合并，避免知识碎片化。这是 perstate 与日记式记忆的根本区别。
4. **git 即时序引擎** — `valid_until` 做软删除，`git log --follow` 做完整溯源，`git diff` 做变更审阅。时间维度交给 git，不另建版本管理。
5. **核心命令无本地应用运行时依赖** — 核心路径使用 shell + git，不需要 Node/Python 包、守护进程或图数据库。`/perstate view` 同样只用本地标准工具生成 HTML，但打开时需要支持 WebGL 的浏览器，并联网访问 esm.sh 上的固定版本 ESM 模块。数据仍全部采用 markdown + YAML frontmatter，人类可读、git 友好。
6. **开放 schema** — YAML frontmatter 增量演进，新字段不破坏旧数据。Ontology 是文档不是约束，未知字段保留不拒绝。
7. **按需加载** — 图 → 实体 → 关系类型 → 关系。只读需要的部分，不需要加载全图。

---

## 分支隔离

一个仓库用分支承载多个 Agent 的持久态，`main` 是个人默认分支：

```
<repo>.git
├── branch: main         ← 个人 personality 与知识
├── branch: agent-a      ← agent-a 智能体的 state
├── branch: agent-b      ← agent-b 智能体的 state
└── branch: agent-c      ← agent-c 智能体的 state
```

分支间互不干扰，可通过 fork / merge / cherry-pick 交流知识。

### 并发与 worktree

每个分支拥有独立的 worktree，由 `perstate-prepare.sh` 和 `perstate-init.sh` 自动管理：

- **不同分支**：真并行，各 worktree 独立，零冲突。
- **同一分支**：git 拒绝在同一分支创建第二个 worktree（`already checked out`），强制串行化。Agent B 等待 Agent A 释放后再操作。
- **崩溃恢复**：`git worktree prune` 清理残留 worktree，脚本每次运行时自动检测。

Worktree 目录约定：

```
~/.perstate/
  <repo-name>.git/                  ← bare repo（git 对象存储，多 repo 共存）
  worktrees/
    <repo-name>/
      <branch>/                      ← worktree（长期持有，prune 清过期）
```

- **远程仓库**：`git clone --bare` 到 `~/.perstate/<repo-name>.git/`，worktree 在 `~/.perstate/worktrees/<repo-name>/<branch>/`。写入后自动 `git push`，读取前自动 `git pull`。推荐 SSH。
- **本地仓库**：同样 `git clone --bare` 从本地路径，origin 指向本地目录。push/pull 走本地文件系统，瞬时完成。如果不是 git 仓库，自动 `git init`。

---

## 配置

配置在本地机器上（`~/.perstate/config.yml`），不在知识仓库内。

```yaml
default_repo: git@github.com:<user>/<repo>.git
default_branch: main
sessions:
  abc123:
    branch: agent-a
```

| 字段 | 用途 |
|------|------|
| `default_repo` | 全局默认仓库，安装时配置 |
| `default_branch` | 全局默认分支，默认 `main`，可通过 init `--branch` 修改 |
| `sessions` | 会话级 branch 绑定，自动管理 |

- Worktree 路径不存储——按约定发现：`~/.perstate/worktrees/<repo-name>/<branch>/`
- bare repo 路径：`~/.perstate/<repo-name>.git/`（多 repo 共存，切换不清理）
- 没有 `agent-id` 字段——身份就是 `branch`（repo 固定为 default_repo）

### Agent 状态绑定

通过系统提示词可以让 Agent 跳过确认，自动完成首次配置：

```
perstate repo: <repo-url>       # 仅 config 不存在时生效，跳过 init 确认
perstate branch: <branch-name>  # 仅 session 未绑定时生效，跳过会话绑定确认
```

> **本地配置优先**：config 已存在则忽略 `perstate repo:`，session 已绑定则忽略 `perstate branch:`。系统提示词只在首次配置时起作用，不覆盖已有配置。

### 配置读取

```bash
DEFAULT_REPO=$(grep "^default_repo:" ~/.perstate/config.yml | sed 's/^[^:]*: *//')
DEFAULT_BRANCH=$(grep "^default_branch:" ~/.perstate/config.yml | sed 's/^[^:]*: *//')
SESSION_BRANCH=$(grep -A1 "^  <session-id>:" ~/.perstate/config.yml | grep "branch:" | sed 's/^[^:]*: *//')
```

---

## 脚本说明

所有脚本位于 skill 安装目录的 `scripts/` 下。

| 脚本 | 用途 | 关键参数 |
|------|------|----------|
| `perstate-init.sh` | 初始化或更新配置：环境检查 → 配置写入 → 仓库 clone → worktree 创建 → 初始结构创建 → 提交推送 | `[--repo <url>]` `[--branch <branch>]` `[--yes]`（首次需 --repo） |
| `perstate-prepare.sh` | 写入前准备：会话绑定查找 → worktree 创建/复用 → 拉取最新 → 写入 session 绑定。同步缓存窗口内跳过冗余 fetch/pull。 | `--session-id <id>` `[--repo <url>]` `[--branch <branch>]` `[--read]` `[--no-sync]` `[--force-sync]` `[--sync-window <秒>]` |
| `perstate-commit.sh` | 写入后提交：git add + commit + push（非 fast-forward 时 rebase 重试，成功后标记同步缓存） | `--message "<summary>"` `--session-id <id>` |
| `perstate-info.sh` | 状态检查（`--status`）或记忆统计（默认）：配置、会话、实体数、关系数、最近提交 | `--status` `[--session-id <id>]` |
| `perstate-view.sh` | 生成只读、仅 Sigma 的 WebGL HTML 图谱。本地 shell 阶段批量提取数据；`file://` 页面从 esm.sh 加载固定版本的 Sigma/Graphology/ForceAtlas2 模块。默认渲染上限为 50,000 节点 / 250,000 条边。 | `--session-id <id>` `[--output <path>]` `[--no-open]` `[--no-clusters]` |
| `perstate-search.sh` | 快速关键词/反向/多跳检索：`--read` 模式跳过网络同步，批量 grep 扫描、反向查找、N 跳遍历。 | `--session-id <id>` `<关键词>` `[--limit N]` `[--reverse X]` `[--hop N]` `[--valid-only]` |
| `perstate-fork.sh` | 基于当前分支 fork 新分支并重新绑定 | `--name <new-branch>` `--session-id <id>` |
| `perstate-switch.sh` | 切换当前会话绑定的分支（原地改 config，调 prepare 同步 worktree） | `--name <branch>` `--session-id <id>` |
| `perstate-prune.sh` | 清理过期会话绑定、worktree、无效分支和孤儿内容索引（先预览再确认执行） | `[<days>d]` `[--session-id <id>]` `[--execute]` |

### Sigma View 生产契约

```bash
bash scripts/perstate-view.sh --session-id <id> [--output <path>] [--no-open] [--no-clusters]
```

- **仅 Sigma**：浏览器端没有 vis-network 回退。生成的 `file://` 页面以 `target=es2020` 从 `https://esm.sh` 导入 `sigma@3.0.3`、`sigma@3.0.3/rendering`、`graphology@0.25.4`，仅在布局需要时加载 `graphology-layout-forceatlas2@0.10.1`。因此模块缓存未命中时，需要浏览器能联网访问 esm.sh 且支持 WebGL。
- **有界渲染、全量计数**：默认最多渲染 50,000 个节点和 250,000 条边，可分别用正整数（不超过 2,147,483,647）环境变量 `PERSTATE_VIEW_MAX_NODES`、`PERSTATE_VIEW_MAX_EDGES` 覆盖。文件按确定性的 `LC_ALL=C` 路径顺序扫描；即使完整正文不在渲染子集内，所有节点 frontmatter 和所有关系文件仍会被检查。
- **partial 与 skipped 语义**：`skipped = scanned - rendered`。仅当两个端点都在已渲染节点子集内且尚未达到边上限时，关系才会渲染。端点缺失的关系计入 `dangling`；端点有效但因节点上限未渲染的关系，以及超过边上限的关系，计入 `limited`。`partial=true` 表示超过节点上限或至少存在一条 `limited` 边；仅有 dangling 边时会跳过并报告，但不会把有界有效图标为 partial。
- **确定性大图布局**：2–10,000 个节点且至少有一条边时，从稳定初始坐标执行分档、固定迭代次数的 ForceAtlas2；单节点或无边图保留稳定初始坐标。超过 10,000 个节点时改用确定性 sunflower 布局，不再运行 ForceAtlas2。所有路径最后都会执行确定性的空间哈希碰撞分离，按首帧屏幕坐标和节点半径统计重叠对数（`stats.overlapPairs`），不随缩放更新。
- **默认深色星团**：`/perstate view` 无需额外参数，等同于 `--clusters`。颜色表示根据连边推断的社群，点击图例中的模块可放大。手动安装时请保留 `scripts/perstate-view-clusters.js`。在已渲染子图上使用 Louvain 分组，方向不计，平行边累计权重，自环不参与分组；原始有向关系全部保留。按规模为前八个模块着色，其余和未分组节点用灰色表示。仅支持不超过 10,000 个节点且能分出 2–128 个非单节点社群的图，否则使用标准布局并保持深色。
- **外观与缩放**：右上角的主题按钮只切换明暗，不改变布局。传 `--no-clusters` 可跳过社群划分并以浅色打开标准布局。在标准布局中，超过 180 个节点时总览使用单色，放大到超过 2 倍后显示实体类型配色和图例。
- **文字避让**：总览优先标注连接多且周围有留白的节点。放大后会显示更多局部名称；悬停时优先显示目标，选中后只强调相关节点。普通、悬停和选中标签在同一画布上测量和避让，长名称可在详情中完整查看。`stats.visibleLabels` 是当前标签数，不是节点数。浏览器测试独立检查实际绘制的文字边界。
- **安全预览**：节点和关系预览把 frontmatter 与小型 Markdown 子集解析为 DOM 节点，并通过 `textContent` 写入；仓库文本不会作为原始 HTML 注入。点击关系可在平行边之间切换；自环从节点预览打开。支持标题、列表、段落和 fenced code，不支持的标记按文本显示。
- **可观察的加载与失败状态**：页面在数据解码、依赖加载、图布局和 Sigma 启动阶段显示进度。数据、依赖、布局、WebGL、超时和首帧错误会保留为按阶段标识的可见错误，不会切换渲染器。`window.__PERSTATE_VIEW__.ready` 与只读运行时统计供浏览器测试和诊断使用。
- **打开行为**：脚本默认在 macOS 调用 `open`，或在可用时调用 `xdg-open`。`--no-open` 只生成文件而不启动浏览器，测试、CI 和 shell 侧基准应使用此模式。相对输出路径以调用目录为准。未指定 `--output` 时，脚本使用权限受限的随机临时 `.html` 路径。

---

## 性能

核心命令围绕批量 shell 扫描与临时索引优化；浏览器 view 则有独立的生成、布局和渲染流水线：

- **同步缓存**（`~/.perstate/.sync/`）：时间窗口内（写 60s / 读 300s）跳过冗余 `git fetch` + `git pull`。一次 save 紧接 search 可零网络往返。
- **冗余 fetch 消除**：`git pull` 内置 fetch；其前单独的 `git fetch` 已移除。
- **条件 worktree prune**：仅在 worktree 缺失/无效时运行，非每次调用。
- **批量提取**：`perstate-view.sh` 将有序文件清单交给 `scripts/perstate-view.awk`，单次建立节点索引，逐条判断关系并跳过未渲染的正文。手动安装时请将 `perstate-view-labels.js` 与这两个文件放在同一目录；脚本会把标签绘制代码内嵌到 HTML 中。
- **快速 search 脚本**（`perstate-search.sh`）：`grep -RErIn` 批量扫描、`--read` 模式、反向查找和 N 跳遍历。
- **内容索引**（`perstate-index.sh`）：文件内容的临时缓存，在 git HEAD 变化时自动重建。
- **O(n) 统计**：`info.sh` 单遍计算有效/已取代关系数量，而非嵌套逐文件检索。
- **有界 view 工作量**：默认 5 万节点 / 25 万边是可用性边界，不是跨机器延迟 SLA。ForceAtlas2 按规模限制迭代，超过 1 万节点改用 sunflower，碰撞分离采用空间桶而非全对比较。

view 性能应分成两种不同口径：

1. `tests/benchmark-perf.sh` 的 `view_sec` 只统计本地图扫描与 HTML 生成，不启动浏览器；不包含 esm.sh 下载、JavaScript 解析、布局、WebGL 上传或首帧渲染。
2. `tests/view-render-bench.mjs` 在 Playwright Chromium 中测量从 `file://` 加载到 `window.__PERSTATE_VIEW__.ready` 的端到端耗时，并报告总耗时/布局耗时的 p50、p95 与重叠计数。浏览器、GPU、网络和 ESM 缓存状态都会影响结果，因此这是独立的环境相关测量，不是 CI 延迟 SLA。

---

## 测试与基准

```bash
# shell 正确性：search/reverse/multi-hop/info 与 inert Base64 payload fixtures
bash tests/test-correctness.sh
bash tests/test-clawhub-install.sh

# 浏览器成功路径、安全预览/交互，以及确定性的 2,208 节点 gate
npm ci
npm run install:view-browser
npm run test:view-smoke
npm run test:view-gate

# shell 侧合成基准；默认规模为 100、1000、5000 实体
bash tests/benchmark-perf.sh 100 1000

# 生成自定义输入，再单独测量浏览器运行时
bash tests/gen-synthetic-graph.sh /tmp/my-graph 5000
bash scripts/perstate-view.sh --worktree /tmp/my-graph --session-id bench \
  --output /tmp/perstate-view.html --no-open
npm run bench:view -- /tmp/perstate-view.html --runs 3
```

正确性套件的断言数量不属于公开契约。shell fixtures 覆盖 payload 完整性、UTF-8、注入文本、`__proto__`、平行边、self-loop 与 dangling 边计数；Playwright 覆盖固定依赖的 Sigma-only `file://` 运行时、安全预览、交互、ready/stats 与碰撞结果。Node、Playwright 及其 Chromium 下载只属于开发/CI 依赖，不是 `/perstate view` 的本地运行时依赖。

GitHub Actions 并非“每次 push”都运行：`.github/workflows/ci.yml` 仅对推送到 `master` 或 `main`，以及目标为 `master` 或 `main` 的 pull request 触发；只修改 `README*.md` 和/或 `LICENSE` 时会忽略。CI 检查 shell 与测试模块语法、运行正确性套件、通过 `file://` 在 Playwright Chromium 中验证默认星团、小图交互、错误提示和 2,208 节点标准布局，并对 100/1,000 实体合成图执行基准。目前强制 search `< 10s`、本地 save `< 60s`，并要求耗时为正、标记召回与渲染节点数完整；会报告 shell 侧 view 用时，但不强制浏览器渲染延迟 SLA。

---

## 可扩展性

当前设计本身就有天然的扩展点，无需架构变更：

- **Schema 开放**：新增实体类型、关系类型、frontmatter 字段——直接写入 `ontology.md` 即可，无需迁移已有数据
- **命令可扩展**：`/perstate` 前缀体系，`scripts/` 目录可增加新脚本（如 `/perstate search`、`/perstate export`）
- **存储标准**：git 仓库 + markdown，任何能读 git 的工具都能消费知识图谱——图可视化、全文搜索、静态站点生成
- **多 Agent 协作**：branch 隔离 + fork 复制 + merge/cherry-pick 共享，Agent 间知识交流无需额外机制

---

## 附录：Shell 命令速查

| 操作 | 命令 |
|------|------|
| 列出所有实体 | `ls entities/` |
| 实体详情 | `cat entities/<id>/entity.md` |
| 列出出关系类型 | `ls entities/<id>/` |
| 列出某类型的关系 | `ls entities/<id>/depends-on/` |
| 读取一条关系 | `cat entities/<id>/depends-on/<to>.md` |
| 关键词搜索 | `grep -rl "keyword" entities/` |
| 反向查找（→X） | `find entities/ -name "X.md"` |
| 最近变更 | `ls -lt entities/<id>/` |
| Git 历史 | `git log --follow entities/<id>/entity.md` |
| 只看有效关系 | `grep -rl "valid_until: null" entities/<id>/` |
| 新建实体 | `mkdir -p entities/<id>` + 写 entity.md |
| 新建关系 | `mkdir -p entities/<from>/<type>` + 写 `<to>.md` |
| 删除关系（硬） | `rm entities/<from>/<type>/<to>.md` |
| 删除实体 | `rm -rf entities/<id>/` + `find entities/ -name "<id>.md" -delete` |
| 创建 worktree | `git worktree add <repo-dir>/<branch> <branch>` |
| 移除 worktree | `git worktree remove <repo-dir>/<branch>` |
| 清理过期 worktree | `git worktree prune` |
| 提交并推送 | `bash "$SKILL_DIR/scripts/perstate-commit.sh" --message "..." --session-id <id>` |

---

## 许可证

[Apache License 2.0](LICENSE)
