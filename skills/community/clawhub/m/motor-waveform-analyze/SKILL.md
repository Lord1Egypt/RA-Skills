---
displayName: 电机相电流波形判读
name: motor-waveform-analyze
description: "Quantitative phase-current waveform analysis: harmonics, THD, current-loop response, dead-time distortion and sampling-timing anomalies."
version: 1.0.1
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
- "What is the THD of this phase current, is dead-time compensation working?"
- "Are 5th/7th harmonics too large?"
- "My sampling is uneven — can this waveform still be judged?"
---



# 电机相电流波形判读

补的是 L2 测量层**有知识无工具**的缺口：技能树说 L2 是"第一道分水岭"，但此前只有示波器方法论文字，拿到波形没有量化工具。

## 30 秒上手

```bash
python scripts/waveform.py --csv 波形.csv --fundamental 50
python scripts/waveform.py --csv 三相.csv --time-col 0 --phase-cols 1 2 3 --fundamental 200 --max-harmonic 13
```

`--fundamental` = 电气频率 = 转速 rpm × 极对数 ÷ 60（**不是**机械转速）。

CSV 格式：首行表头，之后每行 `时间(s), 电流(A)`（可多列电流）。必需**等间隔采样、时间单调递增**。

## 输出与判据

| 字段 | 含义 | 来源 |
|---|---|---|
| `fundamental_peak` | 基波峰值 | 标准 DFT |
| `thd_percent` | `√(ΣIh²,h≥2)/I1 × 100%` | IEEE 519 / Hoevenaars PCIC-2003-15 |
| `dominant_harmonics` | 幅值最大的 3 个谐波次数 | 死区补偿判据：TI SLLU335 |
| `dc_offset` | 直流偏置（采样零漂） | awesome-FOC 量产一致性条目 |
| `zero_cross.max_gap_deviation_percent` | 过零间隔偏差，>10% 标 FAIL | 经验阈值 + TI SLLU335（死区未补偿过零畸变） |

**四态**：PASS / FAIL / UNVERIFIED / NA。采样率 < 2.5×最高分析谐波 → UNVERIFIED（不外推）；非等间隔 CSV 直接拒绝。

## 判据出处（联网实取，非编造）

1. **TI SLLU335**（Dead time compensation）：40 Hz 基波，未补偿时 FFT 在 160 Hz 与 220 Hz 出现谐波，补偿后谐波消失、波形更正弦。→ `https://ti.com/lit/pdf/sllu335`
2. **IEEE 519 / Hoevenaars PCIC-2003-15**：THD 公式与算例（5次30%/7次15%/11次8%/13次5% → 34.8%，RMS=105.9A）。→ `https://www.mirusinternational.com/downloads/Interpreting-IEEE-Std-519-and-Meeting-Harmonic-Limits-VFDs-PCIC-2003-15.pdf`
3. **TI SPRAD03**：50 kHz PWM、100 kHz FOC，触发到反馈捕获窗口 10 µs。→ `https://ti.com/lit/SPRAD03`
4. **awesome-FOC《调试与测量经验》第 2/4 条**：采样点放零矢量区、死区低速占比大。

## 适用边界（必须遵守）

1. **只借 IEEE 519 的 THD 公式，不套其 5%/8% 限值**——那是电网 PCC 点标准，不是电机相电流合格线。THD > 30% 标 FAIL 是经验警示，需结合示波器人工确认。
2. **不做模拟波形判读**：振铃、眼图、上升沿不在本工具范围；栅极驱动振铃用示波器 + TI 原厂方法（见 `motor-powerstage-design/references/powerstage-notes.md` Q15）。
3. **无电流探头校准信息不给绝对精度承诺**——只分析数字序列的相对关系。
4. 过零偏差 10% 阈值是经验值，不是标准限值——输出里如实标注。

## 与其他技能的关系

```
示波器抓相电流 → motor-waveform-analyze（本技能，量化判读）
                    ↓ 畸变/谐波异常
                    → motor-advanced-control --mode deadtime-comp（补偿数值）
                    → embedded-foc-diagnose 决策树 current-loop / current-sampling
                    → motor-powerstage-design（采样窗口硬件校核）
```

## 复核命令

```bash
python -m pytest -q    # 6 passed
python scripts/waveform.py --csv tests/samples/known_harmonics.csv --fundamental 50
# 合成样本手算：基波10A + 5次3A + 7次1.5A → THD=33.541%（实测 33.54%）

```

变异测试：THD 公式去根号 → 2 项测试 FAIL（112.5 vs 33.54），md5 还原。

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：对非等时间间隔采样（例如中途采集卡顿跳了时间戳）的 CSV 强行做 DFT/FFT 求 THD，得到频谱假峰  
  **绕法**：非等间隔采样会被脚本显式拒绝（退出码 1 并提示须等间隔，`test_non_uniform_sampling_rejected` 锁定）；先重采样到严格均匀时间轴或排查记录仪丢帧原因（`tests/test_waveform.py`）。
- **失效**：采样率不够覆盖最高分析谐波的 Nyquist 频率（如要分析高次谐波但采样率太低）时，看到部分输出数值以为结果有效  
  **绕法**：采样率不满足 Nyquist 判据时判定返回 `UNVERIFIED` 并写明采样率原因，绝不假报 PASS；须提高采样率或降低最高谐波次数参数。
- **失效**：计算谐波幅值与 THD 前不注意直流偏置，把直流分量或探头零漂当成低频谐波  
  **绕法**：脚本已内置直流偏置去除处理（`test_dc_offset_removed` 锁定）；测量前确认探头校零，并注意输出附带的边界声明（频谱分析不等于功率分析仪全工况计量精度认证）。

## 能力边界

- **明确不做**：只借 IEEE 519 的 THD 计算公式而不套用其电网 PCC 点 5%/8% 限值，不做模拟振铃/眼图/上升沿判读；无电流探头校准信息时不给绝对测量精度承诺，不做功率分析仪替代认证。
- **已知限制**：非等间隔采样 CSV 直接拒绝，采样率低于最高谐波 Nyquist 判 UNVERIFIED；THD > 30% 判 FAIL 为经验警示须人工复核，过零偏差 10% 阈值属经验值；只分析输入数字序列的相对关系，探头带宽限制与相位延迟会改变谐波相位结果。
- **证据强度**：DFT 幅值恢复、THD 手算、直流偏置去除、非均匀采样拒绝与低采样率 UNVERIFIED 经本地测试验证 [实测]；经验阈值已标明非标准限值，未经第三方审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/waveform.py --csv examples/a7_waveform.csv --fundamental 50 --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
