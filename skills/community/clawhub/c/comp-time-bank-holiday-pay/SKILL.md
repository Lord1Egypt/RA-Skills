---
name: comp-time-bank-holiday-pay
display_name: "员工加班调休池过期核销、夜班/轮班津贴与法定节假日 300% 强制计薪合规审计器"
version: "1.0.0"
description: "Audit overtime cash, expiring rest-day credits and shift allowances offline."
description_zh: "按员工复核加班现金、调休核销与折现、夜班及高温津贴缺口。"
---
# 加班与调休预审

适用于薪资发放前、调休到期盘点和离职结算。仅供人力资源辅助预审，不构成最终审计结论或劳动仲裁意见。
适用范围、日期属性、时薪基数、津贴资格及实际支付凭证均需人工核实。无联网日历，不判断排班合法性或计算个税。

## 使用示例

在技能目录运行，Python 3.10+，仅标准库。

```sh
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一，`--format json|md` 默认 md。
正常返回 0，指定 `--strict-exit` 且存在 CRITICAL 返回 2，仅 WARNING 仍返回 0。输入错误写 stderr，返回 1。

示例 input.json（脱敏模拟）。R 在到期日剩余 3 小时，应折现 300 元，已付 100 元。H 另缺 150 元，合计 shortfall 为 "350"，严格模式返回 2。

```json
{
  "as_of": "2026-05-01",
  "policy": {"valid_days": 30, "warn_days": 7, "cap_hours": 40, "night_rate": 30, "heat_rate": 20},
  "employees": [{
    "id": "E", "hourly_rate": 50,
    "events": [
      {"id":"R","date":"2026-04-01","kind":"rest","hours":4,"comp_hours":4,"paid":0,"cashout_paid":100},
      {"id":"L","date":"2026-04-02","kind":"leave","hours":1},
      {"id":"S","date":"2026-04-03","kind":"shift","night":true,"heat":false,"night_paid":30,"heat_paid":0},
      {"id":"H","date":"2026-05-01","kind":"holiday","hours":1,"comp_hours":1,"paid":0}
    ]
  }]
}
```

## 输入契约

UTF-8 JSON 对象，可带 BOM。禁止重复键、多余字段及空数组。除注明可选外均必填。
日期均为 YYYY-MM-DD。员工 id 全表唯一，流水 id 跨员工唯一，两组分别校验，仅限 1–64 位 ASCII 字母、数字、下划线、短横线。
数值为非负普通十进制数或相应字符串，整数最多 18 位，小数最多 2 位，负零归零。拒绝指数、布尔数值及非有限数。金额单位元。

- 根字段 as_of（审计日）、employees（员工对象数组）、可选 policy（对象）。
- policy 以下各项均可省略。全部默认值、覆盖值及到期和离职折现规则均为 **拟议 / PENDING_POLICY_PARAM**，须按适用制度确认。
  valid_days 有效天数默认 90（正整数，计算出的日期不得越界），warn_days 提前预警默认 7（整数，0 至有效天数）。
  cap_hours 余额上限默认 40 小时，night_rate 夜班、heat_rate 高温每班默认各 30、20 元，三项均为正数。
- 员工字段 id、hourly_rate（正数，全期固定）、events（流水对象数组）、可选 termination（实际离职日，不晚于审计日）。
- 流水共有 id、date、kind。按日期非降序，同日按数组顺序，不能晚于审计日或离职日。每日加班和调休时数合计最多 24。
- weekday、rest、holiday 另需 hours（正小时）、paid（该笔加班已付现金），可选 comp_hours（拟转调休，0 至 hours）、cashout_paid（截至审计日该批已付折现），均默认 0。仅实际转折现的休息日批次可填正折现款。
- leave 另需 hours（正小时），仅可用当时有效余额，透支报输入错误。期初余额为零，请带入完整历史。
- shift 每人每天最多一笔，另需 night、heat（布尔资格，可同时为真）、night_paid、heat_paid（两项实付）。按符合条件的班次计，不根据加班时数推测资格。

## 规则与边界

|条件|处理|
|---|---|
|weekday / holiday|全部小时按时薪 150% / 300% 现金计。comp_hours > 0 即 CRITICAL，足额付款也报，禁止入池|
|rest|comp_hours 等时入池，其余按 200% 现金计|
|leave|从最早有效批次逐笔扣减，可跨批次|
|到期日 = 取得日 + valid_days|当日开始即移出余额，离职日结束清算其余批次，同日到期优先，未用部分按 200% 折现|
|距到期 0 < 天数 ≤ warn_days|审计日仍有余额报 WARNING，超过窗口不报|
|入账前余额 ≤ cap_hours 且入账后超过|每次跨越上限报 WARNING，等于上限不报|
|现金、折现、津贴实付 < 应付|各行独立报 CRITICAL，等于或超过不报，多付不抵其他缺口|

Decimal 按行以数量乘单价，ROUND_HALF_UP 到分，缺口取应付减实付与零的较大值。仅核对累计付款，不判断付款日期或超付。

## 输出契约

JSON 中数值统一为普通十进制字符串，省略无效尾零。Markdown 展示中文汇总、告警、计薪明细与核销记录。

- 根对象 title、disclaimer、policy_tag、policy（完整五项）、as_of、employees、alerts、shortfall（各员工缺口合计）。
- employees 每项 id、hourly_rate、termination（无则 null）、balance（可用小时）、peak（历史峰值）、shortfall（各行 gap 合计）、lots、uses、charges。
- lots 每项 id（来源流水）、accrued、expires（取得日、到期日）、credited、remaining、cash_hours（入账、可用、转折现小时）、cashout_paid、status（open / used / expiry / termination）。
- uses 每项 event_id（请假流水）、date、credit_id（来源流水）、hours（本次核销小时）。
- charges 每项 event_id、date、kind（weekday / rest / holiday / night / heat / expiry / termination）、units（小时或班次数）、unit_price、due、paid、gap。折现行引用原批次，日期为应结算日。
- alerts 每项 employee_id、event_id、level、code、message。WARNING 有 CAP、EXPIRING。CRITICAL 有 WEEKDAY_COMP、HOLIDAY_COMP 及计薪 kind 大写加 `_SHORT`。

## 资源索引

- `engine.py` 提供 CLI、内置演示与计算函数。
- `test_engine.py` 提供标准库 unittest 回归测试。
