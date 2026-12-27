// Explicit integration probe. Never installed by the default unit-test suite.
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';

assert.equal(process.platform, 'win32', 'Requires Windows and the .NET 10 desktop SDK');
const root = path.resolve(import.meta.dirname, '..');
const work = fs.mkdtempSync(path.join(os.tmpdir(), 'picker-desktop-'));
try {
  for (const file of ['Probe.cs', 'PrivateDesktop.cs', 'Probe.csproj.txt']) {
    fs.copyFileSync(path.join(root, 'tests/NativePicker', file), path.join(work, file.replace(/\.txt$/, '')));
  }
  for (const file of ['HotkeyCapture.cs', 'HotkeyPickerWindow.xaml', 'HotkeyPickerWindow.xaml.cs']) {
    fs.copyFileSync(path.join(root, 'templates', file), path.join(work, file));
  }
  // Override only the native adapter in this temporary build. Keep the picker and worker intact.
  const hook = 'HotkeyPickerWindow.Hook.cs';
  const source = fs.readFileSync(path.join(root, 'templates', hook), 'utf8');
  const needle = 'new PickerHook.Windows()';
  assert.equal(source.split(needle).length, 2, 'Unexpected picker wiring');
  fs.writeFileSync(path.join(work, hook), source.replace(needle, 'Probe.Native'));
  const result = spawnSync('dotnet', ['run', '--project', 'Probe.csproj', '-c', 'Release'],
    {cwd: work, encoding: 'utf8', timeout: 90000});
  const log = path.join(work, 'probe.log');
  const trace = fs.existsSync(log) ? fs.readFileSync(log, 'utf8') : '';
  process.stdout.write(result.stdout + trace);
  assert.equal(result.status, 0, result.error?.message || result.stderr || 'Private desktop integration failed');
  assert.match(trace, /^PASS close, native installations=/m);
} finally {
  fs.rmSync(work, {recursive:true, force:true, maxRetries:3});
}
