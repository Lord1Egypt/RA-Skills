---
name: weld-heat-input
display_name: "焊接多道线能量窗口核验"
version: "1.0.0"
description: "Check each weld pass against inclusive heat input limits and rank excursions."
description_zh: "根据电压、电流、焊速和效率核验多道焊接线能量，按越界量排名。"
---
# 焊接多道线能量窗口核验

适用于多道焊接参数复核。所有窗口均标记为 **拟议 / PENDING_POLICY_PARAM**。
仅作辅助核验，须人工复核，不作为最终审计或工艺放行依据。
不推断适用标准、材料条件或效率，不检查道间温度。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "min_kj_mm": "0.8",
  "max_kj_mm": "1.2",
  "passes": [
    {"id":"P1","volts":25,"amps":200,"travel_mm_min":240,"efficiency":0.8},
    {"id":"P2","volts":25,"amps":200,"travel_mm_min":400,"efficiency":0.8},
    {"id":"P3","volts":25,"amps":200,"travel_mm_min":150,"efficiency":0.8}
  ]
}
```

示例与演示结果相同。三道有效功率均为 4000 W，线能量依次为 1、0.6、1.6 kJ/mm。
P1 窗内，P3 超上限 0.4 排第 1，P2 低于下限 0.2 排第 2。上述命令依次返回 2、0、2。

--demo 与 --input <路径> 必选其一。--format 可选 json 或 md，默认 md。
有效输入默认返回 0，启用 --strict-exit 后有 CRITICAL 返回 2，其余返回 0。
参数、文件或输入无效时返回 1，错误写入标准错误流，不出部分报告。-h 或 --help 查看帮助。

## JSON 输入

示例中所有字段必填，拒绝多余字段、重复键。数值可用 JSON 数字或同形字符串，
整数部分 1 至 40 位，小数部分可选、1 至 30 位，仅 ASCII 数字，禁止多余前导零、
空白、正号、指数、非有限值和布尔值。负零按零处理。

|字段|约束|
|---|---|
|min_kj_mm / max_kj_mm|全批共用的下限和上限，单位 kJ/mm，0 ≤ 下限 ≤ 上限|
|passes|非空对象数组|
|id|批内唯一，区分大小写，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|volts / amps|电压 V、电流 A，均大于 0|
|travel_mm_min|焊速 mm/min，大于 0|
|efficiency|效率系数，大于 0 且不超过 1|

## 判定与边界

有效功率 P = volts × amps × efficiency，线能量 E = P × 60 ÷ (travel_mm_min × 1000)。
通过正分母交叉相乘比较原值。按越界量从大到小连续编号，相等时输入靠前者优先。

|条件|position|level|越界量|
|---|---|---|---|
|E < 下限|LOW|CRITICAL|下限 − E|
|下限 ≤ E ≤ 上限|IN_RANGE|OK|0|
|E > 上限|HIGH|CRITICAL|E − 上限|

## JSON 输出

- 根对象含 title（标题）、policy（窗口标记）、disclaimer（辅助声明）三个字符串，
  min_kj_mm、max_kj_mm（原精度界限字符串），pass_count、critical_count（总道数、越界道数，整数），
  passes（输入顺序的结果数组）。
- 每道含 id（原标识）、effective_w（有效功率 W）、energy_kj_mm（线能量）、
  excursion_kj_mm（越界量，后二者单位 kJ/mm）、position、level（见表）、
  rank（从 1 开始的越界名次，窗内为 null）。
- 三项计算值以十进制字符串展示，ROUND_HALF_UP 保留最多六位小数，去除小数末尾零。
  微小越界量可显示为 0，请依据 position、level 和 rank 复核。

## 资源索引

- engine.py 提供离线 CLI、演示数据和报告。
- test_engine.py 提供边界、输入校验、文档示例和 CLI 测试。
