---
displayName: 嵌入式寄存器速查
name: embedded-register-lookup
version: 1.11.6
allowed-tools: Read, Bash, Glob, Grep
description: "Quick reference for common MCU peripheral registers: addresses, bit fields and typical values with datasheet section references."
license: MIT-0
examples_en:
  - What bits does TIM3 CR1 have
  - Which peripheral sits at 0x40000400
  - I want PSC = 71, what value goes into CR1
---



# 嵌入式寄存器查询器

按芯片的 SVD 文件查外设、寄存器、位域和复位值，做地址反查与寄存器值解码。每条结论带来源（文件、设备、版本）和证据标签。

## 何时使用

- 问某个外设寄存器的某一位是什么、复位值是多少
- 给一个地址，问它是哪个寄存器
- 给一个寄存器值，按位解码成各字段；或给位域赋值，算要写入的寄存器值
- 要位域掩码、位图布局或写读语义（如写 1 清零），方便写代码
- 问外设的中断号（如 USART1_IRQn / 中断向量 37），以及该开哪个 NVIC 使能位
- 要寄存器或位域的 C 宏定义（CMSIS 风格参考）
- 对比两颗芯片（或两份 SVD 文件）的同一寄存器；或整体对比一个外设变了什么（升级 Pack、移植代码）
- 按关键词查找，例如 "baud"、"DMA 通道"；可限定在某个外设内搜索
- 找不到 SVD 文件、不知道本机有哪些芯片可用（用 doctor / devices / --demo）
- 核对 SVD 文件本身：厂商、统计、文件哈希、质量问题（lint）
- 要把查询结果整理成文档或聊天里的表格（--format md）

## 何时不用

- 引脚复用、AF 功能表：SVD 不包含这些信息
- 手册章节、勘误、电气参数
- 检查代码里的寄存器写入是否正确：用 embedded-register-verify
- 配置语义的坑（上拉/采样时间/CPOL/低功耗/看门狗）：用 embedded-peripheral-pitfalls
- 故障已发生要按步骤定位根因（跑飞/不通/丢数据/卡死/起不来/低功耗）：用 embedded-debug-trees
- 写驱动代码、排查接线：用对应技能

## 命令

脚本路径相对于本 SKILL.md 所在目录。

```bash
python scripts/lookup.py lookup USART1.CR1.UE --chip STM32G431
python scripts/lookup.py lookup USART1->CR1 USART1.CR1 --svd ./STM32G431xx.svd
python scripts/lookup.py addr 0x4001380C --chip STM32G431
python scripts/lookup.py search baud --chip STM32G431
python scripts/lookup.py irq USART1 --chip STM32G431
python scripts/lookup.py decode RCC.CR 0x00040002 0x00000100 --chip STM32G431
python scripts/lookup.py decode GPIOA.IDR 0xFFFF --write --chip STM32F103C8
python scripts/lookup.py fields TIM1.CR1 --chip STM32G431
python scripts/lookup.py diagram TIM1.CR1 --chip STM32G431
python scripts/lookup.py set TIM1.CR1 CEN=1 DIR=1 --chip STM32G431
python scripts/lookup.py set FICR.DEVICEADDRTYPE DEVICEADDRTYPE=Public --chip NRF52840
python scripts/lookup.py macros USART1.CR1 --chip STM32G431
python scripts/lookup.py diff USART1.CR1 --chip-a STM32F103C8 --chip-b STM32G431
python scripts/lookup.py diff USART1 --chip-a STM32F103C8 --chip-b STM32G431
python scripts/lookup.py range 0x40013800 0x40013FFF --chip STM32G431
python scripts/lookup.py lint --chip STM32G431
python scripts/lookup.py info --chip STM32G431
python scripts/lookup.py list --chip STM32G431
python scripts/lookup.py devices --filter STM32F4
python scripts/lookup.py doctor
python scripts/lookup.py fields GPIOA.MODER --demo
```

- 没有 SVD 时先 `doctor`（各来源与数量）和 `devices`（本机芯片清单）；想立刻体验用 `--demo`（内置合成芯片，不是真实数据）。
- `lookup`、`fields`、`diagram`、`diff` 可一次给多个路径/寄存器（某个失败不影响其它）。
- **裸寄存器名**（AVR/MSP430/8051 风格）也能直接查：`lookup UCSR0B` 自动定位到 `USART0.UCSR0B`
  （整颗芯片重名时列出候选让你选外设）；`lookup UCSR0B.UDRIE0` 直接看位域；`decode UCSR0B 0x18` 同样可用。
- `set` 的值可以是数字（0x/0b/十进制），或字段的枚举名——**枚举名只在芯片 SVD 真的带 `enumeratedValues` 时可用**：Nordic nRF52 系列（5000+ 个位域有枚举，如 `DEVICEADDRTYPE=Public`）可用；STM32 全系 SVD 实测不带枚举（TIM1.CR1.DIR 之类只能写 `DIR=1`，写 `DIR=UP` 会明确报「该芯片 SVD 没给这个位域定义枚举值」并让你给数字，不会瞎猜）。默认以复位值为基准，`--from 数字` 可换基准。
- `decode --write` 与 `set` 会提示读-改-写陷阱：寄存器带写 1 清零等语义时，不要用 `reg |= x` 改其它位；读语义为"读后由硬件修改"（`readAction=modifyExternal`）时同样提示（回答时务必转告）。`lookup` 寄存器视图也会带同一条"读改写提示"（与核验器 E13 闭环）。
- `lookup` 寄存器时会列出**相关置位/清位寄存器**（如 `OUT0` → `OUTSET0/OUTCLR0/OUTTGL0`、`EM4WUPOL` → `EM4WUPOL_SET/_CLR`）；回答位操作类问题时优先建议用它们（避免读改写）。
- `irq` 会自动带出 NVIC 使能/清挂起寄存器与位，以及优先级字节（`NVIC.IPR9 第 1 字节`；SVD 里有 NVIC 数据时）；说"开中断"时把这条一起给用户。
- `diff` 给"外设.寄存器"做全字段对比；只给"外设名"做整体对比（默认只显示差异，`--all` 看全部）——升级 Pack、移植代码时用。
- `lint` 检查 SVD 质量问题（重叠、越界、重复名、复位值超宽、中断号冲突），可用 `--peripheral` 限定范围。
- `search` 可用 `--peripheral` 限定在某个外设内。
- 需要解析结果时加 `--format json`；要粘贴进文档或聊天时加 `--format md`（Markdown 表格）。
- 需要保存给用户时加 `--out 文件名`。
- 解析结果会缓存在本机（重复查询更快，SVD 改动自动失效；`ETK_NO_CACHE=1` 关闭）。
- 查询语法和各子命令的输出字段见 `references/query-syntax.md`。

## SVD 查找顺序

1. `--svd <路径>`
2. 项目根目录 `.etk/config.json` 中的 `svd` 或 `chip` 字段（从当前目录向上查找）
3. 项目内扫描：当前目录向下深度 ≤ 6 的 `*.svd`（跳过隐藏目录与依赖目录）；没给 `--chip` 时，唯一的 .svd 会被直接使用
4. 环境变量 `ETK_SVD_DIR` 指向的自备 SVD 目录（多个用系统路径分隔符分开）
5. 本机 Pack 缓存：`%LOCALAPPDATA%\Arm\Packs`（Windows）、`~/.arm/Packs`、`~/.cache/arm/packs`（Linux）、`~/Library/Caches/Arm/Packs`（macOS）
6. **SDK 自带缓存（自动发现）**：PlatformIO 包缓存、Arduino15（含 arduino-esp32 的 SVD，覆盖 ESP32 系列）、ESP-IDF（`IDF_PATH`）、Pico SDK（`PICO_SDK_PATH` 或 `~/.pico-sdk`）
7. 都找不到时返回 `E_SVD_NOT_FOUND`，并列出已尝试的位置；此时建议用户运行 `doctor` 查看具体原因

芯片名支持常见写法：`STM32G431RB`（自动去封装后缀）、`ESP32-S3`（自动去分隔符）、`nRF52840-DK`（反向前缀匹配文件名）。

找不到 SVD 时，告诉用户这几种办法：把 .svd 放进项目目录（会被自动扫描）、安装对应芯片的 CMSIS 设备包（Keil Pack Installer 可安装）、用 `ETK_SVD_DIR` 指向自备 SVD 目录、或用 `--svd` 指定文件；已装 PlatformIO / Arduino / ESP-IDF / Pico SDK 的话其自带 SVD 会被自动发现。不要凭记忆补寄存器定义。

## 怎么回答

- 直接引用结果中的寄存器名、地址、位域位置和复位值。
- 带上 `source` 中的文件名和设备名，让用户知道依据是哪份 SVD。
- 标签为"已核验"时说明依据是 SVD 本身。
- 地址落在保留区或没有寄存器定义时，直接说明"SVD 中未定义"，不要推测用途。
- `set` 结果里有 `notes`（如只读位域、读-改-写陷阱）时，把提醒转告用户。
- `irq` 结果带 `nvic` 时，连同"使能位/清挂起位/优先级字节"一起告诉用户，方便直接写 NVIC 代码。
- `diff` 结论要说明两侧各来自哪份 SVD 文件；外设整体对比（diff_peripheral）要概括"新增/改名/位位置迁移"。
- 英文描述里的常见术语（如 prescaler、pending、preload）可用 `references/glossary.md` 对照后用中文解释。
- 结果中有 `warnings` 时，简要告诉用户哪些内容被跳过（如某个位域位置缺失）。

## 与寄存器核验器配合（查 → 写 → 验）

本技能是"查"，`embedded-register-verify` 是"验"，两者共用同一份 SVD 与查找/缓存规则：

- 写寄存器代码前，用本技能取事实（位域、掩码、复位值、枚举、写读语义）。
- 写完（尤其是 AI 生成的代码）后用核验器检查；核验报告的每条问题都带 `next` 字段——
  里面是**可直接执行的百事通命令**，用来展开寄存器实况。
- 核验器发现的问题想深挖时，用 `next` 里的命令（如 `lookup USART1.CR1`）；反之写代码前
  要确认某个值/位，直接用本技能查。

## 限制

- 只查 SVD 中定义的内容。引脚复用、时钟树、手册勘误不在范围内。
- `diff` 要求两侧都能解析到同一路径的寄存器，缺任一侧会报错并注明是 A 还是 B 侧。
- `macros` 生成 CMSIS 风格参考宏，宏名含外设实例名（如 `USART1_CR1_UE_Pos`）；厂商头文件常用外设类型名，对照时注意命名差异。
- 中断名按 SVD 原样输出（ST 的 SVD 里就是 `USART1`，不带 `_IRQn` 后缀）。
- `--demo` 用的是内置合成芯片（ETK-DEMO），只用于试用与演示，绝不能当作真实芯片的依据；输出里会带"合成数据"警告。
- `lint` 只做从 SVD 自身数据可判定的检查（重叠、越界、重复名等），不核对电气参数与手册。
- 厂商 SVD 质量参差。发现明显错误时说明"以 SVD 为准，建议对照手册核对"；也可用 `lint` 给出证据。
- 只读：不修改用户文件，不联网。
- SVD 支持范围与已知缺口见 `references/svd-support.md`。

### SVD 能力边界（五条禁推断 + 误差率）

SVD 只描述寄存器地址、位域、复位值与部分访问属性，**不含或不足以判定以下 5 类事实**，查完寄存器后不得据此推断硬件行为：

1. **勘误（Errata）**：芯片版本硅片缺陷与规避措施，须查官方 Errata Sheet。
2. **解锁序列**：解保护/解锁写的先后顺序与前置位（如 Flash/备份域），须按参考手册步骤执行并回读。
3. **CRC 剔除规则**：参与 CRC 的字节区间与保留字节剔除口径（例如剔除 0x7F 保留字节只算 99 字节），以手册 CRC 章节为准。
4. **动态地址时序**：运行中改地址/分频等配置的生效帧与时机（例如改从机地址后 `0x87`/`0x97` 命令何时生效），须回手册时序章节并实测。
5. **读写别名映射**：同地址读写不同物理含义或读即清零等副作用，SVD 的 `access` 只给粗标签，须看手册寄存器语义表。

此外，SVD 本身有误差：stm32-rs 社区经验估计错误率约 **15%–20%**（社区自述经验值，非本工具实测），单型号人工校验约需 **40 人时**。命令输出已默认附带 `capabilityLimits`（JSON）与文本尾注（text/md），引用查询结果时把关键边界一并转告用户。

## 输出落盘回读与风险标签（A1 / A15）

- **风险标签（A15）**：`Read-Only / Headless`——脚本只读取 SVD 并打印或写出报告文件，不读写真实硬件寄存器（`--write` 仅切换「写入方视角」提示，不是写硬件）；带 `--out FILE` 时属于本地报告落盘（`Local-File-Write`）。
- **A1 写后回读步骤**：使用 `--out` 把结果写入文件后，须重新读取该文件确认非空、首行包含目标寄存器名/地址摘要，且末尾含 `SVD 能力边界` 提醒；或用不带 `--out` 的标准输出对照核对，未回读前不将落盘文件转发给评审。
## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：给位域 `set` 一个超位宽的值（例如 2 位字段写 `9`），想把十六进制直接塞进掩码  
  **绕法**：脚本会因「超出位域」拒绝并退出非零（tests/test_lookup.py）；先查字段位宽或改按枚举名赋值。
- **失效**：把字段名写错（如 `MODER0` 而非 `MODE0`）后只看报错码就放弃，误以为芯片没这个位域  
  **绕法**：报错含 `E_FIELD_NOT_FOUND` 与「你可能要找」建议列表，按建议核对字段名再重跑。
- **失效**：拿查询结果直接当「这颗芯片没有勘误/解锁序列/动态地址坑」的依据  
  **绕法**：SVD 只描述寄存器定义；输出末尾的能力边界提醒（`capabilityLimits`）明示勘误、解锁序列、CRC 剔除、动态地址时序与读写别名 5 项不在 SVD 内。

## 能力边界

- **明确不做**：不判断写入值是否合法或初始化顺序是否正确（归 embedded-register-verify）；不提供芯片勘误、解锁序列、CRC 保留字节剔除、动态地址生效时序与读写别名完整语义。
- **已知限制**：查询准确性取决于本机 SVD 文件来源与完整度，SVD 本身可能存在建模遗漏或误差；部分芯片无枚举值时只能给出数值位域解析。
- **证据强度**：位域解析与结构化 capabilityLimits 输出经本地测试 [实测]；SVD 社区自述误差率约 15%–20% [自述]，未经第三方审核，不宣称已审核。
