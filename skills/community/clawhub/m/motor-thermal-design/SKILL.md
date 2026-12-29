---
displayName: 电机驱动热设计与损耗计算
name: motor-thermal-design
description: "Thermal design and loss calculation for motor drives: switching and conduction loss, thermal resistance chain and temperature rise, with TI worked examples."
version: 1.0.1
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
- "Calculate half-bridge loss at 24V 3A 20kHz"
- "Is junction temperature over limit at theta-JA 22.2?"
- "How large a heatsink do I need to hold 8 W dissipation below 100 degC?"
---



# 电机驱动热设计与损耗计算

补的是 L6 工程交付层**只有检查点、无计算工具**的缺口。公式全部来自 TI 原厂手册，且带公开算例——测试用手册的标准答案钉死，不是自己编的阈值。

## 30 秒上手

```bash
# TI DRV8962 手册公开算例：VM=24V, IL=3A, Rds=53mΩ, tD=300ns, tRF=70ns, f=20kHz

python scripts/thermal.py --calc half-bridge-loss --il 3 --rds 0.053 --vd 1 --td 300 --vm 24 --trf 70 --fpwm 20

# 总损耗 P_TOT = n×P_HB + P_Q
python scripts/thermal.py --calc total-loss --n-hb 4 --p-hb 0.614 --pq 0.096

# 结温 Tj = Ta + P_TOT×θJA
python scripts/thermal.py --calc junction-temp --p-tot 2.552 --ta 25 --theta-ja 22.2

# 反向恢复损耗（TI SLYY193 Eq.4）
python scripts/thermal.py --calc reverse-recovery --vm 24 --il 3 --trr 50 --qrr 1e-7
```

## 公式与出处（联网实取）

| 计算 | 公式 | 来源 |
|---|---|---|
| 半桥损耗 | `P_HB = Rds(on)×IL² + [(2×Vd×tD)+(VM×tRF)]×IL×fPWM` | TI DRV8962 §8.1.1.2.1 |
| 总损耗 | `P_TOT = n×P_HB + P_Q` | TI DRV8962 §8.1.1.2.1 |
| 结温 | `Tj = Ta + P_TOT×θJA` | TI DRV8962 §8.1.1.2.2 + SLVA505 |
| 反向恢复 | `E_RR = VIN×IL×tRR + VIN×QRR` | TI SLYY193 Eq.4 |

**手册公开算例**（测试钉死）：
- VM=24V, IL=3A, Rds=53mΩ, Vd=1V, tD=300ns, tRF=70ns, f=20kHz → **P_HB=0.614W**
- 4 半桥 + 静态 0.096W → **P_TOT=2.552W**
- Ta=25°C, θJA=22.2°C/W → **Tj=81.7°C**

URL：
- `https://ti.com/document-viewer/DRV8962/datasheet`
- `https://ti.com/lit/SLVA505`
- `https://ti.com/lit/SLYY193`

## 三条必须守的边界

1. **θJA 必须用户给**：强依赖 PCB 铺铜、铜厚（1.5–2oz）、热过孔、气流。**不给"标准 θJA"默认值**——手册的 22.2°C/W 是 JEDEC 标准 PCB 条件，不是你的板子。
2. **瞬态用瞬态热阻**：SLVA505 §1.5 给了 0.1s/1s/10s/DC 的 RθJA 表，稳态 θJA 不能套瞬时脉冲。
3. **结温 PASS ≠ 热设计通过**：数值判据之外还要实测热像/热电偶；反向恢复减小死区会引入直通风险（Q15）。

## 与其他技能的关系

```
motor-powerstage-design（器件初选）
        ↓
motor-thermal-design（本技能：损耗+结温）
        ↓ FAIL
        → 改散热/降频/换器件 → 重算
        → embedded-foc-diagnose 决策树 overheat / bus-braking 排障
```

## 复核命令

```bash
python -m pytest -q    # 7 passed（期望值来自 TI 手册公开算例）
```

变异测试：结温公式 `×θJA` 改成 `/θJA` → 3 项测试 FAIL，md5 还原。

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：热设计估算出的结温超过器件上限（例如算得 225°C 超过 150°C 限值）还在报告里写「温度可接受」  
  **绕法**：结温超上限判定固定返回 `FAIL`（`test_junction_temp_fail_when_over_limit` 锁定）；必须降低损耗、改善散热（降热阻）或加降额后重算（`tests/test_thermal.py`）。
- **失效**：算结温时直接套数据手册典型热阻而不交代散热条件（铜箔面积/风速/外壳安装方式），忽略热阻与温升成正比（热阻加倍温升严格加倍）  
  **绕法**：在报告中写明所用热阻对应的安装与散热测试条件；自然冷却与强迫风冷条件不同，换散热方案后按实际热阻重算，并对热阻参数做敏感性核算（`test_theta_ja_sensitivity`）。
- **失效**：只算 MOSFET 导通与开关损耗漏算体二极管反向恢复损耗（或把不同工艺管子的反向恢复电荷量级混用）  
  **绕法**：把反向恢复损耗项单独算入总损耗再核温升；反向恢复电荷参数须取自实际型号数据手册并注意单位换算。

## 能力边界

- **明确不做**：不给「标准 θJA」默认值替代具体 PCB 散热条件，不做三维热场 CFD/有限元仿真；结温数值 PASS 不等于整机热设计验收通过（还须实测热像/热电偶）。
- **已知限制**：θJA 强依赖 PCB 铺铜面积、铜厚、热过孔与气流条件，热阻取值不准会直接线性传导到结温（θJA 加倍温升加倍）；瞬态脉冲温升须用瞬态热阻曲线而非稳态 θJA；反向恢复参数随温度变化明显。
- **证据强度**：半桥损耗与结温计算经 TI 数据手册算例核对并经本地测试验证 [实测]，超温判 FAIL 与 θJA 线性关系已锁定；反向恢复减小死区引入直通风险属物理边界，未经第三方审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/thermal.py --calc half-bridge-loss --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
