---
name: port-container-demurrage-calc
display_name: "港口/堆场集装箱滞港费（Demurrage）、滞箱费（Detention）阶梯计费与靠泊周转审计器"
version: "1.0.0"
description: "Calculate progressive split or combined container charges, reconcile invoices and check berth KPIs offline."
description_zh: "按箱型复算阶梯费用、冷藏插电费和停钟减免，预警临期箱、超收及靠泊绩效偏差。"
---
# 港口与堆场费用复核

适用于提箱调度、还空跟踪、账单争议初筛和单船靠泊复盘。
所有费率、计日口径、阈值及示例均为**拟议 / PENDING_POLICY_PARAM**。
本辅助工具仅供测算，不构成最终审计结论。请复核合同、停钟凭证及账单。

## 使用示例

在本目录运行 Python 3.10+，将下方 JSON 保存为 UTF-8 的 `input.json`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。`--format` 可选 json（默认）或 md。
输入或参数错误返回 1。成功默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，否则返回 0。
演示含严重预警。以下示例返回 0，收费 6 日，合计 575.00 USD，差额 0.01。

```json
{
  "as_of": "2026-06-12",
  "tariffs": {
    "20GP": {
      "combined": {
        "free_days": 5, "basis": "calendar",
        "slabs": [{"through": 5, "daily": 85}, {"through": null, "daily": 150}]
      }
    }
  },
  "containers": [
    {"id": "BOX-A", "type": "20GP", "mode": "combined",
     "discharge": "2026-06-01", "gate_out": "2026-06-08",
     "empty_return": "2026-06-12", "invoice": "575.01"}
  ],
  "berth": {"arrival": "2026-06-01T08:00", "departure": "2026-06-01T18:00",
            "moves": 300, "min_mph": 30, "max_hours": 10}
}
```

## JSON 输入

对象拒绝重复键、多余键和缺失必填项。数值可用十进制数或数字字符串，非负，整数部分最多 12 位，
小数最多 2 位，禁布尔、指数、空白、非有限数，负零归零。日期为 YYYY-MM-DD，统一当地日历。
金额统一 USD，天数和吊次为整数。

- 根对象必填 `as_of` 快照日、`tariffs` 箱型费表对象、`containers` 非空数组，可选 `berth`。
- 费表键为 20GP、40GP、40HQ、Reefer、DG。每型提供 `combined` 或成对的
  `demurrage`、`detention`，也可同时提供。仅 Reefer 必填 `plug_daily` 每日插电及监控合价。
- 各阶段费表必填 `free_days` 免费日数、`basis`（calendar 自然日或 working 周一至周五）、
  `slabs` 非空数组。每档必填 `through`（从首个收费日起累计的含当日上限，正整数严格递增，
  最后一档且仅该档为 null）和 `daily` 日价。
- 每箱必填 `id`（区分大小写且唯一，1–32 位 ASCII 字母、数字、下划线或短横线，首位字母或数字）、
  `type` 对应费表键、`mode`（split 分段或 combined 合并）、`discharge` 卸船日。
  可选 `gate_out` 出闸日、`empty_return` 还空日（须已出闸）、`invoice` 同期含插电账单、
  `stops` 停钟数组（默认空）。卸船 ≤ 出闸 ≤ 还空 ≤ 快照，未发生的事件省略，单箱累计最多 3660 日。
- 每次停钟必填 `start`、`end`、`reason`（force_majeure 不可抗力或 port_congestion 拥堵）。
  区间必须非空、互不重叠且完全位于该箱累计期内。
- `berth` 必填 `arrival`、`departure`（YYYY-MM-DDTHH:MM，离泊晚于靠泊）、
  `moves` 总吊次、`min_mph` 最低每小时吊次、`max_hours` 最长靠泊小时，两阈值须为正。
  单船独立核算，不按箱快照截断。

## 规则与边界

所有日期区间含起不含止，缺失终点以快照日代替。split 卸船至出闸计滞港，出闸至还空计滞箱，
分别重置免期和阶梯。combined 卸船至还空共用一套免期和阶梯。仅在港期间逐自然日计冷藏费。
停钟日跳过免费和收费时钟，冷藏费照计。免期用尽后次日起按自然日累进，零免期从首日收费。
不推断节假日、调休、停钟资格、时区、税费或币种换算。临期按剩余免费配额判断。

|条件|结果|
|---|---|
|示例第 1–5 / 6–10 / 11 日起|免费 / 每日 85 / 每日 150|
|未还箱当前阶段余额 ≤ 2 日（含逾期） / > 2 日|CRITICAL FREE_TIME_LOW / 无|
|账单减合计 > 0.01 / ≤ 0.01|CRITICAL OVERCHARGE / 无|
|有停钟记录，即使减免为零|WARNING CLOCK_STOP|
|吊次 ÷ 靠泊小时 < min_mph / ≥ min_mph|WARNING LOW_MPH / 达标|
|靠泊小时 > max_hours / ≤ max_hours|WARNING BERTH_DELAY / 达标|

## JSON 输出

数值均为定点字符串，金额、小时、效率保留两位，ROUND_HALF_UP，达标判断使用舍入前值。

- 根对象含 `title, policy, disclaimer, as_of, containers, total, live_total, berth, alerts`。
  total 为全队累计，live_total 为未还箱累计（含已结束阶段）。未提供靠泊数据时 berth 为 null。
- containers 各项含 `id, type, mode, live, phases, stops, credit, plug_days, plug_fee, total, invoice, delta`。
  live 为未还箱布尔值，stops 回显停钟，credit 为不停钟与停钟后费用之差，已在合计中扣除。
  plug_days、plug_fee 为插电日数和费用，total 含插电，缺账单时 invoice、delta 均为 null。
- phases 各项含 `kind, start, end, live, basis, free_days, free_left, stopped_days, charged_days, bands, amount`，
  依次为阶段费表名、起止日、是否进行中、免期口径、免费额度、余额、停钟日、收费日、实际用档和阶段费。
  bands 各项含 `days, daily, fee`（本档天数、日价、小计）。
- berth 含 `moves, hours, max_hours, mph, min_mph, speed_ok, time_ok`，末两项为效率、时长达标布尔值。
- alerts 各项含 `id, level, code`，船舶预警 id 为 null，级别和代码见边界表。

## 资源索引

- `engine.py` 离线命令行引擎及内置脱敏场景
- `test_engine.py` 边界、校验及命令行回归测试
