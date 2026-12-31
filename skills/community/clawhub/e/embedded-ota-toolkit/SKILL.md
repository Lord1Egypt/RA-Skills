---
displayName: 嵌入式OTA升级工具包
name: embedded-ota-toolkit
version: 1.3.4
allowed-tools: Read, Write, Bash, Glob, Grep
description: "Anti-brick toolkit for MCU firmware upgrades: 15-rule IAP/OTA code audit (VTOR, interrupts, CRC, watchdog) with paste-ready fixes, plus CRC helpers, partition planning with compile-time overflow check, image packaging and verification, and an HTML report."
license: MIT-0
examples_en:
  - It hangs right after jumping to the new firmware
  - Plan the bootloader and app partitions for me
  - Should the upgrade image carry a CRC, and over which range
---



# 嵌入式 OTA / Bootloader 升级工具包

两个工具，一件事：**让固件升级别变砖**。

- `ota_audit.py` —— 审计侧：静态扫描升级代码，按高危/中危/低危报出防砖漏洞（不编译、不接硬件）
- `ota_tool.py` —— 工具侧：算 CRC、生成 64 字节镜像头、算分区表、打包 `.pkg`、校验包

**平台覆盖**：审计侧面向 **Cortex-M 全家族**（ST STM32 / GD32 / CH32 / APM32 / Nordic nRF5x / NXP / 瑞萨 RA…）、**RISC-V**，以及 **Arduino / ESP8266 框架层**（ESP32 用 Arduino 框架时命名词汇与 ESP-IDF 完全不同，单独适配）。规则信号同时认 ST HAL、GD32 FMC、Nordic nrfx、ESP-IDF、Zephyr、MCUboot、Arduino/ESP8266 与通用命名。工具侧（`ota_tool.py`）是**纯字节运算，与芯片平台完全无关**。详见下方「平台适用性」。

## 什么场景该用它

- **升级后一进中断就死**：跳转 APP 前忘了 `SCB->VTOR` 重定位，APP 的中断全跳到 bootloader 向量表 —— 规则 1 专抓
- **分层升级的砖机事故**：APP 分区是空的/烧了一半照跳，直接 hardfault —— 规则 3
- **“升级完能启动但逻辑错乱”**：收到的数据没校验就写 flash，传输误码变成固件 —— 规则 4
- **升级中途被看门狗打断**：擦写几秒钟不喂狗，失败一次多一次变砖机会 —— 规则 6
- **"升级成功但固件是坏的"**：NOR flash 只能把 1 写成 0，目标页没先擦就写 —— 规则 14
- **打包不知道头里放什么**：给你一个工业上够用的 64 字节镜像头格式 + 生成器 + 校验器

## 30 秒看效果

喂入一段真实风格的 IAP 跳转 + 升级写入代码：

```c
/* bootloader.c */
#define APP_BASE 0x08008000

void iap_load_app(void) {
    typedef void (*app_fn)(void);
    app_fn app = (app_fn)APP_BASE;
    __set_MSP(*(volatile uint32_t *)APP_BASE);
    app();
}

void ota_write_image(uint8_t *buf, uint32_t len) {
    flash_erase(0x08008100);
    flash_write(APP_BASE, buf, len);
    HAL_Delay(100);
}
```

审计输出（**评分 49/100**，4 高危 4 中危 3 低危）：

| 规则 | 级别 | 位置 | 问题 |
|------|------|------|------|
| R1 | 🔴 高危 | L7 | 跳转 APP 前未重定位中断向量表（全文无 `SCB->VTOR`） |
| R2 | 🔴 高危 | L7 | 跳转前未关闭中断（无 `__disable_irq`） |
| R3 | 🔴 高危 | L7 | 跳转前未校验 APP 有效性（无栈顶/向量表检查） |
| R4 | 🔴 高危 | L13 | 升级数据无完整性校验（写 flash 但无 CRC） |
| R5 | 🟡 中危 | L12 | 擦除地址 `0x08008100` 非 1K/2K/4K 整数倍 |
| R7 | 🟡 中危 | L12 | 分区地址硬编码（裸 `0x08xxxxxx`） |
| R9 | 🟡 中危 | 全文 | 无防降级版本校验 |
| R10 | 🟡 中危 | 全文 | 升级状态未持久化（掉电无法续传） |
| R11 | 🟢 低危 | L13 | flash 写未检查返回值 |
| R12 | 🟢 低危 | 全文 | 升级流程无进度输出 |
| R13 | 🟢 低危 | L14 | 升级流程中存在硬编码延时 |

## 快速上手

**审计**

```bash
python ota_audit.py bootloader.c                     # 单文件
python ota_audit.py bootloader.c high                # 只看高危
python ota_audit.py sketch.ino                       # Arduino 草图（.ino/.pde 均可）
python ota_audit.py --dir ./boot                     # 整个目录（.c/.h/.cpp/.hpp/.cc/.cxx/.ino/.pde）
python ota_audit.py --dir ./boot --html report.html  # 生成中文 HTML 报告
python ota_audit.py --dir ./boot --fail-under 80     # CI 门禁：整体分低于 80 就返回 1
```

exit code：0=无问题、1=有问题、2=用法/内部错误（CI 友好；配合 `--fail-under N` 可按分数卡门禁）。

**打包**

```bash
# 1) 算 CRC

python ota_tool.py crc app.bin

# 2) 规划分区（生成 .h，含编译期溢出断言）
python ota_tool.py layout --flash 256K --align 2K boot:32K app:96K app_bak:96K cfg:8K --out partition.h

# 3) 打包（bin + 64B 镜像头），顺带生成 MCU 侧头文件
python ota_tool.py pack app.bin -o app.pkg --addr 0x08008000 --ver 1.2.3 --hw-id 0x0001 --emit-header

# 4) 校验（可指定期望板型/地址，防串板）
python ota_tool.py verify app.pkg --hw-id 0x0001 --addr 0x08008000
```

exit code：0=成功、1=校验不通过、2=用法错误。

> 工具扫不出的部分别漏了：`references/ota-checklist.md` 是上板前的人工自检清单（含断电/断连/错包三类必做故障注入），且逐条标注了哪些已被哪条规则覆盖（`[R1]`…`[R15]`）、哪些必须上真板（`[HIL]`）。

## 新项目端到端路径（毕设/从零起步照这个顺序）

1. **规划分区**：`ota_tool.py layout` 算出分区表并生成 `partition.h`（含编译期溢出断言），bootloader/APP 都从这里取地址宏，别再手写裸地址
2. **写完升级代码先自查**：`ota_audit.py bootloader.c --html report.html`，把高危清到 0、整体分 ≥80 再上板；报告里每条问题都附可直接粘贴的修复代码
3. **打包交付**：`ota_tool.py pack app.bin --emit-header` 出 `.pkg` + MCU 侧解析头文件
4. **上板前最后一步**：`ota_tool.py verify app.pkg --hw-id 0x0001 --addr 0x08008000` 确认包完整、板型/地址没串；真板再过一遍 `references/ota-checklist.md` 的断电/断连/错包三类故障注入

## 按任务读哪册

主文档只放「怎么用」。判据、证据、包格式都在分册，按需读：

| 你在做什么 | 读哪册 | 那一册解决什么 |
|---|---|---|
| 改 bootloader / 升级代码，想先知道会被判什么 | [A 审计规则](references/audit-rules.md) | 15 条规则逐条给一句话判据 + 触发条件 |
| 报告说我有问题，但我觉得写得对 | [A 审计规则](references/audit-rules.md) 的「判定口径」 | 语境门控、跨文件降级、框架代管转 notes 的规则 |
| 质疑某条规则是否太严 / 想加新规则 | [B 证据基础](references/evidence-base.md) | 真实语料实测结果与误报边界 |
| 写 MCU 侧解析代码 / 自己做打包工具 | [C 包格式](references/package-format.md) | 64 字节镜像头字段表、CRC 位置、输出格式 |
| 想知道这套东西不能做什么 | 下面「可靠性与已知边界」 | 诚实清单，不夸大 |

## 平台适用性（诚实版）

分三层说清楚，避免"以为能用在某平台、其实只认 STM32 写法"：

| 层 | 适用范围 | 说明 |
|---|---|---|
| **工具侧** `ota_tool.py` | **任意平台** | CRC32/CRC16/MD5/SHA256、64B 镜像头、分区表算术、打包与校验——纯字节运算，与 MCU 架构无关 |
| **审计·架构级规则** R1 R2 R3 R8 R9 R12 | **Cortex-M 全家族 + RISC-V** | 用架构标准写法判定：`SCB->VTOR` / `__set_MSP` / `__disable_irq` / `CPSID i`（全 Cortex-M 通用）；RISC-V 认 `csrw mtvec` |
| **审计·外设级规则** R4 R5 R6 R7 R11 R13 R14 R15 | **取决于平台命名** | 已覆盖 ST HAL/SPL、GD32 FMC、Nordic nrfx、ESP-IDF、Zephyr/MCUboot、**Arduino/ESP8266** 与通用命名（`flash_write` / `flash_erase` / `*_erase_sector`） |
| **审计·框架层适配** | **Arduino / ESP8266** | 命名词汇与 ESP-IDF **完全不是一套**，单独适配 |

**框架层（Arduino / ESP8266）具体认什么**：

| 用途 | 识别的写法 |
|---|---|
| OTA 语境 | `ArduinoOTA`、`ESPhttpUpdate`、`httpUpdate`、`Update.begin(` / `Updater.write(` 等点号成员调用 |
| flash 写（R11/R14/R4） | `Update.write(...)` / `Updater.write(...)`（返回已写字节数，失败须判） |
| 完整性校验（R4 豁免） | `Update.end(true)`、`Update.setMD5(...)`——库内已完成比对 |
| 看门狗（R6/R15） | `ESP.wdtDisable(` / `ESP.wdtEnable(` / `ESP.wdtFeed(` |
| 日志（R12） | `Serial.print` / `println` / `printf` / `write`（点号形态） |
| 超时（R8） | `millis()` / `micros()`，以及 `while (client.connected())` 这类**链路等待** |
| 状态持久化（R10） | `Preferences` / `prefs.put*` / `nvs_set_*` / `EEPROM.write` |
| 扫描范围 | `.ino` / `.pde` 已纳入 `--dir` 目录扫描（早前会被整个跳过） |

**平台识别**：报告会标出识别到的平台（`arduino` / `stm32` / `gd32` / `ch32` / `nordic` / `esp-idf` / `zephyr` / `rt-thread` / `riscv` / `cortex-m`），便于判断结论可信度。识别**只用于标注，不参与打分**。`arduino` 判定**排在 `esp-idf` 之前**——ESP32 用 Arduino 框架时同样含 `esp_*` 调用，不先判框架层会被误标成 ESP-IDF。

**已知平台限制（照实说，不粉饰）**：

- **R7（裸 flash 地址）只认 `0x08xxxxxx` 系**——即 ST / GD32 / CH32 / APM32 这类 flash 映射到 `0x08000000` 的芯片。nRF52（基址 `0x00000000`）、ESP32（`0x10000`）上**不报，属漏报而非误报**。
- **ESP32 没有 `SCB->VTOR` 语义**（启动走 image header + MMU，不是重定位向量表），R1/R2/R3 不适用；工具也不会误报（已实测）。
- **框架托管型 bootloader**（mbed-bootloader，跳转交给 `mbed_start_application()`）本文件不含跳转三步，输出 notes 提示而非报缺失。
- **Arduino 只审 sketch 层，不审库内部**：擦除与校验都在 `Update` 库里，sketch 里看不见。所以 R14 在 Arduino 上改出 notes（不再当问题报）、R4 靠 `Update.end(true)` 作为"库内已校验"的证据。**换句话说：Arduino 上"没报 R4/R14"只代表 sketch 没漏做，不代表库本身没问题**——库版本的行为要自己核对。
- **AVR Arduino（Uno / Nano / Mega）天然不适用**：AVR 没有自升级代码（bootloader 是 optiboot，靠串口 STK500 烧写），sketch 里不存在 OTA 流程。这类文件判定为非 OTA 语境、得 100 分，属于**"没有可审计对象"而不是"代码安全"**，别误读。
- **不宣称"全覆盖"**：若某平台的 flash/看门狗 API 命名不在信号表内，相应规则**会静默不触发**（得出虚高的分）。拿不准时直接看 JSON 的 `signals` 字段确认信号是否被认出。

> 空口说跨平台不算数——见下节「跨平台召回验证」：四个平台各写一个真实风格的坏 bootloader，实测全部命中。

## 可靠性与已知边界

- **190 项测试断言**（145 审计 + 45 工具，tests/）全部通过，每条规则配正反例；含「写法规范的 bootloader 应零命中」的防误报底线测试，以及从真实开源代码暴露的写法形态固化成的回归用例（向量表初始化不算跳转、HAL 函数定义不报 R11、宏里的 flash 写不报 R11、菜单/LED 反馈算进度输出、跨文件降级正反例、**Nordic/ESP-IDF/RISC-V/GD32 四个平台的召回用例**、**Arduino/ESP8266 框架层的 26 条用例**——含"坏草图必须比好草图低 10 分以上"的鉴别力断言）
- **去噪**：块注释/行注释/字符串字面量内的代码不计入信号（`// jump_to_app()` 不会误触发）；`asm volatile("mov pc, …")` 这类内联汇编里的跳转**单独抽取识别**，不会被去噪误杀
- 已知边界（有意取舍）：本包是**静态文本分析**，不做数据流/控制流分析——「校验在别的文件里做」「分区状态由 partition 模块管」这类跨文件分工，会在本文件报出**低危待人工确认**（不再直接按高危断言）；规则 5 只认常量擦除地址，宏地址不判；规则 7 每文件只报一次（避免刷屏）；跳转写在纯汇编文件（`.s`/`.asm`）时不扫
- **门控范围**：规则 1–3 仅在检测到跳转迹象时判定；规则 4、6、8–15 均以「OTA 语境（`ota` / `iap` / `dfu` / `firmware` / `upgrade` / `bootloader` 关键字，允许下划线前缀与驼峰前缀；或跳转迹象）」为门控，普通业务代码不触发（例如非升级代码里的 `HAL_Delay`、普通参数存储里的 `flash_write` 都不会被报成升级隐患）；**规则 5（擦除未对齐）与规则 7（裸 flash 地址）属于通用 flash 卫生检查，凡出现即报，不限于升级代码**——但 R7 只认 `0x08xxxxxx` 系地址
- **平台边界**：架构级规则（R1–R3、R8、R9、R12）跨 Cortex-M 全家族与 RISC-V；外设级规则的信号覆盖 ST HAL/SPL、GD32 FMC、Nordic nrfx、ESP-IDF、Zephyr/MCUboot、Arduino/ESP8266 与通用命名。遇到未覆盖的平台 API 命名时规则会**静默不触发**，请核对 JSON 的 `signals` 字段（详见「平台适用性」）
- **框架层边界（照实写）**：Arduino 的擦除/校验在 `Update` 库内部，sketch 里看不见——R14 改出不计分提示，R4 以 `Update.end(true)` 为库内校验证据；AVR（Uno/Nano/Mega）无自升级代码，**天然不适用**，得 100 分是"没有可审计对象"而非"代码安全"
- 不替代上板实测与硬件在环（HIL）验证；升级链路正确性最终以真板打断电、断连、错包三类故障的实测为准

## 文件结构

```
embedded-ota-toolkit/
├── SKILL.md
├── ota_audit.py            # 审计引擎（15 条规则 + 提示 + HTML 报告）
├── ota_tool.py             # 工具集（crc/layout/pack/verify）
├── references/
│   └── references/ota-checklist.md    # 人工自检清单（上板前过一遍）
└── tests/
    ├── tests/test_ota_audit.py
    └── tests/test_ota_tool.py
```

## 产物生成回读与覆盖风险（A1 / A15）

- **风险标签（A15）**：`ota_audit.py` 静态审查为 `Read-Only / Headless`；`ota_tool.py` 生成 OTA 镜像/分区头文件为 `Local-File-Write`，带 `--force` 覆盖已有文件时升级为 `Overwrite-Existing`（覆盖前必须先备份原文件或确认版本库可还原）。
- **A1 镜像/头文件写后回读**：生成 `.bin` 镜像或分区 `.h` 文件后，退出码 0 不等于内容无误——必须重新读取文件：① 核对文件大小等于各分区与填充的预期字节数；② 重新解析头文件中的 `*_OFFSET`/`*_SIZE` 宏或镜像分区表字段，与目标布局逐项比对；③ 记录生成镜像的 SHA-256 与字节数写入交付单。未通过回读比对的镜像严禁发往烧录环节。
## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言、报错分支与已记录踩坑（标注对应测试文件可追溯）；标「待积累」的条目为当前尚无现场失败样本记录的部分，不虚编。

- **失效**：用宏名（如 `flash_erase(APP_SECTOR_ADDR)`）传擦除地址后看到规则 5 对齐检查没报，就以为扇区对齐没问题（`test_macro_addr_not_checked` 明确宏实参不查对齐）  
  **绕法**：规则 5 只静态识别十六进制字面量地址；宏封装地址必须人工核对链接脚本分区起始地址与 flash 页/扇区对齐，不能依赖静态扫描兜底（`tests/test_ota_audit.py`）。
- **失效**：发现同一文件多处裸写 flash 地址只报了 1 条规则 7，以为只有那一处有问题（`test_reported_once_only` 规定同文件同规则去重只报 1 次）  
  **绕法**：规则 7 按文件去重报告，修掉报告位置后须重跑审计确认剩余裸地址，直到该规则彻底清零。
- **失效**：把写在注释或字符串里的代码当成真实风险，或者反过来在非 OTA 业务循环里纠结规则 8 没报（测试验证注释剥离、`#define` 行与比较语境豁免、非 OTA 上下文跳过）  
  **绕法**：审计器先做注释/字符串剥离并豁免 `#define` 与掩码比较行；规则 8 无超时 `while` 等待只在 OTA 上下文判定，业务循环仍需自行保证超时退出，不能因未报警就写死等。
- **失效**：分区 `.h` 字符串断言全过就交付，结果 `*_SIZE` 与 `FLASH_TOTAL_SIZE` 宏被输出成 `32Ku`（把人类可读单位串 `format_size()` 拼了 `u`），gcc 直接报 `invalid suffix 'Ku' on integer constant`（`test_layout_to_c_gcc_compile_both_branches` 实测抓出）  
  **绕法**：C 宏与结构体初值只输出十进制字节整数（可读 `32K` 写进行尾注释）；生成头文件后除回读宏值外，本机有 gcc 时必须跑一次 `gcc -fsyntax-only` 确认正常布局编译通过、溢出布局被 `OTA_LAYOUT_OVERFLOW` 阻断。

## 能力边界

- **明确不做**：本包为静态文本分析，不做跨文件数据流/控制流追踪，不保证跨文件分工的 OTA 逻辑绝对正确；规则 5 不检查宏定义的擦除地址，规则 7 同文件只报一次，纯汇编文件（.s/.asm）不扫描。
- **已知限制**：跨文件校验/分区状态管理会在本文件报低危待人工确认而非直接判高危；非 OTA 上下文的等待循环不报规则 8；`layout` 生成的溢出布局头文件在溢出分支只输出 `#error` 编译阻断（不输出静态断言 typedef），正常分支保留静态断言 typedef。
- **证据强度**：审计规则与工具函数经本地测试验证（191 passed / 0 failed [实测]，含生成头文件 gcc `-fsyntax-only` 真实编译正反分支测试）；平台规则条目含社区经验整理 [自述]，未经第三方审核，不宣称已审核。
