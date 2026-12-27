---
name: motor-powerstage-design
displayName: 功率级选型计算
description: "L0/L1 power-stage calculations: brake resistor (with chopper turn-on voltage validation), sampling window, MOSFET voltage margin, DC bus capacitor sizing, two-phase current reconstruction (Clarke/Park). Every result cites its source; missing inputs stay UNVERIFIED."
version: 1.2.5
license: MIT-0
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
examples_en:
- "Size the DC bus capacitor for a 1 V ripple budget"
- "Size the brake resistor for a 48V bus"
- "What is the minimum sampling window for single-shunt?"
---



# 功率级选型计算（L0/L1）

补的是 `motor-pid-tuner` 完全不覆盖的底层——它从"已知电机参数算 PI"开始，本技能管**器件怎么选**。

**边界**：只做初选，不算保护阈值（那是 `motor-advanced-control --mode protection`），不做排障（排障不在本包范围），不给"精确设计"承诺。所有结果都要按最恶劣工况校核、用示波器确认。

## 30 秒上手

```bash
# 制动电阻：310V 母线，最大制动功率 2000W，斩波开启电压相对过压阈值下调 25V（开启 347V > 310V）

python scripts/powerstage_calc.py --calc brake-resistor --vdc 310 --pmax 2000 --chop-delta 25

# 采样窗口：四段延迟求和；不给 --window-ns（实际有效矢量窗口）只报 Tmin，结论 UNVERIFIED
python scripts/powerstage_calc.py --calc sampling-window --deadtime-ns 500 --driver-delay-ns 200 --opamp-settle-ns 800 --adc-hold-ns 300
python scripts/powerstage_calc.py --calc sampling-window --deadtime-ns 500 --driver-delay-ns 200 --opamp-settle-ns 800 --adc-hold-ns 300 --window-ns 2500   # PASS

# MOS 耐压：母线 48V + 尖峰 20V，待选器件 100V
python scripts/powerstage_calc.py --calc vds-margin --vdc 48 --spike 20 --vds 100

# 母线电容：纹波 5A、20kHz、允许纹波 1V、ESR 0.1Ω → 反推容值（不给 --dv-allow 时如实 UNVERIFIED）
python scripts/powerstage_calc.py --calc bus-cap --i-ripple 5 --freq 20000 --dv-allow 1 --esr 0.1

# 两相采样重构：ia=0、ib=1、电角度 90° → 第三相、αβ、dq；给 --ic 时做三相和零偏校验
python scripts/powerstage_calc.py --calc current-recon --ia 0 --ib 1 --theta-el 90 --ic -1
```

## 四态判据

- `PASS`：输入齐、公式适用、结果满足判据。
- `FAIL`：明确不满足（如器件耐压低于 `(Vbus+尖峰)×1.2`）。
- `UNVERIFIED`：**缺输入时不编默认值**（如母线电容缺允许纹波电压）。
- `NA`：不涉及。

## 公式与出处（全部可追溯）

| 计算 | 公式 | 来源 |
|---|---|---|
| 制动电阻 | `Rb ≈ Vdc²/Pmax` | awesome-FOC interview Q17 |
| 斩波频率 | 1~10 kHz，占空比闭环调压 | Q17 |
| 斩波开启电压 | 相对过压阈值（1.2×Vbus）下调 20~30V | Q17 + pid-tuner protection 口径 |
| 采样窗口下限 | `Tmin ≈ 死区+驱动延迟+运放建立+ADC采样保持` | 调试与测量经验 第2条 |
| MOS 耐压 | `(Vbus+尖峰)×1.2`，档位 1200/1700/3300V | Q15 |
| 电气频率 | `转速×极对数÷60`，采样取 10~20 倍起步 | 选型六步 第5步 |
| 母线电容 | `C = Ipp/(8·f·(ΔV_allow − Ipp·ESR))`；`ESR_max = ΔV_allow/Ipp` | 电容三角纹波基本式 ΔV=Ipp/(8fC) |
| 电流重构 | `ic=−ia−ib`；`iβ=(ib−ic)/√3`；`id/iq` Park 变换 | KCL + 等幅值 Clarke（2/3 系数）+ Park |

详细判据见 [references/powerstage-notes.md](references/powerstage-notes.md)。

## 三条防坑纪律

1. **功率管档位**：按母线+尖峰留裕量，"2000V"不是标准档位（Q15）。
2. **栅极电阻**：不要张嘴就"加大栅极电阻"——损耗、发热、交越风险都跟着来（Q15）。先优化回路再调阻尼。
3. **制动电阻功率**：按最恶劣工况（持续下放/反复急停）校核，不是按峰值那一下（Q17）。不接制动电阻时母线电容可能过压损坏。

## 复核命令

```bash
python -m pytest tests/test_powerstage.py -q    # 23 passed
```

两组变异测试（制动电阻公式改错、斩波电压口径回退）分别被测试抓到并 md5 还原。
