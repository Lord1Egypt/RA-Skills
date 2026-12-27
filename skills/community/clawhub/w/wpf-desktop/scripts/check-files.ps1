#Requires -Version 7.4
param(
    [Parameter(Mandatory, Position=0)][ValidateSet('resx','trx','xaml','shots')][string]$Mode,
    [Parameter(Mandatory, Position=1)][string]$Path,
    [string]$Expected,
    [string]$Fallback,
    [string]$Banned,
    [ValidateRange(1,2147483647)][int]$Minimum = 1,
    [switch]$SmokeApp
)
$ErrorActionPreference = 'Stop'
$file = Get-Item -LiteralPath $Path
$names = @($Expected -split ',' | ForEach-Object { $_.Trim() })
if ($Mode -ne 'xaml' -or $Expected) {
    $unique = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($name in $names) {
        if (!$name -or $name -in '.', '..' -or $name -match '[\\/:]' -or !$unique.Add($name)) {
            throw "Supply distinct names in -Expected, got '$name'"
        }
    }
}

function Read-XmlFile([string]$Source) {
    $reader = [Xml.XmlReader]::Create($Source, [Xml.XmlReaderSettings]::new())
    $doc = [Xml.XmlDocument]::new()
    try { $doc.Load($reader) } finally { $reader.Dispose() }
    return $doc
}

function Read-ResourceKeys([string]$Source) {
    $doc = Read-XmlFile $Source
    $keys = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach ($entry in $doc.SelectNodes('/root/data')) {
        $key = $entry.GetAttribute('name')
        if (!$key -or !$keys.Add($key) -or !$entry.SelectSingleNode('value')) {
            throw "${Source}: duplicate, unnamed or missing value for '$key'"
        }
        foreach ($term in $terms) {
            if ($entry.SelectSingleNode('value').InnerText.Contains($term)) {
                throw "${Source}: deprecated term in '$key': $term"
            }
        }
    }
    if (!$keys.Count) { throw "${Source}: no resources" }
    return ,$keys
}

switch ($Mode) {
    resx {
        $terms = @()
        if ($Banned) {
            $terms = @(Get-Content -LiteralPath $Banned -Encoding utf8 | Where-Object { $_.Trim() })
            if (!$terms.Count) { throw 'Empty banned terms list' }
        }
        $base = Read-ResourceKeys $file.FullName
        $variants = @()
        if ($Fallback) {
            $variants = @($Fallback -split ',' | ForEach-Object { $_.Trim() })
            foreach ($variant in $variants) {
                if ($variant -notin $names) { throw "Unknown fallback: $variant" }
            }
        }
        foreach ($name in $names) {
            $culture = [Globalization.CultureInfo]::GetCultureInfo($name)
            $keys = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
            do {
                $source = Join-Path $file.DirectoryName "$($file.BaseName).$($culture.Name).resx"
                if (Test-Path -LiteralPath $source -PathType Leaf) {
                    $keys.UnionWith((Read-ResourceKeys $source))
                } elseif ($name -notin $variants) { throw "Missing $source" }
                $culture = $culture.Parent
            } while ($name -in $variants -and $culture.Name)
            $keys.SymmetricExceptWith($base)
            if ($keys.Count) { throw "${name}: missing or extra keys: $($keys -join ', ')" }
        }
    }
    trx {
        $executed = 0
        foreach ($name in $names) {
            $source = Join-Path $file.FullName $name 'results.trx'
            $doc = Read-XmlFile $source
            $summary = $doc.SelectNodes("/*[local-name()='TestRun']/*[local-name()='ResultSummary']")
            if ($summary.Count -ne 1 -or $summary[0].outcome -notin 'Completed','Passed') { throw "${name}: incomplete test run" }
            $counts = $summary[0].SelectNodes("*[local-name()='Counters']")
            if ($counts.Count -ne 1) { throw "${name}: missing or duplicate counters" }
            $c = $counts[0]
            foreach ($key in 'total','executed','passed','failed') {
                if ($c.GetAttribute($key) -notmatch '^\d+$') { throw "${name}: invalid counter $key" }
            }
            if ([int]$c.executed -lt $Minimum -or [int]$c.passed -ne [int]$c.executed -or [int]$c.total -lt [int]$c.executed) {
                throw "${name}: expected at least $Minimum executed tests, all passing"
            }
            foreach ($key in 'failed','error','timeout','aborted','inconclusive','notRunnable','disconnected','passedButRunAborted') {
                if ($c.HasAttribute($key) -and $c.GetAttribute($key) -notmatch '^0+$') { throw "${name}: $key tests" }
            }
            if ($summary[0].SelectSingleNode(".//*[local-name()='RunInfo' and (@outcome='Error' or @outcome='Failed')]")) {
                throw "${name}: host error"
            }
            $executed += [int]$c.executed
            if ([int]$c.total -gt [int]$c.executed) { Write-Warning "${name}: review skipped tests and reasons" }
        }
        Write-Output "Executed $executed tests across $($names.Count) targets"
    }
    xaml {
        $doc = Read-XmlFile $file.FullName
        $root = $doc.DocumentElement
        if ($SmokeApp -and ($root.LocalName -ne 'Application' -or $root.HasAttribute('StartupUri') -or
            $root.SelectSingleNode("*[local-name()='Application.StartupUri']"))) { throw 'Smoke Application must not auto-open StartupUri' }
        if ($Expected) {
            foreach ($name in $names) {
                $pills = @($doc.SelectNodes("//*[local-name()='Border']") | Where-Object {
                    $_.GetAttribute('Name') -ceq $name -or $_.GetAttribute('Name','http://schemas.microsoft.com/winfx/2006/xaml') -ceq $name
                })
                if ($pills.Count -ne 1) { throw "${name}: expected one named pill Border" }
                $pill = $pills[0]
                foreach ($radius in $pill.GetAttribute('CornerRadius').Split(',')) {
                    $r = [double]::Parse($radius, [Globalization.CultureInfo]::InvariantCulture)
                    if (![double]::IsFinite($r) -or $r -lt 0 -or $r -ge 100) { throw "${name}: invalid pill CornerRadius" }
                }
            }
        } elseif (!$SmokeApp) { throw 'Specify -SmokeApp or -Expected pill names' }
    }
    shots {
        Add-Type -AssemblyName PresentationCore
        $actual = @(Get-ChildItem -LiteralPath $file.FullName -Recurse -File -Filter '*.png' -Force)
        if ($actual.Count -ne $names.Count) { throw 'Unexpected screenshot count' }
        foreach ($name in $names) {
            if ($name -notlike '*.png') { throw "Expected PNG: $name" }
            $stream = [IO.File]::OpenRead((Join-Path $file.FullName $name))
            try {
                $decoder = [Windows.Media.Imaging.PngBitmapDecoder]::new($stream, 'None', 'OnLoad')
                $frame = $decoder.Frames[0]
                if (!$frame.PixelWidth -or !$frame.PixelHeight) { throw "Empty PNG: $name" }
                Write-Output "$name $($frame.PixelWidth)x$($frame.PixelHeight)"
            } finally { $stream.Dispose() }
        }
    }
}
Write-Output "$Mode OK: $Path"
