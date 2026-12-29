---
name: seq-test-alpha-spend-guard
display_name: "序贯实验（Sequential Testing）Alpha 消耗函数（O'Brien-Fleming / Pocock）防偷看早停核验器"
version: "1.0.0"
description: "Audit two-sided group sequential Z tests, conditional power and sample extensions offline."
description_zh: "按完整观察计划计算双侧序贯边界，核验偷看早停、低条件功效及超计划扩样。"
---
# 序贯实验 Alpha 消耗与早停核验

用于在线实验、产品或临床试验的计划复核和决策回放。仅为统计核验辅助工具，非最终审计或临床决策。
所有观察计划、方法和阈值（含默认值）均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录运行，输入文件由调用方提供。Python 3.10+，仅用标准库，离线，只读。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input plan.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一。可选 `--format json|md` 默认 md。
有效报告默认退出 0，加 `--strict-exit` 时有 CRITICAL 退出 2，其余 0。参数或输入无效退出 1，错误写入标准错误。

示例 plan.json 与内置演示等价。首次观察提示 LOW_POWER，第二次仅通过固定门槛，宣告成功触发 PEEKING，严格模式退出 2。

```json
{
  "method": "obf",
  "alpha": "0.05",
  "futility_threshold": "0.2",
  "n_max": 1000,
  "looks": [
    {"id": "L1", "n": 250, "z": "0.1"},
    {"id": "L2", "n": 500, "z": "2.1", "action": "success"},
    {"id": "L3", "n": 1000}
  ]
}
```

## 输入 JSON

UTF-8 对象，拒绝重复键、未知字段、非有限值、布尔代数值及 null。
所有样本数为 1 至 1000000000 的 JSON 整数。小数可用 JSON 数或普通十进制字符串，最多 12 位小数，字符串整数部分限 1 至 12 位，负号可选。JSON 数和数值字符串均禁止科学计数法（`e` 或 `E`）。

|字段|约束|
|---|---|
|n_max|必填，原计划最大样本|
|looks|必填，完整计划数组，1 至 20 项，允许全部尚未观察|
|method|obf（默认，O'Brien-Fleming）或 pocock|
|alpha|双侧总量，闭区间 [0.001, 0.2]，默认 0.05|
|futility_threshold|条件功效阈值，闭区间 [0, 1]，默认 0.2|
|looks[].id|必填，唯一，ASCII 字母起始，仅限 ASCII 字母、数字和短横线，最多 32 字符，区分大小写。任何位置均禁止 C0、DEL 和 C1 控制字符|
|looks[].n|必填，累计样本严格递增，从零起每次新增至少 n_max 的 5%，末项等于 n_max|
|looks[].z|可选，双侧带符号统计量，闭区间 [-20, 20]。省略表示未来节点，此后均须未观察|
|looks[].action|有 z 时可填，continue（默认，仅记录）、success（宣告成功）、futility（无效早停）、extend（申请扩样）。后三种之后只能列未来节点|
|looks[].extend_to|仅 extend 时必填，拟扩至的总样本，须大于 n_max|

## 输出 JSON

- 根对象字符串 title、policy、disclaimer、method、alpha、naive_z、futility_threshold，整数 n_max，数组 looks、alerts。
- looks 每项含 id、n、z、action、extend_to（未扩样为 null），以及字符串 t、alpha_spent（累计消耗）、alpha_increment（本次新增）、critical_z（正侧临界值）。
- 另有布尔 naive_pass、sequential_pass、futility_eligible 和字符串 conditional_power。未观察时 z、action 和这四项均为 null。终点后两项功效相关值为 null。
- alerts 每项均含字符串 id、level（WARNING 或 CRITICAL）、code、message。无预警为空数组。
- 所有小数以普通十进制字符串输出。内部 Decimal 精度 40，消耗量保留计算精度，t 展示、临界 Z 和条件功效按 ROUND_HALF_UP 取 12 位小数，比较用报告中的临界值和功效。去除末尾小数零，负零归零。

## 算法与边界

设 t = n/n_max，Φ 为标准正态分布函数，q = Φ⁻¹(1−α/2)。
obf 累计消耗 A(t) = 2[1−Φ(q/√t)]，pocock 为 α ln(1+(e−1)t)，终点均为 α。

零假设下假定独立正态增量，B(t) = √t Z(t) 为标准布朗运动。
逐次对尚未越界的密度作正态卷积，求解本次首次跨越 ±√t b 的概率等于 A(t)−A(t前次)，初始消耗为零。
采用分段 16 点 Gauss-Legendre 求积和带区间保护的 Newton 法，边界为数值近似。
条件功效假设当前效应延续，终点 Z 的条件均值为 z/√t，方差为 1−t，计算落在终点双侧边界之外的概率，忽略中间停试。

|条件|处理|
|---|---|
|绝对 Z ≥ 1.96|固定双侧 5% 近似参照，独立于配置的 α|
|绝对 Z ≥ critical_z|序贯通过，等号通过|
|期中仅固定通过|success 报 CRITICAL PEEKING，其他决定报 WARNING NAIVE_ONLY|
|其余未通过序贯却宣告成功|CRITICAL INVALID_SUCCESS|
|期中未通过序贯且功效 ≤ 阈值|可无效早停，continue 报 WARNING LOW_POWER|
|不符合上述资格却无效早停|CRITICAL INVALID_FUTILITY|
|extend|CRITICAL SAMPLE_EXTENSION，须另行复核设计|

只核验所列计划，无法发现未记录的偷看或证明计划已预注册。预警表示风险，不能断定真实效应为零。
样本比例须能代表信息比例。无效界值为非约束性建议，扩样不会重算原计划。未涵盖多指标校正、SRM、固定样本量设计或安全性停试。

## 资源索引

- `engine.py` 计算、输入校验和中英文代码标识的中文报告。
- `test_engine.py` 数值、决策、异常输入、文档示例和命令行回归测试。
