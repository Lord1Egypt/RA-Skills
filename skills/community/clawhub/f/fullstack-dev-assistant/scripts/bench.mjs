#!/usr/bin/env node
/**
 * 性能基准：生成一个临时项目，测量扫描脚本与 doctor 的耗时，便于对比优化前后。
 *
 * 用法:
 *   node bench.mjs                # 800 个文件
 *   node bench.mjs --files 2000
 *   node bench.mjs --keep         # 保留临时项目，便于用其它参数复测
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { report, flag, hasFlag, args, tmpDir, dirSize, humanSize, c } from './_lib.mjs';

// bench 自己生成临时项目，不接受目标目录。
// 静默忽略位置参数会让 bench /some/project 看起来像“测了那个项目”，实际测的是自己造的样本——典型假证据。
const strayArgs = args.positional.filter((item) => typeof item === 'string' && !item.startsWith('-'));
if (strayArgs.length > 0) {
  console.error(("" + "❌ bench 不接受位置参数（它会自己生成临时项目）: " + (strayArgs.join(' '))));
  console.error('   调文件数请用 --files <N>；要测真实项目请用 doctor.mjs / selftest.mjs。');
  process.exit(2);
}

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const count = Math.max(50, Number(flag('files', 800)));
const root = tmpDir('fda-bench');
const r = report('⏱️  性能基准');

const filler = [
  'export function add(a, b) { return a + b; }',
  'export const list = [1, 2, 3].map((x) => x * 2);',
  'export async function load(id) { const res = await fetch(\x60/api/${id}\x60); return res.json(); }',
  'export interface User { id: string; name: string; email?: string }',
  'const cache = new Map();',
];

fs.mkdirSync(path.join(root, 'src'), { recursive: true });
fs.writeFileSync(path.join(root, 'package.json'), JSON.stringify({ name: 'bench-app', version: '1.0.0' }));
fs.writeFileSync(
  path.join(root, 'README.md'),
  '# bench\n\n## 安装\nnpm install\n\n## 启动\nnpm run dev\n访问 http://localhost:3000\n',
);

for (let i = 0; i < count; i++) {
  const lines = [("" + "// module " + (i))];
  for (let j = 0; j < 40; j++) lines.push(filler[(i + j) % filler.length]);
  if (i % 4 === 0) lines.push(("" + "console.log(\"debug " + (i) + "\");"));
  if (i % 7 === 0) lines.push(("" + "// TODO: refactor module " + (i)));
  if (i % 11 === 0) lines.push(("" + "const title" + (i) + " = \"这是一个硬编码的中文标题\";"));
  // 假密钥运行时拼，避免本仓库自身被密钥扫描/钩子误判
  if (i % 50 === 0) lines.push(("" + "const apiKey = \"sk-\" + \"" + ('abcdefghijklmnopqrstuvwxyz') + "\" + " + (i) + ";"));
  if (i % 13 === 0) lines.push('const x: any = 1;');
  fs.writeFileSync(path.join(root, 'src', ("" + "mod" + (i) + ".ts")), lines.join('\n'));
}
const bytes = dirSize(path.join(root, 'src')).bytes;

r.info(("" + "临时项目: " + (root)));
r.info(("" + "文件数: " + (count) + "　源码目录: " + (humanSize(bytes))));

const CASES = [
  ['security-check.mjs', ['--offline', '--no-color']],
  ['code-quality.mjs', ['--no-color']],
  ['i18n-check.mjs', ['--no-color']],
  ['doctor.mjs', ['--offline', '--no-color']],
  ['doctor.mjs', ['--offline', '--no-color', '--serial']],
];

const runs = Math.max(1, Number(flag('runs', 2)));
const rows = [];
for (const [script, args] of CASES) {
  let best = Infinity;
  let lastStatus = 0;
  for (let i = 0; i < runs; i++) {
    const started = Date.now();
    const result = spawnSync(process.execPath, [path.join(scriptDir, script), ...args], {
      cwd: root,
      encoding: 'utf8',
      timeout: 600_000,
      maxBuffer: 20 * 1024 * 1024,
      windowsHide: true,
      env: { ...process.env, NO_COLOR: '1', FDA_OFFLINE: '1', FDA_NO_EMOJI: '1' },
    });
    best = Math.min(best, Date.now() - started);
    lastStatus = result.status;
  }
  const label = ("" + (script) + " " + (args.filter((a) => a !== '--no-color').join(' '))).trim();
  rows.push({ case: label, ms: best, ok: lastStatus === 0 });
  r.ok(("" + (label) + ": " + (best) + " ms（" + (runs) + " 次取最好，exit " + (lastStatus) + "）"));
}

r.section('结果');
const base = rows[0].ms;
for (const row of rows) {
  const perFile = (row.ms / count).toFixed(2);
  r.note(("" + (row.case.padEnd(40)) + " " + (String(row.ms).padStart(6)) + " ms   " + (perFile) + " ms/文件"));
}
const serial = rows.find((row) => row.case.includes('--serial'));
const parallel = rows.find((row) => row.case === 'doctor.mjs  --offline');
if (serial && parallel && parallel.ms < serial.ms) {
  r.ok(("" + "doctor 并行比串行快 " + (((1 - parallel.ms / serial.ms) * 100).toFixed(0)) + "%（" + (serial.ms) + " → " + (parallel.ms) + " ms）"));
}

if (!hasFlag('keep')) {
  fs.rmSync(root, { recursive: true, force: true });
  r.info('已清理临时项目（--keep 可保留）');
}

r.done({
  failExit: false,
  extra: ['', c.gray('说明：含 Node 启动开销；对比不同版本时使用同一台机器和相同 --files。')],
});
