<#
.SYNOPSIS
    下载并安装 wxread（桌面版 / CLI 版 / Agent 版）。
.DESCRIPTION
    读取官网 agent.json 清单，下载对应压缩包，校验 SHA-256，解压到安装目录。
    默认安装 AI Agent 版到 %LOCALAPPDATA%\wxread；不需要管理员权限，不联网上传数据。
.PARAMETER Edition
    desktop（桌面版）、cli（CLI/TUI 版）或 agent（AI Agent 版）。
.PARAMETER InstallDir
    安装目录，默认 %LOCALAPPDATA%\wxread。
.PARAMETER BaseUrl
    站点地址，默认 https://jianghg01.github.io/wxread。
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -Edition agent
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -Edition desktop -InstallDir "D:\Tools\wxread"
#>
param(
    [ValidateSet('desktop', 'cli', 'agent')]
    [string]$Edition = 'agent',
    [string]$InstallDir = '',
    [string]$BaseUrl = 'https://jianghg01.github.io/wxread'
)
$ErrorActionPreference = 'Stop'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }

if (-not $InstallDir) { $InstallDir = Join-Path $env:LOCALAPPDATA 'wxread' }
$BaseUrl = $BaseUrl.TrimEnd('/')
$manifestUrl = "$BaseUrl/agent.json"
Write-Host "读取清单: $manifestUrl"
$web = New-Object System.Net.WebClient
$web.Encoding = [System.Text.Encoding]::UTF8
$manifest = $web.DownloadString($manifestUrl) | ConvertFrom-Json
$item = $manifest.packages.$Edition
if (-not $item) { throw "清单中未找到版本: $Edition" }

$rel = [string]$item.path
if ($rel) {
    $url = "$BaseUrl/" + $rel.TrimStart('/')
} else {
    $url = [string]$item.url
    if ($url -notmatch '^https?://') { $url = "$BaseUrl/" + $url.TrimStart('/') }
}
$expected = ([string]$item.sha256).Trim().ToLower()
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("wxread-" + [Guid]::NewGuid().ToString('N') + ".zip")
Write-Host "下载 $Edition 版: $url"
try {
    $web.DownloadFile($url, $tmp)
    $actual = (Get-FileHash -LiteralPath $tmp -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $expected) {
        throw "SHA-256 校验失败`n期望: $expected`n实际: $actual"
    }
    if (-not (Test-Path -LiteralPath $InstallDir)) {
        New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
    }
    $extract = Join-Path $InstallDir ("_extract_" + [Guid]::NewGuid().ToString('N'))
    Expand-Archive -LiteralPath $tmp -DestinationPath $extract -Force
    $root = $extract
    $dirs = @(Get-ChildItem -LiteralPath $extract -Directory)
    if ($dirs.Count -eq 1 -and -not (Test-Path -LiteralPath (Join-Path $extract 'wxread.exe'))) {
        $root = $dirs[0].FullName
    }
    Get-ChildItem -LiteralPath $root -Force | Copy-Item -Destination $InstallDir -Recurse -Force
    Remove-Item -LiteralPath $extract -Recurse -Force
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
}

$exe = Join-Path $InstallDir 'wxread.exe'
if (-not (Test-Path -LiteralPath $exe)) { throw "安装后未找到 wxread.exe: $exe" }
Write-Host ""
Write-Host "已安装 wxread $($manifest.version) [$Edition] 到: $InstallDir"
Write-Host "SHA-256 已校验: $actual"
if ($Edition -eq 'agent') {
    Write-Host "MCP 配置示例: $(Join-Path $InstallDir 'mcp-config.example.json')"
    Write-Host "把下面片段合并到 MCP 客户端配置（mcpServers）："
    Write-Host ("{`"mcpServers`":{`"wxread`":{`"command`":`"" + $exe.Replace('\', '\\') + "`",`"args`":[`"mcp`"]}}}")
    Write-Host "下一步: 保持电脑版微信已登录运行，执行 `"$exe init`" 初始化密钥。"
} else {
    Write-Host "下一步: 保持电脑版微信已登录运行，执行 `"$exe init`" 初始化密钥，然后运行 `"$exe`" 打开界面。"
}
