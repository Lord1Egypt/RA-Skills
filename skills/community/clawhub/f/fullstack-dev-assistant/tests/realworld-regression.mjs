#!/usr/bin/env node
/**
 * 真实项目回归：拿 11 个真实开源仓库（8 种技术栈）当基线，验证检查结论不漂移。
 *
 * 为什么需要它：上一版所有用例都是自造夹具，夹具是按「我以为的项目长什么样」造的，
 * 所以 CRLF 正则失效、pnpm audit 调错命令这类缺陷永远测不出来——它们只在真实仓库上暴露。
 * 四个项目跑过一次就完事，等于只有一次性验收，没有回归。
 *
 * 锁什么：项目类型 / 阻塞项名称集合 / 必改未验证数 —— 这三项是「结论」。
 * 不锁什么：上游 commit（天天变）、检查项总数、建议项数（检查项会增删）。
 *
 * 用法：
 *   node tests/realworld-regression.mjs              # 首次会 clone 到系统临时目录
 *   node tests/realworld-regression.mjs --dir <路径>  # 指定克隆缓存目录
 *   node tests/realworld-regression.mjs --refresh    # 丢掉缓存重新 clone（验证最新上游）
 *   node tests/realworld-regression.mjs --update     # 用当前结果重写基线
 *   node tests/realworld-regression.mjs --only expressjs-express  # 只跑一个（改脚本后快速验证）
 *   node tests/realworld-regression.mjs --json       # 机器可读
 * 退出码：0=与基线一致 1=有漂移 2=环境不具备（无 git / 无网络 / 无 Node）
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const BASELINE = path.join(root, 'tests', 'realworld-baseline.json');
const argv = process.argv.slice(2);
const has = (f) => argv.includes(f);
const AS_JSON = has('--json');
const REFRESH = has('--refresh');
const UPDATE = has('--update');
const dirArg = argv.indexOf('--dir');
const onlyArg = argv.indexOf('--only');
const only = onlyArg >= 0 ? argv[onlyArg + 1] : null;
const cacheDir =
  dirArg >= 0 && argv[dirArg + 1] ? path.resolve(argv[dirArg + 1]) : path.join(os.tmpdir(), 'fda-realworld-baseline');

const baseline = JSON.parse(fs.readFileSync(BASELINE, 'utf8'));
const log = (...a) => {
  if (!AS_JSON) console.log(...a);
};

/** 确保仓库存在；返回 { ok, why } */
function ensureRepo(dir, repo) {
  if (REFRESH && fs.existsSync(dir)) fs.rmSync(dir, { recursive: true, force: true });
  if (fs.existsSync(path.join(dir, '.git'))) return { ok: true };
  fs.mkdirSync(dir, { recursive: true });
  const r = spawnSync('git', ['clone', '--depth', '1', '-q', repo, dir], {
    encoding: 'utf8',
    timeout: 300_000,
  });
  if (r.status !== 0) return { ok: false, why: (r.stderr || r.error?.message || 'git clone 失败').trim().slice(0, 160) };
  return { ok: true };
}

/** 跑体检并解析 JSON；返回 null 表示拿不到结论 */
function runDoctor(dir) {
  const r = spawnSync(process.execPath, [path.join(root, 'scripts', 'doctor.mjs'), '--json-only'], {
    cwd: root,
    encoding: 'utf8',
    timeout: 600_000,
    env: { ...process.env, FDA_TARGET_DIR: dir, NO_COLOR: '1' },
  });
  const text = (r.stdout || '').trim();
  try {
    return JSON.parse(text);
  } catch {
    // doctor 崩栈或被杀时 stdout 不是 JSON，取最后一个完整对象兜底
    const i = text.indexOf('{');
    if (i >= 0) {
      try {
        return JSON.parse(text.slice(i));
      } catch {
        /* 落到 null */
      }
    }
    return null;
  }
}

function commitOf(dir) {
  const r = spawnSync('git', ['-C', dir, 'rev-parse', '--short', 'HEAD'], { encoding: 'utf8', timeout: 20_000 });
  return (r.stdout || '').trim() || 'unknown';
}

const results = [];
let failed = 0;
let warned = 0;

const cases = only ? baseline.cases.filter((c) => c.id === only) : baseline.cases;
if (!cases.length) {
  console.error(("" + "❌ --only " + (only) + " 不匹配任何基线项目。可选：" + (baseline.cases.map((c) => c.id).join(', '))));
  process.exit(2);
}

log(("" + "真实项目回归 · " + (cases.length) + " 个项目 · 缓存 " + (cacheDir)));
log('');

for (const c of cases) {
  const dir = path.join(cacheDir, c.id);
  const got = ensureRepo(dir, c.repo);
  if (!got.ok) {
    log(("" + "⏭  " + (c.id) + "  无法获取仓库：" + (got.why)));
    results.push({ id: c.id, status: 'skip', why: got.why });
    failed++;
    continue;
  }
  const commit = commitOf(dir);
  const d = runDoctor(dir);
  if (!d) {
    log(("" + "⏭  " + (c.id) + "  体检未返回 JSON（环境问题，不判漂移）"));
    results.push({ id: c.id, status: 'skip', why: 'doctor 无 JSON 输出' });
    failed++;
    continue;
  }

  const blocking = (d.results || [])
    .filter((x) => x.status === 'fail' && x.required)
    .map((x) => x.name)
    .sort();
  const optionalFails = (d.results || [])
    .filter((x) => x.status === 'fail' && !x.required)
    .map((x) => x.name)
    .sort();
  const actual = {
    projectType: d.project,
    blocking,
    requiredUnverified: d.summary?.requiredUnverified ?? 0,
    exitCode: d.exitCode,
    optionalFails,
  };
  const expect = {
    projectType: c.projectType,
    blocking: [...c.blocking].sort(),
    requiredUnverified: c.requiredUnverified,
    exitCode: c.exitCode,
    optionalFails: [...(c.optionalFails || [])].sort(),
  };

  const hardDiffs = [];
  if (actual.projectType !== expect.projectType)
    hardDiffs.push(("" + "项目类型 " + (expect.projectType) + " → " + (actual.projectType)));
  if (JSON.stringify(actual.blocking) !== JSON.stringify(expect.blocking))
    hardDiffs.push(("" + "阻塞项 [" + (expect.blocking.join(',')) + "] → [" + (actual.blocking.join(',')) + "]"));
  if (actual.requiredUnverified !== expect.requiredUnverified)
    hardDiffs.push(("" + "必改未验证 " + (expect.requiredUnverified) + " → " + (actual.requiredUnverified)));

  const softDiffs = [];
  if (JSON.stringify(actual.optionalFails) !== JSON.stringify(expect.optionalFails))
    softDiffs.push(("" + "建议项失败 [" + (expect.optionalFails.join(',')) + "] → [" + (actual.optionalFails.join(',')) + "]"));
  if (commit !== c.commitAtRecord) softDiffs.push(("" + "上游 " + (c.commitAtRecord) + " → " + (commit) + "（内容变了，结论未必该变）"));

  const status = hardDiffs.length ? 'drift' : softDiffs.length ? 'warn' : 'ok';
  if (status === 'drift') failed++;
  if (status === 'warn') warned++;

  const icon = status === 'ok' ? '✅' : status === 'warn' ? '⚠️ ' : '❌';
  log(("" + (icon) + " " + (c.id) + "  阻塞 " + (blocking.length) + " · 未验证 " + (actual.requiredUnverified) + " · exit " + (actual.exitCode)));
  for (const x of hardDiffs) log(("" + "     漂移: " + (x)));
  for (const x of softDiffs) log(("" + "     提示: " + (x)));

  results.push({ id: c.id, status, commit, actual, expect, hardDiffs, softDiffs });
}

const okCount = results.filter((r) => r.status === 'ok').length;
const driftCount = results.filter((r) => r.status === 'drift').length;
const skipCount = results.filter((r) => r.status === 'skip').length;

if (UPDATE && driftCount === 0) {
  const next = { ...baseline, recordedAt: new Date().toISOString().slice(0, 10), cases: [] };
  for (const c of baseline.cases) {
    const r = results.find((x) => x.id === c.id);
    if (!r || !r.actual) {
      next.cases.push(c);
      continue;
    }
    next.cases.push({
      ...c,
      commitAtRecord: r.commit,
      projectType: r.actual.projectType,
      blocking: r.actual.blocking,
      requiredUnverified: r.actual.requiredUnverified,
      exitCode: r.actual.exitCode,
      optionalFails: r.actual.optionalFails,
    });
  }
  fs.writeFileSync(BASELINE, JSON.stringify(next, null, 2) + '\n', 'utf8');
  log('');
  log(("" + "基线已更新：" + (path.relative(root, BASELINE))));
}

if (AS_JSON) {
  console.log(JSON.stringify({ ok: failed === 0, okCount, driftCount, skipCount, warned, results }, null, 2));
} else {
  log('');
  log(("" + "合计：一致 " + (okCount) + " / 漂移 " + (driftCount) + " / 跳过 " + (skipCount) + (warned ? ("" + " / 提示 " + (warned)) : '')));
  if (failed) log('有漂移或无法跑：先判断是脚本回归，还是上游项目本身变了（看提交记录）。');
}

process.exit(failed ? 1 : 0);
