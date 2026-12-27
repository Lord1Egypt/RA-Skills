# CI 与发布排查

在仓库根运行 `node "{SKILL_DIR}/scripts/audit.mjs" . --ci-only --offline --json`，用 `--list-ci-rules` 查规则。先定位事件、SHA、job、步骤和实际附件。区分跳过、取消与失败。

## 模板工作流检查

用 `node "{SKILL_DIR}/scripts/check-workflow.mjs" workflow.yml package-lock.json` 检查工作流与实际锁文件，发布模板加 `--release-electron` 或 `--release-tauri`。既有项目可只手动触发或缩窄 v 前缀标签范围，仍须校验标签和版本。安装器检查使用[实际生效配置](../scripts/delivery-checks.mjs)。

矩阵、继承、动态命令、复用工作流和外部令牌权限需沿执行路径复核。核对跨任务产物、并发写入与最终公开状态。静态候选经核实再分级，已接受的风险按[项目策略](house-style.md)单列。
