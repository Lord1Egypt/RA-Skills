---
name: transformer-tap-voltage
display_name: "配电分接档位电压偏差测算"
version: "1.0.0"
description: "Compare transformer taps by worst absolute voltage deviation and movement from the current position."
description_zh: "根据一次侧读数、额定变比和档位倍率逐项测算二次电压，按最大绝对相对偏差及移动档数选档。"
---
# 配电分接档位电压偏差测算

适用于已有档表和同口径电压读数的方案复核。仅作辅助测算，不作为最终审计结论或现场调档指令。
采用理想变比模型，未计负载压降、损耗或现场运行限制。档号差应能代表实际移动档数。

## 使用示例

在仓库根目录使用 Python 3.10+，将以下内容保存为 UTF-8 文件 `input.json`。

```json
{
  "primary_readings": [{"id":"A","voltage":9800},{"id":"B","voltage":10300}],
  "nominal_ratio": 25,
  "target_voltage": 400,
  "taps": [
    {"position":-1,"multiplier":"0.975"},
    {"position":0,"multiplier":1},
    {"position":1,"multiplier":"1.025"}
  ],
  "current_tap": 1,
  "warning_pct": 5
}
```

```shell
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例三档最大绝对偏差依次为 5.6410%、3.0000%、4.3902%。推荐 0 档，移动 1 档，只有 -1 档告警，退出 0。
内置演示的当前档为 0，另含零倍率档 2，暂停推荐。上面两条演示命令分别退出 2 和 0。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
输入错误写入标准错误并退出 1。有效输入默认退出 0，加 `--strict-exit` 后存在 CRITICAL 时退出 2，只有 WARNING 仍退出 0。

## JSON 输入

各对象禁止多余或重复字段。数值可用 JSON 数字或十进制字符串，允许前置负号，整数部分 1 至 24 位，若有小数则为 1 至 12 位。
禁止布尔值、空白、指数、非有限数和 null。负零归零。

|字段|类型与边界|
|---|---|
|primary_readings|必填数组，1 至 1000 项。每项含唯一字符串 id（1 至 64 个 Unicode 字母、数字、下划线或短横线，区分大小写）及非负一次电压 voltage（V）|
|nominal_ratio|必填非负数，一次侧与二次侧的额定电压比|
|target_voltage|必填正数，二次侧目标电压（V）|
|taps|必填数组，1 至 100 项。每项含唯一整数 position（可负）及非负倍率 multiplier|
|current_tap|当前整数档号，缺省触发严重提示|
|warning_pct|可选非负百分数，5 表示 5%，缺省不检查。拟议 / PENDING_POLICY_PARAM|

## 规则与边界

实际变比 R = nominal_ratio × multiplier。每次二次侧电压 U = voltage ÷ R。
偏差（%）= (U − target_voltage) ÷ target_voltage × 100。每档取所有偏差绝对值的最大值 W。
使用 Decimal 交叉相乘比较未舍入分数。仅二次电压及偏差结果以 ROUND_HALF_UP 保留四位小数。

|条件|处理|
|---|---|
|W 小于或等于阈值|无阈值告警|
|W 大于阈值|该档 WARNING / ABOVE_WARNING，仍参与比较|
|W 并列最小|优先档号与当前档之差的绝对值最小者，再取较小档号|
|额定变比或倍率为零|CRITICAL / ZERO_NOMINAL_RATIO 或 ZERO_MULTIPLIER，跳过变比为零的档|
|当前档缺失或不在档表|CRITICAL / CURRENT_TAP_ABSENT，所有移动量未知|
|任一 CRITICAL|保留可计算明细，暂停推荐|

## JSON 输出

- 根对象的 title、disclaimer、policy 为标题、辅助用途声明及“拟议 / PENDING_POLICY_PARAM”字符串。
- nominal_ratio、target_voltage、warning_pct 为去尾零的十进制字符串，未设置的 warning_pct 为 null。current_tap、recommended_tap 为整数，未提供当前档或暂停推荐时对应值为 null。
- results 按档号升序排列。每项含整数 position、十进制字符串 multiplier 和 effective_ratio、整数 movement（未知为 null）、四位小数字符串 worst_abs_pct 及数组 samples。零变比时 worst_abs_pct 为 null，samples 为空。
- samples 按读数输入顺序排列，每项含字符串 id、去尾零的 primary_voltage、四位小数的 secondary_voltage 和带方向的 deviation_pct，数值均为字符串。
- alerts 为数组，每项含字符串 level（WARNING 或 CRITICAL）、code（见上表）、message（中文提示）。无提示时为空数组。

## 资源索引

- `engine.py` 提供命令行、内置演示与报告。
- `test_engine.py` 覆盖算法边界、输入校验、文档示例与退出码。
