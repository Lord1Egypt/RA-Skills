param([string]$Action='status',[string]$First,[string]$Second)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$version='v5.0.1'
$cpu=if($env:PROCESSOR_ARCHITEW6432){$env:PROCESSOR_ARCHITEW6432}else{$env:PROCESSOR_ARCHITECTURE}
if($cpu -notin 'AMD64','ARM64'){throw "Unsupported CPU: $cpu"}
$key='windows-'+$cpu.ToLowerInvariant()
$row=@(Get-Content -LiteralPath "$PSScriptRoot\pant.lock" | Where-Object { $_.StartsWith("$key ") })
if($row.Count -ne 1){throw 'Invalid pant.lock'}
$os,$archiveHash,$exeHash,$entry=$row[0].Trim().Split(' ')
if($entry -ne "pant-$version-$key/pant.exe"){throw 'Unexpected archive path'}
$base=if($env:BAIDU_SKILL_CACHE){$env:BAIDU_SKILL_CACHE}else{"$env:LOCALAPPDATA\baidu-netdisk-skill"}
$cache=Join-Path $base "$version\$key"
$bin=Join-Path $cache 'pant.exe'
function Test-PantDigest($file,$expected){
  (Test-Path -LiteralPath $file -PathType Leaf) -and ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -eq $expected)
}
$found=Get-Command pant.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if($found -and (Test-PantDigest $found.Source $exeHash)){
  $bin=$found.Source
}elseif(!(Test-Path -LiteralPath $bin)){
  $stage=Join-Path $cache ([guid]::NewGuid().ToString())
  [void][IO.Directory]::CreateDirectory($stage)
  $zip=Join-Path $stage 'pant.zip'
  $candidate=Join-Path $stage 'pant.exe'
  try{
    [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
    $url="https://github.com/qwerprog/pan-tools/releases/download/$version/pant-$version-$key.zip"
    $ProgressPreference='SilentlyContinue'
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $zip -TimeoutSec 180
    if(!(Test-PantDigest $zip $archiveHash)){throw 'Archive SHA-256 mismatch'}
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $handle=[IO.Compression.ZipFile]::OpenRead($zip)
    try{[IO.Compression.ZipFileExtensions]::ExtractToFile($handle.GetEntry($entry),$candidate)}
    finally{$handle.Dispose()}
    if(!(Test-PantDigest $candidate $exeHash)){throw 'Executable SHA-256 mismatch'}
    try{[IO.File]::Move($candidate,$bin)}catch{if(!(Test-PantDigest $bin $exeHash)){throw}}
  }finally{
    foreach($file in @($candidate,$zip)){if(Test-Path -LiteralPath $file){Remove-Item -LiteralPath $file}}
    [IO.Directory]::Delete($stage)
  }
}
if(!(Test-PantDigest $bin $exeHash)){throw "Invalid cached pant: $bin"}
if($args.Count){throw 'Unexpected extra arguments'}
if($Action -in 'ls','meta','mkdir','download' -and $First -notlike '/*'){throw 'Expected /remote/path'}
switch($Action){
  install { & $bin --version }
  status { & $bin quota }
  login {
    if($env:BAIDU_SKILL_TERMINAL -eq '1'){
      & $bin login -qr
      exit $LASTEXITCODE
    }
    $config=if($env:PANT_CONFIG_DIR){$env:PANT_CONFIG_DIR}else{"$env:APPDATA\pan-tools"}
    $qr=Join-Path $config 'qrcode.png'
    $start=(Get-Date).AddSeconds(-1)
    $proc=Start-Process -FilePath $bin -ArgumentList 'login -qr' -PassThru -WindowStyle Hidden
    while(!$proc.HasExited){
      if((Test-Path -LiteralPath $qr) -and (Get-Item -LiteralPath $qr).LastWriteTime -ge $start){
        Add-Type -AssemblyName System.Windows.Forms,System.Drawing
        $stream=[IO.MemoryStream]::new([IO.File]::ReadAllBytes($qr))
        $image=[Drawing.Image]::FromStream($stream)
        $form=New-Object Windows.Forms.Form
        $form.Text='Baidu Netdisk - Scan QR'
        $form.ClientSize=[Drawing.Size]::new(520,520)
        $form.StartPosition='CenterScreen'
        $form.BackColor='White'
        $form.Add_Paint({
          param($sender,$eventArgs)
          $eventArgs.Graphics.InterpolationMode='NearestNeighbor'
          $eventArgs.Graphics.PixelOffsetMode='Half'
          $eventArgs.Graphics.DrawImage($image,40,40,440,440)
        })
        $timer=New-Object Windows.Forms.Timer
        $timer.Interval=500
        $timer.Add_Tick({if($proc.HasExited -or !(Test-Path -LiteralPath $qr)){$form.Close()}})
        try{$timer.Start(); [void]$form.ShowDialog()}
        finally{$timer.Dispose(); $form.Dispose(); $image.Dispose(); $stream.Dispose()}
        break
      }
      Start-Sleep -Milliseconds 300
    }
    $proc.WaitForExit()
    if($proc.ExitCode){throw 'QR login failed. Check network or retry in an interactive terminal.'}
    & $bin quota
  }
  upload {
    if($Second -notlike '/*' -or !(Test-Path -LiteralPath $First -PathType Leaf)){throw 'upload LOCAL_FILE /REMOTE_DIR'}
    $local=(Get-Item -LiteralPath $First).FullName
    & $bin upload --policy skip $local $Second
  }
  download {
    if(!$Second -or ![IO.Path]::IsPathRooted($Second)){throw 'download /REMOTE_FILE NEW_LOCAL_DIR'}
    $null=New-Item -ItemType Directory -Path $Second
    & $bin download --saveto $Second $First
  }
  {$_ -in 'ls','meta','mkdir'} { & $bin $Action $First }
  default {throw 'Expected install, status, login, ls, meta, mkdir, upload or download'}
}
exit $LASTEXITCODE
