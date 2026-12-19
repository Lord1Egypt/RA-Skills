# Agent 调试启发式

> 中文阅读版，以英文版 `references/agentic-heuristics.md` 为准。

本文件列出自主 AI Agent 使用本系统处理高级 Linux 内核崩溃时必须遵循的确定性工作流。它使用受限的离线分析操作，而不是任意的解释器输入。

## 1. 安全指令与 `scripts/agent-crash.sh` 封套（wrapper）
交互式命令（例如普通的 `crash` 会话 REPL）会使 Agent 的子 shell 冻结并超时。海量输出（例如列出 100,000 个活动进程）会撑爆 Agent 的上下文窗口。

**强制要求：** 始终使用随附的 `scripts/agent-crash.sh` 封套脚本，不要直接调用 `crash`。
```bash
# 通用语法
bash "$SKILL_DIR/scripts/agent-crash.sh" -k /path/to/vmlinux -c /path/to/vmcore <macro_or_command>

# 示例：有界的离线内存读取
bash "$SKILL_DIR/scripts/agent-crash.sh" -k vmlinux -c vmcore read-memory ffff880123456789 128
```

解读输出之前，先遵循 `evidence-first-workflow.md`：记录转储完整性、内核/模块构建来源、taint 状态以及最早的异常。封套会限制输出量；它不会让不匹配的符号或被过滤掉的地址变得可信。

crash/超时进程的非零状态会连同有界的诊断信息一并传播。仅凭零退出状态不能证明命令层面成功：要检查错误和警告，并把不可读或缺失的证据保持为未知。

## 2. 本地上游核对

如果 `triage` 报告 `kernel BUG at fs/pipe.c:120!`，请在可信的本地内核仓库中使用 `git grep` 或 `git log` 定位该断言及其变更。在把匹配的记录视为候选修复之前，先比对代码路径和构建。如果缺少匹配的源码或历史，要说明需要核对哪个文件、发布版本或 commit，并基于手头证据继续分析。遵循[离线证据规则](evidence-first-workflow.md#8-阶段-e--已知修复与回归验证)。

## 3. 高层宏工作流（与案例 1:1 对应）

封套为 `case-studies.md` 中定义的标准调试方法提供了定制的接口。

* **Triage / 基础 Panic**：`scripts/agent-crash.sh -k vmlinux -c vmcore triage`
  提供 `sys`、高信号事件索引、日志尾部、panic/所有 CPU 的回溯，以及已加载模块清单。
* **死锁分析**：`scripts/agent-crash.sh -k vmlinux -c vmcore flow-deadlock`
  从 `ps -m` 的状态列识别 `[UN]`，另用 `foreach UN bt` 查询回溯。时间列反映距上次运行的时间，不能据此推算持锁时长。格式异常或输出被截断时，按 PID 单独核对。
* **OOM 分析**：`scripts/agent-crash.sh -k vmlinux -c vmcore flow-oom`
  按 RSS 对线程组 leader 排序，并按 `OBJSIZE * ALLOCATED` 对 slab cache 排序。
  RSS 包含共享页，而已分配对象字节数不包含空闲 slab 容量和分配器开销；这些排名不是完整的内存统计，也不能证明存在泄漏。

## 4. “Linus”方法：逆向工程
如果回溯中的行号因编译器优化（`-O2`）而不准确：
- **命令**：`scripts/agent-crash.sh -k vmlinux -c vmcore dis-regs <faulty_function> <panicked_pid>`
- **技术**：把出错的 PC/指令与被分析的构建相匹配。`bt -f` 显示栈帧数据；它不保证给出任意寄存器或任务在故障上下文中的值。有条件时，使用 Oops 中保存的异常寄存器或经过验证的异常栈帧；其他值只有在反汇编和保存的状态支持时才可恢复。无法获得的值保持为未知。在确定受影响对象之前，先重建有效地址；解引用点可能只是更早损坏的受害者。

## 5. 内存 Poison 字典验证
检查被破坏的指针或结构体时：
- **命令**：`scripts/agent-crash.sh -k vmlinux -c vmcore check-poison <suspicious_address>`
- **解读**：封套仅把包含重复 `0x6b`（`POISON_FREE`）或 `0x5a`（`POISON_INUSE`）的完整数据字标记为候选。在声称 UAF 或未初始化访问之前，要确认目标分配器的 poisoning 配置、对象边界、分配状态以及 alloc/free 历史。匹配的常量可能只是普通载荷；不匹配也不能排除损坏。
- **链表指针**：检查被分析内核的 `LIST_POISON1`、`LIST_POISON2` 和 `POISON_POINTER_DELTA` 定义。数值偏移随内核版本而异，并可能被 `CONFIG_ILLEGAL_POINTER_VALUE` 重定位；`0x100` 或 `0x200` 之类的小值并非通用特征。封套不会根据这些值推断链表删除或对象生命周期。
  参见 [Linux poison definitions](https://github.com/torvalds/linux/blob/v6.12/include/linux/poison.h)
  和 [crash bt help](https://crash-utility.github.io/help_pages/bt.html)。

## 6. 回退策略
如果高层宏仍留下证据缺口，只能使用封套的受限原语：
- `bash "$SKILL_DIR/scripts/agent-crash.sh" -k vmlinux -c vmcore read-memory <hex-address> <count>`（1..256 个字）。
- `bash "$SKILL_DIR/scripts/agent-crash.sh" -k vmlinux -c vmcore backtrace <numeric-pid>`。
- `bash "$SKILL_DIR/scripts/agent-crash.sh" -k vmlinux -c vmcore cpu-backtrace <cpu>` 只接受单个十进制 CPU 编号（0..99999，无前导零）。核对返回的 CPU 和任务，缺少寄存器时保留未知。
- `bash "$SKILL_DIR/scripts/agent-crash.sh" -k vmlinux -c vmcore inspect-field <type> <member> [hex-address]` 仅接受两个简单 C 标识符。先查布局，再用已核实的结构体基址查值。省略地址时不要传入空字符串。此操作不自动追踪指针。
- `bash "$SKILL_DIR/scripts/agent-crash.sh" -k vmlinux -c vmcore disassemble <kernel-symbol>`。

不受限的 `run` 操作已被移除。不得通过直接的 crash/GDB 输入、shell 逃逸、命令文件或扩展来绕过这一边界。对于不支持的操作（例如结构体链表遍历），记录缺失的证据，并把确切的离线查询交给获授权的人员。两个文件都必须是可读的普通文件；使用不带本地/home `.gdbinit` 的非特权账户。保护好转储和输出。超时/截断是资源限制，不是操作系统沙箱。

## 7. 必需的结论格式

Agent 的结论必须区分：

1. **故障/检测点**；
2. 疑似的**损坏或停滞源头**；
3. 站得住脚的**根因**；
4. 缺失的证据以及转储/过滤的局限；
5. 一个竞争假设及其反证测试；
6. 置信度（`high`、`medium` 或 `low`）。

如果只知道第 1 项，就报告定位结果，而不是根因。绝不要把未解析的指针值或不可用的页变成确定的因果断言。
