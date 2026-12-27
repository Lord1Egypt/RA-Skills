import {spawnSync} from 'node:child_process';
import {statSync} from 'node:fs';
import {basename, join, resolve} from 'node:path';

const startup = 'wpf-startup-regressions.test.mjs';
const cases = new Map([
  ['SettingsFile.cs', [startup, 'settings preserve']],
  ['SmokeStartup.cs', [startup, 'WPF startup examples']],
  ['DialogWorkArea.cs', [startup, 'content-sized WPF dialogs']],
  ['WindowBounds.cs', [startup, 'WindowBounds clamps']],
  ['ShellFileTypeIcons.cs', ['wpf-file-icons.test.mjs', 'WPF file type icons']],
  ['HotkeyPickerWindow.Hook.cs', ['wpf-hotkeys.test.mjs', 'WPF hotkey capture']],
  ['HotkeyCapture.cs', ['wpf-hotkeys.test.mjs', 'WPF hotkey capture']],
  ['UpdatePackage.cs', ['release.test.mjs', 'WPF package step']],
]);
const [file, name = basename(file ?? '')] = process.argv.slice(2);
if (process.platform !== 'win32' || !file || process.argv.length > 4 || !cases.has(name) ||
    !statSync(file, {throwIfNoEntry: false})?.isFile()) {
  console.error('Windows: node test-source.mjs <trusted-source.cs> [template-name]');
  console.error([...cases.keys()].join(', '));
  process.exitCode = 2;
} else {
  const [suite, pattern] = cases.get(name);
  const env = {...process.env, WPF_TEST_TEMPLATE: name, WPF_TEST_SOURCE: resolve(file)};
  delete env.NODE_TEST_CONTEXT;
  const result = spawnSync(process.execPath, ['--test', '--test-reporter=tap', '--test-name-pattern=' + pattern,
    join(import.meta.dirname, '../tests', suite)], {env, encoding: 'utf8'});
  process.stdout.write(result.stdout ?? '');
  process.stderr.write(result.error?.message ?? result.stderr ?? '');
  if (result.status !== 0 || !/^# pass 1\r?$/m.test(result.stdout ?? '')) process.exitCode = 1;
}
