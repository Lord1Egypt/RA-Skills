param(
    [Parameter(Mandatory, Position=0)][string]$Project,
    [switch]$Profiles,
    [switch]$ReleaseTemplate,
    [string]$Plan,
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
if ($Profiles -or $Plan -or $ReleaseTemplate) {
    if ($Plan -and $ReleaseTemplate) { throw 'Choose the release template or a custom plan' }
    $folder = Join-Path $file.DirectoryName 'Properties/PublishProfiles'
    $sources = @(Get-ChildItem -LiteralPath $folder -File -Filter '*.pubxml')
    if (!$sources.Count) { throw "No publish profiles in $folder" }
    $destinations = @{}
    $expected = @{}
    if ($ReleaseTemplate) {
        foreach ($arch in 'x64','arm64') {
            $expected["win-$arch"] = @{ arch=$arch; selfContained=$true; directory="publish-$arch" }
            $expected["win-$arch-needs-dotnet$Channel"] = @{ arch=$arch; selfContained=$false; directory="publish-$arch-needs-dotnet$Channel" }
        }
    }
    if ($Plan) {
        $spec = Get-Content -LiteralPath $Plan -Raw | ConvertFrom-Json
        foreach ($package in $spec.packages) {
            if (!$package.profile) { continue }
            if ($expected.ContainsKey($package.profile) -or $package.arch -notin 'x64','x86','arm64') {
                throw "Invalid or duplicate profile: $($package.profile)"
            }
            $expected[$package.profile] = $package
        }
        if (!$expected.Count) { throw 'No profile mappings in plan' }
    }
    foreach ($source in $sources) {
        $profile = $source.BaseName
        if ($profile -notmatch '^[\w .-]+$') { throw "Unsupported profile name: $profile" }
        $props = Read-BuildProperties $profile
        if ($props.TargetFramework -ne $base.TargetFramework) { throw "$profile changed target framework" }
        if ($Template -and $props.PublishSingleFile -ne 'true') { throw "$profile must publish a single file" }
        if (!$expected.ContainsKey($profile) -and $profile -match '^win-(x86|x64|arm64)(-needs-dotnet(\d+))?$') {
            $arch = $Matches[1]
            $framework = $Matches[3]
            if ($framework -and $framework -ne $Channel) { throw "$profile requires .NET $framework, expected $Channel" }
            $expected[$profile] = @{ arch=$arch }
            if ($framework) { $expected[$profile].selfContained = $false }
            elseif (Test-Path -LiteralPath (Join-Path $folder "$profile-needs-dotnet$Channel.pubxml")) {
                $expected[$profile].selfContained = $true
            }
        }
        if ($expected.ContainsKey($profile)) {
            $package = $expected[$profile]
            $rid = "win-$($package.arch)"
            if ($props.RuntimeIdentifier -ne $rid) { throw "$profile requires RuntimeIdentifier=$rid" }
            if ($null -ne $package.selfContained -and ($package.selfContained -isnot [bool] -or
                $props.SelfContained -ne $package.selfContained.ToString())) {
                throw "$profile requires SelfContained=$($package.selfContained)"
            }
            if ($ReleaseTemplate -and $package.directory -and [IO.Path]::GetFileName([IO.Path]::TrimEndingDirectorySeparator($props.PublishDir)) -ne $package.directory) {
                throw "$profile requires output directory $($package.directory)"
            }
            $expected.Remove($profile)
        }
        if (-not $props.PublishDir) { throw "Missing PublishDir for $profile" }
        $directory = [IO.Path]::TrimEndingDirectorySeparator([IO.Path]::GetFullPath($props.PublishDir, $file.DirectoryName))
        if ($destinations.ContainsKey($directory)) { throw "$profile and $($destinations[$directory]) share PublishDir $directory" }
        $destinations[$directory] = $profile
        Write-Output "$profile -> $directory"
    }
    if ($expected.Count) { throw "Missing publish profiles: $($expected.Keys -join ', ')" }
}
