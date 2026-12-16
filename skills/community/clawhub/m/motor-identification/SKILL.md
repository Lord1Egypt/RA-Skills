---
displayName: 电机参数辨识与验证
name: motor-identification
description: "Parameter identification from measurements: DC method for Rs with copper temperature correction, AC injection for Ld/Lq, back-EMF for flux linkage, accel/decel for inertia."
version: 1.2.1
license: MIT-0
examples_en:
- "Compute phase resistance from a DC injection"
- "Look up 2207 motor parameters"
- "Check parameter sanity"
---



# 电机参数辨识与验证

从 `motor-pid-tuner` v1.3.0 拆出的能力模块（2026-12-09），预设库/灵敏度/温补/校验的函数原样抽取。**v1.2.0 补齐真·辨识计算**：此前四个模式没有一个做"测量值 → 参数"，专家人设却声称提供离线注入/在线 RLS 辨识——声明与工具的缺口在本版本闭合，`scripts/identify_calc.py` 每项输出带 source。

## 30 秒上手

```bash
python scripts/identify.py --mode preset --preset-name 2207-1500KV
python scripts/identify.py --mode sensitivity --rs 0.052 --ls 8.5e-6 --j 0.001 --kt 0.0065 --bw 1000
python scripts/identify.py --mode tempcomp --rs 0.052 --ls 8.5e-6 --psi-f 0.000619 --bw 1000
python scripts/identify.py --mode validate --rs 0.052 --ls 8.5e-6 --j 0.001 --kt 0.0065 --bw 1000
# 真·辨识：由测量值算参数

python scripts/identify.py --mode rs-measure --v-dc 2 --i-dc 5 --conn y --temp-c 60
python scripts/identify.py --mode ls-measure --v-rms 2 --i-rms 1 --f-hz 1000 --rs 0.5
python scripts/identify.py --mode flux-measure --v-line-pp 1 --t-elec 0.001
python scripts/identify.py --mode inertia-measure --kt 0.0065 --current 2 --rpm-change 1000 --time-s 0.5 --friction-torque 0.001
python scripts/identify.py --mode rls --ts 50e-6 --memory-s 0.5
```

## 模式

| 模式 | 功能 |
|---|---|
| `preset` | 内置 10 款电机参数（2207/2804/5010/6354/8318/GBM2804/B5045/4250/2306/AK80-9） |
| `sensitivity` | 参数灵敏度（默认 Rs 温升 30% 对带宽/裕度的影响） |
| `tempcomp` | 温度补偿（Rs、磁链温漂，按磁钢类型） |
| `validate` | 参数合理性 sanity check |
| `rs-measure` | 直流法测 Rs：R_term=V/I；Y 接 ÷2、Δ 接 ×1.5；可按 αCu=0.00393/°C 折算到 25°C |
| `ls-measure` | 电压注入法测 Ld/Lq：`L=√((V/I)²−Rs²)/(2πf)`，`|Z|≤Rs` 直接判无效 |
| `flux-measure` | 反电动势法测磁链：`ψf=(Vpp/2/√3)·T_elec/2π`（T 为电周期） |
| `inertia-measure` | 加减速法测惯量：`J=(T−T_f)·Δt/Δω`，转矩可由 `--kt × --current` 给 |
| `rls` | RLS 遗忘因子：`N≈1/(1−λ)`、`T_mem=N·Ts`，记忆窗与 λ 互算 |

## 边界

不算 PI 参数——那是 `motor-pid-tuner` 的职责。本技能做参数辨识、参数事实与验证；机械谐振、编码器分辨率与电角度对齐走 `motor-mechatronics-calc`；辨识漂移的症状排障不在本包内——由独立的排障技能负责。

## 来源与验证

函数从 `motor-pid-tuner` v1.3.0 原样抽取到 `scripts/core.py`，零第三方依赖、纯标准库离线。`MOTOR_PRESETS` 常量一并原样携带。
