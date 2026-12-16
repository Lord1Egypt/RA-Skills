---
displayName: 电机机械与反馈侧计算
name: motor-mechatronics-calc
description: "Motor mechatronics and feedback calculations: resonance, notch filter, encoder resolution, hall table, electrical angle alignment and pole pair count."
version: 1.0.0
license: MIT-0
examples_en:
- "Compute the resonance frequency of motor and load"
- "Design a notch filter for a 225 Hz resonance"
- "Convert encoder counts to electrical angle"
---



# 电机机械与反馈侧计算

补的是整个电机专家包此前没有工具的两类问题：**机械谐振**（抖动/异响的常见根源）与**位置反馈**（编码器/霍尔/电角度对齐）。诊断树 `vibration-noise`、`encoder-align` 告诉你"去查"，本技能告诉你"怎么算"。

## 30 秒上手

```bash
# 双惯量谐振：电机 1e-4、负载 1e-4、轴刚度 100 N·m/rad

python scripts/mechatronics.py --calc resonance --j-motor 1e-4 --j-load 1e-4 --k-shaft 100

# 陷波器：225Hz、Ts=1ms、零点阻尼 0.1、极点阻尼 0.707
python scripts/mechatronics.py --calc notch --f-notch 225 --ts 0.001

# 编码器：2500 线×4 倍频、1ms 测速窗、最高 3000rpm、4 对极
python scripts/mechatronics.py --calc encoder-res --ppr 2500 --mult 4 --ts-s 0.001 --max-rpm 3000 --pole-pairs 4

# 电角度零位：d 轴对齐时编码器读 100，CPR=4000，7 对极，运行读数 1100
python scripts/mechatronics.py --calc align-offset --enc-align 100 --cpr 4000 --pole-pairs 7 --enc-now 1100

# 霍尔扇区表；给状态查中心角
python scripts/mechatronics.py --calc hall-table --state 100

# 极对数：手转一圈霍尔跳变 42 次、反电动势 7 个周期
python scripts/mechatronics.py --calc pole-pairs --hall-edges 42 --bemf-cycles 7
```

## 六个入口

| 入口 | 算什么 | 关键输出 |
|---|---|---|
| `resonance` | 双惯量模型谐振/反谐振频率 | `anti_resonance_Hz`、`resonance_Hz`、`inertia_ratio_Jl_over_Jm` |
| `notch` | 二阶陷波器连续系数 + 双线性离散差分方程 | `discrete_bilinear.b/a`、`depth_at_wn_linear` |
| `encoder-res` | 角度分辨率、M 法测速分辨率、高速量化占比 | `angle_resolution_deg`、`speed_resolution_rpm_Mmethod` |
| `hall-table` | 三霍尔 60° 扇区表（可按状态查） | `table[]`、`state.center_deg` |
| `align-offset` | 编码器读数 → 电角度 | `elec_angle_deg_now`、`offset_counts_modulo_rev` |
| `pole-pairs` | 一圈霍尔跳变/6 或反电动势周期数 | `pole_pairs`、`consistent` |

## 公式与出处

| 计算 | 公式 | 来源 |
|---|---|---|
| 反谐振频率 | `far = (1/2π)·√(Ks/Jl)` | 双惯量扭转振子特征方程 |
| 谐振频率 | `fr = (1/2π)·√(Ks·(Jm+Jl)/(Jm·Jl)) = far·√(1+Jl/Jm)` | 同上 |
| 陷波器 | `N(s) = (s²+2ζz·ωn·s+ωn²)/(s²+2ζp·ωn·s+ωn²)`；`s=(2/Ts)(z−1)/(z+1)` | 标准二阶陷波器 + 双线性变换 |
| 角度分辨率 | `Δθ = 360/(ppr·mult)` | 增量编码器四倍频计数定义 |
| M 法测速分辨率 | `Δn = 60/(CPR·Ts)` rpm | 固定时间窗计脉冲 |
| 电角度 | `θe = (p·360·(enc − enc_align)/CPR) mod 360` | 电角度 = 极对数 × 机械角度 |

## 四条边界（必须遵守）

1. **"带宽低于反谐振频率 1/3"是工程经验不是标准**——输出标 `UNVERIFIED`，最终以实测扫频为准。
2. **霍尔状态↔角度的对应随相序、安装方向、转向而变**——表只是常见顺序，上机前必须用直流注入对齐实测校正。
3. **陷波频率必须对准实测谐振峰**——用扫频或撞击测试取频率；用错频率等于白加相位滞后。谐振频率随负载/温度漂移时留够宽度。
4. **谐振与反谐振频率靠得很近时（Jl/Jm > 10）陷波分不开**——优先改机械或加减速机，不是调参数能解决的。

## 复核命令

```bash
python -m pytest tests/test_mechatronics.py -q    # 26 passed
```
