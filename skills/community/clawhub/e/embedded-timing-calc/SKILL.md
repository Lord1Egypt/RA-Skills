---
displayName: 嵌入式时序计算器
name: embedded-timing-calc
version: 1.1.5
allowed-tools: Read, Bash, Glob, Grep
description: "Timer, baud rate, divider and sampling timing calculator: requirement to config value and back, formulas included."
license: MIT-0
examples_en:
  - At 72 MHz, what BRR gives 115200 baud
  - What pull-up for 400 kHz I2C
  - How long will a 3.7 V 2000 mAh battery last
---



# 嵌入式时序计算器

给 AI 编程助手用的一次到位时序计算：**输入参数 → 结果 + 公式回显 + 合法性判定（带依据）**，翻手册加手算加验算的十分钟压成十秒，错了直接说为什么错。

## 何时使用

- 配 UART：主频/波特率 → BRR、实际波特率、误差判定（<2% 才可用）
- 配定时器 PWM：PCLK 与目标频率 ↔ PSC/ARR 互算（反向给多组推荐）
- 配 I2C：总线电容/速率等级 → 上拉电阻上下限与推荐值（std/fast/Fm+ 同用 Rp_max=tr/(0.8473×Cb)；**Hs-mode 为电流源上拉，本工具不支持、抛 E_UNSUPPORTED**，需按 UM10204 Hs-mode 章节人工核对）
- 配 CAN：位时钟与波特率 → TQ 段分配、采样点位置（检查 75-87.5%）
- 配 ADC 前端：采样周期/精度 → 最大源阻抗；RC 抗混叠截止频率
- 配 SPI：分频表与实际频率
- 配时钟树：晶振 + 目标主频 → PLL 整链、AHB/APB 上限、Flash 等待周期；支持 CubeMX `.ioc` 对拍与 RCC 代码生成
- USB/RTC/续航/寿命：USB 48M 推导链、RTC 日走时、电池续航、Flash 擦写寿命、Modbus 3.5 字符、WS2812/舵机/步进、看门狗超时、PLL/分压/NTC
- 传感器链路：采样定理检查（fs vs 信号带宽）、I2C 总线传输耗时、LSB 换算
- FPGA：UART 整数分频误差、静态时序 slack 与 Fmax、PWM 位深
- 功率级：死区时间占开关周期比（电机领域不在本包范围）

## 何时不用

- 故障已发生要定位根因 → embedded-debug-trees
- 配置为什么错的坑位解释 → embedded-peripheral-pitfalls
- 查寄存器定义/复位值 → embedded-register-lookup
- 核验寄存器写入代码 → embedded-register-verify

## 命令

```bash
python scripts/timing.py uart --pclk 72000000 --baud 115200
python scripts/timing.py uart --pclk 72000000 --baud 921600 --os 8
python scripts/timing.py timer --pclk 72000000 --freq 1000        # 反向：推荐 PSC/ARR
python scripts/timing.py timer --pclk 72000000 --psc 71 --arr 999 # 正向：算频率
python scripts/timing.py i2c-rp --bus fast --cb 100               # 上拉电阻（pF）
python scripts/timing.py can-bit --clk 42000000 --baud 500000 --sp 87.5
python scripts/timing.py adc-rad --ts 47 --fadc 42000000 --nbits 12
python scripts/timing.py rc --r 1000 --c 100e-9                   # 截止频率
python scripts/timing.py rc --fc 1590 --c 100e-9                  # 反推电阻
python scripts/timing.py spi --fclk 84000000 --div 8
python scripts/timing.py nyquist --fs 1000 --fbw 100              # 采样定理检查
python scripts/timing.py i2c-time --bus std --bytes 6
python scripts/timing.py deadtime --fsw 20000 --dt 500e-9
python scripts/timing.py fpga-uart --clk 50000000 --baud 115200
python scripts/timing.py fpga-slack --tclk 10 --tco 2.5 --tlogic 3.2 --troute 3.1 --tsu 0.8
python scripts/timing.py fpga-pwm --clk 50000000 --fpwm 20000
python scripts/timing.py wdg --clk 40000 --presc 256 --reload 625
python scripts/timing.py pll --clkin 8000000 --m 4 --n 80 --p 2
python scripts/timing.py clock --chip STM32F407 --xtal 8000000 --target 168000000 --usb
python scripts/timing.py clock --ioc board.ioc --target 168000000   # 与 CubeMX 对拍
python scripts/timing.py clock --chip STM32F407 --xtal 8000000 --target 168000000 --codegen rcc.c
python scripts/timing.py divider --vin 12 --vout 3.3
python scripts/timing.py ntc --r25 10000 --beta 3950 --temp 50
python scripts/timing.py rc-settle --r 10000 --c 100e-9 --nbits 10
python scripts/timing.py ppm --base 8000000 --ppm 20
python scripts/timing.py fpga-i2c --clk 50 --clk-div 250 --rate 100000
python scripts/timing.py fpga-debounce --clk 50000000 --ms 20
python scripts/timing.py fpga-cdc
python scripts/timing.py fpga-fifo --tx-bps 115200 --read-bps 230400 --burst 64 --depth 128
python scripts/timing.py list
python scripts/timing.py demo                                     # 自检：已知答案回归
```

- 全部计算器统一输出：**结果 → 公式 → 判定 → 依据**；不合法直接说超限原因。
- 判定阈值（波特率误差 2%、CAN 采样点 75-87.5%、I2C 上升时间等）与来源见 `assets/thresholds.json`，每条带 source 字段。
- 公式与推导见 `references/formulas.md`。
- `--format json` 输出结构化结果给 Agent 解析。

## 覆盖面（44 个计算器）

| 类别 | 计算器 |
|---|---|
| MCU 串口/时钟 | uart、timer、spi、spi-time（传输耗时）、pll（VCO 窗判定）、**clock（时钟树整链：PLL/总线/Flash 等待）**、ppm（晶振漂移对波特率影响）、usb-clk（48M 推导链）、esp32-clk（APB 80M）、rp2040-uart（IBRD 16 位+FBRD 6 位）、rc-settle（建立时间） |
| 总线/协议 | i2c-rp、i2c-time、can-bit、modbus-silence（3.5 字符帧间隔）、serial-baud（模块默认波特率速查） |
| 模拟前端/传感器 | adc-rad、rc、rc-settle（建立时间）、nyquist、divider（分压电阻 E24 推荐）、ntc（Beta 公式测温）、sensor-lsb（分辨率换算）、pwm-dim（调光分辨率）、ws2812（高/低电平脉宽检查） |
| 功率级/机电 | deadtime（电机领域不在本包范围）、servo（舵机脉宽↔角度）、stepper（步进脉宽/转速） |
| 防护/寿命 | wdg（看门狗超时+喂狗纪律）、flash-wear（擦写寿命+页轮换）、battery（续航估算 8 折） |
| 时钟精度 | rtc-drift（32.768k 晶振日走时）、ppm、**xtal-load**（晶振负载电容 CL1/CL2 匹配） |
| 电源/热 | **ldo-thermal**（LDO 结温与散热判定）、**ota-time**（升级耗时分解：传输+擦除+写入） |
| 接口电气 | **rs485-term**（终端与失效安全偏置）、**adc-sample**（采样时间 vs 源阻抗）、**opamp-bw**（增益带宽积→闭环带宽） |
| FPGA | fpga-uart、fpga-slack、fpga-pwm、fpga-i2c（行为级 SCL）、fpga-debounce（消抖）、fpga-cdc（跨时钟域检查单）、fpga-fifo（溢出检查） |

## 按问题选计算器（先定位再查参数）

44 个计算器按"你要回答什么问题"分组。主文档只到"用哪个"，参数直接 `python scripts/timing.py <名字> --help`。

| 你在回答什么问题 | 用哪个 | 典型判据 |
|---|---|---|
| 这个波特率配得出吗、误差多少 | `uart` / `serial-baud` / `rp2040-uart` | BRR 定点误差 |
| 这个频点 PSC/ARR 怎么填 | `timer` | 误差升序前 5 组 |
| SPI 时钟从 72M 分频得出来吗 | `spi` | 必须 2^n 分频 |
| PLL 会不会超出 VCO 窗口 | `pll` | VCO 上下限 |
| 整棵时钟树怎么配、APB 会不会超频 | **`clock`** | 逐项上限 + Flash 等待 |
| 晶振外接电容选多大 | **`xtal-load`** | 偏差 ≤10% |
| I2C 上拉选多少、走线能挂几个 | `i2c-rp` / `i2c-time` | bus 电容上限 |
| CAN 位时序怎么分 | `can-bit` | 采样点 87.5% |
| Modbus 帧间隔多少 | `modbus-silence` | 3.5 字符 |
| RS485 终端和偏置怎么加 | **`rs485-term`** | Vab ≥200mV |
| 分压电阻选什么 | `divider` | E24 标准值 |
| ADC 采样时间够不够 | **`adc-sample`** | ts ≥ (Radc+Rsrc)×Cs×ln(2^(n+2)) |
| ADC 最大源阻抗多少 | `adc-rad` | 采样电容建立 |
| 运放接成 10 倍还有多少带宽 | **`opamp-bw`** | GBW/A_cl |
| 滤波 RC 截止/建立时间 | `rc` / `rc-settle` | 建立到 ½LSB |
| NTC 在某温度阻值 | `ntc` | B 值公式 |
| 采样率够不够 | `nyquist` | ≥2×，工程 5-10× |
| 电机死区设多少 | `deadtime` | 占周期比例 |
| 看门狗超时怎么设 | `wdg` | 喂狗周期 < 超时 |
| Flash 能写几年 | `flash-wear` | 擦写次数/轮换页 |
| 电池能撑几天 | `battery` | 含 8 折降额 |
| RTC 一天差几秒 | `rtc-drift` | ppm×86400 |
| 32.768k 准不准 | `ppm` | 秒/天 |
| LDO 会不会烧 | **`ldo-thermal`** | Tj <105°C |
| OTA 升级要多久 | **`ota-time`** | ≤30s 或喂狗 |
| 舵机/步进/Ws2812 时序 | `servo` / `stepper` / `ws2812` | 脉宽/位时序 |
| PWM 分辨率够不够 | `pwm-dim` | 位深 |
| FPGA 侧时序/CDC/FIFO | `fpga-*` 系列 | 建立余量/亚稳态 |

**加粗的是 2026-12-02 新增**，补的都是"板子上天天要算但原来没处算"的：晶振电容、LDO 热、采样建立、485 偏置、运放带宽、OTA 耗时。

## A7 输入来源契约（`--input-spec` / `--strict-input`，可选开启）

默认裸数字命令保持不变；涉及正式设计交付时开启严格来源模式：每个数值参数以 `{"value": 数, "unit": "单位", "source": "出处（手册页/规格/实测）"}` 写进 JSON 文件，用 `--input-spec` 传入（flag 放子命令前）。`--strict-input` 下命令行上的任何裸数字 flag 一律拒绝（退出码 2），JSON 输出回显 `inputsWithSource`。另支持可选 `--risk-label` 开关：开启时在 JSON 输出附加 `riskLabel`（`Read-Only / Headless`），不带时输出 schema 完全不变。

```bash
python scripts/timing.py --format json --strict-input --input-spec examples/timing_inputs_uart.json uart
```

## 三条使用纪律

1. **参数单位写死**：`--pclk` 是 Hz 不是 MHz，`--iout` 是 A 不是 mA。传错单位工具会拒绝而不是算个错数（`E_UNIT`）。
2. **算完必须给判据**：只说"PSC=71,ARR=999"没有意义，要说"误差 0.01%，可用"或"误差 3%，换一组"。
3. **算不出的明说算不出**：如 I2C Hs-mode 是电流源上拉，工具直接抛 `E_UNSUPPORTED`，不要自己套公式硬给一个数。

## 真实场景示例（一条命令出全答案）

```bash
# 板子 42M 时钟跑 CAN 500k，位时序怎么配？

python scripts/timing.py can-bit --clk 42000000 --baud 500000 --sp 87.5
# 传感器 12V 供电采 ADC，分压到 3.3V 电阻怎么选？
python scripts/timing.py divider --vin 12 --vout 3.3
# NTC 10k B3950 在 50°C 阻值多少（配分压采样）？
python scripts/timing.py ntc --r25 10000 --beta 3950 --temp 50
```

## 真实工程验证（2026-12-02）

本机 **616 个真实 CubeMX `.ioc`** 全量跑过：

| 结果 | 数量 | 说明 |
|---|---:|---|
| 通过 | **614** | F103/F407/F405/G431/G474/L431/F072/H563/H503/H533/H573/H5E5/H5F5/H553/H743/H723/U5A5/U083 |
| 明确拒绝 | 2 | 旧版 ST MCU 配置 XML（不是 CubeMX `.ioc`，没有 Mcu.Name/RCC 段） |
| 工具问题 | 0 | 1 个文件因 Windows 权限偶发拒绝访问，复制后同样通过 |

覆盖芯片：H5（148+96+48+49+39+38+23）、G431（72）、F407（31）、H743/H723（24）、G474（11）、U083（11）、U5A5（11）、F103（10）、F072/L431（各 1）。

**边界**：全部 18 族都支持反推；H5/H7/U5/U0 的 RCC 代码生成按 ST 官方 HAL 头文件与 Cube 例程的字段生成（H5 `RCC_PLL1_SOURCE_HSE`/`RCC_PLL1_VCIRANGE_x`、H7 `RCC_PLL1VCIRANGE_x`/`RCC_PLL1VCOWIDE`、U5 `RCC_PLLMBOOST_DIV1`/`RCC_PLLVCIRANGE_x`、U0 `RCC_PLLM_DIVx`/`RCC_PLLP_DIVx`），并已用 Keil armclang + 官方 HAL 头文件在 H5（H563）/H7（H723）/U5（U5A5）/U0（U083）上编译通过（0 error）；H7 的 ClockType 已按 HAL 修正为 D1PCLK1/D3PCLK1。Flash 表按 VOS0/Range1 最高性能档，其他电压档需查 RM。
- H5/H7/U5 的 USB 走 HSI48/PLL3，不走主 PLL Q，工具会跳过并说明。

真实 CubeMX 的形态：`PLLM=RCC_PLLM_DIV3`、默认走 HSI、常省略 PLLP/PLLQ/HSE_VALUE；H7 只有 `VCOInput1/VCO1Output`；U5 的 SYSCLK 走 PLL1R 而不是 PLL1P；LL 例程可能用 HSI/CSI 直接做 SYSCLK（PLL 配了但没用）。工具已按这些形态处理。

## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：把 `--input-spec` 或 `--strict-input` 写在子命令（如 `uart`）后面，argparse 报无法识别的参数  
  **绕法**：这两个是顶层 flag，必须放在子命令名之前：`timing.py --input-spec 来源文件.json --strict-input uart`。
- **失效**：以为 `--input-spec` 里已提供 `--baud` 来源后，命令行再写一次裸 `--baud 9600` 也会被放过  
  **绕法**：严格模式（`--strict-input`）只要命令行出现裸数值 flag 一律报 `E_INPUT_SOURCE` 退出码 2，即使同名键也在 spec 里（tests/test_input_source.py）。
- **失效**：规格文件里给 `{"value": 72}` 只写 value 不带 unit 或 source，以为和默认模式一样能算  
  **绕法**：严格档逐项校验三元组完整性，缺 `unit` 或 `source` 一律拒绝；不需要来源追溯时不要加 `--strict-input`，默认裸数字行为完全不变。

## 能力边界

- **明确不做**：不替代芯片勘误核查与外设配置避坑判断；严格来源模式不兼容未补齐 unit/source 的残缺三元组输入。
- **已知限制**：计算结果基于理想公式与给定参数，器件温漂、负载效应与实际 PCB 寄生参数未建模；仅 --strict-input 开启时拒绝裸数字，默认模式仍允许无来源裸数值。
- **证据强度**：各计算器与 --input-spec/--strict-input 经本地测试及代码变异测试 [实测]；未经第三方审核，不宣称已审核。
