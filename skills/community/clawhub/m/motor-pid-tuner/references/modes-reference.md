# 分册 B：模式全量索引与参数速查（v2.0：12 核心 + 19 已迁出）

<!-- TOC -->
## 目录

- [分册 B：模式全量索引与参数速查（v2.0：12 核心 + 19 已迁出）](#分册-b模式全量索引与参数速查v2012-核心-19-已迁出)
    - [实测模式（analyze-live，v1.3.0）](#实测模式analyze-livev130)
    - [4. 调用计算脚本](#4-调用计算脚本)

<!-- /TOC -->

一册装完 `main.py` 的全部能力面：模式表 + 每个模式的参数清单 + 典型调用。

用法：先按「要解决什么问题」在模式表里定位，再看对应模式的参数段。

### 实测模式（analyze-live，v1.3.0）

把真机串口采集的阶跃响应 CSV 喂进来，算超调/上升时间/稳态误差，并给四态判据。
**只读 CSV，不接串口、不烧录、不执行用户代码**。详见 [真机阶跃采集约定](live-step-capture.md)。

```bash
python main.py --mode analyze-live --csv step.csv --current-max 3000
```

必需列：`time_ms,target_rpm,actual_rpm`；可选列：`current_ma`。
四态判据：`PASS` / `FAIL` / `UNVERIFIED`（采样率不足或缺少观测点）/ `NA`（未设阈值不检查）。
采样间隔中位数 >50ms → 全部动态指标 `UNVERIFIED`，绝不给 PASS（fail-closed）。

### 4. 调用计算脚本

收集完参数后，调用 `main.py` 执行计算。根据用户需求选择对应功能模块：

```bash
python main.py --mode <mode> [参数...]
```


> **v2.0 能力边界（2026-12-09）**：以下模式已迁出本技能，调用会返回 exit 3 + 转介信息：
> - 代码生成/定点化 → `motor-codegen-suite`：`qformat` `export` `svpwm` `svpmw` `platform` `feedforward` `code`
> - 参数辨识/验证 → `motor-identification`：`preset` `sensitivity` `tempcomp` `validate`
> - 高级策略/保护 → `motor-advanced-control`：`observer` `fieldweak` `startup` `protection` `deadtime-comp` `multirate` `antiwindup` `discretize`
> 本技能只保留 12 个核心整定模式：`current` `speed` `position` `zn` `diagnose` `all` `simulate` `suggest-bw` `reverse` `stability` `analyze-live` `interactive`。

**choices 全量索引（31 个：12 个核心模式 + 19 个已迁出，svpmw 为 svpwm 的历史拼写别名）：**

| 分类 | mode | 功能 |
|------|------|------|
| 核心计算 | `current` | 电流环PI计算 |
| 核心计算 | `speed` | 速度环PI计算 |
| 核心计算 | `position` | 位置环PID计算 |
| 核心计算 | `zn` | Ziegler-Nichols法 |
| 核心计算 | `all` | 三环完整计算+Q格式+前馈 |
| 诊断 | `diagnose` | 调参诊断（5种症状） |
| 定点化 | `qformat` | Q格式定点化（对标MCSDK） |
| 前馈 | `feedforward` | 前馈补偿参数 |
| 代码生成 | `code` | 单环/完整C代码生成 |
| 仿真 | `simulate` | 阶跃响应仿真（离线模型） |
| **实测** | `analyze-live` | **真机阶跃响应 CSV 分析（v1.3.0，纯标准库）** |
| 分析 | `sensitivity` | 参数灵敏度分析 |
| 分析 | `discretize` | 多种离散化方法对比 |
| 高级 | `fieldweak` | 弱磁控制参数计算 |
| 高级 | `observer` | 观测器增益（SMO/龙伯格） |
| 便捷 | `preset` | 常用电机参数库 |
| 便捷 | `suggest-bw` | 自动带宽建议 |
| 导出 | `export` | MATLAB格式导出 |
| 代码 | `svpwm` | 完整七段式SVPWM代码 |
| 代码 | `platform` | 多平台适配（STM32/GD32/C2000） |
| 交互 | `interactive` | 交互式参数引导 |
| 反算 | `reverse` | 参数反算（Kp/Ki→带宽/阻尼） |
| **量产** | `antiwindup` | 抗积分饱和策略（Clamping/反算/跟踪） |
| **量产** | `deadtime-comp` | 死区补偿参数与代码 |
| **量产** | `multirate` | 多采样率控制指导 |
| **分析** | `stability` | 稳定性裕度（相位裕度/幅值裕度/Bode数据） |
| **校验** | `validate` | 参数物理合理性校验 |
| **量产** | `protection` | 故障保护阈值（过流/过压/过温/堵转/I2t） |
| **量产** | `tempcomp` | 温度补偿（Rs/磁链温漂+代码） |
| **无感** | `startup` | 无感启动策略（I/F+高频注入） |
| **报告** | `report_gen.py`（独立脚本，非 --mode） | 一键生成完整调参报告(Markdown) |

**各模式参数说明：**

核心计算模式（current/speed/position/all）：
- `--rs`, `--ls`, `--j`, `--b`, `--kt`, `--bw`, `--zeta`, `--ts`
- `--vbus`, `--imax`, `--psi-f`, `--pole-pairs`（all模式）
- `--rshunt`, `--aop`, `--vref`（可选，推算imax）

仿真模式（simulate）：
- `--loop`（current/speed/position）, `--kp`, `--ki`, `--kd`
- `--rs`, `--ls`（current）, `--j`, `--b`, `--kt`（speed）
- `--ts`, `--steps`（默认2000）, `--ref`（默认1.0）, `--output-limit`

灵敏度分析（sensitivity）：
- `--loop`（默认current）, `--rs`, `--ls`, `--j`, `--kt`, `--b`, `--bw`, `--zeta`
- `--variation`（默认30，百分比）

离散化方法（discretize）：
- `--kp`, `--ki`, `--kd`, `--ts`, `--method`（forward/backward/tustin/all）

弱磁控制（fieldweak）：
- `--psi-f`, `--ls`, `--vbus`, `--pole-pairs`, `--rated-speed`, `--max-speed`

观测器增益（observer）：
- `--rs`, `--ls`, `--psi-f`, `--pole-pairs`, `--bw`（电流环带宽）
- `--observer-type`（smo/luenberger/all）, `--max-speed`（SMO用）

电机参数库（preset）：
- `--preset-name`（可选，指定型号；不指定则列出全部）

带宽建议（suggest-bw）：
- `--pwm-freq`（kHz）, `--rs`, `--ls`（可选）

MATLAB导出（export）：
- `--loop`, `--kp`, `--ki`, `--kd`, `--rs`, `--ls`, `--j`, `--b`, `--kt`
- `--format`（默认matlab）

SVPWM代码（svpwm）：
- `--vbus`, `--deadtime`（默认500ns）

多平台适配（platform）：
- `--platform-choice`（stm32/gd32/c2000）, `--pwm-freq`, `--vbus`, `--imax`

交互式引导（interactive）：
- `--target`（current/speed/position/all）

参数反算（reverse）：
- `--kp`, `--ki`, `--kd`, `--loop`（current/speed/position）
- `--rs`, `--ls`（current）, `--j`, `--b`, `--kt`（speed/position）
- `--no-speed-loop`（位置环单环模式）

抗积分饱和（antiwindup）：
- `--loop`（current/speed/position）, `--kp`, `--ki`, `--output-limit`
- `--aw-method`（clamping/backcalc/trackback/all, 默认all）, `--ts`

死区补偿（deadtime-comp）：
- `--vbus`, `--pwm-freq`（kHz）, `--deadtime`（ns, 默认500）
- `--rated-current`（可选, 计算THD）

多采样率（multirate）：
- `--pwm-freq`（kHz）, `--bw`（电流环带宽Hz）
- `--speed-ratio`（默认10）, `--pos-ratio`（默认10）

稳定性分析（stability）：
- `--loop`（current/speed/position）, `--kp`, `--ki`, `--kd`, `--ts`
- `--rs`, `--ls`（current）, `--j`, `--b`, `--kt`（speed/position）
- `--no-speed-loop`（位置环单环模式）

参数校验（validate）：
- `--rs`, `--ls`, `--psi-f`, `--j`, `--kt`, `--b`, `--pole-pairs`
- `--ts`, `--bw`, `--pwm-freq`（均可选, 传入的参数才会校验）
- `--psi-f` 未提供时跳过 Kt 与 1.5·ψf·极对数 一致性检查（仅保留范围校验error）；显式传0时行为不变

故障保护（protection）：
- `--rated-current`（A）, `--vbus`, `--device-type`（IGBT/MOSFET, 默认MOSFET）

温度补偿（tempcomp）：
- `--rs`, `--ls`, `--psi-f`, `--bw`, `--pole-pairs`
- `--temp-min`（默认25）, `--temp-max`（默认125）, `--temp-points`（默认5）
- `--magnet-type`（NdFeB/SmCo/Ferrite, 默认NdFeB）

无感启动（startup）：
- `--rs`, `--ls`, `--psi-f`, `--pole-pairs`, `--vbus`
- `--rated-speed`, `--pwm-freq`, `--rated-current`
- `--startup-method`（if/hfi/all, 默认all）, `--transition-speed`（rpm, 默认5%额定）

一键调参报告（report）：
- 通过 `python report_gen.py` 调用（独立脚本）
- 参数：`--rs --ls(mH) --j --kt [--b --psi-f --pole-pairs --vbus --imax --pwm-freq --bw-current --zeta --ts --motor-model --platform]`
- 选项：`--no-position`（不含位置环）、`--no-protection`（不含保护）、`--with-stability`（含稳定性分析）、`-o/--output <文件>`（保存到文件，不加则打印到stdout）
- 输出：完整Markdown调参报告，含电机参数表、三环PI参数（连续域+数字域）、带宽比检查、Q格式C宏、前馈系数、参数校验、保护阈值、调参建议
- 用 `-o report.md` 保存后可发给客户或归档
- ⚠️ **单位注意**：`report_gen.py` 的 `--ls` 输入单位是 **mH**（内部自动转H）；而 `main.py` 的 `--ls` 输入单位是 **H**（如1.5mH需写 `--ls 0.0015`）。
- ⚠️ 章节编号为动态生成，若未提供 `--psi-f` 则无前馈章节，编号自动连续。

脚本输出结构化JSON，解析后向用户展示。
