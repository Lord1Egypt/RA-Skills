---
name: motor-powerstage-design
displayName: 功率级选型计算
description: "L0/L1 power-stage calculations: brake resistor (with chopper turn-on voltage validation), sampling window, MOSFET voltage margin, DC bus capacitor sizing, two-phase current reconstruction (Clarke/Park). Every result cites its source; missing inputs stay UNVERIFIED."
version: 1.2.6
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

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：设置制动电阻斩波开启电压时把它调到母线电压以下（例如 48V 母线设 25V 开启），制动电阻会持续导通烧毁  
  **绕法**：脚本拒绝开启电压不高于母线电压的配置并返回 `error`；斩波开启电压必须高于正常工作母线电压且低于电容耐压（`tests/test_powerstage.py`）。
- **失效**：做 MOSFET 漏源耐压裕量核对时没给实际器件耐压（或没给实测尖峰电压），看到给了参考耐压档位就以为已经 PASS  
  **绕法**：未提供被测器件耐压时判定为 `UNVERIFIED`（缺实测尖峰同理）；参考档位只是参考不是判定结论，须补器件耐压与实测尖峰后再判。
- **失效**：母线电容纹波预算只算电容容量不算 ESR 压降，结果电容选小了纹波超标（测试验证 ESR 超预算直接失败关闭）  
  **绕法**：同时核算容性纹波与 `ESR×纹波电流` 分量：当 ESR 单独造成的纹波已超允许预算时返回 `error` 失败关闭；不给允许纹波值时保持 `UNVERIFIED` 不编判定。

## 能力边界

- **明确不做**：不做 PCB 功率回路寄生参数自动提取与电磁场仿真，不直接替代功率板原理图评审；制动电阻斩波电压设置不当导致持续导通的硬件风险不能仅靠软件提示兜底。
- **已知限制**：MOSFET 耐压未提供或缺实测尖峰电压时只给参考档位并标 UNVERIFIED；母线电容未给允许纹波时不做通过判定，ESR 超预算失败关闭；三相电流重构依赖正确的 ADC 采样窗口与零电流偏移校准。
- **证据强度**：制动电阻公式与开启电压拒绝、Vds 裕量分支、母线电容 ESR 预算与三相电流重构（KCL/Clarke/Park）经本地测试验证 [实测]；公式参考厂商应用笔记整理 [基线]，未经第三方审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/powerstage_calc.py --calc brake-resistor --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
