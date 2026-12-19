---
name: garmin-fr235-watchface
description: "DIY佳明235手表表盘 —— 为 Garmin Forerunner 235（CIQ 1.4）编写、编译并侧载自定义 Connect IQ 表盘，也覆盖佳明手表的 USB 数据读取与 PRG 文件结构分析。当用户提出给佳明 FR235 / 235 做表盘、改表盘、把表盘装进手表、侧载 .prg、自制表盘、读佳明手表运动数据、分析 APPS 目录里的 PRG 文件时使用本技能。触发词：佳明表盘、Garmin 235 表盘、DIY表盘、侧载 prg、自制表盘、读手表数据。"
agent_created: true
---

# DIY佳明235手表表盘

## Overview

本技能把"给佳明 Forerunner 235 做一块自定义表盘并装到手表上"的完整链路固化下来：探测 USB 挂载 → 搭建工具链 → 用 Monkey C 写表盘 → 编译签名 → 侧载到手表 → 真机启用与回退。这条链路已在真机上验证可用（2026-12-16）。附带能力：只读解析手表里的 FIT 运动数据、分析 `APPS` 目录里已有 `.prg` 的结构与来源。

关键边界：编译成功只能证明文件正确，渲染效果必须由用户在真机确认。无屏幕环境下不得声称"表盘显示正常"。

## Workflow

按序执行；用户只想做其中一段时，跳到对应步骤即可。

### Step 1 — 探测设备与挂载

1. 确认手表通过 USB 以大容量存储模式挂载。在 Windows 上用 PowerShell 枚举卷（卷标通常为 `GARMIN`，FAT，约 10MB），定位 `X:\GARMIN\APPS`、`ACTIVITY` 等目录。
2. 读 `X:\GARMIN\GarminDevice.xml` 和 `DEVICE.FIT` 确认型号/固件/设备 ID。
3. 若 `APPS` 下已有 `.prg`，可先运行 `scripts/analyze_prg.py` 分析结构（详见 references/prg-and-data.md），判断设备是否接受过侧载。
4. 环境坑：本机 PowerShell 工具通道不回显 stdout——命令输出一律写入文件，再用 Read 工具读取。不要从 Bash 调 `powershell.exe` 或 `Add-Type`（被策略拦截）。详见 references/toolchain.md。

### Step 2 — 搭建工具链（每个新工作区一次）

按 references/toolchain.md 获取并校验：
1. SDK 9.2.0（编译器是跨平台 jar：`sdk/bin/monkeybrains.jar`）。
2. JRE 17（清华 Adoptium 镜像）。
3. 设备定义 `devices.tar.gz`（经 gh-proxy 代理下载），只解压 `./fr235` 到编译器能找到的 Devices 目录。
4. 用 `scripts/gen_key.py` 生成一次签名密钥 `developer_key.der`，后续更新复用同一把。

工具链全部放进一个工作目录 `<root>`（`jre/`、`sdk/`、`home/`、`developer_key.der`），不要污染全局环境。

### Step 3 — 编写表盘

1. 以 `assets/RunnerFace/` 为模板复制到 `<root>/<ProjectName>/`。这是一套已在真机验证通过的 FR235 定稿表盘：铲形斜口针（圆心细、末端粗、斜口，带尾锤），白色实心时针 + 橙色镂空分针，英文星期、日期、电量百分比与电量条，双层刻度、三层中心轴，无步数无心率。源码定稿于 2026-12-16。
2. 按用户需求修改 `source/RunnerFaceView.mc`。严格遵守 references/ciq14-syntax.md 的 CIQ 1.4 语法约束——不要照搬 SDK 里高 API 示例的现代语法。
3. 需要新资源时编辑 `resources/` 下的 strings/drawables；`manifest.xml` 里 `<iq:product id="fr235"/>` 与 `minApiLevel="1.4.0"` 保持不变，除非换设备。
4. 命名/图标：应用显示名在 `resources/strings/strings.xml` 的 `AppName`，启动图标在 `resources/drawables/launcher_icon.svg`。

### Step 4 — 编译

运行 `scripts/compile_prg.ps1`：
```
& .\compile_prg.ps1 -Root <root> -Project <project-dir> -Output <out.prg> -Device fr235
```
脚本会把 APPDATA/user.home 重定向到 `<root>/home`，调用 monkeybrains.jar 编译并输出 SHA256 到日志。
- 若报 `Invalid device id: fr235` → Step 2 的设备定义没放对位置，见 references/toolchain.md。
- 若报语法错 → 对照 references/ciq14-syntax.md 修正。
- 确认日志出现 `BUILD SUCCESSFUL` 且 prg 存在，再进入侧载。

### Step 5 — 侧载到手表

确认手表仍挂载后运行 `scripts/sideload.ps1`：
```
& .\sideload.ps1 -Source <out.prg> -BackupDir <backup-dir> -FileName RUN235.PRG
```
脚本自动备份旧文件、覆盖写入、双向校验 SHA256。若手表未连接会直接报错退出。

### Step 6 — 交付与回退说明（必做）

向用户报告：
1. 编译结果与产物字节数、侧载目标路径、SHA256 校验是否一致。
2. 启用方法：弹出手表 → 手表上 设置 → 表盘 → 选对应名称。
3. 回退方法：删除该 `.prg`，或从备份目录拷回旧文件。
4. 明确不确定项：未在真机验证渲染，请用户确认指针角度、信息是否被指针遮挡；异常则删文件恢复。
5. 附上修改过的源码/产物路径，方便用户后续提样式改动。

## Optional — 读取运动数据

用户要读手表数据时：确保 `fitdecode` 已装（本机 Python venv 见 references/toolchain.md），运行
`python scripts/garmin_read.py <GARMIN_ROOT> <OUTPUT_DIR>`，输出 `garmin_data.json`。
注意 TOTALS（终身累计）与 ACTIVITY（近期明细）是两套数据，详见 references/prg-and-data.md。

## Resources

### scripts/
- `gen_key.py` — 生成 RSA-4096 签名密钥。
- `compile_prg.ps1` — 带设备定义/环境重定向的编译封装。
- `sideload.ps1` — 备份 + 侧载 + SHA256 校验。
- `garmin_read.py` — 只读解析 FIT 运动数据。
- `analyze_prg.py` — 分析已有 PRG 容器结构/字符串。

### references/
- `toolchain.md` — 下载直链、版本号、SHA256、代理、本机环境坑。
- `ciq14-syntax.md` — CIQ 1.4 可用/不可用语法、指针数学、FR235 布局尺寸。
- `prg-and-data.md` — PRG 格式与鉴定、侧载安全、FIT 数据说明。

### assets/
- `RunnerFace/` — 已在真机验证通过的 FR235 定稿表盘工程模板（铲形斜口针 + 英文星期 + 电量，可直接复制修改）。`source/RunnerFaceView.mc` 含最终 `spadeHand()` / `slotPoly()` 实现。
