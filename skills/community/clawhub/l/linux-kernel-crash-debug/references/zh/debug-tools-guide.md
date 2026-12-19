# 内核调试工具指南

> 中文阅读版，以英文版 `references/debug-tools-guide.md` 为准。

> **本指南介绍 crash 工具分析之外的进阶调试方法。**
> 这些工具通常需要使用特定配置选项重新编译内核，或编写内核模块。

## Live-System 安全门禁

以下在线操作均为 **OPERATOR-ONLY**，包括启用跟踪、写入 debugfs/procfs、加载模块及更改启动参数。Agent 只能分析已经采集的证据，不得执行这些步骤。运维人员须取得具体主机与动作的明确授权，并确认处于实验环境或批准的维护窗口。若清理失败，立即停止后续采集，在同一会话核对并恢复本次创建的资源，报告遗留状态。

对每一次获得授权的 live 采集：记录当前设置，选择范围最窄的函数/对象和较短的持续时间，仅将输出写入受保护的 case 目录，并在启用工具之前定义好清理步骤。清理必须在同一会话内完成。除非必不可少且已获明确批准，否则不要采集路径名、缓冲区、凭据或业务负载。Agent 不得主动触发刻意的 panic 或重启。

---

## 概览

当 crash 工具分析无法定位根因时，可以考虑这些进阶调试方法：

| 工具 | 用途 | 是否需要重新编译内核 | 适用场景 |
|------|------|------------------------|----------|
| **KASAN** | 内存错误检测 | 是（CONFIG_KASAN） | 开发 |
| **KFENCE** | 采样式内存错误检测 | 是（CONFIG_KFENCE） | 生产 / 机群 |
| **KCSAN** | 数据竞争检测 | 是（CONFIG_KCSAN） | 测试 / 预发布 |
| **Kprobes** | 动态函数追踪 | 若尚未配置 probe 支持则需要 | 实验室 / 已批准的维护窗口 |
| **Kmemleak** | 内存泄漏检测 | 是（CONFIG_DEBUG_KMEMLEAK） | 开发 |
| **UBSAN** | 未定义行为检测 | 是（CONFIG_UBSAN） | 开发 |
| **SLUB Debug** | slab 损坏检测 | 是（CONFIG_SLUB_DEBUG） | 开发 |
| **Lockdep** | 锁问题检测 | 是（CONFIG_LOCKDEP） | 开发 |
| **KMSAN** | 未初始化值来源追踪 | 是（CONFIG_KMSAN） | 一次性实验环境（§8.1） |
| **DMA API debug** | DMA 映射生命周期校验 | 若尚未配置则需要 | 实验室（§8.2） |
| **fail-nth** | 确定性的错误路径测试 | 已配置的故障注入设施 | 人工操作的实验室（§8.3） |
| **Event triggers** | 冻结有界的症状前 trace | 已配置的 tracing/events | 已批准的采集（§8.4） |
| **Leak triage** | 定位泄漏内存被谁持有（slab、页、无引用对象） | 视情况：`page_owner` 与 kmemleak 需要配置 | 实验室 / 已批准的维护窗口（§8.5） |

---

## 1. KASAN - Kernel Address Sanitizer

### 检测内容

- **越界（OOB）**内存访问
- **释放后使用（UAF）**错误
- **重复释放（double-free）**错误
- 在受支持的模式下检测栈/全局变量越界访问；不同模式的覆盖范围不同

### 内核配置

```bash
# Enable KASAN in kernel config
CONFIG_KASAN=y
CONFIG_KASAN_GENERIC=y           # 通用模式（检测能力最强）
CONFIG_KASAN_OUTLINE=y           # Outline 插桩（体积更小）
# or
CONFIG_KASAN_INLINE=y            # Inline 插桩（速度更快）

# Include allocation/free stack traces
CONFIG_STACKTRACE=y
# For physical-page allocation/free stacks
CONFIG_PAGE_OWNER=y            # 使用 page_owner=on 启动
```

### 开销

| 模式 | 相对开销 | 适用环境 | 平台 |
|------|----------|----------|------|
| Generic | 高 | 精确的开发调试 | 多种架构 |
| Software tag-based | 中等 | 真实负载测试 | 仅 arm64 |
| Hardware tag-based | 低 | 现场检测 / 缓解 | 带 MTE 的 arm64 |

### 用法

```bash
# Verify KASAN is enabled
$ grep KASAN /boot/config-$(uname -r)

# 仅限人工操作的一次性实验环境：KASAN 的 KUnit 测试会故意
# 触发非法访问，可能导致 panic。Agent 不得加载/运行它们。
# 当前上游使用 CONFIG_KUNIT + CONFIG_KASAN_KUNIT_TEST 和
# kasan_test.ko；请使用对应源码树的测试说明，而不是 test_kasan。

# 测试内核的启动参数：重复报告，或在非法访问时 panic
kasan_multi_shot
kasan.fault=panic
```

`kasan_multi_shot` 是启动参数，不是运行时 sysctl。在当前内核上，`kasan.fault=report|panic|panic_on_write` 独立控制报告/panic 行为。Tag-based 模式还有各自模式专用的启动控制项。

### 示例报告

```
BUG: KASAN: slab-out-of-bounds in kmalloc_oob_right+0x6c/0x90
Write of size 1 at addr ffff88800a8a0100 by task insmod/1234
...
Allocated by task 1234:
 kasan_save_stack+0x1b/0x40
 __kasan_kmalloc+0x7c/0x90
```

## KFENCE - 低开销的采样式内存安全检测

KFENCE 将堆分配采样到带保护的页中，检测越界访问、释放后使用和非法释放。它为生产内核设计，开销接近于零，但由于是采样，不会观察到每一个对象。

```bash
CONFIG_KFENCE=y
# Optional: build support but leave disabled until boot time
CONFIG_KFENCE_SAMPLE_INTERVAL=0

# Milliseconds; non-zero enables sampling
kfence.sample_interval=100
# Choose report, oops, or panic behavior
kfence.fault=report
```

当 bug 仅在长时间运行的生产负载下出现时，使用 KFENCE。当存在确定性的复现方法，且精确覆盖比开销更重要时，使用 KASAN。保留 KFENCE 的分配/释放栈：触发故障的指令只是检测点，而生命周期栈往往能指向根因。

## KCSAN - 数据竞争检测

KCSAN 是基于 watchpoint 的动态采样式数据竞争检测器。正常的报告包含两个竞争访问的栈、访问大小/类型，有时还有观察到的值变化。

```bash
CONFIG_KCSAN=y
```

当另一个访问没有被插桩或来自 DMA 时，可能出现 `unknown origin` 报告。应将其视为强有力的竞争线索，但不要凭空臆造第二个写入者。请核实预期的内存序原语，并在相同负载下复现。

---

## 2. Kprobes - 动态内核探针

### 作用

无需修改源码，即可对几乎任何内核函数进行动态插桩。

### 内核配置

```bash
CONFIG_KPROBES=y
CONFIG_KPROBE_EVENTS=y          # 下面的 tracefs 事件接口需要此项
CONFIG_KALLSYMS=y
CONFIG_KALLSYMS_ALL=y
```

### 使用方法

#### 方法 1：动态 Kprobes（无需编写代码）

Kprobe 输出可能暴露函数参数和业务活动。下面这份由人工执行的流程需要具体主机/操作的授权，并且 tracefs 已经挂载。请确认目标可被 probe，且不会暴露机密信息。它使用自有事件和全新的 tracing 实例，以保留已有会话。请向 `kprobe_events` 追加写入：用 `>` 打开它可能清除无关的 probe。

```bash
# OPERATOR-ONLY（仅限运维人员）: 仅限人工执行的实验室 / 已批准的维护窗口；先替换目标。
(
set -eu
umask 077
tracefs=/sys/kernel/tracing
target_function='<target_function>'
[[ $target_function =~ ^[a-zA-Z_][a-zA-Z0-9_.]*$ ]] || exit 2
probe_kind=entry
probe_created=0
event="crash_probe_$BASHPID"
inst="$tracefs/instances/crash-probe-$$"
out_dir=$(mktemp -d /tmp/kernel-probe.XXXXXX)
test ! -e "$tracefs/events/kprobes/$event"
mkdir "$inst"
cleanup() {
    local rc=$? failed=0
    printf '0\n' > "$inst/tracing_on" || failed=1
    if (( probe_created )); then
        printf '0\n' > "$inst/events/kprobes/$event/enable" || failed=1
        printf -- '-:%s\n' "$event" >> "$tracefs/kprobe_events" || failed=1
    fi
    rmdir "$inst" || failed=1
    if (( failed )); then
        printf 'Cleanup incomplete: %s\n' "$inst (event $event)" >&2
        exit 1
    fi
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
printf '0\n' > "$inst/tracing_on"
printf '256\n' > "$inst/buffer_size_kb"  # 每个 CPU 的 KiB 数
case "$probe_kind" in
    entry) printf 'p:%s %s\n' "$event" "$target_function" >> "$tracefs/kprobe_events" ;;
    return) printf 'r:%s %s retval=$retval\n' "$event" "$target_function" >> "$tracefs/kprobe_events" ;;
    *) exit 2 ;;
esac
probe_created=1
printf '1\n' > "$inst/events/kprobes/$event/enable"
printf '1\n' > "$inst/tracing_on"
timeout 30 cat "$inst/trace_pipe" > "$out_dir/probe.trace" || [ "$?" -eq 124 ]
printf 'Saved: %s\n' "$out_dir"
)
```

#### 方法 2：内核模块（控制力更强）

```c
#include <linux/kprobes.h>

static struct kprobe kp = {
    .symbol_name = "do_sys_open",
    .pre_handler = my_pre_handler,
    .post_handler = my_post_handler,
};

// In init: register_kprobe(&kp);
// In exit: unregister_kprobe(&kp);
```

### Kretprobe（返回值追踪）

仅在返回值采集获得授权且不会泄露敏感数据时，由运维人员把上面完整流程中的 `probe_kind=entry` 改成 `probe_kind=return`，保留同一实例、时限及清理步骤。不要单独注册返回探针。

[Upstream kprobe event controls](https://docs.kernel.org/trace/kprobetrace.html)。

---

## 3. Kmemleak - 内存泄漏检测器

### 作用

扫描内存中的孤立分配（已分配但不再被引用的内存）。

### 内核配置

```bash
CONFIG_DEBUG_KMEMLEAK=y
# Retain the target tree's default CONFIG_DEBUG_KMEMLEAK_MEM_POOL_SIZE
# unless evidence justifies changing its emergency metadata pool size.
```

### 用法

`scan` 和 `dump` 会改变检测器的控制状态；`clear` 会丢弃当前的发现。请先保存输出，并在共享的事故主机上清除之前要求明确确认。

```bash
# OPERATOR-ONLY（仅限运维人员）: 会改变 live 主机；由获得授权的人工执行，绝不能由 Agent 执行
# 触发内存扫描
$ echo scan > /sys/kernel/debug/kmemleak

# 查看检测到的泄漏
$ cat /sys/kernel/debug/kmemleak

# 会破坏诊断状态：先导出结果并确认后再清除
$ echo clear > /sys/kernel/debug/kmemleak

# 转储指定地址的信息
$ echo "dump=0xffff88800a8a0100" > /sys/kernel/debug/kmemleak
```

### 示例报告

```
unreferenced object 0xffff88800a8a0100 (size 128):
  comm "insmod", pid 1234, jiffies 4294891234 (age 52.320s)
  backtrace:
    [<ffffffff81234567>] kmalloc+0x67/0x100
    [<ffffffffa0123456>] my_module_init+0x56/0x100 [my_module]
```

---

## 4. UBSAN - Undefined Behavior Sanitizer

### 检测内容

- 整数溢出/下溢
- 非法位移
- 未对齐的内存访问
- 除以零

### 内核配置

```bash
CONFIG_UBSAN=y
CONFIG_UBSAN_TRAP=y            # 遇到未定义行为时 trap
```

---

## 5. SLUB Debug

> **来源**：[Kernel panic 实验室 - 内核维测之 slub_debug 用法参考](https://mp.weixin.qq.com/s/Chciyg7QHsMeWF3dNwQyBg) | [Kernel panic 实验室 - Slub use after free 问题讨论](https://mp.weixin.qq.com/s/SmFNmwoz4lr6F7zBi0VQqA)

### 作用

检测 slab 分配器（kmalloc/kfree）中的损坏，包括 OOB、UAF 和泄漏。

### 内核配置

```bash
CONFIG_SLUB_DEBUG=y
CONFIG_DEBUG_FS=y
CONFIG_SLUB_DEBUG_ON=y   # 默认对所有 cache 开启 fzpu
```

### 启动参数

```bash
# Syntax: slub_debug=<flags>,<cache1>,<cache2>,...
slub_debug=<Debug-Option>,<slab name1>,<slab_name2>

# Examples
slub_debug=u,kmalloc-512,kmalloc-256  # 对 kmalloc-512 + kmalloc-256 使用 u 标志
slub_debug=P                          # 对所有 cache 做 Poison
slub_debug=FZPU                       # 对所有 cache 启用全部标志
```

### 五个标志：f/z/p/u/t

| 标志 | 效果 | 使用场景 |
|------|------|----------|
| **f** | 在分配/释放时检查 slab 值 | 检测 OOB 和 UAF |
| **z** | 用特定模式填充 redzone（左/右） | 检测 OOB 访问 |
| **p** | 填充 `POISON_FREE`/`POISON_INUSE` | 检测 UAF |
| **u** | 保存分配/释放调用栈 | 内存泄漏排查 |
| **t** | 每次分配/释放都打印栈 | 开销很高，仅用于调试 |

**常用组合**：
- `fz` — 最低限度的 OOB 检测
- `fzp` — OOB + UAF
- `fzpu` — 完整覆盖
- 单独 `u` — 用于泄漏排查（开销更低）

### 读取 slub_debug 的 trace

```bash
# After enabling slub_debug=u,<cache> in bootargs:
cat /sys/kernel/debug/slab/kmalloc-512/alloc_traces
cat /sys/kernel/debug/slab/kmalloc-512/free_traces
# alloc_traces 按分配栈对当前已分配的对象分组。
# free_traces 描述这些对象上一个生命周期的释放栈；
# 它们不是互相匹配的分配/释放事件日志。
```

在有界的快照之间对比当前的分配计数/存活时间，并在把增长称为泄漏之前，先考虑预期的负载驻留。
[Upstream debugfs file semantics](https://docs.kernel.org/admin-guide/mm/slab.html#debugfs-files)。

### 局限

> **Herbert 的关键见解**：slub_debug 的 OOB 检测只在**分配或释放**时触发——你能看到 slab 被破坏了，但**看不到是谁破坏的**。与 KASAN 不同，它无法精确定位具体的“肇事”指令。

关于 UAF：**misalignment UAF** 难题见 `references/zh/case-studies.md` 的 Case 12。

### 设置 CONFIG_SLUB_DEBUG_ON 时

该选项会自动对所有 slab cache 应用 `DEBUG_DEFAULT_FLAGS`。随后 `kmem_cache_flags()` 函数会在每个 cache 创建时，将这些标志传播到其 `flags` 字段。

---

## 6. Lockdep - Lock Dependency Validator

### 检测内容

- 潜在死锁
- 锁反转问题
- 不正确的锁使用

### 内核配置

```bash
CONFIG_LOCKDEP=y
CONFIG_LOCK_STAT=y             # 锁统计
CONFIG_DEBUG_LOCK_ALLOC=y      # 锁分配跟踪
```

### 用法

```bash
# View lock statistics
$ cat /proc/lock_stat

# View lock dependencies
$ cat /proc/lockdep

# OPERATOR-ONLY（仅限运维人员）: 会破坏诊断状态；先保存 /proc/lock_stat 并获得授权
$ echo 0 > /proc/lock_stat
```

---

## 7. Ftrace - 内核 Tracer

### 作用

提供全面的内核追踪能力。

### 内核配置

```bash
CONFIG_FTRACE=y
CONFIG_FUNCTION_TRACER=y
CONFIG_FUNCTION_GRAPH_TRACER=y
CONFIG_STACK_TRACER=y
```

### 用法

Function tracing 可能带来很大的开销，并产生敏感的大量输出。这份由人工执行的流程需要具体主机/操作的授权、已挂载的 tracefs，以及一个在 `available_filter_functions` 中核实过的函数。请在激活 tracer 之前设置 filter。全新的实例会保留已有的全局 tracer、filter 和 buffer 状态；如果实例不可用，请使用另行评审的运行手册，记录并恢复确切的先前状态，而不是假定其为 `nop` 和空 filter。

```bash
# OPERATOR-ONLY（仅限运维人员）: 仅限人工执行的实验室 / 已批准的维护窗口；先替换目标。
(
set -eu
umask 077
target_function='<target_function>'
[[ $target_function =~ ^[a-zA-Z_][a-zA-Z0-9_.]*$ ]] || exit 2
inst=/sys/kernel/tracing/instances/crash-function-$$
out_dir=$(mktemp -d /tmp/kernel-function.XXXXXX)
mkdir "$inst"
cleanup() {
    local rc=$? failed=0
    printf '0\n' > "$inst/tracing_on" || failed=1
    printf 'nop\n' > "$inst/current_tracer" || failed=1
    rmdir "$inst" || failed=1
    if (( failed )); then
        printf 'Cleanup incomplete: %s\n' "$inst" >&2
        exit 1
    fi
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
printf '0\n' > "$inst/tracing_on"
printf '256\n' > "$inst/buffer_size_kb"  # 每个 CPU 的 KiB 数
printf '%s\n' "$target_function" > "$inst/set_ftrace_filter"
printf 'function\n' > "$inst/current_tracer"
printf '1\n' > "$inst/tracing_on"
sleep 30
printf '0\n' > "$inst/tracing_on"
cat "$inst/trace" > "$out_dir/function.trace"
printf 'Saved: %s\n' "$out_dir"
)
```

[Upstream function filters and tracing instances](https://docs.kernel.org/trace/ftrace.html)。

---

## 8. 针对性 Playbook：补齐具体证据缺口

这些方案补充上面的基础工具所不能提供的证据。它们是调查计划，而不是本项目执行的实验。请检查目标内核的配置和接口；上游文档并不保证较旧的发行版内核会提供它们。

### 8.1 未初始化值：KMSAN 来源追踪

**适用场景：**指针、长度、返回值或部分填充的结构体中含有无法解释的字节，且没有 OOB/UAF 访问的证据。

**最小实验：**在获得具体主机/构建/负载授权的前提下，使用一次性的、受支持的 Clang 构建内核，设置 `CONFIG_KMSAN=y`，并在受支持之处保留参数/返回值检查。当前上游文档支持 x86_64 运行时；请对照目标源码树核对其工具链要求。保留原有的启动项，并在有界的复现结束后由运维人员恢复。KMSAN 的内存和 CPU 开销使其不适合生产环境。

**倒着读报告：**从未初始化值的**使用**处开始，沿着 `Uninit was stored` 传播记录追踪，然后找到分配或局部变量的**来源**以及报告的字节范围。审查提供这些字节的初始化代码和错误分支。最终的消费者不一定是遗漏初始化的那段代码。修复该遗漏后，对同一路径重新测试。

**局限：**来源的粒度为四字节，且历史有限。缺失的插桩和内联汇编会影响追踪；一次无报告的运行并不能证明每条路径都已初始化。不要用 sanitizer 抑制来代替调查。[Upstream KMSAN guide](https://docs.kernel.org/dev-tools/kmsan.html)。

### 8.2 设备损坏：DMA API 生命周期检查

**适用场景：**损坏发生在设备 I/O、unmap、完成或 reset 之后，且 CPU 访问插桩没有找出写入者。

**从只读开始：**保存第一条 DMA API 警告和已有的 IOMMU 故障记录，包括时间戳、请求方/设备标识、DMA 地址、访问类型和原因。在 `CONFIG_DMA_API_DEBUG=y` 的内核上，读取 `/sys/kernel/debug/dma-api/{disabled,error_count,driver_filter,num_errors}`。`disabled=Y` 表示检查已不再生效。默认只打印第一个错误；其后没有输出并不意味着错误已停止。

**最小实验：**仅在明确授权的实验室窗口内，保存这些控制项的原值，用 `driver_filter` 将诊断输出过滤到可疑的**驱动名**，并使用较小的有限 `num_errors` 额度。将一次有界的负载采集到受保护的 case 目录，然后在同一会话内恢复这些控制项。该过滤器限制的是诊断输出，而不是所有跟踪开销；不要启用无限制的错误打印，也不要转储所有设备的映射。

**闭合生命周期：**对比 map/unmap API、设备、句柄、大小、方向、错误检查、所有权同步，以及“先完成后释放”的顺序。对于 `dma_unmap_sg()`，检查**原始输入的 nents**，而不是 `dma_map_sg()` 返回的已映射段数。将已有的带转换的 IOMMU 故障与该时间线关联；请求方/地址的格式因架构而异。

**局限：**记账层面的违规可以支持驱动 API 缺陷的结论；它们本身并不能证明是哪个设备的写入损坏了对象。合法的已映射 DMA 仍可能损坏数据。没有报告或 IOMMU 故障并不能排除这种情况；更改 IOMMU 模式是单独的实验，而不是修复。
[DMA API debugging, Part III](https://docs.kernel.org/core-api/dma-api.html)、
[x86 IOMMU fault records](https://docs.kernel.org/arch/x86/iommu.html)。

### 8.3 错误路径：确定性的 per-task 故障注入

**适用场景：**清理只在分配错误之后失败，而普通的内存压力使该失败难以隔离。这测试的是 Case 14 背后的错误路径，而不是重新发现它的 poison 模式。

**仅限人工操作的实验室：**为一次性的测试夹具获得具体主机/操作的授权，规定固定的尝试次数/时间上限、控制台恢复手段和受保护的日志。核实目标暴露了 `/proc/self/task/<tid>/fail-nth` 以及所需的设施，例如 `CONFIG_FAILSLAB` 或 `CONFIG_FAIL_PAGE_ALLOC`。在修改任何特定能力的过滤器之前先保存其原值；绝不要在事故主机上应用全局随机故障注入。

按下面的有界序列改编上游的单 syscall 测试工具：

```text
先打开测试线程的 fail-nth 控制文件，再进行 arm
for N = 1 .. approved_attempt_cap，且在 approved_time_cap 之内：
    重置测试夹具；arm N；只执行一个目标 syscall
    在任何其他 syscall 之前立即复制它的返回值和 errno
    读取剩余计数；在清理或记录日志之前用 0 解除 arm
    保存 N、剩余计数、复制的结果/errno 以及检测器证据
    释放成功分配的资源；出现发现或计数未被消耗时停止
每次退出时：解除测试线程的 arm，并恢复被修改的过滤器
```

**关键语义：**N 统计的是该线程中符合条件的故障注入机会，不一定是某一类分配。`fail-nth` 优先于通用的 probability、interval、times 和 task-filter 设置；这些设置不能可靠地用作它的关闭开关。特定能力的排除规则仍然适用（例如 `ignore-gfp-wait` 可以排除可睡眠的分配）。延后到 worker 中执行的分配不在调用线程的序列之内。

**证明该路径：**armed 计数归零表示已注入故障；剩余为正表示本次尝试没有到达该点。仅仅返回 `ENOMEM` 并不是清理缺陷。保留所注入的失败，以及非法释放、引用计数失衡或其他不变量被破坏的证据，然后在关闭注入的情况下，以及在候选修复之后，重放同一个用例。根据其诊断栈确认失败的位置；仅仅消耗掉 N 并不能确定该位置。不要用 shell 子进程为不相关的复现线程 arm `/proc/self`。
[Fault injection and the upstream fail-nth harness](https://docs.kernel.org/fault-injection/fault-injection.html)。

### 8.4 罕见症状：条件触发的飞行记录器

**适用场景：**失败之前存在一个可观察的事件，但普通 tracing 会覆盖其前奏。一次性的 `traceoff` 触发器会在谓词匹配时冻结正常的 ring buffer。这不同于流式的 `trace_pipe`。

**人工执行的示例，仅限明确授权的主机/窗口：**核实此处 tracefs 已挂载、两个事件均存在、exit 事件的 `format` 包含 `pid`，并且 `global` 是可用的时钟。预算为每个 CPU 256 KiB，采集 30 秒。让复现程序保持等待，直到 tracing 已 arm；选择目标内核所见的任务 PID，而不是容器内的本地 PID。核对切换事件含有 `prev_pid` 和 `next_pid`，启用前为两类事件设置过滤条件。切换事件仍会标识另一端的任务，须保护输出，分享前对无关的任务名和 ID 脱敏。

```bash
# OPERATOR-ONLY（仅限运维人员）: 仅限人工执行的实验室 / 已批准的维护窗口；先替换目标。
(
set -eu
umask 077
target_pid='<target_pid>'
[[ $target_pid =~ ^[1-9][0-9]{0,6}$ ]] || exit 2
trigger_created=0
out_dir=$(mktemp -d /tmp/kernel-trace.XXXXXX)
inst=/sys/kernel/tracing/instances/crash-window-$$
mkdir "$inst"
cleanup() {
    local rc=$? failed=0
    printf '0\n' > "$inst/tracing_on" || failed=1
    if (( trigger_created )); then
        printf '%s\n' '!traceoff' > "$inst/events/sched/sched_process_exit/trigger" || failed=1
    fi
    printf '0\n' > "$inst/events/enable" || failed=1
    rmdir "$inst" || failed=1
    if (( failed )); then
        printf 'Cleanup incomplete: %s\n' "$inst" >&2
        exit 1
    fi
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
printf '0\n' > "$inst/tracing_on"
printf 'global\n' > "$inst/trace_clock"
printf '256\n' > "$inst/buffer_size_kb"
printf 'prev_pid == %s || next_pid == %s\n' "$target_pid" "$target_pid" > "$inst/events/sched/sched_switch/filter"
printf 'pid == %s\n' "$target_pid" > "$inst/events/sched/sched_process_exit/filter"
printf '1\n' > "$inst/events/sched/sched_switch/enable"
printf '1\n' > "$inst/events/sched/sched_process_exit/enable"
printf 'traceoff:1 if pid == %s\n' "$target_pid" > "$inst/events/sched/sched_process_exit/trigger"
trigger_created=1
cat "$inst/trace_clock" > "$out_dir/clock.txt"
cat "$inst/events/sched/sched_process_exit/format" > "$out_dir/exit-format.txt"
printf '1\n' > "$inst/tracing_on"
printf 'Armed for task %s; release the waiting reproducer now.\n' "$target_pid"
sleep 30
printf '0\n' > "$inst/tracing_on"
cat "$inst/events/sched/sched_process_exit/trigger" > "$out_dir/trigger.txt"
cat "$inst/trace" > "$out_dir/trace.txt"
printf 'Saved: %s\n' "$out_dir"
)
```

**读取采集结果：**检查一次性计数是否已被消耗，然后检查事件顺序以及 buffer 覆盖/丢失的指示。exit 只是示例的停止条件；正常退出同样会匹配。请将其替换为针对实际症状、经过核实的事件/字段谓词。同步的时钟有助于跨 CPU 排序，但会增加开销；更改时钟会清空 buffer，因此要在采集之前选定。ring 中保存的历史可能远少于 30 秒。这些调度事件只能确立调度历史。若要测试异步驱动的生命周期，还应按请求标识（包括 worker 上下文）选取已有的 submit/complete/cancel/free 事件；仅有 exit 并不意味着存在缺陷。

**局限：**未被消耗的触发器表示在本窗口内未观察到该条件，并不表示 bug 不存在。普通的 trace buffer 本身无法在 crash/重启后保留。如果在第一次命中之后还必须继续 tracing，请改用 `snapshot:1 if ...`，这需要 snapshot 支持及其额外的 buffer；清理时读取 `snapshot` 并移除 `!snapshot`。只选择一种动作，并在主机无法保持可读的情况下，另行安排持久化或远程采集。
[Event trigger semantics](https://docs.kernel.org/trace/events.html)、
[ftrace buffers, clocks, and snapshots](https://docs.kernel.org/trace/ftrace.html)。

### 8.5 内存泄漏：三层排查

> **来源**：[Kernel panic 实验室 - Kernel driver 内存泄露问题排查指南](https://mp.weixin.qq.com/s/RER260p6MN5NmymYdyKn0g)（Kernel Panic Lab，中文）

**适用场景：**空闲内存随时间下降，需要判断内存被谁持有：slab 对象、绕过 slab 的页分配，还是已跟踪但不再被引用的分配。这是三条相互独立的路径。第 1 层是只读的。启用 `page_owner` 或写入 kmemleak 控制接口会改变运行中的内核，必须遵守本文开头的 Live-System 安全门禁。在清除任何检测器状态之前，先保存当前输出。

```console
# === 第 1 层：/proc 三件套（从运行中的系统读取，或读取已捕获的输出） ===
# MemAvailable 下降且 SUnreclaim 上升，提示 slab 增长；需核实其驻留。
cat /proc/meminfo
cat /proc/slabinfo
cat /proc/buddyinfo

# === 第 2 层：slab 专用（slub_debug） ===
# 在 bootargs 中：slub_debug=u,kmalloc-512
# 然后读取：
cat /sys/kernel/debug/slab/kmalloc-512/alloc_traces
cat /sys/kernel/debug/slab/kmalloc-512/free_traces

# === 第 3 层：slab 增长无法解释的页分配（page_owner） ===
# 大块 kmalloc 分配可能绕过 slab；分界点取决于 PAGE_SIZE/构建配置。
# 启用 CONFIG_PAGE_OWNER + 使用 page_owner=on 启动
# 如果 page_owner 尚未启用，请使用已批准的维护运行手册；
# 不要把启用它作为自动化排查的一部分。
# 定期转储，然后对比：
./page_owner_sort --cull name,ator,stacktrace page_owner_begin.txt begin.txt
./page_owner_sort --cull name,ator,stacktrace page_owner_end.txt end.txt
# 在等价的负载阶段之间对比仍被持有的分配；增长是线索，不是泄漏的证明。

# === 替代方案：kmemleak ===
# CONFIG_DEBUG_KMEMLEAK + kmemleak=on bootarg
# OPERATOR-ONLY（仅限运维人员）: 会改变 live 主机；由获得授权的人工执行，绝不能由 Agent 执行
echo scan > /sys/kernel/debug/kmemleak
cat /sys/kernel/debug/kmemleak
```

**读取采集结果：**持续增长的 slab cache 指向第 2 层及其记录的分配栈；没有任何 slab cache 能解释的增长指向第 3 层。检测器的细节见 §3（Kmemleak）和 §5（SLUB Debug）。

**局限：**两个时间点之间的增长是线索，不是泄漏的证明。请对比等价的负载阶段，并在认定根因之前，确认该内存确实被持续持有且不可达。

## 决策树：该用哪个工具？

```
问题：内核 crash/panic
│
├─ 有 vmcore 文件？
│  └─ 是 → 使用 crash 工具（主 skill）
│
├─ 需要修改 live 内核？
│  └─ 先要求具体主机授权、有界窗口和清理方案
│
├─ 怀疑内存损坏？
│  ├─ 有确定性的测试复现 → 启用 KASAN
│  ├─ 仅在生产出现 / 罕见 crash → 启用 KFENCE 采样
│  ├─ 怀疑内存泄漏 → 启用 Kmemleak
│  └─ slab 损坏 → 启用 SLUB debug
│
├─ 怀疑数据竞争？
│  └─ 启用 KCSAN 并保留两个访问的栈
│
├─ 需要追踪函数调用？
│  ├─ 快速检查 → 动态 Kprobes
│  └─ 详细分析 → Ftrace
│
├─ 怀疑锁问题？
│  └─ 启用 Lockdep
│
└─ 未定义行为？
   └─ 启用 UBSAN
```

---

## 其他资源

- **KASAN**: https://www.kernel.org/doc/html/latest/dev-tools/kasan.html
- **KFENCE**: https://docs.kernel.org/dev-tools/kfence.html
- **KCSAN**: https://docs.kernel.org/dev-tools/kcsan.html
- **Kprobes**: https://www.kernel.org/doc/html/latest/trace/kprobes.html
- **Kmemleak**: https://www.kernel.org/doc/html/latest/dev-tools/kmemleak.html
- **Ftrace**: https://www.kernel.org/doc/html/latest/trace/ftrace.html
- **Lockdep**: https://www.kernel.org/doc/html/latest/locking/lockdep-design.html
- **Linux Kernel Debugging Book**: https://github.com/PacktPublishing/Linux-Kernel-Debugging
