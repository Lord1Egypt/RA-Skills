---
name: ai-credits-finops-audit
display_name: "企业AI席位成本与配额治理"
display_name_en: "Enterprise AI Credits & Seat FinOps Auditor"
version: 1.0.0
author: 山巅打盹的云朵
description: "当用户需要核算企业AI平台多部门多席位Credits/Token费用分摊、预测预算耗尽日期、排查僵尸席位与异常突增/越级模型调用，或核查安全基线与合同到期前30天资产归集清单时使用。纯本地Decimal精确统计。"
description_zh: "面向企业IT采购与AI平台运营主管，精确核算多部门席位Credits消耗与费用分摊、预测预算耗尽日、识别低效僵尸席位与80%/100%超限红线，并生成SaaS到期资产无损归集核查单。"
description_en: "Enterprise AI FinOps & seat governance auditor calculating multi-department Credits cost allocation, budget exhaustion forecasts, zombie seats, quota redlines (80%/100%), security baselines, and pre-expiry asset archival."
examples_zh:
- "这是本月30个企业AI席位的Credits流水和部门预算，请帮我核算费用分摊、找出僵尸席位并预测预算哪天耗尽。"
- "我们的AI平台合同还有22天到期，帮我按安全基线和资产归集要求做一次全面体检。"
examples_en:
- "Audit this month's AI seat Credits ledger for department cost allocation, zombie seats, and projected budget exhaustion date."
- "Our AI SaaS contract expires in 22 days; run a security baseline and pre-expiry archival readiness audit."
---

# 企业 AI 平台多席位 Credits 成本核算、预算超限预警与到期资产归集核查器

技能标识 `15_ai_credits_finops_audit`。Python 3.10+，仅标准库。适用于月度分摊对账、席位回收复盘、异常模型排查、安全验收和合同到期前后全席位归集核对。每次输入一个统计期，一个席位代表一个用户。请先将用户和部门替换为匿名代号。

## 运行

在仓库根目录执行。将下方示例保存为当前目录的 `input.json` 即可运行后两条命令。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json
```

`--demo` 与 `--input` 必选其一。默认输出中文 Markdown，JSON 和 Markdown 均写入 UTF-8 标准输出。有效输入默认退出 0。开启 `--strict-exit` 时 OK 和 WARN 退出 0，任一 CRITICAL（含冲突）退出 2。输入或参数错误退出 1，错误写入标准错误。

## 输入 JSON

```json
{
  "start": "2026-05-01",
  "as_of": "2026-05-12",
  "contract_end": "2026-05-31",
  "unit_price": "0.25",
  "budget": "25",
  "expected_seats": 1,
  "policy": {"idle_below": "5", "daily_spike_above": "90", "notice_days": 30},
  "controls": {
    "sandbox": true, "least_privilege": true, "egress_allowlist": true,
    "audit_search": true, "human_confirmation": true, "retention_days": 180,
    "export_guide": true, "written_commitment": true, "free_handover": true
  },
  "seats": [{
    "id": "S1", "department": "D1", "quota": "100",
    "allowed_tiers": ["basic"],
    "usage": [{"day": "2026-05-10", "tier": "basic", "credits": "52", "tokens": 62400}],
    "assets": {"inventory": true, "lossless": true, "archived": false}
  }]
}
```

上例字段全部必填，禁止多余或重复键。数值接受非负十进制数或普通十进制字符串，整数部分最多 15 位，小数最多 8 位。布尔值只接受 true / false。日期均为 YYYY-MM-DD。代号为字母开头的 1 至 32 位 ASCII 字母、数字、下划线或连字符，区分大小写。

|字段|类型与含义|
|---|---|
|start / as_of / contract_end|日期字符串，统计首日 ≤ 截止日，合同到期日可早于截止日以便追踪移交，须能表示次月|
|unit_price / budget|正数，统一币种的每 Credit 单价及统计期总预算|
|expected_seats|正整数，独立台账的全量应交席位数，含闲置席位|
|policy|拟议参数 PENDING_POLICY_PARAM。idle_below 为周期 Credits 下限，daily_spike_above 为正数单日 Credits 上限，notice_days 为非负整数提前天数|
|controls|retention_days 为非负整数日志留存天数，其余为布尔声明，含义见下文|
|seats|非空对象数组。id 为唯一席位代号，department 为部门代号，quota 为正数周期 Credits 配额，allowed_tiers 为授权模型档位代号数组，空数组表示全部禁用|
|usage|可为空的增量明细数组，每条 day 必须在统计期内，tier 为实际调用档位代号，credits 为消耗量，tokens 为非负整数总词元数。同日多条均计入|
|assets|三个布尔值分别声明成果清单齐全、已验证无损导出、已归集下载并完成移交|

## 判定与边界

|项目|确定性规则|
|---|---|
|分摊|席位、部门、全局各自汇总 Credits 和 Tokens，成本 = 该层 Credits 合计 × 单价。Tokens 不重复计费|
|预算与配额|全局成本 / 预算、席位 Credits / 配额各自判断。低于 80% 为 OK，达到 80% 且低于 100% 为 WARN，达到或超过 100% 为 CRITICAL|
|消耗速度|日均成本 = 总成本 / 含首尾的自然日数。余额 = 预算 − 总成本。预计耗尽日 = 截止日加余额 / 日均成本向上取整的天数。已耗尽显示截止日，零消耗或日期越界返回 null|
|闲置与突增|周期量严格小于拟议下限触发 IDLE，单席位同日跨档位合计严格大于拟议上限触发 SPIKE，均为 WARN，等于不触发|
|模型|任何使用记录的档位不在授权数组中即 UNAUTHORIZED_TIER，CRITICAL|
|基线|留存不足 180 天为 CRITICAL，等于或超过通过。任一布尔控制为 false 独立触发 CRITICAL|
|归集|剩余日数 ≤ 拟议提前天数即开启检查，含到期后。清单与无损验证均通过算就绪，三项全真算完成。窗口内未完成为 WARN，超过到期后一个月的对应日升级为 CRITICAL，次月无对应日取月末，截止日当天仍为 WARN|
|冲突|实列席位数与应交数不等，或已移交却缺清单或无损验证，在任何日期均为 CRITICAL。重复席位 ID 无法分摊，作为输入错误|

安全声明涵盖运行时沙箱 sandbox、最小权限角色和敏感路径隔离 least_privilege、默认拒绝且只放行白名单 egress_allowlist、全量审计及按时间、用户、行为检索 audit_search、高风险操作强制人工二次确认 human_confirmation。交付声明涵盖团队与个人成本用量导出说明 export_guide、存储与访问及审计、账号回收和数据安全书面承诺 written_commitment、免费归集下载移交支持 free_handover。

## 输出 JSON

|路径|结构|
|---|---|
|根对象|skill_id、start、as_of、severity 为字符串，综合等级取全部发现最高级 OK / WARN / CRITICAL|
|summary|credits、unit_price、cost、budget、remaining、budget_pct、daily_cost 为十进制字符串，tokens 为整数，budget_level 为等级，exhaustion_date 为日期字符串或 null|
|departments[]|department 代号、count 席位数、credits、tokens、cost，按首次出现顺序|
|seats[]|按输入顺序，含 id、department、credits、tokens、cost、quota、quota_pct、quota_level、daily_peak、unauthorized_tiers 字符串数组、assets 对象及席位 severity|
|controls / policy|回显核查项及参数，policy 增加 status = PENDING_POLICY_PARAM。天数为整数，Credits 阈值为十进制字符串|
|archive|contract_end、deadline 日期，days_left 有符号整数，active 窗口布尔值，expected、listed、ready、completed 整数计数，complete 表示全量且全部完成|
|findings[]|每项含 severity、code、scope（platform 或席位代号）、detail 中文说明，均为字符串。无异常时为空数组|

数量计数与天数输出整数，Credits 用量、峰值、配额、金额及百分比输出十进制字符串。成本、余额、日均及百分比以 Decimal ROUND_HALF_UP 保留两位，百分比数值 80.00 表示 80%。等级与预测使用未舍入值。分层独立舍入可能产生分位差异。

## 使用限制

仅核对离线申报，不连接平台、不执行下载或销毁，也不验证截图、实测记录和文件完整性。验收仍需核对后台看板、截图及实测证据，明确沙箱和出站隔离作用于本地代理还是云端租户。云端残留清除时限待确认（拟议，PENDING_POLICY_PARAM），不参与判定。台账数量相符不能证明身份覆盖，调用明细须由上游去重。预测假设单价与日均消耗不变，不含阶梯折扣、续费或合同截止截断。
