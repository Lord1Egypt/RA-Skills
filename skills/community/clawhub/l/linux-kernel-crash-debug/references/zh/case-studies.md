# 调试案例研究

> 中文阅读版，以英文版 `references/case-studies.md` 为准。

详细的内核 crash 调试案例分析。

Case 1–10 是带有示意性输出的教学示例，并非经过独立验证的事故记录。应用任何结论之前，
必须先确认实际构建、寄存器来源、结构体布局和因果顺序。`bt -f` 打印的是栈帧数据；
带注释的寄存器/参数需要异常帧或反汇编证据支撑。下面的解释器查询仅作为人工离线参考；
Agent 使用封套（wrapper），并将不支持的查询交给人工处理。

## Case 1: 内核 BUG 位置

### 现象

```
PANIC: "kernel BUG at pipe.c:120!"
```

### 分析步骤

```
# 1. 确认系统信息
crash> sys
KERNEL: vmlinux
DUMPFILE: vmcore
CPUS: 8
DATE: Mon Jan 15 10:30:45 2024
UPTIME: 00:15:32
LOAD AVERAGE: 0.50, 0.35, 0.20
TASKS: 156
NODENAME: server01
RELEASE: 4.18.0-348.el8.x86_64
VERSION: #1 SMP Mon Jan 1 00:00:00 UTC 2024
MACHINE: x86_64  (2900 Mhz)
MEMORY: 32 GB
PANIC: "kernel BUG at pipe.c:120!"

# 2. 查看内核日志
crash> log | tail -100
[...]
kernel BUG at fs/pipe.c:120!
invalid opcode: 0000 [#1] SMP PTI
CPU: 3 PID: 1234 Comm: worker Tainted: G           O      4.18.0-348.el8.x86_64
RIP: 0010:pipe_read+0x120/0x300
[...]

# 3. 分析调用栈
crash> bt
PID: 1234   TASK: ffff88012b98e040  CPU: 3   COMMAND: "worker"
#0 [ffffc90000123e00] __die at ffffffff8105a2b0
#1 [ffffc90000123e30] do_trap at ffffffff8105a1a0
#2 [ffffc90000123e80] invalid_op at ffffffff81c00bf4
#3 [ffffc90000123f00] pipe_read at ffffffff81234560
#4 [ffffc90000123f80] do_readv at ffffffff81210000
#5 [ffffc90000123fc0] sys_readv at ffffffff81210100

# 4. 展开栈帧以获取参数
crash> bt -f
#3 [ffffc90000123f00] pipe_read at ffffffff81234560
    ffff88012b98e040:  ffff880123456000   # file 指针
    ffff88012b98e080:  ffff880123457000   # buffer
    ffff88012b98e0c0:  0000000000001000   # count
    [...]

# 5. 沿链追踪数据结构
crash> struct file.f_path.dentry ffff880123456000
  dentry = ffff880123458000

crash> struct dentry.d_inode ffff880123458000
  d_inode = ffff880123459000

crash> struct inode.i_pipe ffff880123459000
  i_pipe = ffff88012345a000

crash> struct pipe_inode_info ffff88012345a000
struct pipe_inode_info {
  mutex = {
    owner = 0,
    wait_list = {...}
  },
  readers = 1,
  writers = 1,
  [...]
}

# 6. 批量检查所有 pipe inode
crash> kmem -S pipe_inode_cache | head
CACHE    NAME                OBJSIZE  ALLOCATED  TOTAL  SLABS  SSIZE
ffff88012a000000  pipe_inode_cache      184       45      60     3    4k

# 查找计数异常的 mutex
crash> foreach bt | grep -B10 "pipe_read"
```

### 根因分析

故障定位在 `pipe_read`；仅凭这份示意性状态得不出根因。需检查确切的 BUG 条件，
以及本构建中 mutex 和 pipe 的不变量。现代 mutex 没有历史上的 `count` 字段；
不要依据凭空编造的 count 值诊断 UAF 或竞态。

---

## Case 2: 死锁分析

### 现象

系统挂起、无响应，但心跳正常。

### 分析步骤

```
# 1. 查看所有 CPU 状态
crash> bt -a
CPU 0:
#0 [ffff880000000000] schedule at ffffffff81a12345
#1 [ffff880000000100] schedule_timeout at ffffffff81a13456
#2 [ffff880000000180] wait_for_completion at ffffffff81a14567
PID: 100   TASK: ffff88012a000000  CPU: 0   COMMAND: "thread_A"

CPU 1:
#0 [ffff880000010000] schedule at ffffffff81a12345
#1 [ffff880000010100] schedule_timeout at ffffffff81a13456
#2 [ffff880000010180] __down at ffffffff81a15678
PID: 101   TASK: ffff88012a001000  CPU: 1   COMMAND: "thread_B"

# 2. 查看不可中断进程
crash> ps -m | grep UN
  100  UN   0.0   0  ffff88012a000000  thread_A
  101  UN   0.1   0  ffff88012a001000  thread_B

# 3. 分析等待队列
crash> foreach UN bt
PID: 100   TASK: ffff88012a000000  CPU: 0   COMMAND: "thread_A"
#0 schedule
#1 schedule_timeout
#2 wait_for_completion
#3 some_function_A

PID: 101   TASK: ffff88012a001000  CPU: 1   COMMAND: "thread_B"
#0 schedule
#1 __down
#2 down
#3 some_function_B

# 4. 检查锁的持有者
crash> struct mutex ffff88012b000000
struct mutex {
  owner = 0xffff88012a000000,  # thread_A 持有
  wait_lock = {...},
  wait_list = {
    next = 0xffff88012b000020,
    prev = 0xffff88012b000020
  }
}

# 5. 追踪 thread_A 在等待什么
crash> bt -f 100
#2 wait_for_completion
    completion = 0xffff88012b001000
crash> struct completion ffff88012b001000
struct completion {
  done = 0,
  wait = {...}
}

# 6. 谁应当完成这个 completion？
crash> search -k ffff88012b001000
ffff88012a002000: ffff88012b001000  # 仅为引用；并不能识别完成者
```

### 根因分析

如果确切的锁地址吻合，并且源码/时序证据能够确立 B 必须发出 A 所等待的 completion
信号，那么这提示存在锁/completion 依赖环。在 B 的栈上找到一个指针，并不能确立该依赖。
只有验证了这些边之后才能记录该环；它并不自动等同于两把锁的 ABBA 模式。

---

## Case 3: 内存耗尽（OOM）

### 现象

```
Out of memory: Kill process 1234 (java) score 500 or sacrifice child
```

### 分析步骤

```
# 1. 查看内存统计
crash> kmem -i
                 PAGES        TOTAL      PERCENTAGE
TOTAL MEM       8388608      32 GB         ----
FREE            104857       400 MB         1%
USED            8283751     31.6 GB        98%
SHARED           524288       2 GB         6%
BUFFERS          262144       1 GB         3%
CACHED          1572864       6 GB        18%

# 2. 查看内存 zone
crash> kmem -z
ZONE  DMA:
  pages_free     = 4096
  pages_min      = 128
ZONE  DMA32:
  pages_free     = 65536
ZONE  NORMAL:
  pages_free     = 32768
ZONE  MOVABLE:
  pages_free     = 0

# 3. 查看 slab 使用情况
crash> kmem -s
# 按 OBJSIZE * ALLOCATED 排序得到对象字节数；TOTAL 是对象容量。
CACHE            NAME              OBJSIZE  ALLOCATED  TOTAL
ffff88012a000000 kmalloc-8192       8192    524288    600000
ffff88012a001000 kmalloc-4096       4096    262144    300000
ffff88012a002000 dentry              192    131072    150000
ffff88012a003000 inode_cache         592     65536     80000

# 4. 查看进程内存使用
crash> ps -G
# 按 RSS 字段排序，注意可能存在的行首活动任务标记。
PID    PPID  CPU   TASK        ST  %MEM   VSZ      RSS   COMM
1234   1     3   ffff88012a003000  IN  25.0  8GB    8GB   java
5678   1     2   ffff88012a004000  IN  15.0  5GB    5GB   python
9012   1     1   ffff88012a005000  IN  10.0  3GB    3GB   node

# 5. 查看大进程的详细信息
crash> vm 1234
PID: 1234   TASK: ffff88012a003000  CPU: 3   COMMAND: "java"
MM               PGD          RSS    TOTAL_VM
ffff88012b000000 ffff88012b001000  8GB    8GB

VMA           START          END     FLAGS FILE
ffff88012c000000 7f0000000000 7f0000800000 877b3b [heap]
ffff88012c001000 7f0000800000 7f0001000000 877b3b [heap]
...

# 6. 查看 OOM killer 记录
crash> log | grep -A 50 "Out of memory"
```

### 根因分析

- 内存使用率 98%
- java 进程占用 25% 内存
- NORMAL zone 几乎耗尽
- 可能存在内存泄漏

---

## Case 4: 空指针解引用

### 现象

```
BUG: unable to handle kernel NULL pointer dereference at 0000000000000010
```

### 分析步骤

```
# 1. 查看 panic 信息
crash> sys
PANIC: "BUG: unable to handle kernel NULL pointer dereference at 0000000000000010"

# 2. 查看调用栈
crash> bt
#0 __die at ffffffff8105a2b0
#1 exc_page_fault at ffffffff8105b3c0
#2 asm_exc_page_fault at ffffffff81c00bf4
#3 my_driver_ioctl at ffffffff81234560
#4 sys_ioctl at ffffffff81210000

# 3. 反汇编问题函数
crash> dis my_driver_ioctl
0xffffffff81234500 <my_driver_ioctl>:   push   rbp
0xffffffff81234501 <my_driver_ioctl+1>: mov    rbp,rsp
...
0xffffffff81234550 <my_driver_ioctl+80>: mov    rax,QWORD PTR [rdi+0x10]  # 崩溃点
...

# 4. 展开栈帧查看参数
crash> bt -f
#3 my_driver_ioctl at ffffffff81234550
    rdi = 0x0000000000000000   # NULL！
    rsi = 0x000000000000abcd

# 5. 确认结构体偏移
crash> struct -o my_device
struct my_device {
    [0x0] void *priv;
    [0x8] int state;
    [0x10] struct device *dev;   # +0x10 即崩溃偏移
}

# 6. 追踪 NULL 的来源
crash> bt -l
#3 my_driver_ioctl at /home/user/my_driver.c:123
crash> list my_driver.devices -s my_driver.device -h my_driver_head
```

### 根因分析

- 保存的故障时刻 `rdi` 为 NULL；其角色需结合对应的汇编确定
- 试图访问 `rdi + 0x10` 引发缺页异常
- 选择修复方案之前先追踪初始化和对象生命周期；仅加 NULL 检查可能掩盖更早的缺陷

---

## Case 5: 栈溢出

### 现象

```
kernel stack overflow (double-fault)
```

### 分析步骤

```
# 1. 检查栈溢出
crash> bt -v
PID: 1234   COMMAND: "worker"   STACK OVERFLOW DETECTED
    stack pointer: ffffc9000011fff0
    stack base:    ffffc90000120000
    stack limit:   ffffc90000124000
    overflow by:   16 bytes

# 2. 查看调用栈深度
crash> bt
#0 recursive_function at ffffffff81234560
#1 recursive_function at ffffffff81234580
#2 recursive_function at ffffffff81234580
...(repeated hundreds of times)
#500 recursive_function at ffffffff81234580

# 3. 查看栈使用情况
crash> bt -r
# 将保存的 SP 与实际栈边界比较；输出行数不等于字节数。

# 4. 检查大型结构体
crash> struct large_context
struct large_context {
    char buffer[4096];
    int data[1024];
    ...
}
SIZE: 8200  # 相对于这个 16KiB 栈而言偏大；需验证实际栈帧分配

# 5. 检查其他任务的栈状态
crash> foreach bt -v
```

### 根因分析

- 递归过深
- 或在栈上分配了大型结构体
- 需要改为动态分配或减少递归深度

---

## Case 6: Soft Lockup 检测

### 现象

```
BUG: soft lockup - CPU#3 stuck for 23s! [kworker/3:1:1234]
```

### 分析步骤

```
# 1. 检查系统信息和 panic 原因
crash> sys
PANIC: "soft lockup detected"

# 2. 查看崩溃时的 CPU 状态
crash> bt -a
CPU 0:
...
CPU 3:   # <-- 卡住的 CPU
#0 native_queued_spin_lock_slowpath at ffffffff81a12345
#1 queued_spin_lock_slowpath at ffffffff81a13456
#2 _raw_spin_lock at ffffffff81a14567
#3 my_driver_process at ffffffff81234560
PID: 1234   TASK: ffff88012a000000  CPU: 3   COMMAND: "kworker/3:1"

# 3. 检查 CPU 是否在循环中自旋
crash> bt -f 1234
#3 my_driver_process at ffffffff81234560
    rsp: ffffc90000123e00
    rdi: ffff88012b000000   # 锁指针
    rsi: 0000000000000001   # 已加锁状态

# 4. 检查锁状态
crash> struct spinlock ffff88012b000000
struct spinlock {
  raw_lock = {
    val = {
      counter = 1     # 按本构建的锁位布局解码；不是 owner ID
    }
  }
}

# 5. 查找引用；持有者需另行调查
crash> search -t ffff88012b000000
PID: 5678  TASK: ffff88012a001000  CPU: 2  COMMAND: "thread_B"

# 6. 检查 thread_B 的状态
crash> bt 5678
PID: 5678   TASK: ffff88012a001000  CPU: 2   COMMAND: "thread_B"
#0 schedule
#1 schedule_timeout
#2 __mutex_lock_slowpath
#3 mutex_lock
#4 another_function

# 7. 检查 timer 队列
crash> timer
JIFFIES: 4294891234
...
```

### 根因分析

自旋的栈支持存在锁竞争，但地址搜索并不能识别普通 spinlock 的持有者。在断言 B 持锁睡眠
之前，需根据源码以及可用的时序/lockdep 证据确立持有关系和顺序。如果对不可睡眠的
spinlock 确认了这一点，则违反了其原子上下文约定。PREEMPT_RT 上的锁类型需另行解码。

### 修复策略

```c
// 修复前：持有 spinlock 时睡眠
spin_lock(&my_lock);
down(&semaphore);  // BUG：可能睡眠！
spin_unlock(&my_lock);

// 可能的重构：释放锁之前先验证数据/生命周期不变量
spin_lock(&my_lock);
got_value = value;  // 释放锁之后的后续使用必须仍然有效
spin_unlock(&my_lock);
down(&semaphore);  // OK：未持有 spinlock
```

---

## Case 7: 内核模块（驱动）崩溃

### 现象

```
BUG: unable to handle kernel paging request at 0000000000000000
RIP: 0010:my_driver_ioctl+0x56/0x100 [my_driver]
```

### 分析步骤

```
# 1. 检查模块信息
crash> mod
NAME               BASE               SIZE
my_driver          ffffffffa0100000  16384

# 2. 查看崩溃位置
crash> bt
#0 __die at ffffffff8105a2b0
#1 exc_page_fault at ffffffff8105b3c0
#2 my_driver_ioctl at ffffffffa0123456 [my_driver]
#3 vfs_ioctl at ffffffff81210000
#4 sys_ioctl at ffffffff81210100

# 3. 反汇编问题函数
crash> dis my_driver_ioctl
0xffffffffa0123400 <my_driver_ioctl>:    push   rbp
...
0xffffffffa0123456 <my_driver_ioctl+0x56>: mov    (%rax),%rbx  # 在此崩溃

# 4. 查看带源码信息的函数
crash> bt -l
#2 my_driver_ioctl at /home/user/my_driver.c:234

# 5. 展开栈查看寄存器值
crash> bt -f
#2 my_driver_ioctl at ffffffffa0123456
    rax = 0x0000000000000000   # NULL 指针！
    rbx = 0xffff880123456000
    rcx = 0x0000000000000001

# 6. 检查模块数据结构
crash> struct my_device_data 0xffff880123456000
struct my_device_data {
  lock = {...},
  buffer = 0x0,        # NULL！
  size = 4096,
  ...
}

# 7. 列出该模块结构体的所有实例
crash> list my_device.list -s my_device -h my_device_head
ffff880123456000
  lock = {...}
  buffer = 0x0        # 问题：buffer 为 NULL
  size = 4096
```

### 根因分析

- `my_device_data.buffer` 为 NULL
- 代码试图对其解引用：`mov (%rax), %rbx`，其中 `rax = 0`
- 初始化失败或更早的生命周期错误仍有待确立

### 修复策略

```c
// 在驱动代码中：
static long my_driver_ioctl(struct file *filp, unsigned int cmd, unsigned long arg)
{
    struct my_device_data *data = filp->private_data;

    if (!data || !data->buffer) {  // 仅为示意性防护；需调查无效状态的成因
        pr_err("buffer not allocated\n");
        return -ENOMEM;
    }
    // ... rest of code
}
```

---

## Case 8: Slab 损坏检测

### 现象

```
kernel: Slab corruption (kmalloc-256) detected
kernel: Object 0xffff88012a001000: padding bytes corrupted
```

### 分析步骤

```
# 1. 检查 slab 信息
crash> kmem -i
                 PAGES        TOTAL      PERCENTAGE
TOTAL MEM       8388608      32 GB         ----
FREE            104857       400 MB         1%
...
SLAB            1572864       6 GB        18%

# 2. 找出被破坏的 slab cache
crash> kmem -S kmalloc-256
CACHE    NAME          OBJSIZE  ALLOCATED  TOTAL  SLABS  SSIZE
ffff88012a000000  kmalloc-256   256       150      200    13    8k

# 3. 检查被破坏的对象
crash> rd 0xffff88012a001000 34
ffff88012a001000:  0000000000000001 0000000000000002   ................
...
ffff88012a001100:  deadbeefcafebabe 5a5a5a5a5a5a5a5a   # 可疑的值；并非标准 redzone 的证明

# 4. 确认所属 cache；分配历史需要另行跟踪
crash> kmem 0xffff88012a001000
CACHE: ffff88012a000000  NAME: kmalloc-256
SLAB:  ffff88012a010000
OBJECT: 0xffff88012a001000

# 5. 检查相邻对象是否损坏
crash> kmem -S kmalloc-256 | grep -A5 -B5 ffff88012a001

# 6. 搜索内存模式
crash> search -k deadbeefcafebabe
ffff88012a001100: deadbeefcafebabe   # 需确认实际对象边界和 redzone 位置

# 7. 使用已捕获的分配/释放/源码证据识别写入者。
# 用户 VMA 输出中出现内核 slab 地址，并不能确立分配归属。
```

### 根因分析

最早的分配器报告以及确切的对象/redzone 边界可以确立发生了覆写。仅凭显示出的魔数值
和相邻对象，无法识别写入者、证明发生了溢出，也无法提供分配/释放历史。
要检验这些假设，需使用捕获的跟踪或 sanitizer 证据。

### 修复策略

```c
// 检查相邻分配
crash> rd 0xffff88012a000e00 20  # 前一个对象的末尾
crash> rd 0xffff88012a001200 20  # 下一个对象的起始

// 在内核代码中，确保做边界检查
memcpy(dest, src, min(size, allocated_size));
```

---

## Case 9: 中断上下文问题

### 现象

```
BUG: scheduling while atomic: swapper/0/0/0x00000100
```

### 分析步骤

```
# 1. 检查崩溃的进程
crash> ps | grep swapper
  0  SW   0.0   0  ffff88012a000000  swapper/0

# 2. 查看调用栈
crash> bt
PID: 0   TASK: ffff88012a000000  CPU: 0   COMMAND: "swapper/0"
#0 __schedule_bug at ffffffff8105a2b0
#1 schedule at ffffffff81a12345
#2 schedule_timeout at ffffffff81a13456
#3 wait_for_completion at ffffffff81a14567
#4 my_interrupt_handler at ffffffff81234560
#5 handle_irq at ffffffff81001234

# 3. 使用本构建中与架构相关的存储方式恢复 preempt 状态。
# 它并非普遍都是 task_struct.preempt_count 成员。
preempt_count = 0x100   # 对照匹配的 include/linux/preempt.h 和配置进行解码

# 4. 验证中断上下文
crash> bt -f
#4 my_interrupt_handler
    preempt_count = 0x100   # 单凭它不能证明处于 hard-IRQ 上下文

# 5. 检查问题函数
crash> dis my_interrupt_handler
...
call wait_for_completion   # BUG：中断中可能睡眠！
...
```

### 根因分析

- `wait_for_completion()` 可能睡眠
- 从中断处理函数（原子上下文）中调用
- 内核检测到在 preempt_count 非零时尝试调度

### 修复策略

```c
// 修复前：在中断上下文中睡眠
irqreturn_t my_interrupt_handler(int irq, void *dev_id)
{
    wait_for_completion(&done);  // BUG！
    return IRQ_HANDLED;
}

// 修复后：使用可睡眠的 workqueue，而不是 tasklet/softirq 回调
irqreturn_t my_interrupt_handler(int irq, void *dev_id)
{
    schedule_work(&my_work);  // 推迟到进程上下文
    return IRQ_HANDLED;
}

void my_work_func(struct work_struct *work)
{
    wait_for_completion(&done);  // OK：不在中断中
}
```

---

## Case 10: Double Fault 分析

### 现象

```
PANIC: double fault
```

### 分析步骤

```
# 1. 检查系统信息
crash> sys
PANIC: "double fault"

# 2. 查看崩溃栈
crash> bt
PID: 1234   TASK: ffff88012a000000  CPU: 0   COMMAND: "test"
#0 double_fault at ffffffff81c01234
#1 ???
#2 ???

# 3. 检查栈指针有效性
crash> set
TASK: ffff88012a000000  CPU: 0  COMMAND: "test"
RSP: ffffc90000123fc0   # 检查其是否有效
RBP: 0000000000000000   # 本身并不是损坏的证据

# 4. 检查原始栈
crash> bt -r
stacktop: ffffc90000124000
[...corrupted stack data...]

# 5. 检查 thread info
crash> struct thread_info ffff88012a000000
struct thread_info {
  flags = 0,
  status = 0,
  ...
}

# 6. 查找栈损坏模式
crash> rd ffffc90000120000 4096 | grep -v "00000000"

# 7. 检查是否为栈溢出
crash> bt -v
Stack pointer 0xffdf0000 is not in kernel stack range
```

### 根因分析

Double fault 是异常投递失败，并非任意一对嵌套故障都算。在选择栈溢出、无效栈或其他
投递错误之前，需检查该架构的异常状态、栈映射以及 TSS/IST。

### 常见原因

| 原因 | 检测方式 |
|-------|-----------|
| 栈溢出 | `bt -v` 显示溢出 |
| RSP 损坏 | RSP 超出有效范围 |
| 无效 TSS | 检查 `struct tss_struct` |

---

## 速查：工具选择指南

| Bug 类型 | 主要工具 | 辅助工具 |
|----------|--------------|-----------------|
| Kernel panic/crash | crash utility | kdump, netdump |
| 死锁 | crash `bt -a`, `search` | lockdep |
| OOM | crash `kmem -i` | memwatch |
| 空指针 | crash `bt`, `struct`, `dis` | KASAN |
| 栈溢出 | crash `bt -v`, `bt -r` | STACKPROTECTOR |
| Soft lockup | crash `bt -a`, `search -t` | lockdep |
| 模块崩溃 | crash `mod`, `dis`, `struct` | KASAN |
| Slab 损坏 | crash `kmem -S`, `rd`, `search` | SLUB debug |
| 中断问题 | crash `bt`, `struct task_struct` | lockdep |
| Double fault | crash `bt -v`, `bt -r` | KASAN |
| 锁阻塞（ARM64） | `bt -f`, `dis -xl`, `rd` | 栈分析（本案例研究） |
| SLUB UAF | KASAN + `kmem -S` | 有针对性的 `slub_debug=P`，并配合生命周期证据 |

---

## Case 11: 从栈推导 ARM64 rwsem 锁

> **来源**：[Kernel panic 实验室 - Kernel panic 实战之读写锁推导](https://mp.weixin.qq.com/s/szDQ9wOJDwcWo2AStiikPw)

### 现象

某任务卡在等待读写信号量。仅凭一个被阻塞的 rwsem 任务并不能确立 soft lockup；
需另行检查调度器/watchdog 的进展。

### Backtrace

```
#0 schedule_preempt_disable at xxxxxx
#1 rwsem_down_write_slowpath at xxxxxx
#2 down_write at xxxxxx
```

该栈只定位到一次 rwsem 等待；owner 的进展以及后续的任何 panic 都需要另行取证。

### 分析步骤

```console
# === Step 1: 理解 FP (x29) 与 SP ===
# FP（[...] 中的值）= 函数的帧指针，在函数入口处设置
# SP = 当前栈指针，在函数执行期间会变化
# bt 中 rwsem_down_write_slowpath 的 FP = fffffc09c4f3b30

# === Step 2: 找出锁指针的来源 ===
crash> dis -xl down_write
    mov  x0, x19        # x0 = x19（rwsem 指针！）
    mov  w1, #0x2
    bl   rwsem_down_write_slowpath
# 因此 x19 保存的是 rw_semaphore 的地址

# === Step 3: 找出被调用者在哪里保存 x19 ===
crash> dis -xl rwsem_down_write_slowpath
    stp  x20, x19, [sp, #176]    # x20 位于 sp+176；x19 位于 sp+184
    add  x29, sp, #0x60          # FP = SP + 0x60
# 因此：SP = FP - 0x60
#     x19 保存在 SP + 176 + 8

# === Step 4: 计算栈地址 ===
# FP = 0xfffffc09c4f3b30
# SP = 0xfffffc09c4f3b30 - 0x60 = 0xfffffc09c4f3ad0
# x19 槽位 = SP + 176 + 8 = 0xfffffc09c4f3ad0 + 0xb8 = 0xfffffc09c4f3b88

# === Step 5: 从栈中读取 x19 ===
crash> rd fffffc09c4f3b88
    fffffc09c4f3b88:  fffff80f78b0b00   # ← 这就是锁地址！

# === Step 6: 检查该锁 ===
crash> struct rw_semaphore fffff80f78b0b00 -x
struct rw_semaphore {
  count = ...,               # 按本构建解码 reader/writer/waiter 位
  owner = 0xffff8800abcde000, # 先验证 owner 标志位和 reader-owned 状态
  wait_list = {
    next = 0xffff8800f0000120,
    prev = 0xffff8800f0000120
  },
  ...
}

# === Step 7: 找出 owner 任务 ===
crash> task ffff8800abcde000
PID: 5678   TASK: ffff8800abcde000  CPU: 2  COMMAND: "writer_thread"
```

### 根因分析

- 该任务阻塞在 `0xfffff80f78b0b00` 处的 `rw_semaphore` 上
- Owner：PID 5678（`writer_thread`）
- 需检查 owner 在做什么：`bt 5678`
- 如果 owner 也在等待，沿依赖关系继续追踪，直到证实形成闭环；仅仅是另一次等待并不构成 ABBA 的证明

### 该技术为何有效

AArch64 ABI 将 `x19-x28` 定义为 **callee-saved**（被调用者保存）寄存器。这意味着：
- 调用者把参数放入 `x19`（此处为：rwsem 指针）
- 如果被调用者覆盖 `x19`，它必须保存传入的值；需识别其实际保存位置
- 读取保存的值即可还原原始参数

这是一种**通用技术**，适用于任何把 callee-saved 寄存器保存到栈上的函数。

### x86_64 对应做法

在 x86_64 上，函数参数通过 RDI、RSI、RDX、RCX、R8、R9 传递 —— 但在 x86_64 SysV ABI 中它们是 **caller-saved**（调用者保存），因此跨调用不会被保留。

对于 x86_64 的锁推导：
- 用 `bt -f` 获取原始栈帧数据，再根据匹配的汇编或保存的异常状态还原参数
- 或用 `dis -l function` 查找参数来源
- 注意：使用 `-fomit-frame-pointer`（发布构建中常见）时，手动遍历栈帧可能失败

---

## Case 12: SLUB Use-After-Free（简单型与错位型）

> **来源**：[Kernel panic 实验室 - Slub use after free 问题讨论](https://mp.weixin.qq.com/s/SmFNmwoz4lr6F7zBi0VQqA)

### 现象

```
kernel BUG at lib/list_debug.c:53!
or
slab-out-of-bounds / general protection fault in freelist handling
```

Panic 显示 `cpu_slab.freelist` 已损坏，其异常值指向无效内存。

### 两种不同的 UAF 场景

#### 变体 1：简单 UAF（同一模块）

```
1. Module A: kmalloc(object M)         # M 现在已分配
2. Module A code 1: kfree(M)            # M 回到 freelist
3. Module A code 2: uses M (UAF!)      # M 的 freepointer 被数据覆盖
4. Module A code 2: kfree(M) again     # M 被再次释放（double free）回到 freelist
5. Later: another kmalloc triggers panic
   because cpu_slab.freelist is now garbage
```

**证据局限**：freelist 受损与对已释放存储的写入相吻合，但相邻字段完好并不能排除溢出或其他写入者。

**修复**：
```bash
# 启用 KASAN，在第 3 步捕获 UAF
kasan_multi_shot             # 内核启动参数，用于重复报告
# 或使用 CONFIG_KASAN=y 重新编译
```

#### 变体 2：错位 UAF（不同模块）

```
1. Module A: kmalloc(object M)
2. Module A code 1: kfree(M)         # M 回到 freelist
3. Module B: kmalloc(...) → system returns M to B
4. Module A code 2: uses stale M    # A 覆写了 B 当前的对象
5. Module A code 2: kfree(M)         # A 错误地释放了 B 当前的分配
6. Module B continues using M (already corrupted)
7. Later: kmalloc triggers panic
```

**为何更难检测**：当同一地址有效地分配给 B 时，基于地址的 KASAN 检查可能漏掉 A 的陈旧访问。
A 错误地释放之后，B 之后的访问才可能触发 UAF 报告。因此报告方模块可能只是受害者；
检测与归因取决于模式和时机。

**修复**：增强 slub debug，记录**多条 trace 路径**（A 和 B 双方的 alloc + free）。

### 分析步骤

```console
# === Step 1: 检查被破坏的 slab cache ===
crash> kmem -i
                 PAGES        TOTAL      PERCENTAGE
SLAB            1572864       6 GB        18%
# ↑ SLAB 大小异常？

# === Step 2: 找出被破坏的 cache ===
crash> kmem -S kmalloc-256
CACHE    NAME          OBJSIZE  ALLOCATED  TOTAL  SLABS  SSIZE
ffff88012a000000  kmalloc-256   256       150      200    13    8k

# === Step 3: 检查被破坏的对象 ===
crash> rd 0xffff88012a001000 34
ffff88012a001000:  0000000000000001 0000000000000002   # 对象数据正常
...
ffff88012a001100:  deadbeefcafebabe 5a5a5a5a5a5a5a5a   # 可疑的值；并非标准 redzone 的证明

# === Step 4: 确认所属 cache，而不是分配归属 ===
crash> kmem 0xffff88012a001000
CACHE: ffff88012a000000  NAME: kmalloc-256
SLAB:  ffff88012a010000
OBJECT: 0xffff88012a001000

# === Step 5: 搜索 poison 模式（变体 2）===
crash> search -k deadbeefcafebabe
ffff88012a001100: deadbeefcafebabe   # 需确认实际对象边界和 redzone 位置！

# === Step 6: 获取分配/释放跟踪以及源码路径证据 ===
# foreach vm 无法识别拥有某个内核 slab 分配的模块。
```

### 根因

- **变体 1**：同一模块内的生命周期误用；KASAN 可能捕获已插桩的陈旧访问或无效释放。
- **变体 2**：A 错误地释放了 B 正在使用的分配；B 之后可能报告 UAF，而最初的陈旧访问逃过了检测。

### 预防

| 方法 | 效果 |
|--------|--------------|
| `CONFIG_KASAN=y` | 可检测已插桩的无效访问/释放；模式、复用和时机会限制覆盖范围 |
| `slub_debug=P` bootarg | 启用 poisoning/校验；之后的分配器检查可能发现损坏，但找不到写入指令 |
| `slub_debug=u,kmalloc-N` | 为特定 cache 记录 alloc/free trace |
| 带多 trace 的增强 slub | 记录多条 alloc/free 路径（Kernel panic 实验室 方案） |

### 关键洞见

> 在与复用相关的 UAF 中，报告方模块可能只是受害者。需调查捕获的分配/释放历史和源码路径；不要仅凭当前 owner 推断写入者。

关于 slub_debug 标志和跟踪的局限，参见 `debug-tools-guide.md` §5。

---

## Case 13: 从 Oops 重建 GRO 头部偏移

**来源：** [Cloudflare — The tale of a single register value](https://blog.cloudflare.com/the-tale-of-a-single-register-value/)
（2021）。这是对已发布事故的浓缩分析，并非新的复现。下面的偏移仅属于该构建。

### 现象与证据

零星的 IPv4 协议栈故障出现在 `skb_gso_transport_seglen()`。可用的 Oops 包含故障指令和寄存器，
但没有完整的 vmcore。该指令读取 `RCX + 0xc` 处的一个字节，对应 TCP 头的 data-offset 字段。
反汇编显示 RAX/RSI 保留了内层与外层传输头偏移之差：`0xfeda`。

### 分析链

1. 解释偏移之前，先匹配内核构建、符号和指令字节。从故障点向后追踪寄存器赋值；
   参数寄存器可能已被复用。
2. 对照该构建的 `sk_buff` 布局映射成员偏移。算术结果提示头部偏移有误，
   但单凭它并不能排除之前已发生的损坏。
3. 沿着接收/转发路径追踪：已发布的 trace 包含带 XDP 的 veth 轮询和 GRO 聚合。
   作者随后的受控跟踪确立了外层传输头偏移为 290 字节。
4. 将这一额外证据与保存的差值结合：

   ```text
   inner offset = 0xfeda + 290 = 65532 = 0xfffc
   attempted byte = skb->head + 0xfffc + 0xc
   ```

   这表明读取位置超出缓冲区起始处约 64 KiB。数值 290 无法仅从寄存器差值推导出来，
   对于不同的事故不得猜测。
5. 检查 GRO 完成路径。作者发现内层传输头偏移没有被更新，并在修复后验证了偏移正确。

### 结论与局限

来源指出的修复为 `d51c5907e980`，它在 TCP/UDP GRO 完成路径中设置内层传输头偏移。
对于其他内核，在声称存在同一缺陷之前，需检查受影响的代码和发行版 backport。

Agent 可以分析提供的 Oops/反汇编证据，并对离线文件使用现有封套。
不支持的布局/GDB 查询属于经授权的人工离线会话；不得绕过封套。本案例不授权重放数据包、
附加实时探针或复现崩溃。如果缺少布局或数据包路径证据，应报告偏移损坏假设，
而不是已确认的 GRO 缺陷。

---

## Case 14: InfiniBand 分配失败与错误路径 Double Free

**来源：** [Red Hat Solution 6407811](https://access.redhat.com/solutions/6407811)。
已发布的 vmcore 分析涉及内存压力/碎片化下的 InfiniBand 端口设置。其地址和结构体布局与构建相关。

### 现象与证据

创建 InfiniBand 端口属性时的一次失败，最终在 `ib_port_release()` 中出现故障。
RAX 包含已释放内存的 poison 模式 `0x6b...`。更早的内核消息记录了一次分配失败；
slab 跟踪保留了相关对象的分配和释放历史。

### 分析链

1. 根据时间线确立最初的分配失败和之后的释放故障。低内存解释了为何进入清理流程，
   但不能说明该清理是否正确。
2. 解码故障的加载指令，并沿 `ib_port` 及其 `pkey_group` 跟踪成员访问。来源通过一个其值
   保留到故障指令处的寄存器恢复出该 group 的地址。
3. 验证 cache 归属、对象边界和分配状态。poison 值只是线索；它不能识别谁释放了对象，
   也不能证明发生了第二次释放。
4. 将可用的分配/释放跟踪记录与源码对照。在该事故中它们指向端口属性设置路径。
   如果未启用跟踪或页面被过滤，则将该历史标记为不可用。
5. 遍历各错误出口和回调：setup 释放了 `pkey_group`，随后 `kobject_put()` 调用 release 回调，
   而此时 group 指针仍指向已释放的存储。release 路径再次使用/清理了该存储。

### 结论与局限

证据支持 InfiniBand 中存在错误路径生命周期缺陷，内存压力是其触发条件。厂商来源列出了已修复的内核构建；
需比对确切的分支/backport，而不是把其版本阈值套用到每个发行版。

在支持的范围内使用封套 triage、有界内存读取和符号反汇编。超出封套的 cache/布局/跟踪查询需要经授权的
人工离线分析；需保留返回的证据和访问控制。作为本离线案例的一部分，不得启用 SLUB 插桩或制造内存压力。
未来的收集计划需要确切主机/操作授权、有界范围、受保护的输出和回滚；刻意的崩溃测试仍仅限人工执行。

---

## Case 15: 文件系统 Writeback 等待自身的 Reclaim 依赖

**来源：** [Red Hat Solution 2973771](https://access.redhat.com/solutions/2973771)。
示例转储使用 RHEL 7 上的 ext4；厂商也讨论了包括 XFS 在内的本地文件系统存在同一类 writeback/reclaim 依赖。

### 现象与证据

某个位于 memory cgroup 下的写入者持续阻塞。其栈从文件系统 writeback 进入分配、memcg reclaim 和
`wait_on_page_bit()`。仅凭被阻塞的任务也可能是 I/O 缓慢，所以被等待的对象很关键。

### 分析链

1. 获取阻塞栈并识别分配/reclaim 的转换点。根据实际反汇编和保存的栈槽恢复 page 参数；
   不要假定历史上的 R14 或栈偏移对另一个构建有效。
2. 验证该 page 及其标志。已发布的 page 被标记为 writeback。沿其 mapping 找到
   `address_space.host`，以识别关联的 inode。
3. 恢复原始文件系统 writeback 所涉及的 inode 并比较身份。在来源分析中，被等待的 page 属于该 inode。
4. 检查提交顺序以确立环路。仅凭 inode 地址相等并不能证明当前任务必须完成待处理的 I/O：

   ```text
   prepare filesystem writeback
       -> allocate memory -> memcg reclaim
       -> wait for a page's writeback completion
       -> requires I/O submission by the blocked preparation path
   ```

5. 将这一环路与等待慢速设备的、已提交的请求区分开。缺少提交证据时，死锁假设仍悬而未决。

### 结论与局限

厂商的分析确立了 writeback/reclaim 依赖环，并指出了已修复的 RHEL 内核。不要求存在 mutex-owner 环。
对于新的事故，在应用该结论之前，需对照捕获的构建验证 page 状态、mapping、inode 身份和提交顺序。

Agent 在离线文件上使用封套 `flow-deadlock`、有界读取和符号反汇编。封套不支持的 page/mapping/inode
遍历属于经授权的人工离线查询，而不是恢复任意解释器输入的理由。缺失或被过滤的 page 数据应保持为未知。
不得依据本案例研究复现挂起，或更改 cgroup 限制、存储或启动配置。

---

## Case 16: ARM64 单比特指针损坏假设

**来源：** [一杯linux — 从一段 Kernel 日志，判断 DDR Bit Flip 特征](https://mp.weixin.qq.com/s/HkV9H8FkyRkYW2s0_W6q0w)
（2026-11-10）。这里概述的是作者对 Qualcomm 平台的分析；本地未分析过匹配的转储。
下面的地址、偏移和符号结果均为该已发布构建的观察结果。

### 证据与重建

报告的 PC 为 `exit_mmap+0x280`，ESR 为 `0x96000004`，保存的 X8 为 `0xffefffd6dd3ea860`，
故障地址为 `0xffefffd6dd3ea868`。该 syndrome 表明是当前 EL 的数据中止，level-0 转换故障，读访问。
故障指令字 `f9400508` 解码为使用 X8 加 8 字节的 64 位加载；因此：

```text
effective address = 0xffefffd6dd3ea860 + 8
                  = 0xffefffd6dd3ea868
```

前一条加载从 X22 加 `0x70` 处的对象中取出 X8，随后做了 null 检查。这把坏值与一次实际的指针使用联系起来，
而不是某个偶然的寄存器。

来源中同一次启动的 kernel-offset 记录给出：

```text
runtime image base = 0xffffffc080000000 + 0x165be00000
                   = 0xffffffd6dbe00000
candidate pointer  = 0xffffffd6dd3ea860
observed XOR candidate = 0x0010000000000000 = 1 << 52
```

作者报告符号查找把该候选值精确映射到 `generic_file_vm_ops`，分类为 `(D)`，即数据。结合匹配的反汇编，
这支持它是一个候选的 operations 表指针。表基址、位于基址加 8 处的回调槽，以及存放在该槽中的函数指针，
是三个不同的值。所报告的异常发生在读取该槽的时候：该指令并没有加载或调用该回调。

### 结论与局限

证据支持单比特指针损坏假设，但不能证明该候选值就是原始值，也不能证明变化由 DDR 引起。
对于其他事故，需对照其匹配的构建验证镜像边界、确切符号和对象成员布局；仅凭地址高于镜像基址或靠近某个符号是不够的。
保留原始值，并将竞争的软件、生命周期和设备写入解释与硬件记录一并检验。
参见 [指针损坏工作流](evidence-first-workflow.md#511-arm64-单比特指针损坏假设)。

Agent 对离线的常规文件转储使用现有封套操作。不支持的符号/布局查询以及厂商特定的原始转储加载属于经授权的人工离线会话。
不得绕过封套，也不得复用本次启动的布局参数。本案例不增加实时实验或内存修复操作。

---

## Case 17: NFSv4 卸载与槽位生命周期

在 [Scott Mayhew 分析的两份 vmcore](https://lore.kernel.org/all/20211101200623.2635785-1-smayhew@redhat.com/T/) 中，一份栈里有
`nfs41_free_stateid_done()` 和无效指令指针，另一份在
`nfs4_xdr_dec_free_stateid()` 发生异常。两个不同的故障点有什么联系？

### 证据与推导

1. 沿 RPC 任务的 `tk_calldata` 找到 `nfs_free_stateid_data`，再查看
   `res.seq_res.sr_slot`。分别从每份转储还原槽位。
2. 第一份转储的 `kmem` 显示 `kmalloc-64` 中有无效的空闲链指针。
   第二份启用了 SLUB 调试，槽位的 `table`、`next` 和 `generation` 字段
   都填满了重复的 `0x6b`。
3. 检查由谁维持会话的生命周期。卸载可能已经销毁槽位表，此时尚未完成的
   FREE_STATEID 任务仍需在完成回调中访问槽位。

### 结论与局限

同一个生命周期缺口可以解释两处不同的异常。单凭毒化值无法识别释放路径。
对照目标分支核查 [`576acc259146`](https://github.com/torvalds/linux/commit/576acc259146af848cec0940f573f7125a116b9f) 的两端。`nfs41_free_stateid()` 获取客户端引用，
`nfs41_free_stateid_release()` 归还引用。若引用已覆盖回调全过程，应先排查其他写入者和更早的资源销毁路径。

---

## Case 18: RAID5 刷新等待暂存的 IO

回归报告提到 6.7.1，而 [Junxiao Bi 分析的转储](https://lore.kernel.org/all/739634c3-3e21-44dd-abb1-356cf54e54fd@oracle.com/) 来自 6.8.0-rc5。
应分别记录报告版本和实际分析的构建。

### 证据与推导

1. 从 `ps -m` 和 `bt 876` 出发，沿阻塞的超级块写请求及其 `bio` 找到硬件队列的刷新状态。
   `flush_data_in_flight` 为 1，专用的 `flush_rq` 却空闲。两者描述的是不同的请求。
2. [后续分析](https://lore.kernel.org/all/d3cdebfe-17c0-4f61-9ad9-71d9de2339b2@oracle.com/)找到了另一笔请求。它仍暂存在 RAID 线程的块层 plug 中。
   只看计数器，无法区分仍在暂存的请求与已经发往设备但响应缓慢的请求。
3. 逐项找出能改变等待状态的任务，从而闭合等待环。

   ```text
   md0_reclaim needs the superblock POSTFLUSH to complete
     -> POSTFLUSH waits for the other data request
     -> md0_raid5 must drain its plug to issue that request
     -> md0_raid5 waits for MD_SB_CHANGE_PENDING to clear
     -> md0_reclaim must finish the superblock update to clear it
   ```

### 结论与局限

[报告者应用试验补丁后未再复现挂起](https://lore.kernel.org/all/20240310051321.9812-1-dan@danm.net/)。核对 [`151f66bb618d`](https://github.com/torvalds/linux/commit/151f66bb618d1fd0eeb84acb61b4a9fa5d8bb0fa) 的实际实现。
若 `md_check_recovery()` 返回后标志仍在，后台线程跳过本轮 I/O 发送，待唤醒后继续。
缺少 plug 和完成依赖的证据时，阻塞栈只能说明进度停在何处。

---

## Case 19: ARM64 寄存器与内存不一致

[Yuan Chen 的追踪子系统报告](https://lore.kernel.org/linux-trace-kernel/20251001022025.44626-1-chenyuan_fl@163.com/)中，异常现场保存的 X21 为零，
而同一对象在采集时的 `perf_events` 指针却非零。

### 证据与推导

1. 该构建的 `kprobe_perf_func+0x2c` 从 `[X24,#120]` 加载 X21。
   触发异常的 `+0x30` 指令使用 `[X21,X0]`。区分指针字段的地址和读出指针后用它计算的地址。
2. 报告中 `trace_event_call.perf_events` 的字节偏移为 120。
   用 `inspect-field trace_event_call perf_events` 核对目标布局，再把保存的 X24 值作为
   可选的十六进制对象基址重复查询。比较前核实寄存器来源和对象生命周期。
3. X21 保留了先前的加载结果，稍后检查内存无法还原该 CPU 当时能看到的全部内容。
   启用路径允许读取方先看到启用标志，却还看不到初始化后的指针。

### 结论与局限

[`9cf9aa7b0acf`](https://github.com/torvalds/linux/commit/9cf9aa7b0acfde7545c1a1d912576e9bab28dc6f) 在发布标志时使用 release 语义，并在读取时配对使用 acquire 语义。
核查目标分支的两端。仅凭数值差异，无法区分内存序问题、稍后的写入和对象复用。
若无法核对发布路径，应保留这些解释。

---

## Case 20: SRP 资源回收与补丁回退

[SRP 调查](https://lore.kernel.org/all/ea467e1c-dc50-a0cd-2714-22551ec327b1@fujitsu.com/)对照了两份 KASAN 报告，原先位于
`srp_exit_cmd_priv+0x27`，加入诊断代码的构建则位于 `+0x6c`。
应分别用对应的模块解析偏移。

### 证据与推导

1. 沿 `srp_target_port.srp_host` 找到 `srp_host.srp_dev`，再查看
   `srp_device.dev`。报告里的最后一个字段为零。
2. 在加入诊断代码的构建中，`dis -s` 将 `+0x6c` 映射到读取
   `target->srp_host->srp_dev` 的位置，下一行才读取 `dev->dev`。
   单凭字段为零无法判断哪次访问触发了 KASAN。
3. 对比请求清理时调用驱动退出回调的时机和回调所需资源的销毁时机。
   [`f323896fe6fa`](https://github.com/torvalds/linux/commit/f323896fe6fa8fa55ed37cb8b804fa97ead641c3) 将标签集清理提前，以处理释放后使用问题。

### 结论与局限

[`2b36209ca818`](https://github.com/torvalds/linux/commit/2b36209ca8182c5e0221dd416106d434de433d34) 回退了这项改动。`scsi_remove_host()` 的调用者可能仍持有设备、
目标或主机引用，而继续推进又需要先释放该引用。核对最终源码和发行版补丁记录，
同时检查生命周期与等待依赖。仅在提交历史中找到第一项改动，不能据此推荐它或宣称运行中的构建已修复。

---

## 其他资源

- **Crash Utility Whitepaper**: https://crash-utility.github.io/crash_whitepaper.html
- **Crash Utility Documentation**: https://crash-utility.github.io/
- **Crash Help Pages**: https://crash-utility.github.io/help_pages/
- **Linux Kernel Debugging Book**: https://github.com/PacktPublishing/Linux-Kernel-Debugging

---

## 需要更深入的调试？

对于超出 crash utility 分析范围的高级调试方法（KASAN、Kprobes、Kmemleak 等），请参阅 `references/zh/debug-tools-guide.md`，了解内核配置和工具设置的指导。
