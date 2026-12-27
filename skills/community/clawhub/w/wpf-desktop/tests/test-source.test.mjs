import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

test('the source probe compiles the chosen project copy and catches an unsafe save', {skip: process.platform !== 'win32'}, t => {
  const cwd = mkdtempSync(join(tmpdir(), 'target settings '));
  t.after(() => rmSync(cwd, {force: true, recursive: true}));
  const original = readFileSync(join(import.meta.dirname, '../templates/SettingsFile.cs'), 'utf8');
  const run = (source, status) => {
    writeFileSync(join(cwd, 'Store.cs'), source);
    const result = spawnSync(process.execPath, [join(import.meta.dirname, '../scripts/test-source.mjs'),
      'Store.cs', 'SettingsFile.cs'], {cwd, encoding: 'utf8', timeout: 95000});
    assert.equal(result.status, status, result.error?.message || result.stdout + result.stderr);
    return result.stdout;
  };
  run(original, 0);
  assert.match(run(original.replace('writable = false;', ''), 1), /autosaved without a successful load/);
});
