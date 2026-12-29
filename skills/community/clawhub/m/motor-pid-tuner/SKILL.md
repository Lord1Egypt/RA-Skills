---
displayName: 电机PID调参器
name: motor-pid-tuner
version: 2.0.4
allowed-tools: Read, Write, Bash, Glob, Grep
description: "FOC three-loop PI tuning and diagnosis: 12 core modes (three-loop calculation, Z-N, step simulation, live CSV analysis, stability margin, bandwidth, reverse tuning); codegen/identification/advanced strategies live in separate skills."
license: MIT-0
examples_en:
  - What current-loop PI gains for this motor
  - The speed loop oscillates on acceleration
  - Step response overshoots 30 percent, how do I tune it
---


# 电机PID调参器

## 什么场景该用它

- **拿到电机参数不知道 PID 怎么起**：给 Rs/Ls/J/Kt，按期望带宽直接算出三环 PI/PID（连续域+数字域+Q 格式），不用翻公式
- **调参时震荡/超调/稳态误差**：描述现象，给出诊断与对策（Kp/Ki 朝哪调、要不要加 anti-windup）
- **要出一份能发群里的调参报告**：`--format html` 一键生成可视化报告，参数+曲线+保护阈值+建议一页带走
- **量产前的防护与校验**：过流/过压/过温/堵转阈值、参数合理性 sanity check、温升灵敏度

基于电机物理参数和期望带宽，自动计算 FOC 三环（电流环/速度环/位置环）PI/PID 参数。**v2.0 能力边界**：`main.py` 只保留 12 个核心整定模式，外加独立报告生成器（report_gen.py）；代码生成、参数辨识与验证、高级策略（含保护/无感启动）已拆为三个独立技能，调用旧模式会返回 exit 3 + 明确转介。

> **调用方式**：`python main.py --mode <mode> [参数...]`，模式名为 `current`/`speed`/`position` 等（不是 `current_loop`）。报告生成用独立脚本 `python report_gen.py`。

## 30 秒快速上手

参数从哪来？按优先级：电机手册/实测值 → 已安装的 `motor-identification` 技能（`--mode preset` 内置参数库，本技能跑 `--mode preset` 会返回 exit 3 转介）→ 典型值先估算。本技能从「给定参数 → 算三环」开始，**只装本技能、在技能根目录即可跑通**以下全部命令：

```bash
# 1) 三环一把算（以 2207-1500KV 参数库参数为例：--bw 是电流环带宽，速度/位置环按 10:1:0.1 折算）

python main.py --mode all --rs 0.052 --ls 0.0000085 --j 0.001 --kt 0.0065 --psi-f 0.00061905 --pole-pairs 7 --bw 1000 --vbus 12 --imax 20

# 2) 只要电流环：三个参数就够（Rs 单位 Ω、Ls 单位 H、bw 单位 Hz）
python main.py --mode current --rs 0.052 --ls 0.0000085 --bw 1000

# 3) 用随包真机阶跃样例复跑 analyze-live（验证超调/稳态误差四态判据）
python main.py --mode analyze-live --csv tests/samples/step_response_good.csv --current-max 3000
```

第 1 条输出：三环 Kp/Ki/Kd（连续域+数字域）、带宽比检查、Q 格式 C 宏、前馈系数。

随包附带 3 组阶跃样例 CSV（`tests/samples/`：良好 `step_response_good.csv`、超调 `step_response_overshoot.csv`、稳态误差 `step_response_steady_error.csv`）与回归测试 `tests/test_motor_pid.py`（需 pytest），装包后可直接对照分册 D 复算指标。

## 工作流程（四段，按需读分册）

整体四段，每段的细节在分册里，主文档只留骨架和判据：

| 阶段 | 做什么 | 细节在哪 |
|---|---|---|
| ① 认需求 + 收参数 | 判断用户要算哪个环、要什么产物；按模式把参数收齐，每个参数说明从哪来 | [A 需求与参数](references/intake-guide.md) |
| ② 选模式并调用 | 核心 12 模式定位（三环计算 / Z-N / 诊断 / 仿真 / 真机实测 / 稳定性 / 带宽 / 反算），每种模式的完整参数清单；越界模式已拆到三个独立技能 | [B 模式速查](references/modes-reference.md) |
| ③ 解读结果 | 数字必须配判据：相位裕度、带宽比、饱和风险、离散化误差分别怎么看 | [C 结果解读](references/result-reading.md) |
| ④ 交付 | 给参数 + 给判据 + 给验证方法，三样齐才算交付 | [C 结果解读](references/result-reading.md) 末节 |

**不要跳步**：跳过 ① 直接算，等于用错的参数算对的公式；跳过 ③ 只给数字，用户拿去烧板子。

### 三条不能省的话

1. **每个 Kp/Ki 都要带单位与物理含义**（V/A、V·s/A 之类），只说数字用户无法核对。
2. **必须给饱和与限幅判断**：算出来的输出是否超出 `--imax` / `--vbus` 允许范围，超了要明说会削顶。
3. **必须给验证方法**：算出参数后怎么用阶跃响应验证（`--mode simulate`），不给验证等于没交付。

## 输出格式示例

```
📊 电流环PI参数计算结果
━━━━━━━━━━━━━━━━━━━━━
电机参数：
  Rs = 0.5 Ω
  Ls = 2.0 mH
  期望带宽 = 1000 Hz (ωc = 6283 rad/s)

PI参数（连续域）：
  Kp = Ls × ωc = 2e-3 × 6283 = 12.57 V/A
  Ki = Rs × ωc = 0.5 × 6283 = 3141.6 V/(A·s)

PI参数（数字域，Ts=50μs）：
  Kp = 12.57
  Ki = 3141.6 × 50e-6 = 0.157

带宽检查：✓ 电流环带宽合理
调参建议：从Kp=8.8（70%）开始，观察电流阶跃响应
```

## Gotchas（都是踩过的）

每条一行失效模式 + 一行绕法。全部有代码护栏或测试断言支撑，**不预先臆测**。

1. **`--pwm-freq` 单位是 kHz，不是 Hz。** 按 Hz 习惯传 `20000` 会静默算出 50 ns 周期、占空比误差 1000% 这种错数（2026-12-01 实测发现）。绕法：20 kHz 写 `--pwm-freq 20`；传 >1000 会被护栏直接拒绝（exit 2 + 提示），不给错结果。
2. **机械时间常数不是 `J/Kt`。** `J/Kt` 的量纲是 A·s² 不是秒，旧版就这么输出的（v2.0.2 修）。绕法：只认两个口径——有摩擦系数 B 用 `J/B`，有 Rs 用 `Rs·J/Kt²`（SI 制 Kt=Ke）；两个都没给时如实返回 `null` 并说明原因，不给错值。
3. **稳定性裕度按 1.5Ts 总延迟算，不是 0.5Ts。** 只计 ZOH 的 0.5Ts 会让裕度偏乐观（v2.0.2 修）。绕法：`--mode stability` 输出的 `delay_model_ts` 固定 1.5，`phase_lag_1p5ts_deg` = 3 × `zoh_phase_lag_deg`；别拿 `pm_with_zoh` 当最终裕度。
4. **`analyze-live` 采样率不足必须判 UNVERIFIED，绝不给 PASS。** 采样间隔中位数 >50 ms 时上升时间/超调不可信，全部动态指标一起降级（fail-closed）。绕法：采集侧保证 ≥20 Hz；看到 UNVERIFIED 就补采，不要当成"没问题"。
5. **CSV 缺列直接报错，不猜列名映射。** 必需列 `time_ms,target_rpm,actual_rpm`；缺列时给正确列名，不做模糊匹配。绕法：格式转换是用户侧一次性工作，别去改工具迁就数据。
6. **无电流列且未给 `--current-max` 时判 NA，不默认阈值。** 默认一个阈值等于替用户做了安全决策。绕法：要查越限就显式传 `--current-max <mA>`。
7. **越界模式返回 exit 3 + 转介，不静默执行。** 19 个模式已迁到 `motor-codegen-suite` / `motor-identification` / `motor-advanced-control`。绕法：看到 exit 3 读 JSON 的 `moved_to` / `hint` 换技能，**不要重试同一个模式**；分册 C §7 有完整转介表。
8. **`simulate` 的 `--delay-samples` 不可为负。** 数字控制典型延迟是 1 拍，默认 0 是理想假设。绕法：仿真结果偏乐观时先加上 1 拍延迟再看，别直接调 PI。

## 能力边界

- **明确不做**：不生成控制 C 代码与定点化实现（归 motor-codegen-suite），不做电机参数辨识与温度补偿（归 motor-identification）；不做观测器/弱磁/保护/抗饱和策略设计（归 motor-advanced-control）与现场症状排障决策树（归 embedded-foc-diagnose）。
- **已知限制**：PI 参数基于给定 Rs/Ls 与带宽目标按线性模型计算，电流采样滤波、死区压降与 PWM 延迟会降低实际相位裕度；analyze-live 真机阶跃分析依赖 CSV 采样率与稳态段质量，采样率不足标 UNVERIFIED；越界模式已迁出调用会明确转介。
- **证据强度**：三环折算、Z-N 法、阶跃仿真与真机 CSV 四态判据经本地测试与随包样例验证 [实测]；整定公式基于经典控制理论，具体机型效果须上板整定确认，未经第三方审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python main.py --mode current --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。
