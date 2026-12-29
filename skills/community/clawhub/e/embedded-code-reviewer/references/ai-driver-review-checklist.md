# AI 生成驱动八维专项审查清单（--ai-driver / R101–R108）

AI 生成的 MCU 外设驱动最容易出的不是语法错（编译器能拦），而是**跨系列模板拼凑、寄存器读写语义误用、把硬件当无故障抽象、以及发布构建把校验代码抹掉**。
本清单对应 `reviewer.py` 的可选模式 `--ai-driver`（Python API：`review_code(..., ai_driver=True)`）。

## 目录

- [§1 与默认 27 条规则的关系](#1-与默认-27-条规则的关系)
- [§2 八维错误模式与证据分级](#2-八维错误模式与证据分级)
- [§3 R101–R108 静态规则命中条件与豁免口径](#3-r101r108-静态规则命中条件与豁免口径)
- [§4 脚本查不了、必须人工/对拍补查的部分](#4-脚本查不了、必须人工对拍补查的部分)

## §1 与默认 27 条规则的关系

- 默认不带 `--ai-driver` 时，行为与原有 27 条完全一致，存量测试与 `examples/sample_clean.c` 零问题基准不变。
- 开启 `--ai-driver` 后追加规则号 `101`–`108` 的问题项，每条多带两个字段：
  - `dimension`：`D1_series_comment` / `D2_brr_division` / `D3_access_semantics` / `D4_timing_timeout` / `D5_error_handling` / `D6_concurrency` / `D7_low_power` / `D8_production`。
  - `evidence_level`：证据强度标注，分三档：
    - `confirmed_*`：静态文本能直接证实的错法（如注释写 GPIOB 代码使能 AFIO、`assert` 内含函数调用、关中断区间内有 `HAL_Delay`、轮询 8 行内无 timeout）；
    - `formula_check_needed`：公式依赖芯片系列需查手册（如 BRR 除法）；
    - `review_cue` / `heuristic_*` / `*_level_*`：词法线索提示，须结合上下文排除误报，**不可直接当铁证改代码**。

## §2 八维错误模式与证据分级

### ① 寄存器系列混淆（D1）

典型错误（摘自总纲一线实测）：
- F1 把 `RCC_APB2Periph_GPIOB` 写成 `RCC_APB2Periph_AFIO`，注释还写着「使能 GPIOB 时钟」——编译零报错，GPIO 完全不工作（AFIO 复用时钟开了但 GPIOB 外设时钟没开）。20 块工业网关板烧完 7 块起不来，根因也是时钟树配置/使能顺序错，特定批次 Flash 颗粒上直接「假死」。
- F1 用 `CRL/CRH`，F4/G0 用 `MODER/OTYPER/OSPEEDR/PUPDR`；F4 的 AF 编号要用 AFRL/AFRH，与 F1 重映射（AFIO_MAPR）完全不同。
- CH32 的 `I2C1->CTLR1` vs STM32 的 `I2C1->CR1`；把 STM32F4 的 USART2 布局用到 STM32G0（基址同为 `0x40004400`，但 F4 `0x00` 是 SR 而 G0 `0x00` 是 CR1！同样写偏移 `0x00` 读 bit7 轮询 TXE 在 G0 上变成轮询 CR1 中断位，编译零警告上电死等）。
- 单片机外设 HAL 模式：ESP32-S3 用只有 LOW_SPEED 的 `LEDC_HIGH_SPEED_MODE`。

人工核对动作：拿目标型号 SVD 与参考手册核对寄存器名、偏移地址与位定义，并检查 RCC 时钟使能顺序（先开外设时钟与总线时钟，再访问外设寄存器，必要时留时钟稳定延迟）。用 `embedded-register-verify` 对拍可抓 F4 布局套到 G0 这类位域错位（`svd-gate` 基准，**项目自述，未独立复现** `[自述]`：串口文本+电平只抓 11%，SVD 解码对 spec 抓 96%）。

### ② BRR / 分频寄存器非普通除法（D2）

- 常见错法：`USART1->BRR = PCLK / BAUD` 直接整数除法硬写。
- 实际差异：部分系列 `BRR[15:4]` 是整数部分、`[3:0]` 是小数部分（十六进制写法巧在 OVER16 下与整数分频等效，但在 OVER8 或小数位非 16 倍数对齐的系列不成立）；部分型号要求先写整数部分再写小数部分（写序反了会产生瞬态错误分频，第一帧数据丢失）；另有系列直接写整数分频值。
- I2C 上拉与速率同样要配套：I2C 按 100 kHz 选的上拉电阻，板子实际跑 400 kHz 时上升沿变缓导致偶发 ACK 错（参数计算走 `embedded-timing-calc`）。

### ③ 读写特性误用（D3）

- W1C（写 1 清零）标志位用 `STATUS |= (1<<FLAG)`：`|=` 先读寄存器，若此刻另一个标志位已是 1，写回时把它一并清零；正确做法是直接写掩码 `STATUS = (1<<FLAG)`（前提是直接写 1 清零语义，勿对 W1S 或普通 RW 套用）。
- 读即清零寄存器（如部分串口 RDR/DR、中断状态）做 `|=` / `&=` / `+=` 读改写：读的那一次已经把数据/标志清掉了。
- 保留位被写 1、只读写保护寄存器裸写、读写地址别名（同一个物理寄存器不同地址一个只写一个只读）被当成普通 RW 数组 `self.regs[addr] = val` 处理——D2D-Twin 黑盒基准（17 芯片 / 612 样本，**项目自述，未独立复现** `[自述]`）测出 RW 位域持久性仅 71.1%，读写地址别名失败率 100%（48/48），读即清零 95.8%，只读写保护失败 49.2%。

### ④ 时序缺失（D4）

- Flash 写使能/写状态寄存器后缺延时：W25Q32 写使能/状态写后缺约 50 ns 等待（或缺读状态寄存器 BUSY 位确认），反复擦写后可能锁死芯片。
- ADC 切通道后不等采样保持电容稳定：只改 SQR 立刻启动采样，结果偏差十几个 LSB；采样时间参数须结合源阻抗核算（`embedded-timing-calc` 有 ADC 源阻抗计算）。
- I2C 重复起始（Repeated Start）用「写—发 STOP—再 START 读」替代：支持原子重复起始的从机（寄存器地址指针类）会丢寄存器地址或复位状态机。
- SPI 连续收发不清接收缓冲区：`hspi3.Instance->DR = 0` 这种 16/32 位访问被总线拆成多次 8 位传输导致 MOSI 持续发 0xFF；纯轮询无超时死等（R104 可静态抓无 timeout 的 `while` 轮询）。

### ⑤ 错误处理是摆设（D5）

- 不查 I2C/SPI `HAL_..._Transmit/Receive` 返回值（R105 抓独立调用语句丢弃返回值的写法）；
- 上电初始化不读芯片 ID（WHO_AM_I / DEVID）核对型号与总线连通性，芯片没焊好或地址错也照常写寄存器；
- 配置完寄存器不回读确认（写后回读纪律）；
- 函数做了硬件写但恒 `return 0`（R105 辅助查纯 `return 0` 函数）或失败分支空 `if` 不处理。

### ⑥ 并发（D6）

- 临界区缺失：多字节计数器/环形缓冲头尾指针在中断与主循环同时读写未保护；
- 关中断段内调阻塞函数：R106 抓 `__disable_irq()` 与 `__enable_irq()` 之间的 `HAL_Delay/vTaskDelay/printf`（SysTick 中断被屏蔽时 `HAL_Delay` 会卡死）；
- `volatile` 滥用或缺失：共享标志加 `volatile` 只保证不被编译器缓存优化，不保证复合操作原子性（`g_cnt++` 依然要临界区或原子指令）；给寄存器指针加 `volatile` 时加错位置（`volatile uint32_t*` 与 `uint32_t volatile*` 等价，但 `uint32_t *volatile` 是指针本身易变）；
- CAN 邮箱/RT 邮箱状态被中断上下文打断改写。

### ⑦ 低功耗（D7）

- 进 STOP/STANDBY/deep-sleep 前未显式 `DeInit` 外设、未关外设时钟、未处理唤醒源引脚状态导致休眠电流降不下来（nRF52 功耗优化案例靠逐项排查把电流降到 1/740，达 12.2 µA）；
- 唤醒后无恢复逻辑：STM32 从 STOP 唤醒默认切回内部高速 HSI 时钟，PLL 没重新使能就恢复外设，UART 波特率全错；UART/Flash 时钟被关后访问寄存器直接硬 fault。

### ⑧ 量产依赖（D8）

- `printf` 未重定向或占栈过大：烧录后串口死寂连 Bootloader 打印都没有（量产 20 块板 7 块起不来的典型表象之一）；
- `assert` 在发布构建 `NDEBUG` 下被预处理器整句消除——尤其 `assert(init() == 0)` 这种把函数调用写进 `assert` 的写法，连 `init()` 本身都不执行（R108 静态确定可抓）；
- **注释与代码不符**：注释只是人写的说明，编译器只认代码。评审 AI 生成代码时永远以代码语句和寄存器实际值为准，不信注释。

## §3 R101–R108 静态规则命中条件与豁免口径

| 规则 | 默认严重度 | 静态命中条件（词法级，注释/字符串已剥离除 R101 注释比对） | 已做防误报豁免 |
|---|---|---|---|
| R101 | high / medium | a) 注释含 `GPIOx` 与「时钟」而对应代码行 `RCC...Clock` 调用的 GPIO 字母不含 x；b) 出现 `GPIOx->CRL/CRH` 或 `I2Cx->CTLR1`（每文件最多各 1 条） | R101a 只在该行/续行确实含 `RCC`+`Clock` 时比对；注释含正确 `GPIOB` 不报 |
| R102 | medium | `BRR = ... / ... ;` 或 `%` | 无运算符的宏赋值不报 |
| R103 | medium | `->SR/STS/STATUS/ISR |=`（每文件最多 1 条） | `#define` 宏定义行豁免 |
| R104 | medium | `while (...)` 条件含标志宏名或 `->SR/STS/STATUS`，且接下来 8 行无 `timeout/HAL_GetTick` | 条件或循环体内有 `timeout`/`HAL_GetTick` 超时保护不报 |
| R105 | medium / low | a) 行首直接是 `HAL_I2C_...Transmit/Receive(...)` 或 `HAL_SPI_Transmit/Receive` 丢弃返回值；b) 函数体内有指针写且所有 return 恒为 0 | `if (HAL_I2C_... != HAL_OK)` 或赋值接收返回值不报 a |
| R106 | high | `__disable_irq()` 之后到对应 `__enable_irq()`（或 20 行窗末）之间出现 `HAL_Delay/vTaskDelay/printf` | `__enable_irq` 后才出现的阻塞调用不报 |
| R107 | low | 文件含 `EnterSTOPMode/EnterSLEEPMode/deep_sleep_start` 等，但全文缺 `DeInit/deinit` 或缺 `Init/ClockConfig` | 全文同时有 Init 与 DeInit 词形不报（跨文件实现仍需人工确认） |
| R108 | medium / low | a) `assert(...)` 参数内剥离 `sizeof` 后仍含函数调用；b) 文件含裸 `printf(` 且无 `fputc/_write/__io_putchar` | `assert(x)` 纯变量判断不报 a（注意它仍会在 NDEBUG 消失，人工核查）；`snprintf` 因词边界不匹配不误报 b |

## §4 脚本查不了、必须人工/对拍补查的部分

1. **地址别名与精确位域属性**：词法审查不知道 `USART2` 基址在目标芯片上映射到哪版 IP，也不会读 SVD 的 `<access>`/`<modifiedWriteValues>`。把寄存器写代码送 `embedded-register-verify` 对拍 SVD（E13 W1C、E14 保留位写 1、E15 读写地址别名、E16 读即清零读改写）。
2. **时钟树与最终状态对 spec**：代码语法合法但波特率/PWM 频率错（外部基准案例称期望 20 kHz 实际 10 kHz 编译零报错——**项目自述，未独立复现** `[自述]`，非本技能本地实测），须算完整时钟链（PLL→AHB/APB 分频→外设定时器时钟）并回读寄存器最终状态核对，参考 `svd-gate` 的最终状态对 spec 思路（其 11%→96% 数字同为**项目自述，未独立复现**）。
3. **芯片勘误（Errata）与仿真器盲区**：Renode 等仿真器不校验 BRR、RCC 时钟门、USART UE/TE、GPIO 复用与 Flash 等待周期（定时器固定频率跑，串口照样打印 `boot ok`）；仿真通过绝不等于寄存器配置符合芯片物理。勘误按硅版本独立核对（可用 `hw-errata-check` 查已知种子与自建勘误库）。
4. **上下文依赖规则**：STM32 官方上下文实验表明，有原厂参考手册/HAL 上下文组能生成可运行代码，无上下文组失败且 token 消耗高出 15 倍；HIL 硬件在环测试把单次可用率从纯生成的低基线拉到约 80%，有人参与复核进一步收敛到 100%。所以 AI 驱动交付流程必须带「手册上下文 + SVD 对拍 + 真机或 HIL 回读验证」，不能只靠生成后看一眼。
