---
name: coil-slit-campaign
display_name: "卷材分条刀组排样测算"
version: "1.0.0"
description: "Enumerate bounded strip counts and rank feasible cuts by saleable width, internal cuts and strip IDs."
description_zh: "按卷宽、双侧修边、条宽、数量上下限及刀缝筛选最优非空排样，提示负刀缝及无解。"
---
# 卷材分条刀组排样测算

用于卷材分条前试排和余卷复核。仅作排样辅助工具，不构成最终审核或生产指令。
工艺参数与数量界限均为拟议 / PENDING_POLICY_PARAM，须由使用方确认。
每组独立求解，不模拟刀架能力、公差、跨卷库存或实际刀片安装数量。

## 使用示例

在仓库根目录使用 Python 3.10+，仅需标准库。将下方 JSON 保存为 input.json。

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "campaigns": [
    {
      "id": "C1", "coil_width": 1010, "left_trim": 5, "right_trim": 5, "kerf": "0.5",
      "strips": [
        {"id": "A", "width": 300, "min_count": 0, "max_count": 4},
        {"id": "B", "width": 195, "min_count": 0, "max_count": 5}
      ]
    }
  ]
}
```

示例净宽 1000.00，选 A、B 各 2 条，可售宽 990.00，内部 3 刀，刀缝损耗 1.50，余宽 8.50。

必选其一 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 json。
正常退出 0。指定 `--strict-exit` 且任一组有 CRITICAL 时退出 2（演示包含两种异常）。
文件、参数或输入无效时退出 1，错误写入标准错误流，无部分报告。`-h` 或 `--help` 查看帮助。

## JSON 输入

UTF-8，可带 BOM。以上字段全部必填，拒绝多余或重复键。

- 根对象 campaigns 为 1 至 100 个排样对象的数组。组 id 在批内唯一。
- 组内 coil_width 为正卷宽，left_trim、right_trim 为非负左右修边量，kerf 为每个内部间隙的刀缝宽。宽度单位均为毫米。
- strips 为 1 至 32 个条料对象的数组。条料 id 在组内唯一，width 为正条宽，min_count、max_count 为含端点的非负整数下限及上限，下限不得大于上限。
- 两类 id 均为 1 至 64 字符的字符串，限 ASCII 字母、数字、下划线、短横线及 U+4E00 至 U+9FFF，区分大小写。
- 数值接受 JSON 数字或十进制字符串，可带前导负号，整数部分 1 至 30 位，可选小数部分 1 至 12 位，仅限 ASCII 数字。整数允许零小数部分。负零归零，禁用布尔、空白、指数和非有限数。
- 枚举资源限制为全批各组 ∏(max_count − min_count + 1) 之和不超过 1000000，计入全零及剪枝前组合。

## 规则与边界

净宽为卷宽减去左右修边。枚举数量向量，总条数 N 必须大于零。
可售宽为各条宽乘所选条数之和。内部刀数为 N − 1，修边不计刀数。
占宽为可售宽加内部刀数乘 kerf，余宽为净宽减占宽。

|条件|处理|
|---|---|
|kerf < 0|NEGATIVE_KERF，跳过本组求解|
|kerf = 0 或 N = 1|刀缝损耗为零|
|占宽 < / = / > 净宽|有余量 / 恰好用尽 / 淘汰|
|无可行非空向量，包括修边过多或上限全零|NO_FEASIBLE_CUT|

先最大化可售宽，再最小化内部刀数，再取按 Unicode 码点升序展开的条料 ID 序列中字典序最小者。
所有比较均用原始精度。宽度仅在输出时独立按 ROUND_HALF_UP 保留两位，显示值相加可能有尾差。

## JSON 输出

- 根对象 title、policy、disclaimer 为标题、参数状态、辅助声明字符串。campaigns 按输入顺序返回。
- 每组含 id、available_width（修边后净宽，可负）、plan、alerts。
- plan 为异常时的 null 或对象。counts 为条料 ID 到整数条数的映射，保留零条项。strip_count、knives 为总条数及内部刀数整数。saleable_width、kerf_loss、remaining_width 分别为可售宽、刀缝损耗及余宽。所有输出宽度为两位小数字符串。
- alerts 正常为空数组，异常含一个对象，level 为 CRITICAL，code 见边界表，message 为中文说明。Markdown 展示相同结论。

## 资源索引

- `engine.py` 提供 CLI、演示、枚举及报告。
- `test_engine.py` 提供边界、示例与 CLI 回归测试。
