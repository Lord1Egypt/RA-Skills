import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {linkSync, mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const python = process.platform === 'win32' ? 'python' : 'python3';
const script = name => fileURLToPath(new URL('../scripts/' + name + '.py', import.meta.url));
function run(args, error) {
  const result = spawnSync(python, ['-I', '-B', ...args], {encoding: 'utf8'});
  assert.ifError(result.error);
  assert.equal(result.status, error ? 1 : 0, result.stderr);
  if (error) assert.match(result.stderr, error);
  return result.stdout.trim();
}
function fixture(t) {
  const root = mkdtempSync(join(tmpdir(), 'local ai '));
  t.after(() => rmSync(root, {recursive: true, force: true}));
  return root;
}

test('manifest binds names and bytes, rejects duplicates, missing and stale volumes', t => {
  const root = fixture(t);
  const file = join(root, 'app.zip.001');
  const digest = createHash('sha256').update('data').digest('hex');
  const line = digest + '  app.zip.001\n';
  const manifest = join(root, 'SHA256SUMS');
  const args = [script('verify_release'), root, 'SHA256SUMS'];
  writeFileSync(manifest, line);
  run(args, /Missing or duplicate/);
  writeFileSync(file, 'data');
  run(args);
  writeFileSync(manifest, line + line);
  run(args, /Missing or duplicate/);
  writeFileSync(manifest, line);
  writeFileSync(file, 'changed');
  run(args, /SHA256 mismatch/);
  writeFileSync(file, 'data');
  writeFileSync(join(root, 'app.zip.003'), 'stale');
  run(args, /Unlisted assets/);
});

test('the expected list cannot certify itself as a staged asset', t => {
  const root = fixture(t);
  const args = [script('verify_release'), root, 'SHA256SUMS'];
  const list = join(root, 'expected.json');
  const data = {'App.zip':'payload', 'expected.json':JSON.stringify(['App.zip','expected.json'])};
  const lines = Object.entries(data).map(([name,bytes]) => {
    writeFileSync(join(root,name), bytes);
    return createHash('sha256').update(bytes).digest('hex')+'  '+name;
  });
  writeFileSync(join(root,'SHA256SUMS'),lines.join('\n'));
  run(args);
  const external = join(fixture(t),'expected.json');
  writeFileSync(external,data['expected.json']);
  run([...args,'--expected',external]);
  run([...args,'--expected',list],/outside the staging directory/);
  const alias = join(fixture(t),'linked.json');
  linkSync(list,alias);
  run([...args,'--expected',alias],/same file as a staged asset/);
  run([...args,'--expected',external]);
  run(args);
});

test('independent release list catches omissions shared by staging and checksums', t => {
  const root = fixture(t);
  const list = join(fixture(t), 'expected.json');
  const args = [script('verify_release'),root,'SHA256SUMS'];
  const strict = [...args,'--expected',list];
  const digest = createHash('sha256').update('data').digest('hex');
  const names = ['App cpu.zip.001','App cpu.zip.002'];
  const stage = files => {
    for (const name of files) writeFileSync(join(root,name),'data');
    writeFileSync(join(root,'SHA256SUMS'),files.map(name=>digest+'  '+name+'\n').join(''));
  };
  stage(names.slice(0,1));
  writeFileSync(list, JSON.stringify(names));
  run(args);
  run(strict,/Missing expected assets.*App cpu\.zip\.002/);
  stage(names);
  run(strict);
  writeFileSync(list,JSON.stringify(names.slice(0,1)));
  run(strict,/Unexpected assets.*App cpu\.zip\.002/);
  for (const bad of [[],[...names,names[0]],[''],[null],{}]) {
    writeFileSync(list,JSON.stringify(bad));
    run(strict,/expected asset list/i);
  }
  writeFileSync(list,JSON.stringify(names));
  writeFileSync(join(root,names[0]),'changed');
  run(strict,/SHA256 mismatch/);
});

test('ZIP requires nonempty members and rejects unsafe or ambiguous paths', t => {
  const archive = join(fixture(t), 'app.zip');
  const args = [script('verify_package'), archive, 'App/main.exe'];
  const zip = name => run(['-c', 'import sys,zipfile; z=zipfile.ZipFile(sys.argv[1],"w"); z.writestr("App/main.exe",b"ok"); z.writestr(sys.argv[2],b""); z.close()', archive, name]);
  zip('App/empty');
  run(args);
  run([...args, 'App/empty'], /Missing or empty/);
  for (const name of ['../bad', 'D:/bad', 'app/MAIN.exe']) {
    zip(name);
    run(args, /Unexpected ZIP path/);
  }
});

test('environment check verifies interpreter and real module locations', t => {
  const root = run(['-c', 'import sys; print(sys.base_prefix)']);
  const args = [script('check_environment'), root, 'json'];
  // A venv may have a private executable outside base_prefix.
  const executable = run(['-c', 'import sys; print(sys.executable)']);
  if (executable.toLowerCase().startsWith(root.toLowerCase())) run(args);
  run([args[0], fixture(t), 'json'], /External python/);
  run([...args, 'missing_local_ai_module'], /ModuleNotFoundError/);
});
