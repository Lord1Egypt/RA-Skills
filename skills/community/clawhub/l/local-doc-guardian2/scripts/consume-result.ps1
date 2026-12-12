param(
    [Parameter(Mandatory = $true)]
    [string]$ResultJson
)

$ErrorActionPreference = "Stop"
$result = Get-Content -Raw -LiteralPath $ResultJson | ConvertFrom-Json
if ($null -ne $result.ok -and -not $result.ok) { throw "扫描结果不是成功响应" }
if (-not $result.risk.level -or $null -eq $result.risk.total) { throw "缺少风险契约字段" }
if (-not $result.input.sha256) { throw "缺少源文件 SHA-256" }

$action = switch ($result.risk.level) {
    "high" { "BLOCK_EXTERNAL_SEND"; break }
    "medium" { "REQUIRE_HUMAN_REVIEW"; break }
    default { "ALLOW_AFTER_REVIEW" }
}

[ordered]@{
    consumer = "local-doc-guardian-downstream-review"
    action = $action
    risk_level = $result.risk.level
    finding_count = $result.risk.total
    recommended_action = $result.risk.recommended_action
    report_markdown = $result.report_markdown
    redacted_output = $result.redacted_output
    source_sha256 = $result.input.sha256
    redacted_sha256 = $result.redacted_sha256
    source_unchanged = $result.source_unchanged
} | ConvertTo-Json -Depth 5
