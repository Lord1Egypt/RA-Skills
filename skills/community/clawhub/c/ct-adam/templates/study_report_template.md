# 研究级验收报告模板（`scripts/study_report.py` 四段式 + ⑦ 段落级人审）

> 用途：人工审阅/补齐 `study_report.py` 产出的报告骨架。
> 纪律：§22.11 **列级值匹配率为必填项**（当前为待补缺口，不得省略）；§22.21 每项失配须三类归因（规格歧义 / 引擎缺陷 / 数据问题）；§22.5 未裁决段落阻断定稿。

## ① 数据集概览

| 数据集 | 记录数 | 变量数 | 构建版本 | specVersion |
|---|---|---|---|---|
| `<ADSL>` | `<N>` | `<N>` | `<processDefinitionVersion>` | `<meta.spec_version>` |

## ② 列级值验收（§22.11 必填）

| 数据集 | 对照基线 | 匹配列数 | 总列数 | 列级值匹配率 | 结论 |
|---|---|---|---|---|---|
| `<ADSL>` | `<golden / repro baseline>` | `<n>` | `<N>` | `<n/N — 必填，不得省略>` | `<PASS / REVIEW>` |

> 结构匹配 100% 不等于列级值匹配（AI-201 实证：100% 结构 vs 73.7% 列级值），两者必须分列呈现。

## ③ 业务规则验收

| 规则 ID | 契约项 | 结果 | 严重级 |
|---|---|---|---|
| `<rule_id>` | `<case id>` | `<PASS / FAIL>` | `<error / warning>` |

## ④ 失配归因（§22.21 三类，强制）

| 失配项 | 类别 | 根因 | 处置 | 责任方 |
|---|---|---|---|---|
| `<ADSL.AGEGR1>` | `<规格歧义>` | `<ADaMIG 切点 vs SAP 切点>` | `<登记 known_divergence，待 SAP 裁定>` | `<statistician>` |
| `<...>` | `<引擎缺陷>` | `<... — 须用户授权方可改引擎>` | `<修引擎后重跑 S1–S3>` | `<engine owner>` |
| `<...>` | `<数据问题>` | `<...>` | `<退上游 ct-datacheck>` | `<data owner>` |

## ⑤ 自动判定 / 人工判读分栏

- **自动判定**：`<rule_contract + p21_check 结论；列级值匹配率>`
- **人工判读**：`<需人裁口径清单；未裁决段列 ID>`

## ⑥ EXECUTION BLOCKER 门控

- [ ] 所有 `error` 级规则通过
- [ ] 列级值匹配率已填且达阈值 `<threshold>`
- [ ] 失配全部归因，无「未分类」
- [ ] 未裁决段落为 0（见 ⑦）

## ⑦ 段落级来源与人审确认

| 段落 | 生成来源 | 人审状态 | 确认人 |
|---|---|---|---|
| `<section_id>` | `<origin>` | `PENDING / REVIEWED` | `<reviewer>` |

> ⛔ 定稿阻断：任一 `PENDING` 段落存在即不得定稿（详见 `review_map_template.json`）。

## 校验入口

```bash
python scripts/study_report.py --adam-dir <out/adam> --out <out/study_report.md>
```
