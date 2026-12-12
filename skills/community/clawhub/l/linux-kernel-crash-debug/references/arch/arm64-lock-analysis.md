# ARM64 Lock Pointer and mutex owner Recovery

This document explains how to recover the lock address from ARM64 disassembly and stack frames when a task is blocked in `mutex_lock()`, `__mutex_lock()`, or an rwsem slow path, and then locate the task holding the lock.

> The addresses and offsets below are for illustration only. Always use the `vmlinux` that matches the current vmcore, the actual disassembly, and the actual stack frames.

## Contents

1. [Unified Approach](#1-unified-approach)
2. [Path 1: Compute the Lock Pointer Directly from a Global Address](#2-path-1-compute-the-lock-pointer-directly-from-a-global-address)
3. [Path 2: Recover the Lock Pointer from the Stack](#3-path-2-recover-the-lock-pointer-from-the-stack)
4. [Decode the mutex owner](#4-decode-the-mutex-owner)
5. [Verification and Common Pitfalls](#5-verification-and-common-pitfalls)

## 1. Unified Approach

The AArch64 calling convention passes the first eight integer or pointer arguments in `x0-x7`. For both `mutex_lock(struct mutex *lock)` and `down_write(struct rw_semaphore *sem)`, the lock pointer is the first argument, so trace `x0` at the call site first:

```console
crash> bt <pid>
crash> dis -xl <caller>
crash> dis -xl mutex_lock
```

Choose a path based on the call site:

- `adrp/add` builds `x0` directly: compute the global lock address.
- Register passing such as `mov x0, x19`: find where the callee saves that register on the stack.
- `adrp/ldr`: the `ldr` may load "a pointer stored in a global variable"; do not mistake the address of the global variable slot for the lock object address.

## 2. Path 1: Compute the Lock Pointer Directly from a Global Address

The call site may build the address of a global `struct mutex` directly:

```asm
adrp x0, 0xffffffc00ac1e000
add  x0, x0, #0x7f0
bl   mutex_lock
```

`adrp` yields the 4 KiB-aligned page base, and `add` supplies the offset within the page:

```text
lock = 0xffffffc00ac1e000 + 0x7f0
     = 0xffffffc00ac1e7f0
```

Inspect the candidate object directly:

```console
crash> struct mutex 0xffffffc00ac1e7f0 -x
```

Use the runtime disassembly of the current kernel; do not plug in constants from another kernel version, unrelocated static addresses, or article examples into a vmcore.

## 3. Path 2: Recover the Lock Pointer from the Stack

If the caller keeps the lock address in a callee-saved register:

```asm
func_x:
    mov x0, x19
    bl  mutex_lock
```

then the lock address equals `x19` at call time. The AArch64 ABI defines `x19-x28` as callee-saved; look for the instruction that saves `x19` in the prologue of the subsequent function:

```asm
mutex_lock:
    sub sp, sp, #0x30
    stp x29, x30, [sp, #16]
    add x29, sp, #0x10
    stp x20, x19, [sp, #32]
```

Assume the FP/x29 of this frame in `bt` is `0xffffffc00804bb70`:

```text
FP = SP + 0x10
SP = 0xffffffc00804bb70 - 0x10
   = 0xffffffc00804bb60
```

`stp` stores two consecutive 64-bit registers: the first register `x20` is at `sp+32`, and the second register `x19` is at `sp+32+8`:

```text
x19 slot = SP + 0x20 + 0x8
         = 0xffffffc00804bb88
```

Read that slot to recover the lock pointer:

```console
crash> rd 0xffffffc00804bb88
```

Do not hard-code `0x10`, `0x20`, or `x19`. The compiler may choose a different frame size, register, or save order; always recompute from the actual `add x29, sp, #N` and `stp/str` instructions. If the current function does not save the target register, check the adjacent call frames.

## 4. Decode the mutex owner

Once you have the lock address, read the `struct mutex`:

```console
crash> struct mutex <lock_addr> -x
```

Common kernel versions encode the owner task pointer and state bits in `mutex.owner` (usually shown as `owner.counter`). The low 3 bits are usually the WAITERS, HANDOFF, and PICKUP flags, so:

```text
owner_task = owner.counter & ~0x7
flags      = owner.counter &  0x7
```

For example:

```text
owner.counter = 0xffffff8083afb601
owner_task    = 0xffffff8083afb600
flags         = 0x1
```

Continue by inspecting the owner and its call stack:

```console
crash> struct task_struct 0xffffff8083afb600
crash> bt <owner_pid>
```

If `owner_task == 0`, do not invent an owner; continue the analysis using the wait list, lock state, task stacks, and the specific kernel implementation. The `struct mutex` layout or flag definitions may differ across kernel versions; confirm with `struct mutex`, `whatis mutex`, and the corresponding kernel source.

## 5. Verification and Common Pitfalls

- Confirm the candidate address is a valid, aligned kernel virtual address and that `struct mutex` or `struct rw_semaphore` interprets it sensibly.
- Verify that the call site really places the candidate value in `x0`; do not rely on a stack value merely "looking like a pointer".
- For `stp Rt, Rt2, [...]`, `Rt` is at the lower address and `Rt2` is at the lower address plus 8 bytes.
- Distinguish decimal from hexadecimal offsets: `#32` in disassembly equals `0x20`.
- Clear the flag bits of `mutex.owner` first, then interpret the result as a `task_struct *`.
- After finding the owner you must run `bt <owner_pid>`; only the owner's wait chain can distinguish a normal long critical section, a resource dependency, and an ABBA deadlock.

## Sources

- [Kernel panic之如何通过汇编定位mutex lock指针](https://mp.weixin.qq.com/s/HueZ8rFiOeZ1cwZK1XPHww), Herbert, Kernel Panic Lab.
- [Kernel panic 实战之读写锁推导](https://mp.weixin.qq.com/s/szDQ9wOJDwcWo2AStiikPw), Herbert, Kernel Panic Lab.
