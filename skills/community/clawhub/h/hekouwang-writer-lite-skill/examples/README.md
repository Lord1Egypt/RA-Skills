# 案例索引

本目录是**可跟跑或纯流程示意**的案例。本包脚本：`sawdust_scan` / `sentence_load` / `rhythm_scan` / `doc_lint`。

- **真实实测（含当次四检查器摘要）**：`meeting-notes-clear.md`、`device-borrow-faq.md`、`family-pension-case.md`、`terminal-readme-deai-case.md`、`skill-research-case.md`。后三篇若出现对账类脚本结果，标为**历史摘录**；本包复现只用四检查器 + 手工改动清单。
- **流程演示**：说明如何调用规则；占位数据须替换。

| 案例 | 交付能力 | 模式 | 主要检查/交付证据 |
|---|---|---|---|
| [周会纪要写清楚](meeting-notes-clear.md) | 混乱要点→可执行纪要 | 文档写作 | 四检查器当次摘要（全 0） |
| [设备借用 FAQ](device-borrow-faq.md) | 素材→短 FAQ | 文档写作 | 四检查器当次摘要（全 0） |
| [家庭办事文档](family-pension-case.md) | 从真实材料写办事文档 | 文档写作 | 出处、不确定性措辞、手工改动清单；四检查器 |
| [产品 README 去 AI 味](terminal-readme-deai-case.md) | 先诊断再保真改写 | 文章修订 | 盲读；四检查器 + 手工改动清单 |
| [同类 SKILL 调研报告](skill-research-case.md) | 从多来源材料写调研报告 | 文档写作 | 证据分级、样本表、局限单列 |
| [新写操作说明](write-sop.md) | 从素材写新文档 | 文档写作 | WRITE 五步、待核实项（未跑脚本） |
| [修订项目汇报](revise-project-report.md) | 改进既有文档并保护用户文字 | 文档修订 | 手工改动清单、范围保护 |
| [只检查，不改写](doc-checkup-only.md) | 体检并定位问题 | 文档检查 | 原句/问题/建议；四检查器口径 |
| [从研究材料写文章](article-from-research.md) | 将已确认材料组织成正文（示意） | 文章写作 | 流程示意；先核实研究材料 |
| [文章去 AI 味](deai-rewrite.md) | 先诊断再保真改写（占位） | 文章修订 | 流程示意；真实测见 terminal-readme-deai-case |

流程演示里的「预期检查」只说明应当如何验证。真实使用时需对实际输入运行对应脚本，并报告实际结果。
