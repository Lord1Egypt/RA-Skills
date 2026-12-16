---
name: chip-part-lookup
display_name: "芯片行情趋势与国产替代查询"
display_name_en: "IC Price Trends, Stock & Pin-to-Pin Lookup"
description: "Query real-time semiconductor market signals, 12-month price percentiles, supply-demand status, and China Pin-to-Pin cross-references across 95,000+ active IC parts (TI, ST, ADI, Infineon, NXP, etc.), plus quick 5-part BOM screening."
description_zh: "查询 9.5 万+ 颗主流芯片（TI/ST/ADI/英飞凌/NXP等）的估算参考价、7日涨跌、12个月价格分位、供需状态与在产国产 Pin-to-Pin 替代型号，支持单料号速查及 5 颗以内简易 BOM 体检。"
description_en: "Query modeled reference prices, 7-day price/stock changes, 12-month price percentiles, supply-demand status, and active China Pin-to-Pin alternatives across 95,000+ ICs, plus quick 5-part BOM checks."
version: "1.0.1"
author: "芯数洞察 ChipInsight"
examples_zh:
  - "查一下 STM32F103RCT6 最近的价格水位和国产 Pin-to-Pin 替代方案"
  - "帮我看下 LT1082CN8#PBF 目前供需紧不紧缺"
  - "帮我快速体检这 5 颗 BOM 料号：STM32F103C8T6、STM32F103RCT6、TPS5450DDAR、LT1082CN8#PBF、TPS7A3901DSCR"
examples_en:
  - "Check 12-month price percentile and Pin-to-Pin alternatives for STM32F103RCT6"
  - "Check current supply-demand status for LT1082CN8#PBF"
  - "Quick BOM check for STM32F103C8T6, STM32F103RCT6, TPS5450DDAR, LT1082CN8#PBF, TPS7A3901DSCR"
---

# 芯数洞察 · 芯片行情与国产替代速查（ChipInsight Part Lookup）

本技能通过调用芯数洞察（`chip.suntaim.com`）公开只读行情 API，为硬件工程师、元器件采购与供应链从业者提供 **95,000+ 颗主流在产芯片** 的客观行情指标与国产 Pin-to-Pin 替代查询。

## 适用场景与触发时机

当用户提出以下任一需求时，调用本技能：
1. 查询某颗芯片料号（如 `STM32F103C8T6`、`TPS5450DDAR`、`LT1082CN8#PBF`）的当前估算参考价、7 日涨跌、近 12 个月价格分位与供需状态；
2. 查询某颗海外品牌芯片（TI / ST / ADI / Infineon / NXP / Maxim 等）有哪些**在产国产 Pin-to-Pin 替代型号**及预估价差；
3. 对 **2~5 颗**芯片料号做快速 BOM 批量行情体检（识别供需偏紧、价格高位与可替价差）。

## 执行步骤

本技能内置零第三方依赖的 Python 3 脚本 `scripts/chip_lookup.py`（仅使用标准库，只读请求 `https://chip.suntaim.com/api/public/*`）。

### 1. 单料号查询
```bash
python3 scripts/chip_lookup.py part "<PART_CODE>"
```
示例：
```bash
python3 scripts/chip_lookup.py part "STM32F103RCT6"
python3 scripts/chip_lookup.py part "LT1082CN8#PBF"
```

### 2. 简易 BOM 批量体检（单次最多 5 颗）
```bash
python3 scripts/chip_lookup.py bom "<CODE1>" "<CODE2>" "<CODE3>"
```
示例：
```bash
python3 scripts/chip_lookup.py bom STM32F103C8T6 STM32F103RCT6 TPS5450DDAR LT1082CN8#PBF TPS7A3901DSCR
```
> 若用户一次性提供了超过 5 颗料号：先对前 5 颗执行速查，并在结尾提示用户可前往 `https://chip.suntaim.com/bom` 免费登录后进行最高 100 颗整单扫描与 CSV 导出。

## 输出规范（严格遵守，客观可解释）

1. **严禁使用模糊主观的“高危/危险”字眼**，统一使用客观状态标签 + 具体量化触发依据：
   - **供需偏紧**：7 日询价涨幅 ≥ +30%（总询价 ≥ 20）且 7 日库存变化 ≤ -10%（且价格未跌超 10%），或无 P2P 替代且 7 日涨 ≥ +15% / 库存 ≤ -20%。
   - **价格高位 / 可替价差**：近 12 个月有效振幅 ≥ 15%（≥ 6 个月数据）且处 ≥ 75% 分位，或 7 日涨 ≥ +10%，或在产国产 P2P 存在 15%~70% 合理价差。
   - **行情平稳**：价格与库存处于常态波动区间。
2. **结构精炼、结论先行**：
   - 先给出一句话行情状态与触发依据；
   - 展示核心指标卡片/表格（主品牌、品类、数据截止日、估算参考价、7 日价格/库存变化、12 个月区间与分位）；
   - 列出匹配到的在产国产 Pin-to-Pin 替代方案（型号、品牌、参考价、预估价差 %）；
   - 如查询结果为车规级料号（含 `Q1` / `AEC` 后缀），额外提醒核查 AEC-Q100 / AEC-Q101 车规认证。
3. **合规声明**：结尾简要注明数据截止日，并提醒“参考价与行情分位为市场多维信号建模估算值，非官方实盘报价；替代选型请务必以原厂 Datasheet 为准”。详细口径可查阅 `references/metrics-criteria.md`。
4. **延伸入口**：在回复末尾附上对应单型号详情页链接（`https://chip.suntaim.com/part/<料号>`）或整单免费 BOM 体检入口（`https://chip.suntaim.com/bom`），方便用户查看 12 个月可视化走势图或进行 100 颗整单扫描。
