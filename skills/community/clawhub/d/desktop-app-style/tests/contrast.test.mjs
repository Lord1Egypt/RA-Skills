import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';

function check(args, status = 0, message) {
  const result = spawnSync(process.execPath, [join(import.meta.dirname, '../contrast.mjs'), ...args], {encoding: 'utf8'});
  assert.equal(result.status, status, result.error?.message || result.stderr);
  if (message) assert.match(result.stderr, message);
  return result.stdout;
}

test('contrast uses unrounded ratios for text, large text and controls', () => {
  assert.match(check(['text', '#000000', '#FFFFFF']), /21\.0000/);
  check(['text', '#767676', '#ffffff']);
  check(['text', '#ffffff', '#777777'], 1, /Increase contrast/);
  for (const role of ['large', 'control']) {
    check([role, '#949494', '#ffffff']);
    check([role, '#959595', '#ffffff'], 1, /Increase contrast/);
  }
  check(['text', '#00000088', '#ffffff'], 2, /composited/);
});

test('batch checks every measured pair and rejects malformed reports', t => {
  const dir = mkdtempSync(join(tmpdir(), 'contrast sample '));
  t.after(() => rmSync(dir, {recursive: true, force: true}));
  const file = join(dir, 'contrast.json');
  const pair = {role: 'control', foreground: '#949494', background: '#ffffff'};
  const batch = (data, ...args) => {
    writeFileSync(file, '\uFEFF' + JSON.stringify(data));
    check(['--file', file], ...args);
  };
  batch([pair]);
  batch([pair, {...pair, role: 'text'}, {...pair, foreground: '#959595'}], 1, /\[1\] Increase contrast.*\s+\[2\] Increase contrast/);
  for (const data of [[], [null], {}, [{...pair, role: 'invalid'}], [{...pair, foreground: ['#000000']}]])
    batch(data, 2);
});
