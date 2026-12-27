import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { linkSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { reportsFromMarkdown } from '../collect.mjs';
const root = join(import.meta.dirname, '..');
const read = file => readFileSync(join(root, file), 'utf8');
function temporary(t) {
  const dir = mkdtempSync(join(tmpdir(), 'skill checks '));
  t.after(() => rmSync(dir, {recursive: true, force: true}));
  return (name, content) => {
    const file = join(dir, name);
    writeFileSync(file, content);
    return file;
  };
}

function check(script, args, status = 0, message) {
  const result = spawnSync(process.execPath, [join(root, script), ...args], {encoding: 'utf8', timeout: 5000});
  assert.equal(result.status, status, [script, ...args, result.stderr, result.stdout].join(' '));
  if (message) assert.match(result.stderr, message);
  return result.stdout;
}

function publishedExamples(guide) {
  const examples = {};
  for (const section of guide.split(/^##[ \t]+/m)) {
    const mode = section.split(/\r?\n/,1)[0].trim();
    if (!['code','product','ux'].includes(mode)) continue;
    const report = reportsFromMarkdown(section).find(row=>row.mode===mode);
    assert.ok(report,'missing '+mode+' example');
    examples[mode] = report.data;
  }
  return examples;
}

test('report headings allow prose but still require the corresponding report', () => {
  const guide = read('references/report.md');
  const annotated = guide.replace('## product','## product\n\n以下为示例。');
  assert.deepEqual(publishedExamples(annotated).product,publishedExamples(guide).product);
  assert.throws(()=>publishedExamples(annotated.replace('## product','## ux')),/missing ux example/);
});

test('check-report.mjs verifies published examples, evidence and decision counts', t => {
  const write = temporary(t);
  const guide = read('references/report.md');
  const {code,product,ux} = publishedExamples(guide);
  function run(mode, value, reason) {
    check('check-report.mjs', [mode, write('report.json', JSON.stringify(value))], reason ? 1 : 0, reason);
  }
  run('code', code);
  run('product', product);
  run('ux', ux);
  run('ux',{...ux,fixed:ux.fixed+1},/fixed/);
  run('ux',{...ux,walkthrough:[{...ux.walkthrough[0],evidence:'绕过验证'}]},/uncovered/);
  run('ux',{...ux,items:[{...ux.items[0],evidence:'未验证'}]},/unverified/);
  const note = guide.match(/\x60{3}text\s+([^\x60]*?^问题 · [^\x60]*)\x60{3}/m)?.[1];
  assert.ok(note,'missing UX walkthrough');
  const [round] = JSON.parse(check('collect.mjs',['--notes','ux',write('ux.md',note)])).rounds;
  assert.deepEqual([round.confirmed,round.fixed,round.discarded],[1,0,1]);
  run('code', {...code, discarded: -1}, /discarded/);
  run('product', {...product, counts: [2,0,0]}, /counts/);
  run('product', {...product, confirmed: 3}, /confirmed/);
  for (const [mode, data] of [['code', code], ['product', product]]) {
    for (const [i, item] of data.items.entries()) {
      for (const key of Object.keys(item)) {
        const broken = structuredClone(data);
        delete broken.items[i][key];
        run(mode, broken, /items\[/);
      }
    }
  }
  code.items[0].location = 'save.js:0';
  run('code', code, /file:line/);
  const item = product.items[0];
  item.verdict = '🟡';
  product.counts = [0,1,1];
  run('product', product, /tradeoff/);
  item.tradeoff = '增加一步';
  run('product', product, /recommendation/);
  item.recommendation = '保留现状';
  run('product', product);
  product.items.reverse().forEach((entry, i) => entry.id = 'S' + (i + 1));
  run('product', product, /order/);
});

test('audit source positions, actual Git state, test output and saved files',t => {
  const put = temporary(t);
  const source = put('save__file.js','one\ntwo\n');
  const cwd = join(source,'..');
  function git(...args) {
    const r = spawnSync('git',args,{cwd,encoding:'utf8'});
    assert.equal(r.status,0,r.stderr);
  }
  git('init','-q');
  git('add','save__file.js');
  git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','initial');
  put('save__file.js','one\nchanged\n');
  const testFile = put('save.test.mjs',"import test from 'node:test'; test('save',()=>{});");
  const tap = () => put('test.tap',spawnSync(process.execPath,['--test','--test-reporter=tap',testFile],
    {cwd,encoding:'utf8',env:{...process.env,NODE_TEST_CONTEXT:undefined}}).stdout);
  const before = put('saved','abc'), after = put('reopened','abc');
  const args = ['--inventory','--root',cwd,'--tap',tap(),'--saved',before,'--reopened',after];
  const output = JSON.parse(check('collect.mjs',args));
  assert.deepEqual(output.inventory.changed,['save__file.js']);
  assert.deepEqual(output.inventory.tests,['save.test.mjs']);
  assert.equal(output.regression.pass,1);
  assert.equal(output.retainedBytes,3);
  put('reopened','abd');
  check('collect.mjs',args,1,/snapshots/);
  put('save.test.mjs',"throw Error('failure')");
  check('collect.mjs',['--tap',tap()],1,/failed/);
  const first = 'save__file.js:2 · empty · hangs · handle empty\n本轮新确认 1、证伪丢弃 0、累计 1';
  const empty = '本轮新确认 0、证伪丢弃 0、累计 1';
  const rounds = ['--complete','--root',cwd,put('audit.md',[first,empty,empty].join('\n'))];
  assert.equal(JSON.parse(check('collect.mjs',rounds)).rounds.at(-1).clean,2);
  put('audit.md',empty+'\n'+empty);
  check('collect.mjs',rounds,1,/cumulative/);
  check('collect.mjs',rounds.slice(1));
  put('audit.md',first+'\n'+empty);
  check('collect.mjs',rounds,1,/two consecutive/);
  put('audit.md',first.replace(':2',':3'));
  check('collect.mjs',rounds,1,/missing source line/);
  put('audit.md',first+'\n'+empty.replace('累计 1','累计 2'));
  check('collect.mjs',rounds,1,/cumulative/);
});

test('blocked walkthroughs cannot establish two consecutive clean rounds', t => {
  const put = temporary(t);
  const legacy = JSON.stringify({counts:[0,0,0],items:[],confirmed:0,discarded:0});
  const files = [put('old.json',legacy),put('other.json',legacy)];
  check('collect.mjs',files);
  check('collect.mjs',['--complete',...files],1,/two consecutive/);
  for (const mode of ['ux', 'product']) {
    const note = (name, steps) => put(name + '.md',
      '入口 · 工作区\n用户 · 作者\n任务 · 编辑\n' + steps +
      (mode === 'ux' ? '\n回归 · 只读未修改' : ''));
    const first = note('first', '走查 · 编辑标题 · 已验证');
    const blocked = note('blocked', '走查 · 添加附件 · 未验证 · 重连 · 无权限 · 授权后重试');
    const last = note('last', '走查 · 编辑正文 · 绕过验证 · 未覆盖系统输入法');
    const args = ['--notes', mode];
    const {rounds} = JSON.parse(check('collect.mjs', [...args, first, blocked, last]));
    assert.deepEqual(rounds.map(row => row.clean), [1, 0, 1]);
    check('collect.mjs', [...args, '--complete', first, blocked], 1, /two consecutive/);
    check('collect.mjs', [...args, '--complete', blocked, first, last]);
    check('collect.mjs', [...args, '--complete', first, first], 1, /duplicate report/);
  }
});

test('read walkthrough text, derive totals and distinguish unverified cases',t=>{
  const put = temporary(t);
  const entry = '入口 · 编辑页\n用户 · 新用户\n任务 · 保存\n走查 · 点击 · 已验证\n';
  const ux = entry+'回归 · 正常保存\n证伪 · 已有提示\n问题 · 编辑页 · 保存 · 提示 · 无响应 · 卡住 · 高 · 已验证 · 修正反馈';
  const args = ['--notes','ux',put('walk.md',ux)];
  const [row] = JSON.parse(check('collect.mjs',args)).rounds;
  assert.deepEqual([row.fixed,row.confirmed,row.discarded],[1,1,1]);
  put('walk.md',ux.replace('高 · 已验证','高 · 未验证'));
  check('collect.mjs',args,1,/unverified/);
  put('walk.md',ux.replace('点击 · 已验证','点击 · 绕过验证'));
  check('collect.mjs',args,1,/uncovered/);
  const product = read('references/report.md').match(/```text\r?\n([^`]*?^S1 · ❌[^`]*)```/m)?.[1];
  assert.ok(product, 'missing standalone product walkthrough');
  const data = JSON.parse(check('collect.mjs',['--notes','product',put('p.md',product)]));
  assert.deepEqual(data.rounds[0].counts,[0,0,1]);
  assert.equal(data.rounds[0].clean, 0);
  assert.equal(data.rounds[0].discarded, 0);
  check('collect.mjs',['--notes','product',put('p.md',product.replace('S1','建议 · S1'))],1,/unexpected product row/);
  check('collect.mjs',['--notes','product',put('p.md',product.replace('S1','S3'))],1,/expected S1/);
});

test('snapshot identity preserves high file IDs and rejects aliases',t => {
  const put = temporary(t);
  const saved = put('saved','abc'), reopened = put('reopened','abc');
  const alias = join(saved,'..','alias');
  linkSync(saved,alias);
  for (const path of [saved,alias])
    check('collect.mjs',['--saved',saved,'--reopened',path],1,/independent/);

  // These distinct NTFS file IDs round to the same Number even on non-Windows hosts.
  const preload = put('file-ids.cjs',`
    const fs = require('node:fs'), stat = fs.statSync;
    fs.statSync = (path, options) => {
      const info = stat(path, options);
      const id = path === process.argv.at(-1) ? 9007199261517269n : 9007199261517267n;
      info.ino = options?.bigint ? id : Number(id);
      return info;
    };
    require('node:module').syncBuiltinESMExports();
  `);
  const result = spawnSync(process.execPath,['--require',preload,join(root,'collect.mjs'),
    '--saved',saved,'--reopened',reopened],{encoding:'utf8',timeout:5000});
  assert.equal(result.status,0,result.stderr);
  assert.equal(JSON.parse(result.stdout).retainedBytes,3);
});
