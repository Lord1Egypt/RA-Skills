import test from 'node:test';
import assert from 'node:assert/strict';
import {spawn, spawnSync} from 'node:child_process';
import {once} from 'node:events';
import {fileURLToPath} from 'node:url';
import {createInterface} from 'node:readline';

const script = fileURLToPath(new URL('../collect-window.ps1',import.meta.url));
test('collect from an isolated WPF window and reject a missing control', {skip: process.platform !== 'win32'}, async t => {
  const fixture = `
    $ErrorActionPreference='Stop'
    Add-Type -AssemblyName PresentationFramework
    $w = [Windows.Window]::new()
    $w.Width=230; $w.Height=130; $w.ShowActivated=$false; $w.ShowInTaskbar=$false
    $w.WindowStartupLocation='CenterScreen'
    $panel=[Windows.Controls.StackPanel]::new()
    foreach ($id in 'heading','save') {
        $b=[Windows.Controls.Button]::new()
        $b.Content=$id
        [Windows.Automation.AutomationProperties]::SetAutomationId($b,$id)
        [void]$panel.Children.Add($b)
    }
    $w.Content=$panel
    $w.Add_ContentRendered({ [Console]::WriteLine([Windows.Interop.WindowInteropHelper]::new($w).Handle.ToInt64()) })
    try { [void]$w.ShowDialog() } finally { $w.Close() }
  `;
  const host=spawn('powershell.exe',['-NoProfile','-Sta','-EncodedCommand',Buffer.from(fixture,'utf16le').toString('base64')],
    {windowsHide:true,stdio:['ignore','pipe','inherit']});
  t.after(()=>host.kill());
  const lines=createInterface({input:host.stdout});
  const [handle]=await once(lines,'line',{signal:AbortSignal.timeout(20000)});
  assert.match(handle,/^\d+$/);
  const run=(...args)=>spawnSync('powershell.exe',['-NoProfile','-Sta','-ExecutionPolicy','Bypass','-File',script,
    '-ProcessId',String(host.pid),'-Hwnd',handle,'-TitleId','heading', ...args],{windowsHide:true,encoding:'utf8',timeout:20000});
  const good=run('-ActionId','save','-Json');
  assert.equal(good.status,0,good.stderr);
  const [record]=JSON.parse(good.stdout);
  assert.equal(record.kind,'window');
  assert.ok(record.primary[1] > record.title[1]);
  const checked=run('-ActionId','save');
  assert.equal(checked.status,0,checked.stderr);
  const bad=run('-ActionId','missing');
  assert.notEqual(bad.status,0);
  assert.match(bad.stderr,/UIA control: missing/);
});
