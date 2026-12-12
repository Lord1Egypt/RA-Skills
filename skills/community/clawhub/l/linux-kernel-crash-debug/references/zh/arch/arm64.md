# ARM64 (AArch64) 架构说明

> 中文阅读版，以英文版 `references/arch/arm64.md` 为准。

ARM64 转储的架构入口。本文给出决策和架构专属事实；推导过程位于 §8 链接的两份深入文件中。
与架构无关的方法（证据门槛、假设台账、报告格式）位于 `references/zh/evidence-first-workflow.md`，此处不再重复。
同级文件 `references/zh/arch/x86_64.md` 使用相同的章节编号。

## 1. 何时加载

当 `crash> sys` 报告 `MACHINE: aarch64`，或 vmcore 的 ELF 头显示 `AArch64`（`EM_AARCH64`）时加载本文件。
VMCOREINFO 中的 `NUMBER(TCR_EL1_T1SZ)` 和 `KERNELPACMASK` 等键同样可以标识 ARM64 转储。
32 位 ARM 不在范围内。

## 2. 转储加载与地址参数

从 `crash vmlinux vmcore` 开始。标准 kdump vmcore 在 VMCOREINFO 中携带内存布局，因此不需要 `-m` 选项。
显式参数是针对原始 RAM 或 VMCOREINFO 损坏/缺失情况的恢复路径，每个值都必须来自本次启动，绝不能来自另一次启动或另一款 SoC。

| 参数 | 首选来源（本次启动） | 陷阱 |
|---|---|---|
| `vabits_actual` | `NUMBER(TCR_EL1_T1SZ)`：`64 - T1SZ` | `VA_BITS` 是构建时的最大值，不是运行时宽度 |
| `phys_offset` | `NUMBER(PHYS_OFFSET)` 或 `memstart_addr` | 不一定是第一段 System RAM 范围的起始地址 |
| `kimage_voffset` | `NUMBER(kimage_voffset)` | 仅对内核镜像映射有效，对线性映射无效 |
| `--kaslr` | `KERNELOFFSET`，并与未重定位的 `vmlinux` 符号交叉核对 | 零偏移必须针对本次启动加以证明；确认已安装的 crash 支持 ARM64 `--kaslr` |

`-m kaslr=...` 不是 ARM64 的覆盖选项。原始连续 RAM 使用 `file@physical-start` 语法。
完整的回退模板、推导过程和实例位于 `references/zh/arch/arm64-crash-params.md`。
任何手工加载之后，在信任结果之前，都要用 `sys`、`sym _text` 和 `vtop` 验证。

## 3. 故障特征解码

ARM64 Oops 会打印自己的解码信息。按顺序阅读：

1. `Unable to handle kernel ... at virtual address <addr>`：该地址即 `FAR_EL1`。NULL 解引用和 paging request 属于同一异常类别，只是地址不同。
2. `Mem abort info:` / `Data abort info:` 块：ESR、EC、IL、ISS、`WnR`（write-not-read），以及 translation/permission 级别。
3. `Internal error: Oops: <hex>`：该十六进制值是完整的 `ESR_EL1`。

解码 `ESR_EL1`：位 31:26 是异常类别（EC），位 25 是 IL，位 24:0 是 ISS。对于数据异常（来自当前 EL 的 EC `0x25`），ISS 的低 6 位是故障状态码（`0x04`-`0x07` 为 0-3 级 translation fault，`0x08`-`0x0b` 为 access-flag fault，`0x0c`-`0x0f` 为 permission fault，`0x11` 为同步 tag-check fault），位 6 是 `WnR`。
示例：`0x96000045` 是 EC `0x25`，1 级 translation fault，写操作。指令异常是 EC `0x21`；`BRK`（EC `0x3c`）是当前内核中 `BUG()` 的呈现方式，立即数如 `0x800`。请对照被分析内核的头文件确认这些编码。

特殊情况：

- **SError**（EC `0x2f`）通常是异步的，指向硬件、固件或 RAS 记录，而不是 `pc` 处的指令。
- **Pointer-authentication 失败**：没有 FEAT_FPAC 时，失败的 `ret` 或 `br` 会跳转到损坏的非 canonical 地址；有 FEAT_FPAC 时会触发专门的异常。
- **MTE tag-check fault** 以上述状态码和带 tag 的故障地址报告。

## 4. 寄存器与调用约定

| 角色 | 寄存器 |
|---|---|
| 参数 / 返回值 | `x0`-`x7` / `x0`（以及 `x1`） |
| 调用者保存的临时寄存器 | `x9`-`x15`（调用后不保留） |
| 被调用者保存 | `x19`-`x28` |
| 帧指针 / 链接寄存器 | `x29`（FP）/ `x30`（LR） |
| 平台 / 特殊 | `x8`（间接返回值地址）、`x16`/`x17`（IP0/IP1 调用暂存）、`x18`（启用 SCS 时为 shadow call stack 指针）、`sp`、`pc` |

Oops 中打印的寄存器是异常发生时的值，不是调用栈中任何一帧入口处的值。

## 5. 栈与回溯

- **栈**：任务栈、每 CPU IRQ 栈、每 CPU overflow 栈（vmapped stack），以及 SDEI normal/critical 栈。`bt` 通过保存的 frame record 跟随它们之间的切换。
- **回溯**：遍历沿 frame-record 链进行。每个 frame record 是一个 `(x29, x30)` 对；链以零 FP 结束。以这种方式恢复的帧，其可信度不超过 frame record 本身，因此要与 Oops 的 `Call trace:` 和 `bt -f` 原始数据交叉核对。
- **Shadow call stack**（CONFIG_SHADOW_CALL_STACK）：返回地址还会保存在由 `x18` 寻址的独立栈上。
- **溢出**：使用 `bt -v`；内核栈溢出会落到 overflow 栈上，并带有自己的 panic 消息。

## 6. 恢复参数与锁指针

方法与任何架构相同：取调用点，找出参数寄存器在哪里加载，再找出被调用者保存寄存器在哪里被溢出（spill）。
在 ARM64 上具体做法是：

1. `mutex_lock()` / `down_write()` 的锁指针是第一个参数 `x0`。反汇编 `bl` 之前的调用者。
2. `adrp` + `add` 直接构造全局地址。`mov x0, x19` 表示该值存放在被调用者保存寄存器中。`adrp` + `ldr` 加载的是存放在全局变量中的指针，因此不要把全局变量自身的地址当作对象。
3. 对于被调用者保存寄存器，找出保存它的 prologue `stp`/`str`，并由帧指针推导 `SP`（`add x29, sp, #N`）。对于 `stp Rt, Rt2, [sp, #M]`，`Rt` 位于 `sp+M`，`Rt2` 位于 `sp+M+8`。
4. 反汇编中的十进制偏移（`#32`）是 `0x20`。切勿沿用示例偏移；应从匹配的 `vmlinux` 中推导。
5. 在将 `mutex.owner` 当作 `task_struct *` 读取之前，先屏蔽其低位标志位。

完整的运算、两条锁路径、owner 解码和失败检查位于 `references/zh/arch/arm64-lock-analysis.md`。

## 7. 指针与内存陷阱

- **PAC**：启用内核 pointer authentication 时，栈上保存的返回地址可能带有签名位。`bt` 使用 `KERNELPACMASK` 去除这些位；对栈槽直接 `rd` 则不会。不要对内核指针应用用户空间掩码。
- **带 tag 的指针**：使用软件或硬件 tag-based KASAN 时，指针的 63:56 位可能保存 tag。只有在确认构建使用了 tagging 之后才能去除。
- **单比特指针假设**：与某个合理对象仅相差一位的指针，本身并不能证明是 DDR 故障。应遵循 `references/zh/evidence-first-workflow.md`（§5.1.1）中的候选验证方法以及 `references/zh/case-studies.md` 中的 Case 16。
- **硬件症候**：SError、APEI 和 EDAC 记录需要有硬件证据，才能声称根因是硬件。

## 8. 深入阅读与案例

| 需求 | 阅读 |
|---|---|
| 恢复 `vabits_actual`、`phys_offset`、`kimage_voffset`、KASLR；原始 RAM；VMCOREINFO 字段 | `references/zh/arch/arm64-crash-params.md` |
| 从汇编和栈中恢复 mutex / rwsem 指针及 owner | `references/zh/arch/arm64-lock-analysis.md` |
| rwsem 推导实例 | `references/zh/case-studies.md` 中的 Case 11 |
| 单比特指针损坏 | `references/zh/case-studies.md` 中的 Case 16 |
