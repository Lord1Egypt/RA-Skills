---
name: cad-code-review
slug: cad-code-review
displayName: 施工图强条自查清单 · 辅助图审
version: 0.3.1
description: 对施工图逐条做规范符合性自查，给出证据坐标、实测值、限值与计算式；用户可上传实测值按法规验算。非图审，不出合格书。
author: lis
license: CC-BY-NC-SA-4.0
---

# cad-code-review — 施工图强条自查清单

> **性质声明**：本技能做图纸本身的规范符合性自查，依据为现成的法律法规、强制性规范与地方标准。
> 它**不是法定图审**：不出审查合格书、不盖审查专用章、不出条文符合性法律结论；盖章与主体资格等图审流程事项不在本技能范围。

## 它做什么

依托 `cad-file-reader` 的识图/测量能力，对图纸做**强条自查清单**：逐条列出"已判不满足 / 已判满足 / 不可判 / 需人工"，每条带条款号、证据坐标、实测值、限值、计算式，并附来源页码。

判定基准是法规规范本身，不依赖任何已出的审查意见。

## 底座接入（红线）

底座**唯一合法来源**是 `lis-skill-bus`：

```
lis-skill-bus → cad_reader_route.py check → cad-file-reader 0.65.x/0.66.x
```

- 启动时经 bus 发现并校验底座版本与契约；bus 不可用或版本不达标 → 如实标 `unavailable` 并拒跑（退出码 3）。
- **禁止自带、伪造或重新下载 cad-file-reader**；不得降级为自行解图。
- 报告 `gate.reader_bus` 记录底座来源、版本与校验状态，可追溯。

## 架构

```
cad-file-reader（底座，由 bus 提供，只读调用）
   ↓ detail JSON（图层/文字/几何/面积）
premise_extract.py  —— M2 前提显式声明抽取；缺前提=undetermined
adapters.py         —— 多取数类型分发；底座候选优先
user_measurement.py —— 用户上传实测值 → 合规 E1 观测（0.3.0 新增）
   ↓ observation
rule_eval.py        —— AST 白名单 + M 成熟度 × E 证据度判定 + 零伪造闸门
   ↓
report_render.py    —— 六大分区 + 免责声明
   ↓
{prefix}.review.md + {prefix}.review.json
```

新增规则 = 在 `rules/rules.json` 加一行 JSON，不改 Python。

## 关键设计（务必保留）

1. **契约闸门**：启动时经 bus 校验底座；不符即拒跑，不等到求值阶段报错。
2. **AST 白名单**：`applies_if` / `threshold.expr` 只走白名单节点，禁止 `eval/import/open` 等。
3. **两维分离**：成熟度 M1/M2/M3 × 证据度 E1/E2/E3；**只有 M1+E1 计入"已判"**（judged）。
4. **缺前提即不可判**：全量 AST 扫描未绑定变量，短路分支也不漏检；绝不默认通过/不满足/不适用。
5. **零伪造闸门**（0.3.0 强化）：
   - 几何量测值必须是**有限实数**（NaN/Inf/bool/字符串一律拦截，降 MANUAL 且不计入判定）；
   - 退化 bbox（面积=0）、量测值=0 一律拦截；
   - E2 不得升 E1；文字自称满足不等于实测满足。
6. **用户实测验算**（0.3.0 新增）：用户上传的数值按法规阈值验算，须带单位、坐标、图层、来源，缺一拒收；换算只做一次，不伪造实测。
7. **六大分区口径**：强条 / 结构安全相关非强条 / 公共利益非强条 / 节能绿建非强条 / 政策项 / 人工项；候选与人工单列，不混入已判；`final_conclusion=false`。

## 用法

```bash
# 1) 先由底座经 bus 扫出 detail（参见 lis-skill-bus / cad-file-reader）
# 2) 审查（正式模式：经 bus 校验底座）
python3 scripts/cad_code_review.py 图纸_detail.json --out-dir out --prefix 图纸

# 用户上传实测值验算（可选）
python3 scripts/cad_code_review.py 图纸_detail.json \
    --user-measurements-json 实测值.json --out-dir out --prefix 图纸

# 无图纸跑通全链路（夹具，非真实取数；仍需 bus 底座校验）
python3 scripts/cad_code_review.py --self-fixture --out-dir out/fixture --prefix fixture
```

用户实测 JSON 格式见 `scripts/user_measurement.py` 顶部说明。

## 输入文件

| 文件 | 内容 |
|---|---|
| `rules/rules.json` | 规则卡主库（配置驱动，规则数与代码量解耦） |
| `rules/premise_vars.json` | M2 前提变量登记 |
| `rules/evidence_maps.json` | 证据映射（只归一既有候选，不造数值） |
| `rules/local_policy.json` | 地方政策项（category=5） |
| `rules/*.schema.json` | 规则卡/语义单元/语义实体契约 |

## 已知限制（如实上报）

- 图面能做的是**预筛与候选提示**；确定性判定（judged>0）需带坐标、图层、构件语义与真实实测值的 E1 证据——图面详图三通道（DWG 几何、文字量测、OCR）多数无法满足，属图纸数据本身限制。
- 结构承载力等专业验算需设计阶段计算书；由用户上传后依法规条文验算，本技能不提供参考结论。
- 部分 M2 规则的 `element` 字段含专业归属词，影响候选质量（不改变 judged）；规则库重构为待优化项。
- `final_conclusion=false`；所有结论须经专业人员复核。
