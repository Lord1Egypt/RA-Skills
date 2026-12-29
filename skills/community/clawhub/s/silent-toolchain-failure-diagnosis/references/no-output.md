# 分册 A：跑了但拿不到结果

<!-- TOC -->
## 目录

- [分册 A：跑了但拿不到结果](#分册-a跑了但拿不到结果)
  - [症状一：子进程 rc≠0，但 stdout/stderr 全空](#症状一子进程-rc0但-stdoutstderr-全空)
    - [Windows：退出码即诊断](#windows退出码即诊断)
    - [关键手法：二分「驱动 vs 编译器」](#关键手法二分驱动-vs-编译器)
    - [POSIX（Linux / macOS）：负退出码 = 被信号杀](#posixlinux-macos负退出码-被信号杀)
    - [被 OOM / 超时杀：怎么确认而不是猜](#被-oom-超时杀怎么确认而不是猜)
    - [msys2 / MinGW 专项：cc1 的 DLL 搜索坑](#msys2-mingw-专项cc1-的-dll-搜索坑)
  - [症状四：命令「跑成功了」，但拿不到输出（宿主不回显）](#症状四命令跑成功了但拿不到输出宿主不回显)
    - [判据（怎么在 2 分钟内定性）](#判据怎么在-2-分钟内定性)
    - [变通（照抄）](#变通照抄)

<!-- /TOC -->

这一类症状的共同点：**进程确实起来了，但你看不到它想说的东西**。分两种：
退出码非 0 且输出为空（加载期崩溃），退出码 0 但结果拿不到（宿主不回显）。

诊断顺序：先看退出码，再看 stdout 与 stderr 是否分别丢失，最后看宿主是不是吞了输出。

## 症状一：子进程 rc≠0，但 stdout/stderr 全空

这是最典型的「静默失败」。**正常程序报错一定有输出**；没有输出说明进程在能打印错误之前就被干掉了——通常是**加载期崩溃**（DLL 找不到）或**被信号杀死**。

### Windows：退出码即诊断

```
0xC0000135 = 3221225785 = STATUS_DLL_NOT_FOUND   ← 缺 DLL
0xC000013B = STATUS_DLL_INIT_FAILED
0xC0000142 = STATUS_DLL_INIT_FAILED_LOGOFF
0xC0000005 = STATUS_ACCESS_VIOLATION
```

Python 里拿到退出码：

```python
r = subprocess.run([exe, ...], capture_output=True, text=True)
print(r.returncode, hex(r.returncode & 0xFFFFFFFF))
```

### 关键手法：二分「驱动 vs 编译器」

编译器这类**驱动 + 后端**结构（gcc→cc1、clang→-cc1）要分开测：

```bash
gcc -dumpmachine        # 只跑驱动，不 fork 后端 → 能输出？
gcc -E foo.c            # 要 fork cc1 → 静默失败？
```

**驱动正常但 fork 后端就崩** = 后端可执行文件本身加载失败（DLL 缺失），不是权限、不是沙箱、不是你的代码。

### POSIX（Linux / macOS）：负退出码 = 被信号杀

Windows 用 NTSTATUS 高位标识故障类型，POSIX 用**信号**。Python 的 `returncode` 有明确约定：

| returncode | shell 里看到的 | 含义 | 典型真因 |
|---|---|---|---|
| **负数 −N** | 128+N | 被信号 N 杀死 | 见下表逐信号 |
| −11 | 139 | SIGSEGV 段错误 | 越界/空指针；也常见于**加载失败后的间接崩溃** |
| −9 | 137 | SIGKILL | **OOM killer**、容器内存上限、被外部强杀 |
| −15 | 143 | SIGTERM | 超时被杀（CI 超时、`timeout` 命令、宿主清理） |
| −6 | 134 | SIGABRT | 断言失败、`std::terminate`、glibc 检测到堆损坏 |
| 126 | 126 | 找到了但**不可执行** | 没有执行权限、脚本缺 shebang、架构不匹配（x86 跑 arm 二进制） |
| 127 | 127 | **找不到命令** | PATH 问题、动态库缺失（见下） |

判定口诀：**`returncode < 0` 一律先查信号，不要先怀疑代码逻辑**。`-9` 优先查内存上限，
`-15` 优先查超时，`-11` 才轮到查代码。

```python
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode < 0:
    import signal
    print("killed by", signal.Signals(-r.returncode).name)   # 例：SIGKILL
```

**与 Windows 的关键差异**：Linux 上动态库缺失通常**不静默**——加载器会打印
`error while loading shared libraries: libfoo.so.1: cannot open shared object file`。
如果你在 Linux 上看到"rc≠0 且完全无输出"，方向要从"缺库"改成"被信号杀 / 输出被重定向吞了"，
别把 Windows 的经验直接套过来。

macOS 的库缺失也不是完全静默，但文案不同：

```
dyld: Library not loaded: @rpath/libfoo.dylib
  Referenced from: /path/to/exe
  Reason: image not found
```

修法三选一：`install_name_tool -add_rpath <dir> <exe>`、设 `DYLD_LIBRARY_PATH`（**注意 SIP 会剥离
受保护进程的 `DYLD_*` 环境变量**，系统自带程序上设了也不生效）、把库放到 exe 同目录的 `@loader_path` 下。

> **口径说明**：本节依据 Python `returncode < 0` 的约定（POSIX 下负值即「被信号 N 杀死」）与 shell
> `128+N` 惯例编写，**未在 Linux 实机复跑**（编写机为 Windows，WSL 被宿主策略禁用）。
> 真遇到时以实际 `signal.Signals(-rc).name` 与 `dmesg` 为准，别把这张表当绝对真理用。

### 被 OOM / 超时杀：怎么确认而不是猜

| 现象 | 取证命令 | 结论 |
|---|---|---|
| rc=−9 / 137，进程"跑到一半没了"且无输出 | `dmesg -T \| grep -i -E "killed process\|out of memory"` | 确认是 OOM killer |
| 容器里被杀 | `cat /sys/fs/cgroup/memory.max`（cgroup v2）/ `memory.limit_in_bytes`（v1） | 内存上限太小 |
| rc=−15 / 143 | 查 CI 超时设置、`timeout` 前缀、宿主清理策略 | 不是程序 bug |
| 批量跑挂、单跑过 | 单例复跑对照（见分册 C 第三节） | 宿主闸门/资源竞争 |

**这三种都和代码无关**，改代码只会浪费时间——先把退出码换成信号名，再决定往哪查。

### msys2 / MinGW 专项：cc1 的 DLL 搜索坑

msys2 的 `gcc.exe` 单独跑没问题，但 `cc1.exe`（在 `lib/gcc/*/*/cc1.exe`）依赖**同目录**（`mingw64/bin`）的运行时 DLL：

```
libgmp-10.dll  libmpfr-6.dll  libisl-*.dll  libmpc-3.dll  libwinpthread-1.dll
```

Windows 的 DLL 搜索顺序**不含 exe 自身所在目录**（除非该目录在 PATH 里，或用 `SetDllDirectory`）。而 `cc1.exe` 用绝对路径调用 → 它的目录不在 PATH → 缺 DLL → 静默崩溃。

**修法：把 gcc 的 bin 目录前置到子进程 PATH。**

```python
import os, shutil, subprocess
gcc = shutil.which("gcc") or r"<MSYS64_ROOT>\mingw64\bin\gcc.exe"
# PATH 是会被子进程继承的量，改它才修得到 cc1；不要用 os.add_dll_directory——
# 那只作用于当前 Python 进程，AddDllDirectory 的注册不跨进程继承，cc1 照样找不到
env = os.environ | {"PATH": os.path.dirname(gcc) + os.pathsep + os.environ["PATH"]}  # 这一行就是全部修法
r = subprocess.run([gcc, "-c", "foo.c", "-o", "foo.o"],
                   capture_output=True, text=True, env=env)
```

Bash 里：`PATH="/d/tools/msys64/mingw64/bin:$PATH" gcc -c foo.c`

**排查顺序**（逐步排除）：
1. `--version` 有输出？→ 可执行文件本身没问题
2. `-dumpmachine` 有输出？→ 驱动层面 OK
3. `-E` 静默失败？→ 后端 cc1 加载失败
4. 该 DLL 在 bin 目录下存在吗？→ 存在就纯粹是 PATH 问题（不是"装残了"）
5. 注入 PATH 后成功？→ 收工，把这一步固化进项目脚本，别让下一个人再踩

## 症状四：命令「跑成功了」，但拿不到输出（宿主不回显）

与症状一的区别：**这条不是被测工具坏了，是宿主 shell 通道坏了**。
现象是执行工具只回一句 `Command completed with exit code 0`，stdout/stderr 一个字都没有——
于是你既看不到结果，也**无法判断命令到底有没有真的跑**（这才是最危险的：容易被误判成
"命令没执行/被拦"，进而写出错误的"环境不具备"结论）。

实测（2026-09-22，Windows 本机）两个同时犯：

| 现象 | 含义 |
|---|---|
| `bash` 任何命令都报 `dirname: command not found` + `cd: null directory`，exit 127 | shell 的**启动脚本**自己就挂了，命令根本没轮到执行 |
| `PowerShell` 回 `exit code 0`，但 `Write-Output` / `python -c print(...)` 的输出全空 | **命令跑了，输出没被回传** |

### 判据（怎么在 2 分钟内定性）

1. **先证命令真的跑了**：让它写一个文件出来，再用文件读工具读。
   文件有内容 → 通道问题是"回显"，不是"执行"。这一步必须做，否则后面全是猜。
2. **别再往"沙箱/权限/网络"上归因**：exit code 0 且文件写出来了，说明执行链是通的。

### 变通（照抄）

```powershell
# ① 让命令把结果写进文件，再用 Read 读（不要依赖 stdout）
$out = @()
$out += (Get-ChildItem <WORK_ROOT> -Directory | Select-Object -ExpandProperty Name)
$out | Set-Content -Path <TEMP_DIR>\_probe.txt -Encoding UTF8

# ② 或者直接让 Python 脚本自己写 UTF-8 文件（最稳）
#    因为 PowerShell 的 `>` / Out-File 默认可能出 UTF-16，文件读工具会当二进制拒读
```

要点：
- **`>` 重定向出来的可能是 UTF-16**，文件读工具会报「Cannot display content of binary file」。
  用 `Set-Content -Encoding UTF8`，或让 Python 自己 `open(..., encoding="utf-8")` 写。
- 输出里出现 `鑳藉姏` 这类**乱码**不是编码坏了，是文件被以 UTF-8 读取但实际是 GBK/ANSI
  的显示问题——内容是完整的，别以为命令输出被截断。
- bash 挂了就换 PowerShell；两者都拿不到 stdout 就走"写文件再读"。
  **不要因为拿不到输出就跳过验证**——那正好会把"已通过"误记成"待环境"。
