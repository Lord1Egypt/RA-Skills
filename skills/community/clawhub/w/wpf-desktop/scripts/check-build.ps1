param(
    [Parameter(Mandatory, Position=0)][string]$Project,
    [switch]$Profiles,
    [switch]$Template,
    [switch]$Mtp,
    [ValidateSet('10','11')][string]$Channel = '10'
)

$ErrorActionPreference = 'Stop'
$file = Get-Item -LiteralPath $Project
if ($file.Extension -ne '.csproj' -or $file.PSIsContainer) { throw 'Expected an application .csproj' }
$sdk = dotnet --version
$sdkPattern = '^' + $Channel + '\.0\.\d{3,}$'
$tfmPattern = '^net' + $Channel + '\.0-windows(?:\d+(?:\.\d+)*)?$'
if ($LASTEXITCODE -or $sdk -notmatch $sdkPattern) { throw "Expected stable .NET ${Channel} SDK, got $sdk" }
if ($Template -or $Mtp) {
    $dir = Get-Item -LiteralPath .
    while ($dir -and !(Test-Path -LiteralPath (Join-Path $dir.FullName 'global.json'))) { $dir = $dir.Parent }
    if (!$dir) { throw 'No global.json in build scope' }
    $config = Get-Content -Raw -LiteralPath (Join-Path $dir.FullName 'global.json') | ConvertFrom-Json
    if ($Mtp -and $config.test.runner -ne 'Microsoft.Testing.Platform') { throw 'Expected Microsoft.Testing.Platform' }
    if ($Template -and ($config.sdk.version -notmatch $sdkPattern -or
        $config.sdk.rollForward -notin 'disable','patch','feature','minor','major','latestPatch','latestFeature','latestMinor','latestMajor' -or
        $config.sdk.allowPrerelease -isnot [bool] -or $config.sdk.allowPrerelease)) {
        throw "Expected full stable SDK ${Channel}.0.x, rollForward and allowPrerelease=false in global.json"
    }
}

function Read-BuildProperties([string]$Profile) {
    $options = @('-p:Configuration=Release', '-getProperty:UseWPF,TargetFramework,RuntimeIdentifier,RuntimeIdentifiers,SelfContained,PublishDir,PublishSingleFile,EnableCompressionInSingleFile,PublishTrimmed,PublishAot,ApplicationIcon,ApplicationManifest')
    if ($Profile) { $options += "-p:PublishProfile=$Profile" }
    $output = dotnet msbuild $file.FullName @options
    if ($LASTEXITCODE) { throw "MSBuild evaluation failed for $Profile" }
    $properties = (ConvertFrom-Json -InputObject ($output -join "`n")).Properties
    if ($properties.UseWPF -ne 'true' -or $properties.TargetFramework -notmatch $tfmPattern) {
        throw "Expected UseWPF=true and net${Channel}.0-windows for $Profile, got $($properties.UseWPF) and $($properties.TargetFramework)"
    }
    if ($properties.PublishTrimmed -eq 'true' -or $properties.PublishAot -eq 'true') { throw "Unsupported WPF trimming or NativeAOT in $Profile" }
    if ($properties.EnableCompressionInSingleFile -eq 'true' -and
        ($properties.PublishSingleFile -ne 'true' -or $properties.SelfContained -ne 'true')) {
        throw "Compression requires a self-contained single file in $Profile"
    }
    return $properties
}

$base = Read-BuildProperties ''
if ($Template) {
    if ($base.RuntimeIdentifier -or $base.RuntimeIdentifiers -or $base.SelfContained -eq 'true' -or $base.PublishSingleFile -eq 'true') {
        throw 'Keep publish properties in profiles'
    }
    foreach ($key in 'ApplicationIcon','ApplicationManifest') {
        if (!$base.$key -or ![IO.File]::Exists([IO.Path]::GetFullPath($base.$key, $file.DirectoryName))) {
            throw "Missing $key"
        }
    }
    & (Join-Path $PSScriptRoot 'check-manifest.ps1') ([IO.Path]::GetFullPath($base.ApplicationManifest, $file.DirectoryName))
    if ($LASTEXITCODE) { throw 'Manifest check failed' }
}
Write-Output "SDK $sdk, WPF $($base.TargetFramework)"
if ($Profiles) {
    $destinations = @{}
    foreach ($rid in 'win-x64', 'win-arm64') {
        foreach ($suffix in '', "-needs-dotnet$Channel") {
            $profile = $rid + $suffix
            $source = Join-Path $file.DirectoryName "Properties/PublishProfiles/$profile.pubxml"
            if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Missing $source" }
            $props = Read-BuildProperties $profile
            if ($props.TargetFramework -ne $base.TargetFramework) { throw "$profile changed target framework" }
            if ($Template -and $props.PublishSingleFile -ne 'true') { throw "$profile must publish a single file" }
            $selfContained = ($suffix -eq '').ToString()
            if ($props.RuntimeIdentifier -ne $rid -or $props.SelfContained -ne $selfContained) {
                throw "$profile requires RuntimeIdentifier=$rid and SelfContained=$selfContained"
            }
            if (-not $props.PublishDir) { throw "Missing PublishDir for $profile" }
            $directory = [IO.Path]::TrimEndingDirectorySeparator([IO.Path]::GetFullPath($props.PublishDir, $file.DirectoryName))
            if ($destinations.ContainsKey($directory)) { throw "$profile and $($destinations[$directory]) share PublishDir $directory" }
            $destinations[$directory] = $profile
            Write-Output "$profile -> $directory"
        }
    }
}
