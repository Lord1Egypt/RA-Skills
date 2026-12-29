#!/usr/bin/env node
/**
 * 真实锁文件验证：让真包管理器生成锁文件，再核对解析结果。
 *
 * 为什么单独一个脚本：selftest 必须零依赖，只能用内联 fixture 验格式，
 * 而 fixture 永远是我「以为」的格式。实测教训（2026-12-09）：
 *   · bun.lock 把嵌套多版本记成 "父包/包名"（"send/ms": ["ms@2.1.3", …]），
 *     用键名匹配 "<键名>@" 前缀永远对不上，包被静默吞掉；
 *   · yarn.lock 同一个包多版本时是多个独立块，按包名去重只留一个；
 *   · pnpm-lock v9 的块头带 peer 后缀 "debug@4.4.3(supports-color@8.1.1)"，
 *     不剥离就把 "4.4.3(supports-color@8.1.1)" 当版本号去查，必然查不到。
 * 这三处只有跑真工具才会暴露。
 *
 * 用法:
 *   node tests/lockfile-real.mjs
 *   FDA_YARN=<本机 yarn.js 绝对路径> FDA_BUN=<本机 bun 可执行文件> node tests/lockfile-real.mjs
 *
 * 需要网络（要真装依赖）。缺哪个工具就跳过哪一项，跳过不算失败。
 * 退出码: 0=全部实测项一致（含跳过） 1=有解析遗漏/多余
 */
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const lib = await import(pathToFileURL(path.join(root, 'scripts', '_lib.mjs')).href);

const c = {
  ok: (s) => ("" + "\u001b" + "[32m" + (s) + "\u001b" + "[0m"),
  bad: (s) => ("" + "\u001b" + "[31m" + (s) + "\u001b" + "[0m"),
  dim: (s) => ("" + "\u001b" + "[2m" + (s) + "\u001b" + "[0m"),
};

/** 扫描 node_modules 实体包，作为与锁文件解析结果对照的「真值」 */
function scanInstalled(dir, depth = 0, out = new Set()) {
  if (depth > 6) return out;
  let entries = [];
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const entry of entries) {
    if (!entry.isDirectory() || entry.name === '.bin' || entry.name.startsWith('.')) continue;
    if (entry.name.startsWith('@')) {
      scanInstalled(path.join(dir, entry.name), depth, out);
      continue;
    }
    const pj = path.join(dir, entry.name, 'package.json');
    try {
      const json = JSON.parse(fs.readFileSync(pj, 'utf8'));
      if (json.name && json.version) out.add(("" + (json.name) + "@" + (json.version)));
    } catch {
      /* 没有 package.json 的目录跳过 */
    }
    const nested = path.join(dir, entry.name, 'node_modules');
    if (fs.existsSync(nested)) scanInstalled(nested, depth + 1, out);
  }
  return out;
}

const sh = (cmd, args, opts = {}) =>
  spawnSync(cmd, args, { encoding: 'utf8', timeout: 900_000, windowsHide: true, ...opts });

const deps = { lodash: '^4.17.21', express: '^4.18.0' };
let pass = 0;
let fail = 0;
const skipped = [];

function judge(name, dir, pm) {
  const pkgs = lib.readLockPackages(dir, pm);
  if (!pkgs) {
    console.log(c.bad(("" + "❌ " + (name) + ": 解析返回 null（锁文件读不出依赖清单）")));
    fail++;
    return;
  }
  const parsed = new Set(pkgs.map((x) => ("" + (x.name) + "@" + (x.version))));
  const truth = scanInstalled(path.join(dir, 'node_modules'));
  const missing = [...truth].filter((t) => !parsed.has(t));
  const extra = [...parsed].filter((t) => !truth.has(t));
  const multi = Object.entries(
    pkgs.reduce((acc, x) => ({ ...acc, [x.name]: [...(acc[x.name] || []), x.version] }), {}),
  ).filter(([, v]) => v.length > 1);
  if (truth.size === 0) {
    console.log(c.dim(("" + "⏭  " + (name) + ": 没有实体 node_modules，跳过对照")));
    skipped.push(name);
    return;
  }
  // 只要求「不漏」：锁文件可能记录未实体化的 optional/peer 依赖，多出来不算错
  if (missing.length === 0) {
    const extraNote = extra.length ? c.dim(("" + "（另有 " + (extra.length) + " 个仅锁文件有，属正常）")) : '';
    const multiNote = multi.length ? c.dim(("" + "，多版本 " + (multi.map(([k, v]) => ("" + (k) + ":" + (v.join('/')))).join(' ')))) : '';
    console.log(c.ok(("" + "✅ " + (name) + ": " + (parsed.size) + " 个包，实体 " + (truth.size) + " 个全部覆盖" + (multiNote) + (extraNote))));
    pass++;
  } else {
    console.log(c.bad(("" + "❌ " + (name) + ": 漏 " + (missing.length) + " 个（" + (missing.slice(0, 6).join(', ')) + "）")));
    fail++;
  }
}

function makeProject(tag, extra = {}) {
  const dir = path.join(os.tmpdir(), ("" + "fda-lock-real-" + (tag) + "-" + (Date.now())));
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(
    path.join(dir, 'package.json'),
    JSON.stringify({ name: ("" + "probe-" + (tag)), version: '1.0.0', private: true, dependencies: deps }),
  );
  for (const [file, body] of Object.entries(extra)) fs.writeFileSync(path.join(dir, file), body);
  return dir;
}

/* ---------- yarn 1.x ---------- */
// 只认环境变量：脚本随包分发，不能写死开发机的工具路径（发布门禁会判泄漏）
const yarnBin = process.env.FDA_YARN || null;
if (yarnBin) {
  const dir = makeProject('yarnv1');
  const r = sh(process.execPath, [yarnBin, 'install', '--silent', '--ignore-scripts'], { cwd: dir });
  if (r.status === 0) judge('yarn 1.x', dir, 'yarn');
  else {
    console.log(c.bad(("" + "❌ yarn 1.x: install 失败 " + ((r.stderr || '').slice(-200)))));
    fail++;
  }
} else {
  skipped.push('yarn 1.x');
  console.log(c.dim('⏭  yarn 1.x: 未找到（FDA_YARN 可指定 bin/yarn.js 路径）'));
}

/* ---------- yarn berry（4.x） ---------- */
if (yarnBin) {
  const dir = makeProject('yarnberry');
  // set version 会把项目和 release 写进上级目录，所以先确认目录里已有 yarn.lock 占位
  fs.writeFileSync(path.join(dir, 'yarn.lock'), '');
  const setv = sh(process.execPath, [yarnBin, 'set', 'version', '4.9.2'], { cwd: dir });
  const rel = path.join(dir, '.yarn', 'releases');
  const release = fs.existsSync(rel) ? fs.readdirSync(rel).find((f) => f.endsWith('.cjs')) : null;
  if (setv.status === 0 && release) {
    fs.writeFileSync(
      path.join(dir, '.yarnrc.yml'),
      ("" + "yarnPath: .yarn/releases/" + (release) + "\n" + "nodeLinker: node-modules" + "\n" + "enableGlobalCache: false" + "\n"),
    );
    const r = sh(process.execPath, [path.join(rel, release), 'install'], { cwd: dir });
    if (r.status === 0) judge('yarn berry 4.x', dir, 'yarn');
    else {
      console.log(c.bad(("" + "❌ yarn berry: install 失败 " + ((r.stderr || '').slice(-200)))));
      fail++;
    }
  } else {
    skipped.push('yarn berry 4.x');
    console.log(c.dim(("" + "⏭  yarn berry: set version 失败（" + ((setv.stderr || '').slice(0, 120)) + "）")));
  }
}

/* ---------- bun ---------- */
const bunBin = process.env.FDA_BUN || null;
if (bunBin) {
  const dir = makeProject('bun');
  const r = sh(bunBin, ['install', '--ignore-scripts'], { cwd: dir });
  if (r.status === 0) judge('bun 1.x', dir, 'bun');
  else {
    console.log(c.bad(("" + "❌ bun: install 失败 " + ((r.stderr || '').slice(-200)))));
    fail++;
  }
} else {
  skipped.push('bun 1.x');
  console.log(c.dim('⏭  bun 1.x: 未找到（FDA_BUN 可指定 bun.exe 路径）'));
}

/* ---------- pnpm（用现成真实锁文件，不额外装） ----------
 * 不在脚本里猜项目路径：本机哪有 pnpm-lock.yaml 只有调用者知道。
 * 传 --pnpm <目录> 即可，不给就跳过。 */
{
  const at = process.argv.indexOf('--pnpm');
  const pnpmDir = at > 0 ? process.argv[at + 1] : null;
  if (!pnpmDir) {
    skipped.push('pnpm');
    console.log(c.dim('⏭  pnpm: 未指定样本（--pnpm <含 pnpm-lock.yaml 的目录>）'));
  } else if (!fs.existsSync(path.join(pnpmDir, 'pnpm-lock.yaml'))) {
    console.log(c.bad(("" + "❌ pnpm: " + (pnpmDir) + " 下没有 pnpm-lock.yaml")));
    fail++;
  } else {
    const pkgs = lib.readLockPackages(pnpmDir, 'pnpm');
    if (pkgs && pkgs.length > 0) {
      console.log(c.ok(("" + "✅ pnpm 真实锁文件: " + (pkgs.length) + " 个包")));
      pass++;
    } else {
      console.log(c.bad('❌ pnpm 真实锁文件解析为空'));
      fail++;
    }
  }
}

console.log('\n' + '='.repeat(64));
console.log(("" + "📊 真实锁文件验证: " + (pass) + " 通过 / " + (fail) + " 失败" + (skipped.length ? ("" + " / " + (skipped.length) + " 跳过") : '')));
if (fail > 0) process.exitCode = 1;
