#Requires -Version 7.4
param(
    [Parameter(Mandatory,Position=0)][ValidateSet('archive','runtime','packages','pill','comparison')][string]$Mode,
    [Parameter(Mandatory,Position=1)][string]$Path,
    [string]$Plan, [string]$Variant = '',
    [string]$Release, [string]$Asset, [string]$Name, [string]$After
)
$ErrorActionPreference = 'Stop'
$file = Get-Item -LiteralPath $Path
if ($file.PSIsContainer) { throw 'Expected input file' }
$check = Join-Path $PSScriptRoot 'check-deployment.mjs'

function Read-Document([string]$Source) {
    $reader = [Xml.XmlReader]::Create($Source,[Xml.XmlReaderSettings]::new())
    $doc = [Xml.XmlDocument]::new()
    try { $doc.Load($reader) } finally { $reader.Dispose() }
    return $doc
}

function Read-Counters([string]$Source) {
    $doc = Read-Document $Source
    $summary = $doc.SelectNodes("/*[local-name()='TestRun']/*[local-name()='ResultSummary']")
    $counts = $doc.SelectNodes("/*[local-name()='TestRun']/*[local-name()='ResultSummary']/*[local-name()='Counters']")
    $tests = @($doc.SelectNodes("/*[local-name()='TestRun']/*[local-name()='Results']/*[local-name()='UnitTestResult']"))
    $machines = @($tests | ForEach-Object { $_.GetAttribute('computerName') } | Sort-Object -Unique)
    if (!$tests.Count -or $machines.Count -ne 1 -or !$machines[0] -or $summary.Count -ne 1 -or
        $counts.Count -ne 1 -or $summary[0].outcome -notin 'Failed','Completed','Passed') { throw 'Incomplete TRX' }
    $failed = @($tests | Where-Object outcome -eq Failed).Count
    $passed = @($tests | Where-Object outcome -eq Passed).Count
    if ($failed + $passed -ne $tests.Count -or $counts[0].executed -ne "$($tests.Count)" -or
        $counts[0].total -ne "$($tests.Count)" -or $counts[0].failed -ne "$failed" -or $counts[0].passed -ne "$passed" -or
        (!$failed -and $summary[0].outcome -eq 'Failed')) { throw 'Incomplete or inconsistent results' }
    $names = @($tests | ForEach-Object { $_.GetAttribute('testName') } | Sort-Object)
    if ($names -contains '') { throw 'Missing test name' }
    return @{machine=$machines[0]; names=$names; count=$tests.Count; failed=$failed}
}

function Test-Record($Record, [switch]$Observation) {
    ConvertTo-Json -InputObject @($Record) -Depth 10 | Set-Content -LiteralPath $report -Encoding utf8NoBOM
    if ($Observation) { node (Join-Path $PSScriptRoot 'check-observations.mjs') $report --require $Record.kind }
    else { node $check trace $report }
    if ($LASTEXITCODE) { throw "Failed $Mode verification" }
}

$report = [IO.Path]::GetTempFileName()
try {
    switch ($Mode) {
        packages {
            foreach ($flag in 'inventory','--vulnerable','--outdated') {
                $filters = @()
                if ($flag -ne 'inventory') { $filters += $flag }
                $output = dotnet list $file.FullName package @filters --no-restore --include-transitive --format json
                if ($LASTEXITCODE -or !$output) { throw "Package query failed $flag" }
                $data = $output -join "`n" | ConvertFrom-Json
                if ($data.projects.Count -ne 1 -or [IO.Path]::GetFullPath($data.projects[0].path) -ne $file.FullName) { throw 'Expected a single project' }
                if ($flag -eq 'inventory') { $inventory = $data.projects[0] }
                elseif (!$data.projects[0].frameworks) {
                    # A clean filtered query can return just the project path.
                    $names = @($inventory.frameworks | ForEach-Object { @{framework=$_.framework} })
                    $data.projects[0] | Add-Member -Force NoteProperty frameworks $names
                }
                $data | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath $report -Encoding utf8NoBOM
                node $check packages $report
                if ($LASTEXITCODE) { throw "Review packages $flag" }
            }
        }
        runtime {
            $config = (Get-Content -LiteralPath $file.FullName -Raw | ConvertFrom-Json).runtimeOptions
            $sdk = dotnet --version
            if ($LASTEXITCODE -or !$sdk -or !$Release) { throw 'Need selected SDK and -Release channel file' }
            foreach ($framework in 'Microsoft.NETCore.App','Microsoft.WindowsDesktop.App') {
                $found = @($config.includedFrameworks | Where-Object name -eq $framework)
                if ($found.Count -ne 1 -or !$found[0].version) { throw "Missing or duplicate self-contained $framework" }
                node $check runtime $Release $sdk $found[0].version
                if ($LASTEXITCODE) { throw "Review $framework or SDK" }
            }
        }
        archive {
            $deps = Get-Content -LiteralPath $file.FullName -Raw | ConvertFrom-Json -AsHashtable
            $spec = if ($Plan) { Get-Content -LiteralPath $Plan -Raw | ConvertFrom-Json }
            $feed = Get-Content -LiteralPath $Release -Raw | ConvertFrom-Json
            if ($file.Name -notmatch '^(.+)\.deps\.json$') { throw 'Expected published .deps.json' }
            $app = $Matches[1]
            if ($Plan -and $spec.executable -ine "$app.exe") { throw 'Release plan targets another application' }
            $keys = @($deps.libraries.Keys | Where-Object { $_.Split('/')[0] -ceq $app -and $deps.libraries[$_].type -eq 'project' })
            if ($keys.Count -ne 1 -or $deps.runtimeTarget.name -notmatch '/win-(x86|x64|arm64)$') { throw 'Ambiguous project or RID' }
            $arch = $Matches[1]
            $zip = Get-Item -LiteralPath $Asset
            $assets = @($feed.assets | Where-Object name -CEQ $zip.Name)
            if ($assets.Count -ne 1 -or $assets[0].digest -notmatch '^sha256:([\da-f]{64})$') { throw 'Missing or ambiguous release digest' }
            $remote = if ($Plan) { $spec.version } else { $feed.tag_name -creplace '^v(?=[0-9])','' }
            $record = @{kind='archive'; local=$keys[0].Split('/')[1]; remote=$remote; tag=$feed.tag_name; app=$app
                arch=$arch; variant=$Variant; asset=$zip.FullName; plan=$spec; sha256=$Matches[1]}
            if ($spec.versionOrder) { $record.versionOrder = $spec.versionOrder }
            Test-Record $record
        }
        pill {
            if (!$Name) { throw 'Supply -Name for the pill Border' }
            $doc = Read-Document $file.FullName
            $nodes = @($doc.SelectNodes("//*[local-name()='Border']") | Where-Object {
                $_.GetAttribute('Name') -ceq $Name -or $_.GetAttribute('Name','http://schemas.microsoft.com/winfx/2006/xaml') -ceq $Name
            })
            if ($nodes.Count -ne 1) { throw 'Expected one Border' }
            $border = $nodes[0]
            $labels = $border.SelectNodes("*[local-name()='TextBlock']")
            if ($labels.Count -ne 1) { throw 'Expected one direct TextBlock' }
            $record = @{kind='pill'; id=$Name; borderAlign=$border.GetAttribute('VerticalAlignment')
                textAlign=$labels[0].GetAttribute('VerticalAlignment')}
            foreach ($field in 'Width','Height','CornerRadius') {
                $value = $border.GetAttribute($field)
                if ($value -notmatch '^\d+(?:\.\d+)?$') { throw "Need literal $field" }
                $record[($field -replace 'Corner','').ToLowerInvariant()] = [double]$value
            }
            Test-Record $record -Observation
        }
        comparison {
            $before = Read-Counters $file.FullName
            $next = Read-Counters (Get-Item -LiteralPath $After).FullName
            if ($before.machine -ne $next.machine -or (Compare-Object $before.names $next.names -CaseSensitive -SyncWindow 0)) {
                throw 'Expected same machine and tests'
            }
            Test-Record @{kind='comparison'; id=$file.Name; environment=$before.machine; before=$before.count
                beforeFailures=$before.failed; after=$next.count; afterFailures=$next.failed} -Observation
            if ($next.failed) { throw 'Failures remain after change' }
        }
    }
} finally { Remove-Item -LiteralPath $report -Force }
