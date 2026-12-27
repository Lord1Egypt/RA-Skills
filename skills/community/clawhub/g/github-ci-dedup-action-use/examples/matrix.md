# 矩阵 Job 去重

矩阵 Job 的每个实例有独立的展开名（含 `os`、`arch` 和事件名），Action 按每个实例单独判断，互不影响。

## 矩阵展开与去重

```yaml
name: 推送请求

on:
  push:
    branches: ['**']
  pull_request:

concurrency:
  group: ci-${{ github.event.pull_request.head.sha || github.sha }}
  queue: max
  cancel-in-progress: false

permissions:
  contents: read
  actions: read

jobs:
  build:
    name: 构建 (${{ matrix.os }}, ${{ matrix.arch }}, ${{ github.event_name }})
    runs-on: ${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        include:
          - os: ubuntu-latest
            arch: X64
          - os: ubuntu-latest
            arch: ARM64
          - os: macos-latest
            arch: ARM64
          - os: windows-latest
            arch: X64
    steps:
      - name: 检查 CI 去重
        id: dedup
        uses: dtapps/ci-dedup-action@main
        with:
          workflow_file: push.yml
          # job_name 必须与该 Job 的展开名一致
          job_name: 构建 (${{ matrix.os }}, ${{ matrix.arch }}, ${{ github.event_name }})

      - name: 检出代码
        uses: actions/checkout@v7

      - name: 构建
        if: steps.dedup.outputs.skip != 'true'
        run: echo "build ${{ matrix.os }} ${{ matrix.arch }}"
```

## Job 名要求

- `job_name` 必须与 Job 的 `name:` 完全一致（展开后）；矩阵项靠展开名里的不同值区分，无需再传 `os` / `arch`。
- 事件名可以是末尾的 `(push)`，也可以是括号内的 `, push`（如上例的 `, ${{ github.event_name }}`）。Action 会移除事件名后比较，因此 push 下的 `构建 (ubuntu-latest, X64, push)` 与 PR 下的 `构建 (ubuntu-latest, X64, pull_request)` 视为同一 Job。
- Job 名可以是中文，只要每个矩阵项展开后唯一即可。

## 为什么不能按矩阵项在 Job 级跳过

Job 级 `if` 的可用上下文不含 `matrix`，无法针对某个矩阵实例写条件；而 `needs.<ci_dedup_check>.outputs` 对矩阵 Job 也只保留最后一次实例的输出，无法区分各矩阵项。因此矩阵场景应使用步骤级 `if`（如上的「构建」步骤）。

## 排障

- 提示「job_name 必须包含传入的系统和架构」：只有传了 `os` / `arch` 才会校验；矩阵场景直接省略这两个参数即可。
- 同提交的不同矩阵项互相干扰：检查每个矩阵项的 `job_name` 展开后是否唯一，Action 靠完整 Job 名区分矩阵项。
- 某些矩阵项没跳过：该 Job 的历史 run 必须整体成功，且目标 Job 最近一次尝试成功；若同批其它 Job 失败，即使目标 Job 成功也不会命中。
