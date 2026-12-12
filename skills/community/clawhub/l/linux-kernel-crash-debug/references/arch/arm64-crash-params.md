# ARM64 Crash Command Key Address Parameters Explained

> **This document covers the address parameters `crash` needs on ARM64 for raw RAM, missing/corrupt VMCOREINFO, or old tools that cannot parse the layout automatically**. For a standard kdump vmcore, try `crash vmlinux vmcore` first, because modern dumps carry this layout information through VMCOREINFO.
>
> **Core sources**: [Kernel panic 实验室 - Crash 分析中关键地址参数的含义 (Kernel Panic Lab, Chinese)](https://mp.weixin.qq.com/s/UPI8j-GacIPFStX_dbNP9Q) | [VMCOREINFO official documentation](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html)

---

## 1. Fallback Command Template

```bash
crash \
  -m vabits_actual=<runtime-va-bits> \
  -m phys_offset=<phys-base> \
  -m kimage_voffset=<va-pa-offset> \
  --kaslr=<verified-0x-hex-offset> \
  vmlinux \
  vmcore
```

> ⚠️ **When are these parameters needed?** crash must restore the code segment, the data segment, and the physical/virtual address mapping. A standard kdump normally gets them from VMCOREINFO; supply them manually only for a raw dump or when VMCOREINFO is corrupt or missing. Do not copy values from another boot.
>
> Use a `crash` build that supports the target ARM64 kernel; `crash_arm64` may be a vendor or local name, not a generic command name. Current upstream accepts ARM64 `--kaslr=...`, but `-m kaslr=...` is not in the ARM64 parameter parser and is ignored; for older or vendor tools, check their help and matching source, and report a tool capability gap if unsupported. For a raw contiguous RAM block, use upstream's `file@physical-start-address` syntax, for example `ddr.bin@0x80000000`; do not treat an ELF vmcore file offset as a physical start address. Launching and `crash>` queries here are offline references for an authorized human; the agent must still use the restricted wrapper and must not bypass unsupported queries or input forms.

---

## 2. Four Key Parameters

### 2.1 `vabits_actual` — Virtual Address Width

**Meaning**: The kernel virtual address width actually used by the boot the dump belongs to. `CONFIG_ARM64_VA_BITS` / VMCOREINFO `VA_BITS` is the maximum width the build supports and cannot always be used directly as `vabits_actual`; for example, a build supporting a larger address space may fall back to a smaller width on the hardware.

**Typical values**:
- 39 (2^39 bytes addressable range) — one common configuration
- 48 (256T virtual address space) — high-end servers

**Source**: Prefer the dump's own VMCOREINFO and the matching kernel implementation. Upstream crash uses `NUMBER(TCR_EL1_T1SZ)` (older lowercase key also accepted) to compute `vabits_actual = 64 - T1SZ`. Configuration, page size, and CPU capabilities serve as cross-checks and do not replace the actual boot data.

**Example**:
```bash
crash -m vabits_actual=39 ...
```

---

### 2.2 `phys_offset` — Physical Memory Base Address

**Meaning**: The physical base used by this boot's linear map (kernel `PHYS_OFFSET` / `memstart_addr`); it cannot unconditionally be equated with the start of the first System RAM range. Upstream may align, adjust the layout of, and randomize `memstart_addr`.

**Example values**: A platform may use `0x80000000` or `0x0`; neither is an ARM64 default.

**How to determine**:
- Prefer the dump's own `NUMBER(PHYS_OFFSET)` or the matching kernel's `memstart_addr`.
- SoC mappings and the System RAM ranges saved from the same boot are only cross-checks and are insufficient to derive this value alone.

**Example** (this boot's `PHYS_OFFSET` confirmed as 0x80000000):
```bash
crash -m phys_offset=0x80000000 ...
```

---

### 2.3 `kimage_voffset` — Fixed Offset Between VA and PA

**Meaning**: The difference between the virtual address and the physical address of the kernel `_text` segment.

**Source**: Prefer VMCOREINFO `NUMBER(kimage_voffset)`; the matching version's boot assembly can also explain its origin, and the following only illustrates the arithmetic relationship:

```assembly
adrp    x0, KERNEL_START     // x0 = physical address of _text
ldr_l   x4, kimage_vaddr     // x4 = virtual address of _text
sub     x4, x4, x0           // x4 = kimage_vaddr - __pa(_text)
str_l   x4, kimage_voffset, x5
```

**Simplified formula**:
```
kimage_voffset = VA_image(_text) - PA(_text)
```

Here `VA_image(_text)` is the runtime symbol address in the kernel image mapping; `__va()` takes a physical address and returns a linear-map address, so it cannot be written as `__va(_text)`. For converting a physical symbol in kernel source, use the matching version's `__pa_symbol(_text)`.

**Scope**: This offset applies to the kernel image mapping and cannot replace the full translation for the linear map, vmalloc, or user addresses. It depends on both the virtual layout and the physical image location, and cannot be derived from the VA width alone.

**Numeric clarification**: The 64-bit two's-complement value of `0xffffffc000000000` is `-2^38`, and `0xffff800000000000` is `-2^47`; these constants do not represent `kimage_voffset` for all 39/48-bit kernels.

**Example**:
```bash
crash -m kimage_voffset=0xffffffc000000000 ...
```

---

### 2.4 `--kaslr` / `kaslr_offset` — KASLR Random Offset

**Meaning**: The difference between the virtual address where the kernel was actually loaded and the expected virtual load address.

**Verification relation** (compare the same exactly matching symbol):
```
kaslr_offset = runtime_address(symbol) - link_time_address(symbol)
```

Current upstream ARM64 `kaslr_offset()` uses `(u64)&_text - KIMAGE_VADDR`, where `KIMAGE_VADDR = MODULES_END`. Older kernels may differ in symbols, image header, and layout, so use the relationship for the corresponding version; below, `kimage_vaddr` is used as an example label for the runtime address of `_text`, without assuming that every kernel exports a variable of that name.

**How to determine**: Prefer the dump's own `KERNELOFFSET`, and cross-validate it against the unrelocated symbol addresses of the exactly matching `vmlinux`, the runtime symbols of that boot, and the boot log. The exact relationship between `KIMAGE_VADDR` and `_text` must be checked against the matching version's source; do not borrow a base address from another kernel.

A zero address shown in `/proc/kallsyms` may be due to address-access restrictions; it neither means the symbol is really at zero nor proves KASLR is disabled. A missing `/sys/module/kaslr/parameters/offset`, or no matching line in the log, likewise does not prove the offset is zero; that sysfs path is not an interface on every kernel.

**Example** (KASLR offset 0x80000):
```bash
crash --kaslr=0x80000 ...
```

**Note**: When KASLR is disabled, this value is 0.

---

## 3. Full Derivation Example

> **Core reference**: The standard example given in [Kernel panic 实验室 - Crash 分析中关键地址参数的含义 (Kernel Panic Lab, Chinese)](https://mp.weixin.qq.com/s/UPI8j-GacIPFStX_dbNP9Q).

**Scenario**: Assume an ARM64 platform whose inputs below have been independently verified; this only checks the arithmetic and does not claim to reproduce the original dump:
- Build and runtime VA width are both 39
- `phys_offset` = `0x80000000` (this boot's `PHYS_OFFSET`)
- Expected virtual load address = `0xffffffc080000000` (= `MODULES_END`)
- KASLR offset = `0x80000`

**Derivation**:

```
kimage_vaddr = 0xffffffc080000000 + 0x80000
             = 0xffffffc080080000   ← virtual address of the _text segment
```

This example separately assumes that the physical address of the `_text` segment = `0x80080000` has been confirmed from this boot's evidence; a real analysis must provide that evidence, and cannot compute this physical address merely from the DDR start address and the virtual KASLR offset.

```
kimage_voffset = kimage_vaddr - __pa(_text)
              = 0xffffffc080080000 - 0x80080000
              = 0xffffffc000000000
```

**Full crash command**:
```bash
crash \
  -m vabits_actual=39 \
  -m phys_offset=0x80000000 \
  -m kimage_voffset=0xffffffc000000000 \
  --kaslr=0x80000 \
  vmlinux \
  vmcore
```

---

## 4. ARM64 vs x86_64 Parameter Comparison

> **Core reference**: The differences between the two architectures described in the [VMCOREINFO official documentation](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html)

| Aspect | x86_64 | ARM64 |
|------|--------|-------|
| Are `-m` parameters needed | Usually not | Usually not for standard kdump; fall back to explicit parameters for raw/corrupt metadata |
| KASLR field | `KERNELOFFSET` (in VMCOREINFO) | `KERNELOFFSET` may also be present; when necessary, use `--kaslr=0x...` after checking tool support |
| Virtual address width | Automatic | Prefer reading VMCOREINFO; when necessary `-m vabits_actual=N` |
| Physical address translation | Check kernel image and direct map separately | Kernel image uses `kimage_voffset`; linear map uses `PHYS_OFFSET` etc. separately |
| Physical base | Check against this dump's `phys_base` etc. | Check against this dump's `PHYS_OFFSET` etc.; no universal constant |
| Masks for different purposes | `sme_mask` (AMD memory encryption) | `KERNELPACMASK` (pointer authentication, not memory encryption) |

**Why does ARM64 have more fallback parameters?**

x86_64 also needs matching page-table levels, physical base, and similar information; do not assume a single `KERNELOFFSET` field can always restore all mappings.

The ARM64 virtual address layout **varies by platform and build** (VA_BITS is variable, phys_offset differs per SoC), so when VMCOREINFO is unavailable these values must be recovered separately.

---

## 5. Practice: Prefer Evidence From the Dump's Own Boot

Preserve VMCOREINFO, the exactly matching `vmlinux` and configuration, the boot log, and the physical segment map. The configuration gives the supported range, while VMCOREINFO and that boot's runtime data give the actual values; `/proc` content from the analysis host or from another boot after the crash cannot replace them.

An authorized human in a trusted offline session may query `p kimage_voffset` and `p memstart_addr` and check them against the matching source; if the values required for initialization have not been recovered yet, a failed query cannot be treated as independent verification. `/dev/null` is not a symbol file, so do not forge input with `crash /dev/null /proc/kcore`. The agent uses only queries the wrapper supports; when information is missing, record the gap and request a precise offline manual check.

---

## 6. Common Problems

### 6.1 "vmcore data checksum error" or "invalid vaddr"

**Possible causes**: Incorrect address layout parameters, a truncated or corrupt dump, tool/kernel incompatibility, and so on; the error text alone cannot pin down a parameter cause.

**Troubleshooting**:
```bash
# 1. Check the saved matching config and compare with runtime VMCOREINFO
grep CONFIG_ARM64_VA_BITS kernel.config

# 2. Confirm the virtual address of _text
nm vmlinux | grep ' _text$'

# 3. Confirm the physical location from the dump's segment map and that boot's metadata
# System.map/nm only gives symbol values and cannot alone recover the runtime physical load address
```

### 6.2 "page offset is negative" or abnormal symbol addresses

**Possible causes**: Incorrect `kimage_voffset` or KASLR information; also check for symbol mismatch and dump quality.

**Troubleshooting**: Recompute using the method in [§3 Full Derivation Example](#3-full-derivation-example).

### 6.3 "could not determine kernel text map"

**Possible causes**: Incorrect `phys_offset`, symbol/config mismatch, tool incompatibility, or missing dump content.

**Troubleshooting**:
```bash
# Preliminary screen of version text; not proof of an exact build match, and strings is not a compressed-page parser
strings vmlinux | grep "Linux version"
strings vmcore | grep "Linux version"

# Then check the dump's PHYS_OFFSET and physical segment map
# Do not substitute the analysis host's current /proc/iomem
```

### 6.4 KASLR offset changes

The KASLR offset may change between boots, or may repeat; verify it independently for every dump. For an ELF vmcore, first inspect its VMCOREINFO note:

```bash
readelf -n vmcore
```

A compressed kdump file is not ELF, so `readelf` cannot be applied directly. Use a tool that supports its format to read the metadata; `crash> sys -i` shows DMI strings, not VMCOREINFO. Note that the display format of `readelf -n` may show the note descriptor in hexadecimal, so no `grep` hit does not mean the field is absent.

---

## 7. ARM64 VMCOREINFO Key Fields

> **Core reference**: [VMCOREINFO ARM64 section](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html#arm64)

| Field | Meaning | Use in crash or fallback parameter |
|------|------|--------------------|
| `VA_BITS` | Maximum virtual address bits supported by the build | Cannot be unconditionally assigned to `vabits_actual` |
| `kimage_voffset` | VA-PA offset | `-m kimage_voffset=...` |
| `PHYS_OFFSET` | Physical base of this boot's linear map | `-m phys_offset=...` |
| `KERNELOFFSET` | KASLR offset | `--kaslr=0x...` after checking tool support |
| `KERNELPACMASK` | Pointer Authentication mask | Used automatically by crash |
| `NUMBER(TCR_EL1_T1SZ)` | TCR_EL1.T1SZ, runtime TTBR1_EL1 region size offset | `vabits_actual = 64 - T1SZ` |
| `MODULES_VADDR/END` | Module region address range | Used automatically by crash |
| `VMALLOC_START/END` | vmalloc region | Used automatically by crash |
| `VMEMMAP_START/END` | vmemmap region | Used automatically by crash |

> `crash` and `makedumpfile` consume VMCOREINFO. Use the manual parameter recovery flow only when the tool cannot parse it, the metadata is missing/corrupt, or the input is not a standard kdump vmcore.
> Different versions export different fields; the address ranges in the table use readable shorthand, and the `NUMBER(...)` keys actually present in the dump must be checked; do not assume all fields exist.

---

## 8. One-Line Cheat Sheet

```bash
# Standard kdump vmcore: let crash read VMCOREINFO first
crash vmlinux vmcore

# Raw/corrupt-metadata scenario: recover parameters explicitly
crash \
  -m vabits_actual=39 -m phys_offset=0x80000000 \
  -m kimage_voffset=0xffffffc000000000 --kaslr=0x80000 \
  vmlinux vmcore

# Verify loading
crash ... -m vabits_actual=39 ... vmlinux vmcore
crash> sys            # Check kernel version and panic context
crash> sym _text      # Check the relocated _text symbol address
crash> vtop <addr>     # Test whether address translation works
```

---

## 9. References

For the full citation list see `references/sources.md`. Key sources:

- [Kernel panic 实验室 - Crash 分析中关键地址参数的含义 (Kernel Panic Lab, Chinese)](https://mp.weixin.qq.com/s/UPI8j-GacIPFStX_dbNP9Q)
- [VMCOREINFO - The Linux Kernel documentation](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html)
- [crashkernel memory reservation on arm64 - kernel.org](https://docs.kernel.org/arch/arm64/kdump.html)
- [crash ARM64 parameter parser](https://github.com/crash-utility/crash/blob/master/arm64.c)
- [crash startup option parser](https://github.com/crash-utility/crash/blob/master/main.c)
- [ARM64 address macros and mapping conversion](https://github.com/torvalds/linux/blob/master/arch/arm64/include/asm/memory.h)
- [ARM64 VMCOREINFO export](https://github.com/torvalds/linux/blob/master/arch/arm64/kernel/vmcore_info.c)
