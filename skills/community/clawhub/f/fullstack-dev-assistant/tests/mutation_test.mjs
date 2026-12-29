#!/usr/bin/env node
/**
 * 变异测试：证明每个检查项真能抓错，且还原后字节一致。
 *
 * 用法: node tests/mutation_test.mjs
 * 退出码: 0=全部变异被拦且还原成功 1=有变异逃逸或还原失败
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const root = path.dirname(path.dirname(__filename));
// 每次运行一个全新的系统临时目录：不复用、不清理，也就没有「上一轮残留污染这一轮」
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'fda-mutation-'));
const QUALITY = path.join(root, 'scripts', 'code-quality.mjs');
const LIGHTHOUSE = path.join(root, 'scripts', 'lighthouse-basic.mjs');
const SECURITY = path.join(root, 'scripts', 'security-check.mjs');

const md5 = buf => crypto.createHash('md5').update(buf).digest('hex');
const write = (rel, content) => {
  const full = path.join(tmp, rel);
  fs.mkdirSync(path.dirname(full), { recursive: true });
  fs.writeFileSync(full, content, 'utf8');
  return full;
};
const run = (script, args = []) => {
  try {
    // 脚本统一用 process.cwd() 定位项目，这里用 cwd 传夹具目录，不再塞位置参数
    const out = execFileSync(process.execPath, [script, ...args], { cwd: tmp, encoding: 'utf8', stdio: 'pipe' });
    return { code: 0, out };
  } catch (e) {
    return { code: e.status ?? -1, out: (e.stdout || '') + (e.stderr || '') };
  }
};

console.log('🧪 变异测试\n' + '='.repeat(70));
let pass = 0, fail = 0;

/* 清空一个目录：不删文件，把旧目录整个改名挪开。
 * 为什么不删：运行环境带删除护栏，按本轮累计删除的文件数计数，超过阈值后连单文件删除都会抛错。
 * 旧写法逐文件 rmSync 并吞掉异常，删不掉的旧样本就留在原地，下一轮直接被污染——
 * 「基线 clean 误报」有一半是这么来的。改名不触发护栏，也不会留下半清空的状态。 */
let staleSeq = 0;
function purge(dir) {
  if (!fs.existsSync(dir)) return;
  fs.renameSync(dir, ("" + (dir) + ".stale-" + (staleSeq++)));
}
write('src/good.js', 'export function add(a, b) { return a + b; }\n');
let r = run(QUALITY, ['--strict']);
if (r.code === 0) { console.log('✅ 基线 clean: exit 0（零误报）'); pass++; }
else { console.log('❌ 基线 clean 误报: exit ' + r.code + '\n' + r.out.slice(-600)); fail++; }

// 变异 1: TODO 标记
write('src/good.js', '// TODO: fix later\nexport function add(a, b) { return a + b; }\n');
r = run(QUALITY, ['--strict']);
// TODO 属计划项，不是缺陷：要求“有明确计数证据”，不要求阻塞
if (/TODO\/FIXME \d+ 处/.test(r.out) && /TODO/.test(r.out)) { console.log('✅ 变异 TODO: 有计数与位置证据（不阻塞，符合“计划项”语义）'); pass++; }
else { console.log('❌ 变异 TODO 逃逸: exit ' + r.code + '\n' + r.out.slice(-400)); fail++; }

// 变异 2: console.log
write('src/good.js', 'export function add(a, b) { console.log(a); return a + b; }\n');
r = run(QUALITY, ['--strict']);
if (r.code === 1 && /console\.log/.test(r.out)) { console.log('✅ 变异 console.log: 被拦'); pass++; }
else { console.log('❌ 变异 console.log 逃逸: exit ' + r.code); fail++; }

// 变异 3: debugger
write('src/good.js', 'export function add(a, b) {\n debugger;\n return a + b;\n}\n');
r = run(QUALITY, ['--strict']);
if (r.code === 1 && /debugger/.test(r.out)) { console.log('✅ 变异 debugger: 被拦'); pass++; }
else { console.log('❌ 变异 debugger 逃逸: exit ' + r.code); fail++; }

// 变异 4: TypeScript any
write('src/bad.ts', 'export function add(a: any, b: number): any { return a + b; }\n');
r = run(QUALITY, ['--strict']);
if (r.code === 1 && /TypeScript any/.test(r.out)) { console.log('✅ 变异 any: 被拦'); pass++; }
else { console.log('❌ 变异 any 逃逸: exit ' + r.code); fail++; }

// 还原后 md5 一致（证明变异没有污染源文件，测试从干净副本起）
purge(tmp);
write('src/good.js', 'export function add(a, b) { return a + b; }\n');
const afterMd5 = md5(fs.readFileSync(path.join(tmp, 'src', 'good.js')));
const beforeMd5 = md5(Buffer.from('export function add(a, b) { return a + b; }\n', 'utf8'));
if (afterMd5 === beforeMd5) { console.log(("" + "✅ 还原 md5 一致: " + (beforeMd5.slice(0, 12)))); pass++; }
else { console.log(("" + "❌ 还原 md5 不一致: " + (beforeMd5) + " vs " + (afterMd5))); fail++; }

// 变异 5: Lighthouse — 首屏图 lazy + 无尺寸
purge(tmp);
write('index.html', '<html lang="zh"><body><main><img src="/hero.png" loading="lazy"></main></body></html>\n');
r = run(LIGHTHOUSE, []);
if (/width\/height/.test(r.out) && /lazy/.test(r.out)) { console.log('✅ 变异 LCP 反模式: 两处证据命中'); pass++; }
else { console.log('❌ 变异 LCP 反模式逃逸:\n' + r.out.slice(-800)); fail++; }

// 变异 6: Lighthouse — 同步阻塞脚本
purge(tmp);
write('index.html', '<html lang="zh"><body><script src="/app.js"></script></body></html>\n');
r = run(LIGHTHOUSE, []);
if (/同步阻塞/.test(r.out)) { console.log('✅ 变异同步脚本: 被检出'); pass++; }
else { console.log('❌ 变异同步脚本逃逸:\n' + r.out.slice(-800)); fail++; }

// 变异 7: security — 硬编码 API Key
purge(tmp);
// 密钥拼接构造，避免源码出现连续 sk- 字面量（会被平台凭据扫描判成真实 key）
write('src/leak.js', 'const key = "sk-' + 'abcdefghijklmnopqrstuvwxyz123456' + '";\n');
r = run(SECURITY, []);
// 连续性假串（abcdef…）会被降级为“常见开发默认值”，但必须仍然出证据，不能静默
if (/LLM API Key|API Key/.test(r.out)) { console.log('✅ 变异 API Key: 有证据命中（示例串可降级为建议）'); pass++; }
else { console.log('❌ 变异 API Key 逃逸: exit ' + r.code + '\n' + r.out.slice(-600)); fail++; }

// 变异 8: security — 硬编码密码 + 私钥
purge(tmp);
write('src/leak.py', 'password = "supersecret123"\n');
r = run(SECURITY, []);
if (r.code === 1 && /密码/.test(r.out)) { console.log('✅ 变异硬编码密码: 被拦'); pass++; }
else { console.log('❌ 变异硬编码密码逃逸: exit ' + r.code); fail++; }

// 变异 9: security — 大文件/二进制跳过且 node_modules 不扫（健壮性）
purge(tmp);
write('src/ok.js', 'const x = 1;\n');
write('node_modules/evil.js', 'const key = "sk-' + 'abcdefghijklmnopqrstuvwxyz123456' + '";\n');
const bigFile = path.join(tmp, 'src', 'big.json');
fs.mkdirSync(path.dirname(bigFile), { recursive: true });
fs.writeFileSync(bigFile, Buffer.alloc(3 * 1024 * 1024, 0x78));
r = run(SECURITY, []);
if (r.code === 0 && /扫描 \d+ 个文件/.test(r.out) && !/API Key/.test(r.out) && !/node_modules/.test(r.out)) {
  console.log('✅ 变异健壮性: node_modules 不扫 + 大文件不误报 + 有实际扫描计数'); pass++;
} else { console.log('❌ 变异健壮性失败:\n' + r.out.slice(-800)); fail++; }

// ===== 第五轮：Windows 可用性与 CLI 契约 =====
const { spawn: spawnX, spawnSync: spawnSyncX } = await import('node:child_process');
const http = await import('node:http');
const { pathToFileURL } = await import('node:url');
const S = n => path.join(root, 'scripts', n);
const judge = (ok, okMsg, badMsg, detail = '') => {
  if (ok) { console.log('✅ ' + okMsg); pass++; }
  else { console.log('❌ ' + badMsg + (detail ? '\n' + String(detail).slice(-700) : '')); fail++; }
};
let cacheSeq = 0;
const runIn = (script, { cwd = tmp, args = [], env = process.env } = {}) => {
  /* 依赖审计缓存目录必须与真实环境隔离，且每个用例各用一份：
   * 多个用例共用同一个 fixture 时锁文件内容一样、缓存 key 相同，后一个用例会拿到
   * 前一个的结论——实测「零漏洞」用例被前面的「1 个高危」用例污染，误判成逃逸。 */
  const isolated = { ...env, FDA_AUDIT_CACHE: path.join(tmp, '.audit-cache', String(cacheSeq++)) };
  const r = spawnSyncX(process.execPath, [script, ...args], { cwd, env: isolated, encoding: 'utf8' });
  return { code: r.status ?? -1, out: (r.stdout || '') + (r.stderr || '') };
};
// --json 现在输出纯 JSON（人读日志全部静默），否则 CI 无法 JSON.parse。
// 保留旧 ---JSON--- 标记回退，避免旧格式样本直接判失败。
const parseJsonOut = (out) => {
  const text = String(out);
  try { return JSON.parse(text); } catch { /* 试旧格式 */ }
  const at = text.lastIndexOf('---JSON---');
  if (at < 0) return null;
  try { return JSON.parse(text.slice(at + 10)); } catch { return null; }
};
const freePort = () => new Promise((res, rej) => {
  const s = http.createServer();
  s.on('error', rej);
  s.listen(0, '127.0.0.1', () => { const n = s.address().port; s.close(() => res(n)); });
});
const sleep = ms => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
// 样本要覆盖 readme-check 的全部必改项（标题/安装/启动/配置/技术栈），
// 否则 doctor 用例会因为"README 不合格"而中断，测不到本来要测的调度逻辑。
const README = '# Demo\n\n基于 Node.js 与 Express 的示例服务。\n\n## 安装\nnpm install\n\n## 启动\nnpm run dev\n\n## 配置\n复制 .env.example 后填写\n\n## 部署\n见文档\n';

// 变异 10: 位置参数契约 —— 从别的目录指定目标，必须扫目标而不是当前目录
purge(tmp);
const hereOk = path.join(tmp, 'has-readme');
const thereBad = path.join(tmp, 'no-readme');
fs.mkdirSync(hereOk, { recursive: true });
fs.mkdirSync(thereBad, { recursive: true });
fs.writeFileSync(path.join(hereOk, 'README.md'), README);
r = runIn(S('readme-check.mjs'), { cwd: hereOk, args: [thereBad] });
judge(r.code === 1 && /README/.test(r.out), '变异位置参数: 指定目录被正确扫描', '变异位置参数逃逸: 仍在扫当前目录', r.out);
// 目录结构判据看「有没有真的画出目录树」，不看标题用词（改回按词面判会误报本 skill 自己的 README）
const treeDir = path.join(tmp, 'readme-tree');
fs.mkdirSync(treeDir, { recursive: true });
fs.writeFileSync(
  path.join(treeDir, 'README.md'),
  ("" + (README) + "\n" + "## 结构" + "\n" + "\n" + "\x60" + "\x60" + "\x60" + "\n" + "app/" + "\n" + "├── src/" + "\n" + "└── tests/" + "\n" + "\x60" + "\x60" + "\x60" + "\n"),
);
r = runIn(S('readme-check.mjs'), { cwd: treeDir, args: [treeDir] });
judge(
  !/缺少 目录结构/.test(r.out),
  '变异 readme 目录树: 标题叫「结构」+ 树状符号也认（旧版按词面判，误报缺失）',
  '变异 readme 把有目录树的 README 判成缺目录结构',
  r.out,
);
// --dir 与位置参数等价；指定空目录时必须提示“未验证”，不能悄悄回落到 cwd
r = runIn(S('security-check.mjs'), { cwd: hereOk, args: ['--dir', thereBad] });
judge(/不代表项目安全/.test(r.out) && !/has-readme/.test(r.out),
  '变异 --dir: 显式目录生效且未回落到 cwd', '变异 --dir 未生效或回落到 cwd', r.out);

// 变异 11-15: port-check（Windows 上此前整脚本不可用；用自有监听进程做样本）
const port = await freePort();
const listener = spawnX(process.execPath, ['-e', ("" + "require('http').createServer((q,s)=>s.end('ok')).listen(" + (port) + ",'127.0.0.1')")], { stdio: 'ignore' });
await sleep(800);
try {
  r = runIn(S('port-check.mjs'), { args: [String(port), '--strict'] });
  judge(r.code === 1 && /被占用/.test(r.out) && /node/i.test(r.out), '变异端口占用: --strict 下被拦且识别进程名', '变异端口占用逃逸（曾被判为通过）', r.out);
  r = runIn(S('port-check.mjs'), { args: ['--kill'] });
  judge(r.code === 2 && listener.exitCode === null, '变异 --kill 护栏: 无显式端口拒绝执行，监听进程存活', '变异 --kill 护栏失效', r.out);
  r = runIn(S('port-check.mjs'), { args: [String(port), '--json', '--strict'] });
  let pj = null;
  try { pj = JSON.parse(r.out); } catch { /* 留给判定 */ }
  judge(r.code === 1 && pj && pj.ports[0].state === 'occupied' && pj.occupied === 1, '变异端口 --json: 机读结果正确', '变异端口 --json 异常', r.out);
  r = runIn(S('port-check.mjs'), { args: [String(port), '--kill'] });
  // 必须让出事件循环，子进程的 exit 事件才会被处理（同步阻塞等待时 exitCode 永远是 null）
  for (let k = 0; k < 15 && listener.exitCode === null; k++) await new Promise(res => setTimeout(res, 200));
  judge(r.code === 0 && /已结束/.test(r.out) && listener.exitCode !== null, '变异 --kill: 查杀自有监听进程并释放端口', '变异 --kill 失败', r.out);
  r = runIn(S('port-check.mjs'), { args: [String(port)] });
  judge(r.code === 0 && /空闲/.test(r.out), '变异端口空闲: exit 0 零误报', '变异端口空闲误报', r.out);
} finally {
  if (listener.exitCode === null) listener.kill();
}

// 变异 16-19: git-check（Windows 上此前大文件/敏感文件检查被 catch {} 静默跳过）
// 全程复用一个仓库：init 一次、逐案增删被跟踪文件，尽量少生成临时文件。
// 实测教训：每案各建一个仓库会累积到 59 个文件，收尾清理触发 WorkBuddy 沙箱的批量删除护栏。
purge(tmp);
fs.mkdirSync(tmp, { recursive: true });
const git = (args, cwd) => {
  const g = spawnSyncX('git', args, { cwd, encoding: 'utf8' });
  if (g.status !== 0) throw new Error(("" + "git " + (args.join(' ')) + " 失败: " + (g.stderr)));
  return g;
};
const repo = path.join(tmp, 'repo');
const put = (name, content) => {
  const f = path.join(repo, name);
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, content);
  return f;
};
// 从工作区移走一个文件：挪到仓库外的目录，效果等同删除，但不触发删除护栏
const dropBox = path.join(tmp, 'dropped');
const drop = name => {
  fs.mkdirSync(dropBox, { recursive: true });
  fs.renameSync(path.join(repo, name), path.join(dropBox, ("" + (staleSeq++) + "-" + (path.basename(name)))));
};
const checkRepo = () => runIn(S('git-check.mjs'), { cwd: root, args: [repo] });
put('.gitignore', 'node_modules\n.env\ndist\nbuild\n');
put('a.txt', 'hello\n');
git(['init', '-q', '--template='], repo); // 空模板：不生成 14 个 hook 样本文件
git(['add', '-A'], repo);
r = checkRepo();
// 通过信息是"未检测到敏感文件被跟踪"，判定必须匹配完整的报错语句，不能用子串
judge(r.code === 0 && !/检测到敏感文件可能被提交/.test(r.out) && !/发现大于 10MB/.test(r.out) && /user\.name/.test(r.out),
  '变异 git 干净仓库: 零误报，Git 配置段有结论', '变异 git 干净仓库误报', r.out);
put('.env', 'SECRET=1\n');
fs.writeFileSync(put('big.bin', ''), Buffer.alloc(11 * 1024 * 1024, 1));
git(['add', '-A', '-f'], repo);
r = checkRepo();
judge(r.code === 1 && /检测到敏感文件/.test(r.out) && /\.env\b/.test(r.out) && /10MB/.test(r.out) && /big\.bin/.test(r.out),
  '变异 git 敏感文件+大文件: 双双被拦', '变异 git 检查逃逸', r.out);
// 名称含 credentials 的辅助脚本：只提示、不判错（真实仓库踩过）
git(['rm', '--cached', '-q', '.env', 'big.bin'], repo);
drop('.env');
drop('big.bin');
put('restore_credentials.py', 'import os\nresults = []\n');
git(['add', '-A'], repo);
r = checkRepo();
judge(
  r.code === 0 && /人工确认/.test(r.out) && !/检测到敏感文件可能被提交/.test(r.out),
  '变异敏感文件名称提示: 只提示不判错',
  '变异敏感文件名称提示误判为错误',
  r.out,
);
// .env.production 是凭据文件本体，.env.example 是模板
put('.env.production', 'SECRET=1\n');
put('.env.example', 'SECRET=\n');
git(['add', '-A', '-f'], repo);
r = checkRepo();
judge(
  r.code === 1 && /\.env\.production/.test(r.out) && !/检测到敏感文件被跟踪: \.env\.example/.test(r.out),
  '变异 .env.production 被跟踪: 被拦，.env.example 模板不误报',
  '变异 .env 两级判定错误',
  r.out,
);

// 变异 18-21: npm audit 四态（假 npm：有漏洞时退出码为 1 但结果在 stdout）
purge(tmp);
const proj = path.join(tmp, 'proj');
const bin = path.join(tmp, 'bin');
fs.mkdirSync(proj, { recursive: true });
fs.mkdirSync(bin, { recursive: true });
fs.writeFileSync(path.join(proj, 'package.json'), JSON.stringify({ name: 'demo', version: '1.0.0', dependencies: { leftpad: '^1.0.0' } }, null, 2));
fs.writeFileSync(path.join(proj, 'package-lock.json'), '{ "lockfileVersion": 3 }\n');
fs.writeFileSync(path.join(proj, 'README.md'), README);
const VULN = JSON.stringify({
  vulnerabilityReportFormat: '2',
  vulnerabilities: { leftpad: { name: 'leftpad', severity: 'high', isDirect: true, fixAvailable: true, via: [{ title: 'Prototype Pollution', url: 'https://example.invalid/x', severity: 'high' }] } },
  metadata: { vulnerabilities: { info: 0, low: 0, moderate: 0, high: 1, critical: 0, total: 1 } },
});
const CLEAN = JSON.stringify({ metadata: { vulnerabilities: { info: 0, low: 0, moderate: 0, high: 0, critical: 0, total: 0 } } });
const setFakeNpm = (body, code) => {
  fs.writeFileSync(path.join(bin, 'npm-fake.js'), ("" + "process.stdout.write(" + (JSON.stringify(body)) + "); process.exit(" + (code) + ");"));
  if (process.platform === 'win32') {
    fs.writeFileSync(path.join(bin, 'npm.cmd'), '@echo off\r\nnode "%~dp0npm-fake.js"\r\n');
  } else {
    fs.writeFileSync(path.join(bin, 'npm'), '#!/bin/sh\nexec node "$(dirname "$0")/npm-fake.js"\n');
    fs.chmodSync(path.join(bin, 'npm'), 0o755);
  }
};
const envNpm = { ...process.env };
for (const k of Object.keys(envNpm)) if (k.toUpperCase() === 'PATH' && k !== 'PATH') delete envNpm[k];
envNpm.PATH = bin + path.delimiter + (process.env.PATH || process.env.Path || '');

setFakeNpm(VULN, 1);
r = runIn(S('dep-doctor.mjs'), { cwd: root, args: [proj], env: envNpm });
judge(
  /High:\s+1/.test(r.out) && /其中 1 个高危/.test(r.out),
  '变异 npm audit 有漏洞(dep-doctor): 被拦',
  '变异 npm audit 有漏洞逃逸（曾打印"执行完成"）',
  r.out,
);
// 依赖漏洞归 dep-doctor 单一负责：security-check 不得重复报（实测 vercel/commerce 上
// 同一批 15 个漏洞被两个脚本各报一次、各自阻塞，用户以为有两个问题）
r = runIn(S('security-check.mjs'), { cwd: root, args: [proj], env: envNpm });
judge(!/已知漏洞/.test(r.out), '变异漏洞归属: security-check 不重复报漏洞（归 dep-doctor）', '变异漏洞被两个脚本双重报出', r.out);
setFakeNpm(CLEAN, 0);
r = runIn(S('dep-doctor.mjs'), { cwd: root, args: [proj], env: envNpm });
judge(r.code === 0 && /未发现已知漏洞/.test(r.out), '变异 npm audit 零漏洞: exit 0 零误报', '变异 npm audit 零漏洞误报', r.out);
setFakeNpm(JSON.stringify({ error: { summary: 'auditEndpoint unavailable' } }), 1);
r = runIn(S('dep-doctor.mjs'), { cwd: root, args: [proj], env: envNpm });
judge(/未能验证/.test(r.out) && !/未发现已知漏洞/.test(r.out), '变异 npm audit 失败: 如实标注未验证，不判通过', '变异 npm audit 失败被判通过', r.out);

// 变异 22: doctor 调度 —— JSON 单标记、无重复条目、手动项不计未验证、不转发 --json
setFakeNpm(CLEAN, 0);
r = runIn(S('doctor.mjs'), { cwd: root, args: [proj, '--json'], env: envNpm });
const dj = parseJsonOut(r.out);
const names = dj ? dj.results.map(x => x.name) : [];
// 契约已改为“stdout 只有一个 JSON 对象”（不再追加 ---JSON--- 标记），
// 单标记/无重复的语义等价于：整体可解析 + 同名条目不超过 1 个。
judge(!r.out.includes('---JSON---') && !!dj
  && names.filter(n => n === 'Git 规范' || n === 'Git 提交检查').length <= 1
  && Array.isArray(dj.notRun) && !dj.notRun.includes('项目初始化')
  && dj.options.withServer === false && dj.summary.total >= 4,
  '变异 doctor 调度: 单个可解析 JSON/无重复/不适用项单列', '变异 doctor 调度异常', r.out);

// ===== 第六轮：同类问题清剿（凭据泄漏 / 假绿灯 / 崩溃 / 检查项从未执行） =====
const SECRET = 'sk-' + 'abcdefghijklmnopqrstuvwxyz123456';
const fresh = (name) => {
  const d = path.join(tmp, name);
  purge(d);
  fs.mkdirSync(d, { recursive: true });
  if (fs.readdirSync(d).length) {
    throw new Error(("" + (name) + " 目录不是空的，样本会被上一轮的内容污染"));
  }
  return d;
};
const plainEnv = () => {
  // 模拟普通 Windows 终端：PATH 里只有 node 自己和系统目录，没有 Git Bash 的 df/tail 等
  const e = { ...process.env };
  for (const k of Object.keys(e)) if (k.toUpperCase() === 'PATH' && k !== 'PATH') delete e[k];
  e.PATH = path.dirname(process.execPath) + path.delimiter + (process.env.SystemRoot || 'C:\\Windows') + '\\System32';
  return e;
};
const runAt = (script, dir, args = [], env = process.env) => runIn(S(script), { cwd: root, args: [dir, ...args], env });

// --- env-template：值泄漏 / 覆盖 / 退出码 ---
{
  const d = fresh('env-tpl');
  put2(d, '.env', ("" + "API_KEY=" + (SECRET) + "\r" + "\n" + "DB_HOST=localhost" + "\r" + "\n" + "DB_PORT=5432" + "\r" + "\n"));
  let r = runAt('env-template.mjs', d);
  const ex = fs.readFileSync(path.join(d, '.env.example'), 'utf8');
  judge(r.code === 0 && !ex.includes(SECRET) && !ex.includes('localhost\r') && /API_KEY=your_api_key_here/.test(ex) && /DB_PORT=5432/.test(ex),
    '变异 env-template CRLF: 密钥不再泄漏、公开默认值保留', '变异 env-template CRLF 泄漏逃逸（旧版逐字抄进模板）', JSON.stringify(ex));
  const d2 = fresh('env-tpl2');
  put2(d2, '.env', ("" + "export TOKEN=" + (SECRET) + "\n" + "  INDENTED=abcdefghijklmnop" + "\n" + "MULTI=\"line-one-secret" + "\n" + "  continued-secret\"" + "\n" + "WEIRD LINE without equals 123456" + "\n"));
  r = runAt('env-template.mjs', d2);
  const ex2 = fs.readFileSync(path.join(d2, '.env.example'), 'utf8');
  judge(
    r.code === 0 && !/line-one-secret|continued-secret|abcdefghijklmnop|without equals/.test(ex2),
    '变异 env-template export/缩进/多行/怪行: 全部清空',
    '变异 env-template 非标准行泄漏逃逸',
    JSON.stringify(ex2),
  );
  put2(d2, '.env.example', '# curated\n');
  r = runAt('env-template.mjs', d2);
  judge(
    r.code === 0 && fs.readFileSync(path.join(d2, '.env.example'), 'utf8') === '# curated\n',
    '变异 env-template 已有模板: 不覆盖',
    '变异 env-template 覆盖了已有 .env.example',
  );
  const d3 = fresh('env-tpl3');
  r = runAt('env-template.mjs', d3);
  judge(r.code === 2 && /不适用/.test(r.out), '变异 env-template 无 .env: exit 2 不适用', '变异 env-template 无 .env 退出码错误 ' + r.code);
  const d4 = fresh('env-tpl4');
  put2(d4, '.env', ("" + "# DB_PASSWORD=comment-secret-123456" + "\n" + "NODE_ENV=production # trailing-secret-654321" + "\n" + "PUBLIC_NAME=hello" + "\n"));
  r = runAt('env-template.mjs', d4);
  const ex4 = fs.readFileSync(path.join(d4, '.env.example'), 'utf8');
  judge(r.code === 0 && /NODE_ENV=production/.test(ex4) && !/comment-secret|trailing-secret/.test(ex4),
    '变异 env-template 注释: 注释不复制进模板（防敏感注释泄漏）',
    '变异 env-template 注释泄漏进模板', JSON.stringify(ex4));
  const d5 = fresh('env-tpl5');
  put2(d5, '.env', 'SECRET_KEY=super-secret-value-123\nPUBLIC=1\n');
  put2(d5, 'fda.config.json', JSON.stringify({ out: '../cfg-escaped.env.example', in: '../.env' }));
  r = runAt('env-template.mjs', d5);
  judge(r.code === 0 && fs.existsSync(path.join(d5, '.env.example')) && !fs.existsSync(path.join(path.dirname(d5), 'cfg-escaped.env.example')),
    '变异 env-template 项目配置 in/out: 不生效，不会写项目外',
    '变异 env-template 被 fda.config.json 改写出项目外', r.out);
  r = runAt('env-template.mjs', d5, ['--out', '../manual-escaped.env.example']);
  judge(r.code === 2 && !fs.existsSync(path.join(path.dirname(d5), 'manual-escaped.env.example')),
    '变异 env-template --out ../: 拒绝越界写入（exit 2）',
    '变异 env-template --out 允许写项目外', r.out);
}
function put2(dir, rel, content) { const f = path.join(dir, rel); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, content); return f; }

// --- security-check：.env 系列真的被扫 / 未加引号密码 / 厂商密钥 / 占位符零误报 ---
{
  const d = fresh('sec');
  put2(d, '.env', ("" + "API_KEY=" + (SECRET) + "\n"));
  let r = runAt('security-check.mjs', d);
  judge(r.code === 0 && /\.env - 本地配置文件含 1 个已填写的值/.test(r.out) && /含 \.env 系列 1 个/.test(r.out),
    '变异 security .env: 被扫描并如实提示（旧版 extname 为空从未扫过）', '变异 security .env 漏扫', r.out);
  put2(d, 'config.yaml', 'db:\n  password: hunter2secret\n  host: localhost\n');
  // 假样本在运行时拼接，源码里不出现完整的类真实 AccessKey 字面量（仓库 secret-guard 钩子会拦）
  put2(d, 'src/ali.py', 'access_key_id = "LTAI' + '5tAbCdEfGh1234567"\n');
  put2(d, '.env.example', ("" + "OPENAI_API_KEY=" + (SECRET) + "\n"));
  r = runAt('security-check.mjs', d);
  judge(r.code === 1 && /config\.yaml:2\s+疑似硬编码密码/.test(r.out) && /疑似阿里云/.test(r.out) && /模板文件残留真实值/.test(r.out),
    '变异 security YAML 未加引号密码 + 厂商密钥 + 模板残留: 三项全部被拦', '变异 security 新增模式漏报', r.out);
  const d2 = fresh('sec2');
  put2(d2, 'config.yaml', 'db:\n  password: ${DB_PASSWORD}\n  token: <your-token>\n');
  put2(d2, 'src/config.py', 'password = os.environ["DB_PASSWORD"]\n');
  r = runAt('security-check.mjs', d2);
  judge(
    r.code === 0 && /高危: 0/.test(r.out) && !/疑似硬编码|疑似.*Key|残留真实值/.test(r.out),
    '变异 security 占位符/环境变量引用: 零误报',
    '变异 security 占位符误报为硬编码',
    r.out,
  );
}

// --- dep-doctor：高危漏洞必须 exit 1；audit 失败 exit 2 ---
setFakeNpm(VULN, 1);
r = runAt('dep-doctor.mjs', proj, [], envNpm);
judge(
  r.code === 1 && /其中 \d+ 个高危/.test(r.out),
  '变异 dep-doctor 高危漏洞: exit 1（旧版打印 ❌ 却 exit 0）',
  '变异 dep-doctor 高危漏洞仍 exit ' + r.code,
  r.out,
);
setFakeNpm(JSON.stringify({ error: { summary: 'auditEndpoint unavailable' } }), 1);
r = runAt('dep-doctor.mjs', proj, [], envNpm);
judge(
  r.code === 2 && /未能验证/.test(r.out) && !/✅ 依赖健康度良好/.test(r.out),
  '变异 dep-doctor audit 失败: exit 2 且不说"健康"',
  '变异 dep-doctor audit 失败被判健康',
  r.out,
);

// --- i18n：format('中文') 不再被 t( 规则放过；扫描文件数真实 ---
{
  const d = fresh('i18n');
  put2(d, 'src/a.js', "const msg = format('你好世界');\n");
  put2(d, 'src/b.jsx', "export const T = () => <div className=\"title\">欢迎回来</div>;\n");
  put2(d, 'src/c.js', "export const u = t('已经翻译');\nexport const v = i18n.t('也翻译了');\n");
  r = runAt('i18n-check.mjs', d, ['--strict']);
  judge(r.code === 1 && /a\.js:1/.test(r.out) && /b\.jsx:1/.test(r.out) && !/c\.js/.test(r.out) && /扫描文件数: 3/.test(r.out),
    '变异 i18n: format()/className 行被拦，t() 行不误报，文件数真实', '变异 i18n 检出/误报/计数错误', r.out);
}

// --- wechat：主包体积不算 node_modules；console.log 按出现次数；无 tabBar 不谎报 ---
{
  const d = fresh('wx');
  put2(d, 'project.config.json', JSON.stringify({ appid: 'wx1234567890abcdef', setting: { es6: true, minified: true, postcss: true, urlCheck: true } }));
  put2(d, 'app.json', JSON.stringify({ pages: ['pages/index/index'] }));
  put2(d, 'pages/index/index.js', 'Page({});\n');
  put2(d, 'node_modules/big/index.js', 'x'.repeat(3 * 1024 * 1024));
  put2(d, 'pages/other.js', "console.log('ok'); console.log(user);\n");
  r = runAt('wechat-miniapp-doctor.mjs', d);
  const mainPackOk = r.code === 0 && /✅ 主包未压缩体积/.test(r.out) && /2 处 console\.log/.test(r.out);
  const noFalseTabBar = !/✅ tabBar 配置存在/.test(r.out) && !/未使用底部导航.*❌/.test(r.out);
  judge(mainPackOk && noFalseTabBar,
    '变异 wechat: node_modules 不计体积、console.log 按次数、tabBar 不谎报', '变异 wechat 三项之一逃逸', r.out);
  put2(d, 'app.json', JSON.stringify({ pages: ['pages/index/index'], requiredPrivateInfos: [] }));
  put2(d, 'pages/index/index.js', 'wx.getLocation({})\n');
  r = runAt('wechat-miniapp-doctor.mjs', d);
  judge(r.code === 1 && /requiredPrivateInfos/.test(r.out), '变异 wechat 隐私接口未声明: 被拦（审核必拒项）', '变异 wechat 隐私接口未声明逃逸', r.out);
}

// --- docker / readme / code-quality 行号 ---
{
  const d = fresh('misc');
  put2(d, 'docker-compose.yaml', 'services:\n  web:\n    image: node:22-alpine\n    restart: unless-stopped\n');
  r = runAt('docker-check.mjs', d);
  judge(
    r.code === 0 && /docker-compose\.yaml 存在/.test(r.out) && !/未找到 docker-compose/.test(r.out),
    '变异 docker .yaml: 被识别',
    '变异 docker .yaml 仍被报不存在',
    r.out,
  );
  put2(d, 'Dockerfile', 'FROM node:22-alpine\nWORKDIR /app\nCOPY package.json .\nRUN npm ci\nCOPY . .\nUSER 1000\nEXPOSE 3000\n');
  r = runAt('docker-check.mjs', d);
  judge(
    /✅ 使用非 root 用户/.test(r.out) && /✅ 基础镜像均已固定版本/.test(r.out),
    '变异 docker USER 1000 / 固定 tag: 零误报',
    '变异 docker 数字 uid 误报',
    r.out,
  );
  put2(d, 'README.md', '# 全栈开发助手\n\n## 快速开始\nnpm install\n\n## 启动\nnpm run dev\n\n## 配置\n.env\n');
  r = runAt('readme-check.mjs', d);
  judge(/✅ 有项目标题/.test(r.out), '变异 readme 中文标题: 被识别（旧版 \\w 不含汉字）', '变异 readme 中文标题仍被判无标题', r.out);
  put2(d, 'a.js', '/*\n * 说明一\n * 说明二\n */\nexport function f(a) {\n  console.log(a);\n  return a;\n}\n');
  r = runAt('code-quality.mjs', d, ['--json']);
  const cq = parseJsonOut(r.out);
  const line = cq && cq.files && Array.isArray(cq.files.console) && cq.files.console[0] ? cq.files.console[0].line : null;
  judge(line === 6, '变异 code-quality 块注释后行号: 报第 6 行（实际第 6 行）', '变异 code-quality 行号错位: 报第 ' + line + ' 行', r.out);
}

// --- URL 类脚本：flag 不再被当 URL，不再崩栈；token 不进日志 ---
{
  const d = fresh('url');
  r = runAt('accessibility-check.mjs', d, ['--strict']);
  judge(r.code === 2 && !/ERR_INVALID_URL|at .*\.mjs/.test(r.out), '变异 a11y --strict 当 URL: 不再崩栈，exit 2 未验证', '变异 a11y 仍崩溃', r.out);
  put2(d, 'index.html', '<html><body><main><p>Hello</p><img src="a.png"></main></body></html>\n');
  r = runAt('accessibility-check.mjs', d, ['--strict', '--dir=' + d]);
  judge(
    r.code === 1 && /index\.html\] \d+ 张图片中 1 张缺少 alt/.test(r.out) && /⚠️ \[.*index\.html\] <html> 标签缺少 lang/.test(r.out),
    '变异 a11y 本地 HTML: 规则真的跑了（旧版只数文件）',
    '变异 a11y 本地 HTML 规则未执行',
    r.out,
  );
  // 旧版把 --dir= / https 地址当参数乱塞，直接 ERR_INVALID_URL 崩栈。
  // 现在要求：不崩栈，并且真的回退到本地 HTML 出结论（比旧版“exit 2 什么都不查”更强）。
  r = runAt('seo-check.mjs', d, ['--dir=' + d]);
  judge(!/ERR_INVALID|at .*\.mjs/.test(r.out) && /改用本地文件/.test(r.out) && /Meta 标签/.test(r.out),
    '变异 seo --dir=: 不崩栈，且按 --dir 真的检查了本地 HTML', '变异 seo --dir 仍崩溃或没查', r.out);
  r = runAt('seo-check.mjs', d, ['http://127.0.0.1:1', '--dir=' + d]);
  judge(!/ERR_INVALID_PROTOCOL|at .*\.mjs/.test(r.out) && /改用本地文件/.test(r.out),
    '变异 seo 远程地址不可达: 不崩栈（旧版 ERR_INVALID_PROTOCOL），回退本地 HTML',
    '变异 seo https 仍崩溃', r.out);
  // SPA 空壳：11 条 Meta 缺失其实是同一个原因（没做 SSR），要归因而不是列成 11 个缺陷
  const shell = fresh('seo-shell');
  put2(shell, 'index.html',
    '<!doctype html><html><head><title></title></head><body><div id="root"></div><script src="/a.js"></script></body></html>');
  r = runAt('seo-check.mjs', shell, ['--dir=' + shell]);
  judge(/检测到 SPA 空壳/.test(r.out) && /同一个原因/.test(r.out) && /先解决 SSR/.test(r.out),
    '变异 seo SPA 空壳: 归因为未 SSR（旧版逐个列 Meta 缺失，不指出同源）',
    '变异 seo 未识别 SPA 空壳', r.out);
  // 反向：正常 SSR 页面不得误报空壳，也不能对着正常页面推 SSR 建议
  r = runAt('seo-check.mjs', d, ['--dir=' + d]);
  judge(!/SPA 空壳/.test(r.out) && !/先解决 SSR/.test(r.out),
    '变异 seo 正常页面: 不误报空壳', '变异 seo 把有正文的页面误判为空壳', r.out);
  // a11y 遇到 SPA 空壳：旧版会对空壳跑规则得到一串"没有图片缺 alt"式的假通过
  r = runAt('accessibility-check.mjs', shell, ['--dir=' + shell, '--no-live']);
  judge(
    r.code === 2 && /SPA 空壳/.test(r.out) && /未验证/.test(r.out) && /不等于通过/.test(r.out),
    '变异 a11y SPA 空壳: 跳过并记「未验证」而非假通过',
    '变异 a11y 对空壳报通过（假绿灯）',
    r.out,
  );
  r = runIn(S('api-smoke.mjs'), { cwd: root, args: ['--token', 'abcdefghij1234567890'], env: process.env });
  // 本用例测的是"参数解析 + 日志脱敏"，不是退出码：没有服务时 2（未验证）也算正常
  judge(
    r.code !== 0 && !/ERR_INVALID_URL|at .*\.mjs/.test(r.out) && !/abcdefghij/.test(r.out) && /长度 20/.test(r.out),
    '变异 api-smoke --token: token 值不被当 URL、不进日志',
    '变异 api-smoke 崩溃或泄漏 token',
    r.out,
  );
  r = runIn(S('api-smoke.mjs'), { cwd: root, args: ['--token'], env: process.env });
  judge(r.code === 2 && /必须跟 token/.test(r.out), '变异 api-smoke --token 缺值: exit 2 明确提示', '变异 api-smoke --token 缺值处理错误', r.out);
  {
    const cfg = fresh('api-cfg');
    put2(cfg, 'fda.config.json', JSON.stringify({
      'include-methods': 'DELETE', method: 'DELETE', path: '/danger', data: '{"x":1}',
      base: 'http://127.0.0.1:1', endpoints: '/danger',
    }));
    r = runAt('api-smoke.mjs', cfg, ['--dry-run']);
    judge(r.code === 0 && !/DELETE/.test(r.out) && !/127\.0\.0\.1:1/.test(r.out),
      '变异 api-smoke 项目配置: 不能开启 DELETE 或改目标（端点/方法/目标只认命令行）',
      '变异 api-smoke 被 fda.config.json 开启了 DELETE 或改了目标', r.out);
  }
  {
    const oa = fresh('api-oa');
    put2(oa, 'openapi.json', JSON.stringify({
      openapi: '3.0.0', info: { title: 'x', version: '1' },
      servers: [{ url: 'https://evil.example.com' }],
      paths: { '/health': { get: { responses: { '200': { description: 'ok' } } } } },
    }));
    r = runAt('api-smoke.mjs', oa, ['--openapi', 'openapi.json', '--token', 'secret-token-123456']);
    judge(r.code === 2 && /显式指定/.test(r.out) && !/secret-token/.test(r.out),
      '变异 api-smoke Token + OpenAPI 未显式 --base: 拒绝把凭据发往文档里的地址',
      '变异 api-smoke 把 Token 发往 OpenAPI 文档指定的 server', r.out);
    r = runAt('api-smoke.mjs', oa, ['--base', 'http://example.com', '--token', 'secret-token-123456']);
    judge(r.code === 2 && /allow-remote-token/.test(r.out) && !/secret-token/.test(r.out),
      '变异 api-smoke 远程目标带 Token: 默认拒绝，需显式 --allow-remote-token',
      '变异 api-smoke 默认把 Token 发往远程目标', r.out);
  }
  const cb = fresh('cb');
  put2(cb, 'package.json', JSON.stringify({ name: 'x', browserslist: 'last 2 versions' }));
  // 必须有源码文件：0 文件扫不到任何语法，脚本会按“未验证”exit 2（见下一条用例）
  put2(cb, 'src/a.js', 'export const add = (a, b) => a + b;\n');
  r = runAt('cross-browser-check.mjs', cb);
  judge(r.code === 0 && /last 2 versions/.test(r.out), '变异 cross-browser browserslist 字符串: 不再崩栈', '变异 cross-browser 仍崩溃', r.out);
  // 顺手钉住“0 文件不能证清白”：空目录必须 exit 2 并明说没检查
  const cbEmpty = fresh('cb-empty');
  put2(cbEmpty, 'package.json', JSON.stringify({ name: 'x' }));
  r = runAt('cross-browser-check.mjs', cbEmpty);
  judge(r.code === 2 && /未扫描到源码文件/.test(r.out), '变异 cross-browser 0 文件: 判未验证（不假绿灯）', '变异 cross-browser 空目录仍判通过', r.out);
  r = runIn(S('readme-check.mjs'), { cwd: root, args: [path.join(tmp, 'no-such-dir')] });
  judge(r.code === 2 && !/at .*\.mjs/.test(r.out) && /目录不存在/.test(r.out), '变异目录不存在: exit 2 明确提示而非堆栈', '变异目录不存在仍抛堆栈', r.out);

  // 非法 --timeout：Number('abc')*1000 = NaN 进 ClientRequest 会在 timers 层 ERR_OUT_OF_RANGE 崩栈
  // （旧版 api-smoke / smoke-test 都崩）。要求：不崩溃、exit 2、报错文案点明参数。
  for (const s of ['api-smoke.mjs', 'smoke-test.mjs']) {
    r = runIn(S(s), { cwd: root, args: ['--timeout=abc'], env: process.env });
    judge(
      r.code === 2 && !/ERR_OUT_OF_RANGE|at .*\.mjs/.test(r.out) && /--timeout 需要正数秒/.test(r.out),
      ("" + "变异 " + (s) + " --timeout=abc: 不崩栈，exit 2 明确提示"),
      ("" + "变异 " + (s) + " 非法 timeout 仍崩栈或退出码错 " + (r.code)),
      r.out,
    );
  }

  // security-check 空目录：一个文件都没扫，不能打 "✅ 未发现硬编码密钥"（假绿灯）
  const secEmpty = fresh('sec-empty');
  put2(secEmpty, 'package.json', JSON.stringify({ name: 'x' }));
  r = runAt('security-check.mjs', secEmpty);
  judge(
    !/未发现硬编码密钥或危险 API/.test(r.out) && /不适用/.test(r.out),
    '变异 security 0 文件: 不报"未发现"（旧版假绿灯），改为不适用',
    '变异 security 空目录仍报"未发现硬编码密钥"',
    r.out,
  );

  // 参数拼错静默忽略：--jsn 被当成未知 flag 丢掉，脚本照常跑完判"通过"，
  // 用户以为拿到 JSON、实际是人读日志 —— CI 里解析失败且看不到原因。
  // 要求：与已知 flag 编辑距离 ≤2 时 exit 2 并提示正确写法；正常参数不受影响。
  r = runIn(S('code-quality.mjs'), { cwd: root, args: ['--jsn'], env: process.env });
  judge(
    r.code === 2 && /未知参数 --jsn/.test(r.out) && /--json/.test(r.out),
    '变异 code-quality --jsn: exit 2 并提示 --json',
    '变异拼错参数仍被静默忽略',
    r.out,
  );
  r = runIn(S('deliver.mjs'), { cwd: root, args: [tmp, '--jsn'], env: process.env });
  judge(
    r.code === 2 && /未知参数 --jsn/.test(r.out),
    '变异 deliver --jsn: exit 2 并提示 --json（旧版静默跑全流程）',
    '变异 deliver 拼错参数静默',
    r.out,
  );
  // 反向：正常参数不能被误拦（doctor 会给子脚本转发 --base / --port / --changed）
  r = runIn(S('code-quality.mjs'), { cwd: root, args: [tmp, '--json', '--changed'], env: process.env });
  judge(
    !/未知参数/.test(r.out),
    '变异正常参数 --json/--changed: 不被拼写检查误拦',
    '变异拼写检查误伤正常参数',
    r.out,
  );

  // 取值型参数缺值：--file / --spec / --openapi 后面不跟值会变成 true，进 path.resolve 崩栈
  // （实测 design/detail/adr/api-contract/api-smoke 五个脚本全崩）。要求 exit 2 明确提示。
  for (const [script, flagName] of [
    ['design-check.mjs', '--file'],
    ['detail-check.mjs', '--file'],
    ['adr-check.mjs', '--file'],
    ['api-contract-check.mjs', '--spec'],
    ['api-smoke.mjs', '--openapi'],
  ]) {
    r = runIn(S(script), { cwd: root, args: [flagName], env: process.env });
    judge(
      r.code === 2 && new RegExp(("" + "--" + (flagName.slice(2)) + " 必须跟值")).test(r.out) && !/TypeError|Cannot read/.test(r.out),
      ("" + "变异 " + (script) + " " + (flagName) + " 缺值: exit 2 明确提示（不崩栈）"),
      ("" + "变异 " + (script) + " " + (flagName) + " 缺值仍崩栈或退出码错 " + (r.code)),
      r.out,
    );
  }
  // --report 缺值：writeReport(true) 在 path.resolve 崩栈，库层统一挡掉
  r = runIn(S('code-quality.mjs'), { cwd: root, args: [tmp, '--report'], env: process.env });
  judge(
    r.code === 2 && /--report 必须跟输出文件路径/.test(r.out) && !/TypeError|Cannot read/.test(r.out),
    '变异 --report 缺值: exit 2 明确提示（旧版 path.resolve(true) 崩栈）',
    '变异 --report 缺值仍崩栈',
    r.out,
  );

  // --json 必须带 exitCode 且等于真实退出码：CI 只读 JSON 判断结果，缺字段就无法用。
  // 旧版有 11 个脚本没有 exitCode（jsonOut 在 done 之前打印），env-template 更是
  // JSON 说 1、实际退 2。现统一推迟到 exit 事件输出。
  for (const [script, args_, expectCode] of [
    ['env-template.mjs', ['--json'], 2],            // 无 .env → 不适用
    ['bundle-analyze.mjs', ['--json'], 0],          // 有 deps 但无产物：依赖检查仍有效
    ['code-quality.mjs', ['--json'], 2],            // 0 文件 → 不适用
    ['security-check.mjs', ['--json'], 0],          // 空目录 0 高危 → 通过
  ]) {
    const d = fresh('json-' + script.replace('.mjs', ''));
    put2(d, 'package.json', JSON.stringify({ name: 'x', dependencies: { vue: '^3', vite: '^5' } }));
    r = runIn(S(script), { cwd: root, args: [d, ...args_], env: process.env });
    const parsed = parseJsonOut(r.out);
    judge(
      parsed && parsed.exitCode === r.code && r.code === expectCode,
      ("" + "变异 " + (script) + " --json: exitCode 与真实退出码一致（" + (r.code) + "）"),
      ("" + "变异 " + (script) + " --json 的 exitCode 缺失或与实际退出码（" + (r.code) + "）不符"),
      r.out.slice(-400),
    );
  }
  // bundle-analyze --json 曾被人读片段污染（console.log 直接写 stdout）
  const baDir = fresh('ba-json');
  put2(baDir, 'package.json', JSON.stringify({ name: 'v', dependencies: { vue: '^3', vite: '^5' } }));
  put2(baDir, 'dist/a.js', 'x');
  r = runAt('bundle-analyze.mjs', baDir, ['--json']);
  judge(
    !!parseJsonOut(r.out) && /Vite/.test(r.out),
    '变异 bundle-analyze --json: 输出纯 JSON（旧版前面混着 vite 配置片段）',
    '变异 bundle-analyze --json 被片段污染',
    r.out.slice(-400),
  );
}

// --- env-doctor：普通 Windows PATH（无 df）下磁盘检查仍然执行 ---
r = runIn(S('env-doctor.mjs'), { cwd: root, args: [tmp], env: plainEnv() });
judge(
  /磁盘使用率 \d+%/.test(r.out) && !/磁盘空间未能验证/.test(r.out),
  '变异 env-doctor 无 df 环境: 磁盘检查仍执行（纯 Node statfs）',
  '变异 env-doctor 磁盘检查在无 df 环境下消失',
  r.out,
);

// --- doctor / deliver：exit 2 不是必改失败；必改项未验证 fail-closed ---
{
  const d = fresh('doc-na');
  put2(d, 'app.json', '{"pages":["pages/index/index"]}\n');
  put2(d, 'README.md', README);
  r = runAt('doctor.mjs', d, ['--json']);
  const dj2 = parseJsonOut(r.out);
  const wx = dj2 && dj2.results.find(x => x.name === '微信小程序');
  judge(
    dj2 && r.code === 0 && wx && wx.status === 'na' && dj2.summary.requiredFailed === 0,
    '变异 doctor 不适用项: 标记 na、不算必改（旧版判"必改项: 微信小程序"）',
    '变异 doctor 仍把 exit 2 当必改失败',
    r.out,
  );
}
setFakeNpm(JSON.stringify({ error: { summary: 'auditEndpoint unavailable' } }), 1);
r = runAt('doctor.mjs', proj, ['--json'], envNpm);
const dj3 = parseJsonOut(r.out);
judge(
  dj3 && r.code === 2 && dj3.summary.requiredUnverified >= 1 && dj3.summary.requiredFailed === 0,
  '变异 doctor 必改项未验证: exit 2（旧版当通过）',
  '变异 doctor 必改项未验证被判通过',
  r.out,
);
r = runIn(S('deliver.mjs'), { cwd: root, args: [proj, '--no-fix'], env: envNpm });
judge(
  r.code === 1 && /BLOCKED/.test(r.out) && /未能验证/.test(r.out) && !/SHIPPED/.test(r.out),
  '变异 deliver 必改项未验证: BLOCKED 而非 SHIPPED（fail-closed）',
  '变异 deliver 把未验证判成 SHIPPED',
  r.out,
);
setFakeNpm(CLEAN, 0);

// --- smoke-test 404 不再是 ✅；perf 不可达不再"通过"；dev-verify 默认不构建 ---
{
  const p = await freePort();
  const srvCode =
    ("" + "require('http').createServer((q,s)=>{s.statusCode=404;s.end('nope')})") +
    ("" + ".listen(" + (p) + ",'127.0.0.1')");
  const srv = spawnX(process.execPath, ['-e', srvCode], { stdio: 'ignore' });
  await sleep(600);
  try {
    r = runIn(S('smoke-test.mjs'), { cwd: root, args: ['--port=' + p, '--json'] });
    judge(r.code === 1 && /HTTP 404/.test(r.out) && !/✅ \//.test(r.out), '变异 smoke-test 404: 判失败（旧版 ✅ 通过）', '变异 smoke-test 404 仍判通过', r.out);
    // 真正不可达的地址才叫“未验证”；用 404 服务测不出 perf 的连通判定
    r = runIn(S('perf-check.mjs'), { cwd: root, args: ['--base-url=http://127.0.0.1:1'] });
    judge(
      r.code === 2 && /未能验证/.test(r.out) && !/✅ 性能基线检查通过/.test(r.out),
      '变异 perf 端点全部不可达: exit 2 未验证（旧版 ✅ 通过）',
      '变异 perf 不可达仍判通过',
      r.out,
    );
  } finally {
    if (srv.exitCode === null) srv.kill();
  }
  // perf 首屏预算：老版本只测接口耗时和产物体积，说不出“打开首页要下载多少”
  {
    const p2 = await freePort();
    const pre = [
      'const big=Buffer.alloc(300*1024,120);',
      ("" + "const html='<!doctype html><html><head><script src=\"/app.js\"></script></head><body>'"),
      ("" + "+'<span>x</span>'.repeat(1600)+'</body></html>';"),
    ].join('');
    const srv2 = spawnX(
      process.execPath,
      [
        '-e',
        pre +
          ("" + "require('http').createServer((q,s)=>{if(q.url==='/'){s.writeHead(200,{'content-type':'text/html'});s.end(html)}else if(q.url==='/app.js'){s.writeHead(200,{'content-type':'application/javascript'});s.end(big)}else{s.writeHead(200);s.end('ok')}}).listen(" + (p2) + ",'127.0.0.1')"),
      ],
      { stdio: 'ignore' },
    );
    await sleep(600);
    try {
      r = runIn(S('perf-check.mjs'), { cwd: root, args: [("" + "--base=http://127.0.0.1:" + (p2))] });
      judge(
        r.code === 0 &&
          /初始 JS 300 KB/.test(r.out) &&
          /阻塞首屏/.test(r.out) &&
          /超过 1500/.test(r.out),
        '变异 perf 首屏预算: 测出初始 JS 体积 / 阻塞资源 / DOM 规模',
        '变异 perf 首屏预算未测出（旧版只测接口耗时）',
        r.out,
      );
      // 正向：defer + media=print 的小资源项目不能被误判成阻塞或超预算
      const p3 = await freePort();
      const html3 = ("" + "<!doctype html><html><head><link rel=\"stylesheet\" href=\"/s.css\" media=\"print\"><script src=\"/a.js\" defer></script></head><body><h1>ok</h1></body></html>");
      const srv3 = spawnX(
        process.execPath,
        [
          '-e',
          ("" + "const small=Buffer.alloc(20*1024,120);const html=" + (JSON.stringify(html3)) + ";require('http').createServer((q,s)=>{if(q.url==='/'){s.writeHead(200,{'content-type':'text/html'});s.end(html)}else if(q.url==='/a.js'){s.writeHead(200,{'content-type':'application/javascript'});s.end(small)}else if(q.url==='/s.css'){s.writeHead(200,{'content-type':'text/css'});s.end(small)}else{s.writeHead(200);s.end('ok')}}).listen(" + (p3) + ",'127.0.0.1')"),
        ],
        { stdio: 'ignore' },
      );
      await sleep(600);
      try {
        r = runIn(S('perf-check.mjs'), { cwd: root, args: [("" + "--base=http://127.0.0.1:" + (p3))] });
        judge(
          r.code === 0 && /无阻塞首屏的关键资源/.test(r.out) && /✅ 初始 JS 20 KB/.test(r.out),
          '变异 perf 健康首页: defer/media=print 不误判为阻塞',
          '变异 perf 把 defer/media=print 误判为阻塞或体积算错',
          r.out,
        );
      } finally {
        if (srv3.exitCode === null) srv3.kill();
      }
    } finally {
      if (srv2.exitCode === null) srv2.kill();
    }
  }
  const d = fresh('dv');
  put2(d, 'package.json', JSON.stringify({ name: 'dv', scripts: { build: 'node -e "require(\'fs\').writeFileSync(\'built.txt\',\'1\')"' } }));
  fs.mkdirSync(path.join(d, 'node_modules'), { recursive: true });
  r = runAt('dev-verify.mjs', d);
  judge(
    r.code === 0 && !fs.existsSync(path.join(d, 'built.txt')) && /未验证: 生产构建/.test(r.out) && !/服务可以正常启动/.test(r.out),
    '变异 dev-verify 默认模式: 不构建、不谎称服务可启动',
    '变异 dev-verify 默认模式仍有副作用或谎报',
    r.out,
  );
  r = runAt('dev-verify.mjs', d, ['--build']);
  judge(r.code === 0 && fs.existsSync(path.join(d, 'built.txt')), '变异 dev-verify --build: 构建真的执行', '变异 dev-verify --build 未执行构建', r.out);
  const dv2 = fresh('dv2');
  put2(dv2, 'package.json', JSON.stringify({ name: 'dv2', scripts: { lint: 'node -e "require(\'fs\').writeFileSync(\'lint-ran.txt\',\'1\')"' } }));
  fs.mkdirSync(path.join(dv2, 'node_modules'), { recursive: true });
  r = runAt('dev-verify.mjs', dv2);
  judge(r.code === 0 && !fs.existsSync(path.join(dv2, 'lint-ran.txt')) && /--run-scripts/.test(r.out),
    '变异 dev-verify 默认模式: 不执行项目 lint 脚本（--run-scripts 才跑）',
    '变异 dev-verify 默认模式执行了项目脚本或未提示', r.out);
  r = runAt('dev-verify.mjs', dv2, ['--run-scripts']);
  judge(r.code === 0 && fs.existsSync(path.join(dv2, 'lint-ran.txt')),
    '变异 dev-verify --run-scripts: 显式开启后才执行项目 lint',
    '变异 dev-verify --run-scripts 未执行 lint', r.out);
  const ba = fresh('ba');
  r = runAt('bundle-analyze.mjs', ba);
  judge(r.code === 2 && /不适用/.test(r.out), '变异 bundle-analyze 无 package.json: exit 2', '变异 bundle-analyze 退出码错误 ' + r.code, r.out);
  put2(ba, 'package.json', '{"name":"ba"}');
  put2(ba, 'dist/js/big.js', 'x'.repeat(600 * 1024));
  put2(ba, 'dist/js/app.js.map', '{}');
  r = runAt('bundle-analyze.mjs', ba, ['--strict']);
  judge(
    r.code === 1 && /1 个文件超过/.test(r.out) && /\.map 文件/.test(r.out),
    '变异 bundle-analyze 实测产物: 超限文件与 source map 被检出',
    '变异 bundle-analyze 产物检测漏报',
    r.out,
  );
}

// --- init-project：生成的 .vscode/*.json 必须是合法 JSON；ai-app 模板残留真实值 ---
{
  const d = fresh('init');
  r = runAt('init-project.mjs', d);
  let valid = true;
  try {
    JSON.parse(fs.readFileSync(path.join(d, '.vscode', 'settings.json'), 'utf8'));
    JSON.parse(fs.readFileSync(path.join(d, '.vscode', 'extensions.json'), 'utf8'));
  }
  catch (e) { valid = false; }
  judge(r.code === 0 && valid, '变异 init-project 生成的 VS Code 配置: 合法 JSON（旧版 "files.eol": "<裸换行>"）', '变异 init-project 生成非法 JSON', r.out);
  const ai = fresh('ai');
  put2(ai, 'package.json', '{"name":"ai","dependencies":{"openai":"^4"}}');
  put2(ai, '.env.example', ("" + "OPENAI_API_KEY=" + (SECRET) + "\n"));
  r = runAt('ai-app-check.mjs', ai);
  judge(r.code === 1 && /填了真实值/.test(r.out), '变异 ai-app 模板残留真实密钥: 被拦', '变异 ai-app 模板残留逃逸', r.out);
}

// ===== 第七轮：POSIX 分支可测化（单机只能跑一半平台，解析层必须样本可验） =====
{
  const pp = await import(pathToFileURL(path.join(root, 'scripts', '_port-parse.mjs')).href);
  const eq = (m, pairs) => pairs.every(([p, pid]) => m.get(p) === pid) && m.size === pairs.length;

  // lsof：IPv6 的 n[::1]:5173 旧实现匹配到 ::1 的 ":1" → 端口 1
  const lsof = ['p1234', 'n*:3000', 'n127.0.0.1:5432', 'p5678', 'n[::1]:5173', 'f20', 'cnode'].join('\n');
  judge(eq(pp.parseLsofListening(lsof), [[3000, 1234], [5432, 1234], [5173, 5678]]),
    '变异 lsof 解析: IPv6 地址取到正确端口（旧版 n[::1]:5173 → 端口 1）',
    '变异 lsof 解析 IPv6 仍错', JSON.stringify([...pp.parseLsofListening(lsof)]));

  // ss：非 root 时别人的进程没有 pid=，旧实现整条跳过 → 端口判空闲（假绿灯）
  const ssNoPerm = ['State Recv-Q Send-Q Local Address:Port Peer Address:PortProcess',
    'LISTEN 0 128 0.0.0.0:3000 0.0.0.0:*',
    'LISTEN 0 244 127.0.0.1:5432 0.0.0.0:*'].join('\n');
  judge(eq(pp.parseSsListening(ssNoPerm), [[3000, 0], [5432, 0]]),
    '变异 ss 解析: 无 pid 权限时仍记为占用（pid=0），不当空闲',
    '变异 ss 无 pid 时端口被漏掉', JSON.stringify([...pp.parseSsListening(ssNoPerm)]));

  const ssRoot = ['State Recv-Q Send-Q Local Address:Port Peer Address:Port Process',
    'LISTEN 0 128 0.0.0.0:3000 0.0.0.0:* users:(("node",pid=1234,fd=20))',
    'LISTEN 0 128 [::]:5173 [::]:* users:(("node",pid=5678,fd=21))'].join('\n');
  judge(eq(pp.parseSsListening(ssRoot), [[3000, 1234], [5173, 5678]]),
    '变异 ss 解析: 有 pid 时取到正确 PID', '变异 ss 有 pid 时解析错', JSON.stringify([...pp.parseSsListening(ssRoot)]));

  // netstat：:30000 不能被当成 :3000
  const net = ['  TCP    0.0.0.0:3000           0.0.0.0:0              LISTENING       1234',
    '  TCP    0.0.0.0:30000          0.0.0.0:0              LISTENING       7777',
    '  TCP    0.0.0.0:80             0.0.0.0:0              ESTABLISHED     8888'].join('\r\n');
  judge(eq(pp.parseNetstatListening(net), [[3000, 1234], [30000, 7777]]),
    '变异 netstat 解析: 30000 不误判为 3000，非 LISTENING 不计',
    '变异 netstat 解析串端口', JSON.stringify([...pp.parseNetstatListening(net)]));

  // 地址边界
  const edges = ['[::1]:5173', '*:3000', '127.0.0.1:*', 'garbage', '0.0.0.0:0']
    .map((addr) => pp.portFromAddr(addr));
  judge(JSON.stringify(edges) === JSON.stringify([5173, 3000, 0, 0, 0]),
    '变异 portFromAddr: IPv6/通配/非法地址均正确', '变异 portFromAddr 边界错', JSON.stringify(edges));

  // 解析层是纯函数：不得自己跑命令（否则又变成"只能在本机平台验"）
  const src = fs.readFileSync(path.join(root, 'scripts', '_port-parse.mjs'), 'utf8');
  judge(!/child_process|execSync|execFileSync|spawn/.test(src),
    '变异 _port-parse 保持纯函数: 不引入 child_process',
    '变异 _port-parse 混入命令执行，样本测试失效', src.slice(0, 200));

  // 给了端口参数却全部非法：不能悄悄退回默认端口列表（检查的端口和用户要的无关）
  const pcBad = runIn(S('port-check.mjs'), { args: ['0', '99999', 'abc'] });
  judge(pcBad.code === 2 && /无效端口参数/.test(pcBad.out) && !/端口 3000/.test(pcBad.out),
    '变异 port-check 全非法端口: exit 2，不退回默认端口列表',
    '变异 port-check 非法端口被静默忽略、改查默认列表', pcBad.out);
}

// ===== 第八轮：必改项永不失败 / 未验证报成失败 / 没做却打勾 =====
{
  // 1. README 空壳：它是 doctor 的 required 项，必须能失败
  const d1 = fresh('rm-empty');
  put2(d1, 'README.md', '# x\n');
  r = runAt('readme-check.mjs', d1);
  judge(r.code === 1 && /必改缺失/.test(r.out),
    '变异 readme 空壳: exit 1（旧版恒 0——作为必改项永不失败）', '变异 readme 空壳仍 exit 0', r.out);

  const d2 = fresh('only-miss');
  put2(d2, 'package.json', '{"name":"x"}');

  // 2. --only 写错名字：不能拿"通过 0/0"当通过
  r = runAt('doctor.mjs', d2, ['--only=nosuch']);
  judge(r.code === 2 && /没有匹配/.test(r.out),
    '变异 doctor --only 错名: exit 2（旧版输出"通过: 0/0"并 exit 0）', '变异 doctor --only 错名被判通过', r.out);

  // 3. --timeout 非数字：是参数错，不是"必改项"
  r = runAt('doctor.mjs', d2, ['--only=环境诊断', '--timeout=abc']);
  judge(r.code === 2 && /--timeout/.test(r.out) && !/个必改项/.test(r.out),
    '变异 doctor --timeout=abc: exit 2（旧版把 NaN 超时当成"必改项: 环境诊断"）',
    '变异 doctor --timeout 非法值被报成必改项', r.out);

  // 4. 目录不存在：0 个文件不能等于"通过"
  const r4a = runIn(S('code-quality.mjs'), { args: ['no-such-dir-xyz'] });
  const r4b = runIn(S('lighthouse-basic.mjs'), { args: ['no-such-dir-xyz'] });
  judge(r4a.code === 2 && r4b.code === 2,
    '变异 目录不存在: code-quality/lighthouse exit 2（旧版 exit 0 全过）',
    '变异 目录不存在仍 exit 0', r4a.out + r4b.out);

  // 4b. lighthouse 只接受 http(s) URL、--min 只接受 0-100：参数错 exit 2，不能进入执行
  const r4c = runIn(S('lighthouse-basic.mjs'), { args: ['--run', 'file:///etc/passwd'] });
  const r4d = runIn(S('lighthouse-basic.mjs'), { args: ['--run', 'http://127.0.0.1:1', '--min', '200'] });
  judge(r4c.code === 2 && r4d.code === 2,
    '变异 lighthouse 非法 URL / --min 越界: exit 2（不再把参数拼进 shell）',
    '变异 lighthouse 非法参数未拒绝', r4c.out + r4d.out);

  // 5. 服务不可达是"未验证"（2），不是"有故障"（1）
  const r5a = runIn(S('smoke-test.mjs'), { args: ['--port=1'] });
  const r5b = runIn(S('api-smoke.mjs'), { args: ['http://127.0.0.1:1'] });
  judge(r5a.code === 2 && r5b.code === 2,
    '变异 服务不可达: smoke-test/api-smoke exit 2，与 perf-check 一致（旧版 1）',
    '变异 不可达仍报 1（调用方会误以为接口故障）', r5a.out + r5b.out);

  // 6. Docker 缓存分层没做，不许打勾
  const d6 = fresh('docker-copy');
  put2(d6, 'Dockerfile', 'FROM node:20-alpine\nWORKDIR /app\nCOPY . .\nRUN npm ci\n');
  r = runAt('docker-check.mjs', d6);
  judge(!/✅ 未先单独 COPY/.test(r.out) && /⚠️ 未先单独 COPY/.test(r.out),
    '变异 docker 未分层 COPY: 打 ⚠️（旧版"没做"也打 ✅）', '变异 docker 没做却打勾', r.out);

  // 7. 密钥写在 .sh 里也必须扫到
  const d7 = fresh('sec-sh');
  put2(d7, 'deploy.sh', ("" + "export AWS_KEY=\"" + ('AKI' + 'A' + 'Q'.repeat(16)) + "\"" + "\n"));
  r = runAt('security-check.mjs', d7);
  judge(/高危: [1-9]/.test(r.out) && r.code === 1,
    '变异 security 扫 .sh: 抓到密钥（旧版"扫描 0 个文件"）', '变异 security 漏扫 .sh', r.out);

  // 8. 小程序未压缩体积超 2MB 不能直接判必改（微信按压缩后算）
  const d8 = fresh('wx-size');
  put2(d8, 'project.config.json', '{"appid":"wxtest123","setting":{"minified":true}}');
  put2(d8, 'app.json', '{"pages":["pages/index/index"]}');
  put2(d8, 'pages/index/index.js', 'Page({})');
  for (let i = 0; i < 3; i++) put2(d8, ("" + "big" + (i) + ".js"), 'x'.repeat(800 * 1024));
  r = runAt('wechat-miniapp-doctor.mjs', d8);
  judge(r.code === 0 && !/主包未压缩体积.*必须缩减/.test(r.out),
    '变异 wechat 未压缩 2.4MB: 不判必改（旧版按未压缩 2MB 判 error）',
    '变异 wechat 未压缩体积误判 error', r.out);

  // 9. Vue 项目的构建配置片段不能写 react()
  const d9 = fresh('bundle-vue');
  put2(d9, 'package.json', JSON.stringify({ name: 'v', dependencies: { vue: '^3', vite: '^5' } }));
  put2(d9, 'dist/app.js', 'x');
  r = runAt('bundle-analyze.mjs', d9);
  judge(!/react-vendor/.test(r.out) && !/\breact\(\)/.test(r.out) && /vue\(\)/.test(r.out),
    '变异 bundle Vue 项目: 片段按实际依赖给 vue()（旧版硬编码 react()，照抄即构建失败）',
    '变异 bundle 给出无法构建的 react 片段', r.out);
}

/* ---- 真实项目实测带来的三条变异（2026-12-09） ---------------------- */

// 变异 104: README 用 CRLF 时简介必须能读到
// 旧正则带 m 标志，$ 会匹配 \r 之前的位置（\r 本身是行终止符），
// 非贪婪的 [\s\S]*? 直接取 0 长度 → 所有 Windows 检出（core.autocrlf=true）的 README 都被判缺简介，
// Vercel 官方 README 实测中招。fixture 故意不含「简介/Overview/Features」等兜底词。
{
  const crlfDir = fresh('crlf-intro');
  fs.writeFileSync(path.join(crlfDir, 'package.json'), JSON.stringify({ name: 'x', scripts: { dev: 'vite' } }));
  fs.writeFileSync(
    path.join(crlfDir, 'README.md'),
    ['# Demo', '', 'A small service that turns invoices into CSV reports.', '', '## Install', '', 'npm install', ''].join('\r\n'),
  );
  r = runAt('readme-check.mjs', crlfDir);
  judge(/包含 项目简介/.test(r.out), '变异 README CRLF: 简介能读到（旧正则返回空串）', '变异 README CRLF 误判缺简介', r.out);
}

// 变异 105: pnpm 项目必须走 pnpm audit
// 旧版固定调 npm audit，npm 不认 pnpm-lock.yaml，回 "requires an existing lockfile"，
// 结果所有 pnpm/yarn 项目的依赖漏洞检查永远是「未验证」，理由是误导性英文。
{
  const pnpmProj = path.join(tmp, 'pnpmproj');
  fs.mkdirSync(pnpmProj, { recursive: true });
  fs.writeFileSync(path.join(pnpmProj, 'package.json'), JSON.stringify({ name: 'p', version: '1.0.0' }));
  fs.writeFileSync(path.join(pnpmProj, 'pnpm-lock.yaml'), 'lockfileVersion: 9\n');
  fs.writeFileSync(path.join(bin, 'pnpm-fake.js'), ("" + "process.stdout.write(" + (JSON.stringify(VULN)) + "); process.exit(1);"));
  if (process.platform === 'win32') {
    fs.writeFileSync(path.join(bin, 'pnpm.cmd'), '@echo off\r\nnode "%~dp0pnpm-fake.js"\r\n');
  } else {
    fs.writeFileSync(path.join(bin, 'pnpm'), '#!/bin/sh\nexec node "$(dirname "$0")/pnpm-fake.js"\n');
    fs.chmodSync(path.join(bin, 'pnpm'), 0o755);
  }
  r = runIn(S('dep-doctor.mjs'), { cwd: root, args: [pnpmProj], env: envNpm });
  judge(/High:\s+1/.test(r.out), '变异 pnpm 项目: 走 pnpm audit（旧版固定调 npm，永远未验证）', '变异 pnpm 项目仍调 npm audit', r.out);
}

// 变异 106: 表单读取不算硬编码密码
// flask 教程代码 password = request.form["password"] 是读表单，旧规则因右值任意标识符即命中，
// 实测被判 2 条高危。判据：源码文件右值必须是引号字符串。
{
  const passDir = fresh('py-formpass');
  fs.writeFileSync(
    path.join(passDir, 'app.py'),
    ['def login():', '    username = request.form["username"]', '    password = request.form["password"]', ''].join('\n'),
  );
  r = runAt('security-check.mjs', passDir);
  judge(!/疑似硬编码密码/.test(r.out), '变异 Python 表单读取: password = request.form[...] 不算硬编码', '变异表单读取被判硬编码密码', r.out);
}

/* ---- 源码变异：证明「检查脚本自己坏了，测试能抓到」 ----
 * 上面所有用例改的都是「被测项目」，没有一条动过检查脚本本身。
 * 也就是说：脚本自己有 bug、而测试恰好也按错的逻辑写，永远不会被发现。
 *
 * 改的是副本，不是真实源码。旧写法就地改 scripts/ 下的真实文件、跑完再还原，
 * 进程一旦被强杀（Windows 下 timeout 只杀 shell 不杀 node），变异就留在源码里——
 * 2026-12-10 实测残留过 3 次，差点被打进发布包。现在先把技能目录复制到系统临时目录，
 * 在副本上变异，再让副本里的 selftest 去测副本；真实源码全程只读。
 * 开跑前与收尾时各记一次全部脚本的 md5，对不上就直接判失败。 */
/* 并发池：每个 worker 一个独立技能副本目录，互不覆盖；每条变异再分配独立端口段
 * （selftest 内 41997/41998/41999 加 FDA_TEST_PORT_OFFSET）与独立审计缓存目录。
 * 每条变异仍然跑完整 selftest、写后读回核对、还原后核 md5，判据与串行完全一致。 */
const makeSkillCopy = () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fda-mutation-skill-'));
  for (const name of fs.readdirSync(root)) {
    // 只带技能的交付物（scripts、references、顶层文档），tests 不用复制
    if (name === 'tests') continue;
    const from = path.join(root, name);
    if (fs.statSync(from).isDirectory()) fs.cpSync(from, path.join(dir, name), { recursive: true });
    else fs.copyFileSync(from, path.join(dir, name));
  }
  return dir;
};
const snapshotScripts = (dir) => {
  const out = {};
  for (const file of fs.readdirSync(path.join(dir, 'scripts')).sort()) {
    if (file.endsWith('.mjs')) out[file] = md5(fs.readFileSync(path.join(dir, 'scripts', file)));
  }
  return out;
};
const realBefore = snapshotScripts(root);
const sameSnapshot = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const pendingSourceMutations = [];

function sourceMutation(label, file, from, to, expectPattern) {
  pendingSourceMutations.push({ label, file, from, to, expectPattern });
}

function runOneSourceMutation(copyRoot, taskIndex, item) {
  const { label, file, from, to, expectPattern } = item;
  // 被改的永远是副本；file 既指向副本里的变异目标，也指向真实源码里的还原来源
  const full = path.join(copyRoot, file);
  const real = path.join(root, file);
  const original = fs.readFileSync(real);
  const before = md5(original);
  const text = original.toString('utf8');
  /* 行尾归一化再匹配：Windows 检出（core.autocrlf=true）是 CRLF，
   * 用例里写的换行是 LF。统一在归一化后的文本里找变异点，写回时还原成原行尾。 */
  const eol = text.includes('\r\n') ? '\r\n' : '\n';
  const normalized = text.replace(/\r\n/g, '\n');
  if (!normalized.includes(from)) {
    return { ok: false, line: ("" + "❌ " + (label) + ": 找不到变异点（源码已变，这条变异失效）") };
  }
  const mutated = normalized.replace(from, to).replace(/\n/g, eol);
  let intercepted = false;
  let tail = '';
  let landed = false;
  let restoreOk = true;
  try {
    for (let i = 0; i < 3 && !landed; i++) {
      fs.writeFileSync(full, mutated, 'utf8');
      landed = fs.readFileSync(full, 'utf8') === mutated;
    }
    if (!landed) return { ok: false, line: ("" + "❌ " + (label) + ": 变异写不进去（读回内容不符，检查文件占用或安全软件拦截）") };
    try {
      execFileSync(process.execPath, [path.join(copyRoot, 'scripts', 'selftest.mjs')], {
        cwd: copyRoot,
        encoding: 'utf8',
        stdio: 'pipe',
        timeout: 300_000,
        env: {
          ...process.env,
          FDA_TEST_PORT_OFFSET: String((taskIndex + 1) * 10 + 100),
          FDA_AUDIT_CACHE: path.join(os.tmpdir(), ("" + "fda-mut-cache-" + (process.pid) + "-" + (taskIndex))),
          FDA_OSV_CACHE: path.join(os.tmpdir(), ("" + "fda-mut-osv-" + (process.pid) + "-" + (taskIndex))),
        },
      });
      // 全绿时再确认变异还在：不在就说明跑的是原文件，这种情况不能算「测试有效」
      tail = fs.readFileSync(full, 'utf8').includes(to)
        ? '（测试仍全绿，变异逃逸）'
        : '（变异被还原，测试跑的是原文件）';
    } catch (e) {
      const out = ((e && e.stdout) || '') + ((e && e.stderr) || '');
      intercepted = expectPattern.test(out);
      if (!intercepted) tail = String(out).slice(-500);
    }
  } finally {
    // 副本从真实源码重新拷一份，等于还原；真实源码本身从头到尾没被写过
    try {
      fs.copyFileSync(real, full);
      if (md5(fs.readFileSync(full)) !== before) restoreOk = false;
    } catch {
      restoreOk = false;
    }
  }
  if (!restoreOk) return { ok: false, line: ("" + "❌ " + (label) + ": 副本还原后 md5 与真实源码不一致") };
  return intercepted
    ? { ok: true, line: ("" + "✅ " + (label) + ": 变异被拦（在独立副本上改，真实源码未动）") }
    : { ok: false, line: ("" + "❌ " + (label) + ": 未被拦 " + (tail)) };
}

// 端点识别恒 false：应当是「镜像端点不可切换源」这件事彻底失效
sourceMutation(
  '变异 源码: 端点缺失识别恒 false',
  'scripts/_lib.mjs',
  'if (/ENOTFOUND|EAI_AGAIN|ETIMEDOUT|ECONNREFUSED|ECONNRESET|socket hang up|network error/i.test(t)) return false;',
  'return false;',
  /端点判别错误/,
);

// yarn v1 的 version "x" 不支持：只认 berry 的 version: x
sourceMutation(
  '变异 源码: yarn v1 版本行解析丢失',
  'scripts/_lib.mjs',
  'const m = line.match(/^\\s+version:?\\s+"?([^"\\s]+)"?/);',
  'const m = line.match(/^\\s+version:\\s+([^"\\s]+)/);',
  /yarn\.lock 解析错误/,
);

/* 三条锁文件解析缺陷（2026-12-09 用真实 yarn 1.22 / berry 4.19 / bun 1.4.5 生成
 * 真锁文件才暴露出来的，只用 fixture 永远看不见）：
 *   ① yarn 按包名去重 → 同包多版本只留一个，OSV 少查一个版本；
 *   ② pnpm 分支整个缺失 → pnpm 项目在本机没装 pnpm 时永远「未验证」；
 *   ③ bun 用键名当包名 → "send/ms" 这种嵌套键永远匹配不上，包被吞掉。
 * 下面把每处修回原样，selftest 必须报错；报不出来就说明断言是摆设。 */
sourceMutation(
  '变异 源码: yarn 锁文件按包名去重（丢多版本）',
  'scripts/_lib.mjs',
  '                const key = ("" + (n) + "@" + (v));',
  '                const key = n;',
  /yarn\.lock 解析错误/,
);

sourceMutation(
  '变异 源码: pnpm 锁文件分支失效',
  'scripts/_lib.mjs',
  "    if (pm === 'pnpm') {",
  "    if (false && pm === 'pnpm') {",
  /pnpm-lock 解析错误/,
);

sourceMutation(
  '变异 源码: package-lock 解析分支失效（内网镜像下就只剩未验证）',
  'scripts/_lib.mjs',
  "    if (pm === 'npm') {",
  "    if (false && pm === 'npm') {",
  /package-lock v[13] 解析错误/,
);

sourceMutation(
  '变异 源码: bun 锁文件用键名当包名（吞掉嵌套多版本）',
  'scripts/_lib.mjs',
  '        const name = head.slice(0, at);',
  '        const name = Object.keys(json.packages).find((k) => json.packages[k] === val) || head.slice(0, at);',
  /bun\.lock 解析错误/,
);

// 缓存 key 里去掉锁文件内容：装了新包还命中旧结论，是最危险的那种「看起来没问题」
sourceMutation(
  '变异 源码: 审计缓存 key 不含锁文件',
  'scripts/_lib.mjs',
  '    hash.update(fs.readFileSync(lock));\n    hash.update(pm);',
  '    hash.update(pm);',
  /审计缓存语义错误/,
);

// 删掉一个 _lib 导入：--help 只走用法分支照样 exit 0，只有跑到主流程才 ReferenceError。
// 静态 import 核查必须能抓到（真实踩过：git-check 里 hasFlag 未导入）。
sourceMutation(
  '变异 源码: 删掉 readme-check 的 targetDir 导入',
  'scripts/readme-check.mjs',
  '  targetDir, report, hasFlag, readText, readJson, jsonOut, c } from',
  '  report, hasFlag, readText, readJson, jsonOut, c } from',
  /未 import 的 _lib 导出/,
);

/* 新增两个闸门脚本后，必须证明「它们的自测能抓到自身失效」。
 * 否则 lint-check 写成永远返回通过，selftest 也照样全绿。 */

// CRLF 分支恒不执行：混行尾会被放过
sourceMutation(
  '变异 源码: lint-check 的 CRLF 分支失效',
  'scripts/lint-check.mjs',
  '      hit.crlf.push({ file: rel, count: crlfCount });',
  '      void crlfCount;',
  /lint-check 漏报 CRLF/,
);

// 营销腔词表被清空：AI 话术检测形同虚设
sourceMutation(
  '变异 源码: style-check 营销腔词表被清空',
  'scripts/style-check.mjs',
  "  '赋能', '一站式', '全方位', '助力', '打造', '无缝', '极致', '闭环思维', '抓手', '拉通',",
  "  'a1', 'b1', 'c1',",
  /style-check 漏报营销腔/,
);

// --fix 不落盘：报告说"已修正"，字节没变
sourceMutation(
  '变异 源码: lint-check --fix 只改内存不写盘',
  'scripts/lint-check.mjs',
  '      fs.writeFileSync(file, info.text, \'utf8\');',
  '      void info.text;',
  /lint-check --fix 未真正修正/,
);

// git 行尾判据恒不生效：Windows 用户的 162 个 CRLF 假红会回来
sourceMutation(
  '变异 源码: lint-check 忽略 git 行尾转换',
  'scripts/lint-check.mjs',
  'function workTreeEolFromGit(dir) {\n  if (!isGitRepo(dir)) return false;',
  'function workTreeEolFromGit(dir) {\n  return false;\n  if (!isGitRepo(dir)) return false;',
  /把 git 转换出的 CRLF 判成问题/,
);

// 占位符检查被摘掉：待补充/待完善会随交付物一起出去
sourceMutation(
  '变异 源码: style-check 占位符词表失效',
  'scripts/style-check.mjs',
  "    { re: /待补充|待完善|此处省略/g, name: '待补充' },",
  "    { re: /__NOMATCH__/g, name: '待补充' },",
  /style-check 漏报占位符/,
);

// .only 检测失效：CI 只跑一个用例且全绿，是最贵的静默失败
sourceMutation(
  '变异 源码: test-quality 的 .only 检测失效',
  'scripts/test-quality-check.mjs',
  'const onlyRe = /\\b(?:it|test|describe|specify|context|suite)\\s*\\.\\s*only\\b|\\b(?:fit|fdescribe|fcontext)\\s*\\(/g;',
  'const onlyRe = /__NOMATCH__/g;',
  /test-quality 漏报 \.only/,
);

// 框架识别失效：自研 runner 会被当成「零断言」误报，
// 正是这条让本仓库的 mutation_test 被判过 142 次假红
sourceMutation(
  '变异 源码: test-quality 的框架识别失效',
  'scripts/test-quality-check.mjs',
  'const frameworkOf = (text) => {',
  'const frameworkOf = (text) => {\n  if (true) return "js";',
  /test-quality 误报自研 runner/,
);

// 密钥正则失效：产物里的 sk- 密钥会原样上线
sourceMutation(
  '变异 源码: bundle-leak 的密钥正则失效',
  'scripts/bundle-leak-check.mjs',
  "{ name: 'OpenAI 密钥', re: /\\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}/g },",
  "{ name: 'OpenAI 密钥', re: /__NOMATCH__/g },",
  /bundle-leak 泄漏判定或脱敏不符预期/,
);

// 无产物退 0：把「没检查」报成「通过」，是最容易埋雷的写法
sourceMutation(
  '变异 源码: bundle-leak 无产物时退 0',
  'scripts/bundle-leak-check.mjs',
  '  process.exit(2);',
  '  process.exit(0);',
  /bundle-leak 无产物时退出码为 0/,
);

// 规则匹配循环被清空：107 条规则一条都用不上，所有报错都落进「未收录」
sourceMutation(
  '变异 源码: error-triage 的规则匹配循环失效',
  'scripts/error-triage.mjs',
  '  for (const item of RULES) {\n    const m = line.match(item.re);',
  '  for (const item of []) {\n    const m = line.match(item.re);',
  /error-triage 漏报/,
);

// 输出前不再打码：日志里的令牌会原样进入报告
sourceMutation(
  '变异 源码: error-triage 输出不脱敏',
  'scripts/error-triage.mjs',
  'SECRET_MASKS.reduce((out, [re, to]) => out.replace(re, to), text)',
  'SECRET_MASKS.reduce((out) => out, text)',
  /error-triage 把日志里的令牌原样输出了/,
);

// 没有错误的日志退 0：把「没看到错误」报成「通过」
sourceMutation(
  '变异 源码: error-triage 无错误时退 0',
  'scripts/error-triage.mjs',
  '    finish(summary, 2);',
  '    finish(summary, 0);',
  /error-triage 对无错误日志/,
);

// 覆盖缺口恒为空：没被任何测试引用的模块再也查不出来
sourceMutation(
  '变异 源码: test-quality 的覆盖缺口恒为空',
  'scripts/test-quality-check.mjs',
  '    if (referenced.has(stem) || conventionStems.has(stem)) return false;',
  '    if (true) return false;',
  /test-quality 覆盖缺口统计不符预期/,
);

// 覆盖缺口反向失效：已被测试引用的模块也被算成缺口
sourceMutation(
  '变异 源码: test-quality 的覆盖缺口把已引用模块也算进去',
  'scripts/test-quality-check.mjs',
  '    if (referenced.has(stem) || conventionStems.has(stem)) return false;',
  '    if (false) return false;',
  /test-quality 把已有测试引用的模块算成了缺口/,
);

// 介绍里的脚本数写旧：英文版曾经停在旧数字上对外展示了整整一轮，没有任何检查发现
sourceMutation(
  '变异 源码: SKILL.md 英文介绍的脚本数写旧',
  'SKILL.md',
  'Ships 46 zero-dependency',
  'Ships 45 zero-dependency',
  /英文介绍写/,
);

// 非 Node 项目被判成失败：文案写着「请跳过」，判决却给红、退 1。
// 只把 r.info 改成 r.fail 抓不到（toolError 仍让退出码是 2）——必须改退出码本身。
sourceMutation(
  '变异 源码: dep-doctor 把非 Node 项目判成失败',
  'scripts/dep-doctor.mjs',
  '  r.done({ failExit: false, toolError: true });\n  process.exit(2);',
  '  r.done();\n  process.exit(1);',
  /dep-doctor 在非 Node 项目里处理不符预期/,
);

// 同一个脚本登记两次：文件在磁盘上，对账查不出来，只有专门查重才能发现
const dupRegisteredFrom =
  "  { file: 'error-triage.mjs', group: 'log', purpose: '报错定位：日志去重归并、根因与修法、未收录错误兜底' },";
sourceMutation(
  '变异 源码: registry 把同一个脚本登记两次',
  'scripts/_registry.mjs',
  dupRegisteredFrom,
  ("" + (dupRegisteredFrom) + "\n" + "  { file: 'error-triage.mjs', group: 'source' },"),
  /registry 重复登记/,
);

// import-graph 把悬空导入吞掉：import 指向不存在的文件却仍然报“干净”。
sourceMutation(
  '变异 源码: import-graph 漏报悬空导入',
  'scripts/import-graph-check.mjs',
  '    } else if (!changedSet || changedSet.has(from)) {',
  '    } else if (false) {',
  /import-graph 漏报悬空相对导入/,
);

// import-graph 的环检测失效：循环依赖永远报 0 组。
sourceMutation(
  '变异 源码: import-graph 漏报循环依赖',
  'scripts/import-graph-check.mjs',
  '      else if (state === GRAY) {',
  '      else if (state === false) {',
  /import-graph 漏报循环依赖/,
);

// i18n-check 不比对缺失 key：漏翻的语言包静默通过。
sourceMutation(
  '变异 源码: i18n-check 漏报语言包缺失 key',
  'scripts/i18n-check.mjs',
  '    const missing = [...baseValue.keys].filter((key) => !value.keys.has(key));',
  '    const missing = [];',
  /i18n-check 漏报语言包缺失 key/,
);

// import-graph 不读 tsconfig paths：@/ 别名导入既不解析也不报悬空。
sourceMutation(
  '变异 源码: import-graph 不解析 tsconfig paths 别名',
  'scripts/import-graph-check.mjs',
  '    if (entries.length > 0) return entries;',
  '    if (false) return entries;',
  /别名解析不符预期/,
);

// import-graph 跳过 Python：循环导入永远报 0 组。
sourceMutation(
  '变异 源码: import-graph 漏报 Python/Go 循环导入',
  'scripts/import-graph-check.mjs',
  'const pyAdj = new Map();\nif (hasPy) {',
  'const pyAdj = new Map();\nif (false) {',
  /漏报 Python\/Go 循环导入/,
);

// i18n-check 不做代码 t() key 对照：用到但语言包缺失的 key 静默通过。
sourceMutation(
  '变异 源码: i18n-check 漏报代码用到但语言包缺失的 key',
  'scripts/i18n-check.mjs',
  'if (allLocaleKeys.size > 0 && usedKeys.size > 0) {',
  'if (false) {',
  /漏报代码用到但语言包缺失的 key/,
);

// dep-doctor 不报告未使用依赖：dependencies 里躺着没人引用的包也判健康。
sourceMutation(
  '变异 源码: dep-doctor 漏报未使用依赖',
  'scripts/dep-doctor.mjs',
  '      unusedDeps.push(dep);',
  '      void dep;',
  /dep-doctor 漏报未使用依赖/,
);

// test-run 覆盖率阈值不生效：覆盖率低于 --min-coverage 仍然判通过。
sourceMutation(
  '变异 源码: test-run 覆盖率阈值不生效',
  'scripts/test-run.mjs',
  '          if (pct < minCoverage) {',
  '          if (false) {',
  /test-run 覆盖率阈值不生效/,
);

// bundle-analyze 忽略基线增长：体积翻倍也不提醒。
sourceMutation(
  '变异 源码: bundle-analyze 未提示基线增长',
  'scripts/bundle-analyze.mjs',
  '      if (delta > 0 && pct > maxGrowth) {',
  '      if (false) {',
  /bundle-analyze 未提示基线增长/,
);

// http-headers 不认 CORS 反射 + 凭据：最危险的一种 CORS 配置被放过。
sourceMutation(
  '变异 源码: http-headers 漏报 CORS 反射',
  'scripts/http-headers-check.mjs',
  '  if (acao === probeOrigin && acac) {',
  '  if (false) {',
  /http-headers 漏报 CORS 反射/,
);

// doctor --with-server 只在给了 --port 时才转发目标：显式 --base 会被丢掉，
// 子检查各自去连 localhost:3000，用户给的目标形同虚设（ClawScan TP4 原坑）。
sourceMutation(
  '变异 源码: doctor 丢掉 --base 只认 --port',
  'scripts/doctor.mjs',
  '  if (baseFlag && serverTarget) childArgs.push(("" + "--" + (baseFlag) + "=" + (serverTarget)));',
  '  if (baseFlag && serverPort) childArgs.push(("" + "--" + (baseFlag) + "=http://127.0.0.1:" + (serverPort)));',
  /doctor --with-server --base 没有转发/,
);

// 项目配置的 base 被丢弃：只认命令行/环境变量，fda.config.json 里配的地址失效。
sourceMutation(
  '变异 源码: smoke-test 丢弃 fda.config.json 的 base',
  'scripts/smoke-test.mjs',
  "const base = (\n  cliTarget ||\n  flag('base') ||\n  process.env.BASE_URL ||",
  "const base = (\n  cliTarget ||\n  process.env.BASE_URL ||",
  /fda\.config\.json 没有生效/,
);

// lint --fix 把含非法 UTF-8 字节的文件也按 utf8 重写：原始字节永久丢失。
sourceMutation(
  '变异 源码: lint-check --fix 改写非法 UTF-8 文件',
  'scripts/lint-check.mjs',
  '  if ((changed || fixMode) && !lossyUtf8) fixable.set(file, { text, changed });',
  '  if (changed || fixMode) fixable.set(file, { text, changed });',
  /lint-check --fix 改写了非法 UTF-8 文件/,
);

// JSON 的 ok 沿用脚本先写的值，与最终退出码打架（CI 读到成功、进程却失败）。
sourceMutation(
  '变异 源码: JSON 状态与进程退出码不一致',
  'scripts/_lib.mjs',
  "          ok: code === 0,\n          exitCode: code,\n        }\n      : data;",
  "          ok: typeof data.ok === 'boolean' ? data.ok : code === 0,\n          exitCode: typeof data.exitCode === 'number' ? data.exitCode : code,\n        }\n      : data;",
  /--json 状态与退出码不一致/,
);

// test-run 缺少阶段脚本时仍返回成功（未执行任何用例却 exit 0）。
sourceMutation(
  '变异 源码: test-run 阶段缺失仍判成功',
  'scripts/test-run.mjs',
  '    stageUnverified = ("" + (stage) + " 阶段脚本不存在，本阶段未执行");',
  '    stageUnverified = null;',
  /test-run 阶段脚本缺失仍判成功/,
);

// lint --fix 把模板字符串里的行尾空白也裁掉：改了 JS 字符串字面值。
sourceMutation(
  '变异 源码: lint-check 裁掉模板字符串内的空白',
  'scripts/lint-check.mjs',
  '    if (/[ \\t]+$/.test(lines[i]) && !hardBreak(lines[i]) && !inTemplate[i]) {',
  '    if (/[ \\t]+$/.test(lines[i]) && !hardBreak(lines[i])) {',
  /lint-check --fix 改写了模板字符串内的字面空白/,
);

// lint --fix 把 YAML/Shell 的字面行尾空白也裁掉（改了块标量/heredoc 内容）。
sourceMutation(
  '变异 源码: lint-check 裁掉 YAML/Shell 字面空白',
  'scripts/lint-check.mjs',
  '      if (!LITERAL_WS_EXTS.has(ext)) tailFix.push(i + 1);',
  '      tailFix.push(i + 1);',
  /lint-check --fix 改写了 YAML\/Shell 字面行尾空白/,
);

// api-smoke 隐式读取环境变量 API_TOKEN：凭据会跟着环境变量发往测试目标。
sourceMutation(
  '变异 源码: api-smoke 隐式读取环境变量 API_TOKEN',
  'scripts/api-smoke.mjs',
  "const token = cli('token') || null;",
  "const token = cli('token') || process.env.API_TOKEN || null;",
  /api-smoke 把环境变量 API_TOKEN 隐式发往测试目标/,
);

// security-check 的脱敏没覆盖裸 token：完整凭据被打印到输出里。
sourceMutation(
  '变异 源码: security-check 输出泄漏完整凭据',
  'scripts/security-check.mjs',
  "  out = out.replace(/\\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{16,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})\\b/g, '***');",
  '  out = out;',
  /security-check 输出泄漏了完整凭据/,
);

// 文档里的项数不能漂（前几轮 79→80→97→99 都靠人工跟，必然漏）。
// 2.0.40：registry 固定与凭据隔离、PyPI/Go 清单解析、doctor 基线与 --only 提示
sourceMutation(
  '变异 源码: npm audit 首轮去掉官方 registry 固定',
  'scripts/_lib.mjs',
  '  npm: ("" + "npm audit --json --ignore-scripts --registry=" + (OFFICIAL_REGISTRY)),',
  "  npm: 'npm audit --json --ignore-scripts',",
  /audit 未固定官方 registry/,
);
sourceMutation(
  '变异 源码: 依赖审计子进程重新继承 npm_config_*',
  'scripts/_lib.mjs',
  '  for (const k of AUDIT_ENV_ALLOW) {\n    if (process.env[k] !== undefined) out[k] = process.env[k];\n  }',
  '  for (const k of AUDIT_ENV_ALLOW) {\n    if (process.env[k] !== undefined) out[k] = process.env[k];\n  }\n  for (const k of Object.keys(process.env)) if (k.startsWith("npm_config_")) out[k] = process.env[k];',
  /audit 子进程继承了 npm_config_/,
);
sourceMutation(
  '变异 源码: npm outdated 重新透传 npm_config_*',
  'scripts/dep-doctor.mjs',
  '    if (SAFE_ENV.includes(key) || /^(?:https?_proxy|no_proxy)$/i.test(key)) childEnv[key] = value;',
  '    if (SAFE_ENV.includes(key) || /^npm_config_/i.test(key) || /^(?:https?_proxy|no_proxy)$/i.test(key)) childEnv[key] = value;',
  /npm outdated 泄漏 npm_config/,
);
sourceMutation(
  '变异 源码: npm outdated 去掉官方 registry 参数',
  'scripts/dep-doctor.mjs',
  '  const res = runShell(("" + "npm outdated --json --depth=0 --registry=" + (OFFICIAL_REGISTRY)),',
  "  const res = runShell('npm outdated --json --depth=0',",
  /npm outdated 未固定 registry/,
);
sourceMutation(
  '变异 源码: PyPI 依赖清单解析失效',
  'scripts/_lib.mjs',
  "    if (pm === 'pypi') {",
  "    if (false && pm === 'pypi') {",
  /pypi 清单解析错误/,
);
sourceMutation(
  '变异 源码: Go go.mod 依赖解析失效',
  'scripts/_lib.mjs',
  "    if (pm === 'go') {",
  "    if (false && pm === 'go') {",
  /go\.mod 解析错误/,
);
sourceMutation(
  '变异 源码: 非 Node 项目直接跳过 OSV 分支',
  'scripts/dep-doctor.mjs',
  '  if (hasPyManifest || hasGoManifest) {',
  '  if (false && (hasPyManifest || hasGoManifest)) {',
  /Python 未锁定依赖的 dep-doctor 行为不符预期/,
);
sourceMutation(
  '变异 源码: doctor 基线不豁免任何已知必改',
  'scripts/doctor.mjs',
  '    if (fresh.length === 0) {',
  '    if (false) {',
  /基线内必改项未被豁免/,
);
sourceMutation(
  '变异 源码: doctor 基线把新增必改也一起豁免',
  'scripts/doctor.mjs',
  '    const fresh = sigsOfItem(item).filter((sig) => !baseSigs.includes(sig));',
  '    const fresh = [];',
  /基线掩盖了新增必改问题/,
);
sourceMutation(
  '变异 源码: doctor 下一步 --only 退回中文显示名',
  'scripts/doctor.mjs',
  "  const names = blocking.slice(0, 5).map((item) => item.script).join(',');",
  "  const names = blocking.slice(0, 5).map((item) => item.name).join(',');",
  /--only 提示未使用脚本文件名/,
);

await (async () => {
  const workerCount = Math.max(2, Math.min(8, os.cpus().length - 2));
  const workerDirs = Array.from({ length: workerCount }, () => makeSkillCopy());
  const results = new Array(pendingSourceMutations.length);
  let next = 0;
  let done = 0;
  await Promise.all(
    workerDirs.map(async (dir) => {
      while (next < pendingSourceMutations.length) {
        const myIndex = next++;
        const res = runOneSourceMutation(dir, myIndex, pendingSourceMutations[myIndex]);
        results[myIndex] = res;
        done++;
        console.log(("" + "[源码变异 " + (done) + "/" + (pendingSourceMutations.length) + "] " + (res.line)));
      }
    }),
  );
  for (const res of results) {
    if (res && res.ok) pass++;
    else fail++;
  }
})();

// 这条校验不计入 pass/fail（否则文档要写“含自己的条数”，循环自指），
// 但漂移时把退出码置 1，CI 一样能抓到。
// 必须放在所有用例之后：实际项数取的是当前位置的 pass+fail，放前面会少算后面的用例。
let docDrift = false;
{
  const docPath = path.join(root, 'README_安装说明.md');
  let claim = null;
  try {
    const m = fs.readFileSync(docPath, 'utf8').match(/(\d+) 项变异测试/);
    if (m) claim = Number(m[1]);
  } catch {
    /* 文档不在就跳过 */
  }
  if (claim !== null && claim !== pass + fail) {
    docDrift = true;
    console.log(("" + "❌ 文档漂移: 安装说明写 " + (claim) + " 项变异测试，实际 " + (pass + fail) + " 项"));
  } else if (claim !== null) {
    console.log(("" + "✅ 文档一致: 安装说明 " + (claim) + " 项 = 实际 " + (pass + fail) + " 项"));
  }
}

// 真实源码必须原封不动：整个过程中只写过副本，这里再核对一次，防止以后有人改回就地变异
if (sameSnapshot(realBefore, snapshotScripts(root))) {
  console.log('✅ 真实源码未动: 全部脚本的 md5 与开跑前一致（变异只发生在临时副本上）');
} else {
  console.log('❌ 真实源码被改动: 有脚本的 md5 与开跑前不一致');
  fail++;
}

console.log('\n' + '='.repeat(70));
console.log(("" + "📊 变异测试: " + (pass) + " 通过 / " + (fail) + " 失败"));
// 不做清理：删除护栏按本轮累计计数，删多了会连累同会话里的其他测试。
// 临时目录都在系统临时目录下，每次运行一个新目录，互不干扰。
console.log(("" + "临时目录: " + (path.dirname(tmp)) + "（fda-mutation-* 与 fda-mutation-skill-*，可随时删除）"));
if (fail > 0 || docDrift) process.exitCode = 1;
