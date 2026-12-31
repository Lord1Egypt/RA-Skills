---
displayName: 电机参数辨识与验证
name: motor-identification
description: "Parameter identification from measurements: DC method for Rs with copper temperature correction, AC injection for Ld/Lq, back-EMF for flux linkage, accel/decel for inertia."
version: 1.2.3
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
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

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：用交流压降法测电感（`ls-measure`）时给很小的电压或低频率，导致测得阻抗不大于相电阻 `Rs` 还想要电感值  
  **绕法**：阻抗不大于 `Rs` 被判定为无效测量（激励电压/频率过低导致电阻分量淹没感抗）并返回 `error`（退出码 1）；在安全前提下小幅提高注入频率或电压使感抗明显大于 `Rs` 后重测（`tests/test_identify.py`）。⚠️ 安全前提：先核对电机数据手册的额定电流/绝缘等级与驱动限流、过流保护，注入电压与电流不得超过额定值，电机应空载或可靠固定、带急停；逐级小幅调整并监视电流与温升，禁止无保护地直接大幅升压/升频，否则可能过热、退磁、损坏功率级或引发意外转动。
- **失效**：测相电阻 `rs-measure` 时不区分星形（Y）与三角形（Δ）接法，Δ 接直接套两线电阻除以 2  
  **绕法**：Y 接两线端测得为 2Rs（Rs = R_term/2），Δ 接两端测得为 Rs∥2Rs = (2/3)Rs（须乘 **1.5** 得 Rs，`test_rs_measure_delta_is_three_halves` 锁定）；并注意绕组温升对电阻值的影响（给了温度参数才折算）。
- **失效**：做 RLS 在线辨识或转动惯量辨识时忘了采样周期、极对数与带宽参数绑定关系，或乱填预设名称  
  **绕法**：未知预设名会返回 `error` 并附 `available` 可选预设列表（如 `2207-1500KV`）；调用 RLS/惯量前按脚本绑定契约核对采样周期 Ts、极对数与带宽参数（`test_validate_binding_pole_pairs_bw_pwm_freq`）。

## 能力边界

- **明确不做**：不计算 PI 整定参数（归 motor-pid-tuner），不做机械谐振与编码器分辨率计算（归 motor-mechatronics-calc）；不替代精密 LCR 电桥与功率分析仪在标准实验室条件下的定标。
- **已知限制**：电感测量当 |Z| ≤ Rs 时判无效拒绝输出；相电阻测量受绕组温度影响，未给温度参数时不做温升折算；LS/磁链测量依赖注入信号纯度和稳态假设，逆变器死区压降与 PWM 非线性会带来系统偏差。
- **证据强度**：Y/Δ 电阻换算（Δ 乘 1.5）、无效阻抗拒绝、法拉第磁链与惯量公式经本地测试验证 [实测]；现场注入法抗干扰精度未经第三方计量审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/identify.py --mode rs-measure --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
