---
displayName: 现场失效 FA 与 8D 证据闭环
name: hw-fa-8d
version: 1.0.1
allowed-tools: "Read, Bash, Glob, Grep, Write"
description: Offline FA and 8D report evidence-chain linter (D1-D8, lot traceability, confirmed root cause requires reproduction and evidence, D5/D7 closure) plus CSV failure-mode Pareto and lot clustering with explicit denominator limits.
examples_en:
  - Audit our customer-return 8D report for root-cause evidence and closure gaps
  - Cluster these field failure CSV rows by failure mode and lot to spot batch clusters
  - Check whether this 8D report claims confirmed root cause without reproduction evidence
license: MIT-0
---



# hw-fa-8d — 现场失效 FA 与 8D 证据闭环

处理**现场退货、客户投诉、批次失效**的 8D 证据链核验与失效聚类：只给结构证据链检查结果与统计候选，不替代 FA 物理实验、不替质量负责人签核根因或作召回决定。

## 快速开始

在本技能目录下执行（读随包示例，纯离线）：

```bash
python scripts/fa8d_check.py lint --report examples/valid_8d.json
```

```bash
python scripts/fa8d_check.py cluster --csv examples/field_returns.csv --min-lot-count 2
```

自测：

```bash
python scripts/fa8d_check.py --selftest
```

## 两个子命令怎么选

| 子命令 | 输入 | 干什么 | 退出码 |
|---|---|---|---|
| `lint --report <json> [--out <路径> [--force]]` | 8D JSON（`d1`–`d8`） | 核 D1 团队、D2 现象与批次追溯、D4 根因证据与复现一致性、D5 永久对策、D7 防再发与 D8 签批状态 | 0 无 ERROR / 1 规则 FAIL / 2 输入错 |
| `cluster --csv <csv> [--min-lot-count N] [--min-cluster N] [--out <路径> [--force]]` | 含 `lot`、`failure_mode` 列的 CSV | 输出失效模式 Pareto、`(failure_mode, lot)` 簇与候选批次簇，附分母口径警示 | 0 正常输出 / 2 表头或文件错 |

字段要求、状态枚举与规则码见 [FA/8D 规则分册](references/fa8d-rules.md)，可对照 [8D 示例](examples/valid_8d.json) 与 [CSV 示例](examples/field_returns.csv)。

## 工作流（带 A1 回读与 A15 风险标签）

1. **先分清问题归属**：产线测试规范怎么写用 `embedded-production-test`；单块 MCU 崩溃定位用 `mcu-hardfault-live-verify`；本技能接**现场失效报告与跨台失效记录**。
2. **跑核验**（不加 `--out` 时风险标签 `Read-Only / Headless`，只读输入）：

   ```bash
   python scripts/fa8d_check.py lint --report examples/valid_8d.json
   ```

3. **解读三个层次**：
   - `FAIL`（退出码 1）：存在硬缺口，典型是 `FA8D-ROOT-UNPROVEN`（`status=confirmed` 但 `reproduced` 不是 `true`）或缺批次追溯；
   - `INCOMPLETE_UNVERIFIED`（退出码 0）：无硬错误但有 `unverified`（如根因仍是假设、D6 措施未确认导入），必须继续跟进；
   - `COMPLETE_STRUCTURAL_ONLY`（退出码 0）：字段与内部一致性齐全，**仍不代表物理根因已独立证实或可放行量产**。
4. **可选落盘与回读（A1）**：加 `--out report.json` 后风险标签变为 `Local-File-Write`；**默认拒绝覆盖已有文件**（防误覆盖/截断用户数据），确需覆盖时显式加 `--force`。写完必须重新读取 `report.json` 核对 `status`、`errorCount` 与 `unverified` 条数，确认落盘与终端一致。

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言与报错分支（可在 `tests/test_fa8d_check.py` 复现），不虚编现场数据。

- **失效**：报告里 `d4.status` 写了 `confirmed`，实际没做复现试验只画了鱼骨图，审核只看字面就签字（`test_confirmed_without_reproduction_caught` 锁定）  
  **绕法**：脚本强制 `status=confirmed` 必须 `reproduced=true` 且 `evidence` 非空，否则报 `FA8D-ROOT-UNPROVEN`；未复现的根因只能写 `hypothesis` 并进 `unverified`。
- **失效**：把 100 条返修记录里 30 条属于某模式写成「现场故障率 30%」（CSV 根本没有出货分母列）  
  **绕法**：`cluster` 的 `share` 只是 `count / 本 CSV 总条数`；无 `shipped` 列时 `totalShippedIfProvided` 为 `null` 并在 `unverified` 明示禁止当故障率引用（`test_missing_shipped_column_unverified_and_bad_header_valueerror`）。
- **失效**：设 `--min-lot-count` 或 `--min-cluster` 为 0 或负数想绕过阈值  
  **绕法**：脚本校验这两个参数必须 ≥1，非正整数抛 `ValueError` 并在 CLI 返回退出码 2；候选簇只是统计筛选，召回范围须结合安全评估与法规程序。
- **失效**：CSV 表头只写了中文列名「批次、不良现象」就直接喂给脚本  
  **绕法**：表头必须含英文字段 `lot` 与 `failure_mode`，缺列时脚本明确报错退出码 2（不静默把全部行当同一批）；先映射列名再跑。

## 常见问题

- **`lint` 全绿能证明根因找对了吗？** 不能。工具只能拦截「字段缺失、批次缺失、未复现却标确认」等证据链自相矛盾，不能替你判断电容 ESR 还是焊点疲劳才是物理根因。
- **CSV 能提供多列按多维度聚类吗？** 批次簇固定按 `(failure_mode, lot)` 分组，同时回传该簇出现的 `componentRefs` 与 `revisions` 供工程师进一步缩小范围。

## 输入数值契约与严格模式（2026-12-29 增补，未升版本）

- **非有限值一律拒收**：8D JSON 里的裸 `NaN` / `Infinity` / `-Infinity` 与 `1e999` 指数溢出，读入层拦下，退出码 **2**、`status=INPUT_ERROR`、消息带 `[E_NONFINITE_INPUT]`。
- **CSV `shipped` 列非有限值不再崩**：原先 `inf` 会让 `int(float(...))` 抛 `OverflowError` 吐 Traceback；现在 `nan`/`inf` 行不计入出货分母，并写入 `unverified` 提示核对原始记录。
- **`--strict`（M1 同标准）**：存在 `unverified` 未判定项时退出码由 0 变 1，默认行为不变；子命令前后都可放。
- 回归：`tests/test_nonfinite_guard_20261229.py`、`tests/test_strict_exit_code.py`。

## 能力边界

- **明确不做**：不做物理失效切片/SEM 实验判定、不把样本内占比冒充全量现场故障率、不替质量负责人签核根因、不作法定召回范围决定、不生成产线测试规范。
- **已知限制**：聚类维度固定按 `failure_mode` 与 `(failure_mode, lot)`，不做多变量统计回归；`shipped` 列由调用方保证非重复汇总口径。
- **证据强度**：8D 规则与聚类阈值经 10 个本地 pytest 与内置自测验证 [实测]；D1–D8 字段要求按通用 8D 方法论整理 [基线]，未经第三方审核，不宣称已审核。
