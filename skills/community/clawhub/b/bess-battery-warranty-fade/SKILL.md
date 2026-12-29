---
name: bess-battery-warranty-fade
display_name: "储能电站（BESS）电池容量衰减（SOH）、循环寿命质保违约判定与补容索赔核算器"
version: "1.0.0"
description: "Audit BESS capacity, cycle limits and efficiency. Estimate damages and rack additions."
description_zh: "对照阶梯质保曲线复核年度容量测试、运行免责风险及补容和违约金。"
---
# 储能电站电池质保复核

适用于电站及工商业储能年度验收、质保争议初筛与补容估算。
全部曲线、阈值、分级和计价规则均为 **拟议 / PENDING_POLICY_PARAM**，须逐项核对合同。
仅作辅助核算，不构成最终审计、失保或赔付认定。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为当前目录的 `case.json` 后可运行第三条命令。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。演示含正常和越限样本。

|结果|默认退出码|使用 `--strict-exit`|输出|
|---|---|---|---|
|OK 或 WARN|0|0|标准输出完整报告|
|CRITICAL|0|2|标准输出完整报告|
|年度与累计放电量冲突|1|2|标准错误输出 `[ERROR] 年度与累计放电量冲突`，无报告|
|其他参数、文件或数据错误|1|1|标准错误输出错误信息，无报告|

数据校验遇到首个错误即停止，整批不出报告。两种报告格式使用相同退出规则。

```json
{
  "curve": [
    {"through_year": 5, "through_efc": 3000, "soh_pct": 90},
    {"through_year": 10, "through_efc": 6000, "soh_pct": 80}
  ],
  "limits": {
    "min_rte_pct": 85, "max_annual_efc": 600, "max_c_rate": "0.5",
    "max_hot_hours": 100, "min_rest_soc_pct": 15, "max_rest_soc_pct": 85,
    "ld_usd_per_kwh": 120, "rack_kwh": 200
  },
  "tests": [
    {
      "id": "B", "year": 10, "nameplate_mwh": 10, "usable_mwh": "7.55",
      "annual_discharge_mwh": 6000, "lifetime_discharge_mwh": 60000,
      "rte_pct": 85, "avg_c_rate": "0.5", "hot_hours": 100,
      "rest_soc_min_pct": 15, "rest_soc_max_pct": 85
    }
  ]
}
```

本例仅触发 SOH_SHORTFALL。实测 75.500000%，保证 80%，缺口 450 kWh，估算 54000.00 美元，至少 3 架。

## 输入约束

UTF-8 JSON（可含 BOM），字段与示例完全一致，全部必填，拒绝重键和额外字段。curve、tests 均为非空数组。
字段名和字符串值禁止包含 C0、DEL、C1 控制字符，即使通过 JSON 转义写入也会拒绝。
数值非负，最多 12 位整数和 6 位小数。JSON 数字可带指数，按十进制展开后校验范围和小数位数
（保留小数末尾的零）。普通十进制字符串需匹配 `-?[0-9]{1,12}(?:\.[0-9]{1,6})?`，禁止指数和空白。
例如数字 `1e-6` 可用于平均倍率，字符串 `"1e-6"` 不可用。百分数为 0 至 100，
小时为 0 至 8784。年次为正整数。零值统一为 0。

- curve 为阶梯保证值。through_year 和 through_efc 均为正、分别严格递增，soh_pct 不递增。
- limits 中 min 和 max 分别为下限和上限，静置下限不得大于上限。
  ld_usd_per_kwh 为每缺失 kWh 的美元单价，允许为零。零单价时仍判定容量缺口并计算补容架数，档内违约金为 0.00 美元。
  rack_kwh 为单架新增可用 kWh，必须大于零。
- tests 每项为独立年度汇总。id 区分大小写且唯一，以 ASCII 字母开头，后接至多 31 个 ASCII 字母、数字、下划线或短横线。
  year 从 1 起。nameplate_mwh 为正铭牌容量，usable_mwh 为同口径实测可用容量，不得超过铭牌。
- annual_discharge_mwh 为当年单向放电量，lifetime_discharge_mwh 为投运以来累计放电量。
  任一年当年量大于累计量，或首年当年量小于累计量，均为放电量数值冲突。两者相等在各年均允许。
  rte_pct 为实测往返效率，avg_c_rate 为平均倍率，hot_hours 仅累计严格高于 35°C 的小时。
  rest_soc_min_pct 和 rest_soc_max_pct 为静置 SOC 极值，不得倒置。

## 判定与边界

年度和累计 EFC 分别以对应放电量除以铭牌 MWh。选首个年次和累计 EFC 均不超过上限的档位，
任一超过即进入后续档，不插值。实测 SOH 为可用容量除以铭牌再乘 100。所有边界按未舍入值比较，等于限值合格。

|触发条件|级别|代码|
|---|---|---|
|无适用档|CRITICAL|OUTSIDE_CURVE|
|实测 SOH < 档位 soh_pct|CRITICAL|SOH_SHORTFALL|
|rte_pct < min_rte_pct|CRITICAL|RTE_SHORTFALL|
|年度 EFC > max_annual_efc|CRITICAL|ANNUAL_EFC|
|avg_c_rate > max_c_rate|WARN|C_RATE|
|hot_hours > max_hot_hours|CRITICAL|HOT_HOURS|
|静置最低值 < min_rest_soc_pct|WARN|SOC_LOW|
|静置最高值 > max_rest_soc_pct|WARN|SOC_HIGH|

## JSON 输出

所有数值均为定点字符串。title、policy、disclaimer 为标题、拟议标识与声明，
status 为最高等级 CRITICAL、WARN 或 OK，limits、curve 回显参数。results 按输入顺序逐项包含

- id、readings（除 id 外的测试字段）、band（命中曲线对象，band.soh_pct 为保证百分比）。
- annual_efc、lifetime_efc、soh_actual_pct 展示六位小数，ROUND_HALF_UP。
- warranted_mwh 为铭牌乘保证百分比再除以 100。shortfall_kwh 为保证与实测之差取非负部分乘 1000。
- ld_usd 为缺口乘单价，ROUND_HALF_UP 至美分。augmentation_racks 为缺口除以每架可用容量后向上取整。
- alerts 为含 level、code、message 的数组，无告警为空。超出曲线时 band 和上述四个容量及索赔结果为 null，仍检查效率与运行条件。

仅按容量缺口估算，运行免责风险单列，未自动扣减。未核验原始遥测、测试温度修正、赔付上限、设备兼容性或补容后衰减。

## 资源索引

- `engine.py` 提供离线计算与中文报告。
- `test_engine.py` 提供边界、输入与命令行回归测试。
