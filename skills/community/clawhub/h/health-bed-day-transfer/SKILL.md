---
name: health-bed-day-transfer
display_name: "住院跨科床日归属核算"
version: "1.0.0"
description: "Assign census instants to ward stays and reconcile bed-days, charges and coverage gaps."
description_zh: "对脱敏住院区间、每日盘点时点和科室日费率进行床日归属与费用核对。"
---
# 住院跨科床日归属核算

用于跨科交接复核和床日对账。仅供辅助核算，不作为最终审计或结算依据。
费率、盘点安排、舍入口径及预警规则均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "ward_rates": [
    {"ward_id": "A", "day_rate": "50"},
    {"ward_id": "B", "day_rate": 75.005}
  ],
  "census_instants": ["2026-05-02T00:00:00", "2026-05-03T00:00:00"],
  "encounters": [{
    "encounter_id": "E1",
    "admission": "2026-05-01T09:00:00",
    "discharge": "2026-05-03T12:00:00",
    "stays": [
      {"ward_id": "A", "start": "2026-05-01T09:00:00", "end": "2026-05-03T00:00:00"},
      {"ward_id": "B", "start": "2026-05-03T00:00:00", "end": "2026-05-03T12:00:00"}
    ]
  }]
}
```

示例中 A、B 各 1 床日，合计 2 床日、125.01 元，无预警。内置演示另含缺口和无盘点记录。

- `--demo` 与 `--input <path.json>` 必选其一。支持 UTF-8 BOM。
- `--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
- 成功默认退出 0。启用 `--strict-exit` 后有 CRITICAL 退出 2，仅 WARNING 或无预警退出 0。输入错误始终退出 1，错误写入标准错误。

## JSON 输入

以上对象列出全部字段，均必填。拒绝多余字段和重复键。根对象的三个数组均不能为空。字段名与字符串值均不允许 C0、DEL、C1 控制字符（U+0000–001F、U+007F–009F），包括转义后解码得到的控制字符。

- `ward_rates[]` 每科一行，唯一 `ward_id` 和非负 `day_rate`（元/床日）。接受普通 JSON 十进制数或完整匹配 `-?[0-9]+(?:\.[0-9]+)?` 的字符串。仅字符串允许整数部分有前导零。两种形式均拒绝科学计数法、非有限数和负非零值，零（含负零）统一为 `0`。拒绝布尔值。
- `census_instants[]` 为全局唯一时点字符串列表，自动排序。调用方提供每日清单，每个不同的时点独立计数，不补齐缺日，也不按日期去重。
- `encounters[]` 每行含唯一 `encounter_id`、入院 `admission`、出院 `discharge` 和可空数组 `stays`。每段含已定义的 `ward_id`、开始 `start` 和结束 `end`。
- 标识为脱敏字符串，仅限 ASCII 字母、数字、下划线及短横线，非空且区分大小写。时间统一为同一本地时区的有效 `YYYY-MM-DDTHH:MM:SS`，不接收时区后缀。

## 判定与边界

|条件|处理|
|---|---|
|入院 ≥ 出院，或停留不满足 入院 ≤ 开始 < 结束 ≤ 出院|输入错误|
|同次住院按开始排序后，下段开始 < 上段结束|重叠，输入错误，即使同科也拒绝|
|下段开始 = 上段结束|交接前归原科，交接瞬间归接收科|
|下段开始 > 上段结束|仅缺口内实际盘点触发预警|
|盘点 < 入院或盘点 ≥ 出院|忽略|
|入院 ≤ 盘点 < 出院且开始 ≤ 盘点 < 结束|该次住院给所属科加 1 床日|
|住院内盘点无匹配段|逐点 CRITICAL / UNCOVERED，不计床日和费用|
|住院内没有任何盘点|每次住院 WARNING / NO_CENSUS|

各次住院独立匹配。各科跨住院汇总床日乘原始日费率，再按 ROUND_HALF_UP 舍入至分，总额为各科舍入后之和。不按停留时长折算，不判断输入清单或实际费率是否完整合规。

运算使用 Decimal，精度为归零后最长费率系数的位数加 50 位。指数上限 `Emax` 至少扩至该精度，指数下限 `Emin` 覆盖最小费率调整指数。因此默认上限 999999 不限制整数费率，1000001 位整数也可核算。实际范围受 Python 的 `decimal.MAX_PREC`、`decimal.MAX_EMAX`、`decimal.MIN_EMIN` 及可用内存限制。

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、政策状态和辅助声明字符串。
- `assignments[]` 含 `encounter_id`、`instant`、`ward_id`。未覆盖清单 `uncovered[]` 含 `encounter_id`、`instant`。按住院标识和时点升序。
- `wards[]` 按 `ward_id` 排序，含 `ward_id`、普通十进制日费率字符串 `day_rate`（去除多余整数前导零，非零值保留小数位）、整数 `days`、两位小数金额字符串 `charge`，保留零床日科室。
- `total_days` 为已归属床日整数，`total_charge` 为两位小数金额字符串（元）。
- `alerts[]` 含字符串 `level`、`code`、`encounter_id`，仅 UNCOVERED 另含 `instant`。无预警时为空数组。

## 资源索引

- `engine.py` 命令行引擎及脱敏演示。
- `test_engine.py` 边界、输入校验、文档示例与命令行测试。
- `SKILL.md` 数据契约与使用说明。
