# ct-datacheck 原子任务单元（references/units.md）

> 依据 ct-base/BASE.md §6 单元 schema。每单元 5 字段：输入 / 输出 / 依赖 / AI 自治度 / 组合接口。
> AI 自治度：⬛ 全自动 ｜ 🟨 半自动(需确认) ｜ ⬜ 辅助。

| 单元 | 输入 | 输出 | 依赖 | AI 自治度 | 组合接口 |
|---|---|---|---|---|---|
| **U1 导入数据集** | SDTM/ADaM/sas7bdat/xpt/csv（本地，可混合） | 规整后的内存数据集 + 元数据（Label/Format/缺失统计） | CSV 零依赖；二进制需 pyreadstat（base 已装，缺失时报错不静默） | 🟨 | → U2/U3/U4 |
| **U2 编辑检查 Edit Checks** | 跨域逻辑规则（DM-AE-EX 一致性、日期顺序、受控术语值域） | 违反记录清单 | U1 | 🟨 | → U5 |
| **U3 CDISC 合规校验** | CORE 规则 / 主流校验工具 社区规则子集 | 合规违例（按 severity） | U1 | ⬛ | → U5 |
| **U4 合理性核查** | 缺失/异常值/离群检测策略 | 可疑数据标记 | U1 | 🟨 | → U5 |
| **U5 生成 QC 报告** | 上述 issue 汇总 | issue 清单（按 domain/severity）+ QC 报告（脱敏） | U2/U3/U4 | 🟨 | → ct-analysis/ct-tlf |
| **U6 (可选) 双编程 reconciliation** | 两份独立产出 | 差异对比表 | U5 | 🟨 | — |
| **U7 (可选) 监查支持 `--monitor-mode`** | 同上数据集（只读）+ 可选 SAE 报告日志 | SDV 核查队列 + SDR 九环节 + SAE 24h 时效 + LPLV（MN.001–MN.005） | U1 | 🟨 | → CRA 监查报告（不替代源数据核查本身） |
| **U8 (可选) CDE 44 合规清单 `--cde44-checklist`** | 同上数据集（只读）+ 可选 audit_trail.json | E4 设备元数据存在性 + E8 审计侧车完整性 / 周期评审异常检出（cde44_checklist.csv/json/md） | U1 | 🟨 | → 检查前合规自证（GAP/WARNING 人工评审闭环） |

## 设计要点

- **U3 优先包装 CORE（cdisc-rules-engine）**：行业验证的一致性规则引擎；R 侧 `sdtmchecks` 补 SDTM 域特定规则。
- **规则来源**：内置通用规则 + 主流校验工具 社区子集；允许用户 `--rules` 导入申办方自定义 SOP 规则文件。
- **U5 报告脱敏**：默认仅留 USUBJID 伪名，隐藏直接标识符（B 档强制）。

## 开放问题

- 主流校验工具 规则映射：ct-base 已落地 主流校验工具 公开校验规则全集 1770 条（`ct-base/references/pinnacle21_validation_rules/`），本技能经 `references/p21_rule_map.json` 建立 DC → 主流校验工具 rule ID 出处映射，issue 输出可带 主流校验工具 / CORE 编号。
- 中英受控术语（CT）版本如何本地内置（B 档不检索，必须本地术语表）。
- 双编程 reconciliation（U6）默认开启还是按需？
