---
name: greenhouse-vpd-gdd-npk-calc
display_name: "智慧温室大棚饱和水汽压差（VPD）、生长度日（GDD）与水肥一体化 NPK 配方平衡核算器"
version: "1.0.0"
description: "Audit air and leaf VPD, dew point, thermal milestones, elemental fertilizer doses, stock tanks and measured EC."
description_zh: "核算温室空气与叶片压差、露点余量、积温及五元素配方，核查母液罐共存风险与实测电导率。"
---
# 智慧温室农艺辅助核算

适用于单区传感器日志复核、每日物候跟踪和配肥试算。全部目标、阈值、里程碑与演示参数均为**拟议 / PENDING_POLICY_PARAM**。
仅供农艺辅助核算，非最终审计或施肥指令。作物阈值、盐成分与实测值须人工复核。

## 使用示例

在本技能目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
输入或参数错误写入标准错误并返回 1。成功默认返回 0，加 `--strict-exit` 时存在 CRITICAL 返回 2，仅 WARN 或无告警仍返回 0。
演示含结露、高 VPD 和同罐风险，以上命令依次返回 2、0、0。

```json
{
  "sensors": [
    {"time":"2026-04-01T09:00:00","air_c":24,"leaf_c":23,"rh_pct":65}
  ],
  "gdd": {
    "base_c":10,"cap_c":30,"flowering":14,"harvest":40,
    "days":[{"date":"2026-04-01","min_c":18,"max_c":32}]
  },
  "fertigation": {
    "target_ppm":{"N":189,"P":46,"K":213,"Ca":190,"Mg":49},
    "water_ppm":{"N":0,"P":0,"K":0,"Ca":0,"Mg":0},
    "ec":{"min":"1.6","max":"2.4","measured":"2.1"},
    "salts":[
      {"id":"CaN","tank":"A","pct":{"N":"15.5","Ca":19},"sulfate":false,"phosphate":false},
      {"id":"MKP","tank":"B","pct":{"P":23,"K":28},"sulfate":false,"phosphate":true},
      {"id":"MgS","tank":"B","pct":{"Mg":"9.8"},"sulfate":true,"phosphate":false},
      {"id":"KN","tank":"B","pct":{"N":"13.6","K":38},"sulfate":false,"phosphate":false},
      {"id":"KS","tank":"B","pct":{"K":40},"sulfate":true,"phosphate":false}
    ]
  }
}
```

示例无告警。累计 14 ℃·日，当日达到开花目标，距采收还差 26 ℃·日。按数组顺序用盐 1000、200、500、250、155 g/1000 L。

示例中的 `"rh_pct":65` 可改为 `"rh_pct":6.5e1` 或 `"rh_pct":"65"`，结果相同。`"rh_pct":"6.5e1"` 是带指数的字符串，返回 1。

## 输入约定

上例展示全部字段。除 water_ppm 和 pct 内各元素外均必填，拒绝多余字段和重复 JSON 键。
数值可用有限 JSON 数字（允许科学计数法，按 Decimal 解析后的指数判断，须 ≥ −6）或普通十进制字符串（可带负号，整数部分 1 至 8 位，小数部分可省略或为 1 至 6 位，禁止指数）。拒绝布尔值。以下数据范围为工具输入限制。

- sensors 为 1 至 10000 条记录。time 为同一时区本地时间 YYYY-MM-DDTHH:MM:SS，严格递增。air_c、leaf_c 分别为空气、叶片温度，rh_pct 相对湿度在 (0,100]，零湿度无有限露点。
- gdd 的 base_c < cap_c。days 为 1 至 10000 个连续递增自然日，date 用 YYYY-MM-DD，min_c ≤ max_c。全部温度在 [-50,70] ℃。0 < flowering < harvest ≤ 1000000，单位 ℃·日。与 sensors 独立计时。
- fertigation 的 target_ppm、water_ppm 均含 N、P、K、Ca、Mg 五项，各在 [0,10000] mg/L，省略整个 water_ppm 时原水按零计。
- salts 为 1 至 8 种候选盐。id 区分大小写且唯一，完整匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，拒绝 C0、DEL 和 C1 控制字符。tank 限 A 或 B。pct 为上述元素的质量百分数，缺项按零，各项非负，合计在 (0,100]，不可填氧化物折算值。
- sulfate、phosphate 分别用 JSON 布尔值显式标记是否含硫酸根、磷酸根。由用户核实化学形态，不根据名称或元素 P 推断。
- ec 单位 mS/cm，0 < min ≤ max ≤ 100，实测终液 measured 在 [0,100]。

## 计算规则与边界

Decimal 精度 90，输出按 ROUND_HALF_UP 保留至多 12 位小数，去末尾零并归一化负零。判定用展示舍入前的值，配量回算另见下文。

- SVP(T) = 0.61078 × exp(17.27T/(T+237.3))。实际压 e = SVP(气温) × rh_pct/100。空气和叶片 VPD 分别为相应 SVP 减 e，单位 kPa，保留负值。
- 令 γ = ln(e/0.61078)，露点 = 237.3γ/(17.27−γ)，饱和时取气温。余量 = 叶温 − 露点。按叶片 VPD 符号等价判断结露。
- 每日 GDD = max(0, (min(max_c,cap_c) + max(min_c,base_c))/2 − base_c)。只对最高温封顶、最低温托底。从首日零起累加，首次累计 ≥ 目标即记录日期。
- 每种元素满足 Σ(盐克数 × pct/100) + 原水 ppm = 目标 ppm，基准为 1000 L 终液。依次按用盐种数从少到多、输入下标组合字典序选首个独立非负精确解，最多五种非零盐。用行列式交叉相乘核验，最后相除。仅审查选中方案，不优化成本或分罐。

|拟议 / PENDING_POLICY_PARAM 条件|结果|
|---|---|
|空气或叶片 VPD < 0.4|CRITICAL AIR_LOW 或 LEAF_LOW|
|0.4 ≤ VPD ≤ 1.6|该项正常|
|VPD > 1.6|WARN AIR_HIGH 或 LEAF_HIGH|
|叶温 ≤ 露点|CRITICAL CONDENSATION|
|正用量钙源和硫酸根或磷酸根同罐|CRITICAL CA_SULFATE 或 CA_PHOSPHATE|
|无非负精确解，包括原水超标|CRITICAL MASS_CONFLICT，停止配量与分罐核查|
|显示盐重回算至 12 位仍与目标不同，或正量显示为零|CRITICAL DOSE_PRECISION|
|measured < min 或 measured > max|WARN EC_RANGE，端点正常|

## JSON 与 Markdown 输出

JSON 中全部计算数值为定点字符串，盐 ID 保留原文。Markdown 展示相同核算项目，配量表中的盐 ID 用行内代码显示。例如将上例中的 `MKP` 和 `MgS` 分别改名为 `A-_B_` 和 `A-B`，两行仍可区分，B 罐用量分别为 200 和 500 g/1000 L。

- 顶层 policy、disclaimer 为参数标识与免责声明，vpd_low_kpa、vpd_high_kpa 为阈值。alerts 为对象数组，每项含 level（WARN 或 CRITICAL）、code、message。
- sensors 数组含 time、svp_kpa（空气饱和压）、actual_kpa、air_vpd_kpa、leaf_vpd_kpa、dew_c、margin_c。
- gdd 含 base_c、cap_c、days（各含 date、gdd、cumulative）、total 和 milestones。后者含 flowering、harvest，各含 target、reached_on（日期或 null）、remaining。
- fertigation 含 target_ppm、water_ppm、ec（字段同输入）、doses（原序数组，各含 id、tank、g_per_1000l）、delivered_ppm（按展示盐重回算的五元素）。无解时后两项均为 null。

## 限制与资源索引

不预测真实开花日期，不诊断病害，不模拟溶解度、酸碱反应或离子活度。EC 仅核对实测值，无法从五元素唯一推算。示例为脱敏模拟。

- `engine.py` 提供 CLI、内置演示及计算函数。
- `test_engine.py` 提供标准库 unittest 回归测试。
- `SKILL.md` 提供参数、规则与可运行样例。
