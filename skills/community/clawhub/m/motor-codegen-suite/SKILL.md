---
displayName: 电机控制代码生成
name: motor-codegen-suite
description: "Motor control code generation and numeric helpers: seven-segment SVPWM code, numeric SVPWM (sector, T1/T2, duties, modulation index, over-modulation), Q-format fixed point, MATLAB export, STM32/GD32/C2000 platform templates, feedforward coefficients, single-loop and full controller code generation."
version: 1.2.6
license: MIT-0
allowed-tools: Read, Write, Bash, Glob, Grep
examples_en:
- "Compute SVPWM duties for a given alpha-beta voltage"
- "Generate seven-segment SVPWM code"
- "Calculate Q-format fixed point"
---



# 电机控制代码生成

从 `motor-pid-tuner` v1.3.0 拆出的能力模块（2026-12-09）。函数原样抽取，输出经 subprocess 比对与原技能完全一致（svpwm/qformat 实测 equal=True）。

## 30 秒上手

```bash
python scripts/codegen.py --mode svpwm --vbus 24
python scripts/codegen.py --mode qformat --kp 12.57 --ki 3141.6
python scripts/codegen.py --mode code --full --rs 0.1 --ls 1e-4 --j 1e-5 --kt 0.01
python scripts/codegen.py --mode platform --platform-choice stm32 --pwm-freq 20 --deadtime 1000
# C2000：电流采样触发点按电阻拓扑选（默认 zero = TBCTR=0 下管导通中点）

python scripts/codegen.py --mode platform --platform-choice c2000 --pwm-freq 20 --deadtime 1000
python scripts/codegen.py --mode platform --platform-choice c2000 --pwm-freq 20 --c2000-adc-trigger prd
# SVPWM 数值计算：给 αβ 电压 → 扇区 / T1 T2 / 三相占空比 / 调制比 / 过调制判定
python scripts/codegen.py --mode svpwm-calc --valpha=11.996 --vbeta=6.928 --vbus 24
python scripts/codegen.py --mode feedforward --rs 0.1 --ls 1e-4 --psi-f 0.001
python scripts/codegen.py --mode export --kp 12 --ki 300 --rs 0.1 --ls 1e-4 --j 1e-5 --kt 0.01
```

## 模式

| 模式 | 功能 |
|---|---|
| `qformat` | Q 格式定点化（含 C 宏） |
| `export` | MATLAB 格式参数导出 |
| `svpwm` / `svpmw` | 七段式 SVPWM 完整 C 代码 |
| `svpwm-calc` | SVPWM 数值：扇区、TI SVGEN 的 N 值、T1/T2/T0、三相占空比、调制比；`m>1` 只标 UNVERIFIED 不冒充过调制 |
| `platform` | STM32/GD32/C2000 平台代码 |
| `feedforward` | 前馈补偿系数 |
| `code` | 单环 PI 结构体代码 / `--full` 完整控制器 |

## 参数口径

- `--pwm-freq` 单位 **kHz**，传 20000 会被拒绝（20kHz 写 20）。
- `--deadtime` 单位 ns，进入 platform 生成代码：STM32 按 BDTR.DTG 三段式编码（168MHz 下 500ns → DTG=84，不是想当然的 42）；C2000 按 TBCLK 周期数写 DBRED/DBFED；定时器时钟不是默认值时用 `--timer-clk`（MHz）。
- C2000 电流采样触发点用 `--c2000-adc-trigger`：`zero`（默认）= TBCTR=0，下管导通中点，对应双电阻/下管采样；`prd` = TBCTR=TBPRD，上管导通中点，对应三电阻在线或上管采样。模板的 AQ 是 CAU=SET / CAD=CLEAR，高电平以 TBPRD 为中心，选错会采到关断区间。生成代码按 100MHz SYSCLK 写 `PRESCALE=6`（ADCCLK=25MHz），并要求 ADCPWDN 后延时 1ms；均按 TI 文档推导，未在实片验证，结果里标 `DERIVED_FROM_VENDOR_DOCS_NOT_SILICON_TESTED`。
- `svpwm-calc` 的负数参数写成 `--valpha=-4.33`，否则 argparse 会把它当成选项。

## 边界

不算基础 PI 参数——那是 `motor-pid-tuner` 的职责。`code --full` 需要核心参数时会显式调用同级 `motor-pid-tuner/main.py` 的计算函数（固定位置，不读环境变量）。

## 来源与验证

函数从 `motor-pid-tuner` v1.3.0 原样抽取到 `scripts/core.py`，零第三方依赖、纯标准库离线。拆分前后输出一致性经 subprocess 实测比对。

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：把 `--pwm-freq` 当 Hz 传（例如 20kHz 传 `20000`），脚本返回 rc=2 报 `--pwm-freq 单位是 kHz，20kHz 写 20`；同理 `--deadtime` 单位是 **ns**（3000 才是 3µs）  
  **绕法**：严格按单位传参：PWM 频率用 kHz（20kHz 写 `--pwm-freq 20`），死区时间用 ns（3µs 写 `--deadtime 3000`）；死区编码 72MHz 下 3000ns→`DTG=0xAC` 可用测试核对（`tests/test_codegen.py`）。
- **失效**：给定调制电压超出线性区（如 Vbus=24V 时 `|v|=16.5V > Vbus/√3=13.86V`）仍期望 `svpwm-calc` 给出可执行占空比  
  **绕法**：过调制区 `reachable_linear_region=false` 且 `overmodulation.status` 固定为 `UNVERIFIED`，不给伪造占空比；应降低给定电压幅值或转入经过专门验证的过调制算法。
- **失效**：换平台（如 C2000 与 STM32）时默认沿用对方的 ADC 触发源与死区假设，没核对定时器时钟参数（C2000 默认计数器零触发 `ET_CTR_ZERO`、可选 `ET_CTR_PRD`）  
  **绕法**：生成 platform 代码前确认 `--platform-choice`（stm32/c2000 等）、定时器时钟 MHz 与死区 ns 已进入输出代码；核对 ADC 触发点与 ADCCLK 数据手册上限。

## 能力边界

- **明确不做**：不计算基础 PI 参数（归 motor-pid-tuner），过调制区不给可执行占空比结论；生成的平台代码不替代芯片厂商启动配置核查、编译器适配与功率级上板安全测试。
- **已知限制**：--pwm-freq 单位为 kHz、--deadtime 单位为 ns，单位传错会被拒绝或产生错误外设配置；SVPWM 线性调制范围受 Vbus/√3 限制，超出线性区 overmodulation.status 为 UNVERIFIED。
- **证据强度**：SVPWM 扇区/作用时间手算核对、过调制拒绝伪造、平台死区编码与参数守卫经本地测试验证 [实测]；生成代码未做跨全部 MCU 型号的硬件在环审核，不宣称已审核。
