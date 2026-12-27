import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join} from 'node:path';

const skip = process.platform !== 'win32' && spawnSync('pwsh', ['-Version']).error?.code === 'ENOENT';
function project(t, ...args) {
  const cwd = mkdtempSync(join(tmpdir(), 'WPF evidence '));
  t.after(() => rmSync(cwd, {force:true, recursive:true}));
  function write(name, data) {
    const file = join(cwd, name);
    mkdirSync(dirname(file), {recursive:true});
    writeFileSync(file, data);
  }
  function check(error, ...options) {
    const result = spawnSync('pwsh', ['-NoProfile', '-NonInteractive', '-File',
      join(import.meta.dirname, '../scripts/check-files.ps1'), ...args, ...options], {cwd, encoding:'utf8', timeout:30000});
    assert.equal(result.status, error ? 1 : 0, result.error?.message || result.stderr + result.stdout);
    if (error) assert.match(result.stderr, error);
    return result.stdout;
  }
  return {write, check};
}

test('complete translations, culture parents, case-sensitive keys and retired terms', {skip}, t => {
  const {write, check} = project(t, 'resx', 'Strings.resx', '-Expected', 'fr,fr-CA');
  const xml = keys => '<root>' + keys.map(k => `<data name="${k}"><value>${k}</value></data>`).join('') + '</root>';
  write('Strings.resx', xml(['Open','Exit']));
  write('Strings.fr.resx', xml(['Open','Exit']));
  check(/Missing/);
  check(null, '-Fallback', 'fr-CA');
  write('Strings.fr-CA.resx', xml(['open','Exit']));
  check(/missing or extra/);
  write('Strings.fr-CA.resx', xml(['Open','Exit','Open']));
  check(/duplicate/);
  write('Strings.fr-CA.resx', xml(['Open','Exit']).replace('>Exit<','>retired<'));
  check();
  write('terms.txt','retired');
  check(/deprecated term/, '-Banned', 'terms.txt');
});

test('TRX requires successful execution per requested framework', {skip}, t => {
  const {write, check} = project(t, 'trx', '.', '-Expected','net10.0,net10.0-windows');
  const trx = '<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><ResultSummary outcome="Completed"><Counters total="2" executed="2" passed="2" failed="0"/></ResultSummary></TestRun>';
  write('net10.0/results.trx', trx);
  const target = 'net10.0-windows/results.trx';
  check(/results.trx/);
  write(target,trx);
  assert.match(check(), /Executed 4 tests/);
  check(/at least/, '-Minimum','3');
  for (const [from,to,error] of [['Completed','Aborted',/incomplete/], ['executed="2"','executed="0"',/at least/],
    ['failed="0"','failed="1"',/failed tests/], ['<Counters','<RunInfo outcome="Error"/><Counters',/host error/]]) {
    write(target,trx.replace(from,to));
    check(error);
  }
});

test('smoke startup and named pill literals are checked without loading XAML', {skip}, t => {
  const {write, check} = project(t,'xaml','App.xaml');
  write('App.xaml','<Application/>');
  check(null,'-SmokeApp');
  write('App.xaml','<Application StartupUri="Main.xaml"/>');
  check(/StartupUri/,'-SmokeApp');
  for (const r of [12,999]) {
    write('App.xaml',`<Border xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" x:Name="Badge" CornerRadius="${r}"/>`);
    check(r === 12 ? null : /CornerRadius/,'-Expected','Badge');
  }
});

test('screenshots must decode and match exactly the selected scenes', {skip:process.platform !== 'win32'}, t => {
  const {write, check} = project(t,'shots','.', '-Expected','home-en.png');
  write('home-en.png', Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=', 'base64'));
  assert.match(check(), /1x1/);
  write('home-en.png','invalid');
  check(/decoder|image|PngBitmapDecoder|exception|decode|constructor|check-files/i);
  write('extra.png','invalid');
  check(/count/);
});
