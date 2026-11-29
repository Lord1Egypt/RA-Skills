# Windows 快速开始（SkillHub 轻量包）

这个包**没有预置 `.cmd` 启动器**，原因是平台规则：SkillHub 服务端拒收批处理文件，
`.cmd` 和 `.bat` 都返回「不允许的文件类型」（400）。能力没有缩水——所有命令都能跑，
只是入口换成 Python。想要 `.cmd` 的，第 3 步一条命令就能在本地生成。

## 三步走

**1. 装 Python 3.9+（必须是 64 位）**

从 https://www.python.org/downloads/windows/ 下载安装，安装时勾选
“Add python.exe to PATH”。装完在 cmd 里 `py -3 --version` 能出版本号即可。

**2. 直接跑命令，依赖会自动补齐**

```bat
py -3 scripts\run_cad.py --list
py -3 scripts\run_cad.py cad_scan 图纸.dxf --with-geom --detail-json out.json
```

首次运行会联网把 ezdwg / ezdxf / fonttools / numpy 装进 `vendor\`（约 60 MB），
装完不再联网，第二次起静默。想手动装或重装：

```bat
py -3 scripts\setup_win.py
py -3 scripts\run_cad.py deps_check
```

**3.（可选）在本地生成全部 `.cmd` 快捷方式**

```bat
py -3 tools\gen_windows_launchers.py
```

执行后 `scripts\` 下会出现 73 个 `.cmd`，之后就能按文档里写的方式敲
`scripts\cad_scan.cmd 图纸.dxf`，也支持双击运行。生成器认 `.sh`（完整包）和
`.py`（本轻量包）两种来源，同一份代码在两个包里都能用。

## 为什么 vendor 要按本机重装

`vendor\ezdwg\_core` 是**按平台编译的原生扩展**：macOS 包里是 `.so`，Windows 必须是
本机装的 `.pyd`。把 macOS 的包直接拷过来会报 `ImportError: DLL load failed`——
第 2 步的自动补齐会检测 `.pyd` 是否存在，缺了就按本机重装，不会误判“已安装”。

## 排障顺序

```bat
py -3 scripts\run_cad.py doctor        :: 环境体检（Python、路径、可选后端）
py -3 scripts\run_cad.py deps_check    :: 依赖两列对照：是否随包 / 能否 import
py -3 scripts\run_cad.py demo          :: 跑通内置样例，确认端到端可用
```

生成 `.cmd` 之后，上面三条也可以写成 `scripts\doctor.cmd`、`scripts\deps_check.cmd`、`scripts\demo.cmd`。

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `py` 不是内部或外部命令 | 没装 Python 或没勾 PATH | 重装并勾选 “Add python.exe to PATH” |
| `DLL load failed` | vendor 是别的平台的 | `py -3 scripts\setup_win.py` 重装，或删 `vendor\` 后重跑 |
| pip 装不上（公司网络） | 代理/镜像拦截 | 换网络，或按 `deps_check` 提示手动补齐 |
| 中文输出乱码 | 控制台代码页不是 UTF-8 | 生成的 `.cmd` 已内置 `chcp 65001`；直接跑 py 时先 `chcp 65001` |
