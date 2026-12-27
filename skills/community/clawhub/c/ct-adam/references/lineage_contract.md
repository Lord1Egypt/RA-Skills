# ct- 系列跨技能血缘契约（Cross-Skill Lineage Contract）

> 2026-10-30 新增。来源：PharmaSUG 2026 AI-278（SpecMaster/ACIRA）深读的 P1-1 增量缺口——
> 论文是**单一企业平台**内的 CRF-SDTM-ADaM-TFL 血缘网络，而 ct- 系是**多技能分工**
> （`ct-sdtm` 标准化 / `ct-adam` 分析化 / `ct-tlf` 出表），血缘天然分段。若各技能节点 ID 与
> 交接格式不统一，「CRF 字段改了影响哪张表」就永远答不了。本契约即为此而立。

---

## 1. 适用范围与红线

| 项 | 规定 |
|---|---|
| 适用技能 | `ct-sdtm`（CRF→SDTM）· `ct-adam`（SDTM→ADaM）· `ct-tlf`（ADaM→TFL） |
| 底座 | 本契约归 `ct-base` 所有，各技能**只实现不自创格式** |
| 数据档位 | 涉及 B 档涉密数据（egress=none / approval-req），**全部本地、不联网**；bundle 为元数据（变量名/ID），**不含受试者值** |
| 红线 | bundle 只描述结构与依赖，**禁止**写入任何受试者级取值、实验室数值、AE 描述 |

---

## 2. 四层与节点 ID 规范

| 层 | 前缀 | 节点 ID 形态 | 示例 |
|---|---|---|---|
| CRF | `CRF:` | `CRF:<PAGE>.<FIELD>` | `CRF:VS.VSSTRESN` |
| SDTM | `SDTM:` | `SDTM:<DOMAIN>.<VAR>` | `SDTM:VS.STRESN` |
| ADaM | `ADAM:` | `ADAM:<DATASET>.<VAR>` | `ADAM:ADVS.AVAL` |
| TFL | `TFL:` | `TFL:<TFL_ID>` | `TFL:ARD:BASELINE_AGE` |

- **值级节点**（扩展，AI-278 明确要求 variable *and value* level）：
  `<LAYER>:<DATASET>.<VAR>=<VALUE>`，例：`ADAM:ADSL.SAFFL=Y`。
  值级节点为**可选能力**，不实现时变量级节点仍须完整。
- 层前缀必须与节点 ID 一致，禁止混写（如 `SDTM:ADLB.AVAL`）。
- TFL 层 ID 优先采用 `ARD:<ANALYSIS>`（`ct-tlf` 的 ARD 分析名），保证与 ARD 产物一一对应。

---

## 3. 交接文件：`*-lineage-bundle.json`

各技能产出的统一交接物，文件名约定 `<skill>-lineage-bundle.json`。

```json
{
  "schema": "ct-lineage-bundle/1.0",
  "contract_version": "1.0",
  "producer": "ct-tlf@0.10.1",
  "layer": "TFL",
  "generated_at": "2026-10-30T00:50:00",
  "source": {"adam_dir": "out/adam", "ard": "out/ard.json"},
  "nodes": ["TFL:ARD:BASELINE_AGE", "TFL:ARD:ANY_AE"],
  "edges": [
    {"src": "ADAM:ADSL.AGE", "dst": "TFL:ARD:BASELINE_AGE", "kind": "consumes"},
    {"src": "ADAM:ADAE.AVAL", "dst": "TFL:ARD:ANY_AE", "kind": "consumes"}
  ],
  "value_level": []
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `schema` | ✅ | 固定 `ct-lineage-bundle/1.0` |
| `contract_version` | ✅ | 契约版本（本文件 §6） |
| `producer` | ✅ | 产出技能@版本，便于追溯 |
| `layer` | ✅ | 本 bundle 描述的**下游层**（SDTM / ADAM / TFL） |
| `nodes` / `edges` | ✅ | 节点与有向边（src 上游 → dst 下游） |
| `value_level` | ⬜ | 值级边（可选） |
| `source` | ⬜ | 产物来源（目录/文件），供审计 |
| `tfl_template_map` | ⬜ | 非标准参数名 → 标准 TFL 模板的**只读映射**（可选，见下） |

### 3.1 `tfl_template_map`：标准模板映射（不改源数据）

借鉴「Set standards once, apply them everywhere / map non-standard data **without modifying the source**」
的产品哲学。字段形态：

```json
"tfl_template_map": [
  {"tfl_id": "T1", "template": "demographics",
   "mapping": {"ADSL.AGE": "AGE", "ADSL.SEX": "SEX"}}
]
```

**纪律**：
1. 映射是**只读视图**——只声明「哪个 ADaM 变量喂给哪个标准模板槽位」，**绝不修改 ADaM 数据集本身**（B 档输入不可变）。
2. 映射可外置（ct-tlf 的 mock shell 模板 / ARD），不写死在 ct-adam 引擎里。
3. 映射变更走 `--diff` 影响传播，与 `edges` 同等对待（改映射 → 影响哪些 TFL）。
4. 与 `DC.301`（TLF vs ADaM 一致性）分工：本字段声明**口径**，DC.301 核查**数值一致性**，不重复。

**校验规则**：`edges` 中每个 `src`/`dst` 必须出现在 `nodes` 或由上游层 bundle 提供；
层序必须递增（CRF→SDTM→ADAM→TFL），逆向边视为错误。

### 3.2 `lineageDigest`：lineage ↔ audit 双向互引（仅元数据）

ct-datacheck 的 `lineage.json` 与 `audit_trail.json` 同名字段 `lineageDigest` 互为索引：

- `lineageDigest` = sha256(规则 ID 清单 + 每条 cell 的 domain/variable/severity + 数据集元数据指纹)，
  **不含 cell.value**（受试者真实值只留在本地 lineage.json，禁止写入任何外发 bundle）。
- `audit_trail.json` 的事件带 `lineageDigest` → 可按 digest 反查 lineage.json；
  `ct-adam/scripts/metadata_lineage.py --diff --audit <audit_trail.json>` 把 digest 列表
  写入 diff 报告的 `dataQualityAudit`，供「数据变 → 哪些 DC 规则需重跑」人工交叉查看。
- 待办 `action_items` 恒 `status=PENDING/owner=None`，不自动判定、不建 daemon（B 档不联网）。

---

## 4. 各技能职责

| 技能 | 产出 | 消费 | 状态 |
|---|---|---|---|
| `ct-sdtm` | `ct-sdtm-lineage-bundle.json`（CRF→SDTM 映射边） | — | 🟢 已实现（`scripts/sdtm_lineage_bundle.py`，2026-12-24；从 `mapping_spec.json` 产出，含 `lineage_digest`，仅元数据） |
| `ct-adam` | `metadata_lineage.py --emit`（SDTM→ADAM→TFL） | `--tfl-consumers <ct-tlf bundle>` 覆盖内置静态表 | 🟢 已实现（含外置加载） |
| `ct-tlf` | `tlf_lineage.py --ard ard.json`（ADAM→TFL 真实消费清单） | ADaM 目录 / ARD | 🟢 已实现 |

**闭环用法**：

```bash
# ① ct-tlf：从 ARD 产出真实 TFL 消费清单（替换 ct-adam 内置 11 条硬编码）
python ct-tlf/scripts/tlf_lineage.py --ard out/ard.json --out out/ct-tlf-lineage-bundle.json

# ② ct-adam：加载该 bundle 重建血缘图（硬编码降为缺省回退）
python ct-adam/scripts/metadata_lineage.py --tfl-consumers out/ct-tlf-lineage-bundle.json \
    --emit --out out/lineage.json
python ct-adam/scripts/metadata_lineage.py --tfl-consumers out/ct-tlf-lineage-bundle.json \
    --impact "VS.STRESN"
```

---

## 5. 与 AI-278 的关系（形态适配说明）

| 论文能力 | 本契约实现 |
|---|---|
| Metadata Association Network（跨 SDTM/ADaM/TFL） | 分段构建 + bundle 交接，图在消费侧拼合 |
| 双向溯源（upstream / downstream） | `metadata_lineage.py --upstream` / `--impact`（传递闭包） |
| 变更影响四功能 | Detection/Notification 改为**离线双快照 diff**（`--snapshot` / `--diff`），因技能无常驻服务 |
| 值级依赖 | 契约保留 `value_level` 字段，ct-tlf/ct-adam 逐步落地 |

---

## 6. 版本与兼容

- 当前 `contract_version`：**1.0**。
- 新增字段为**增量可选**（旧消费者忽略），已有字段不得改语义。
- 破坏性变更须升 `contract_version` 并在 `ct-base/CHANGELOG.md` 登记，同时通知三个实现技能。
