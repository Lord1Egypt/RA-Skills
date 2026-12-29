---
name: synth-data-utility-loss-eval
display_name: "脱敏/合成测试数据统计保真度、分布失真（TVD/JSD）与相关性损毁量化评估器"
version: "1.0.1"
description: "Compare numeric marginals, categorical divergence, Pearson matrices and key integrity in two tables offline."
description_zh: "对比原始与脱敏或合成测试表，量化分布偏移、相关性损毁，检查键与范围。"
---
# 脱敏与合成测试数据效用评估

适用于脱敏回归、合成样本验收和测试数据换版。仅作数据效用评估辅助工具，不构成最终审计结论或隐私安全证明。可配合技能 102 单独检查隐私风险。

## 使用示例

Python 3.10+，仅标准库。在本目录运行。将下方 JSON 保存为 sample.json，或通过标准输入传入。

~~~bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
~~~

必选且互斥的来源为 `--demo` 或 `--input 路径`（- 表示标准输入）。`--format json|md` 默认 json。
`--strict-exit` 使含 CRITICAL 的有效报告返回 2，否则有效报告返回 0，含仅 WARNING 的报告也返回 0。
参数错误、文件错误或输入无效返回 1，错误写入标准错误。演示前两条命令分别返回 2、0。

~~~json
{
  "primary_key": "id",
  "foreign_keys": {"group": ["G1", "G2"]},
  "numeric": {"units": {"min": 0, "max": 10, "bin_width": "0.5"}},
  "categorical": ["kind"],
  "thresholds": {"mean_shift_pct": 5},
  "original": [
    {"id": "a", "group": "G1", "units": 2, "kind": "甲"},
    {"id": "b", "group": "G2", "units": 4, "kind": "乙"}
  ],
  "synthetic": [
    {"id": "c", "group": "G2", "units": 4, "kind": "乙"},
    {"id": "d", "group": "G1", "units": 2, "kind": "甲"}
  ]
}
~~~

示例返回 0，alerts 为空，units 的均值均为 3，标准差比为 1，W1、KS、TVD、JSD 均为 0。

## 输入契约

UTF-8 JSON 对象，可带 BOM。拒绝重复字段、未知字段、空表和缺列。仅 foreign_keys、thresholds 可省略。

|字段|约束|
|---|---|
|original、synthetic|各为非空对象数组，每行字段恰为全部已声明列。按表独立统计，行数与主键集合可不同|
|primary_key|单列名，值为表内唯一标签，重复即输入错误|
|numeric|列名到 {min,max,bin_width} 的映射。min ≤ max，bin_width > 0，两表共用|
|categorical|类别列名数组。与 numeric 至少一方非空|
|foreign_keys|外键列名到非空、无重复的父键标签数组的映射，默认 {}，两表共用|
|thresholds|下表同名数值的部分覆盖，默认 {}|

所有列名全局互异，首字符为 ASCII 字母、下划线或 U+4E00 至 U+9FFF 汉字，后续为 Unicode 字母数字或下划线，总长 ≤ 64。
主键、外键与类别值均为 1 至 128 字符的可打印字符串，无首尾空白，按原文精确比较。列名与标签均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的控制字符。
数值为 JSON 数或十进制字符串，均拒绝科学计数法（e 或 E）、布尔、非有限值和 null。
仅允许可选负号、1 至 16 位 ASCII 整数及可选的 1 至 12 位小数。JSON 数遵守 JSON 前导零限制。绝对值 ≤ 10^15，负零归零。

## 计算与边界

全部默认及覆盖阈值、配置域界均为**拟议 / PENDING_POLICY_PARAM**。阈值非负，任何检查值严格大于阈值为 CRITICAL，小于或等于均通过。

|thresholds 键|默认|检查值|
|---|---:|---|
|mean_shift_pct|10|均值漂移百分数的绝对值，10 代表 10%|
|std_ratio_delta|0.2|标准差比与 1 的绝对差|
|quantile_drift|5|三个分位漂移绝对值的最大值，原列单位|
|wasserstein|5|分箱 W1，原列单位|
|ks|0.2|分箱 KS，阈值 ≤ 1|
|tvd|0.2|总变差距离，阈值 ≤ 1|
|jsd|0.1|以 2 为底的散度，阈值 ≤ 1|
|max_drift|0.3|最大相关系数绝对差，阈值 ≤ 2，精确等于 0.3 时通过默认阈值|

- 均值漂移为 100 ×（合成均值 − 原均值）/ |原均值|。标准差用总体分母 n，比值为合成除以原始。原均值或原标准差为零时对应相对指标为 null，分别报 ZERO_MEAN、ZERO_STD 警告，跳过该项阈值。
- P10、P50、P90 在排序后从零起的 (n−1)p 位置线性插值，漂移为合成减原始。
- 箱号为 floor((值−min)/bin_width)，左闭右开，含越界数据，不裁剪。KS 为各箱累计概率差绝对值的最大值，W1 为这些绝对值之和乘箱宽，包含空箱。箱内差异可能被掩盖。
- 类别取并集，TVD = Σ|p−q|/2。令 m=(p+q)/2，JSD = Σ[p ln(p/m)+q ln(q/m)]/(2 ln 2)，零概率项贡献零，范围 [0,1]。按两表频率对分组、排序后累加，同时重命名类别不影响散度。TVD 恰为 0.2、JSD 恰为 0.1 时均通过默认阈值。类别缺失或新增分别报 MISSING、INVENTED 警告。
- 令 C 为两列中心化乘积和，Vx、Vy 为各列中心化平方和。Pearson 系数先算 C²/(Vx × Vy)，开根后恢复 C 的符号。全表每行等倍复制并赋予唯一主键时，相关系数不变，可比单元漂移为 0，max_drift 阈值为 0 时也通过该项。常量涉及的单元为 null，仅一侧常量报 VARIANCE_CHANGE 严重风险。仅对双方可比单元计算差的平方和开根及最大绝对差，包含对角和两个三角。无可比单元时二者为 null。
- 对每对可比系数 r、s，保留精确分数 `r×|r| = P/H`、`s×|s| = Q/H`，其中 H 为正的公分母。令 t 为 max_drift 阈值，`L = |P| + |Q| − t²H`。当且仅当 `L×|L| > 4PQ` 时，该单元的绝对漂移超过 t。判定采用 1024 位 Decimal 上下文做精确乘减，不依赖开根、输出舍入或容差。任一单元超限只报一次 MAX_DRIFT。例如 214/570 与 43/570 的差恰为 0.3，默认通过。
- 两表逐行检查。超出闭区间报 DOMAIN，父键集合中不存在报 FOREIGN_KEY，均为 CRITICAL。行号从 1 开始。阈值告警代码为阈值键的大写形式。

## JSON 输出

- title、policy、disclaimer 为标题、拟议标记和辅助工具声明。thresholds 为完整生效阈值，domains 为 numeric 配置，primary_key 为主键列名，foreign_keys 为外键列名数组。
- original_rows、synthetic_rows 为行数。numeric 按列输出 mean_original、mean_synthetic、mean_shift_pct、std_original、std_synthetic、std_ratio、quantile_drift（p10、p50、p90）、wasserstein、ks。
- categorical 按列输出 tvd、jsd、missing、invented，后两项为按 Unicode 排序的标签数组。Markdown 仅展示类别变动数量。
- correlation 包含 original、synthetic（行列名两层映射）、compared_cells（可比单元数）、frobenius、max_drift。
- alerts 为 {level,code,message} 数组，level 为 WARNING 或 CRITICAL。无告警为 []。
- 计数为整数，计算值及数值配置为定点字符串或上述 null。Decimal 默认上下文为 128 位有效数字，ROUND_HALF_UP。ln 和 sqrt 使用标准库自身的正确舍入。JSD 对数求和与归一化使用 256 位，回到 128 位后判定阈值。
- Pearson 系数、漂移和 Frobenius 范数使用 256 位有效数字计算，完成后分别舍入到 128 位输出。同号非零系数的绝对漂移按 `|P−Q|/(H×|r+s|)` 计算，分子精确求差，其他情况取 `|r−s|`。用输出矩阵重新相减可能有末位差异。
- Markdown 展示的统计指标最多保留 12 位有效数字，阈值和范围配置保留原数值精度。接近阈值时，显示值可能相同，判定以 alerts 为准。Markdown 中列名的下划线用反斜杠转义，JSON 保留原列名。

## 限制与资源索引

仅支持完整表和单列键，外键依赖调用方提供的父键集合。全表驻内存，相关矩阵计算量随数值列数平方增长。仅输入脱敏标签，JSON 会列出变化的类别。分布相近不能保证下游任务性能。

- `engine.py` 计算、校验与报告入口
- `test_engine.py` 单元和命令行测试，可运行 `python -X utf8 -m unittest discover -s . -p "test_*.py" -v`
