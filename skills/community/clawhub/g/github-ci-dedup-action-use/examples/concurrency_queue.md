# concurrency 排队 + 跨事件去重（推荐）

同一个 PR 的一次 push 会同时触发 `push` 和 `pull_request` 两个 workflow run。两者几乎同时启动时，谁都查不到对方的完成记录，会重复构建。用 workflow 级 `concurrency` 让后者排队，前一个跑完后后者才开始，此时去重检查才能命中。

## 完整示例（轻量 ci_dedup_check Job + 构建 Job 整体跳过）

```yaml
name: 推送请求

on:
  push:
    branches: ['**']
  pull_request:

concurrency:
  # 用 PR 头提交作为 group key：push 与 pull_request 对它取值一致。
  # 不能用 github.sha，PR 事件下它是临时合并提交，两边取值不同。
  group: ci-${{ github.event.pull_request.head.sha || github.sha }}
  # 必须为 false：让后者排队，而不是取消前者。
  queue: max
  cancel-in-progress: false

permissions:
  contents: read
  actions: read

jobs:
  # 轻量检查 Job：只调用本 Action，不做 checkout、不编译。
  ci_dedup_check:
    name: 检查去重
    runs-on: ubuntu-latest
    outputs:
      skip: ${{ steps.dedup.outputs.skip }}
      matched_run_id: ${{ steps.dedup.outputs.matched_run_id }}
    steps:
      - name: 检查 CI 去重
        id: dedup
        uses: dtapps/ci-dedup-action@main
        with:
          workflow_file: push.yml
          # 与下方 build Job 的名称一致（事件名会被自动归一化）
          job_name: 构建 (Linux, X64, ${{ github.event_name }})

  # 构建 Job：命中历史成功记录时整体跳过，无需给每个步骤加 if。
  build:
    name: 构建 (Linux, X64, ${{ github.event_name }})
    needs: ci_dedup_check
    if: needs.ci_dedup_check.outputs.skip != 'true'
    runs-on: ubuntu-latest
    steps:
      - name: 检出代码
        uses: actions/checkout@v7

      - name: 构建
        run: echo "build"
```

## 执行流程

1. push 触发 run A，`build` Job 开始执行并成功。
2. 同一 push 触发的 PR run B 进入排队，等 A 结束后才开始。
3. B 的轻量 `ci_dedup_check` Job 查询同提交、同分支、同 workflow 的历史 run，找到 A 中已成功的 `构建 (Linux, X64, push)` Job（归一化掉事件名后匹配）。
4. `skip=true`，`build` Job 被整体跳过，显示为 skipped；`ci_dedup_check` Job 本身很快完成。

## 关键点

- `group` 必须是 `github.event.pull_request.head.sha || github.sha`，否则两种事件进不了同一组。
- `queue: max` 让同组最多 100 个 run 排队、按 FIFO 依次执行；默认 `queue: single` 只保留 1 个 pending，新 run 会取消旧的。
- `cancel-in-progress` 必须为 `false`；若设为 `true`，前者被取消，没有成功记录可查，且 `queue: max` 不能与 `cancel-in-progress: true` 同用。
- `job_name` 要与被检查的 `build` Job 名称一致；事件名（末尾 `(push)` 或括号内 `, push`）由 Action 自动归一化。`os` / `arch` 本例省略，直接按 `job_name` 匹配。
- `ci_dedup_check` Job 用 `outputs` 把 `skip` / `matched_run_id` 传给 `build` Job；Job 级 `if` 用 `needs.*.outputs`，不要用 `steps.*`（Job 级不支持）。
- Job 级 `if` 不支持 `matrix`，矩阵 Job 无法按项整体跳过；那种场景见 `matrix.md`。
