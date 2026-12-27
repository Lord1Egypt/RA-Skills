import test from 'node:test';
import assert from 'node:assert/strict';
import {spawn, spawnSync} from 'node:child_process';
import {once} from 'node:events';
import {fileURLToPath} from 'node:url';
import {createInterface} from 'node:readline';

const script = fileURLToPath(new URL('../scripts/collect-window.ps1',import.meta.url));
for (const reposition of [true,false]) test('WPF content resize with SizeChanged handler: '+reposition, {skip: process.platform !== 'win32'}, async t => {
  const fixture = `
    $ErrorActionPreference='Stop'
    Add-Type -AssemblyName PresentationFramework
    $w = [Windows.Window]::new()
    $w.Height=130; $w.SizeToContent='Width'; $w.ShowInTaskbar=$false
    $w.Opacity=0
    $w.Add_SourceInitialized({
        if ($w.ShowActivated -and ${reposition ? '$true' : '$false'}) {
            $w.Add_SizeChanged({ if ($null -ne $w.Tag) { $w.Left=$w.Tag } })
        }
    })
    $w.WindowStartupLocation='CenterScreen'
    $panel=[Windows.Controls.StackPanel]::new()
    foreach ($id in 'heading','save') {
        $b=[Windows.Controls.Button]::new()
        $b.Content=$id
        [Windows.Automation.AutomationProperties]::SetAutomationId($b,$id)
        [void]$panel.Children.Add($b)
    }
    $panel.Width=230
    $w.Content=$panel
    [void][Windows.Interop.WindowInteropHelper]::new($w).EnsureHandle()
    $w.ShowActivated=$false
    $reader=[IO.StreamReader]::new([Console]::OpenStandardInput())
    $go=$reader.ReadLineAsync()
    $timer=[Windows.Threading.DispatcherTimer]::new()
    $timer.Interval=[TimeSpan]::FromMilliseconds(100)
    $timer.Add_Tick({
        if (!$go.IsCompleted) { return }
        if ($null -eq $w.Tag) {
            $w.Tag=$w.Left
            $w.Left+=30
            $timer.Interval=[TimeSpan]::FromMilliseconds(800)
        } else {
            $timer.Stop()
            $cleanup.Start()
            $panel.Width+=35
            $w.UpdateLayout()
        }
    })
    $cleanup=[Windows.Threading.DispatcherTimer]::new()
    $cleanup.Interval=[TimeSpan]::FromMilliseconds(100)
    $cleanup.Add_Tick({
        if (!$script:done) { $script:done=$reader.ReadLineAsync() }
        if ($script:done.IsCompleted) { $w.Dispatcher.InvokeShutdown() }
    })
    $timer.Start()
    $w.Add_ContentRendered({ [Console]::WriteLine([Windows.Interop.WindowInteropHelper]::new($w).Handle.ToInt64()) })
    try { $w.Show(); [Windows.Threading.Dispatcher]::Run() } finally { $w.Close() }
  `;
  const host=spawn('powershell.exe',['-NoProfile','-Sta','-EncodedCommand',Buffer.from(fixture,'utf16le').toString('base64')],
    {windowsHide:true,stdio:['pipe','pipe','inherit']});
  t.after(async () => {
    if (host.exitCode !== null) return;
    host.stdin.end();
    const timeout = setTimeout(()=>host.kill(),3000);
    try { await once(host,'exit'); } finally { clearTimeout(timeout); }
  });
  const lines=createInterface({input:host.stdout});
  const [handle]=await once(lines,'line',{signal:AbortSignal.timeout(20000)});
  assert.match(handle,/^\d+$/);
  const run=(...args)=>spawnSync('powershell.exe',['-NoProfile','-Sta','-ExecutionPolicy','Bypass','-File',script,
    '-ProcessId',String(host.pid),'-Hwnd',handle, ...args],{windowsHide:true,encoding:'utf8',timeout:20000});
  if (reposition) {
    const good=run('-ActionId','save','-Json');
    assert.equal(good.status,0,good.stderr);
    const [record]=JSON.parse(good.stdout);
    assert.equal(record.kind,'probe');
    assert.equal(record.observedPid,host.pid);
    assert.equal(record.observedControl,'save');
    const checked=run('-ActionId','save');
    assert.equal(checked.status,0,checked.stderr);
    const bad=run('-ActionId','missing');
    assert.notEqual(bad.status,0);
    assert.match(bad.stderr,/UIA control: missing/);
  }
  const anchor=spawn('powershell.exe',['-NoProfile','-Sta','-ExecutionPolicy','Bypass','-File',script,
    '-ProcessId',String(host.pid),'-Hwnd',handle,'-ActionId','save','-Verbose','-Anchor','TopLeft'],
    {windowsHide:true,timeout:20000});
  let output='', started=false;
  anchor.stdout.on('data',data=>{
    output+=data;
    if(output.includes('Ready for move') && !started) {
      started=true;
      host.stdin.write('go\n');
    }
  });
  anchor.stderr.on('data',data=>{output+=data});
  const [code]=await once(anchor,'close');
  if (reposition) {
    assert.equal(code,0,output);
    assert.match(output,/Checked 2 WPF/);
  } else {
    assert.notEqual(code,0);
    assert.match(output,/reanchoring inside one monitor/);
  }
});
