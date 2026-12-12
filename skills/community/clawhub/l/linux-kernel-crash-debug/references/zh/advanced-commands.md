# 高级命令参考

> 中文阅读版，以英文版 `references/advanced-commands.md` 为准。

高级命令的详细用法，按需加载。

这些是供已授权人员在可信离线会话中使用的手动命令参考。Agent 只使用 `scripts/agent-crash.sh` 的操作；遇到不支持的查询，需要给出精确的人工交接说明，而不是直接向解释器输入命令。
保护转储和输出，并将遍历范围限制在所需的对象或区间内。

## Quick Reference（快速参考）

### 启动会话

以下是供人工使用的参考命令。Agent 使用 `SKILL.md` 中描述的离线封套（wrapper）；加载原始 RAM 需要完成 `references/zh/vmcore-format.md` 中的 loader 与格式检查。

```bash
# 分析转储文件
crash vmlinux vmcore

# 调试运行中的系统
crash vmlinux

# 原始 RAM 的加载取决于格式和工具版本；见上方引用的参考文档。
```

### 核心命令

| 命令 | 用途 | 示例 |
|---------|---------|---------|
| `sys` | 系统信息/panic 原因；`-i` 显示 DMI | `sys`, `sys -i` |
| `log` | 内核消息缓冲区 | `log`, `log \| tail` |
| `bt` | 栈回溯 | `bt`, `bt -a`, `bt -f` |
| `struct` | 查看结构体 | `struct task_struct <addr>` |
| `p/px/pd` | 打印变量 | `p jiffies`, `px current` |
| `kmem` | 内存分析 | `kmem -i`, `kmem -S <cache>` |

| 命令 | 用途 | 示例 |
|---------|---------|---------|
| `ps` | 进程列表 | `ps`, `ps -m \| grep UN` |
| `set` | 切换上下文 | `set <pid>`, `set -p` |
| `foreach` | 批量任务操作 | `foreach bt`, `foreach UN bt` |
| `task` | task_struct 内容 | `task <pid>` |
| `files` | 打开的文件 | `files <pid>` |

| 命令 | 用途 | 示例 |
|---------|---------|---------|
| `rd` | 读取内存 | `rd <addr>`, `rd -p <phys>` |
| `search` | 搜索内存 | `search -k deadbeef` |
| `vtop` | 地址转换 | `vtop <addr>` |
| `list` | 遍历链表 | `list task_struct.tasks -h <addr>` |

### 上下文管理

crash 会话有一个影响 `bt`、`files` 和 `vm` 的“当前上下文”：

```console
crash> set              # 查看当前上下文
crash> set <pid>        # 切换到指定 PID
crash> set <task_addr>  # 切换到 task 地址
crash> set -p           # 恢复到 panic task
```

### 会话控制

`set scroll off`、输出重定向（`>`）、GDB 透传（`gdb`、`set gdb on`）和命令文件（`< file`）等解释器功能，仅供已授权人员在可信离线会话中使用。Agent 必须使用封套，绝不能把这些功能当作后备手段。人工使用前先审查命令文件，并保护输出路径。

## list - 链表遍历

遍历内核链表，自动跟随 next/prev 指针：

```
# 基本语法
list <struct.member> <start_addr>
list -h <start_addr>    # 起点是内嵌 list_head 的数据结构
list -H <start_addr>    # 起点是独立 LIST_HEAD() 的地址

# 常用选项
-o offset     # next 指针在结构体内的偏移
-s struct     # 格式化并显示结构体内容
-S struct     # 直接从内存读取成员值
-r            # 反向遍历（使用 prev 指针）
-B            # 使用 Brent 算法检测环形链表
-e end        # 指定结束地址

# 示例
# 遍历 task 层级
crash> list task_struct.p_pptr c169a000

# 遍历文件系统类型
crash> list file_system_type.next -s file_system_type.name,fs_flags c03adc90

# 遍历运行队列
crash> list task_struct.run_list -H runqueue_head

# 遍历所有 task PID
crash> list task_struct.tasks -s task_struct.pid -h ffff88012b98e040

# 遍历 dentry 子目录
crash> list -o dentry.d_child -s dentry.d_name.name -O dentry.d_subdirs -h <parent_dentry>

# 检测环形链表
crash> list -B -h <start_addr>
```

## rd - 读取内存

读取并显示内存内容：

下面的 `-r` 选项会写文件。它仅限人工使用：显式要求的离线导出须使用受保护的输出路径。Agent 封套会拒绝 `-r` 及其他任意选项，尽管该命令名为 `rd`。

```
# 基本语法
rd [options] <address|symbol> [count]

# 地址类型选项
-p      # 物理地址
-u      # 用户虚拟地址
-m      # Xen host 机器地址
-f      # 转储文件偏移

# 输出格式选项
-d      # 有符号十进制
-D      # 无符号十进制
-x      # 抑制 ASCII 转换
-s      # 符号化显示
-S      # 显示 slab cache 名称
-N      # 网络字节序
-R      # 反向显示
-a      # ASCII 字符显示

# 数据大小选项
-8      # 8 位
-16     # 16 位
-32     # 32 位（32 位目标上的默认值）
-64     # 64 位（64 位目标上的默认值；默认单位是 sizeof(long)）

# 范围选项
-e addr     # 显示到指定地址为止
-o offs     # 相对起始地址的偏移
-r file     # 将原始数据输出到文件

# 示例
crash> rd -a linux_banner       # 以 ASCII 显示内核版本字符串
crash> rd -s f6e31f70 28        # 符号化显示 28 个字
crash> rd -S f6e31f70 28        # 显示 slab cache 名称
crash> rd -SS f6e31f70 28       # 双重 slab 显示
crash> rd -d jiffies            # 十进制显示
crash> rd -64 kernel_version    # 64 位显示
crash> rd c009bf2c -e c009bf60  # 范围显示
crash> rd -p 1000 10            # 从物理地址读取
crash> rd -u 80b4000 20         # 从用户空间读取
```

## search - 内存搜索

在内存中搜索特定值：

```
# 基本语法
search [options] <value>

# 搜索范围选项
-s start    # 起始地址
-e end      # 结束地址
-l length   # 搜索长度
-k          # 内核虚拟地址空间
-K          # 内核空间（不含 vmalloc）
-V          # 内核空间（不含 unity-mapped）
-u          # 用户虚拟地址空间
-p          # 物理地址空间
-t          # 所有 task 内核栈
-T          # 活动 task 内核栈

# 搜索类型选项
-c          # 搜索字符串
-w          # 搜索 32 位整数
-h          # 搜索 16 位 short

# 其他选项
-m mask     # 忽略被屏蔽的位
-x count    # 显示找到的值周围的内存上下文

# 示例
# 在用户空间搜索 0xdeadbeef
crash> search -u deadbeef

# 带掩码搜索
crash> search -s _etext -m ffff0000 abcd

# 搜索 4KB 页
crash> search -s c532c000 -l 4096 ffffffff

# 搜索物理内存
crash> search -p babe0000 -m ffff

# 搜索字符串
crash> search -k -c "can't allocate memory"
crash> search -k -c "Failure to"

# 搜索所有 task 栈
crash> search -t ffff81002c0a3050

# 显示上下文
crash> search -x 5 -k deadbeef
```

## vtop - 虚拟地址转换

将虚拟地址转换为物理地址，并显示页表遍历过程：

```
# 基本语法
vtop [-c [pid|taskp]] [-u|-k] <address>

# 选项
-u          # 用户虚拟地址
-k          # 内核虚拟地址
-c pid      # 使用指定进程的页表
-c taskp    # 使用指定 task 地址的页表

# 示例
# 转换用户空间地址
crash> vtop 80b4000

# 转换内核空间地址
crash> vtop c806e000

# 使用指定进程的页表
crash> vtop -c 1359 c806e000

# 输出结构示例
VIRTUAL   PHYSICAL
7f09cd705000 2322db000
PGD: 235d707f0 => 800000023489f067
PUD: 23489f138 => 234727067
PMD: 234727358 => 35eba067
PTE: 35eba828

# 页标志解读
(PRESENT|RW|USER|ACCESSED|DIRTY)

# 交换信息（如果页已被换出）
SWAP: /dev/sda8  OFFSET: 22716
```

### 页表层级

x86_64 四级页表：
- **PGD**（Page Global Directory）：页全局目录
- **PUD**（Page Upper Directory）：页上级目录
- **PMD**（Page Middle Directory）：页中间目录
- **PTE**（Page Table Entry）：页表项

## kmem - 内存子系统分析

深入分析内核内存状态：

```
# 内存使用概览
crash> kmem -i              # 显示内存使用信息

# 页相关
crash> kmem -p              # 显示所有 page 结构
crash> kmem -p <addr>       # 显示特定地址的页信息
crash> kmem -P <phys_addr>  # 物理地址参数
crash> kmem -m <fields>     # 显示指定的页字段
crash> kmem -g              # 显示页标志枚举值

# Slab 分配器
crash> kmem -s              # 显示基本的 kmalloc slab 数据
crash> kmem -S              # 显示详细 slab 数据（包含所有对象）
crash> kmem -S <cache>      # 显示指定的 slab cache
crash> kmem -r              # 显示根 slab cache 累计数据
crash> kmem -I <cache>      # 忽略指定的 slab cache

# 内存 zone
crash> kmem -z              # 显示每个 zone 的内存统计
crash> kmem -n              # 显示内存 node/section/block

# vmalloc
crash> kmem -v              # 显示 vmalloc 已分配区域

# 空闲内存
crash> kmem -f              # 显示空闲内存头
crash> kmem -F              # 同 -f，并带链接的页

# 其他
crash> kmem -c              # 校验 page_hash_table
crash> kmem -V              # 显示 vm_stat 表
crash> kmem -o              # 显示 CPU 偏移值
crash> kmem -h              # 显示 hugepage 信息

# 查找地址归属
crash> kmem <addr>          # 查找地址属于哪个 slab/页
```

## foreach - 批量任务操作

对一组 task 执行同一条命令：

```
# 基本语法
foreach [pid|taskp|name|state] <command> [flags]

# 进程状态过滤
RU  - Running
IN  - Interruptible
UN  - Uninterruptible
ST  - Stopped
ZO  - Zombie
TR  - Traced
SW  - Swapping
DE  - Dead
WA  - Wakekill
PA  - Parked
ID  - Idle
NE  - New

# 特殊过滤
kernel      # 内核线程
user        # 用户进程
gleader     # 线程组组长
active      # 活动 task

# 支持的命令及其标志
bt:     -r -t -l -e -R -f -F -o -s -x -d
vm:     -p -v -m -R -d -x
task:   -R -d -x
files:  -c -R
net:    -s -S -R -d -x
ps:     -G -s -p -c -t -l -a -g -r -y
sig:    -g
vtop:   -c -u -k
set:    (no flags)

# 示例
crash> foreach bt              # 所有进程的调用栈
crash> foreach bash task       # 所有 bash 进程的 task_struct
crash> foreach files           # 所有进程的打开文件
crash> foreach UN bt           # 所有不可中断进程的调用栈
crash> foreach kernel bt       # 所有内核线程的调用栈
crash> foreach user ps         # 所有用户进程
crash> foreach 'event.*' task -R state  # 用正则匹配进程名
```

## bt - 高级选项

栈回溯的高级用法：

```
# CPU 相关
-a              # 所有 CPU 上的活动 task
-c cpu          # 指定 CPU（多个用逗号分隔）

# 栈帧展开
-f              # 展开每个栈帧的原始数据
-F              # 符号化显示栈帧数据

# 符号信息
-l              # 显示源文件和行号
-s              # 显示符号名和偏移
-x              # 十六进制偏移（配合 -s）
-d              # 十进制偏移（配合 -s）

# 栈分析
-t              # 显示栈中所有 text 符号
-T              # 从 task_struct 上方开始
-e              # 在栈中搜索异常帧
-v              # 检查栈溢出
-r              # 原始栈数据

# 过滤
-R symbol       # 只显示引用该符号的栈
-n idle         # 过滤 idle task
-g              # 显示线程组内所有线程

# 自定义起点
-I ip           # 指定起始指令指针
-S sp           # 指定起始栈指针

# 兼容性
-o              # 使用旧版回溯方法
-O              # 默认使用旧版方法

# 示例
crash> bt -a                   # 所有 CPU 上的活动 task
crash> bt -c 0,2               # CPU 0 和 2
crash> bt -f 1592              # 展开进程 1592 的栈帧
crash> bt -F -l                # 符号化 + 源码行号
crash> bt -sx                  # 符号名 + 十六进制偏移
crash> bt -e                   # 搜索异常帧
crash> bt -v                   # 检查栈溢出
crash> bt -R spin_lock         # 只显示包含 spin_lock 的栈
crash> bt -I ffffffff81000000 -S ffff880000000000  # 自定义起点
```

## Scenario Recipes（场景配方）

针对常见首要问题的简短命令序列。每个序列都从已保存的证据出发；关卡和结论格式遵循 `references/zh/evidence-first-workflow.md`。

### 内核 BUG 定位

```console
crash> sys                    # 确认 panic
crash> log | tail -50         # 查看日志
crash> bt                     # 调用栈
crash> bt -f                  # 原始栈帧数据；结合对应汇编恢复参数
crash> struct <type> <addr>   # 检查数据结构
```

### 死锁分析

```console
crash> bt -a                  # 所有 CPU 的调用栈
crash> ps -m | grep UN        # 不可中断进程
crash> foreach UN bt          # 查看等待原因
crash> struct mutex <addr>    # 检查锁状态
```

### 内存问题

```console
crash> kmem -i                # 内存统计
crash> kmem -S <cache>        # 检查 slab
crash> vm <pid>               # 进程内存映射
crash> search -k <pattern>    # 搜索内存
```

### 栈溢出

```console
crash> bt -v                  # 检查栈溢出
crash> bt -r                  # 原始栈数据
```

### 链式查询

```console
crash> bt -f                  # 结合对应汇编恢复候选指针
crash> struct file.f_path.dentry <addr>
crash> struct dentry.d_inode <addr>
crash> struct inode.i_pipe <addr>
```

### 批量 Slab 检查

```console
crash> kmem -S inode_cache     # Slab 元数据，不是对 inode 引用计数的校验
```

### 内核链表遍历

```console
crash> list task_struct.tasks -s task_struct.pid -h <start>
crash> list -h <addr> -s dentry.d_name.name
```

## GDB 透传模式 — 仅供人工参考

只有已授权人员可以在可信离线会话中使用这些示例。Agent 不得使用 GDB、shell 逃逸、命令文件、扩展或输出重定向绕过受限封套。先审查所有脚本，并保护对转储和输出的访问。

直接使用 GDB 命令：

```
# 单次调用
crash> gdb help
crash> gdb bt
crash> gdb info registers
crash> gdb x/20i $rip

# 持久 gdb 模式
crash> set gdb on
(gdb) bt
(gdb) info threads
(gdb) frame 3
(gdb) print *current
(gdb) set gdb off

# 在 gdb 模式下调用 crash 命令
(gdb) crash bt
(gdb) crash ps

# 常用 gdb 命令
(gdb) info registers       # 寄存器信息
(gdb) info threads         # 线程信息
(gdb) frame N              # 切换栈帧
(gdb) up/down              # 在栈帧间上下移动
(gdb) print <expr>         # 打印表达式
(gdb) x/NFU <addr>         # 检查内存
(gdb) disassemble          # 反汇编
(gdb) list                 # 源码列表
```

## 危险操作与数据处理

以下命令可能造成系统损坏或数据丢失：

| 命令 | 风险 | 建议 |
|---------|------|----------------|
| `wr` | 写入运行中的内核内存 | **绝不要在生产系统上使用**：可能使运行中的内核崩溃或损坏 |
| GDB 透传 | 不受限的内存访问 | 仅供人工在可信离线环境参考；Agent 不得使用透传 |
| Kprobes/ftrace/debugfs 写入 | 改变运行时插桩，并可能暴露运行时数据 | 需要明确授权、有界采集和清理 |
| 启动/服务配置 | 重启后仍然生效，或改变崩溃恢复行为 | 应用前备份当前状态并提供回滚方案 |
| SysRq crash / `kdumpctl test` | 故意使主机 panic | 仅限人工操作的获批演练；Agent 不得执行 |

敏感数据处理：

- vmcore 可能包含内核和进程内存，包括用户进程内存、凭据、加密密钥和机密信息，以及网络连接数据和密码。
- 将转储的访问限制在已授权人员范围内，并把转储存放在加密或受访问控制的目录中。
- 处置时遵循存储系统批准的保留与清除流程。`shred` 无法保证在 SSD、快照或 copy-on-write 存储上擦除数据。

最佳实践：

1. 尽可能在隔离或测试环境中分析 vmcore 文件。
2. 未经脱敏，绝不要公开分享原始 vmcore 文件。
3. 记录 `makedumpfile -d` 的过滤情况以及由此产生的证据缺口；仅有过滤并不能证明已脱敏。
4. 记录并审计 crash 分析会话以满足合规要求。
