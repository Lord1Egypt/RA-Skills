# ARM64 (AArch64) Architecture Notes

Architecture entry point for ARM64 dumps. It states the decisions and the
architecture-specific facts; derivations live in the two deep-dive files linked
in §8. Method that is not architecture-specific (evidence gates, hypothesis
ledger, report format) lives in `references/evidence-first-workflow.md` and is not
repeated here. The sibling file `references/arch/x86_64.md` uses the same section
numbers.

## 1. When to Load

Load this file once `crash> sys` reports `MACHINE: aarch64`, or the vmcore ELF
header says `AArch64` (`EM_AARCH64`). VMCOREINFO keys such as
`NUMBER(TCR_EL1_T1SZ)` and `KERNELPACMASK` also identify an ARM64 dump. 32-bit
ARM is out of scope.

## 2. Dump Loading and Address Parameters

Start with `crash vmlinux vmcore`. A standard kdump vmcore carries the layout in
VMCOREINFO, so no `-m` option is needed. Explicit parameters are a recovery path
for raw RAM or damaged/absent VMCOREINFO, and every value must come from this
boot, never from another boot or another SoC.

| Parameter | Preferred source (this boot) | Pitfall |
|---|---|---|
| `vabits_actual` | `NUMBER(TCR_EL1_T1SZ)`: `64 - T1SZ` | `VA_BITS` is the build maximum, not the runtime width |
| `phys_offset` | `NUMBER(PHYS_OFFSET)` or `memstart_addr` | Not necessarily the start of the first System RAM range |
| `kimage_voffset` | `NUMBER(kimage_voffset)` | Valid for the kernel image mapping only, not the linear map |
| `--kaslr` | `KERNELOFFSET`, cross-checked against unrelocated `vmlinux` symbols | A zero offset must be proven for this boot; verify the installed crash supports ARM64 `--kaslr` |

`-m kaslr=...` is not an ARM64 override. Raw contiguous RAM uses the
`file@physical-start` syntax. The full fallback template, derivations, and
worked examples are in `references/arch/arm64-crash-params.md`. After any manual
load, validate it with `sys`, `sym _text`, and `vtop` before trusting results.

## 3. Fault Signature Decoding

An ARM64 Oops prints its own decode. Read these in order:

1. `Unable to handle kernel ... at virtual address <addr>`: the address is
   `FAR_EL1`. A NULL dereference and a paging request are the same exception
   class with different addresses.
2. `Mem abort info:` / `Data abort info:` blocks: ESR, EC, IL, ISS, `WnR`
   (write-not-read), and the translation/permission level.
3. `Internal error: Oops: <hex>`: the hex value is the full `ESR_EL1`.

Decoding `ESR_EL1`: bits 31:26 are the exception class (EC), bit 25 is IL, and
bits 24:0 are the ISS. For a data abort (EC `0x25` from the current EL), the low
6 bits of ISS are the fault status code (`0x04`-`0x07` translation fault at
level 0-3, `0x08`-`0x0b` access-flag fault, `0x0c`-`0x0f` permission fault,
`0x11` synchronous tag-check fault) and bit 6 is `WnR`. Example: `0x96000045`
is EC `0x25`, a level-1 translation fault, on a write. An instruction abort is
EC `0x21`; a `BRK` (EC `0x3c`) is how `BUG()` surfaces in current kernels, with
an immediate such as `0x800`. Confirm the encodings against the analyzed
kernel's headers.

Special cases:

- **SError** (EC `0x2f`) is usually asynchronous and points to hardware, firmware, or
  RAS records rather than to the instruction at `pc`.
- **Pointer-authentication failure**: without FEAT_FPAC the failed `ret` or
  `br` jumps to a corrupted, non-canonical address; with FEAT_FPAC it raises its own
  exception.
- **MTE tag-check fault** is reported with the status code above and a tagged
  fault address.

## 4. Registers and Calling Convention

| Role | Registers |
|---|---|
| Arguments / return value | `x0`-`x7` / `x0` (and `x1`) |
| Caller-saved temporaries | `x9`-`x15` (do not survive a call) |
| Callee-saved | `x19`-`x28` |
| Frame pointer / link register | `x29` (FP) / `x30` (LR) |
| Platform / special | `x8` (indirect result address), `x16`/`x17` (IP0/IP1 call scratch), `x18` (shadow call stack pointer when SCS is enabled), `sp`, `pc` |

The registers printed in an Oops are the exception-time values. They are not the
values at entry to any frame in the call trace.

## 5. Stacks and Unwinding

- **Stacks**: the task stack, a per-CPU IRQ stack, a per-CPU overflow stack
  (vmapped stacks), and SDEI normal/critical stacks. `bt` follows the switch
  between them through the saved frame record.
- **Unwinding**: the walk follows the frame-record chain. Each frame record is
  an `(x29, x30)` pair; the chain ends with a zero FP. Frames recovered this way
  are only as trustworthy as the frame records, so cross-check against the Oops
  `Call trace:` and `bt -f` raw data.
- **Shadow call stack** (CONFIG_SHADOW_CALL_STACK): return addresses are also
  kept on a separate stack addressed by `x18`.
- **Overflow**: use `bt -v`; a kernel-stack overflow lands on the overflow
  stack with its own panic message.

## 6. Recovering Arguments and Lock Pointers

The method is the same as on any architecture: take the call site, find where the
argument register was loaded, then find where a callee-saved register was spilled.
On ARM64 the specifics are:

1. The lock pointer for `mutex_lock()` / `down_write()` is the first argument,
   `x0`. Disassemble the caller before the `bl`.
2. `adrp` + `add` builds a global address directly. `mov x0, x19` means the
   value lives in a callee-saved register. `adrp` + `ldr` loads a pointer stored
   in a global, so do not treat the global's own address as the object.
3. For a callee-saved register, find the prologue `stp`/`str` that saved it and
   derive `SP` from the frame pointer (`add x29, sp, #N`). For
   `stp Rt, Rt2, [sp, #M]`, `Rt` is at `sp+M` and `Rt2` at `sp+M+8`.
4. The decimal offset in the disassembly (`#32`) is `0x20`. Never reuse example
   offsets; derive them from the matching `vmlinux`.
5. Mask the low flag bits of `mutex.owner` before reading it as a
   `task_struct *`.

Complete arithmetic, both lock paths, the owner decode, and the failure checks
are in `references/arch/arm64-lock-analysis.md`.

## 7. Pointer and Memory Pitfalls

- **PAC**: with kernel pointer authentication, return addresses saved on the
  stack can carry signature bits. `bt` strips them using `KERNELPACMASK`; a raw
  `rd` of a stack slot does not. Do not apply userspace masks to kernel pointers.
- **Tagged pointers**: with software or hardware tag-based KASAN, bits 63:56 of
  a pointer can hold a tag. Strip it only after confirming the build uses tagging.
- **Single-bit pointer hypotheses**: a pointer one bit away from a plausible
  object does not by itself prove a DDR fault. Follow the candidate-validation
  method in `references/evidence-first-workflow.md` (§5.1.1) and Case 16 in
  `references/case-studies.md`.
- **Hardware syndromes**: SError, APEI, and EDAC records need hardware evidence
  before a hardware root cause is claimed.

## 8. Deep Dives and Cases

| Need | Read |
|---|---|
| Recover `vabits_actual`, `phys_offset`, `kimage_voffset`, KASLR; raw RAM; VMCOREINFO fields | `references/arch/arm64-crash-params.md` |
| Mutex / rwsem pointer and owner recovery from assembly and stack | `references/arch/arm64-lock-analysis.md` |
| Worked rwsem derivation | Case 11 in `references/case-studies.md` |
| Single-bit pointer corruption | Case 16 in `references/case-studies.md` |
