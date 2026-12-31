---
displayName: 电机控制高级策略
name: motor-advanced-control
description: "Advanced FOC calculations beyond basic PI: IPMSM torque split and MTPA, max-torque trajectory inside voltage/current limits (constant torque / field-weakening MTPV / unreachable), sensorless observer gains, field weakening, I/F and HFI startup, protection thresholds, dead-time compensation, anti-windup, multi-rate and discretization comparison."
version: 1.2.4
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
- "Compute the MTPA operating point of an IPMSM"
- "Find base speed and maximum torque versus speed"
- "Calculate sliding-mode observer gains"
---



# 电机控制高级策略

从 `motor-pid-tuner` v1.3.0 拆出的能力模块（2026-12-09）。函数原样抽取，protection/deadtime-comp 输出经 subprocess 比对与原技能一致。

## 30 秒上手

```bash
python scripts/advanced.py --mode protection --rated-current 10 --vbus 24
python scripts/advanced.py --mode deadtime-comp --vbus 24 --pwm-freq 20 --deadtime 500
python scripts/advanced.py --mode observer --rs 0.052 --ls 8.5e-6 --psi-f 0.000619 --bw 1000
python scripts/advanced.py --mode fieldweak --ls 8.5e-6 --psi-f 0.000619 --rated-speed 1000 --max-speed 3000
python scripts/advanced.py --mode antiwindup --kp 12 --ki 300 --output-limit 10
python scripts/advanced.py --mode multirate --pwm-freq 20 --bw 1000
python scripts/advanced.py --mode discretize --kp 12 --ki 300 --ts 50e-6 --method all
python scripts/advanced.py --mode startup --rs 0.052 --ls 8.5e-6 --psi-f 0.000619 --j 0.001 --kt 0.0065
# dq 轴工作点：转矩分解 / MTPA / 各转速最大转矩轨迹

python scripts/advanced.py --mode torque --pole-pairs 4 --psi-f 0.08 --ld 0.0002 --lq 0.0008 --id -50 --iq 100
python scripts/advanced.py --mode mtpa --pole-pairs 4 --psi-f 0.08 --ld 0.0002 --lq 0.0008 --iq 100
python scripts/advanced.py --mode dq-trajectory --pole-pairs 4 --psi-f 0.12 --ld 0.00008 --lq 0.00008 --rs 0.008 --vbus 540 --imax 200 --rpm-list 3000 6200 9000
```

## 模式

| 模式 | 功能 |
|---|---|
| `observer` | 滑模/龙伯格观测器增益 |
| `fieldweak` | 弱磁参数（电压圆/电流圆） |
| `startup` | 无感启动（I/F、HFI、转换速度） |
| `protection` | 过流/过压/过温/堵转/I²t 阈值 |
| `deadtime-comp` | 死区补偿数值 |
| `multirate` | 多采样率配置 |
| `antiwindup` | 抗积分饱和三方法对比 |
| `discretize` | 离散化方法对比 |
| `torque` | `Te=1.5p[ψf·iq+(Ld−Lq)·id·iq]`，分解永磁转矩与磁阻转矩 |
| `mtpa` | 给 `--iq` 或 `--is` 求 MTPA 工作点；输出相对 id=0 的电流节省；`Ld≈Lq` 退化为 id=0 |
| `dq-trajectory` | 各转速在电压极限 ∩ 电流极限内的最大转矩点；分恒转矩/弱磁(MTPV)/同时受限/不可达 |

## 物理边界

零速无感无信息源、凸极性前提、惯量比 >10——这些是物理边界，本技能只给参数与判据，不做虚假承诺；症状排障不在本包内——由独立的排障技能负责。

**dq 轴计算的边界**：Ld/Lq 取恒定值，不含饱和与交叉饱和，重载时 MTPA 点会偏移（量产应按饱和电感或台架转矩表查表）；id<0 有去磁风险，须核对特征电流 `−ψf/Ld` 与磁钢去磁拐点。`fieldweak` 只按 SPMSM 单电感口径，IPMSM 的弱磁轨迹请用 `dq-trajectory`。

## 来源与验证

函数从 `motor-pid-tuner` v1.3.0 原样抽取到 `scripts/core.py`；dq 轴计算在 `scripts/dq_calc.py`。零第三方依赖、纯标准库离线。

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：把 `--pwm-freq` 按 Hz 传 `20000` 导致死区补偿等模式退出码 2（单位是 kHz，须写 `20`）；另外观测器模式中 `psi-f=0` 对表贴式永磁电机（SPMSM）是合法的，不要当异常拦掉  
  **绕法**：PWM 频率一律按 kHz 传值（20kHz 写 `--pwm-freq 20`）；观测器计算保留 `psi_f=0` 输入支持（`tests/test_advanced.py` 锁定），但 `rated-current` 等关键额定参数缺失或为 0 必须失败关闭。
- **失效**：做弱磁规划时给的转速参数关系不当，看到 `Id` 全是 0 以为弱磁计算已完成——其实当前工况根本不在弱磁区  
  **绕法**：查看输出的 `region_notice.status`：当处于非弱磁区时脚本显式返回 `NOT_IN_FW_REGION` 并在 `rated_speed_note` 注明「不参与弱磁计算」；核对基速转速与电压极限圆后再解读弱磁曲线。
- **失效**：选启动方式时以为 `--startup` 给一种方法会顺带包含其他方法（如选 `if` 就自带 HFI 高频注入）  
  **绕法**：`startup` 输出严格按所选方法生成三阶段序列，`if` 启动不包含 HFI（`test_startup_if_only_excludes_hfi`）；需要 HFI 须显式选择对应启动方法并核对其适用电机凸极率条件。

## 能力边界

- **明确不做**：零速无感观测无物理信息源不承诺零速带载无感闭环，不做硬件保护电路设计；不替代台架转矩标定、MTPA 查表标定与电机参数辨识（用 motor-identification）。
- **已知限制**：dq 轴模型取恒定 Ld/Lq 不含磁路饱和与交叉饱和，重载时 MTPA 点会偏移；id<0 存在磁钢去磁风险须核对特征电流；fieldweak 模式只按 SPMSM 单电感口径，IPMSM 弱磁轨迹需用 dq-trajectory；非弱磁区显式标 NOT_IN_FW_REGION。
- **证据强度**：保护阈值、死区补偿、MTPA 极值网格搜索验证、弱磁区域提示与参数绑定经本地测试验证 [实测]；模型在饱和/温变下的精度未经第三方实测审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/advanced.py --mode protection --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
