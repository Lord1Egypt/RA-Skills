---
displayName: 电机驱动热设计与损耗计算
name: motor-thermal-design
description: "Thermal design and loss calculation for motor drives: switching and conduction loss, thermal resistance chain and temperature rise, with TI worked examples."
version: 1.0.0
license: MIT-0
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
