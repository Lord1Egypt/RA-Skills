---
license: MIT
name: silent-toolchain-failure-diagnosis
version: "1.1.2"
description: 诊断「工具明明装了，一跑就静默失败」——子进程 rc≠0 但 stdout/stderr 全空、命令看起来被系统拦了、误判成沙箱/权限/网络问题；也覆盖「命令跑成功了但宿主 shell 不回显输出」（bash 启动脚本挂掉、PowerShell 只回 exit code 0 而 stdout 全空）、「工具报找不到但其实在 IDE 扩展私有目录里（stm32cube bundles / platformio packages / Arduino15）」、以及「长测试跑到一半被宿主批量删除闸门掐死、红的用例与改动无关」。当用户说「gcc/pip/node 跑不了」「找不到编译器/烧录器」「板子连不上、下载不了」「沙箱阻止写盘」「环境不具备所以跳过了」「等有环境再验证」，或你准备把某项验证标记为"待环境"之前，先用本 skill 复核。含 Windows+msys2 的 cc1/PATH DLL 坑与 POSIX 负退出码判别（-9 OOM/−15 超时/−11 SIGSEGV/126 不可执行/127 找不到，macOS dyld 缺失文案）、pip 被墙时的既有解释器挖掘、宿主不回显时「写文件再读」的变通、批量删除闸门（50 个/次工具调用）的定性与授权处理，以及「等环境结论必须复核」的通用判据。只问某个报错时直接给判据；要排查环境时按证据矩阵取证，没换过两条路径不许下「环境不具备」的结论。不用于：有明确报错的编译失败（用 embedded-keil-build）、接线与硬件故障（用 embedded-wiring-diagnosis）、外设配置错误（用 embedded-peripheral-pitfalls）。
display_name: "工具链静默失败诊断"
display_name_en: "Silent Toolchain Failure Diagnosis"
description_zh: "诊断工具装了却静默失败：子进程无输出、命令疑似被拦、编译器在 IDE 私有目录、等环境才验证等场景；含 Windows msys2 PATH/DLL 坑与宿主不回显的变通。"
summary: "诊断工具装了却静默失败：子进程无输出、命令疑似被拦、编译器藏在集成开发环境私有目录、只在特定环境才验证。含 Windows 下的路径与动态库坑，以及宿主不回显时的变通取证。"
description_en: "Diagnose tools that fail silently: empty subprocess output, blocked-looking commands, compilers hidden in IDE-private directories, and deferred 'wait for environment' conclusions."
author: fangcun
agent_created: true
examples_zh:
  - 编译显示成功，但烧进去的还是旧固件
  - bin 文件大小和 map 对不上，像是少了一段
  - 增量编译后行为变了，全量重编又正常
examples_en:
  - Build reports success but the board still runs the old firmware
  - The bin size does not match the map, as if a section is missing
  - Behavior changes after an incremental build, clean rebuild fixes it
---

# 静默工具链失败诊断

## 核心判据：先怀疑结论，再怀疑环境

**凡是要把某项工作标记为「⏳ 待环境 / 环境不具备 / 被沙箱拦住」之前，必须先做本页的复核。**

真实教训（mcu-debug-mcp 项目，连错两次）：

| 曾写下的结论 | 真相 |
|---|---|
| 「沙箱阻止 gcc 子进程写盘」 | gcc 在，只是 msys2 的 `cc1.exe` 需要 `mingw64/bin` 在 PATH 里 |
| 「pip 被封锁，pyserial 装不上」 | pip 确实被墙，但系统另两个 Python 环境**早就装好了 pyserial 3.5** |
| 「未发现 ARM GCC / 这块板子下载不了」 | 整套工具链在 VS Code 扩展的 `%LOCALAPPDATA%\stm32cube\bundles\` 里，不在 PATH |
| 「改了代码导致 9 个测试失败」 | 宿主批量删除闸门掐的进程；单独跑同一个用例 `1 passed` |

四次共性：**报错现象指向 A，真因是最不起眼的 B（PATH / 解释器选择 / 私有目录 / 宿主策略）**。所以复核成本极低、收益极高——往往 5 分钟就能把「待环境」变成「已通过」，而且真跑起来之后**必然**抓出只有真跑才能发现的问题（本次就抓到 7 个真缺陷 + 4 个只有真机才暴露的坑）。

## 按症状进分册

六个症状拆成三册，按现象直接跳。**判断不出是哪一类时，先读分册 A 的第一段**——它给的退出码对照表能一刀切开「崩溃」与「没跑」。

| 你看到的现象 | 读哪册 | 那一册给什么 |
|---|---|---|
| 子进程 rc≠0，但 stdout/stderr 全空 | [A 无输出](references/no-output.md) 前半 | Windows 退出码对照（`0xC0000135` = 缺 DLL）、**POSIX 负退出码 = 被信号杀**（−9 OOM / −15 超时 / −11 段错 / 126 / 127）、macOS `dyld: image not found`、gcc 驱动与后端二分法 |
| 命令「跑成功了」，但拿不到任何输出 | [A 无输出](references/no-output.md) 后半 | 宿主不回显的四种成因、缓冲与编码、管道与重定向丢失、输出被截断 |
| pip/npm 装不上、被墙、超时 | [B 网络与镜像](references/network-and-mirror.md) | 先查别的环境是否已装（最常见）、换源、钉版本、离线下装 |
| 「这环境不支持 / 我做不了」 | [C 环境判断](references/environment-vs-capability.md) 第一节 | 区分「我不熟调用方式」与「环境真没有」，三种证伪动作 |
| 工具装了、也能用，但报 command not found | [C 环境判断](references/environment-vs-capability.md) 第二节 | IDE/扩展自带私有目录（`%LOCALAPPDATA%\stm32cube\bundles\`）、多解释器选择 |
| 长测试/构建跑到一半被掐死 | [C 环境判断](references/environment-vs-capability.md) 第三节 | 宿主批量删除闸门、单例复跑对照法 |

三册都不命中时，回本页「核心判据」重走一遍：**先怀疑结论，再怀疑环境**。

## 结论要给到什么程度（证据矩阵）

这个技能的价值全在「别急着说做不到」。所以「做不到」这个结论本身就是最贵的，必须有对应级别的证据：

| 你要下的结论 | 有效证据（缺一不可） | 不合格的证据 |
|---|---|---|
| 环境不具备 | ① 换过至少两条取证路径（PATH / 私有目录 / 别的解释器）② 每条的结果都记录 ③ 说清哪条排除了 | 一条命令失败就下结论 |
| 工具链不可用 | 驱动层单独跑（`gcc -dumpmachine`）+ 后端单独跑（`gcc -E`）+ 两者结果对比 | 只看到一次编译失败 |
| 装不上 | 确认目标功能在其他环境确实不可用 + 换源后仍失败 + 失败原文 | 一次 pip 超时或 403 |
| 跑一半挂了 | 单独跑同一用例成功 + 批量跑失败 + 两者差异定位到具体闸门 | 「跑到一半没了」 |
| 沙箱/权限拦截 | 拿到具体拒绝文案或退出码 + 用授权方式（不绕过限制）完成的诊断结论 + 受限即停并向宿主/用户请求批准 | 「应该是沙箱」 |

**反过来也成立**：写下「已通过」同样要证据级——真跑过、有输出、数字对得上。没跑过的「应该可以」不许写进交付。

## 交付物模板

诊断完必须做两件事，否则下次还会踩：

1. **把修复固化进项目脚本**（而不是只在本机临时跑通）。例：让项目里的测试入口脚本自己处理 PATH，`Makefile` 加 `MINGW_BIN ?=` 变量。
2. **把坑写进项目文档**：现象 → 真因 → 诊断法 → 修法。README 加一节「Windows 上的 gcc 坑」。

落盘用这个骨架，四段缺一段就算没诊断完：

```markdown
### 现象
rc=1 但 stdout/stderr 都是空的，重跑结果一样；命令行看着正常，就是没有任何报错文本。

### 真因
不是沙箱拦的，也不是网络。子进程起的是 `MINGW` 里的 gcc，缺 `libwinpthread-1.dll`，
Windows 加载器在进程启动阶段就失败，stderr 还没建立所以一个字都拿不到。

### 诊断法
1. `subprocess.run([...], capture_output=True)` 打印 returncode / stdout / stderr 三项
2. 换成 `shell=True` 单条命令重试 —— 有输出说明是启动方式问题，不是程序逻辑问题
3. `where gcc` + `gcc --version` 确认实际命中的是哪一个二进制
4. 用绝对路径起进程，排除 PATH 干扰

### 修法
把 `libwinpthread-1.dll` 所在目录加进 PATH（或直接改用绝对路径调用）；
在 `Makefile` 里设 `MINGW_BIN ?=` 变量固化，后续不再依赖用户环境。
```

## 自查清单

准备标记「待环境」之前，逐条过：

- [ ] 报错现象是「静默失败」吗？→ 查子进程退出码（Windows 换算 `0xC0000xxx`；POSIX 看到负数先换信号名：`-9` 查内存上限、`-15` 查超时，别先改代码）
- [ ] 工具真的没装吗？还是装了但没在 PATH / 调用方式不对？→ `shutil.which` + 常见路径探测
- [ ] **它是不是 IDE / 扩展自带的？**（`%LOCALAPPDATA%\stm32cube\bundles`、`~/.platformio/packages`、
      `%LOCALAPPDATA%\Arduino15\packages`、厂商 IDE 的 `plugins/`）→ 见症状五
- [ ] `which` 探到路径之后，是不是**真的用了绝对路径**去起进程？（探到却用裸名字 = 白找）
- [ ] 是否**驱动能跑、要 fork 后端就崩**？→ 那是 DLL/PATH 问题，不是沙箱
- [ ] 依赖包真的不可得吗？→ 扫本机其它解释器，可能早就装好了
- [ ] 用绝对路径 + 显式 cwd 重试了吗？
- [ ] 拿不到输出时，是不是**宿主 shell 不回显**（exit 0 但 stdout 空）？→ 让它写文件再读，先证明命令真的跑了
- [ ] 长测试跑到一半炸、红的用例又跟改动无关？→ 先单独跑一个红的用例，**排除批量删除闸门**（症状六）
- [ ] 已经写下的「环境不具备」结论，有没有可能是**上一轮的误判**在传播？（本 skill 的核心价值）

## 反面模式（禁止）

- ❌ 看到 rc=1 无输出就断言「沙箱拦截」——**没有证据**。先拿退出码。
- ❌ 把 pip 装不上等同于「功能不可用」——系统里可能早有现成的。
- ❌ `which` 探到工具就以为能用——**探到 ≠ 用得上**：必须真的用绝对路径起进程；
  而且「磁盘上有 exe」与「当前解释器能 import」是两件事，别混着报。
- ❌ 测试跑到一半红了一片就动手改源码——先确认不是**批量删除闸门**掐的进程（症状六）。
  红字指着的断言往往与真因毫不相干。
- ❌ 在验证清单里写「⏳ 待环境」，却不写明**具体缺什么**、**怎么确认**。含糊的待办会永久沉淀。
- ❌ 真跑通之后不复盘——真跑的价值就在于暴露只有真跑才看得见的问题（编译警告、未初始化变量、测试互相踩端口）。

## 版本记录

| 版本 | 日期 | 变更 |
|---|---|---|
| 1.1.2 | 2026-12-16 | 分册 A 的 DLL 修法订正：1.1.1 误改为 `os.add_dll_directory()`——该注册只作用于当前进程、不跨进程继承，修不到 gcc 派生的后端子进程（skillspector 实扫 conf 0.99 指认）；改回 PATH 前置（环境被子进程继承），用 `os.environ \| {"PATH": …}` 单表达式构造，不再整表复制 |
| 1.1.1 | 2026-12-16 | 上架合规改文：批量删除闸门一节由「拆块跑测规避」改为「停手走宿主确认/批准机制 + 删除限已确认的项目自有临时路径 + 禁止拆分调用/重置计数器规避」；证据矩阵「沙箱/权限拦截」行去掉「绕过路径尝试结果」，改为记录拒绝原文 + 授权方式诊断 + 受限即停请求批准；分册 A 的 DLL 修法由复制 `os.environ` 改为 `os.add_dll_directory()`（不再枚举环境变量） |
| 1.1.0 | 2026-12-02 | 六个症状拆 3 个分册（A 无输出 / B 网络与镜像 / C 环境判断），SKILL.md 17.4KB → 10KB 入口，加「按症状进分册」路由与证据矩阵；分册 A 补 POSIX 分支（负退出码=被信号杀：−9 OOM / −15 超时 / −11 段错 / 126 / 127、Linux 缺库不静默、macOS dyld 三种修法、OOM 与超时取证表）；补上架平台字段 |
