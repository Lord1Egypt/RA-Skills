# References Index

This file collects all external technical sources cited while building this skill, for further reading and provenance.

> **Maintenance note**: This file is shared by all documents under `references/`. Cite with the relative path `references/<file>.md`.

---

## 1. Official Documentation

### 1.1 kernel.org official kdump documentation

- **[Documentation for Kdump - The kexec-based Crash Dumping Solution](https://docs.kernel.org/admin-guide/kdump/kdump.html)**
  - File: `references/kdump-setup-guide.md` (cited in condensed form)
  - Raw cache: `.firecrawl/kdump-official.md`
  - Content: end-to-end kdump manual, including dump-capture kernel configuration for i386/x86_64, ppc64, arm, and arm64; the three crashkernel syntaxes; kexec loading; sysrq triggering; GDB macros

- **[crashkernel memory reservation on arm64](https://docs.kernel.org/arch/arm64/kdump.html)**
  - Author: Baoquan He (Red Hat)
  - Raw cache: `.firecrawl/kdump-arm64-official.md`
  - Content: ARM64-specific kdump memory reservation spec; explains the low/high memory split (on ARM64 the low memory limit is 1G on RPi4 and mostly 4G elsewhere)

- **[VMCOREINFO - The Linux Kernel Documentation](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html)**
  - Raw cache: `.firecrawl/x86-kaslr.md`
  - Content: VMCOREINFO field specification; `KERNELOFFSET` appears on x86_64, ARM64, and other architectures, and is not x86_64-specific. ARM64 `VA_BITS` is the build-time maximum width; the runtime width must be checked together with TCR_EL1.T1SZ, and the key actually exported may be `NUMBER(TCR_EL1_T1SZ)`.

- **[Crash Utility Whitepaper](https://crash-utility.github.io/crash_whitepaper.html)**
  - Raw cache: fetched with WebFetch during this session
  - Content: crash utility design whitepaper, covering all core commands

### 1.2 Oracle Linux kdump documentation

- **[Kdump Memory Reservation - Oracle Linux 9](https://docs.oracle.com/en/operating-systems/oracle-linux/9/boot/kdump-memory_reservation.html)**
  - Raw cache: `.firecrawl/x86-search-3.md`
  - Content: clear explanation of the three crashkernel syntaxes (`size`/`size@offset`/`size,high+size,low`), and `kdumpctl estimate` usage

### 1.3 Evidence-first diagnosis and modern debugging tools

These sources support `references/evidence-first-workflow.md` and the updated
`references/debug-tools-guide.md`. They were searched and fetched with Firecrawl
this round, mostly from current kernel.org documentation:

- **[Bug hunting](https://docs.kernel.org/admin-guide/bug-hunting.html)**
  - Oops save paths, `decode_stacktrace.sh`, GDB-based location, and kdump evidence collection
- **[Tainted kernels](https://docs.kernel.org/admin-guide/tainted-kernels.html)**
  - Persistent semantics of taint, `kernel-chktaint`, and the diagnostic meaning of each flag bit
- **[Ramoops oops/panic logger](https://docs.kernel.org/admin-guide/ramoops.html)**
  - Saving panic/oops in persistent RAM when kdump fails or the machine resets immediately
- **[Magic SysRq](https://docs.kernel.org/admin-guide/sysrq.html)**
  - Official semantics of `l/w/d/m` live collection and `c` for deliberately triggering a crashdump
- **[Softlockup and hardlockup detectors](https://docs.kernel.org/admin-guide/lockup-watchdogs.html)**
  - Different detection mechanisms, thresholds, and panic controls for soft/hard lockup
- **[KASAN](https://docs.kernel.org/dev-tools/kasan.html)**
  - Generic, ARM64 SW_TAGS/HW_TAGS modes, current boot parameters, and the KUnit test interface; old test module names cannot be applied directly to modern kernels.
- **[KFENCE](https://docs.kernel.org/dev-tools/kfence.html)**
  - Low-overhead sampling-based OOB/UAF/invalid-free detection suitable for production
- **[KCSAN](https://docs.kernel.org/dev-tools/kcsan.html)**
  - Data-race detection based on watchpoint sampling, and the unknown-origin limitation
- **[Kmemleak](https://docs.kernel.org/dev-tools/kmemleak.html)**
  - Scanning algorithm, clear/scan usage, and false positive/negative limits; config options such as `CONFIG_DEBUG_KMEMLEAK_MEM_POOL_SIZE` must be checked against the matching version, not copied from the old `EARLY_LOG_SIZE`.
- **[Lockdep design](https://docs.kernel.org/locking/lockdep-design.html)**
  - Lock classes, dependency chains, observation scope, and troubleshooting
- **[GDB kernel debugging helpers](https://docs.kernel.org/dev-tools/gdb-kernel-debugging.html)**
  - Official usage of `vmlinux-gdb.py` and the kernel GDB helpers
- **[Verifying bugs and bisecting regressions](https://docs.kernel.org/admin-guide/verify-bugs-and-bisect-regressions.html)**
  - Good/bad endpoint verification, same-config reproduction, and the upstream regression bisection workflow
- **[drgn User Guide](https://drgn.readthedocs.io/en/latest/user_guide.html)**
  - Repeatable Python structure traversal and stack trace analysis of a live kernel/vmcore
- **[RHEL 10: Analyzing a core dump](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/managing_monitoring_and_updating_the_kernel/analyzing-a-core-dump)**
  - Distribution debuginfo, partial dumps, and engineering practice around `vmcore-dmesg.txt`

### 1.4 Distribution kdump management

- **[Debian `kdump-config(8)`](https://manpages.debian.org/testing/kdump-tools/kdump-config.8.en.html)**
  - `kdump-tools`, `/etc/default/kdump-tools`, and the exact semantics of `test/show/status`
- **[RHEL 10: Installing kdump](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/managing_monitoring_and_updating_the_kernel/installing-kdump)**
  - `kexec-tools`/`kdump-utils`/`makedumpfile` packages, `/etc/kdump.conf`, and service management
- **[RHEL 10: Supported kdump configurations and targets](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/managing_monitoring_and_updating_the_kernel/supported-kdump-configurations-and-targets)**
  - Currently supported targets and settings such as `failure_action`; the old `default` directive or action cannot serve as a cross-version template.
- **[SLES 15 SP7: Kexec and Kdump](https://documentation.suse.com/sles/15-SP7/html/SLES-all/cha-tuning-kexec.html)**
  - `yast2-kdump`, `/etc/sysconfig/kdump`, `kdump.service`, `KDUMP_SAVEDIR`, and debuginfo

---

### 1.5 New targeted-evidence techniques (2026-10-30, Exa search and primary-source verification)

These additions support `references/debug-tools-guide.md` §8 and `references/evidence-first-workflow.md`
§5.2.1; existing KASAN/KFENCE/KCSAN, SLUB, basic ftrace, and bisection do not count as new methods.

- **[KMSAN](https://docs.kernel.org/dev-tools/kmsan.html)**: use/store/origin chains of uninitialized values, byte ranges, platform and instrumentation limits.
- **[DMA API, Part III: Debugging drivers' use of the DMA-API](https://docs.kernel.org/core-api/dma-api.html)**: `dma-api` controls and counters, map/unmap constraints, including the original `nents` rule for scatter-gather.
- **[x86 IOMMU Support](https://docs.kernel.org/arch/x86/iommu.html)**: check IOMMU faults by device, address, and reason; do not generalize the architecture's format to other platforms.
- **[Fault injection infrastructure](https://docs.kernel.org/fault-injection/fault-injection.html)**: single-thread, single-syscall `fail-nth` usage, priority, capability-specific exclusions, and the upstream C harness.
- **[Event tracing](https://docs.kernel.org/trace/events.html)** documents per-event filters and counted triggers. Check the target kernel’s [scheduler event fields](https://github.com/torvalds/linux/blob/master/include/trace/events/sched.h) and tracefs `format` before selecting filters.
- **[ftrace](https://docs.kernel.org/trace/ftrace.html)**: private instances, synchronized clocks, per-CPU ring buffers, and snapshot semantics; set filters before enabling, and note that `trace_pipe` consumes records.
- **[Kprobe-based Event Tracing](https://docs.kernel.org/trace/kprobetrace.html)**: `CONFIG_KPROBE_EVENTS`, append-style creation and targeted event removal; using `>` on `kprobe_events` truncates existing definitions, so it must not be used for indiscriminate cleanup of shared state.
- **[RCU stall warnings](https://docs.kernel.org/RCU/stallwarn.html)**: comparing CPUs/tasks, softirq progress, and stable stacks within the same GP, and GP kthread starvation.

These are operating procedures verified against sources; no live-system instrumentation, fault injection, or kernel reproduction was performed this round.

### 1.6 ARM64 exception pointers and symbol interpretation (verified 2026-11-10)

These primary sources support `references/case-studies.md` Case 16 and the constraints for validating exception-pointer candidates:

- **[crash sym help](https://crash-utility.github.io/help_pages/sym.html)**: an address lookup may return symbol plus offset; the result alone does not prove object identity, type, or bounds, and must be validated against an exactly matching build's symbols, structure layouts, and memory contents.
- **[Pointer authentication in AArch64 Linux](https://docs.kernel.org/arch/arm64/pointer-authentication.html)**: the high bits occupied by the PAC vary with virtual address width and tagging configuration, and instruction and data pointer masks may differ; the TTBR0 mask of the debug regset described there must not be used for TTBR1 kernel addresses.
- **[Tagged virtual addresses in AArch64 Linux](https://docs.kernel.org/arch/arm64/tagged-pointers.html)**: the top byte ignored by TBI is bits 63:56; a bit 52 difference must not be interpreted as an ordinary top-byte tag, and bits must not be cleared on that basis to repair a pointer.
- Reuse the **VMCOREINFO** official source from §1.1: check kernel PAC and address width against dump metadata such as `KERNELPACMASK` and `TCR_EL1.T1SZ`, keep the raw pointer, and record the normalized candidate separately from the original value.

### 1.7 Tool semantics and build-related constraints (verified 2026-11-10)

- **[crash manual](https://github.com/crash-utility/crash/blob/master/crash.8)**: raw RAM uses `MEMORY-IMAGE@ADDRESS`, `-S` selects `/boot/System.map`, and `--no_kallsyms` controls module kallsyms rather than skipping the dump integrity check.
- **[crash startup option parsing](https://github.com/crash-utility/crash/blob/master/main.c)**, **[ARM64 argument parsing](https://github.com/crash-utility/crash/blob/master/arm64.c)**, **[symbol relocation](https://github.com/crash-utility/crash/blob/master/symbols.c)**: current source supports ARM64 `--kaslr`; the ARM64 `-m` arguments do not include `kaslr`. The source is more precise than the manual, whose architecture list is not synchronized; actual use still requires checking tool version and vendor differences.
- **[crash sys help](https://crash-utility.github.io/help_pages/sys.html)**: `sys -i` is the DMI strings and `sys -t` is taint information; neither is VMCOREINFO or the panic time, and there is no general `sys -n` NMI query.
- **[crash bt help](https://crash-utility.github.io/help_pages/bt.html)**, **[crash search help](https://crash-utility.github.io/help_pages/search.html)**: the former shows stack frame data, the latter searches for a given value; this skill therefore requires further validation against the ABI, actual disassembly, and object lifetime, and does not treat stack values as necessarily complete arguments, nor an address hit as proof of a lock owner.
- [crash struct help](https://crash-utility.github.io/help_pages/struct.html) and [bt help](https://crash-utility.github.io/help_pages/bt.html) document member offsets, field reads at a structure base and per-CPU active task traces. The [RAID5 discussion](https://lore.kernel.org/all/20240223202220.11776-1-dan@danm.net/T/) shows the `[UN]` state column in `ps -m`.
- **[crash ps help](https://crash-utility.github.io/help_pages/ps.html)**, **[crash kmem help](https://crash-utility.github.io/help_pages/kmem.html)**: meaning of the RSS column in the task table and the OBJSIZE/ALLOCATED/TOTAL columns in the cache table; check format and version before parsing, and do not interpret `ps -G` as a memory sort.
- **[APT search implementation](https://github.com/Debian/apt/blob/main/apt-private/private-search.cc)**: `apt-cache search` extended regex uses `|` for alternation; the basic-grep `\|` form must not be copied.
- **[makedumpfile manual](https://github.com/makedumpfile/makedumpfile/blob/master/makedumpfile.8.in)**, **[format-check source](https://github.com/makedumpfile/makedumpfile/blob/master/makedumpfile.c)**: `-f` forces overwrite and is not an information check; ELF output does not support its per-page compression, and `-E` cannot convert an existing kdump-compressed input to ELF.
- **[ARM64 memory.h](https://github.com/torvalds/linux/blob/master/arch/arm64/include/asm/memory.h)**, **[memory initialization](https://github.com/torvalds/linux/blob/master/arch/arm64/mm/init.c)**, **[VMCOREINFO export](https://github.com/torvalds/linux/blob/master/arch/arm64/kernel/vmcore_info.c)**: distinguish build-time maximum VA width from runtime width, and image from linear mapping; `PHYS_OFFSET` can be adjusted for alignment and layout and must not be taken directly from the first RAM segment address, and `kimage_voffset` must not be inferred from VA width alone.
- **[kernel sysctl: kptr_restrict](https://docs.kernel.org/admin-guide/sysctl/kernel.html#kptr-restrict)**: kernel addresses may print as zero because of access restrictions; this does not prove KASLR is disabled.
- **[Linux preempt.h](https://github.com/torvalds/linux/blob/master/include/linux/preempt.h)**: `preempt_count` context masks and helper definitions must be checked per version/config; `0x100` must not be unconditionally read as hard IRQ context, and a tasklet is not a sleepable thread.
- **[Linux v6.12 poison.h](https://github.com/torvalds/linux/blob/v6.12/include/linux/poison.h)**: `POISON_FREE`, `POISON_INUSE`, and `LIST_POISON1/2` with an architecture delta are distinct patterns; a match with a pattern value in the source is only a lead and cannot by itself prove UAF.
- **[SLAB debugfs files](https://docs.kernel.org/admin-guide/mm/slab.html#debugfs-files)**: lifecycle semantics of `alloc_traces` and `free_traces`; **[page_owner_sort.c](https://github.com/torvalds/linux/blob/master/tools/mm/page_owner_sort.c)**: input and output arguments; **[slab.h](https://github.com/torvalds/linux/blob/master/include/linux/slab.h)**: the `kmalloc` slab threshold depends on `PAGE_SIZE` and cannot be fixed at 8 KiB for all systems.
- **[GNU Coreutils: shred](https://www.gnu.org/software/coreutils/manual/html_node/shred-invocation.html)**: SSD wear leveling, snapshots, and filesystem/storage-layer copies can retain data; per-file overwriting does not guarantee the vmcore has been securely erased from all copies.
- **[Claude Code: Skills](https://code.claude.com/docs/en/skills)**: personal skills live at `~/.claude/skills/<name>/SKILL.md` and can carry supporting files with the directory; the official docs provide no `claude skill install` command, so installing this skill should preserve the full runtime directory.

---

## 2. Articles

### 2.1 IBM developerWorks (China site, migrated)

The original URLs (`developerworks/cn/linux/l-cn-kdumpN/`) return 403/404. Mirrors and paraphrase sources:

- **[深入探索 Kdump - 阿里云开发者社区 (Aliyun Developer Community)](https://developer.aliyun.com/article/683880)** (mirror of the original IBM l-cn-kdump1)
  - Content: kexec system call, crashkernel configuration, kexec-tools toolchain, capture kernel boot flow

- **[kdump实现原理 - CSDN (kdump implementation principles)](https://blog.csdn.net/faxiang1230/article/details/103782317)** (mirror of the original IBM l-cn-kdump1/2)
  - Content: kexec_file_load vs kexec_load comparison, purgatory mechanism

- **[Linux内核调试：kdump、vmcore、crash、kernel-debuginfo - 博客园 (cnblogs)](https://www.cnblogs.com/sky-heaven/p/10415953.html)** (mirror of the original IBM dump analysis)
  - Content: full crash tool workflow, crash command and gdb integration

- **[使用 Crash 工具分析 Linux dump 文件 - CSDN (Analyzing Linux dump files with crash)](https://blog.csdn.net/zjy900507/article/details/80653249)**
  - Content: hands-on crash internal commands, structure analysis

- **[kdump机制和crash常见使用 - 博客园 (kdump mechanism and common crash usage)](https://www.cnblogs.com/muahao/p/9884175.html)**
  - Content: end-to-end kdump configuration plus hands-on crash commands, structure member access

### 2.2 WeChat Official Accounts: Kernel panic 实验室 (Kernel Panic Lab) (Herbert)

> **Special note**: The following 8 articles come from the "Kernel panic 实验室" and "Linux 内核之旅" official accounts of Herbert, a front-line kernel engineer. All content is a summary of hands-on experience and is highly valuable as reference.

- **[内核调试工具（一）-Kdump (Kernel debugging tools part 1: Kdump)](https://mp.weixin.qq.com/s/Nd2Ral3IyqfV0Aa-ZkEanQ)**
  - Author: zhangskd (Linux 内核之旅)
  - Raw cache: `.firecrawl/wechat-1.md`
  - Content: kexec dual-kernel principle, crashkernel configuration, kdump.conf, sysrq triggering, capture kernel loading

- **[Slub use after free 问题讨论 (Slub use-after-free discussion)](https://mp.weixin.qq.com/s/SmFNmwoz4lr6F7zBi0VQqA)**
  - Author: Herbert (Kernel panic 实验室)
  - Raw cache: `.firecrawl/wechat-2.md`
  - Content: two SLUB UAF scenarios (simple UAF / misaligned UAF), slub_debug hardening approach

- **[Crash 分析中关键地址参数的含义 (Meaning of key address parameters in crash analysis)](https://mp.weixin.qq.com/s/UPI8j-GacIPFStX_dbNP9Q)**
  - Author: Herbert
  - Raw cache: `.firecrawl/wechat-3.md`
  - Content: **ARM64-specific** full derivation of vabits_actual/phys_offset/kaslr_offset/kimage_voffset

- **[Kernel driver 内存泄露问题排查指南 (Kernel driver memory leak troubleshooting guide)](https://mp.weixin.qq.com/s/RER260p6MN5NmymYdyKn0g)**
  - Author: Herbert
  - Raw cache: `.firecrawl/wechat-4.md`
  - Content: the meminfo/slabinfo/buddyinfo trio, slub_debug, page_owner, and the full kmemleak workflow

- **[内核维测之 slub_debug 用法参考 (Kernel diagnostics: slub_debug usage reference)](https://mp.weixin.qq.com/s/Chciyg7QHsMeWF3dNwQyBg)**
  - Author: Herbert
  - Raw cache: `.firecrawl/wechat-5.md`
  - Content: full explanation of slub_debug f/z/p/u/t, behavior of CONFIG_SLUB_DEBUG_ON

- **[Kernel Panic 案例分享之 icache 中的指令跳变 (Kernel panic case: instruction change in icache)](https://mp.weixin.qq.com/s/giO2VvD3zM7VkzH3QIc94Q)**
  - Author: Herbert
  - Raw cache: `.firecrawl/wechat-6.md`
  - Content: cachedump investigation of DDR vs icache machine-code mismatch, measured ARM64 case

- **[Kernel panic 实战之读写锁推导 (Kernel panic in practice: deriving a read-write lock)](https://mp.weixin.qq.com/s/szDQ9wOJDwcWo2AStiikPw)**
  - Author: Herbert
  - Raw cache: `.firecrawl/wechat-7.md`
  - Content: deriving the x19→rwsem address from the backtrace, relation between FP/x29 and SP, ARM64 calling convention

- **[Kernel panic之如何通过汇编定位mutex lock指针 (Kernel panic: locating the mutex lock pointer via assembly)](https://mp.weixin.qq.com/s/HueZ8rFiOeZ1cwZK1XPHww)**
  - Author: Herbert
  - Raw cache: `.firecrawl/weixin-HueZ8rFiOeZ1cwZK1XPHww.md`
  - Content: recover the mutex address via `adrp/add` or the x19 saved on the stack, then clear the low 3 bits of `owner.counter` to locate the lock-holding task

### 2.3 crash-utility mailing list

- **[Re: [Crash-utility] x86_64: Function parameters from stack frames](https://lists.crash-utility.osci.io/archives/list/devel@lists.crash-utility.osci.io/message/WVR6XCWCIU26EAYIRPGAGE635AIJSEKT/)**
  - Authors: Alexandr Terekhov, Dave Anderson (crash utility maintainer)
  - Date: 2013-07-31
  - Raw cache: `.firecrawl/x86-frame-mailing.md`
  - Content: actual behavior of x86_64 stack frames in crash, RDI/RSI/RDX argument display

### 2.4 Other technical Q&A

- **[About interrupt context, atomic context and process context](https://stackoverflow.com/questions/22317043/about-interrupt-context-atomic-context-and-process-context-in-linux-kernel)**
  - Raw cache: `.firecrawl/x86-irq.md`
  - Content: principles of in_interrupt() and preempt_count

- **[What is the purpose of the RBP register in x86_64 assembler?](https://stackoverflow.com/questions/41912684/what-is-the-purpose-of-the-rbp-register-in-x86_64-assembler)**
  - Raw cache: `.firecrawl/x86-search-2.md`
  - Content: x86_64 frame pointer principles

---

## 3. Real Cases

### 3.1 x86_64 cases

- **[Red Hat Solutions 7017534 - Kernel panic with NULL pointer dereference](https://access.redhat.com/solutions/7017534)**
  - Raw cache: `.firecrawl/x86-null-ptr.md`
  - Content: full analysis of a NULL pointer dereference at RIP bdevname+0x1a

- **[NVIDIA Developer Forum - BUG: unable to handle kernel paging request](https://forums.developer.nvidia.com/t/bug-unable-to-handle-kernel-paging-request-at-0000000000002b20/174591)**
  - Raw cache: `.firecrawl/x86-oops.md`
  - Content: kernel paging request failure on a GPU server

### 3.2 crash-utility GitHub

- **[crash-utility/crash GitHub](https://github.com/crash-utility/crash)**
  - Raw cache: `.firecrawl/x86-search-1.md`
  - Content: official crash utility repository, help page index

### 3.3 New evidence-chain cases and diagnostic constraints (verified 2026-10-08)

- **[Cloudflare: The tale of a single register value](https://blog.cloudflare.com/the-tale-of-a-single-register-value/)**
  - Original author Jakub Sitnicki, 2021-11-03; Case 13: Oops register difference, sk_buff layout, GRO path, and post-fix verification.
  - Information added by experiments in the article should be recorded separately from the original Oops; build-specific offsets must not be applied to other kernels.
- **[Red Hat Solution 6407811: slab failures under memory pressure](https://access.redhat.com/solutions/6407811)**
  - Case 14: evidence chain of InfiniBand allocation failure, slab poison, allocation/free records, and the kobject cleanup path.
- **[Red Hat Solution 2973771: filesystem writeback/reclaim deadlock](https://access.redhat.com/solutions/2973771)**
  - Case 15: recover the page from the stack, locate the inode through the mapping, and prove the circular wait using I/O submission order.
- **[Guillaume Tucker: Split Kernel #1 – kthread use-after-free](https://gtucker.io/posts/2026-06-23-splitk-no1/)**
  - The original reporter's bisection, maintainer discussion, and fix-testing record; used to distinguish a layout change that exposes the problem from the origin of the defect.
- **[Alice Goldfuss: Debugging a Hardware Panic](https://blog.alicegoldfuss.com/debugging-hardware-panic/)**
  - The original author's investigation of vmcore, NMI, and ESM/PCIe events; used as a reminder that the interrupted function is not automatically the root cause.
  - The original records a hardware replacement request but gives no long-term verification after replacement; its early intel_idle attribution is not adopted.
- **[Linux kernel: Using RCU's CPU Stall Detector](https://docs.kernel.org/RCU/stallwarn.html)**
  - Officially states that slow consoles and high-overhead tracing can contribute to stalls; used for collection-overhead constraints.

The above are source verification and paraphrases of analysis methods; they do not mean fault reproduction was performed in this project. Operations on production
hosts in the originals do not inherit authorization; the offline wrapper, exact authorization, and manual crash-test boundaries are preserved.

### 3.4 ARM64 single-bit pointer candidate case (verified 2026-11-10)

- **[从一段 Kernel 日志，判断 DDR Bit Flip 特征 (Judging DDR bit-flip signatures from a kernel log)](https://mp.weixin.qq.com/s/HkV9H8FkyRkYW2s0_W6q0w)**
  - Author: 一杯linux; official account: Linux调酒师; published 2026-11-10.
  - Case 16: paraphrases the original author's evidence chain, which derives the exception pointer from ARM64 ESR, the faulting instruction, registers, and KASLR information, and proposes a `generic_file_vm_ops` candidate based on a single-bit difference.
  - Symbol lookup results in the original must be interpreted per the semantics in §1.6; distinguish the ops table address, the callback slot address, and the function pointer value inside the slot, and validate offsets against an exactly matching build. A candidate hit and a single-bit pattern do not prove the original pointer or a DRAM fault.
  - This project did not obtain the original dump or an exactly matching `vmlinux`; this is a method paraphrase and arithmetic check of an attributed published case, not an independent reproduction, memory-object validation, or hardware root-cause confirmation.

---

### 3.5 Kernel mail on dump analysis, concurrency and reverts (verified 2026-12-18)

- [Case 17](case-studies.md#case-17-nfsv4-slot-lifetime-across-unmount) · [Two NFSv4 dumps](https://lore.kernel.org/all/20211101200623.2635785-1-smayhew@redhat.com/T/) · [`576acc259146`](https://github.com/torvalds/linux/commit/576acc259146af848cec0940f573f7125a116b9f)
  Check both ends of the client reference. A poison pattern cannot identify the freeing path.
- [Case 18](case-studies.md#case-18-raid5-flush-waiting-on-plugged-io) · [Initial RAID5 analysis](https://lore.kernel.org/all/739634c3-3e21-44dd-abb1-356cf54e54fd@oracle.com/) · [Wait cycle](https://lore.kernel.org/all/d3cdebfe-17c0-4f61-9ad9-71d9de2339b2@oracle.com/) · [Trial patch retest](https://lore.kernel.org/all/20240310051321.9812-1-dan@danm.net/) · [`151f66bb618d`](https://github.com/torvalds/linux/commit/151f66bb618d1fd0eeb84acb61b4a9fa5d8bb0fa)
  Separate the reported release, captured build, trial patch and upstream implementation.
- [Case 19](case-studies.md#case-19-arm64-register-and-memory-disagreement) · [ARM64 instructions and field layout](https://lore.kernel.org/linux-trace-kernel/20251001022025.44626-1-chenyuan_fl@163.com/) · [Maintainer reply](https://lore.kernel.org/linux-trace-kernel/20251002075924.6c97aaf0ecb9500418c87680@kernel.org/) · [`9cf9aa7b0acf`](https://github.com/torvalds/linux/commit/9cf9aa7b0acfde7545c1a1d912576e9bab28dc6f)
  Compare the earlier load with later memory, then check publication and reader ordering.
- [Case 20](case-studies.md#case-20-srp-teardown-and-a-reverted-fix) · [SRP cleanup investigation](https://lore.kernel.org/all/ea467e1c-dc50-a0cd-2714-22551ec327b1@fujitsu.com/) · Original [`f323896fe6fa`](https://github.com/torvalds/linux/commit/f323896fe6fa8fa55ed37cb8b804fa97ead641c3) · Revert [`2b36209ca818`](https://github.com/torvalds/linux/commit/2b36209ca8182c5e0221dd416106d434de433d34)
  Check offsets per build, the revert rationale and the target branch's final teardown order.

These cases summarize public mail and upstream history. The project did not
reproduce the failures. Interpreter queries in the mail are for authorized
offline human review. Agents must use the restricted wrapper.

---

## 4. Key Architecture Comparison

The table below lists the key differences between ARM64 and x86_64 in kdump/crash analysis; all fields cross-reference sections of this document.

| Dimension | x86_64 | ARM64 | Primary source |
|------|--------|-------|---------|
| Recommended crashkernel syntax | `crashkernel=256M` / `crashkernel=512M-2G:64M,2G-:128M` | `crashkernel=Y[@X]` (X must be 2MiB aligned) | [§1.1 kernel.org kdump] |
| dump-capture kernel image | bzImage / vmlinuz (relocatable) | vmlinux / Image | [§1.1] |
| Boot parameters | `1 irqpoll nr_cpus=1 reset_devices` | `1 nr_cpus=1 reset_devices` | [§1.1] |
| KASLR field | `KERNELOFFSET` (VMCOREINFO) | `KERNELOFFSET` may also be present; manual recovery uses a version-checked `--kaslr`, not `-m kaslr` | [§1.1 VMCOREINFO / §1.7] |
| Physical address translation | check image and direct map separately | image uses `kimage_voffset`; linear map additionally checks `PHYS_OFFSET` etc. | [§1.1 / §1.7] |
| Calling convention | RDI/RSI/RDX/RCX/R8/R9 | X0-X7 | [§1.1 / §2.3] |
| Frame pointer | RBP (often optimized away by -fomit-frame-pointer) | FP (x29) saved explicitly | [§2.4 StackOverflow] |
| low memory limit | 4G (IA32 compatibility) | RPi4=1G, mostly 4G elsewhere | [§1.1] |
| Some architecture-specific VMCOREINFO fields | `phys_base`, `KERNEL_IMAGE_SIZE`; `X86_PAE` belongs to x86_32 | `VA_BITS`, `kimage_voffset`, `PHYS_OFFSET`, `KERNELPACMASK`, `TCR_EL1_T1SZ` | [§1.1 VMCOREINFO] |
| Masks for different purposes | `sme_mask` (AMD memory encryption) | `KERNELPACMASK` (pointer authentication, not memory encryption) | [§1.1] |

---

## 5. Historical Citation Statistics

The following is a historical snapshot and is not updated as new sources are added;
the links in each section are authoritative for the full source list, to avoid misreading historical counts as the current total.

| Category | Count | Status |
|------|------|------|
| Official documentation (kernel.org / Debian / SUSE / Oracle / Red Hat) | 20 | ✅ Fetched |
| Upstream tool documentation (crash / drgn) | 2 | ✅ Fetched |
| Classic IBM/technical blog mirrors | 5 | ✅ Key content paraphrased |
| WeChat official account hands-on articles | 8 | ✅ All fetched (8 articles from Kernel panic 实验室 + Linux 内核之旅) |
| crash-utility mailing list | 1 | ✅ Fetched |
| Technical Q&A (StackOverflow) | 2 | ✅ Fetched |
| Real cases (Red Hat / NVIDIA) | 2 | ✅ Fetched |
| **Total** | **40** | |

---

## 6. Acknowledgments

Special thanks to the following contributors:

- **Herbert** (Kernel panic 实验室 official account) — provided 7 high-value ARM64 kernel debugging articles
- **zhangskd** (Linux 内核之旅 official account) — provided the kdump article series
- **Dave Anderson**, **Alexandr Terekhov**, and other crash-utility maintainers — maintain the high-quality crash tool and mailing list
- **Baoquan He** (Red Hat) — wrote the official ARM64 kdump documentation

## Offline wrapper security references (v1.4.4)

- [crash rd help](https://crash-utility.github.io/help_pages/rd.html): `rd -r` writes an output file; the wrapper permits only a hexadecimal address and bounded count.
- [crash dis help](https://crash-utility.github.io/help_pages/dis.html): the wrapper permits symbol-only disassembly, without expressions or arbitrary options.
- [crash startup source](https://github.com/crash-utility/crash/blob/master/main.c): documents `--no_crashrc` and startup file handling. The wrapper disables crash rc files and rejects local/home GDB init files.

## Agent platform subagent references (v1.6.0)

These shaped `references/parallel-analysis.md`. Field names and limits change; verify against the current page before copying a template.

- [Claude Code skills and subagents](https://code.claude.com/docs/en/skills): `context: fork`, `agent`, subagent `skills` preloading, description and line-count guidance.
- [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents.md): `.codex/agents/*.toml` fields; subagents inherit the parent's sandbox and approvals.
- [Antigravity skills](https://antigravity.google/docs/skills/): skill locations and the shared 20,000-token customization budget.
- [OpenClaw sub-agents](https://github.com/openclaw/openclaw/blob/main/docs/tools/subagents.md): `sessions_spawn`, `context: "fork"`, spawn-depth and tool restrictions.
- [ClawHub skill format](https://github.com/openclaw/clawhub/blob/main/docs/skill-format.md): `metadata.openclaw` keys and bundle limits.

## x86_64 architecture references (verified 2026-12-06)

These shaped `references/arch/x86_64.md`; the ESR entry also backs the decode in `references/arch/arm64.md`. Kernel-version-dependent claims are hedged in those files.

- [VMCOREINFO](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html): `KERNELOFFSET` (x86_64-specific; zero when KASLR is disabled), `KERNEL_IMAGE_SIZE`, `sme_mask`.
- [x86_64 memory map](https://docs.kernel.org/arch/x86/x86_64/mm.html): direct-map, vmalloc, and vmemmap layout by paging mode.
- [x86 kernel stacks](https://docs.kernel.org/arch/x86/kernel-stacks.html): IST stacks for #DF, NMI, #DB, and #MC.
- [`cpu_entry_area.h`](https://github.com/torvalds/linux/blob/master/arch/x86/include/asm/cpu_entry_area.h): per-CPU exception stacks, including the #VC stack under `CONFIG_AMD_MEM_ENCRYPT`.
- [`page_64_types.h`](https://github.com/torvalds/linux/blob/master/arch/x86/include/asm/page_64_types.h): `THREAD_SIZE` (16 KiB, doubled with KASAN) and exception-stack sizes.
- [ORC unwinder](https://docs.kernel.org/arch/x86/orc-unwinder.html): why `rbp` is not a frame pointer on ORC builds.
- [Bug hunting](https://docs.kernel.org/admin-guide/bug-hunting.html): reading Oops output.
- [`trap_pf.h`](https://github.com/torvalds/linux/blob/master/arch/x86/include/asm/trap_pf.h): page-fault error-code bits (`X86_PF_*`).
- [`poison.h`](https://github.com/torvalds/linux/blob/master/include/linux/poison.h) and the `ILLEGAL_POINTER_VALUE` entries in the [x86](https://github.com/torvalds/linux/blob/master/arch/x86/Kconfig) and [arm64](https://github.com/torvalds/linux/blob/master/arch/arm64/Kconfig) Kconfig files: list-poison values are `0x100`/`0x122` plus `POISON_POINTER_DELTA`, which defaults to `0xdead000000000000` on x86_64 and arm64.
- [Extracting kernel stack function arguments from x86-64 crash dumps (Oracle)](https://blogs.oracle.com/linux/extracting-kernel-stack-function-arguments-from-linux-x86-64-kernel-crash-dumps): the caller/callee disassembly method behind §6.
- [crash-utility list: x86_64 function parameters from stack frames](https://lists.crash-utility.osci.io/archives/list/devel@lists.crash-utility.osci.io/message/WVR6XCWCIU26EAYIRPGAGE635AIJSEKT/): why `bt -f` data does not recreate arguments.
- [Red Hat solution 7017534](https://access.redhat.com/solutions/7017534): example of an x86_64 NULL-dereference Oops header.
- [`esr.h`](https://github.com/torvalds/linux/blob/master/arch/arm64/include/asm/esr.h): ARM64 `ESR_EL1` exception-class and fault-status constants.

## Core crash utility resources

- [Crash Utility Whitepaper](https://crash-utility.github.io/crash_whitepaper.html)
- [Crash Utility Documentation](https://crash-utility.github.io/)
- [Crash Help Pages](https://crash-utility.github.io/help_pages/)
