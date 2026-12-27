---
displayName: 电机控制代码生成
name: motor-codegen-suite
description: "Motor control code generation and numeric helpers: seven-segment SVPWM code, numeric SVPWM (sector, T1/T2, duties, modulation index, over-modulation), Q-format fixed point, MATLAB export, STM32/GD32/C2000 platform templates, feedforward coefficients, single-loop and full controller code generation."
version: 1.2.5
license: MIT-0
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
