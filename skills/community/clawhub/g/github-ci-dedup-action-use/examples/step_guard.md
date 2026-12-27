# 轻量 Job 整体跳过与步骤级跳过

## 轻量 ci_dedup_check Job 整体跳过（推荐）

把检查拆成独立轻量 Job 并输出 `skip`，构建 Job 用 `needs` 在 Job 级判断。命中时整个构建 Job 显示 skipped，里面所有步骤都不执行，不必逐个加 `if`：

```yaml
jobs:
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
          job_name: 构建 (Linux, X64, ${{ github.event_name }})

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

要点：

- `ci_dedup_check` Job 只调用 Action，不做 checkout、不编译，很快完成。
- `job_name` 要与 `build` Job 的名称一致；事件名由 Action 自动归一化。`os` / `arch` 本例省略，直接按 `job_name` 匹配。
- Job 级 `if` 可用上下文只有 `github`、`needs`、`vars`、`inputs`，**不含 `steps` 和 `matrix`**。

## 步骤级跳过

GitHub Actions 没有「提前结束 Job、跳过剩余步骤」的机制，`steps.dedup.outputs` 是步骤级上下文，只能用在步骤的 `if` 上。因此每个需要跳过的步骤都要加 `if`：

```yaml
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: 检查 CI 去重
        id: dedup
        uses: dtapps/ci-dedup-action@main
        with:
          workflow_file: push.yml
          job_name: 构建 (Linux, X64, push)

      # 轻量步骤可以不加 if，命中 skip 时快速跑完，不影响结果
      - name: 检出代码
        uses: actions/checkout@v7

      - name: 安装依赖
        run: npm ci

      # 耗时步骤加 if 跳过
      - name: 构建
        if: steps.dedup.outputs.skip != 'true'
        run: npm run build

      - name: 测试
        if: steps.dedup.outputs.skip != 'true'
        run: npm test
```

要点：

- 只给真正耗时的构建、测试步骤加 `if`，`checkout`、`setup-*` 等轻量步骤可以不加。
- `skip` 是字符串，`"true"` 表示应跳过，比较时写成 `steps.dedup.outputs.skip != 'true'`。

## 何时用哪种

| 场景                            | 推荐                                           |
|---------------------------------|------------------------------------------------|
| 单个非矩阵 Job，想整体跳过      | 轻量 ci_dedup_check Job + `needs` 判断（推荐） |
| 矩阵 Job，需按平台/架构逐项跳过 | 步骤级 `if`（Job 级 `if` 不支持 `matrix`）     |
| 步骤很多且只想跳过少数耗时步骤  | 步骤级 `if`，只加在耗时步骤上                  |
