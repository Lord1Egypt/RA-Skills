---
name: packaging-diecut-nest-cost
display_name: "印刷包装纸箱/彩盒刀模拼版（Nesting）废边损耗率、纸张克重与油墨覆膜报价核算器"
version: "1.0.0"
description: "Compare grain-aware rectangular layouts and quote five print runs with setup and margin checks."
description_zh: "比选纸张规格与刀模拼向，核算废边、瓦楞克重、印后成本和分档毛利。"
---
# 使用示例

适用于矩形展开坯料排版、纸张采购估算与报价复核。在本目录执行，默认输出中文 Markdown。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input order.json --format json --strict-exit
```

以下为完整 order.json。预期 S1 横条混拼 3 件，500 件含调机共 177 张，总成本 288.5 元，建议单价 0.721250 元，核验价 0.75 元。

```json
{
  "blank": {"w": 600, "h": 400, "grain": "any", "bleed": 0, "gutter": 0, "margin": 0, "gripper": 0},
  "sheets": [{"id": "S1", "w": 1000, "h": 1000, "grain": "h"}],
  "costs": {
    "gsm": 250, "paper_kg": 4, "ink_m2": "0.4", "coverage_pct": 50,
    "laminate_m2": "0.2", "varnish_m2": 0, "die_m2": "0.1",
    "plate": 10, "mold": 13, "makeready": 10
  },
  "offers": {"500": "0.75"},
  "policy": {"warn_pct": 30, "critical_pct": 45, "min_margin_pct": 15, "target_pct": 20}
}
```

`--demo` 与 `--input <path.json>` 必选其一，`--format json|md` 与 `--strict-exit` 可选。
输入无效返回 1，错误写入 stderr。成功默认返回 0，严格模式有 CRITICAL 才返回 2（演示为 2，示例为 0）。

## 输入约定

UTF-8 JSON 对象，拒绝重复键、未知字段和布尔数值。数值可用普通十进制数或字符串，整数部分 1–7 位，小数至多 6 位，默认范围 [0,1000000]，不接受指数。金额为元，百分数用 0–100。

- 必填 blank。w、h 为净坯宽高，grain 为要求顺纸纹的坯料轴 w 或 h，any 为不限。bleed 为单边出血，gutter 为出血外间距，margin 为四边各自留量，gripper 为高度方向额外单边咬口。所有尺寸单位 mm，宽高 [1,10000]，留量等 [0,10000]。
- 必填 sheets，1–32 个对象。每项必填 id（区分大小写且唯一，英文字母开头，后接至多 31 个英文字母、数字、下划线或短横线）、原纸 w、h（同上）、grain（w 或 h）。
- 必填 costs。gsm 为正的平纸层合计克重 g/m²，paper_kg 为正的统一公斤价。ink_m2 为满版墨价，coverage_pct 为覆盖百分数，laminate_m2、varnish_m2、die_m2 为覆膜、光油、模切单价，均按平方米，未用工序填 0。plate、mold 为每批固定制版费、刀模费，makeready 为每批额外调机张数（整数）。
- costs 可选 flute 默认 none，此时 medium_gsm 默认且只能为 0，factor 默认且只能为 1。A/B/C/E 楞须给正的芯纸克重 medium_gsm，展开系数 factor 可填 [1,3]，对应拟议默认值 1.53/1.35/1.43/1.27。
- 可选 offers 为正单价对象，键仅可为 "500"、"1000"、"5000"、"10000"、"50000" 的任意子集。
- 可选 policy 的四个百分数字段均可单独覆盖，默认值见示例。warn_pct < critical_pct，target_pct < 100。全部阈值与默认系数均为拟议 / PENDING_POLICY_PARAM，须按实际工艺和合同复核。

## 确定性规则与边界

可用宽高扣双边留量，高再扣咬口。每个坯料两轴各加两倍出血，同行或同列相邻才加间距。
要求纹向与原纸轴相同仅用 0°，不同仅用 90°，不限时枚举整齐网格与两种方向的平行混合条带。
逐一固定正向条数，再填满转向条。拼数最大者优先，同分依次取 0°、90°、横条混拼、竖条混拼，混拼再取较少正向条。
利用率为拼数乘净坯面积除原纸面积，废边率为其补数，不含调机与尾张空位。

综合克重 = gsm + medium_gsm × factor。单张 kg = 原纸平方米 × 综合克重 ÷ 1000。
纸费按重量，墨费按整张面积乘覆盖比例及墨价，其余工序按整张面积。调机和尾张均全额计费。
各档张数为件数除拼数向上取整再加调机。总成本为张数乘单张成本再加两项固定费，逐档选最低总成本，同价取字典序最小 id。
建议价为单位成本除以 (1 − 目标毛利比例)，核验价优先用 offers，缺省取六位建议价。毛利率按（销售额 − 总成本）除销售额。
阈值比较用未舍入面积或金额交叉相乘。

|条件|结果|
|---|---|
|任一可拼候选废边 ≤ warn_pct|无废边提示|
|warn_pct < 废边 ≤ critical_pct|WARN TRIM_WASTE|
|废边 > critical_pct，包括未选候选|CRITICAL TRIM_WASTE|
|单纸放不下 / 全部放不下|逐纸 WARN NO_FIT / 另报 CRITICAL NO_LAYOUT，报价为空|
|毛利率 < min_margin_pct 或建议价作为核验价舍入为零|CRITICAL LOW_MARGIN，等于底线通过|

## JSON 输出

计数与角度为整数，其他数值为定点字符串。百分比结果与单件金额按 ROUND_HALF_UP 保留六位，整批金额和单张数据保留精确值。

- 顶层 title、disclaimer、policy_tag、policy（生效的四项参数）、flute、factor、effective_gsm、layouts、quotes、alerts。
- layouts 每项 id、layout（0、90、mixed、no_fit 字符串）、n_up、strips（每项 angle 角度、count 条数、per_strip 每条件数）、area_m2、kg、costs（paper、ink、laminate、varnish、die）、sheet_cost。可拼时另有 axis（rows 或 columns）、util_pct、waste_pct。
- quotes 每项 qty、id、sheets、setup_unit（单件固定费）、total、unit_cost、suggested、unit_quote、margin_pct（核验价为零时 null）。
- alerts 每项 level、code，除 NO_LAYOUT 外均有 id，LOW_MARGIN 另有 qty。

仅作拼版与核价辅助工具，不构成最终审计或生产放行依据。仅优化上述矩形条带族，不处理异形咬合、设备适配、多楞叠层、税运费或库存限制。

## 资源索引

- `engine.py` 提供计算、演示与两种报告。
- `test_engine.py` 包含边界、命令行和文档示例回归测试。
