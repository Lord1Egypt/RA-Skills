# 分册 B：规则是怎么定出来的（真实语料实测）

这一册是 15 条规则的**证据基础**：拿真实的开源 bootloader 跑，看哪些规则命中、哪些误报，
再据此调整门控条件。

价值不在于「跑过多少项目」，而在于**每条规则的误报边界在哪、为什么那样收窄**。
用户质疑「这条规则是不是太严」时，答案在这一册。

## 真实开源语料实测（判定口径的依据）

这些口径不是拍脑袋定的：每处修正都来自在**真实生产级 bootloader** 上跑出来的具体结果。
语料仅本地实测、**未随包分发**（避免第三方许可证问题），仓库与文件路径写在 `references/CHANGELOG.md` 里，可自行复现。

### 一、不该报的（成熟工程 / 普通 flash 代码）

| 类别 | 样本 | 结果 |
|---|---|---|
| 双 Bank / swap 框架（MCUboot，多平台） | `loader.c` `image_validate.c` `swap_misc.c` `boot_serial.c` | **100 分零命中** |
|  | `bootutil_misc.c`（trailer/状态工具模块） | 98 分（2 条**低危待人工确认**：校验与版本比较在独立模块） |
| 安全 bootloader（wolfBoot） | `image.c` `libwolfboot.c` `loader.c` `update_flash.c` | **100 分零命中** |
|  | `boot_arm.c`（只负责跳转那一步） | 97 分（3 条**低危待人工确认**：跳转三步在别的文件） |
| 商用 DFU（Nordic nRF52） | Adafruit `main.c` `boards.c` `flash_nrf5x.c` | **100 分零命中** |
| 框架内置 OTA | ESP-IDF `esp_ota_ops.c` `bootloader_utility.c`、Zephyr `dfu/boot/mcuboot.c`、mbed-bootloader `main.cpp` | **100 分零命中** |
| 负向对照（本不该报） | littlefs `lfs.c`、SPIFFS、Zephyr `flash_map.c`、ESP-IDF NVS、STM32 HAL `stm32f1xx/f4xx_hal_flash.c` | 7 个文件全部 **100 分零误报** |

### 二、该报的（真实隐患）

| 样本 | 结果 |
|---|---|
| ST STM32Cube `IAP_Main`（F1 / F4 / F7 三系列） | **80 分**，命中 R1+R2（真隐患：跳转前既未设 VTOR 也未关中断，而 `HAL_Init()` 已使能 SysTick）+ R9 |

### 三、跨平台召回验证（自写最小坏样本，非第三方代码）

四个平台各写一个「故意有缺陷」的 bootloader，验证规则并非 STM32-only：

| 平台 | 样本用到的真实写法 | 期望命中 | 实得 |
|---|---|---|---|
| Nordic nRF52 | `nrfx_nvmc_words_write` / `nrfx_wdt_init` / 取 APP 向量后跳转 | R1 R2 R3 R4 R6 R8 R12 | 全中（**51 分**），且不误报 R7 |
| ESP-IDF | `esp_partition_write` / `esp_task_wdt_init` / `while(!rx){}` | R4 R6 R8 R14 | 全中，且**不误报** R1/R2/R3 |
| RISC-V（CH32V） | `csrw mtvec` / `FLASH_Program` | R2 R3 R4 R8 R12 | 全中，`csrw mtvec` 被认作向量表重定位 → **不报 R1** |
| GD32（FMC） | `fmc_page_erase(0x08008100)` / `fmc_word_program` | R4 R5 R7 R11 | 全中 |

### 四、框架层（Arduino / ESP8266）验证

框架层是早先完全漏掉的维度——**同一颗 ESP32，Arduino 写法与 ESP-IDF 写法命名词汇毫无重叠**。
同样用"自写故意写坏的样本"去撞（两份草图各自端到端跑引擎）：

| 样本 | 修复前 | 修复后 |
|---|---|---|
| 坏·Arduino-ESP32 HTTP OTA（`Update.begin/write/end` 返回值全不查、`ESP.wdtDisable()` 关了不管、无回滚、写完直接 `ESP.restart()`） | **99 分**，仅 1 条低危 | **82 分**，命中 R8 R9 R10 R11 R13 R15 |
| 好·同场景成熟写法（返回值必查 + `millis()` 超时护栏 + `Update.rollBack()` + `Preferences` 启动计数） | 100 分 | **96 分**（仅 R9——该草图**确实**没做防降级版本比较，属实） |
| 纯 `ArduinoOTA` 草图（`setup` 里 `begin`、`loop` 里 `handle`） | 100 分（**连 OTA 语境都判不出来，整套规则静默不触发**） | **99 分**（已正确判为 OTA 语境；仅 R12 无进度输出） |
| AVR（Uno）无 OTA 草图 | 100 分 | 100 分（**正确的不适用**：AVR 没有自升级代码） |

修复前那三个 99 / 100 / 100 正是这次要修的核心问题：**坏草图与好草图只差 1 分，等于没有鉴别力**。

**结论**：

- 成熟工程不会被误报刷屏（MCUboot / wolfBoot / Adafruit / ESP-IDF / Zephyr / mbed 全 100，或 97–98 的"待人工确认"）
- 官方 IAP 例程里的**真隐患被抓住**——ST 的 IAP 例子确实是「跳转三件套缺两件」，这不是误报，而是很多量产项目照抄它翻车的原因
- 仅有的"噪声"是跨文件分工产生的几条低危【需人工确认】，属可接受代价
- 纯自测不能算证据：首轮 102 项测试全绿时仍有 2 处真实误报；124 项全绿时，**跨平台召回其实是坏的**——`is_ota_ctx` 用了 `\b`，而真实代码里 `esp_ota_write` / `nrf_dfu_` 这类下划线前缀写法全都匹配不上，导致整套升级规则**静默不触发**（得出假的 100 分）。是这轮「拿四个平台的坏样本去撞」才逼出来的
- **同一个坑有第二个变体**：上一轮修的是"下划线前缀"（`esp_ota_write`），修完 140 项测试全绿，看起来干净了；但 **Arduino 侧其实完全没被覆盖**——`ArduinoOTA` 里 `OTA` 的前一字符是字母 `o`（**驼峰前缀**），同一套边界判定照样拒绝，纯 ArduinoOTA 草图连 OTA 语境都判不出来。**词边界不能只防一种形态**，这是拿 Arduino 坏样本去撞才现形的
- **框架层不是"架构层"的子集**：ESP-IDF 认得 ≠ Arduino 认得。命名族要按「架构 × 厂商 HAL × **框架层** × 语言风格（下划线/驼峰/点号）」多维切分，少一个维度就等于漏一块
