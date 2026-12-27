---
name: expense-reimburse-preaudit
description: 行政事业单位与企业报销凭证五维内控预审与超标高风险拦截引擎。Offline expense voucher screening for travel limits, evidence gaps and invoice anomalies. Human review required.
---

# 行政事业单位与企业报销凭证五维内控预审与超标高风险拦截引擎

技能编号 `09_expense_reimburse_preaudit`，版本 `1.0.0`。Python 3.10+，仅用标准库。

**仅供辅助筛查，非财务终审或记账批准，不输出制度合法性审查结论。** 所有规则、等级、必备附件与金额期限均为拟议参数（`PENDING_POLICY_PARAM`），使用前由制度负责人核定。规则编号只定位程序逻辑，不代表法规条号。

## 触发场景

提交审批前核对差旅标准、采购验收和专项活动材料，或批量排查重复票、连号、跨年、超期与疑似拆分。先按同一核算范围和票号体系组批，将同一经济事项赋予相同代号，删除身份信息并使用脱敏票号。需保留重复及相邻关系。

## 从仓库根目录运行

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input vouchers.json --format json --strict-exit
python -X utf8 scripts/engine.py --input vouchers.json
```

`--demo` 与 `--input` 二选一。默认 Markdown，标准输出为 UTF-8。有效输入默认退出 0。`--strict-exit` 下 PASS 或仅 WARN 返回 0，任一 CRITICAL（含金额冲突）返回 2 并保留报告。文件、参数、JSON 或结构错误返回 1，错误写入标准错误。

## JSON 输入

完整可运行示例，金额单位为元。省略 `policy` 可使用全部拟议默认值。

```json
{
  "as_of": "2026-03-20",
  "policy": {"threshold": "1000.00", "max_age_days": 90},
  "vouchers": [
    {
      "id": "V-A", "matter": "M-A", "category": "travel",
      "amount": "800.01", "invoice_amount": "800.01",
      "invoice_no": "0100", "invoice_date": "2026-03-10",
      "attachments": ["approval", "receipt", "itinerary"],
      "tier": "A", "rank": "R1", "item": "lodging", "units": 2
    }
  ]
}
```

- 根对象必填预审日 `as_of`、非空数组 `vouchers`。日期均为有效的 `YYYY-MM-DD`，不使用系统时钟。每行代表一张单据、一张全额发票和一个费用项。拒绝未知字段、重复键和空值。
- 每行必填唯一单据代号 `id`、事项代号 `matter`（均匹配 `[A-Z][A-Z0-9-]{0,31}`）、类别 `category`、申报额 `amount`、票面额 `invoice_amount`、票号 `invoice_no`（1 至 20 位数字字符串，保留前导零）、开票日 `invoice_date`、附件 `attachments`（下表及通用代号组成的无重复字符串数组，可为空）。
- 仅差旅行另必填城市档 `tier`、职级 `rank`、费用项 `item`（下表英文名）和数量 `units`（整数 1 至 999999，住宿按人夜，伙食和交通按人天）。
- 所有金额包括门槛和单价可用十进制字符串或 JSON 数值，推荐普通十进制字符串。整数最多 12 位，小数最多 6 位，先按 Decimal ROUND_HALF_UP 舍入到分，结果须大于零。
- `policy` 可选，各键可独立省略。`threshold` 为拟议审批门槛，默认 1000 元。`max_age_days` 为拟议票龄上限，默认 90 个自然日，整数 0 至 999999。`caps` 为嵌套对象，按 `caps[tier][rank][item]` 取金额。覆盖时须提供以下完整矩阵。

### 拟议差旅单价（PENDING_POLICY_PARAM）

| tier | rank | lodging 住宿 | meal 伙食 | transport 交通 |
|---|---|---:|---:|---:|
| A | R1 | 400 | 100 | 80 |
| A | R2 | 500 | 120 | 90 |
| B | R1 | 300 | 80 | 60 |
| B | R2 | 380 | 90 | 70 |

### 拟议附件规则（PENDING_POLICY_PARAM）

全部类别缺 `approval` 审批单触发 `DOC_APPROVAL`（CRITICAL），缺 `receipt` 收据触发 `DOC_RECEIPT`（WARN）。下表专项附件缺失均为 WARN。

| category | 专项附件 | 规则编号 |
|---|---|---|
| travel 内控差旅 | itinerary 行程单 | DOC_ITINERARY |
| procurement 财经采购 | acceptance 验收单 | DOC_ACCEPTANCE |
| party 党建 | activity_plan 活动方案 | DOC_ACTIVITY_PLAN |
| union 工会 | roster 签收表 | DOC_ROSTER |
| canteen 食堂 | menu 菜单 | DOC_MENU |

### 拟议判定边界（PENDING_POLICY_PARAM）

| 规则编号 | 触发条件与边界 | 等级 |
|---|---|---|
| TRAVEL_LODGING / TRAVEL_MEAL / TRAVEL_TRANSPORT | 限额为单价乘数量，低于或等于限额超额为零，高于时记录申报额减限额 | CRITICAL |
| INV_AMOUNT | 舍入后申报额高于或低于票面额，相等通过 | CRITICAL |
| INV_FUTURE | 开票日晚于预审日，同日通过 | CRITICAL |
| INV_EXPIRED | 预审日减开票日严格大于上限，等于上限通过 | CRITICAL |
| INV_YEAR | 开票年份早于预审年份，可与超期同时命中 | WARN |
| INV_DUP | 批内票号字符串相同至少两次，全部标记 | CRITICAL |
| INV_SEQ | 批内同长度票号数值相差 1，双方提示，与输入顺序无关 | WARN |
| SPLIT | 按 matter 跨类别汇总，至少两笔各自严格低于门槛且合计达到或超过门槛，标记这些低额单。单笔等于或高于门槛不参与 | CRITICAL |

## JSON 输出

- 根对象 `skill_id`、`version`、`as_of`、`disclaimer` 为字符串。`policy` 包含 `status` 拟议标记、`threshold`、`max_age_days` 及完整 `caps`。输出金额均为两位小数字符串。
- `summary.counts` 为 PASS、WARN、CRITICAL 各自单据数（整数），`summary.level` 为最高等级，`summary.blocked` 为是否存在拦截的布尔值，`summary.travel_excess` 为逐单差旅超额之和，含重复票，未去重，不得直接用于扣款。
- `vouchers` 按输入顺序返回 `id, matter, category, amount, invoice_no, invoice_amount, invoice_date` 和整数票龄 `age_days`。`travel` 为 null 或含 `tier, rank, item, units, rate, limit, excess` 的对象，后三项依次为单价、限额、超额。
- 每行 `findings` 为对象数组，每项含字符串 `rule_id, level, detail`。无命中时数组为空且行级 `level` 为 PASS，否则取最高等级。仅 CRITICAL 令该行 `blocked` 为 true。其余单据仍须人工审批。

## 能力边界

仅检查传入字段和本批数据，不查验票据真伪、附件内容、历史报销或拆分意图。不同批次、不同事项代号及多张票分摊需人工核对。连号可能来自正常业务。拦截仅为输出标记，不连接审批系统、不写回、不维护制度版本，也不判断制度间冲突或越权。
