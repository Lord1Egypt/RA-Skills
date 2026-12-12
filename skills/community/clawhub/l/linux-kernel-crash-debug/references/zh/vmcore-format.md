# vmcore 文件格式

> 中文阅读版，以英文版 `references/vmcore-format.md` 为准。

内核转储文件格式的详细参考。

> **敏感产物：** vmcore 可能包含凭据、加密密钥、进程内存、主机名、路径和客户数据。
> 原始转储及其衍生输出必须受访问控制；未经明确授权和经批准的脱敏处理，
> 不得上传、传输或粘贴到外部服务。

## ELF 格式基础

内核的 `/proc/vmcore` 使用 ELF（Executable and Linkable Format）。保存下来的转储
也可能使用 makedumpfile 的 kdump-compressed 格式；选择解析器之前先识别格式。
下面的 `readelf` 示例要求输入为 ELF：

```bash
# 检查 vmcore 类型
file vmcore
# Output: ELF 64-bit LSB core file, x86-64, version 1 (SYSV), SVR4-style

# 查看 ELF 头
readelf -h vmcore

# 查看 Program Headers（描述内存段）
readelf -l vmcore

# 查看 Section Headers
readelf -S vmcore

# 查看 Note 段
readelf -n vmcore

# 使用 objdump 查看
objdump -p vmcore     # Program Headers
objdump -x vmcore     # 全部头信息
```

### ELF Core Dump 结构

```
+------------------+
|   ELF Header     |  <- 文件类型：ET_CORE
+------------------+
| Program Headers  |  <- 描述内存段
+------------------+
|  Note Sections   |  <- VMCOREINFO、寄存器等
+------------------+
|   Memory Segments|  <- 实际内存内容
+------------------+
```

## VMCOREINFO

VMCOREINFO 是一个 ELF note，包含关键的内核信息。Core 文件可以通过 `PT_NOTE`
program header 携带 note，而无需 section 表。

```
# 检查 ELF vmcore 中的 note
readelf -n vmcore | grep -A 100 VMCOREINFO
```

这只是检查辅助手段，不是完整的解析器：`readelf` 可能把 note 的描述显示为十六进制字节，
固定的上下文长度也可能将其截断。应使用能识别格式的工具，在记录的大小范围内提取并解析完整 note。
`crash> sys -i` 显示的是 DMI 字符串，而不是 VMCOREINFO；对字符指针 `vmcoreinfo_data`
解引用一次也无法提取整个 note。

### 关键字段

| 字段 | 说明 |
|-------|-------------|
| `OSRELEASE` | 内核版本字符串 |
| `PAGESIZE` | 页大小 |
| `SYMBOL(init_uts_ns)` | 内核 UTS namespace 对象的地址 |
| `NUMBER(phys_base)` | 物理地址基址（x86_64） |
| `NUMBER(VA_BITS)` | 配置的最大虚拟地址宽度（ARM64） |
| `NUMBER(TCR_EL1_T1SZ)` | 运行时 TTBR1 大小偏移；ARM64 宽度为 `64 - T1SZ` |
| `KERNELOFFSET` | 内核偏移（KASLR） |
| `CRASHTIME` | 崩溃时间戳 |

### 结构信息

VMCOREINFO 包含关键结构的大小和成员偏移：

```
SIZE(page)=64
OFFSET(page.flags)=0
OFFSET(page._refcount)=8
OFFSET(page.mapping)=24

SIZE(pglist_data)=...
SIZE(zone)=...
SIZE(free_area)=...
SIZE(list_head)=16
```

### 符号地址

```
SYMBOL(init_uts_ns)=ffffffff8283a040
SYMBOL(node_online_map)=ffffffff8283e000
SYMBOL(swapper_pg_dir)=ffffffff82800000
SYMBOL(init_task)=ffffffff82812480
```

字段是否存在以及结构偏移取决于生成转储的内核；示例值不能替代其实际 note 和与之匹配的构建。

## 支持的转储格式

### 1. ELF Core Dump

标准 ELF 格式，最通用：

```bash
# 特性
- Can be read directly by gdb
- Describes the captured memory segments; filtering or missing pages still matter
- ELF dump output does not use makedumpfile's per-page compression

# 生成方式
kdump (default configuration)
makedumpfile -E vmcore vmcore.elf
```

### 2. kdump Compressed

压缩格式，节省空间：

```bash
# 特性
- Default output format of makedumpfile; compression is selected separately
- Requires crash or makedumpfile to parse
- Supports filtering and compression levels

# 生成方式
kdump (compression configuration)
makedumpfile -c -d 31 vmcore vmcore.kdump

```

上游 makedumpfile 在输入已是 kdump-compressed 时会拒绝 `-E`。处理原始的、受支持的
ELF 输入时再选择 ELF 输出。压缩转储可以重新过滤，但被排除的页无法通过格式转换恢复。

### 3. diskdump

Red Hat diskdump 格式：

```bash
# 特性
- Red Hat historical format
- Supports compression
- Requires specific kernel patches

# 识别方式
crash> sys
DUMPFILE: diskdump
```

### 4. netdump

Red Hat netdump 格式：

> 通过网络传输并不会让转储变得不那么敏感。启用远程收集之前，须授权目的端、
> 限制接收端访问、在可信网络上保护传输，并确定保留期限和安全销毁方式。
> 切勿将原始生产环境转储发送到未经批准的端点。

```bash
# 特性
- Dump transfer via network
- Used for remote crash collection
- Requires netdump server

# 识别方式
crash> sys
DUMPFILE: netdump
```

### 5. LKCD

Linux Kernel Crash Dump：

```bash
# 特性
- Early Linux dump mechanism
- Segmented storage
- Rarely used now
```

### 6. Raw RAM Dump

原始内存转储：

```bash
# 上游语法：一个连续文件及其经过验证的物理起始地址
crash vmlinux ddr.bin@0x80000000

# 多个内存区域
crash vmlinux ddr1.bin@0x80000000 ddr2.bin@0x880000000

# 特性
- No ELF header
- Requires specifying physical start address
- Common in embedded systems
```

这些地址只是示例，不是 ARM64 的默认值。须核实采集的段映射、空洞、工具版本和目标架构支持。
`--ram_start` 不是上游 crash 的选项；厂商特定的调用必须标明其确切的工具/构建。
这种 raw 输入语法是经授权的人工在离线场景下使用的参考。Agent 必须继续使用封套（wrapper）
的常规文件输入，不得绕过它去传入不受支持的内存来源或任意选项。

## kdump 工作原理

### Normal Kernel 与 Capture Kernel

```
+-------------------+     +-------------------+
|   Normal Kernel   |     |  Capture Kernel   |
|   (生产环境)       |     |   (kdump kernel)  |
+-------------------+     +-------------------+
        |                         |
        | crash/panic             |
        |------------------------>|
        |   kexec 快速重启         |
        |                         |
        |                   生成 vmcore
        |                         |
        v                         v
```

### 内存预留

```bash
# 查看 kdump 预留内存
cat /sys/kernel/kexec_crash_size

# GRUB 配置
crashkernel=128M@16M      # 固定位置
crashkernel=auto          # 取决于发行版支持；不是通用的上游语法
crashkernel=256M,high     # 需要架构/内核支持以及合适的低端内存
```

引导参数的变更属于持久性的主机修改，需要主 skill 中所述的、针对确切主机/操作的授权和回滚方案。
应使用特定发行版的配置指南，而不是直接套用这些示例大小。

### 转储流程

```
1. Kernel panic
2. kexec 快速启动 capture kernel
3. Capture kernel 运行
4. 通过 /proc/vmcore 读取内存
5. makedumpfile 处理并保存
6. 重启系统
```

## makedumpfile 工具

处理并压缩 vmcore：

```bash
# 基本用法
makedumpfile vmcore vmcore.filtered

# 压缩
makedumpfile -c vmcore vmcore.compressed   # zlib
makedumpfile -l vmcore vmcore.compressed   # lzo
makedumpfile -p vmcore vmcore.compressed   # snappy

# 过滤（-d 级别）
# 1: 排除零页
# 2: 排除 cache 页
# 4: 排除所有 cache 页
# 8: 排除用户数据页
# 16: 排除空闲页
makedumpfile -d 31 -c vmcore vmcore.small  # 最小化

# 转换为 ELF
makedumpfile -E vmcore vmcore.elf

# 查看工具版本
makedumpfile --version

# 拆分大文件
makedumpfile --split vmcore part1 part2 part3

# 重新合并拆分的文件
makedumpfile --reassemble part1 part2 part3 vmcore
```

## vmcore 分析技巧

### 检查 vmcore 完整性

```bash
# 使用 file 命令
file vmcore

# 提取其声明的 release；这并不测试完整的 crash 会话
crash --osrelease vmcore

# 检查 VMCOREINFO
readelf -n vmcore | grep VMCOREINFO
```

格式识别和元数据提取并不能证明所有必需的页都存在或未损坏。应比对记录的校验和与采集大小，
然后通过受支持的路径、使用完全匹配的符号来验证转储。
`makedumpfile -f` 表示强制覆盖；它不是信息或完整性检查，不应添加到保全或检查命令中。

### 查找匹配的 vmlinux

```bash
# 从 vmcore 提取内核版本
strings vmcore | grep "Linux version"
readelf -n vmcore | grep OSRELEASE

# 或在 crash 中
crash --osrelease vmcore
```

仅凭 release 字符串不能确认构建完全一致。应保留并比对 build ID、内核包/构建来源、模块和配置。
`strings` 可能找到偶然出现或过时的文本，并且不是压缩转储页的解析器。

### 处理损坏的 vmcore

```bash
# 仅限人工的离线恢复参考；精简初始化和命令集
crash --minimal vmlinux vmcore
```

`--minimal` 可能允许从受损转储中做有限的提取；它既不会修复缺失的数据，也不能证明其可靠性。
`--no_kallsyms` 控制是否使用由 kallsyms 生成的模块符号，而不是转储的错误检查。
Agent 必须报告不受支持的恢复需求，而不是绕过封套。

### 从部分内存重建

```bash
# 多个内存区域
crash vmlinux mem1.bin@0x0 mem2.bin@0x100000000

# 可选的补充映射文件；仍然需要匹配的带调试信息的 vmlinux
crash System.map vmlinux vmcore
```

raw 段映射必须来自采集过程。`System.map` 无法重建缺失的内存，也不能替代类型/调试信息。
上游的 `-S` 不带参数，用于选择 `/boot/System.map`；它不是 `-S <path>`。

## 调试信息

### 查看 vmcore 详情

```
crash> sys
crash> sys -t           # 内核 taint 信息
crash> sys -i           # DMI 数据（如存在）；可能包含序列号和 UUID
```

`sys` 中的 `DATE` 字段给出记录的系统时间。上游的 `sys -n` 不是 NMI 信息命令；
应检查实际的 panic/日志和 CPU 栈来判断 NMI 上下文。不要在外部报告中暴露 DMI 标识符。

### 内存布局

```
crash> kmem -v          # vmalloc 区域
crash> kmem -n          # 内存节点信息
crash> vtop <addr>      # 地址转换
```

### CPU 状态

```
crash> bt -a            # 所有 CPU 调用栈
crash> mach             # 机器信息
crash> set -c <cpu>     # 切换 CPU 上下文
```

## 主要参考资料

- [crash manual](https://github.com/crash-utility/crash/blob/master/crash.8)
- [crash sys help](https://crash-utility.github.io/help_pages/sys.html)
- [VMCOREINFO](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html)
- [makedumpfile manual source](https://github.com/makedumpfile/makedumpfile/blob/master/makedumpfile.8.in)
- [makedumpfile input/output checks](https://github.com/makedumpfile/makedumpfile/blob/master/makedumpfile.c)
