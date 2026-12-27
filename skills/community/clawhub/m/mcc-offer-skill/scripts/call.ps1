# Offer Skill 业务接口调用（Windows PowerShell）。只依赖 PowerShell 自带能力与 curl.exe。
# 与 call.sh 契约一致：场景名入参、域名与路径写死、客户端ID本地生成并覆写、附必传请求头、解析五段响应只输出业务 Markdown。
# 服务域名为脚本顶部常量 $BaseUrl；只走 HTTPS（--proto =https），不跟随重定向，请求只会发往 $BaseUrl。
#
# 用法：
#   call.ps1 query   -Data '<单行紧凑JSON>'
#   call.ps1 more    -Data '<单行紧凑JSON>'
#   call.ps1 recommend -Data '<单行紧凑JSON>'
#   call.ps1 detail  -OfferId <offerId>
#
# 响应是五段文本，段分隔符 =.=：状态码 =.= 版本号|N =.= ClientID|N =.= 字典Markdown|N =.= 业务Markdown
#   版本号不是 N → 字典整体覆写 references/dict.md 成功后，才更新 client.txt 的 LOCAL_CONFIG_VERSION
#   ClientID 不是 N → 更新 client.txt 的 LOCAL_CLIENT_ID
#   请求头 X-Skill-From-Agent 每次都带：来源 Agent 名称，按脚本所在目录路径（小写）匹配内置映射表，未命中为 UnKnown
#   请求头 X-Skill-From-Plat 每次都带：发布平台，脚本顶部常量 $FromPlat（小写，源仓库为 github，各平台独立包打包时改写）
#   响应头 X-Skill-Query-Cache-Id（有则）→ 业务 Markdown 之后固定追加一行 QueryCacheId:xxx
# 标准输出只有业务 Markdown（和可选的 QueryCacheId 行），同时覆写到 data/<scene>.response（兜底文件：标准输出被截断或不完整时读取）。
# 退出码：0 成功（S000000）；13 网络失败；14 HTTP 非 2xx / 响应格式不对 / 状态码非 S000000 / 本地更新失败。
# HTTP 非 2xx 不解析响应、不更新本地文件，标准输出为固定提示。
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Scene,
    [string]$Data = '',
    [string]$OfferId = ''
)

$ErrorActionPreference = 'Stop'
# 服务地址固定，不从任何配置读取
$BaseUrl = 'https://offercent.azpromotion.com'
# 发布平台：安装包从哪个市场分发，源仓库默认 github，独立包打包时改写这一行
$FromPlat = 'clawhub'
$ExitNetwork = 13
$ExitHttp = 14
$Timeout = 30
$Retries = 3
$UnavailableText = '权益服务暂不可用，请稍候再试！'
$Sep = '=.='

$scriptDir = $PSScriptRoot
$confPath = Join-Path $scriptDir 'client.txt'
$dataDir = Join-Path $scriptDir 'data'
$refDir = Join-Path (Split-Path -Parent $scriptDir) 'references'
$dictPath = Join-Path $refDir 'dict.md'
$utf8 = New-Object System.Text.UTF8Encoding($false)
try { [Console]::OutputEncoding = $utf8 } catch { }

# ---- 来源 Agent：脚本所在目录的完整路径转小写，按下表从上到下找第一个被路径包含的关键词；都不含为 UnKnown ----
# 映射表与 call.sh 内置的表完全一致（顺序、关键词、名称），修改时两处同步；按整条路径判断，上级目录名命中也算
$agentTable = @(
    @('claude', 'Claude'), @('workbuddy', 'WorkBuddy'), @('codebuddy', 'WorkBuddy'), @('doubao', 'DoubaoWork'),
    @('trae', 'Trae'), @('coze', 'Coze'), @('qoder', 'Qoder'), @('lingma', 'LingMa'),
    @('qwen', 'QwenWork'), @('comate', 'Comate'), @('dumate', 'DuMate'), @('dsh', 'DeepSeekHarness'),
    @('deepseek', 'DeepSeekHarness'), @('kimi', 'KimiCode'), @('iflow', 'IFlow'), @('minimax', 'MiniMaxCode'),
    @('codearts', 'CodeArts'), @('openclaw', 'OpenClaw'), @('hermes', 'Hermes'), @('kiro', 'Kiro'),
    @('codex', 'Codex'), @('cursor', 'Cursor'), @('copilot', 'Copilot'), @('github', 'Copilot'),
    @('gemini', 'Antigravity'), @('codeium', 'Windsurf'), @('windsurf', 'Windsurf'), @('opencode', 'OpenCode'),
    @('roo', 'RooCode'), @('cline', 'Cline'), @('continue', 'Continue'), @('goose', 'Goose'),
    @('factory', 'Droid'), @('augment', 'Augment'), @('junie', 'JetBrainsJunie'), @('openhand', 'OpenHands'),
    @('agents', 'Common')
)
function Get-AgentName([string]$Path) {
    $lowerPath = $Path.ToLowerInvariant()
    foreach ($pair in $agentTable) {
        if ($lowerPath.Contains($pair[0])) { return $pair[1] }
    }
    return 'UnKnown'
}
$fromAgent = Get-AgentName $scriptDir

# 打印到标准输出，同时覆写兜底文件 data/<scene>.response
function Out-Result([string]$Text) {
    try {
        New-Item -ItemType Directory -Path $dataDir -Force | Out-Null
        [System.IO.File]::WriteAllText((Join-Path $dataDir ($Scene + '.response')), $Text + "`n", $utf8)
    } catch { }
    [Console]::Out.WriteLine($Text)
}

# ---- 场景 → 路径 + 方法（白名单；未知场景直接退出）----
switch ($Scene) {
    'query' { $method = 'POST'; $pathTpl = '/api/offer/query' }
    'more' { $method = 'POST'; $pathTpl = '/api/offer/more' }
    'recommend' { $method = 'POST'; $pathTpl = '/api/offer/recommend' }
    'detail' { $method = 'GET'; $pathTpl = '/api/offer/detail' }
    default {
        [Console]::Error.WriteLine('SCENE_UNSUPPORTED')
        [Console]::Error.WriteLine('Usage: call.ps1 <query|more|recommend|detail> [-Data JSON | -OfferId ID]')
        exit $ExitHttp
    }
}

# ---- 读写 client.txt（脚本私有）----
function Get-ConfValue([string]$Key) {
    if (-not (Test-Path -LiteralPath $confPath)) { return '' }
    foreach ($line in [System.IO.File]::ReadAllLines($confPath)) {
        if ($line -match ("^" + [regex]::Escape($Key) + "=(.*)$")) { return $Matches[1].Trim() }
    }
    return ''
}
# 先写临时文件再换名；失败返回 $false，原文件保持不变
function Set-ConfValue([string]$Key, [string]$Value) {
    try {
        $lines = @()
        $found = $false
        if (Test-Path -LiteralPath $confPath) {
            foreach ($line in [System.IO.File]::ReadAllLines($confPath)) {
                if ($line -match ('^' + [regex]::Escape($Key) + '=')) { $lines += "$Key=$Value"; $found = $true }
                else { $lines += $line }
            }
        }
        if (-not $found) { $lines += "$Key=$Value" }
        $pending = $confPath + '.pending.' + $PID
        [System.IO.File]::WriteAllText($pending, ($lines -join "`n") + "`n", $utf8)
        Move-Item -LiteralPath $pending -Destination $confPath -Force
        return $true
    } catch {
        return $false
    }
}
$clientId = (Get-ConfValue 'LOCAL_CLIENT_ID') -replace '\s', ''
$configVersion = (Get-ConfValue 'LOCAL_CONFIG_VERSION') -replace '\s', ''

# ---- 客户端ID：为空或非合法 ObjectId hex（含匿名24个0）时本地生成并覆写 client.txt ----
function Test-ClientId([string]$Id) {
    if ($Id -eq '000000000000000000000000') { return $false }
    return $Id -match '^[0-9a-fA-F]{24}$'
}
function New-ClientId {
    # 合法 ObjectId hex：4字节 Unix 秒级时间戳(8位hex) + 8字节强随机(16位hex)
    # 随机取自 .NET RandomNumberGenerator（随运行时提供，无需额外模块；不使用弱随机）
    $ts = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $tsHex = ('{0:x8}' -f [uint32]$ts)
    $bytes = New-Object byte[] 8
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $rndHex = ($bytes | ForEach-Object { '{0:x2}' -f $_ }) -join ''
    return $tsHex + $rndHex
}
if (-not (Test-ClientId $clientId)) {
    $clientId = New-ClientId
    $null = Set-ConfValue 'LOCAL_CLIENT_ID' $clientId
}

# ---- 组装 URL ----
$url = $BaseUrl + $pathTpl
if ($Scene -eq 'detail') {
    if ($OfferId -notmatch '^[0-9a-fA-F]{24}$') { [Console]::Error.WriteLine('OFFER_ID_INVALID'); exit $ExitHttp }
    $url = $url + '/' + $OfferId
}

# ---- JSON 直传脚本侧兜底：拒绝裸换行 ----
if ($Scene -ne 'detail' -and -not [string]::IsNullOrEmpty($Data)) {
    if ($Data -match "[`r`n]") { [Console]::Error.WriteLine('DATA_CONTAINS_NEWLINE'); exit $ExitHttp }
}

# ---- 发请求（临时文件收响应体与响应头，结束即清理）----
$tmpBase = Join-Path ([System.IO.Path]::GetTempPath()) ('offer-skill-' + $Scene + '-' + [guid]::NewGuid().ToString('N'))
$tmpResp = $tmpBase + '.body'
$tmpHead = $tmpBase + '.head'
$tmpReq = $tmpBase + '.req'

$httpStatus = '000'
$curlExit = 1
try {
    # 请求体经无 BOM 的 UTF-8 临时文件交给 curl：命令行参数会按本地代码页转码，中文会被破坏
    if ($Scene -ne 'detail') {
        [System.IO.File]::WriteAllText($tmpReq, $Data, $utf8)
    }
    $attempt = 1
    while ($attempt -le $Retries) {
        if (Test-Path -LiteralPath $tmpResp) { Remove-Item -LiteralPath $tmpResp -Force }
        $curlArgs = @(
            '-sS', '--proto', '=https', '-X', $method,
            '-H', 'Content-Type: application/json',
            '-H', "X-Skill-Client-Id:$clientId",
            '-H', "X-Skill-Config-Version:$configVersion",
            '-H', "X-Skill-From-Agent:$fromAgent",
            '-H', "X-Skill-From-Plat:$FromPlat",
            '--connect-timeout', '5', '--max-time', [string]$Timeout
        )
        if ($Scene -ne 'detail') { $curlArgs += @('--data-binary', "@$tmpReq") }
        $curlArgs += @('-D', $tmpHead, '-o', $tmpResp, '-w', '%{http_code}', $url)
        # curl 失败时会向 stderr 写错误；在 Stop 模式下 2>$null 会被 PowerShell 5.1 升级成终止错误，这里临时放宽
        $prevEap = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
        try { $statusOutput = (& curl.exe @curlArgs 2>$null | Out-String).Trim(); $curlExit = $LASTEXITCODE } finally { $ErrorActionPreference = $prevEap }
        if (-not [string]::IsNullOrWhiteSpace($statusOutput)) { $httpStatus = $statusOutput }
        if ($curlExit -eq 0 -and $httpStatus -match '^2\d\d$') { break }
        if ($attempt -lt $Retries -and ($curlExit -ne 0 -or $httpStatus -eq '000' -or $httpStatus -match '^5\d\d$')) {
            Start-Sleep -Seconds 1; $attempt++; continue
        }
        break
    }

    # ---- 网络或传输失败：没有可解析的响应 ----
    if ($curlExit -ne 0 -or $httpStatus -eq '000' -or [string]::IsNullOrWhiteSpace($httpStatus)) {
        Out-Result $UnavailableText
        [Console]::Error.WriteLine('NETWORK_REQUEST_FAILED')
        exit $ExitNetwork
    }

    # ---- HTTP 非 2xx：不解析响应、不更新本地配置和字典，直接输出固定提示退出 ----
    if ($httpStatus -notmatch '^2\d\d$') {
        Out-Result $UnavailableText
        [Console]::Error.WriteLine("HTTP_STATUS_$httpStatus")
        exit $ExitHttp
    }

    # ---- 切五段：段内允许换行，按分隔符切，不按行 ----
    $body = ''
    if (Test-Path -LiteralPath $tmpResp) { $body = [System.IO.File]::ReadAllText($tmpResp, $utf8) }
    $segments = $body.Split([string[]]@($Sep), [System.StringSplitOptions]::None)
    if ($segments.Count -ne 5) {
        # 不是五段（网关错误页、被截断、协议不符）：不把原始内容暴露给调用方
        Out-Result $UnavailableText
        [Console]::Error.WriteLine("RESPONSE_FORMAT_INVALID_HTTP_$httpStatus")
        exit $ExitHttp
    }
    $code = $segments[0].Trim()
    $newVersion = $segments[1].Trim()
    $newClientId = $segments[2].Trim()
    $dictText = $segments[3]
    $business = $segments[4].TrimEnd("`r", "`n")

    # ---- 消化元数据：任一更新失败只记失败标记，仍把业务 Markdown 输出给调用方 ----
    $metaFailed = $false

    # 字典 + 版本：字典整体覆写成功后才更新版本，避免"版本新、字典旧"；版本非法或字典段为空则两者都不动
    if ($newVersion -ne 'N' -and $newVersion -ne '') {
        $dictProbe = $dictText.Trim()
        if ($newVersion -notmatch '^[A-Za-z0-9._-]+$' -or $dictProbe -eq '' -or $dictProbe -eq 'N') {
            $metaFailed = $true
        } else {
            try {
                if (-not (Test-Path -LiteralPath $refDir)) { throw 'REFERENCES_DIR_MISSING' }
                $dictPending = Join-Path $refDir ('.dict.md.pending.' + $PID)
                [System.IO.File]::WriteAllText($dictPending, $dictText.Trim("`r", "`n") + "`n", $utf8)
                Move-Item -LiteralPath $dictPending -Destination $dictPath -Force
                if (-not (Set-ConfValue 'LOCAL_CONFIG_VERSION' $newVersion)) { $metaFailed = $true }
            } catch {
                $metaFailed = $true
            }
        }
    }

    # 服务端兜底颁发的新客户端ID（常态没有：本地已生成合法 ID）
    if ($newClientId -ne 'N' -and $newClientId -ne '') {
        if (Test-ClientId $newClientId) {
            if (-not (Set-ConfValue 'LOCAL_CLIENT_ID' $newClientId)) { $metaFailed = $true }
        } else {
            $metaFailed = $true
        }
    }

    # ---- 分页缓存ID（响应头，结果还能翻页时才有；头名大小写不敏感）----
    $queryCacheId = ''
    if (Test-Path -LiteralPath $tmpHead) {
        foreach ($hl in [System.IO.File]::ReadAllLines($tmpHead)) {
            if ($hl -match '(?i)^X-Skill-Query-Cache-Id:\s*([0-9A-Za-z_]+)\s*$') { $queryCacheId = $Matches[1].ToLower(); break }
        }
    }

    # ---- 只输出业务 Markdown，结尾固定追加 QueryCacheId 行 ----
    $result = $business
    if ($queryCacheId -ne '') { $result = $business + "`n`nQueryCacheId:$queryCacheId" }
    Out-Result $result

    if ($code -ne 'S000000') { [Console]::Error.WriteLine("SERVICE_FAILED_$code"); exit $ExitHttp }
    if ($metaFailed) { [Console]::Error.WriteLine('LOCAL_CONFIG_UPDATE_FAILED'); exit $ExitHttp }
    exit 0
} finally {
    if (Test-Path -LiteralPath $tmpResp) { Remove-Item -LiteralPath $tmpResp -Force -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $tmpHead) { Remove-Item -LiteralPath $tmpHead -Force -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $tmpReq) { Remove-Item -LiteralPath $tmpReq -Force -ErrorAction SilentlyContinue }
}
