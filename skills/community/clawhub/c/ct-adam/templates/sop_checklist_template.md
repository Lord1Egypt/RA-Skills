# ct-adam 证据生成 SOP 试运行检查单模板

> 用途：按专属 SOP 做试运行 / 新增规则入库前逐项打勾的配套表单。  
> 真源：`ct-base/references/specs/CT-ct-adam-证据生成实施SOP_2026-12-04.md` §5 验收清单。  
> 自动执行：`python tests/run_sop_poc.py [--clean]` → `var/sop_run_report.{json,md}`。  
> 纪律：本表单用于人工复核留痕；自动验收以 `sop_run_report.json` 的 `verdict` 为准。

- 执行日期：`<YYYY-MM-DD>`
- seed / cases：`<20261204>` / `<40>`
- 执行人：`<name>`
- 关联变更：`<规则 id / 契约版本 / 无>`
- 结论：`<PASS|FAIL>`（以 `var/sop_run_report.json` `verdict` 为准）

## S0 前置

- [ ] Python / 引擎（adam_build.py / rule_contract.py / pseudocode.py）存在
- [ ] 契约 `adam_rule_contracts.yaml` 存在且 `--self-test` 通过
- [ ] Pilot01 SDTM CSV 与 ADaM golden XPT（adsl / advs）存在
- [ ] `pyreadstat` / `yaml` 可导入
- [ ] 单写者：`derivation_precision_*` 仅由 `poc_derivation_precision.py` 写
- [ ] `.gitignore` / `.clawhubignore` 均排除 `var/` 与 `tests/`

## S1–S4 执行与结算

- [ ] `[golden] ADSL/ADVS` 完成（20 单元）
- [ ] `[contract] 43 契约项` 完成
- [ ] `[perturb] 10% / 25% / 50%` 完成且全 PASS
- [ ] `[汇总] 64 单元`（以当轮实测为准，漂移须标 `DRIFT`）
- [ ] 三件规范产物齐全，`generated=poc_derivation_precision.py`
- [ ] `tier ↔ high_eligible` 全单元双向一致（零漂移）
- [ ] `gate_trace` 与 tier 一致（high 四项全 PASS / medium 至少一项 FAIL）
- [ ] 所有 `medium` / `not_applicable` 单元有 `known_divergence` 或口径说明

## S4b 反假绿

- [ ] 篡改一条契约 expect 后 `evaluate_boundary` 检出失败（原用例必须通过）
- [ ] `var/sop_run_report.json` 中 `anti_false_green=PASS`

## S5 确定性

- [ ] 连续两次运行，三件套（stats.json / report.csv / report.md）MD5 逐字节一致
- [ ] 两次 harness 退出码 `rc=0`
- [ ] 再静默重跑一次，产物仍稳定（防并行覆盖）

## S6 验收与发布隔离

- [ ] `sop_run_report.json` `verdict=PASS`，失败项列表为空
- [ ] 验收 30/30（以当轮 `checks_total` 为准）
- [ ] `git check-ignore` 确认 `var/` 与 `tests/` 产物全部被忽略
- [ ] 未升版、未发布、未推送
- [ ] 生产代码 / SKILL.md / README 未被本轮改动

## 签名

- 执行人：`<name>`　复核人：`<name>`　日期：`<YYYY-MM-DD>`

> 任一项 FAIL：先按 SOP §6 三类归因（harness 伪差 / 真实语义分歧 / 引擎缺陷），不得静默改判据或剔除分母。
