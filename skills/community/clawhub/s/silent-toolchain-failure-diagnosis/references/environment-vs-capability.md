# 分册 C：环境判断错误（把「我没找到」当成「环境没有」）

这一类是造价最高的误判：不是工具坏了，是**你没找对地方**。三个高频位置：
不熟悉的调用方式、IDE/扩展自带的私有目录、宿主自己的策略闸门。

## 症状三：别把「我不熟悉调用方式」当「环境不支持」

调用外部工具的两条铁律：

1. **一律用绝对路径 + 显式 `cwd`**。相对路径在 `cwd` 不同时会解析到别处，报「No such file or directory」——这看起来像环境问题，其实是调用问题。
2. **脚本要自愈，不要写死**。写 gcc 路径时按优先级探测 `shutil.which` → 若干常见安装位置；写 PATH 注入时对 Linux 无害（前置不存在的目录不影响）。

## 症状五：工具装了、也能用，但「不在 PATH」——因为它是 IDE/扩展自带的

真实教训（mcu-debug-mcp 4.3.1，2026-09-22）：本机插着 NUCLEO-H563ZI + ST-Link V3，
烧录工具**本来就在**，但项目自己的工具链探测谎报「未发现 ARM GCC」，烧录也一律失败，
于是被写成「板子/环境不支持」——用户直接怒了：「人家之前是怎么下载的，为什么你就不行」。

真因：一整套工具躺在 **IDE 扩展的私有 bundles 目录**里，既不在 PATH，也不在 `Program Files`：

```
%LOCALAPPDATA%\stm32cube\bundles\programmer\<ver>\bin\STM32_Programmer_CLI.exe
%LOCALAPPDATA%\stm32cube\bundles\gnu-tools-for-stm32\<ver>\bin\arm-none-eabi-gcc.exe
%LOCALAPPDATA%\stm32cube\bundles\gnu-gdb-for-stm32\...   cmake\*   ninja\*   stlink-gdbserver\*   stlink-server\*
```

（VS Code 的 STM32 扩展装的。同类还有 PlatformIO 的 `~/.platformio/packages/toolchain-*/bin`、
Arduino 的 `%LOCALAPPDATA%\Arduino15\packages\*\tools\*`、Keil/IAR 自带的全家桶、
各家 MCU 厂商 IDE 的 `plugins/`。）

**三个共性规律：**

1. 这类探测代码几乎都写成 `shutil.which("arm-none-eabi-gcc")` —— **只看 PATH，必然漏**。
   所以「工具报找不到 X」时，先按上面的目录族去找，**不要**下结论说 X 不存在。
2. 找到了还必须**用绝对路径起进程**。`which` 定位到了路径却仍用裸命令名 `Popen(["arm-none-eabi-gcc", ...])`
   去调，等于白找 —— 本项目最离谱的一处自相矛盾就长这样。
3. **「装了」的两种含义必须分开报**：*磁盘上有可执行文件* vs *当前解释器能 `import` 该模块*。
   本项目就是在这里自相矛盾：一边说「已发现 pyocd」、一边说「未安装 pyocd」（其实 exe 在 IDE 目录里，但 pip 模块没装）。

## 症状六：长测试/构建跑到一半被宿主掐死（批量删除闸门）

WorkBuddy 宿主有**批量删除闸门**：**同一次工具调用内累计删除 ≥ 50 个文件**之后，
后续每一个删除都直接 `SystemExit(1)`，消息形如

```
[safe-delete][SAFE_DELETE_BULK_CONFIRM_REQUIRED] {"count":50,"threshold":50,"scope":"turn","targets":[...]}
```

坑在于它**伪装成代码回归**：一条命令里梭哈整个 pytest 会中途被掐，表现为若干「自己清理临时文件」
的用例假失败（实测 9 个：test_hw_findings 5 + test_isolation 2 + test_serial_tools 2），
红字指着的却是无关的断言。

**定性（两条命令搞定，别急着改源码）：**

1. **单独跑其中一个失败用例** → `1 passed` ⟹ 确认请求由单次调用内累计的删除量触发，且与代码无关。
2. **把单条大命令换成一次明确批准的批量清理** → 同一批删除在批准后正常完成 ⟹ 确认是
   宿主安全机制按设计工作，不是缺陷。

**定性之后正确做的事：这条消息是宿主在等你授权，不是让你绕的障碍。**

- **停手，走宿主的确认/批准机制**：遇到 `SAFE_DELETE_BULK_CONFIRM_REQUIRED` 即中断当前
  删除序列，把要删的内容（路径、数量、来源）说明给用户/宿主，等一次明确的批准后继续。
- **删除只对已确认的项目自有临时路径进行**：构建产物、`tempfile` 目录、测试残渣；
  不对来源不明的路径做批量删除。
- **从源头少产生删除**：构建脚本不要「先清再建」——`rmtree(build/bdist.*)` 会一次动上百个
  文件。改成**每次构建用全新 `tempfile.mkdtemp()`**：写进去全是新建，零删除，天然不触发确认。
- **禁止通过规避手段让确认不出现**：不把一次删除拆成多次调用来避开阈值、不重置/回避
  计数器、不静默吞掉确认消息继续删。阈值拦截出现 = 当轮停下请求批准，仅此一条正路。
- 注意：**覆盖同名文件也计入删除**（delete + create 记账），所以「幂等安装」这类操作也会
  触发确认——同样按上面流程请求批准。
