---
displayName: 电机机械与反馈侧计算
name: motor-mechatronics-calc
description: "Motor mechatronics and feedback calculations: resonance, notch filter, encoder resolution, hall table, electrical angle alignment and pole pair count."
version: 1.0.1
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
- "Compute the resonance frequency of motor and load"
- "Design a notch filter for a 225 Hz resonance"
- "Convert encoder counts to electrical angle"
---



# 电机机械与反馈侧计算

本工具聚焦电机设计计算中容易缺现成脚本工具的两类问题：**机械谐振**（抖动/异响的常见根源）与**位置反馈**（编码器/霍尔/电角度对齐）。诊断树 `vibration-noise`、`encoder-align` 告诉你"去查"，本技能告诉你"怎么算"。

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

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：设计陷波器时陷波频率超过奈奎斯特频率（例如控制周期 1ms 对应奈奎斯特 500Hz，却设 30000Hz）直接抛 `ValueError`  
  **绕法**：陷波频率必须小于 `1/(2*Ts)`；采样率不够时先提高控制频率或降低陷波目标频率（`test_notch_above_nyquist_rejected` 锁定拒绝，`tests/test_mechatronics.py`）。
- **失效**：拿霍尔 6 状态查相序时把状态 0 或 7 传进查表，或者统计极对数时传入不是 6 整数倍的霍尔边沿数（如 40 个边沿）  
  **绕法**：霍尔状态合法值只有 1–6（0 与 7 代表断线/全高故障态，直接拒绝）；电角度 360° 对应 6 个霍尔状态，机械转一圈边沿数须为 6 的整数倍才能用于极对数核对（`test_pole_pairs_edges_not_multiple_of_six_rejected`）。
- **失效**：算出双惯量谐振/反谐振频率比落在「1/3 反谐振经验口径」内就以为伺服带宽一定达标（测试强制该判定保持 `UNVERIFIED`）  
  **绕法**：双惯量频率计算只给物理频率比值；带宽可达性判定恒为 `UNVERIFIED`，须结合控制器相位裕度、机械刚性与实测频响伯德图确认。

## 能力边界

- **明确不做**：双惯量带宽可达性不做 PASS 结论（恒为 UNVERIFIED，须实测扫频），不替代机械结构设计与减速器选型；不自动测量机械谐振频率，陷波频率须由外部实测提供。
- **已知限制**：陷波频率必须小于奈奎斯特频率否则拒绝；霍尔状态 0/7 非法拒绝，边沿数非 6 整数倍拒绝用于极对数推算；霍尔换相表只是常见顺序，实际相序/转向对应关系随安装变化须上机直流对齐校正；Jl/Jm > 10 时谐振与反谐振过近陷波难以分开。
- **证据强度**：双惯量共振公式、陷波双线性系数与单位圆增益、编码器分辨率与霍尔查表边界经本地手算测试验证 [实测]；1/3 反谐振经验口径标明 [基线]，未经第三方审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/mechatronics.py --calc resonance --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
