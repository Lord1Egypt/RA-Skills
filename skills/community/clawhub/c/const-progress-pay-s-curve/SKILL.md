---
name: const-progress-pay-s-curve
display_name: "工程项目进度款（IPC）S 曲线、预付款扣回、质保金留存与现金流支付核验器"
version: "1.0.0"
description: "Reconcile monthly IPCs, advance recovery, retention milestones and cumulative billing gaps."
description_zh: "逐月核对进度款申报、签证台账、合同限额、质保金释放和计划偏差。"
---
# 工程项目进度款核验

适用于月度 IPC 复核、承包方现金流计划对照和缺陷责任期（DLP）跟踪。
本辅助工具不构成最终审计结论或付款指令。全部政策参数和阈值均为**拟议 / PENDING_POLICY_PARAM**，须按合同确认。

## 使用示例

在仓库根目录执行，示例输入保存为 UTF-8 的 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
成功返回 0，指定 `--strict-exit` 且存在 CRITICAL 返回 2（演示含此情形），仅 WARNING 仍返回 0。
无效输入或参数返回 1，错误写入标准错误。`-h` 或 `--help` 显示帮助。

```json
{
  "adjusted_price": 1000000, "advance": 100000,
  "start_pct": 30, "finish_pct": 80,
  "retention_pct": 5, "cap_pct": 3, "gap_pct": 5,
  "first_release": "2027-01-01", "second_release": "2028-01-01",
  "ipcs": [
    {"id": "IPC-01", "date": "2026-09-30", "work": 200000, "variations": 0,
     "materials": 10000, "planned": 210000, "prior": 0, "certified": 199500, "claim": 199500},
    {"id": "IPC-02", "date": "2026-10-31", "work": 480000, "variations": 20000,
     "materials": 20000, "planned": 600000, "prior": 199500, "certified": 254500, "claim": 254500}
  ]
}
```

第二期累计毛额 520000.00，扣回 40000.00，留存 26000.00，本期应付 254500.00。
计划偏差 -80000.00，仅触发 SLIPPAGE，严格模式返回 0。

## JSON 输入

示例列出全部字段，均必填，拒绝多余或重复键。金额单位元，范围 0 至 10^15，最多两位小数。
百分数 0 至 100，最多六位小数，5 表示 5%。接受普通十进制 JSON 数字或数字字符串，
整数部分最多 16 位，不含空白、加号或指数，拒绝布尔值和非有限数。负零归零。
日期统一为有效 YYYY-MM-DD。字段名和字符串值均禁止 C0、DEL 和 C1 控制字符
（U+0000 至 U+001F、U+007F 至 U+009F），包括用 JSON 转义写入的控制字符。

|顶层字段|含义与边界|
|---|---|
|adjusted_price, advance|已含批准调整的正合同价、预付款，预付不超过合同价|
|start_pct, finish_pct|扣回起止完成率，起点严格小于终点|
|retention_pct, cap_pct|毛额计提率、占调整合同价的留存上限率|
|gap_pct|双向累计偏差阈值，占调整合同价|
|first_release, second_release|首半和余款的合同释放日，必须严格递增|
|ipcs|非空对象数组，每月最多一条，月份严格递增，可跳月，须覆盖期间全部签证|

|每条 IPC 字段|含义与边界|
|---|---|
|id, date|唯一字符串 IPC- 后接 1 至 8 位 ASCII 数字，签证日期|
|work, variations|累计已计量工程款、累计已批计量变更，均不得倒退，二者不重叠|
|materials|当期现场未计入工程款的材料余额，可下降，累计毛额不得倒退|
|planned|同期计划累计毛额，不得倒退或超过合同价|
|prior|前期累计净签证，不含初始预付，不得倒退，首期作为期初余额|
|certified, claim|本期实际净签证、本期承包方净申报|

## 计算与边界

各期按累计值使用 Decimal 重新计算。JSON 和 Markdown 遵循相同的显示规则。

- 金额和计算出的百分比（每期 `completion_pct`、`gap_pct`）按 ROUND_HALF_UP 保留两位小数。
- 顶层政策参数 `start_pct`、`finish_pct`、`retention_pct`、`cap_pct`、`gap_pct` 中，
  非零值保留输入的小数位数（含末尾零，最多六位），零和负零统一显示为 `0.00`。
  例如，演示的扣回窗口显示为 30% 至 80%，偏差阈值输入 `"5.123456"` 时显示为 5.123456%。

完成率为 (work + variations) / adjusted_price × 100，扣回插值使用未舍入值。
实际累计计量毛额 gross = work + variations + materials。合同价已调整，不再叠加变更。

|条件|处理|
|---|---|
|完成率 ≤ 起点、窗口内部、≥ 终点|累计扣回分别为零、预付按窗口内进度线性插值后取分、全额预付|
|毛额 × 计提率低于、等于或超过上限|计提额与合同价 × 上限率分别取分，再取较小值|
|首日前、首日含至次日前、次日含以后|累计可释放零、计提额一半取分、全额，尾差归余款|
|本期应付 due|毛额 − 累计扣回 − 仍留存 − prior，负值保留并报 NEGATIVE_DUE|
|申报或净签证与应付绝对差 ≤ 0.01、> 0.01 元|容差内通过，超出分别报 CLAIM_CONFLICT、CERTIFIED_CONFLICT|
|prior 与期初加此前各期 certified 不等|PRIOR_CONFLICT，仍用报送 prior 算应付，台账独立累加|
|毛额、报表累计或台账累计任一 > 合同价|CONTRACT_LIMIT，等于或低于不报|
|实际毛额减计划，绝对值 ≤ 合同价 × 偏差阈值|不报，比较前不舍入|
|超过偏差阈值|正偏差 FRONT_LOADING，负偏差 SLIPPAGE，均为 WARNING|

除两类偏差预警外，表中告警均为 CRITICAL。到期即按当期计提额模拟释放，
不验证实际到账、验收条件或首期以前的签证。S 曲线衡量计量缺口，无法单独证明工期延误或不当计费。
不处理负变更、冲销、清单调价、挣值分析或融资成本。

## JSON 输出

顶层对象含 title、policy、disclaimer 三个文本字段，原样含义的全部顶层输入参数（ipcs 除外），
另含 tolerance（元）、cap（上限金额）、rows（按输入顺序）、alerts（无告警为空数组）。
数值均输出普通十进制字符串。每个 rows 对象包含原 IPC 全部字段及以下计算字段。

|字段|含义|
|---|---|
|gross, completion_pct, recovered|累计毛额、完成百分比、累计扣回|
|withheld, first_half, second_half|释放前计提额、首半、余款|
|releasable, held|累计到期可释放额、仍留存额|
|due, claim_delta|本期应付、申报减应付|
|expected_prior, ledger_total, recorded_total|台账前期累计、台账加本期净签证、报送 prior 加本期净签证|
|gap, gap_pct|实际毛额减计划、该偏差占合同价百分比|

alerts 每项含 id（IPC 编号）、level（CRITICAL 或 WARNING）、code（上表代码）、message（中文说明）。

## 资源索引

- `engine.py` 提供离线命令行、脱敏演示与双格式报告。
- `test_engine.py` 使用标准库 unittest 在当前进程中测试计算边界、文档示例与 CLI，输入文件由内存字节流模拟。
