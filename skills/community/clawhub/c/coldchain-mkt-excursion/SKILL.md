---
name: coldchain-mkt-excursion
display_name: "医药/食品冷链温湿度超温偏移、平均动力学温度（MKT）与剩余货架期安全审计器"
version: "1.0.0"
description: "Audit one UTC logger series for exposure, MKT, data gaps and equivalent thermal age."
description_zh: "复核医药、生物制品和食品的温湿度偏移、冻结风险、缺测与剩余稳定性预算。"
---
# 冷链偏移与稳定性复核

适用于收货复核、运输异常调查或冷冻储存记录检查。一次只处理一个产品的一条记录序列。
仅供 QA 辅助复核，不构成 GMP/GSP 正式放行、最终审计或有效期认定。
所有策略参数（包括活化能、Q10、偏移上限和示例值）均为 **拟议 / PENDING_POLICY_PARAM**，须由使用方按产品稳定性资料确认。

## 使用示例

Python 3.10+，在技能目录运行。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md。
报告写入 stdout。策略冲突及输入错误仅向 stderr 写入错误信息，不生成报告。

|情形|默认退出码|使用 `--strict-exit`|
|---|---:|---:|
|OK 或 WARNING|0|0|
|CRITICAL|0|2|
|各字段合法，但不满足 min_c ≤ reference_c ≤ max_c、min_rh ≤ max_rh 或 run_cap_s ≤ total_cap_s 中任一条件|1|2|
|命令行参数、文件读取、JSON、字段类型或范围、读数 ID 或时间顺序错误|1|1|

先验证字段与读数，再检查策略间的冲突。两种报告格式使用相同的判定和退出码。
内置演示含正常、告警、冻敏越界和缺测。下例为 WARNING，超温 300 秒，等效消耗 600 秒，余额 3000 秒。

```json
{
  "policy": {
    "min_c": 2, "max_c": 8, "freeze_c": 0, "freeze_sensitive": true,
    "min_rh": 35, "max_rh": 75, "mkt_limit_c": 12,
    "activation_j_mol": 83144, "reference_c": 5, "model": "Q10", "q10": 2,
    "gap_limit_s": 600, "total_cap_s": 900, "run_cap_s": 600, "budget_s": 3600
  },
  "readings": [
    {"id": "A", "at": "2026-01-01T00:00:00Z", "temp_c": 5, "rh": 50},
    {"id": "B", "at": "2026-01-01T00:05:00Z", "temp_c": 15, "rh": 50},
    {"id": "C", "at": "2026-01-01T00:10:00Z", "temp_c": 5, "rh": 50}
  ]
}
```

## 输入约定

UTF-8 JSON 对象（允许文件开头有 BOM），字段如上，全部必填，拒绝多余和重复键。
键名与字符串值均不得含 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码得到的字符。
数值可用有限 JSON 数字（允许指数写法，如 `2e0`）或普通十进制字符串（须完整匹配 `-?[0-9]+(?:\.[0-9]+)?`，禁止指数写法）。
按 Decimal 解析后最多 6 位小数，保留尾随零计位，布尔值不可代替数值。以下范围均含端点。

|位置和字段|类型、单位及约束|
|---|---|
|readings|至少两项的对象数组，按 at 严格递增|
|id / at|唯一字符串 ID，首位英文字母，其后至多 39 个英文字母、数字、下划线或短横线。时间字符串为 UTC 整秒 YYYY-MM-DDTHH:MM:SSZ|
|temp_c / rh|温度 −200 至 150 °C，湿度 0 至 100 %RH|
|policy.min_c / max_c / reference_c|所有温度字段同 temp_c 范围，下限 ≤ 热龄参考温度 ≤ 上限|
|freeze_c / freeze_sensitive|独立冻结线 °C，是否冻敏为 JSON 布尔值|
|min_rh / max_rh|湿度上下限同 rh 范围，下限 ≤ 上限|
|mkt_limit_c / activation_j_mol|MKT 上限 °C，活化能 1 至 500000 J/mol|
|model / q10|热龄模型字符串 Q10 或 Arrhenius，q10 为 1 至 10，两个模型均须提供|
|gap_limit_s|允许的最大相邻间隔 1 至 86400 秒|
|run_cap_s / total_cap_s / budget_s|连续上限 ≤ 累计上限，初始剩余预算以参考温度等效秒表示，三者均为 0 至 1000000000000 秒|

## 判定与边界

|条件|结果|
|---|---|
|温度或湿度低于下限、高于上限|对应 COLD、HOT、DRY、WET 为 WARNING，等于边界正常|
|温度 < freeze_c|FREEZE，冻敏为 CRITICAL，否则 WARNING，等于不触发|
|相邻间隔 > gap_limit_s|GAP 为 WARNING，整段未知并中断连续计时，等于仍有效|
|高温或低温分别累计 > total_cap_s 或连续 > run_cap_s|HOT_TOTAL、COLD_TOTAL、HOT_RUN、COLD_RUN 为 CRITICAL，等于不升级|
|MKT > mkt_limit_c|MKT 为 CRITICAL，等于不触发|
|预算余额 ≤ 0|BUDGET 为 CRITICAL，正值不触发|

以左端读数覆盖至下一点的半开区间，末点只参加点判定和 MKT。每个越界点都会提示。
冻结与低温可能重叠，不能相加。湿度与冻结本身不重复扣减热龄。
缺测段不计驻留或热龄，余额可能高估，须另行调查。记录稀疏或采样不均时等权 MKT 不能代表时间加权结果。

- T 为 °C 加 273.15，A = activation_j_mol / 8.314462618。全部 n 个点等权，
  MKT（°C）= −A / ln(Σ exp(−A/T) / n) − 273.15。恒温直接取原值。
- 仅储温带外有效区间按秒长乘倍率累加，参考温度为 Tr（K）。Q10 倍率为 q10^((T−Tr)/10)，
  Arrhenius 倍率为 exp(A × (T−Tr)/(Tr × T))。低温倍率可小于 1，冻敏风险独立判断。
- 预算减去累计等效热龄得到有符号余额。未模拟正常储存老化、湿度损伤或冻融失活，不能据此延长货架期。
- Decimal 工作精度为 60 位有效数字，上下文舍入模式为 ROUND_HALF_UP。Q10 区间计算和累加使用 80 位有效数字，
  汇总后回到 60 位再扣减预算。负指数直接用秒数除以对应正幂，例如 300 秒、q10 为 3、温差为 −10 °C 时，
  消耗为 300 ÷ 3 = 100 秒。预算恰为 100 秒时余额为 0，触发 BUDGET。
- Markdown 的 MKT、消耗和余额按 ROUND_HALF_UP 最多显示六位小数，整数位按数值大小保留。
  判定使用显示舍入前的值，极小的正余额可能显示为 0，此时不触发 BUDGET，可查看 JSON 定点值核对。

## JSON 输出

|字段|含义|
|---|---|
|title / policy_status / disclaimer|标题、拟议标记、辅助工具声明，均为字符串|
|policy|完整回显上述策略，所有十进制量均转普通定点字符串，模型和布尔类型保持不变|
|status / sample_count|最高级别 OK、WARNING 或 CRITICAL，读数数量为整数|
|observed_s / unknown_s|有效、未知秒数|
|gaps|对象数组，每项 start_id、end_id 为起止 ID，seconds 为整段秒数|
|dwell|hot、cold、freeze、dry、wet 五个对象，各含 total_s 累计秒及 longest_s 最长连续秒|
|mkt_c / consumed_s / balance_s|MKT 摄氏度、消耗及剩余等效秒，负余额表示超支|
|alerts|对象数组，各项 level 为 WARNING 或 CRITICAL，code 见边界表，message 为中文说明|

除 sample_count 外输出数值均为定点字符串，零统一为 "0"。无事件时对应数组为空。

## 资源索引

- `engine.py` 提供离线计算、内置演示和报告。
- `test_engine.py` 提供单元、文档示例及 CLI 回归测试。
