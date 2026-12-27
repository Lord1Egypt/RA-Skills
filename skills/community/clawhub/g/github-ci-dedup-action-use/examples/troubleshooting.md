# 排障清单

## 两个 check 都跑了

按顺序检查：

1. Workflow 是否配置了 `concurrency`；没有则两个 run 可能同时查历史，都判定未成功。
2. `concurrency.group` 是否为 `ci-${{ github.event.pull_request.head.sha || github.sha }}`；用 `github.sha` 会让 push 与 PR 进不同组。
3. `cancel-in-progress` 是否为 `false`；设为 `true` 会取消前一个 run，失去成功记录。
4. 归一化后的 Job 名是否与 `job_name` 一致。Action 日志会打印仓库、工作流、分支、提交、事件、系统与任务，逐项核对。

## 提示「job_name 必须包含传入的系统和架构」

只有传了 `os` / `arch` 才会触发该校验。要么把值写进 `job_name`（例如 `构建 (Linux, X64, push)`），要么直接省略这两个可选参数，Action 会按完整 `job_name` 匹配。

## API 查询失败

Token 缺少 `actions: read` 权限，或网络异常。Action 会输出 warning 并令 `skip=false`，CI 继续但本次不去重。检查：

- Workflow / Job 的 `permissions` 是否包含 `actions: read`。
- 仓库策略是否限制了默认 `${{ github.token }}`；受限时传入具备读权限的 PAT。

## 历史 run 成功但仍未跳过

- 该 run **整体结论**必须成功；若同批其它 Job 失败，目标 Job 即使成功也不会命中（刻意保守）。
- 只取每个 Job 名的最新一次尝试；最新一次失败而更早一次成功时不会命中。
- `workflow_file`、`branch`、`head_sha` 三项必须与历史 run 一致；PR 场景的 `head_sha` 统一为 PR 头提交，不是临时合并提交。
- 可复用工作流（`workflow_call`）中 Jobs API 的 Job 名带 `<调用方 job 名> / ` 前缀；`job_name` 填被调用 Job 名即可，Action 已兼容该前缀，不要手动拼调用方前缀。

## tag push 场景未命中

tag push 时 `github.ref` 形如 `refs/tags/xxx`，去掉 `refs/heads/` 前缀后仍是完整字符串，与 `run.head_branch` 对不上。显式传入 `branch` 指定正确分支名。

## 想整体跳过构建 Job

推荐用轻量 ci_dedup_check Job：让它输出 `skip`，构建 Job 用 `needs.<ci_dedup_check>.outputs.skip != 'true'` 整体跳过，不必给每个步骤加 `if`。Job 级 `if` 只支持 `github`、`needs`、`vars`、`inputs`，不含 `steps` 和 `matrix`。

- 非矩阵 Job：轻量 ci_dedup_check Job + `needs` 判断，整体跳过。
- 矩阵 Job：Job 级 `if` 拿不到 `matrix`，`needs.*.outputs` 也无法区分矩阵项；改用步骤级 `if: steps.dedup.outputs.skip != 'true'`，只给耗时步骤加，或把每个平台/架构拆成独立 Job。
