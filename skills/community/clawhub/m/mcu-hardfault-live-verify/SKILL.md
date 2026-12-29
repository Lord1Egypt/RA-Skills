---
displayName: MCU 故障注入真机验证
license: MIT-0
name: mcu-hardfault-live-verify
version: 1.1.1
description: Inject faults on a real MCU board, capture fault registers and trace back to the offending function; covers cases only visible on real silicon.
allowed-tools: Read, Bash, Glob, Grep
examples_en:
  - Trigger a HardFault on a real board and decode the CFSR
  - Find which function the stacked PC points to
  - Verify the fault-diagnosis flow actually works on real silicon
---



<!-- quickstart: prompt-only -->

# MCU 故障注入真机验证

## 何时用

离线夹具能证明「逻辑对」，证明不了「在真硅上对」。

判据里一旦写了"真机可验"，就不该拿编出来的 `exc_return` / 寄存器值交差。实测教训：
某项目离线 67 条断言全绿，真机第一次跑就抓到一个两位语义对调的 bug，
而**旧断言永远抓不到它**（原因见「坑」一节第一条）。

触发场景：要证明 fault decode / 栈回溯 / 符号反查在真机走通；用户说"板子跑飞了"；
怀疑寄存器解读有误；验收一个只能真机验的能力面。

## 要判读寄存器或取栈帧时，进分册

本页讲"怎么在真机上跑通取证链路"；具体寄存器逐位含义与取帧细节在分册里：

| 要做的判断 | 读哪一册 |
|---|---|
| CFSR/HFSR/BFAR/MMFAR 哪一位是 1、意味着什么、BFAR 是否可信 | `references/fault-registers.md` |
| 从哪个栈取帧、EXC_RETURN 怎么判、PC/LR 怎么反查函数 | `references/stack-frame-recovery.md` |

## 前置：先找本机已有的交叉编译器，别急着下载

按顺序找，八成已经装了：

| 位置 | 说明 |
|---|---|
| `msys64/ucrt64/bin/arm-none-eabi-gcc.exe` | MSYS2 装的包（本机就是这样找到的，GCC 16.1.0 + 全套 binutils） |
| `~/.platformio/packages/toolchain-gccarmnoneeabi/bin` | PlatformIO 附带 |
| `C:/ST/STM32CubeIDE*/.../gnu-tools*/tools/bin` | CubeIDE 附带 |
| `C:/ST/STM32CubeCLT*/GNU-tools-for-STM32/bin` | CubeCLT 附带 |

**别用 `which`**（受限 shell 里常不可用，会误判成"没装"）——用 Python 的
`shutil.which` + `glob` 扫已知目录。

## 最小固件模板（三件套）

### ① `startup.s` —— 关键：**汇编侧抢在 C 之前存现场**

```asm
HardFault_Handler:
    ldr  r0, =0x20000000      /* 故障现场固定地址 */
    mrs  r1, msp
    str  r1, [r0, #0]         /* fault 那一刻的 MSP */
    mrs  r1, psp
    str  r1, [r0, #4]
    mov  r1, lr
    str  r1, [r0, #8]         /* EXC_RETURN */
    ldr  r1, =0x5A5A5A5A
    str  r1, [r0, #12]        /* magic：证明这段真的执行了 */
    b    HardFault_C          /* 不返回 */
```

**为什么不能在 C 里读 MSP**：一旦进 C 函数，prologue 就改了 SP，
此时 `__get_MSP()` 拿到的是 handler 自己的栈指针，不是 fault 现场的。
这个错极隐蔽——值看着是个合理的 RAM 地址，只是偏了几十字节。

### ② `fault_demo.c` —— noinline 的三层调用链

```c
__attribute__((noinline)) static void mpu6050_read(void) {
    volatile uint32_t *bad = (volatile uint32_t *)0xFFFFFFF0u;
    g_sink = *bad;                       /* → BusFault PRECISERR → 升级为 HardFault */
}
__attribute__((noinline)) static void imu_task(void)  { mpu6050_read(); }
__attribute__((noinline)) static void app_state(void) { imu_task(); }
```

层次**必须 `noinline`**，否则被内联成一坨、栈回溯反查不出函数名 ——
而"能反查出函数名"正是要验的东西。

`HardFault_C` 里补齐 SCB 与压栈帧，然后**死循环**（不要用 `BKPT`：
死循环时内核仍 running，SWD `hotplug` 能连上且不打扰现场）：

```c
void HardFault_C(void) {
    uint32_t stk = (FI->exc_return & 0x4u) ? FI->psp : FI->msp;  /* bit2 = SPSEL */
    FI->cfsr = SCB_CFSR;   FI->hfsr  = SCB_HFSR;
    FI->mmfar = SCB_MMFAR; FI->bfar  = SCB_BFAR;
    FI->stack_used = stk;
    for (uint32_t i = 0; i < 8u; i++) FI->r[i] = ((volatile uint32_t *)stk)[i];
    for (;;) { }
}
```

### ③ `link.ld` —— 把 RAM 起始让给现场

```
RAM (rwx) : ORIGIN = 0x20000040, LENGTH = 640K - 0x40
```

现场结构用**常量指针**访问（`#define FI ((volatile fault_info_t *)0x20000000u)`），
不要定义成普通全局变量 —— 免得被链接器挪走或被优化掉。

## 抓现场（用它自己的能力，别引入别的调试器）

```
STM32_Programmer_CLI -c port=SWD mode=hotplug -r32 <addr> <字节数>
```

- `mode=hotplug`：**不复位、不停内核**。`mode=normal` 的连接动作**本身就会复位目标**，
  会把现场冲掉。
- `-r32` 第二个参数是**字节数**（不是字数）；多字会挤在一行输出。
- 想同时看内核状态，把 `-score` 追加进**同一次**连接（省一次 ~0.4s 的连接开销）。

## 必做的交叉核对

现场有两个**独立来源**，必须都对上才算真读到：

1. **固件自读**：handler 里写进固定结构的 CFSR / HFSR / BFAR / MMFAR
2. **直读 SCB**：`0xE000ED28` / `0xE000ED2C` / `0xE000ED34` / `0xE000ED38`

对不上 = 现场结构错位（地址算错 / 字段布局不一致），此时**任何解码都是假的**。

**A12 只给证据、不替人下最终结论**：上述读取与脚本输出只交付「证据、地址/位置、原始读数、符号反查结果与下一步验证动作」。在交叉核对闭环前，不得宣称「根因已确定为某行代码」——写最终结论时必须附证据链（哪个寄存器值 + 哪个栈帧 PC + 哪段源码行号互相印证），并明确区分「已证实事实」与「待验证假设」。

## 坑（都是踩过的）

| 坑 | 现象 | 正确做法 |
|---|---|---|
| **EXC_RETURN bit2/bit3 记反** | 工具说"用 PSP"，实际栈帧在 MSP；去 PSP 取到一整帧 0 | **bit2 = SPSEL**（0=MSP / 1=PSP，**决定去哪取栈帧**）、**bit3 = Mode**（0=Handler / 1=Thread）。bit4 = 帧类型（1=标准 / 0=FPU 扩展）。**别把 2 和 3 对调** |
| ARMv7-M 的标准值锁不住上一条 | `0xFFFFFFF1/F9/FD/E1/E9/ED` 里 bit2 与 bit3 **恒同向**，对调后结果一样 | 回归要用 **ARMv8-M 的值**（如 `0xFFFFFFB8`：bit2=0、bit3=1），只有它会 bit2≠bit3 |
| 返回值被二次解析 | 工具已返回 int 列表，又 `int(s,16)` 一次 → 所有值错位（`0x8200` 显示成 `0x00033280`） | 先读源码确认返回类型（找那行 `int(tok, 16) & 0xFFFFFFFF`），别叠解析 |
| `-hardRst` 把内核摁住 | `Core is kept under reset` —— 有电但一行不跑，像"烧完不启动" | 要它跑用 `-rst`（软复位） |
| 栈指针越界还去读 | 读回垃圾，看着"像"寄存器 | 读之前校验 SP 落在 SRAM 范围内，否则拒绝 |
| 换机器编译不过 | 交叉编译器路径硬编码 | 把 `BIN` 目录做成可配置，至少在注释里标清 |

## 验收判据（照抄这份清单）

```
[ ] magic 与预期一致        —— 证明汇编侧那段真的执行了
[ ] CFSR 非 0               —— 确实发生了故障
[ ] HFSR.FORCED=1           —— 确认是"被升级"的故障，真因在 CFSR
[ ] CFSR.PRECISERR=1        —— 精确总线错误
[ ] CFSR.BFARVALID=1        —— BFAR 可信
[ ] BFAR == 故意访问的非法地址
[ ] 压栈帧 PC 落在 Flash 内
[ ] PC 反查出的函数名 == 预期的出错函数
[ ] EXC_RETURN bit2 判成 MSP（真机暴露过的错位点，单列一条，别省）
[ ] 证据链闭环确认：结论同时引用 CFSR/BFAR 读数与栈帧 PC 源码位置（工具读数本身不单独等于根因结论）
```

## 安全

- 这类脚本**必须**默认不碰硬件（只编译 + 打印计划）；要真跑显式授权 `--flash`。
- `--flash` 会覆盖目标 Flash：脚本里写明"会覆盖"，别让用户意外。
- 跑完**主动恢复板子**：事先把原扇区读出来备份，跑完写回。不要留给用户一块
  "有电但不跑"的板子。

**转介指针**

| 遇到的是 | 该去 |
|---|---|
| 上板之前先要按决策树缩范围 | `embedded-debug-trees` |
| 要把抓到的寄存器值翻成位定义 | `embedded-register-verify` |
| 无板可用，只能先审代码找可疑点 | `embedded-code-reviewer` |
| 板子根本连不上、下载器认不到 | `embedded-wiring-diagnosis` |

## 变异验证（证明你的回归真有判别力）

修完 bug 后，把代码**改回错的那版**再跑一次，新测试必须变红。实测输出：

```
新写法  -> 1 passed
旧写法  -> AssertionError: 'MSP' not found in '  · EXC_RETURN bit2=0 → 异常前在 Thread 模式'
```

只加测试不做这一步 ≈ 没加：你无法知道它是不是"碰巧也是绿的"。

## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：在线抓取 HardFault 时只抄一个 PC/LR 值就下根因结论，未核对堆栈有效性或 MSP/PSP 选择  
  **绕法**：按交叉核对与证据链闭环清单逐项取证（压栈帧、CFSR/HFSR/BFAR/MMFAR 互证），证据未闭环前只能报「已排除项 + 待确认项」（tests/test_hardfault.py 锁定验收项）。
- **失效**：给还在现场运行的故障板直接重新烧写固件复现，冲掉故障现场寄存器与 RAM 痕迹  
  **绕法**：烧写/复位前必须先取证并备份现场快照；本技能测试明确要求安全边界含烧写风险警示。

## 能力边界

- **明确不做**：不替代真机在线调试器取证，不承诺仅凭单个 PC/LR 值即可定根因；不授权未经现场确认的故障板烧写或复位操作。
- **已知限制**：结论可信度取决于压栈帧、MSP/PSP 与故障寄存器能否完整读取；提示词级流程纪律依赖执行模型按验收清单逐项落实。
- **证据强度**：SKILL.md 章节、寄存器覆盖与验收清单经本地结构测试 [实测]；排障流程本身为经验方法总结，未经第三方审核，不宣称已审核。
