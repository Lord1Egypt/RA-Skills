---
displayName: Keil MDK 构建与链接
name: embedded-keil-build
description: "Keil MDK build and link troubleshooting: scatter files, memory layout, GCC-to-AC6 differences, optimization pitfalls and flash download failures, grounded in real projects."
version: 1.1.2
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
examples_en:
  - Keil builds fine but flashing fails with Flash Download failed
  - Switched to AC6 and got a pile of errors that AC5 never had
  - Changed the scatter file and the board no longer boots
---



<!-- quickstart: prompt-only -->

# Keil MDK 构建与链接

**定位**：只处理 Keil MDK（ARMCC / AC6 armclang）的**构建、链接、下载**环节问题。不替代代码审查（那是 code-reviewer 的事），不做通用 GCC 教程。

**数据来源**：`references/compiler-differences.md`（GCC/AC6/IAR 三编译器 16 条真实差异）+ 真实工程 `.uvprojx` / `.sct` 文件（NRF52840、STM32F103 BNO080 手套工程）+ 调试验证过的 Keil 烧录失败规则。

## 何时使用

- Keil 编译报链接错误（段溢出、符号未定义、地址冲突）
- GCC 编译通过，换 Keil AC6 就炸（或反过来）
- `-O0` 能跑、`-O2` 挂（或反过来）
- Flash Download failed - "Cortex-Mx" / 找不到下载算法
- 需要看懂或修改 `.sct` 分散加载文件

## 按问题类型进分册

本页是快路径（分清是哪一类）；确认类别后要具体报错、改法与判据，读对应分册：

| 问题 | 读哪一册 |
|---|---|
| 编译报错/告警差异、char 符号性、结构体对齐、`__weak`、浮点 printf | `references/compiler-differences.md` |
| 改 .sct、改 Flash/RAM 分区、OTA 双区偏移、函数放 RAM | `references/scatter-loading.md` |
| 链接报错（L6200E/L6218E/L6406E…）、启动文件、段放置、栈溢出 | `references/link-and-startup.md` |
| -O0 正常 -O2 挂、延时消失、volatile、浮点精度变化 | `references/optimization-traps.md` |

## 第 1 步：先分清是哪一类问题

| 现象 | 类别 | 往哪走 |
|---|---|---|
| 编译报错（语法/类型/告警） | 编译器差异 | 第 2 步 |
| 链接报错（段溢出/符号未定义） | 链接与 .sct | 第 3 步 |
| 编译下载都成功但运行异常 | 优化等级 | 第 4 步 |
| Flash Download failed / 找不到算法 | 下载配置 | 第 5 步 |
| 想改 Flash/RAM 布局 | .sct | 第 3 步 |

## 第 2 步：编译器差异（GCC → AC6）

查 `references/compiler-differences.md`，最高频五条：

1. **char 符号性**：ARM 上 AC6/IAR 默认 `char` 无符号，x86 GCC 默认有符号——移植最常见的静默坑。字节处理一律 `uint8_t`。
2. **结构体填充**：协议结构体直接 `sizeof` 当线上字节数 → A 编译器 12 字节、B 编译器 16 字节。显式 `packed`/`#pragma pack(1)`。
3. **对齐属性语法**：GCC `__attribute__((aligned))` vs AC6 `__align()`，移植需宏封装。
4. **printf 浮点**：Keil 默认 printf 不支持 `%f`，需勾选 Use float from library / 微库配置。
5. **弱符号与链接**：`__weak`（AC6）vs `__attribute__((weak))`（GCC），中断向量默认处理依赖它。

规则：**"A 编译器过了 B 编译器炸"先查这五条**，不要先改业务逻辑。

## 第 3 步：.sct 分散加载文件

Keil 的 `.sct` 定义 Flash/RAM 段布局。真实工程样例（STM32F103C8T6，64K Flash / 20K RAM）：

```
LR_IROM1 0x08000000 0x00010000  {          ; 加载区：起始地址 + 大小(64K)
  ER_IROM1 0x08000000 0x00010000  {        ; 执行区：Flash
   *.o (RESET, +First)                     ; 中断向量表必须放最前
   *(InRoot$$Sections)                     ; Keil 根区（复制初始化代码等）
   .ANY (+RO)                              ; 其余只读段（代码+常量）
   .ANY (+XO)                              ; 可执行只读段
  }
  RW_IRAM1 0x20000000 0x00005000  {        ; RAM 区(20K)
   .ANY (+RW +ZI)                          ; 已初始化数据 + 零初始化数据
  }
}
```

**排障动作**：

| 报错 | 检查 |
|---|---|
| 段溢出（`.ANY` 放不下） | 对比 `.sct` 里 size_region 与芯片真实容量，确认选对芯片型号 |
| 符号未定义 | 检查 `InRoot$$Sections` / 启动文件是否在工程里 |
| 地址错误/跑飞 | 中断向量 `(RESET, +First)` 是否仍在最前；VTOR 重定位是否匹配 |
| 自定义段没生效 | 用户段要用明确 section 名 + `.ANY` 优先级规则 |

**改 .sct 前先备份**，并用 `embedded-firmware-size`（专家内嵌）核对改后的 Flash/RAM 占用。

## 第 4 步：优化等级坑

`-O0` 正常 `-O2` 挂，按 `references/compiler-differences.md` 第二节查：

1. **volatile 缺失**：寄存器/ISR 共享变量没加 volatile，优化后被缓存到寄存器 → 用 `embedded-code-reviewer` 的 27 条规则先扫一遍
2. **空循环延时被删**：`for(i=0;i<1000;i++);` 被优化掉 → 用 volatile 或 DWT 周期计数器
3. **严格别名违规**：不同类型指针指向同一内存 → `-fno-strict-aliasing`（GCC）/ AC6 对应选项
4. **未定义行为被优化利用**：有符号溢出、数组越界在 -O2 下行为突变

## 第 5 步：Keil 烧录失败

```
Flash Download failed - "Cortex-Mx"
├─ 先测 SWD 四线 + 共地 + 供电（用 embedded-wiring-diagnosis 第1步）
├─ 降 SWD 时钟（4MHz → 1.8MHz）→ 成功：长线/接触问题
├─ 检查 Utilities → Use Target Driver 是否选对下载算法（选错芯片型号是头号原因）
├─ 检查 Flash 算法与芯片容量匹配（F103C8 按 64K 还是 128K 算法）
├─ 读选项字节看 RDP 读保护 → 先别急着解除：⚠️ 解除读保护（RDP 降级）在多数 STM32 上会触发全片擦除，固件与设备数据不可恢复；确认芯片型号与擦除后果、已备份并确认可重新烧录后再操作
└─ 内容 mismatch + 断电重上电又好 → SWD 连接不稳
   出处：嵌入式调试专家包 samples/f103_swd_flash_download_failed.md / samples/Flash-Download-Failed.md（跨包引用，本包不随附）
```

## 工具链就绪自检（A13：就绪项逐项列，未就绪给下一步）

动手编译或烧录前先做就绪核查，输出分两栏：**已就绪项（附实测证据路径/版本）**与**未就绪项（附可直接执行的下一步动作）**。不要把「可能装了」写成「已就绪」。

| 检查项 | 判定为「就绪」的证据 | 未就绪时的下一步动作（直接告诉用户） |
|---|---|---|
| Keil MDK / AC6 工具链 | 找到 `UV4.exe` 或 `armclang.exe` 实际路径并能 `--version`/查版本文件 | 确认 MDK 安装目录（默认 `C:\Keil_v5\ARM\ARMCLANG\bin`），未装则先装 MDK 与目标器件 Device Pack |
| 器件 Pack（DFP） | `.uvprojx` 的 `<Device>` 在本机 Pack 目录有对应 `.pdsc` / 头文件 | 打开 Pack Installer 安装对应厂商 Device Family Pack，或补齐 IncludePath |
| 工程文件与 `.sct` | 用户给的 `.uvprojx` 与 `.sct` 路径实际存在且可读 | 请用户给 `.uvprojx` 完整路径；单 `.sct` 问题先读分散加载文件本体 |
| 编译产物可写目录 | 工程 `Objects`/`Listings` 目录存在或可创建、磁盘未满 | 换非只读/非系统保护输出目录，检查杀毒占用 `.axf` |
| 烧录调试器（仅烧录步骤） | 对应驱动 DLL 在位、设备管理器/目标机未被占用 | 按「第 5 步」查 Flash Download 算法、连接占用与复位方式 |

规则：未做命令行实测时只能标「未实测验证」，烧录结果未经回读/复位验证不得写「已烧好」。详细编译差异见 `references/compiler-differences.md`。

## 工具协同

| 场景 | 配合工具 |
|---|---|
| 死机风险静态审查 | `embedded-code-reviewer` |
| Flash/RAM 占用核对 | `embedded-firmware-size` |
| 寄存器写入核验 | `embedded-register-verify` |
| 时钟/波特率计算 | `embedded-timing-calc` |
| 接线与 SWD 物理层 | `embedded-wiring-diagnosis` |
| 烧录失败日志族匹配 | 调试案例库的日志分析规则 |

## 边界声明

- 只覆盖 Keil MDK（ARMCC/AC6），GCC/CMake 工程用 GCC 线工具
- 编译器差异表是**静态知识**，不保证覆盖所有版本组合；遇到新差异请回灌 `references/compiler-differences.md`
- 不替代代码审查与真机调试；改 .sct 属于高风险操作，改前必须备份

**转介指针**

| 遇到的是 | 该去 |
|---|---|
| 代码逻辑死机风险（不是编不过） | `embedded-code-reviewer` |
| 固件体积超了、map 看哪块占的 | 需配独立的固件体积核算工具（本包不含） |
| 能编过但下不进板、连不上下载器 | `embedded-wiring-diagnosis` |
| 定时器/波特率该填多少 | `embedded-timing-calc` |

## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：从 GCC 工程迁到 Keil AC5/AC6 只改编译器宏，直接照抄 GCC 的 section 属性、内联汇编或链接脚本语法  
  **绕法**：按第 2 步的 GCC→AC5/AC6 差异清单逐项改（至少 5 类差异，含 `.sct` 分散加载与关键字替换）；AC5 与 AC6（armclang）本身语法也不通用。
- **失效**：只写「优化等级会影响时序」这种名词式结论，不交代 `-O0`/`-O2`/`-Os` 与 `.sct` 上下文，导致复现无法对齐  
  **绕法**：报告必须写清具体优化档位与 `.sct` 配置上下文（`test_measured_claims_have_context` 锁定），实测耗时/体积数字必须绑定构建配置。

## 能力边界

- **明确不做**：只覆盖 Keil MDK（ARMCC/AC5 与 armclang/AC6）构建链，不覆盖 GCC/CMake 工程构建；不替代代码逻辑审查、map 体积深度优化与真机下载排障，修改 .sct 分散加载文件属于高风险操作。
- **已知限制**：编译器差异表为静态知识，不保证覆盖所有 Keil 版本与所有芯片厂商 startup 文件组合；构建成功与生成 hex/axf 不等于固件在目标板运行正确。
- **证据强度**：构建脚本封装与报告差异条目经本地测试验证 [实测]；AC5/AC6 编译器差异条目主要来自 ARM 文档与实战经验整理 [基线]/[自述]，未经第三方审核，不宣称已审核。
