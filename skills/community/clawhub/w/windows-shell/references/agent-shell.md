# Windows Agent 命令排错

在工具实际运行命令的环境里检查。优先看第一条错误、实际参数和退出码。桌面终端、后台任务、远程主机可能分别使用不同的 shell、用户和工作目录。

## PowerShell 搜索只返回了部分结果

看到 `rg: … (os error 123)` 时先查报错路径里有没有字面量 `*` 或 `?`。PowerShell 调原生程序时，不能指望它像 Bash 一样展开文件名。把目录作为搜索起点，把匹配规则交给 `rg`。多个目录直接列出，别写 `src/{api,web}`。

```powershell
# 即使打印了匹配行，这条也可能漏掉所有 ts 文件
# rg -n 'needle' README.md 'src/*.ts'

# 递归搜索 src 下的两类文件，README.md 如需搜索则另行指定
rg -n -g '*.ts' -g '*.tsx' -- 'needle' src
$rc = $LASTEXITCODE
if ($rc -eq 1) { Write-Output '无匹配' }
elseif ($rc -ne 0) { throw "rg 执行失败，退出码 $rc。上面的结果可能不完整" }
```

只查目录第一层可加 `--max-depth 1`。只查特定目录时用 `rg -n -g '*.ts' -- 'needle' src/api src/web`。搜索包含正则元字符的原文可加 `-F`。路径中没有通配符时，继续检查非法字符、盘符和引号。

## PowerShell 报 ParserError 或找不到参数 la

先检查工具声明或在 PowerShell 内看 `$PSVersionTable.PSVersion`。终端标签、系统安装的 shell 列表都不能证明这次命令由谁解析。

| Bash 写法 | 在 PowerShell 中 |
|---|---|
| `ls -la` | `Get-ChildItem -Force` |
| `python - <<'PY'` | 短代码用下面的单引号 here-string，长代码写入 UTF-8 文件后执行 |
| `rg x src/{a,b}` | `rg x src/a src/b` |
| `KEY=value tool` | 用工具的环境参数传入，或在独立子进程内设置 `$env:KEY = 'value'` 后执行 |

```powershell
# 5.1 向原生程序传中文要设置 $OutputEncoding，限本次调用
& {
    $OutputEncoding = [Text.UTF8Encoding]::new($false)
    @'
print("中文")
'@ | python -X utf8 -
    if ($LASTEXITCODE -ne 0) { throw "Python 执行失败，退出码 $LASTEXITCODE" }
}
```

起始标记后换行，结束标记顶格。双引号 here-string 会展开 `$变量` 和 `$(表达式)`，传 Python、SQL 或 Bash 原文时优先用单引号。需要 Git Bash 时先确认可执行文件来源，裸 `bash.exe` 可能指向 WSL。

## PowerShell 显示错误，任务仍报成功

- Cmdlet 默认可能报错后继续执行。关键步骤使用 `-ErrorAction Stop`，捕获异常后明确失败或按类别处理。
- 原生程序运行后立即保存 `$LASTEXITCODE`，按该程序的约定判断。后续成功的输出语句可能让外层进程以 0 退出。启动失败时先处理启动异常，旧的退出码不能作证。
- `2>&1` 可能把原生程序的 stderr 包成 `NativeCommandError`。结合退出码与预期产物判断。把 JSON、CSV 交给下游解析时，保留独立的 stderr。
- 外层工具称为 `DONE` 或 `success` 时，再核实子命令的实际退出状态。一个工具调用包含多条命令时，分别检查关键步骤。

## SSH 远端 Bash 出现 `$'\r': command not found`

检查发送端的实际字节。即使文本已经换成 LF，Windows PowerShell 或 Windows 上的 pwsh 把**字符串**通过管道传给原生程序时，仍可能在末尾追加 CRLF。设置 UTF-8 只解决字符编码。

用 Python 读取本地 UTF-8 脚本，统一换行后按字节传给 `ssh`。把示例中的 `host` 换成已核对的 SSH 主机别名。

```python
from pathlib import Path
import subprocess

script = Path("task.sh").read_text(encoding="utf-8-sig")  # 通用换行读取，去掉可选 BOM
if not script.endswith("\n"):
    script += "\n"
subprocess.run(
    ["ssh", "-T", "host", "bash", "-s"],
    input=script.encode("utf-8"), check=True, timeout=60,
)
```

仅对文本脚本做换行转换。二进制数据保持原始字节。远端多步脚本还应自行传播关键步骤的失败状态。

## 启动报命令行过长

遇到 `spawn ENAMETOOLONG`、`os error 206`、`The command line is too long` 时，先拿同一工作目录的一条短命令做对照。只有长命令失败时，改用脚本文件、输入文件或分批参数。Base64 会增加长度。短命令也失败时再检查可执行文件路径、工作目录和单个路径长度。

## 同一命令在终端能用，子进程却找不到

PowerShell 能运行，Node 却报 `spawn ENOENT` 或 `EINVAL` 时，在失败环境执行 `Get-Command git,bash,npm,node -All | Select-Object Name,CommandType,Source`，并检查子进程的 `cwd` 是否有效。PowerShell 找到的可能是别名、函数或 `.ps1`。Node 无 shell 启动时优先用已核实的可执行文件和参数数组。对于 npm，可用 `process.execPath` 配合已核实的 `npm-cli.js` 路径。不要把不可信参数拼进 `shell: true`。

## 映射盘路径返回 False 或拒绝访问

在失败的进程环境里检查身份、盘符和文件元数据。要验证读取权限，还需尝试实际读取。下例的盘符和路径按任务替换。

```powershell
[Security.Principal.WindowsIdentity]::GetCurrent().Name
Get-PSDrive -PSProvider FileSystem | Format-Table Name,Root
Get-Item -LiteralPath 'X:\work\input.csv' -ErrorAction Stop | Format-List FullName,Length
```

`Test-Path` 报拒绝访问时，不能把伴随的 `False` 当成文件不存在。只有确认原共享路径且已有权限时，才用对应 UNC 路径做对照。能列目录不保证能读取、写入或删除。网络位置不可达时先核对共享连接和运行身份。遇到文件占用时先确认持有者和本次任务的关系。不要据此重建空数据、修改 ACL 或关闭沙箱。
