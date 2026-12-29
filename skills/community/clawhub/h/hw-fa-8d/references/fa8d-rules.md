# FA/8D 证据链与失效聚类规则说明

## 1. 8D JSON 字段要求（`lint --report`）

顶层含 `d1`–`d8` 八个对象：

- `d1`：`members` 非空数组（跨职能小组成员角色/姓名）。
- `d2`：`symptom`（现象）、`occurredWhen`（发生时间/条件）、`siteOrStage`（发生地点/环节）均非空字符串，`lotIds` 非空数组（可追溯批次/序列号清单）。
- `d3`：`containmentEffective` 布尔值；不为 `true` 时记入 `unverified`（不直接判 ERROR，但状态不能是全完成）。
- `d4`：`rootCause` 非空、`evidence` 非空数组；`status` 为 `"confirmed"` 时 `reproduced` 必须为布尔 `true`，否则报 `FA8D-ROOT-UNPROVEN` ERROR。`status` 非 `confirmed` 时根因按未决处理，记入 `unverified`。
- `d5`：`actions` 非空数组（永久纠正措施 PCA）。
- `d6`：`implemented` 布尔值；不为 `true` 时记入 `unverified`。
- `d7`：`preventiveActions` 非空数组，或提供 `residualRiskOwner`（残余风险签核人）兜底；两者皆无报 ERROR。
- `d8`：`closureApprover` 关闭签批人；为空记入 `unverified`。

### 状态与退出码

| status | 含义 | 退出码 |
|---|---|---|
| `FAIL` | 存在 `errors` 规则命中 | 1 |
| `INCOMPLETE_UNVERIFIED` | 无 ERROR，但有 `unverified` 项（如根因未复现确认、措施未导入） | 0 |
| `COMPLETE_STRUCTURAL_ONLY` | 结构字段与证据一致性齐全 | 0 |

**铁律**：退出码 0 或 `COMPLETE_STRUCTURAL_ONLY` 只表示 8D 结构与内部一致性达标，**不代表物理根因已获独立证实、不构成量产放行或法定召回批准**。必须读 `unverified` 数组。

## 2. 失效聚类（`cluster --csv`）

CSV 最少须含 `lot` 与 `failure_mode` 两列；可选 `component_ref`、`revision`、`shipped`。

- `failureModePareto`：按 `failure_mode` 计数降序，`share = count / 总记录数`（保留 4 位小数）。
- `lotClusters`：按 `(failure_mode, lot)` 聚合，条数 ≥ `--min-cluster`（默认 1）的簇，附出现的 `componentRefs` 与 `revisions`。
- `candidateLotClusters`：上述簇中条数 ≥ `--min-lot-count`（默认 2）的子集。
- **分母口径警示**：`share` 是导入样本内占比。若 CSV 无 `shipped` 列，`totalShippedIfProvided` 为 `null` 且 `unverified` 明确提示「不能当作现场故障率或良率损失率」。若提供 `shipped` 列，本脚本按非空行逐行累加，调用方应确保每行代表同口径出货单元、不要混入重复汇总行。
- `candidateLotClusters` 仅为统计筛选候选，**不是召回决定**；实际召回范围须结合安全风险评估、失效机理边界与适用法规程序确定。
