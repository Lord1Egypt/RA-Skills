---
displayName: 波形离线判读
name: embedded-waveform-decode
version: 1.0.5
description: "Decodes logic-analyzer VCD/CSV exports offline: UART frames and baud error, I2C ACK/NACK and clock stretching, SPI CPOL/CPHA and CS framing, emitted as a frame table."
license: MIT-0
examples_en:
  - The I2C slave keeps NACKing; here is the logic-analyzer export
  - SPI always reads 0xFF — is CPOL/CPHA wrong
  - UART output is garbage; what is the actual baud rate
---



# 波形离线判读

工程师 28% 的时间在做硬件联调与信号抓取。本技能不接仪器，只把已经导出的波形文件解码成**帧表 + 判据**，让「抓完波形还得人眼数位」变成一条命令。

## 何时使用

- I2C 从机不响应、地址/数据 NACK、SDA/SCL 被拉死
- SPI 读回全 0xFF/0x00，怀疑 CPOL/CPHA 或 CS 时序
- UART 乱码，想知道实测波特率与偏差
- 已经有了 `.vcd` / `.csv` 导出，想批量核对多帧

## 何时不用

- 还没有波形文件 → 先用逻辑分析仪/PulseView 抓，或让用户导出 CSV
- 只有示波器模拟波形（上升沿/振铃/眼图）→ 本工具只做数字逻辑，不做模拟信号判读
- 要判断器件内部状态/寄存器值 → 用 embedded-register-lookup / verify
- 要按症状走排障树 → 用 embedded-debug-trees（comm 树的第二层会转介到本技能）

## 命令

```bash
# UART：给数据通道与配置波特率

python scripts/waveform.py uart capture.vcd --channel D0 --baud 115200

# I2C：给 SCL/SDA 与配置频率（频率可选）
python scripts/waveform.py i2c capture.csv --scl D0 --sda D1 --freq 400000

# SPI：给 SCK/MOSI/CS 与模式
python scripts/waveform.py spi capture.vcd --sck D0 --mosi D1 --cs D2 --cpol 0 --cpha 0

# 输出统一证据报告 / Markdown
python scripts/waveform.py i2c capture.csv --scl D0 --sda D1 --report-json r.json --md-out r.md

# .sr 默认最多 20M 采样；可调大（内存/耗时自付）
python scripts/waveform.py --max-samples 50000000 uart big.sr --channel D0 --baud 115200
```

- VCD：标准 `$timescale` / `$var` / 值变化；时间自动换算成秒。
- CSV：第一列时间（支持 `s/ms/us/ns`），其余列通道名；`x/z/-` 视为无跳变。
- `.sr`：**原生解析**（zip 内 `metadata` + `logic-1-*` 原始采样；probe1=bit0，按 `unitsize` 取采样；默认读前 20M 采样），不用先转 CSV。

## 判据

| 规则 | 级别 | 触发 |
|---|---|---|
| UART-FRAME-001 | 高 | 停止位不是高电平（帧错误） |
| UART-BAUD-001 | 中 | 实测波特率与配置偏差 > 2% |
| I2C-NACK-001 | 高 | 地址或数据帧第 9 个时钟为 NACK |
| I2C-FREQ-001 | 中 | 实测 SCL 与配置偏差 > 10% |
| I2C-STRETCH-001 | 中 | SCL 低电平异常长（时钟拉伸/从机卡住） |
| I2C-INCOMPLETE-001 | 中 | STOP 前有未满 8 位的残帧 |
| SPI-CS-001 | 高 | SCK 有边沿但 CS 未拉低 |
| SPI-BITS-001 | 中 | 采样位数不是 8 的整数倍 |
| SPI-MODE-001 | 中 | MOSI 解码全 0x00/0xFF（可能模式错/从机未驱动） |

## 输出

```text
协议：I2C（实测 SCL 392.0 kHz）
帧表：
  #1 W 0x50 ACK
  #2 DATA 0x00 NACK
判据：
  [high] I2C-NACK-001 第 2 帧 NACK（数据）（t=0.000012300）
```

`--json` 输出完整帧表与 findings；`--report-json` 输出 `etk-report/1.0`（含置信度与未验证项）。

## 边界（照实说）

- 只做数字逻辑解码，不做模拟波形（上升沿、振铃、眼图）判读。
- 采样率不足时边沿会丢，解码结果不可信；工具不会自动检测采样率是否够（需用户核对导出设置）。
- I2C 只解 7 位地址；10 位地址、SMBus PEC 不解析。
- SPI 只按给定 CPOL/CPHA 采样；模式是否真的配错，需要对比两种模式的结果或从机手册。
- 没有 CS 通道时无法判断帧边界，会明确提示 `SPI-CS-002`。
- 波形里的毛刺/亚稳态不单独判定；当前只报 ACK/帧/频率/位宽这类可复算的结论。
- VCD 支持层级作用域：同名信号（如 `tb.tx` 与 `tb.dut.tx`）必须写全路径；裸名有歧义时直接报错，不混用。
- 真实仪器抓包（sigrok-dumps，2026-12-03）：`atmel_at24c128` 的 I2C `.sr` 解出地址 **0x50**（AT24C128 地址）与 EEPROM 读写帧；`ssd1306-spi.sr` 解出 SSD1306 初始化序列 `0xAE/0x20 0x10/0xB0/0x81 0xFF/0xA8 0x3F…`。
- `.sr` 默认只读前 20M 采样（约 2s@10MHz）；超长抓包建议用 `sigrok-cli` 导出 CSV 或截取后再分析。
- 零延迟 RTL 里 SCL 与 SDA 可能同刻变化：START/STOP 现在要求 SCL 在事件后仍为高，避免把 SCL 下降误判成 START；采样取边沿前值（真实硬件的 setup 语义）。RTL 从机若在上升沿同刻才驱动 ACK，可能需要加 1 个时间单位延迟后再抓。
