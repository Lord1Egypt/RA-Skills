#!/usr/bin/env node
/**
 * 一键体检：按项目类型运行适用检查，并行执行、汇总阻塞项，可输出报告
 *
 * 用法:
 *   node doctor.mjs                      # 交付前常规体检（默认并行）
 *   node doctor.mjs --full               # 额外跑构建与测试
 *   node doctor.mjs --with-server        # 额外跑冒烟/性能/SEO/可访问性（服务已启动）
 *   node doctor.mjs --changed            # 代码类检查只扫 Git 变更文件（提交前用）
 *   node doctor.mjs --no-cache           # 依赖审计强制重查，不用 24h 内的缓存
 *   node doctor.mjs --jobs 4             # 并行度（--serial 等价 --jobs 1）
 *   node doctor.mjs --only security,git  # 只跑匹配的检查
 *   node doctor.mjs --skip docker,seo    # 跳过匹配的检查
 *   node doctor.mjs --fail-on advisory   # CI 中把建议项也当失败
 *   node doctor.mjs --report artifacts/doctor.md
 *   node doctor.mjs --json-only           # CI：只输出 JSON
 *   node doctor.mjs --fix                # 只生成 .env.example 这类安全文件
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import {
  targetDir,
  flag,
  hasFlag,
  c,
  detectProject,
  jsonOut,
  isTTY,
  runPool,
  killPid,
  writeReport,
  JSON_ONLY,
  JSON_OUT,
} from './_lib.mjs';
import { GROUPS, groupOf, groupOrder } from './_registry.mjs';

const log = (...parts) => {
  if (!JSON_OUT) console.log(...parts);
};

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const cwd = targetDir();
const project = detectProject(cwd);
const full = hasFlag('full');
const withServer = hasFlag('with-server');
const changed = hasFlag('changed');
const noCache = hasFlag('no-cache');
const fix = hasFlag('fix');
const verbose = hasFlag('verbose');
const timeoutRaw = flag('timeout', 180);
const timeoutSeconds = Number(timeoutRaw);
if (!Number.isFinite(timeoutSeconds) || timeoutSeconds <= 0) {
  console.error(`❌ --timeout 需要正数秒，收到: ${timeoutRaw}`);
  console.error('用法: node scripts/doctor.mjs --timeout 180');
  process.exit(2);
}
const timeout = timeoutSeconds * 1000;
const jobsRaw = flag('jobs', 0);
if (hasFlag('jobs') && String(jobsRaw) !== '0' && !Number.isFinite(Number(jobsRaw))) {
  console.error(`❌ --jobs 需要正整数，收到: ${jobsRaw}`);
  process.exit(2);
}
const jobs = hasFlag('serial')
  ? 1
  : Math.max(1, Math.min(Number(flag('jobs', 0)) || 6, Math.max(2, os.cpus().length)));

const exists = (file) => fs.existsSync(path.join(cwd, file));
const hasDetailDoc = () => {
  for (const dir of ['docs/design', 'docs/detailed-design', 'docs/detail']) {
    const full = path.join(cwd, dir);
    if (!fs.existsSync(full)) continue;
    try {
      if (fs.readdirSync(full).some((name) => /detail|详细/i.test(name))) return true;
    } catch {
      /* ignore */
    }
  }
  return false;
};
const hasDep = (...names) => {
  const pkg = project.pkg || {};
  const deps = { ...(pkg.dependencies || {}), ...(pkg.devDependencies || {}) };
  return names.some((name) => deps[name]);
};

const CHANGED_AWARE = new Set(['security-check.mjs', 'code-quality.mjs', 'i18n-check.mjs']);
// 服务类检查必须拿到同一个地址，否则它们各自去连默认 3000，
// 服务明明跑在 4321 也会被判“未验证”。
const SERVER_AWARE = {
  'smoke-test.mjs': 'base',
  'seo-check.mjs': 'base',
  'accessibility-check.mjs': 'base',
  'api-smoke.mjs': 'base',
  'perf-check.mjs': 'base',
};
const serverPortFlag = flag('port');
const serverPort = serverPortFlag && serverPortFlag !== true ? String(serverPortFlag) : null;

// 各检查的触发条件清单集中在这里：写在 onlyIf 里会把 CHECKS 撑成一屏宽的行，
// 提取后每个条件都能单独读、单独改。
const DOCKER_FILES = ['Dockerfile', 'docker-compose.yml', 'compose.yml', 'compose.yaml'];
const DB_FILES = ['prisma/schema.prisma', 'drizzle.config.ts', 'drizzle.config.js',
  'alembic.ini', 'migrations', 'prisma/migrations'];
const DB_DEPS = ['prisma', '@prisma/client', 'drizzle-orm', 'typeorm', 'sequelize', 'knex'];
const CI_FILES = ['.github/workflows', '.gitlab-ci.yml', 'Jenkinsfile',
  '.circleci', 'azure-pipelines.yml', 'bitbucket-pipelines.yml'];
const OPENAPI_FILES = ['openapi.json', 'openapi.yaml', 'openapi.yml',
  'swagger.json', 'swagger.yaml', 'swagger.yml',
  'api/openapi.json', 'api/openapi.yaml',
  'docs/openapi.json', 'docs/openapi.yaml'];
const SERVER_DEPS = ['fastify', 'express', 'koa', '@nestjs/core', 'hono', '@hapi/hapi', 'restify'];
const SERVER_FILES = ['src/server.ts', 'src/server.js', 'server'];
const I18N_DIRS = ['locales', 'i18n', 'src/locales'];
const DESIGN_DIRS = ['docs/design', 'docs/specs', '.specs'];
const ADR_DIRS = ['docs/adr', 'docs/decisions'];
const TEST_DIRS = ['tests', 'test', '__tests__', 'e2e', 'spec'];
// 只认会送到浏览器的那一层产物；.next/server 与 output/server 不在此列。
const BUNDLE_DIRS = ['dist', 'build', 'out', '.next/static', '.output/public', '.svelte-kit/output/client'];
// 包管理器安装失败时留在项目根目录的日志：下一次安装成功也不会自动删掉
const ERROR_LOGS = ['yarn-error.log', 'npm-debug.log', 'pnpm-debug.log'];
const anyExists = (list) => list.some(exists);
const isNode = () => project.type === 'node';
const hasBuildScript = () => full && isNode() && Boolean(project.scripts.build);
const hasTests = () => isNode() ? anyExists(TEST_DIRS) || Boolean(project.scripts.test) : anyExists(TEST_DIRS);
const hasBundle = () => anyExists(BUNDLE_DIRS);
const hasErrorLog = () => anyExists(ERROR_LOGS);

const CHECKS = [
  { name: '环境诊断', script: 'env-doctor.mjs', required: true },
  { name: 'Git 规范', script: 'git-check.mjs', required: true, onlyIf: () => exists('.git') },
  { name: '依赖健康度', script: 'dep-doctor.mjs', required: true, onlyIf: isNode },
  { name: '安全扫描', script: 'security-check.mjs', required: true },
  // 产物泄漏：源码扫干净了，VITE_/NEXT_PUBLIC_ 前缀、source map、未替换的 env 仍在产物里。
  { name: '产物泄漏', script: 'bundle-leak-check.mjs', required: false, onlyIf: hasBundle },
  // 根目录留着 yarn-error.log / npm-debug.log：上一次安装或构建是失败的，没人看过原因
  { name: '报错日志', script: 'error-triage.mjs', required: false, onlyIf: hasErrorLog },
  { name: '代码质量', script: 'code-quality.mjs', required: false, onlyIf: isNode },
  // 测试质量：查 .only 残留、零断言、固定 sleep。跑测试永远发现不了这些。
  { name: '测试质量', script: 'test-quality-check.mjs', required: false, onlyIf: hasTests },
  // 编码格式是客观标准（BOM/CRLF/行长），但把它设成必改会让刚接手的项目一进来就红，
  // 所以默认只报建议；本技能自己的发布门禁用 lint-check --strict 卡死。
  { name: '编码规范', script: 'lint-check.mjs', required: false, onlyIf: () => Boolean(project.type) },
  { name: 'Docker 配置', script: 'docker-check.mjs', required: false, onlyIf: () => anyExists(DOCKER_FILES) },
  { name: 'README 完整性', script: 'readme-check.mjs', required: true },
  { name: '设计文档', script: 'design-check.mjs', required: false, onlyIf: () => anyExists(DESIGN_DIRS) },
  { name: '数据迁移', script: 'db-check.mjs', required: false, onlyIf: () => anyExists(DB_FILES) || hasDep(...DB_DEPS) },
  { name: 'CI/CD', script: 'ci-check.mjs', required: false, onlyIf: () => anyExists(CI_FILES) },
  { name: 'API 契约', script: 'api-contract-check.mjs', required: false, onlyIf: () => anyExists(OPENAPI_FILES) },
  { name: '可运维性', script: 'ops-check.mjs', required: false, onlyIf: () => hasDep(...SERVER_DEPS) || anyExists(SERVER_FILES) },
  { name: '详细设计', script: 'detail-check.mjs', required: false, onlyIf: hasDetailDoc },
  { name: '版本管理', script: 'release-check.mjs', required: false, onlyIf: () => isNode() || project.type === 'python' },
  { name: '配置管理', script: 'config-check.mjs', required: false, onlyIf: () => Boolean(project.type) },
  { name: '决策记录', script: 'adr-check.mjs', required: false, onlyIf: () => anyExists(ADR_DIRS) },
  { name: '微信小程序', script: 'wechat-miniapp-doctor.mjs', required: true, onlyIf: () => project.miniapp },
  {
    name: 'AI 应用',
    script: 'ai-app-check.mjs',
    required: false,
    onlyIf: () => project.type === 'node' && hasDep('openai', '@anthropic-ai/sdk', 'ai', 'langchain', 'llamaindex'),
  },
  { name: '国际化', script: 'i18n-check.mjs', required: false, onlyIf: () => anyExists(I18N_DIRS) },
  { name: '构建检查', script: 'build-check.mjs', required: true, exclusive: true, onlyIf: hasBuildScript },
  { name: '测试执行', script: 'test-run.mjs', required: false, exclusive: true, onlyIf: () => full && isNode() },
  { name: '冒烟测试', script: 'smoke-test.mjs', required: true, onlyIf: () => withServer },
  { name: '性能基线', script: 'perf-check.mjs', required: false, onlyIf: () => withServer },
  { name: 'SEO 检查', script: 'seo-check.mjs', required: false, onlyIf: () => withServer },
  { name: '可访问性', script: 'accessibility-check.mjs', required: false, onlyIf: () => withServer },
];

// 不适用（onlyIf 为假）的检查也要出现在结果里并标 na：
// 既让用户看到“这项没做”，也不会把“没做”混成“未验证”去阻塞交付。
const applicableNow = CHECKS.filter((check) => !check.onlyIf || check.onlyIf());
const notApplicable = CHECKS.filter((check) => check.onlyIf && !check.onlyIf());

const parseList = (value) =>
  String(value ?? '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
const only = parseList(flag('only'));
const skip = parseList(flag('skip'));
const failOn = String(flag('fail-on', 'blocking'));
const matches = (check, list) => list.some((item) => check.name.includes(item) || check.script.includes(item));
const filtered = [...applicableNow, ...notApplicable]
  .filter((check) => only.length === 0 || matches(check, only))
  .filter((check) => !matches(check, skip));

if (filtered.length === 0) {
  console.error(c.red('❌ 没有匹配的检查项，--only / --skip 可能写错了'));
  console.error(`   可用检查: ${CHECKS.map((item) => item.name).join(', ')}`);
  process.exit(2);
}
const selected = filtered.filter((check) => !notApplicable.includes(check));
const skippedChecks = filtered.filter((check) => notApplicable.includes(check));

log(c.bold('🩺 全栈项目体检'));
log('='.repeat(64));
log(`目录: ${cwd}`);
log(`项目: ${project.type || 'unknown'}${project.name ? ` / ${project.name}` : ''}`);
log(
  `模式: ${withServer ? '含服务检查' : '常规'}${full ? ' + 构建/测试' : ''}${changed ? ' + 仅变更文件' : ''}${fix ? ' + 自动修复' : ''}`,
);
log(`检查项: ${selected.length}　并行度: ${jobs}\n`);
if (withServer && !serverPort) {
  log(c.yellow('提示：--with-server 未指定 --port，服务类检查会去连默认 3000；端口不同请加 --port <端口>'));
}

function runCheck(check) {
  const scriptPath = path.join(scriptDir, check.script);
  if (!fs.existsSync(scriptPath)) {
    return Promise.resolve({ ok: false, exitCode: 2, status: 'unverified', output: `脚本缺失: ${check.script}`, seconds: 0, warnings: 0 });
  }
  const args = [scriptPath];
  if (changed && CHANGED_AWARE.has(check.script)) args.push('--changed');
  // 目前只有依赖审计有缓存（外部 audit 一次 15s+），只给它转发
  if (noCache && check.script === 'dep-doctor.mjs') args.push('--no-cache');
  // 子脚本默认也走精简（不重复罗列建议项）；doctor --verbose 要全量就得转发下去
  if (verbose) args.push('--verbose');
  const baseFlag = SERVER_AWARE[check.script];
  if (baseFlag && serverPort) args.push(`--${baseFlag}=http://127.0.0.1:${serverPort}`);

  return new Promise((resolve) => {
    const started = Date.now();
    // cwd 用 skill 目录而不是目标项目：目标项目的 package.json 语法坏掉时，
    // Node 会在加载脚本前就抛 "Invalid package config"，子检查会连环崩。
    // 目标目录通过 FDA_TARGET_DIR 传，子脚本的 targetDir() 优先读它。
    const child = spawn(process.execPath, args, {
      cwd: scriptDir,
      windowsHide: true,
      env: { ...process.env, NO_COLOR: '1', FDA_TARGET_DIR: cwd },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let output = '';
    let settled = false;
    const finish = (ok, extra = '', exitCode = null) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      const text = output + extra;
      const warnings = (text.match(/^\s*(?:⚠️|\[WARN\])/gm) || []).length;
      // 三态：0 通过 / 1 有必改项 / 2 未验证（含超时、工具缺失、脚本自身退出 2）
      // exit 2 分两种：脚本自己说“不适用”（na，不阻塞）和“没拿到证据”（unverified，阻塞）
      const status = ok ? 'pass' : exitCode !== 2 ? 'fail' : /不适用/.test(text) ? 'na' : 'unverified';
      resolve({ ok, exitCode, status, output: text, warnings, seconds: (Date.now() - started) / 1000 });
    };
    const timer = setTimeout(() => {
      killPid(child.pid);
      // 超时=没跑完，属未验证；required 项仍按阻塞处理（fail-closed）
      finish(false, `\n[超时 ${timeout / 1000}s，已终止]`, 2);
    }, timeout);
    child.stdout.on('data', (chunk) => {
      output += chunk.toString();
      if (output.length > 2_000_000) output = output.slice(-1_000_000);
    });
    child.stderr.on('data', (chunk) => {
      output += chunk.toString();
      if (output.length > 2_000_000) output = output.slice(-1_000_000);
    });
    child.on('error', (error) => finish(false, `\n[启动失败: ${error.message}]`, 2));
    child.on('close', (code) => finish(code === 0, '', typeof code === 'number' ? code : 2));
  });
}

const results = [];
const report = (check, result) => {
  results.push({ ...check, ...result });
  const mark = result.status === 'unverified'
    ? c.yellow('未验证')
    : result.status === 'na'
      ? c.gray('不适用')
      : result.ok ? c.green('通过') : c.red('未通过');
  /* 通过项只在终端里当进度打：人在等的时候需要看到「还在跑」。
   * 非 TTY（AI 调用 / 管道 / CI 采集）下通过项纯属噪音——上层只关心
   * 有问题的项，逐行 8 条「通过 xxx 0.2s」直接变成 token 消耗。 */
  if (!isTTY && result.ok && result.status !== 'unverified') return;
  log(`  ${mark.padEnd(10)} ${check.name.padEnd(12)} ${result.seconds.toFixed(1)}s`);
};

/* 不适用项（不跑脚本，直接记 na）
 * 默认不逐行打印：17 行「不适用 xxx 0.0s」对判断毫无信息量（都是 0.0s、
 * 都不是问题），却在整份输出里占约 1/3 篇幅。汇总里用一行给出数量与名单。 */
for (const check of skippedChecks) {
  results.push({
    ...check,
    ok: true,
    pass: true,
    status: 'na',
    exitCode: 2,
    warnings: 0,
    seconds: 0,
    output: '不适用：当前项目不满足该检查的前置条件',
  });
}

/* 先并行跑普通检查，构建/测试这类会写文件的串行跑 */
const parallelChecks = selected.filter((check) => !check.exclusive);
const exclusiveChecks = selected.filter((check) => check.exclusive);

log(c.bold('并行检查'));
await runPool(
  parallelChecks,
  async (check) => {
    const result = await runCheck(check);
    report(check, result);
    return result;
  },
  jobs,
);
if (parallelChecks.length === 0) log('  （无）');

if (exclusiveChecks.length > 0) {
  log(c.bold('\n串行检查（会读写产物）'));
  for (const check of exclusiveChecks) {
    report(check, await runCheck(check));
  }
}

/* 明细 --------------------------------------------------------------- */
const ordered = [...selected, ...skippedChecks]
  .map((check) => results.find((item) => item.script === check.script))
  .filter(Boolean);

log('\n' + '='.repeat(64));
log(c.bold('\n失败项明细'));
const failures = ordered.filter((item) => !item.ok);
if (failures.length === 0) {
  log('（无）');
} else {
  for (const item of failures) {
    log(`\n${c.red(`▼ ${item.name}`)}  ${c.gray(`node scripts/${item.script}`)}`);
    const lines = item.output.split('\n').filter((line) => line.trim());
    /* 默认只留「能定位根因」的行：❌/⚠️ 问题行、修复/建议指令、必须处理清单。
     * 子脚本里的 ✅ 通过行（如「未发现废弃依赖」「锁文件: pnpm-lock.yaml」）
     * 对已判定失败的检查没有增量信息，整段贴进来会把真正的原因埋掉。
     * --verbose 想看原始全量输出时再贴。 */
    const important = lines.filter((line) =>
      /❌|⚠️|修复|建议|未验证|不适用|Error|error|缺失|未找到|无法/.test(line)
      // 子脚本自己的分区标题与计数行：doctor 会重新汇总，留着只是重复
      && !/^(必须处理|建议改进):?\s*$/.test(line.trim())
      && !/^✅ 通过 \d+/.test(line.trim()),
    );
    const body = verbose ? lines : important.length > 0 ? important : lines.slice(0, 8);
    body.forEach((line) => log(`  ${line}`));
    if (verbose && lines.length > important.length) {
      log(c.gray(`  （全量 ${lines.length} 行；--verbose 与默认一致时说明无冗余行）`));
    }
    if (!verbose && important.length > 0 && lines.length > important.length) {
      log(c.gray(`  … 略去 ${lines.length - important.length} 行（通过项/装饰行），完整输出: node scripts/${item.script}`));
    }
  }
}

/* 自动修复 ----------------------------------------------------------- */
if (fix) {
  log('\n' + '='.repeat(64));
  log(c.bold('\n自动修复'));
  if (exists('.env') && !exists('.env.example')) {
    const result = spawnSync(process.execPath, [path.join(scriptDir, 'env-template.mjs')], {
      cwd: scriptDir,
      encoding: 'utf8',
      stdio: 'inherit',
      env: { ...process.env, FDA_TARGET_DIR: cwd },
    });
    if (result.status === 0) log('已生成 .env.example');
  } else {
    log('没有可自动修复的项（只自动生成本地模板文件，不改业务代码）');
  }
}

/* 汇总 --------------------------------------------------------------- */
log('\n' + '='.repeat(64));
log(c.bold('\n汇总'));
const naItems = ordered.filter((item) => item.status === 'na');
const markOf = (item) =>
  item.status === 'unverified'
    ? c.yellow('未验证')
    : item.status === 'na'
      ? c.gray('不适用')
      : !item.ok
        ? item.required ? c.red('阻塞') : c.yellow('建议')
        : item.warnings > 0 ? c.yellow('有建议') : c.green('通过');
/* 按脚本分组显示：25 个检查平铺时看不出哪些属于同一类，
 * 分组后「源码扫描 8 项全绿、执行类 2 项未跑」一眼可见。
 * 分组定义在 _registry.mjs（单一事实源），未登记的脚本会被单独点出来。
 * 默认只列需要关注的分组项：上面「并行检查」已逐行报过每一项状态，
 * 汇总再全列一遍是重复；全绿的分组压成一行「3 项全绿」。--verbose 全列。 */
const ranItems = ordered.filter((item) => item.status !== 'na');
/* 判「干净」只看状态，不比颜色字符串：noColor / TTY 差异下颜色结果不稳定 */
const isClean = (item) => item.status === 'pass' && item.ok && !item.warnings;
if (verbose) {
  for (const key of groupOrder) {
    const inGroup = ranItems.filter((item) => groupOf(item.script) === key);
    if (inGroup.length === 0) continue;
    log(c.gray(`  [${GROUPS[key].label}]`));
    for (const item of inGroup) {
      log(`    ${markOf(item)}  ${item.name.padEnd(12)} ${item.seconds.toFixed(1)}s${item.warnings ? `  (${item.warnings} 条建议)` : ''}`);
    }
  }
} else {
  /* 默认汇总只留「需要动手的」和「计数」：
   * 上面「并行检查」已经逐行报过每一项的状态和耗时，这里再全列一遍是纯重复。
   * 真正的信息增量只有两点——哪些必须修、建议散在哪几类。 */
  const blockingItems = ranItems.filter((item) => !item.ok || item.status === 'unverified');
  for (const item of blockingItems) {
    log(`  ${markOf(item).padEnd(8)} ${item.name}${item.seconds ? ` ${item.seconds.toFixed(1)}s` : ''}`);
  }
  const advItems = ranItems.filter((item) => isClean(item) === false && item.ok && item.status === 'pass');
  if (advItems.length > 0) {
    const byGroup = groupOrder
      .map((key) => [GROUPS[key].label, advItems.filter((item) => groupOf(item.script) === key).length])
      .filter(([, n]) => n > 0);
    log(c.gray(`  建议 ${advItems.length} 项（${byGroup.map(([label, n]) => `${label} ${n}`).join(' / ')}）`));
  }
  const cleanCount = ranItems.filter(isClean).length;
  if (cleanCount > 0) {
    /* 通过项不再逐行打印，但覆盖范围必须可查：否则「通过 8 项」是个黑盒，
     * 没人知道到底查了哪 8 项。压成一行，信息不丢，篇幅只占一行的量。 */
    log(c.gray(`  通过 ${cleanCount} 项: ${ranItems.filter(isClean).map((item) => item.name).join('、')}`));
  }
}
const ungrouped = ranItems.filter((item) => !groupOf(item.script));
if (ungrouped.length > 0) {
  log(c.yellow(`  [未登记] ${ungrouped.map((item) => item.script).join(', ')} —— 在 _registry.mjs 里补登记，否则分组会漏`));
  for (const item of ungrouped) {
    log(`    ${markOf(item)}  ${item.name.padEnd(12)} ${item.seconds.toFixed(1)}s`);
  }
}
if (naItems.length > 0) {
  /* 名单默认不给：17 个未检查项的名字对「接下来做什么」没有指导价值，
   * 真要确认某项是否被跳过，加 --verbose 看全量。 */
  log(
    c.gray(
      verbose
        ? `  不适用 ${naItems.length} 项: ${naItems.map((item) => item.name).join('、')}（前置条件不满足，未检查）`
        : `  不适用 ${naItems.length} 项（前置条件不满足，未检查；--verbose 看名单）`,
    ),
  );
}
// 统计口径只算“真的跑了”的检查：把不适用算进分母会让“通过 25/25”变成假繁荣
const ran = ordered.filter((item) => item.status !== 'na');
const passedCount = ran.filter((item) => item.ok).length;
const failedRequired = ordered.filter((item) => item.status === 'fail' && item.required);
const failedOptional = ordered.filter((item) => item.status === 'fail' && !item.required);
const unverifiedRequired = ordered.filter((item) => item.status === 'unverified' && item.required);
// 必改项“未验证”同样阻塞：拿不到证据就不能判通过（fail-closed）
const blocking = [...failedRequired, ...unverifiedRequired];
const advisory = ordered.filter((item) => (item.status === 'fail' && !item.required) || item.warnings > 0);
const totalSeconds = ordered.reduce((sum, item) => sum + item.seconds, 0).toFixed(1);
const unverifiedNote = unverifiedRequired.length ? `（其中未验证 ${unverifiedRequired.length}）` : '';
log(
  `\n通过 ${passedCount}/${ran.length}　阻塞 ${blocking.length}${unverifiedNote}` +
    `　建议 ${advisory.length}　总耗时 ${totalSeconds}s`,
);

const advisoryFail = failOn === 'advisory' || hasFlag('fail-on-advisory');
if (blocking.length > 0 || (advisoryFail && advisory.length > 0)) {
  log(
    c.red(
      advisoryFail && blocking.length === 0
        ? '\n❌ 存在建议项（--fail-on advisory 视为失败）。'
        : unverifiedRequired.length > 0 && failedRequired.length === 0
          ? '\n❌ 必改项未能验证（证据缺失，不判通过）。'
          : '\n❌ 存在阻塞项，修完再交付。',
    ),
  );
  // 退出码三态：只有“必改项拿不到证据”时是 2；真有缺陷才是 1。
  // 否则 CI 会把“没装 npm/没网”当成“代码有问题”。
  const onlyUnverified = failedRequired.length === 0 && unverifiedRequired.length > 0 && !(advisoryFail && advisory.length > 0);
  process.exitCode = onlyUnverified ? 2 : 1;
} else if (advisory.length > 0) {
  log(c.yellow('\n⚠️ 无阻塞项，建议项按需处理。'));
} else {
  log(c.green('\n🎉 全部通过。'));
}

const payload = {
  title: '全栈项目体检',
  dir: cwd,
  project: project.type,
  generatedAt: new Date().toISOString(),
  options: { full, withServer, changed, jobs, only, skip, failOn },
  summary: {
    total: ran.length,
    passed: passedCount,
    requiredFailed: failedRequired.length,
    optionalFailed: failedOptional.length,
    requiredUnverified: unverifiedRequired.length,
    advisory: advisory.length,
    blocking: blocking.length,
    notApplicable: ordered.filter((item) => item.status === 'na').length,
  },
  notRun: ordered.filter((item) => item.status === 'na').map((item) => item.name),
  results: ordered.map((item) => ({
    name: item.name,
    script: item.script,
    ok: item.ok,
    pass: item.ok,
    status: item.status,
    exitCode: item.exitCode ?? null,
    required: Boolean(item.required),
    warnings: item.warnings || 0,
    seconds: Number(item.seconds.toFixed(2)),
  })),
};
jsonOut(payload);
if (flag('report')) {
  const file = writeReport(flag('report'), payload);
  log(c.gray(`\n报告已写入 ${file}`));
}

if (isTTY && !hasFlag('json')) {
  log(c.gray('\n提示：服务启动后加 --with-server；提交前可用 --changed 只扫变更文件。'));
}
