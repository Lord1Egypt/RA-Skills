---
displayName: 电机相电流波形判读
name: motor-waveform-analyze
description: "Quantitative phase-current waveform analysis: harmonics, THD, current-loop response, dead-time distortion and sampling-timing anomalies."
version: 1.0.0
license: MIT-0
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
