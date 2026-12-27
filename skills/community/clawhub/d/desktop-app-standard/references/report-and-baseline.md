# 报告与审阅基线

按应用列出影响、证据、已做改动和复查条件。区分声明、锁定、安装及上游目标。工作流归属不明或只读时说明待验项，SDK 以构建目录实际选择为准。

需要跨次比较时，用 audit 的 `--out` 保存到已有目录的新文件。人工审阅完整在线报告后，运行 `node "{SKILL_DIR}/scripts/review-baseline.mjs" audit.json review.json --confirm-reviewed`。下次用 `--since-baseline` 标记已读版本。已读仅表示审阅过，仍要检查风险。保留旧基线和未覆盖发现。

仅采集完整时 `--strict` 对未接受且已确认的 P0/P1 返回 3。退出 0 仍需复核启发式结果。
