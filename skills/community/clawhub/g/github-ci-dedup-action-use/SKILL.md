---

name: github-ci-dedup-action-use

slug: github-ci-dedup-action-use

displayName: GitHub CI 去重 Action 使用

version: '1.0.3'

summary: 配置、排队和排障 GitHub CI Deduplication Action。

license: MIT

description: "帮助用户在 GitHub Actions 中直接配置 dtapps/ci-dedup-action，按提交、分支、工作流和矩阵 Job 判断历史是否已成功，配合 concurrency 排队消除 push 与 pull_request 双触发的重复构建。适用于去重判定、concurrency 配置、步骤跳过与竞态/权限排障。"

---

# GitHub CI 去重 Action 使用

## 模板标识

本 SKILL 对应的配置模板名为：**GitHub CI 去重 Action 使用（github-ci-dedup-action-use）{{version}}**。项目落地时必须在生成的配置片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成配置片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

帮助终端用户在已有 GitHub 项目中直接使用 Action：

`dtapps/ci-dedup-action@main`

只处理 Action 的配置和使用，不涉及源码开发。生产环境可将 `@main` 替换为已验证的 Tag 或 commit SHA。

## 配置前确认

- 确认目标工作流文件名（`workflow_file`，如 `push.yml`）和要判断的矩阵 Job 名（`job_name`）。
- `os` / `arch` 为可选校验：传入时才要求 `job_name` 含对应字面量；不传则直接用完整 `job_name` 匹配。
- 确认是否同时由 `push` 与 `pull_request` 触发；若是，必须配置 workflow 级 `concurrency` 排队，否则竞态会导致两边都跑。
- 确认 Token 具备 `actions: read` 权限（默认 `${{ github.token }}` 已具备，权限被收紧时需显式声明）。
- 确认哪些步骤是需要跳过的耗时步骤；`checkout`、`setup-*` 等轻量步骤可以不加 `if`。

## 权限

- 在 Workflow 或 Job 中声明 `actions: read`；若后续步骤还要 checkout，同时声明 `contents: read`。

```yaml
permissions:
  contents: read
  actions: read
```

- 默认使用平台注入的 `${{ github.token }}`，不要写进 YAML 或日志。权限被仓库策略限制时，可通过 Secret 传入具备 `actions: read` 的 PAT 并用 `with.token` 覆盖。

## 参数

| 参数            | 默认值                | 说明                                                                           |
|-----------------|-----------------------|--------------------------------------------------------------------------------|
| `token`         | `${{ github.token }}` | 具有 `actions: read` 权限的 GitHub Token                                       |
| `workflow_file` | 必填                  | 工作流文件名，例如 `push.yml`                                                  |
| `job_name`      | 必填                  | 展开后的矩阵 Job 名；事件名会被归一化后比较                                    |
| `os`            | 可选                  | 操作系统；传入时校验 `job_name` 含该字面量，不传则跳过                         |
| `arch`          | 可选                  | CPU 架构；传入时校验 `job_name` 含该字面量，不传则跳过                         |
| `branch`        | 自动推断              | 分支名；默认取 PR 头分支或去掉 `refs/heads/` 前缀的 `github.ref`，通常无需传入 |

Job 名可以是中文。事件名可以是末尾的 `(push)`，也可以是括号内的 `, push`（如 `构建 (Linux, X64, push)`）；Action 会移除事件名后再比对，因此 push 与 pull_request 下的同一矩阵 Job 可互相匹配。

若 Action 用在可复用工作流（`workflow_call`）中，GitHub 会给 Jobs API 的 Job 名加上 `<调用方 job 名> / ` 前缀；`job_name` 仍填被调用工作流内的 Job 名，Action 会按归一化后的 ` / <job_name>` 后缀匹配，调用方工作流无需改动。

## 输出

| 输出             | 说明                                                               |
|------------------|--------------------------------------------------------------------|
| `skip`           | `"true"` 表示同提交同 Job 已成功过、应跳过；`"false"` 表示继续执行 |
| `matched_run_id` | 命中的历史成功 run ID；未命中时为空字符串                          |

## 去重判定

1. 去重键统一为 `pull_request.head.sha || context.sha`。PR 事件的 `github.sha` 是临时合并提交，Runs API 的 `head_sha` 却是 PR 头提交，必须统一才能跨事件匹配。
2. 分支取 `pull_request.head.ref` 或去掉 `refs/heads/` 前缀的 `github.ref`，保证 push 与 PR 对同一分支取值一致。
3. 用 `workflow_id` + `head_sha` + `branch` 查询历史 run，不按事件过滤，push 与 PR 记录互相可见。
4. 排除当前 run，只保留 `completed` 且 `success` 的历史 run。
5. 逐个拉取该 run 的 Job（每个 Job 名取最新一次尝试），移除 Job 名中的事件名后与 `job_name` 比较（精确相等，或可复用工作流下归一化后以 ` / <job_name>` 结尾），且要求该 Job 本身成功。
6. 命中输出 `skip=true` 和 `matched_run_id`；未命中或 API 异常输出 `skip=false`（安全降级，绝不误跳过）。

## 竞态与 concurrency（必做）

同一个 PR 的一次 push 会同时触发 `push` 和 `pull_request` 两个 run。若它们几乎同时启动，双方查历史时对方都还没结束，就会都判定“未成功过”而重复执行。

解法：workflow 级 `concurrency` 排队。

```yaml
concurrency:
  group: ci-${{ github.event.pull_request.head.sha || github.sha }}
  queue: max
  cancel-in-progress: false
```

- `group` 必须用 `github.event.pull_request.head.sha || github.sha`：PR 事件的 `github.sha` 是合并提交，两边取值不同；PR 头提交才是两种事件共享的值。
- `queue: max` 让同组最多 100 个 run 排队（默认 `single` 只留 1 个 pending、新 run 会取消旧的），保证每个触发的 run 都按 FIFO 走完去重。
- `cancel-in-progress` 必须为 `false`，让后者排队等待；若为 `true`，前者被取消，没有成功记录可查，去重失效。`queue: max` 不能与 `cancel-in-progress: true` 同用。
- 前一个 run 跑完后后者才开始，此时 Action 才能查到成功记录并跳过重复步骤。

其它方案：

- 源头避免：push 只保留 `branches: [main]`，其余分支靠 PR 触发；代价是失去 push 的即时反馈。
- Action 内轮询：检测同键的 `in_progress` run 后等待重试；当前未实现，且占 runner、增加 API 调用，不推荐。

## 跳过步骤还是跳过 Job

- **轻量 ci_dedup_check Job（推荐）**：把检查拆成独立轻量 Job，只运行本 Action 并输出 `skip`；构建 Job 用 `needs.<ci_dedup_check>.outputs.skip != 'true'` 在 Job 级整体跳过，不必给每个步骤加 `if`。命中时整个构建 Job 显示 skipped。
- **步骤级**：在 Job 内部每个要跳过的步骤加 `if: steps.dedup.outputs.skip != 'true'`。GitHub Actions 没有「提前结束 Job、跳过剩余步骤」的机制，`steps.*` 是步骤级上下文，不能用在 Job 级 `if`。轻量步骤（`checkout`、`setup-*`）可以不加，只给真正耗时的构建、测试步骤加。
- **矩阵场景**：Job 级 `if` 可用 `needs`，但不能用 `steps` 和 `matrix`，`needs.*.outputs` 也无法区分矩阵项。带矩阵的 Job 无法按矩阵项逐个在 Job 级跳过：改用步骤级 `if`，或把每个平台/架构拆成独立非矩阵 Job，各自配轻量 ci_dedup_check Job。

## 配置示例

各场景的完整示例见 `examples/` 目录，使用时将 Step 合并到项目现有 Job 的 `steps` 中，不要覆盖其他步骤。

- [examples/concurrency_queue.md](examples/concurrency_queue.md)：concurrency 排队 + 跨事件去重（推荐）
- [examples/step_guard.md](examples/step_guard.md)：步骤级跳过与 Job 级跳过
- [examples/matrix.md](examples/matrix.md)：矩阵 Job 去重
- [examples/troubleshooting.md](examples/troubleshooting.md)：排障清单

## 排障

### 两个 check 都跑了

检查是否缺少 `concurrency`、是否设成 `cancel-in-progress: true`，或归一化后的 Job 名是否与 `job_name` 一致。Action 日志会打印仓库、工作流、分支、提交、事件、系统与任务，逐项核对。

### 提示 job_name 必须包含传入的系统和架构

你传了 `os` / `arch`，但 `job_name` 里没有对应字面量。要么把值写进 Job 名（例如 `构建 (ubuntu-latest, X64, push)`），要么不传这两个可选参数。

### API 查询失败

Token 缺少 `actions: read` 权限。Action 会输出 warning 并令 CI 继续，但本次不会去重。

### 历史 run 成功但仍未跳过

该 run 整体结论必须成功；若其中其它 Job 失败，目标 Job 即使成功也不会命中。另外只取每个 Job 名的最新一次尝试，最新失败而早期成功时不会命中。

## 安全降级

API 查询失败、权限不足或网络异常时，Action 输出 warning 并设 `skip=false`，CI 照常继续，不会因去重检查失败而阻断构建，也不会误跳过。
