import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';

test('default user manifest requires PerMonitorV2 in the Windows 2016 namespace', {
  skip: process.platform !== 'win32' && spawnSync('pwsh', ['-Version']).error?.code === 'ENOENT',
}, t => {
  const cwd = mkdtempSync(join(tmpdir(), 'manifest check '));
  t.after(() => rmSync(cwd, {recursive: true, force: true}));
  const script = join(import.meta.dirname, '../scripts/check-manifest.ps1');
  const xml = readFileSync(join(import.meta.dirname, '../templates/app.manifest.xml'), 'utf8');
  for (const [source, status, message] of [
    [xml, 0],
    [xml.replace('asInvoker', 'requireAdministrator'), 1, /asInvoker/],
    [xml.replace('uiAccess="false"', 'uiAccess="true"'), 1, /uiAccess/],
    [xml.replace('2016', '2005'), 1, /dpiAwareness/],
    [xml.replace('PerMonitorV2,', ''), 1, /PerMonitorV2/],
    ['<assembly>', 2],
  ]) {
    writeFileSync(join(cwd, 'app.manifest'), source);
    const result = spawnSync('pwsh', ['-NoProfile', '-NonInteractive', '-File', script, 'app.manifest'],
      {cwd, encoding: 'utf8', timeout: 15000});
    assert.equal(result.status, status, result.error?.message || result.stderr);
    if (message) assert.match(result.stderr, message);
  }
});
