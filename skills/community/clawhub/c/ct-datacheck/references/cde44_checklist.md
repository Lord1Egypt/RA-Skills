# CDE 44 号指导原则（2026）核查清单 · E4/E8 映射（references/cde44_checklist.md）

> 本文件是 ct-datacheck 对 **CDE《药物临床试验计算机化系统和电子数据指导原则》**
> （国家药监局药审中心 2026 年第 44 号通告，2026-09-22 发布施行）中**本技能负责条目**
> 的工程化映射。通告全文解读见 ct-base
> [`references/cde_44_electronic_data_checklist.md`](../../ct-base/references/cde_44_electronic_data_checklist.md)
> （工程解读，非法规原文；提交关键结论前须核对通告原文）。

## 1. 条目所有权

| CDE 44 条目 | 要求要点 | 承接方 | 状态 |
|---|---|---|---|
| **E4** | 可穿戴/直采数据须携带元数据：设备版本、设备标识、固件版本、校准信息、数据来源方、时间戳 | **ct-datacheck**（upstream checklist item） | ✅ 已落地 `--cde44-checklist`（C44.E4.1） |
| **E8** | 基于风险的持续电子数据评审；周期性审计追踪评审以发现异常模式；元数据评审作为固定 QC 组件 | **ct-datacheck**（DC 规则 + 清单评审层；ct-statrev 跨层复核） | ✅ 已落地 `--cde44-checklist`（C44.E8.1 / C44.E8.2） |
| E1（审计追踪强制） | 计算机生成、带时间戳、可导出动态文件 | ct-datacheck 审计侧车 `audit_trail.json`（ALCOA+ schema） | ✅ 运行即产出，E8.1 验证其完整性 |
| S2 / S3（验证与再验证） | 测试用例预先批准；系统故障后再验证 | 本技能回归测试套件 | ✅ 147 用例（test_datacheck / test_lineage / test_monitor / test_checklist / test_pilot01_regression） |
| S5 / E2 / E3 / E5 / E6 / E7 / S1 / S4 | 账户与权限 / 源数据留存 / 签署 / 传输归档 / 云 / 备份 | 其他 ct- 技能或运行环境层（见 ct-base 参考 Skill mapping 列） | 不在本技能范围 |

## 2. 检查项定义（scripts/checklist_build.py）

| 检查项 | 判定 | 状态语义 |
|---|---|---|
| **C44.E4.1** 设备来源域元数据承载变量存在性 | 默认设备域 `EG/VS/LB/PC/PP`（`--device-domains` 可覆盖，含 FA/DD 等自定义域）；变量名匹配 `DEV\|MODEL\|FIRM\|CALIB\|SERIAL\|SENSOR\|IDENT\|VERSION`（`--metadata-vars` 可覆盖） | PASS=检出元数据变量；GAP=域在但未检出（finding_class=gap，**不默认不合规**——元数据可能在 EDC 元层 / design 域 / TS 参数）；N-A=域不存在 |
| **C44.E8.1** 审计侧车可导出性与字段完整性 | `--audit` 指向 audit_trail.json；校验必填字段子集（eventId/timestamp/actorId/actorType/action/entity/verdict）+ eventId 唯一性 | UNAVAILABLE=未提供审计文件（提示先跑 datacheck/monitor）；PASS=齐全且唯一；GAP=缺字段或 eventId 重复 |
| **C44.E8.2** 周期性评审与异常模式检出 | ≥2 次运行按时间序比对 `outputSnapshot.issue_count` | UNAVAILABLE=<2 次带计数记录；PASS=环比平稳；WARNING=跃升 >2× 且绝对增量 >5（异常模式候选，finding_class=gap，人工归因） |

## 3. 设计边界（诚实性护栏）

- **不脑补**：缺审计文件 → UNAVAILABLE，绝不静默通过；未检出元数据变量 → GAP 而非 FAIL，
  提示人工确认承载位置。
- **变量名匹配是保守启发**：只匹配设备元数据语义词（不含 METHOD 等泛化词，避免假 PASS）；
  PASS 只证明"有承载变量"，具体版本号/固件/校准内容完整性需人工抽核。
- **周期趋势依赖本技能审计侧车**：上游若用 EDC 自带审计追踪，请将其导出后另行比对；
  本清单不伪造 EDC 层审计证据。
- **法规时效**：44 号通告为 2026-09-22 发布施行的现行指导原则；后续修订须回查原文并更新本映射。

## 4. 用法

```bash
python scripts/datacheck_build.py --data data/sdtm --cde44-checklist \
    --audit out/qc/audit_trail.json --out out/cde44
python scripts/checklist_build.py --data data/sdtm --preview   # 直接以子脚本运行亦可
```

产出：`cde44_checklist.csv`（明细九列）/ `cde44_checklist.json` / `cde44_checklist.md`；
退出码 0=无 GAP/WARNING，1=存在 GAP/WARNING，2=用法/输入错误。
清单运行同样回写审计侧车（action=`run-cde44-checklist`，stepId=U8，CM0）。
