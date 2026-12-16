#!/usr/bin/env node
/**
 * 依赖健康度检查：废弃包、锁文件一致性、Node 版本要求、安全漏洞
 *
 * 用法: node dep-doctor.mjs [--offline] [--size] [--json]
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  readJson,
  detectPackageManager,
  auditDependencies,
  dependencySizes,
  hasFlag,
  humanSize,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🩺 依赖健康度检查');

const pkgFile = path.join(cwd, 'package.json');
if (!fs.existsSync(pkgFile)) {
  // 没有 package.json 不是缺陷，是「这项检查不适用」：文案本身就写着「请跳过此检查」。
  // 判 ❌ 退 1 会让用户在自己项目里第一次跑就被吓一跳，doctor 也会把「不适用」记成「未验证」。
  r.info('未找到 package.json，本项不适用。这不是 Node 项目，跳过依赖检查。');
  // toolError: true 让 done() 自己算成 exit 2，JSON 里的 exitCode 也就跟着是 2；
  // 用 process.exit(2) 会绕过 done() 的码，JSON 仍写 0（实测）。
  r.done({ failExit: false, toolError: true });
  process.exit(2);
}

const parsed = readJson(pkgFile);
if (!parsed.ok) {
  r.fail(`package.json 无法解析：${parsed.error}`);
  r.done();
  process.exit(1);
}
const pkg = parsed.data;
const deps = { ...(pkg.dependencies || {}), ...(pkg.devDependencies || {}) };
const depCount = Object.keys(deps).length;
r.info(`依赖 ${depCount} 个（dependencies + devDependencies）`);

/* 1. 废弃/不推荐依赖 -------------------------------------------------- */
const DEPRECATED = {
  request: '已废弃，改用 undici / node-fetch',
  'request-promise': '已废弃，改用 undici / axios',
  'babel-eslint': '已废弃，改用 @babel/eslint-parser',
  tslint: '已停止维护，统一用 ESLint + typescript-eslint',
  'ts-jest': '如已用 Vitest 则不需要；否则改用 @swc/jest',
  moment: '停止维护，建议 dayjs / date-fns',
  jquery: '现代前端几乎不需要',
  gulp: '工作流已过时，建议 Vite / Rollup',
  'node-sass': '已废弃，改用 sass（dart-sass）',
  fibers: '不支持 Node 16+',
  'querystring': 'Node 内置 querystring 已不推荐，用 URLSearchParams',
  'core-js@2': '版本过旧，按需引入 core-js 3',
};

r.section('废弃依赖');
let deprecatedHits = 0;
for (const [dep, reason] of Object.entries(DEPRECATED)) {
  if (deps[dep]) {
    r.warn(`${dep}: ${reason}`);
    deprecatedHits++;
  }
}
if (deprecatedHits === 0) r.ok('未发现已知废弃依赖');

/* 2. 锁文件 / 包管理器 ----------------------------------------------- */
r.section('锁文件');
const locks = ['pnpm-lock.yaml', 'package-lock.json', 'yarn.lock', 'bun.lockb'].filter((f) =>
  fs.existsSync(path.join(cwd, f)),
);
const detectedPm = detectPackageManager(cwd);
if (locks.length === 0) {
  r.warn('没有锁文件，依赖版本不可复现，建议提交锁文件');
} else if (locks.length > 1) {
  r.fail(`同时存在多个锁文件: ${locks.join(', ')}`);
} else {
  r.ok(`锁文件: ${locks[0]}`);
  const expected = {
    'pnpm-lock.yaml': 'pnpm',
    'package-lock.json': 'npm',
    'yarn.lock': 'yarn',
    'bun.lockb': 'bun',
  }[locks[0]];
  if (expected && detectedPm !== expected) {
    r.warn(`包管理器是 ${detectedPm}，但锁文件来自 ${expected}，建议统一`);
  }
}

/* 3. Node 版本要求 ---------------------------------------------------- */
r.section('运行时约束');
if (pkg.engines && pkg.engines.node) {
  r.info(`engines.node: ${pkg.engines.node}`);
} else {
  r.warn('package.json 未声明 engines.node，协作时容易出现 Node 版本不一致');
}
if (pkg.packageManager) r.info(`packageManager: ${pkg.packageManager}`);

/* 4. 安全漏洞 --------------------------------------------------------- */
r.section('安全漏洞');
const audit = auditDependencies(cwd, { noCache: hasFlag('no-cache') });
let auditUnverified = false;
// 顺序很重要：audit 失败时 skipped 也是 true，先判 ok，
// 否则“查不到”会被打成“跳过”，最后变成一句轻飘飘的“健康”。
if (!audit.ok) {
  auditUnverified = true;
  r.warn(`依赖漏洞未能验证：${audit.reason}（查不到不等于没有漏洞）`);
} else if (audit.skipped) {
  r.info(`跳过 npm audit：${audit.reason}`);
} else {
  const { critical, high, moderate, low, total } = audit.counts;
  const unknown = audit.counts.unknown || 0;
  // 说清楚这次结论是怎么来的：换了途径就得让用户知道，否则「没漏洞」的结论来源不明
  if (audit.cache) {
    const mins = Math.max(1, Math.round(audit.cache.ageSec / 60));
    r.info(`结论来自 ${mins} 分钟前的缓存（锁文件与审计逻辑都没变；--no-cache 可强制重查）`);
  }
  if (audit.via === 'osv') {
    // 两种情况都会走到 OSV：本机没装包管理器，或者装了但 audit 端点/网络不给结论
    const why = audit.fallbackReason
      ? `${audit.pm} audit 未给出结论（${audit.fallbackReason}）`
      : `本机没装 ${audit.pm}`;
    r.info(`${why}，改用锁文件直接查 OSV（${audit.lockPackages} 个包 / ${audit.advisories} 条安全通报）`);
  } else if (audit.via === 'registry-retry') {
    r.info(`当前 registry 不提供审计接口，已改用官方源 ${audit.registry} 查询`);
  }
  if (total === 0) {
    r.ok('未发现已知漏洞（0 critical / 0 high）');
  } else {
    const worst = critical + high;
    const unk = unknown > 0 ? ` / 严重度未知: ${unknown}` : '';
    /* 单位是「包」不是「通报条目」：同一包常有 2–3 条通报，按条目报会把数字放大
     * 2–3 倍（实测 vercel/commerce：pnpm 报 15 条 / 我们报 7 个包，包集合逐个相同）。
     * 用户要升级的是包，所以先给「受影响包总数」，再说其中多少个高危——
     * 只写「32 个包存在高危」而括号里 4+28+11+3=46，前后数字对不上，比不给还糟。 */
    if (worst > 0) {
      r.fail(
        `发现 ${total} 个包受影响，其中 ${worst} 个高危（Critical: ${critical} / High: ${high} / Moderate: ${moderate} / Low: ${low}${unk}）`,
      );
    } else {
      r.warn(
        `发现 ${total} 个包存在中低危漏洞（Critical: 0 / High: 0 / Moderate: ${moderate} / Low: ${low}${unk}；按受影响包计数）`,
      );
    }
    // 修复建议必须是本机能执行的：本机没装那个包管理器时，别让用户去跑不存在的命令
    r.note(
      audit.via === 'osv'
        ? audit.fallbackReason
          ? `修复：按上面的清单逐个升级受影响的包（${audit.pm} 能装包，只是查不了漏洞）`
          : `修复：逐个升级受影响的包（本机没装 ${audit.pm}，无法用它执行 audit fix），改完重跑本检查`
        : `修复：${detectedPm} audit fix（先看 npm audit 详情，避免破坏性升级）`,
    );
  }
}

/* 5. 体积与重复依赖建议 ----------------------------------------------- */
r.section('依赖体积');
if (!hasFlag('size')) {
  r.info('体积统计默认关闭（大项目耗时），需要时加 --size');
} else if (!fs.existsSync(path.join(cwd, 'node_modules'))) {
  r.info('node_modules 未安装，跳过体积统计');
} else {
  const sizes = dependencySizes(cwd, deps);
  r.note('体积前 10（含其嵌套依赖，仅供参考）：');
  sizes
    .slice(0, 10)
    .forEach((item, index) =>
      r.note(`${String(index + 1).padStart(2)}. ${item.dep.padEnd(28)} ${humanSize(item.bytes)}`),
    );
}

jsonOut({ dependencies: depCount, locks, packageManager: detectedPm });

r.done({
  toolError: auditUnverified,
  extra: [
    '',
    c.gray('建议：大版本升级前看 CHANGELOG，先在分支上验证，不要盲目 npm update。'),
  ],
});
