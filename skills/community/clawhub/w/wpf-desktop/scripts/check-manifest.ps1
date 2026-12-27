param([Parameter(Mandatory, Position=0)][string]$Path)

$ErrorActionPreference = 'Stop'
try {
    $file = Get-Item -LiteralPath $Path
    $manifest = [xml]::new()
    $reader = [System.Xml.XmlReader]::Create($file.FullName, [System.Xml.XmlReaderSettings]::new())
    try { $manifest.Load($reader) } finally { $reader.Dispose() }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 2
}

$ns = [System.Xml.XmlNamespaceManager]::new($manifest.NameTable)
$ns.AddNamespace('asm', 'urn:schemas-microsoft-com:asm.v1')
$ns.AddNamespace('trust', 'urn:schemas-microsoft-com:asm.v2')
$ns.AddNamespace('win', 'urn:schemas-microsoft-com:asm.v3')
$ns.AddNamespace('dpi', 'http://schemas.microsoft.com/SMI/2016/WindowsSettings')
$security = '(/asm:assembly/trust:trustInfo/trust:security | /asm:assembly/win:trustInfo/win:security)'
$execution = $manifest.SelectNodes("$security/win:requestedPrivileges/win:requestedExecutionLevel", $ns)
$dpi = $manifest.SelectNodes('/asm:assembly/win:application/win:windowsSettings/dpi:dpiAwareness', $ns)
$failed = $false
if ($execution.Count -ne 1 -or $execution[0].level -cne 'asInvoker' -or $execution[0].uiAccess -cne 'false') {
    [Console]::Error.WriteLine("${Path}: expected one requestedExecutionLevel with asInvoker and uiAccess=false")
    $failed = $true
}
if ($dpi.Count -ne 1 -or ($dpi[0].InnerText -split ',')[0].Trim() -ine 'PerMonitorV2') {
    [Console]::Error.WriteLine("${Path}: expected PerMonitorV2 first in the 2016 dpiAwareness declaration")
    $failed = $true
}
if ($failed) { exit 1 }
Write-Output "Manifest OK: $Path"
