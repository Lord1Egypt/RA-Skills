# 智能文档长文版式

> **何时打开**：撰写/生成并保存 `.otl` 成稿（报告、方案、调研、行研、汇报、纪要）。快速草稿可只做 Phase 1。

| 文档 | 用途 |
|------|------|
| **`references/otl/style-playbook.md`** | **Phase 2 唯一细则**：必做清单、设色、分栏、JSON 片段、验收 |
| `references/otl/node.md` | 块字段合法性 |

还没有 `file_id` 时：先**返回主 Skill**，由主 Skill 转交 **kdocs-drive** 完成「创建/写入」（见主 Skill「新建 otl 成稿」）。**Phase 2 在本子 Skill**：按 `references/otl/style-playbook.md` 调用 `otl.block_*`。

**禁止**对 `blockId: "doc"` 做全文 `update_content` 覆盖。