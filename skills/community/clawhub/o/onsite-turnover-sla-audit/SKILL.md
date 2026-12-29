---
name: staff-turnover-sla-audit
display_name: "驻场关键人员流动率/擅换解约与每日出勤到岗率考核器"
version: "1.0.0"
description: "基于 Decimal 精确核算驻场外包项目的每日出勤到岗率、关键人员未经书面同意擅换违约金（1%/起、>5次触发解约权）、全周期流动率（≥35%预警、>50%罚款10%，强制计入甲方同意更换人次）及 20% 累计违约金封顶与实际损失不封顶抵扣敞口。"
description_zh: "精准监控驻场外包每日出勤、关键人员擅换1%/超5次解约、流动率≤50%红线及20%累计违约金封顶边界，拦截口头同意和豁免漏算。"
---
# 驻场关键人员流动率 ≤50%、擅换 1%/超 5 次解约与每日出勤到岗率考核器

本技能采用纯 Python 标准库与 `Decimal` 精确十进制运算，零浮点误差。仅处理用户提供的脱敏考勤与变更台账 JSON，不替代正式法律意见。对于合同模板中待签约填写的阶段最低到岗率与日扣罚比例（如标讯 `36321` 附件 3 第 3.2 条标注为【/】），引擎会在缺失时标为 `PENDING_POLICY_PARAM`，演练数据则明确标注为“示例拟议值”。

## 快速执行

在目录 `D:\AIProj\Baidu\付费技能工厂\05_staff_turnover_sla_audit` 下运行：

```bash
# 运行内置脱敏演练台账（Markdown 报告）
python -X utf8 engine.py --demo --format md

# 输出结构化 JSON 供脚本/工作流集成
python -X utf8 engine.py --demo --format json

# 审计外部台账 JSON
python -X utf8 engine.py --input ledger.json --format md

# 严格门禁模式（触发解约风险或流动率>50%时返回退出码 2）
python -X utf8 engine.py --input ledger.json --format json --strict-exit
```

## 输入 JSON 规范

```json
{
  "project_tag": "ONSITE-PROJ-01",
  "contract_value": "2000000.00",
  "total_key_staff": 10,
  "unpaid_contract_balance": "600000.00",
  "buyer_actual_loss": "460000.00",
  "prior_liquidated_damages": "0.00",
  "policy": {
    "stage_thresholds": {
      "驻场研发": { "min_daily_rate_pct": "95", "daily_penalty_rate_pct": "0.2" }
    }
  },
  "attendance_records": [
    { "date": "2026-12-03", "stage": "驻场研发", "planned_headcount": 10, "actual_headcount": 9 }
  ],
  "swap_events": [
    {
      "event_id": "SW-001",
      "date": "2026-08-15",
      "role": "算法工程师",
      "outgoing_staff_id": "K02",
      "incoming_staff_id": "K11",
      "buyer_written_approval": true,
      "approval_ref": "CHG-2026-001"
    }
  ]
}
```

## 强制风控规则

1. **每日出勤到岗率**：`实际到岗人次 / 应到岗人次 × 100%`。若低于阶段最低要求且处于经同意换人过渡期，仍不可豁免违约责任（标记 `APPROVED_SWAP_NO_ATTENDANCE_WAIVER`）。
2. **擅自更换关键人员**：仅“甲方书面同意”可免除本条违约金，口头同意无效（`ORAL_APPROVAL_INVALID`）。每起扣合同总价款 `1%`，累计 **> 5 次**（第 6 起及以上）触发解约权（`TERMINATION_RISK`）。
3. **关键人员流动率**：`项目累计更换人次 / 关键人员总人次 × 100%`。`≥35%` 预警，`=50%` 贴红线提示（仍合规），**`>50%`** 罚合同总价款 `10%`。**即使甲方已书面同意更换，或输入中尝试标注 `counts_toward_turnover: false`，引擎一律拒绝豁免并照计分子！**
4. **20% 累计违约金封顶边界**：`20%` 仅限制单项及多项累计“违约金”总额，**不封顶实际损失赔偿责任**（违约金不足弥补损失须继续补足）；甲方享有从未付合同余额中直接抵扣的权利。
