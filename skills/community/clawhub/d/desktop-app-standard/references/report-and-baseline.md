# 报告与审阅基线

## 按任务交付

先说明范围、发现与影响，再列实际改动、实测证据、阻碍和复查条件。只读任务给出文件位置与建议；多应用分开列明。未经运行的产物标为待验。

## 事实与推断

分清声明范围、锁定值、实际安装版本与上游目标。用 CI 日志复核启发式结果，注明推断和未覆盖路径。SDK 从构建目录运行 dotnet --version 核对，项目旁的 global.json 只是线索。区分 SDK、TFM、运行时与支持期；netstandard 和 .NET Framework 不套用 .NET 运行时 EOL。退出 2、限流、离线或截断保留已有证据，不能据此宣称已覆盖。

## 基线策略

报告的 `applications` 列出应用目录及配置来源，`workflowScopes` 给出 workflow、job、步骤、构建目录、应用归属和未核验原因。应用相关发现带可选 `application` 字段；schemaVersion 3 保留单应用的 `tauriConfig`，兼容 schema 2/3 审阅基线。

路径关联采用 block-style workflow 的静态线索。表达式、目录／配置覆盖和 reusable workflow 需要人工核对；此时 `collectionComplete` 为 false。上游版本及 release 采集仍按组件汇总，逐应用配置和配对证据用于判断具体应用。

审核默认输出终端。需要保存 JSON 时追加 `--out "<现有目录>/audit-YYYYMMDD.json"`。脚本要求父目录已存在，并拒绝覆盖同名文件。只读评估需要文件交付时，默认写到项目外。用户指定已有的项目内忽略目录时，沿用该目录。可写任务可建立专用忽略目录，例如 `desktop/release/audit-reports/YYYYMMDD/`。已有未提交报告在用户要求整理时再移动。

基线可选，用于下次减少重复阅读 release；不需要跨次比较时只输出终端结果即可，不必每次产生文件。需要保留时，先审阅 audit JSON，再在同一忽略目录内运行 `node "{SKILL_DIR}/scripts/review-baseline.mjs" "<audit.json>" "<report-dir>/.desktop-app-standard-review-YYYYMMDD.json" --confirm-reviewed`；后续在 `audit.mjs` 通过 `--since-baseline "<review.json>"` 传入该文件。只有在线完整报告可生成基线。确认 collectionComplete 为布尔值 true，逐项核对 framework 与 tag。输出文件不得已存在；复查时项目路径必须一致。遇到格式错误应从原报告重新生成，避免手工改写完成标记。

基线储存已审阅 release ID，不储存“已修复”。`--since-baseline` 只标注 reviewed=true/false；仍计算当前依赖、上游、CI 和兼容性。不要只输出未读 release 而隐藏长期未处理风险。

需要长期追踪的取舍写入已有 policy、issue 或决策记录，保留原因和复查条件，无需另建台账。旧版 `.desktop-version-watch.json` 的“见过的最高版本”不能自动迁移为“已审阅”。

## 定期运行

频率和载体由用户或项目决定；安全公告和 EOL 可触发提前复查。沿用已有依赖管理工具，不因采用本技能另设调度或替换 Dependabot。

如用户要 CI 自动报告：先确认目标仓库、权限与报告载体，用最小只读权限采集并保留失败状态，不自动改锁文件/合并 PR/发布。脚本退出 2 是不完整而非成功，应让维护者看到而非 `|| true` 静默吞掉。

## 多项目回查

仅在任务涉及多个应用时，按各应用的分发渠道、PR/tag 入口、产物和待验证项汇总。先验证共用模板的改法，再回查受影响项目；复用已有报告和证据，不重复抄写执行记录。
