# End-to-End Kdump Setup Guide


> **This document is a complete setup manual for the Linux kernel crash-dump mechanism**, covering the two mainstream architectures, x86_64 and ARM64. See `references/sources.md` for the cited sources.

## Safe Execution Boundary

This document contains three kinds of operations: read-only checks, persistent
configuration, and deliberately triggered crashes. By default an agent may only
run read-only checks. Before installing software, modifying GRUB, editing kdump
configuration, starting or stopping services, or loading a capture kernel, it
must obtain explicit authorization for the specific host and action, and record
the original configuration and the rollback method.

An agent must not perform any deliberate panic or destructive kdump test. The
final trigger must be handed to authorized personnel using an
organization-approved drill runbook; at minimum, confirm the maintenance window,
workload evacuation, an out-of-band console, storage capacity, that the capture
kernel is loaded, and the recovery path after a failure. This document
deliberately provides no copy-pasteable panic commands.

---

## 1. How the Kdump Mechanism Works

### 1.1 Dual-Kernel Architecture

Kdump is built on the **kexec** system call and uses **two kernels** at runtime:

```
+-------------------+         +-------------------+
|   Production      |  panic  |  Capture Kernel   |
|   Kernel (running)| ──────> │  (kdump kernel)   |
+-------------------+  kexec  +-------------------+
        │                            │
        │ reserved memory region     │ /proc/vmcore
        │ (crashkernel parameter)    │ written to disk
        v                            v
   reserved physical memory     vmcore + vmcore-dmesg.txt
   (used by the capture kernel)
```

**Key path**:
1. **Phase 1**: When the production kernel boots, it reserves a block of physical memory for the capture kernel
2. **Phase 2**: Production kernel panics → kexec skips the BIOS → boots the capture kernel
3. **Phase 3**: The capture kernel writes out the Phase 1 memory through `/proc/vmcore` (ELF format)

The reserved region is used to run the capture kernel; it is not meant to hold
the entire vmcore. The production kernel's original memory is exported through
`/proc/vmcore` and then written to the configured dump target.

### 1.2 Kexec Toolchain

| Component | Location | Role |
|------|------|------|
| `kexec_load()` system call | Kernel space | Loads the capture kernel at the reserved address |
| `kexec-tools` userspace tools | Userspace | Pass the capture kernel address to the production kernel |
| `purgatory` | Between the two kernels | Verifies capture kernel integrity and bridges hardware state |

### 1.3 /dev/oldmem vs /proc/vmcore

| Interface | Format | Purpose |
|------|------|------|
| `/proc/vmcore` | ELF format | Standard method; carries a complete ELF header and can be parsed by crash/gdb |
| `/dev/oldmem` | Raw memory | Legacy interface; the ELF header must be passed in via the `elfcorehdr=` parameter |

The ELF header location of `/proc/vmcore` is passed through the `elfcorehdr=` kernel parameter. **The early x86 640KB region needs special handling**.

---

## 2. Complete crashkernel Parameter Syntax

> **Core references**: [kernel.org kdump documentation §crashkernel syntax](https://docs.kernel.org/admin-guide/kdump/kdump.html#crashkernel-syntax) | [Oracle Linux 9 kdump documentation](https://docs.oracle.com/en/operating-systems/oracle-linux/9/boot/kdump-memory_reservation.html)

### 2.1 Syntax 1: `crashkernel=size`

```
crashkernel=256M
```

- ARM64 searches **low memory** first; if that fails it tries **high memory**,
  and on success there additionally reserves a default 128MiB of low memory.
  Do not apply this ARM64 default to x86_64.
- x86_64 has different high/low reservation rules and defaults; the upstream
  documentation states that a high-address reservation additionally allocates
  at least 256MiB of low memory by default. Verify against the target
  architecture, kernel version, and distribution documentation.
- Automatic placement avoids hard-coding a physical start address, but the size
  still has to be validated against capture kernel/driver needs.

### 2.2 Syntax 2: `crashkernel=size@offset`

```
crashkernel=64M@16M       # 64MB starting at physical address 16MB
crashkernel=256M@0        # 256MB, automatic placement (not fixed at physical address 0)
```

- Specifies the start address explicitly
- The **alignment requirement** depends on the target architecture and kernel
  version; the reservation's alignment cannot be inferred from
  `CONFIG_PHYSICAL_START`. Prefer automatic placement; when a fixed physical
  address is required, verify address, size, alignment, and range availability
  against that kernel's architecture documentation.

### 2.3 Syntax 3: `crashkernel=size,high + crashkernel=size,low`

```
# Reserve 256M from high memory, use the default for low memory
crashkernel=256M,high

# Specify each explicitly
crashkernel=512M,high crashkernel=128M,low

# Disable low memory allocation
crashkernel=0,low
```

- ARM64 prefers reserving from high memory and tries low memory on failure.
  The x86_64 allocation rules must be checked against the kernel version; do
  not treat the ARM64 fallback description as a cross-architecture guarantee.
- Suited to systems with **more than 4G of memory**; saves scarce low memory
- The x86_64 low memory limit is 4G; on ARM64 it depends on the platform (**RPi4=1G, most others 4G**)

### 2.4 Syntax 4: Range Syntax `range1:size1[,range2:size2,...][@offset]`

```
crashkernel=512M-2G:64M,2G-:128M
```

Meaning:
- Memory < 512M: no reservation (rescue scenarios)
- 512M ≤ memory < 2G: reserve 64M
- Memory ≥ 2G: reserve 128M

Suited to **preinstalled systems/distributor** preconfiguration scenarios.

### 2.5 Syntax 5: `crashkernel=size,cma`

- Reserves from CMA (Contiguous Memory Allocator)
- ⚠️ Risk: DMA transfers may corrupt capture kernel memory
- This is an **additional** reservation; a standard `crashkernel=` reservation
  is still required to hold the capture kernel and initrd. The CMA region is
  not written into the vmcore, may be missing user pages and movable kernel
  pages, and cannot be treated as a complete dump.
- Use only on systems that **cannot afford a standard reservation**

### 2.6 Recommended Cross-Architecture Configuration

| Architecture | Recommended configuration | Notes |
|------|---------|------|
| x86_64 general | Distribution-recommended `crashkernel=` size/range | `256M` is only an example and is not guaranteed to be enough |
| x86_64 large memory (>4G) | `crashkernel=256M,high` | Saves low memory |
| ARM64 general | `crashkernel=256M` | Start at 256M, 2MiB aligned |
| ARM64 RPi4 | `crashkernel=128M` | low memory limit is 1G |
| ppc64 | `crashkernel=128M@32M` | Starts at 32M |

> **Quick estimate**: on distributions that provide this subcommand, use
> `kdumpctl estimate`, and check the target version's documentation.
> `crashkernel=auto` is an extension of some distributions/versions, not
> generic upstream syntax; do not copy it across distributions.

---

## 3. Architecture-Specific dump-capture Kernel Configuration

### 3.1 x86 / x86_64 Configuration

```
CONFIG_CRASH_DUMP=y
CONFIG_HIGHMEM4G=y            # enable on i386
CONFIG_RELOCATABLE=y          # recommended: relocatable
CONFIG_PHYSICAL_START=0x1000000   # for non-relocatable, set to the reserved region start
```

dump-capture kernel boot parameters (`kexec -p --append="..."`):

```
"1 irqpoll nr_cpus=1 reset_devices"
```

| Parameter | Role |
|------|------|
| `1` | Requests single-user mode; the actual dump/network flow is determined by the capture initramfs and distribution tools |
| `irqpoll` | Reduces driver initialization failures caused by shared interrupts |
| `nr_cpus=1` | A single CPU is enough for the kdump kernel to dump (saves memory) |
| `reset_devices` | Resets peripheral devices to a clean state |

**bzImage or vmlinux?**
- Relocatable kernel → bzImage/vmlinuz
- Non-relocatable → vmlinux

### 3.2 ARM64 Configuration

```
CONFIG_CRASH_DUMP=y
```

dump-capture kernel boot parameters:

```
"1 nr_cpus=1 reset_devices"
```

| Parameter | Role |
|------|------|
| `1` | Single-user mode |
| `nr_cpus=1` | Single CPU |
| `reset_devices` | Device reset |
| ⚠️ `kvm` is **not enabled** on non-VHE systems (the CPU is not reset to EL2 at panic)|

**Image or vmlinux?**
- Usually vmlinux or Image
- Load with `kexec -p <image> --initrd=<initrd> --append="..."`

### 3.3 Cross-Architecture Boot Parameter Comparison

| Architecture | Boot parameters |
|------|---------|
| i386 / x86_64 | `1 irqpoll nr_cpus=1 reset_devices` |
| ppc64 | `1 maxcpus=1 noirqdistrib reset_devices` |
| s390x | `1 nr_cpus=1 cgroup_disable=memory` |
| arm | `1 maxcpus=1 reset_devices` |
| arm64 | `1 nr_cpus=1 reset_devices` |

---

## 4. RHEL-Family /etc/kdump.conf in Detail

The configuration syntax and service names in this section are for RHEL-family
tools. Debian/Ubuntu use `/etc/default/kdump-tools` and `kdump-tools.service`;
SUSE uses `/etc/sysconfig/kdump`. See §8 for the corresponding steps; do not
copy this section's configuration across distributions.

> **Core reference**: [Linux 内核之旅 - Kdump 原理与配置](https://mp.weixin.qq.com/s/Nd2Ral3IyqfV0Aa-ZkEanQ) (Linux Kernel Journey - Kdump Principles and Configuration)

### 4.1 Core Configuration Items

```bash
# === Dump target ===

# path /var/crash                            # default storage path
#                                         # actual directory: /var/crash/%HOST-%DATE/
#                                         # produces two files: vmcore and vmcore-dmesg.txt
# raw /dev/sda2                             # write directly to a raw device
# nfs my.nfs.server:/export/dump            # NFS storage
# ssh user@server                           # SSH remote transfer
#                                        # copied to <user@server>:<path>/%HOST-%DATE/

# === Dump action (on failure) ===

# failure_action <reboot | halt | poweroff | shell | dump_to_rootfs>
# default action to take when the dump fails

# === Dump filtering (makedumpfile level) ===

# core_collector makedumpfile -l --message-level 1 -d 31
# -d 31: filter out all discardable pages (0+cache+private+user+free)
# -l:    lzo compression
# -c:    zlib compression
# -p:    snappy compression

# === Kdump startup configuration ===

# kdump_post /var/crash/scripts/post.sh    # run after collecting the vmcore
# kdump_pre /var/crash/scripts/pre.sh      # run before collecting the vmcore
# extra_bins /usr/bin/gzip                 # extra tools included in the initramfs
# extra_modules gfs2                       # extra kernel modules to load
```

### 4.2 makedumpfile Dump Level Bitmap

| Bit | Meaning | Pages filtered |
|----|------|---------|
| 1 | Exclude zero pages | All-zero pages |
| 2 | Exclude cache pages | Cache pages |
| 4 | Exclude cache private | Private cache pages |
| 8 | Exclude user data | User data |
| 16 | Exclude free pages | Free pages |
| 31 | Filter everything | Minimal vmcore |

```
makedumpfile -d 31 -c vmcore vmcore.small   # minimal
```

### 4.3 Service Management

Run the following commands only after explicit authorization for the specific
host and service action has been obtained. Enable/start commands change the
live system, and `enable` persists across later boots. Before running them,
record `systemctl is-enabled kdump` and `systemctl is-active kdump`; if the
change is temporary, rollback restores the original enable/active state rather
than unconditionally disabling kdump.

```bash
# Operators only: changes the live system; must be run by an authorized person, agents must not run
# === RHEL-family systemd systems ===
sudo systemctl enable kdump
sudo systemctl start kdump
sudo systemctl status kdump

# === SysVinit systems (RHEL 5/6, CentOS 6) ===
chkconfig kdump on
service kdump start
service kdump status

# === Check the reserved size ===
cat /sys/kernel/kexec_crash_size

# === Check whether the capture kernel is loaded ===
cat /sys/kernel/kexec_crash_loaded
```

---

## 5. Testing Kdump

### 5.1 Magic SysRq Trigger

> **Core reference**: [Linux 内核之旅 - Kdump 原理与配置](https://mp.weixin.qq.com/s/Nd2Ral3IyqfV0Aa-ZkEanQ) (Linux Kernel Journey - Kdump Principles and Configuration)

SysRq `c` immediately panics the production kernel. An agent should only check
`CONFIG_MAGIC_SYSRQ`, service status, reserved memory, dump target capacity,
and recovery conditions, and must not send the trigger character. Authorized
personnel perform the final trigger per the approved runbook, in an isolated
drill with an out-of-band console available.

### 5.2 Common SysRq Combinations

| Key | Effect | Destructive |
|---|------|-------|
| `c` | Deliberately trigger a crash (test kdump) | 🔴 High (the system will panic)|
| `f` | Invoke the OOM killer to pick and kill a process; not guaranteed to be the largest memory consumer | 🔴 High (the killed process's work is lost)|
| `l` | Print stack backtraces of all active CPUs | 🟢 Low |
| `m` | Print current memory usage information | 🟢 Low |
| `p` | Print current CPU registers and flags | 🟢 Low |
| `t` | Print the current task list | 🟢 Low |
| `s` | Sync all mounted filesystems | 🟡 Medium (IO blocking)|
| `u` | Remount read-only | 🟡 Medium |
| `b` | Reboot immediately (no sync)| 🔴 High (data loss)|

### 5.3 Test Procedure

```bash
# 1. Confirm service status (RHEL/SUSE in this example; Debian/Ubuntu use kdump-tools)
systemctl status kdump

# 2. Verify the reserved memory is in effect
cat /sys/kernel/kexec_crash_size    # should be > 0
cat /sys/kernel/kexec_crash_loaded # should be 1

# 3. Stop: authorized personnel trigger a controlled panic per the approved drill runbook
# Agents do not perform this step and do not include it in automation scripts.

# 4. Locate the actual files by the configured dump target and incident time, and save their checksums.
# Do not guess the directory from the current time, and do not pass wildcard results spanning multiple incidents to crash.

# 5. Confirm the vmcore's incident kernel exactly matches the vmlinux/module build ID.
# uname -r may have changed after reboot; agents use only the offline wrapper:
bash "$SKILL_DIR/scripts/agent-crash.sh" -k /case/exact-build/vmlinux -c /case/incident/vmcore triage
```

---

## 6. Post-Processing the vmcore

### 6.1 Advanced makedumpfile Usage

```bash
# === Compression ===
makedumpfile -c vmcore vmcore.zlib   # zlib
makedumpfile -l vmcore vmcore.lzo    # lzo
makedumpfile -p vmcore vmcore.snappy # snappy

# === Filter + compress ===
makedumpfile -d 31 -c vmcore vmcore.small

# === Filtered ELF output from ELF input (cannot be combined with compressed-output options) ===
makedumpfile -E -d 31 vmcore.elf vmcore.filtered.elf
# -E does not support converting kdump-compressed input to ELF, and cannot restore filtered pages.

# === Splitting (for transfer/storage limits) ===
makedumpfile --split vmcore part1 part2 part3
makedumpfile --reassemble part1 part2 part3 vmcore

# === Initial format/kernel version check (not an integrity verification) ===
file vmcore
# Use readelf only on ELF input; kdump-compressed is not ELF:
readelf -n vmcore | grep VMCOREINFO
crash --osrelease vmcore
# Compare against the checksum saved at collection time; also match symbols and check that relevant pages are readable.
# makedumpfile -f allows overwriting an existing output file; it is not an information or integrity check.
```

These conversions create new output files. Keep the original dump, use a
different, protected output path, and do not overwrite evidence with `-f`;
record the filter level. Pages excluded by `-d 31` may be exactly the pages
later analysis needs.
[Upstream makedumpfile manual](https://github.com/makedumpfile/makedumpfile/blob/master/makedumpfile.8.in).

### 6.2 Cross-Architecture vmcore Analysis Preparation

> **Core references**: [Official VMCOREINFO documentation](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html) | [Kernel panic 实验室 - crash 关键地址参数](https://mp.weixin.qq.com/s/UPI8j-GacIPFStX_dbNP9Q) (Kernel Panic Lab - crash key address parameters)

#### x86_64: usually no extra parameters needed

```bash
# Standard usage
crash vmlinux vmcore

# KERNELOFFSET in VMCOREINFO is read automatically by crash
# When KASLR is enabled it is handled via KERNELOFFSET
```

#### ARM64: standard kdump prefers reading VMCOREINFO

```bash
crash vmlinux vmcore
```

Restore the parameters below explicitly only when working with raw RAM, when
VMCOREINFO is missing/corrupt, or when the tool explicitly reports an address
translation failure. The following is a placeholder template for authorized
personnel in a trusted offline session; an agent must not bypass the wrapper
because it does not support these parameters. First check the target `crash`
version, its ARM64 support, and its help output; options in
distribution/vendor builds may differ; `crash_arm64` is not a generic
executable name.

```bash
crash \
  -m vabits_actual=<runtime_va_bits> \
  -m phys_offset=<verified_PHYS_OFFSET> \
  -m kimage_voffset=<verified_image_VA_minus_PA> \
  --kaslr=0x<verified_offset> \
  vmlinux vmcore
```

**Key parameters explained**:

| Parameter | Meaning | Source |
|------|------|------|
| `vabits_actual` | Actual virtual address width for this boot; not guaranteed to equal the configured maximum `VA_BITS` | VMCOREINFO / actual mapping of the target kernel |
| `phys_offset` | Kernel `PHYS_OFFSET` for this boot; not guaranteed to equal the start of the first RAM segment | VMCOREINFO / actual layout of the target kernel |
| `kimage_voffset` | `_text` virtual address - `_text` physical address | Computed in head.S |
| `--kaslr=0x...` | KASLR random offset (first confirm the tool supports it) | = kimage_vaddr - KIMAGE_VADDR |

> Do not reuse example values from another boot. For the complete fallback
> derivation see `references/arch/arm64-crash-params.md`.

---

## 7. Troubleshooting

### 7.1 Kdump Fails to Trigger

| Symptom | Where to look |
|------|---------|
| Reboots directly after panic | Confirm `crashkernel=` is present with `cat /proc/cmdline` |
| No vmcore after reboot | Check the saved logs of the incident boot and the capture kernel; use `kdump` on RHEL/SUSE, the `kdump-tools` service log on Debian/Ubuntu |
| vmcore corrupt | Compare against the checksum from collection time and check format, truncation, and page readability; `crash --osrelease` only gives an initial version check |
| capture kernel fails to boot | Look at the capture console first; if out of memory, increase the reservation per distribution advice and check drivers/initramfs; do not blindly shrink the reservation |

### 7.2 Insufficient Memory

```bash
# Estimate a suitable size
sudo kdumpctl estimate    # Oracle Linux
# or refer to:
# 128M  - minimum usable (basic scenarios)
# 256M  - standard
# 512M  - complex modules (GPU, large filesystems)
# 1G+   - large memory + multithreaded makedumpfile
```

### 7.3 dump-capture Kernel Panic

- Add `irqpoll` to reduce driver interrupt problems
- Add `reset_devices` to force device reset
- Reduce memory use with `nr_cpus=1`
- Check that the initramfs contains the necessary drivers (`extra_modules` in kdump.conf)

### 7.4 ARM64-Specific Issues

- **KASLR/symbol address mismatch**: first verify the incident build and
  VMCOREINFO; do not compare against `/proc/kallsyms` from another boot. Only
  when a fallback is needed, authorized personnel use
  `--kaslr=0x<verified_offset>` after confirming tool support; `-m kaslr=...`
  is not a valid option in current upstream ARM64.
- **kvm fails on non-VHE systems**: ignore it; kdump does not need kvm
- **CMA memory interference**: avoid `crashkernel=size,cma`

---

## 8. Distribution Differences

Identify the target system with `cat /etc/os-release` first; do not guess the
distribution from the package manager alone. All write operations in the
sections below are bound by the safety boundary at the top of this document.

Analysis symbols must match the captured kernel release and build, not the
analysis host. `uname -r` in the commands below is correct only on the host that
produced the dump; for a dump from another host or boot, substitute the captured
release (from `vmcore-dmesg` or `crash> sys`). Self-compiled kernels need
`CONFIG_DEBUG_INFO=y` with `CONFIG_DEBUG_INFO_REDUCED=n`. Verify the tool with
`crash --version`. Install packages only with explicit authorization for the host
and packages, from trusted repositories.

### 8.1 RHEL / CentOS / Rocky / AlmaLinux

```bash
# Operators only: changes the live system; must be run by an authorized person, agents must not run
# Install (confirm the package split for the major version)
sudo dnf install kexec-tools makedumpfile crash
# Split versions such as RHEL/CentOS Stream 10 must also install kdump-utils to get the management tools:
dnf info kdump-utils
# After confirming the target version provides this package, run within the authorized package scope:
sudo dnf install kdump-utils

# debuginfo that exactly matches the running kernel (the matching debuginfo repository must be enabled)
sudo dnf debuginfo-install kernel-$(uname -r)

# Configure (persistent change; first back up /etc/default/grub and /etc/kdump.conf)
sudo kdumpctl reset-crashkernel    # automatically writes to grub
sudo systemctl enable --now kdump

# Read-only verification
kdumpctl status
cat /sys/kernel/kexec_crash_size
cat /sys/kernel/kexec_crash_loaded
```

**Default vmcore location**: `/var/crash/%HOST-%DATE/`

`kdumpctl test` may perform a destructive crash test; agents must not run it.
Leave it to authorized personnel following the approved runbook. For CentOS
Stream, prefer the RHEL kdump documentation for the matching major version,
because package splits and `crashkernel` defaults change between major versions.

### 8.2 Ubuntu / Debian

```bash
# Operators only: changes the live system; must be run by an authorized person, agents must not run
# Install
sudo apt install kdump-tools kexec-tools makedumpfile crash

# Debug symbol package names and repository configuration differ on Debian/Ubuntu; query first, do not guess package names
apt-cache search --names-only "linux-image-$(uname -r).*(dbg|dbgsym)"

# Configure (persistent change; first back up /etc/default/kdump-tools and the GRUB configuration)
# Set in /etc/default/kdump-tools: USE_KDUMP=1
# Add a suitable crashkernel= parameter in the distribution-managed GRUB configuration
sudo update-grub
sudo systemctl enable --now kdump-tools

# Non-destructive verification: test only computes the parameters that would be used, it does not load the capture kernel
sudo kdump-config test
sudo kdump-config show
sudo kdump-config status
```

**Default vmcore location**: `/var/crash/`

Debian's `kdump-config test` is a safe configuration dry run, with different
semantics from the RHEL family's `kdumpctl test`. Do not substitute one of
these commands for the other across distributions.

### 8.3 SLES / openSUSE

```bash
# Operators only: changes the live system; must be run by an authorized person, agents must not run
# Install; the YaST module is preferred on SLES, openSUSE can also be configured manually
sudo zypper install kexec-tools makedumpfile crash yast2-kdump

# Configuration file: /etc/sysconfig/kdump
# Save a copy before modifying; restart the service after modifying so the initrd/configuration take effect
sudo systemctl enable kdump.service
sudo systemctl start kdump.service

# Read-only verification
systemctl status kdump.service
cat /sys/kernel/kexec_crash_size
cat /sys/kernel/kexec_crash_loaded
zypper se -s 'kernel*debug*'
```

**Default vmcore location**: `/var/crash/`, controlled by `KDUMP_SAVEDIR` in
`/etc/sysconfig/kdump`. SLES can be configured with `yast2 kdump`; after
modifying `/etc/sysconfig/kdump`, `systemctl restart kdump.service` is needed,
but restarting the service is a live-system change and still requires explicit
authorization.

### 8.4 Anolis OS / Alibaba Cloud Linux

Similar to RHEL, using `dnf` + `kdumpctl`.

---

## 9. Security and Compliance

> **Important**: a vmcore file contains the complete kernel memory and **may contain**:
> - User process memory and credentials
> - Encryption keys and key-derivation data
> - Network connection data and passwords
> - Business-sensitive information

**Best practices**:
1. Analyze vmcores only in an **isolated/test environment**
2. Restrict file access permissions: the file owner uses `chmod 600 vmcore`; preserve read access for authorized non-root analysis accounts, and do not escalate privileges for analysis
3. Save the original evidence first; make filtered copies as analysis requires and record the level. `-d 31` loses pages needed for analysis, does not guarantee removal of secrets such as credentials from kernel pages, and cannot be treated as proof of redaction for external sharing
4. Delete evidence only through the authorized retention/disposal process; on SSDs, copy-on-write filesystems, snapshots, or backups, `shred` cannot guarantee that all copies are erased, so use a disposal method appropriate to the storage medium
5. Audit all analysis sessions for compliance

---

## 10. Quick Reference

| Task | Command |
|------|------|
| Identify the distribution | `cat /etc/os-release` |
| RHEL/CentOS status | `kdumpctl status` |
| Debian configuration dry run | `sudo kdump-config test` (non-destructive) |
| SUSE status | `systemctl status kdump.service` |
| Destructive test | Authorized personnel use the approved runbook; agents do not run it |
| RHEL-family memory estimate (only versions providing this subcommand) | `kdumpctl estimate` |
| RHEL/CentOS automatic GRUB configuration | `sudo kdumpctl reset-crashkernel` (persistent change) |
| Check the reserved size | `cat /sys/kernel/kexec_crash_size` |
| Find the vmcore | `ls -lt /var/crash/ \| head` |
| Initial vmcore kernel version check (not integrity verification) | `crash --osrelease vmcore` |
| Filter the vmcore | `makedumpfile -d 31 -c vmcore vmcore.small` |
| Analyze the vmcore (x86_64) | `crash vmlinux vmcore` |
| Analyze the vmcore (ARM64) | Start with `crash vmlinux vmcore`; only for raw/corrupt metadata, restore the `-m` / `--kaslr` parameters manually offline per §6.2 |

---

## 11. References

See `references/sources.md` for the complete citation list. Key sources:

- [Official kernel.org kdump documentation](https://docs.kernel.org/admin-guide/kdump/kdump.html)
- [kernel.org ARM64 kdump documentation](https://docs.kernel.org/arch/arm64/kdump.html)
- [Official VMCOREINFO specification](https://docs.kernel.org/admin-guide/kdump/vmcoreinfo.html)
- [Debian `kdump-config(8)`](https://manpages.debian.org/testing/kdump-tools/kdump-config.8.en.html)
- [RHEL 10 kdump guide](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/managing_monitoring_and_updating_the_kernel/installing-kdump)
- [SLES 15 SP7 Kexec and Kdump guide](https://documentation.suse.com/sles/15-SP7/html/SLES-all/cha-tuning-kexec.html)
- [Oracle Linux 9 kdump memory reservation](https://docs.oracle.com/en/operating-systems/oracle-linux/9/boot/kdump-memory_reservation.html)
- [Linux 内核之旅 - Kdump 原理与配置](https://mp.weixin.qq.com/s/Nd2Ral3IyqfV0Aa-ZkEanQ) (Linux Kernel Journey - Kdump Principles and Configuration)
