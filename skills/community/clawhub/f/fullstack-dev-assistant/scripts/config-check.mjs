#!/usr/bin/env node
/**
 * 配置管理检查：代码使用的环境变量 vs .env.example、分层配置、配置校验、敏感文件
 *
 * 用法:
 *   node config-check.mjs
 *   node config-check.mjs --strict   # 模板缺 key 也视为失败
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  hasFlag,
  walkFiles,
  readText,
  readTextAsync,
  readJson,
  envFileHasRealSecret,
  isGitRepo,
  gitTrackedFiles,
  runPool,
  IO_CONCURRENCY,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('⚙️  配置管理检查');
const strict = hasFlag('strict');

/* 1. 代码里用到的 key ------------------------------------------------ */
const files = walkFiles(cwd, {
  exts: ['.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.vue', '.svelte', '.py', '.go', '.rs', '.java'],
  maxFiles: 4000,
});
const contents = await runPool(files, async (file) => (await readTextAsync(file)) || '', IO_CONCURRENCY);
const used = new Set();
for (const text of contents) {
  for (const match of text.matchAll(/process\.env\.([A-Z_][A-Z0-9_]*)/g)) used.add(match[1]);
  for (const match of text.matchAll(/os\.environ\[['"]([A-Z_][A-Z0-9_]*)['"]\]/g)) used.add(match[1]);
  for (const match of text.matchAll(/import\.meta\.env\.([A-Z_][A-Z0-9_]*)/g)) used.add(match[1]);
}
r.info(("" + "扫描 " + (files.length) + " 个文件，发现 " + (used.size) + " 个环境变量引用"));

/* 2. .env.example ---------------------------------------------------- */
r.section('环境变量模板');
const trackedDotEnv = isGitRepo(cwd)
  ? gitTrackedFiles(cwd).filter((file) => /(^|\/)\.env(\.|$)/.test(file) && !/\.(example|sample|template)$/.test(file))
  : [];
const envRealSecret = trackedDotEnv.some((file) => envFileHasRealSecret(readText(path.join(cwd, file)) || ''));
const badEnvFiles = trackedDotEnv.filter((file) => envFileHasRealSecret(readText(path.join(cwd, file)) || ''));
const example = ['.env.example', '.env.sample', '.env.template']
  .map((file) => path.join(cwd, file))
  .find((file) => fs.existsSync(file));
if (!example) {
  const isMiniapp = fs.existsSync(path.join(cwd, 'project.config.json'));
  if (isMiniapp) {
    r.info('小程序项目通常不使用 .env.example（密钥走开发者工具/后台配置）');
  } else if (used.size === 0) {
    r.info('代码未引用环境变量，无需 .env.example');
  } else if (trackedDotEnv.length > 0 && !envRealSecret) {
    r.info('以跟踪的 .env 作为默认值模板（未发现真实密钥），可代替 .env.example');
  } else if (envRealSecret) {
    r.fail('.env 被跟踪且疑似含真实密钥（改用 .env.example）');
  } else {
    r.fail('缺少 .env.example（别人无法知道需要哪些配置）');
  }
} else {
  const declared = new Set(
    (readText(example) || '')
      .split('\n')
      .map((line) => line.match(/^\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=/))
      .filter(Boolean)
      .map((match) => match[1]),
  );
  /* 平台注入的变量不该要求写进 .env.example：它们由部署平台在运行时生成，
   * 让用户手填一个平台自己算出来的 URL 是错的。
   * 实测 vercel/commerce 的 VERCEL_PROJECT_PRODUCTION_URL 被判「.env.example 缺少」。 */
  const PLATFORM_INJECTED =
    /^(VERCEL|NEXT_PUBLIC_VERCEL|NETLIFY|CF_PAGES|GITHUB_|RENDER|RAILWAY|FLY_|AWS_LAMBDA|K_SERVICE|GAE_|FUNCTIONS_|WEBSITE_|K_REVISION|PORT$)/i;
  const missing = [...used].filter((key) => !declared.has(key) && !PLATFORM_INJECTED.test(key));
  const extra = [...declared].filter((key) => !used.has(key));
  if (missing.length === 0) r.ok(("" + ".env.example 覆盖全部 " + (used.size) + " 个变量"));
  else {
    const message = ("" + ".env.example 缺少: " + (missing.join(', ')));
    if (strict) r.fail(message);
    else r.warn(message);
  }
  if (extra.length > 0) r.info(("" + ".env.example 中有 " + (extra.length) + " 个未被代码直接引用（可能给部署用）"));
}

const layered = ['.env.development', '.env.test', '.env.production', '.env.local']
  .filter((file) => fs.existsSync(path.join(cwd, file)));
r.check(layered.length > 0, layered.length ? ("" + "分层配置: " + (layered.join(', '))) : '没有分层环境文件（单 .env 也可接受）', 'warn');

/* 3. 敏感文件 -------------------------------------------------------- */
r.section('敏感文件');
if (fs.existsSync(path.join(cwd, '.env')) && isGitRepo(cwd)) {
  if (envRealSecret) r.fail(("" + ".env 被跟踪且疑似含真实密钥: " + (trackedDotEnv.join(', '))));
  else if (trackedDotEnv.length > 0) r.warn(("" + "跟踪了 .env（作为默认值模板，未发现真实密钥）: " + (trackedDotEnv.join(', '))));
  else r.ok('.env 未被 Git 跟踪');
} else {
  r.info('未发现 .env 或非 Git 仓库');
}

/* 4. 启动校验与本地配置 ---------------------------------------------- */
r.section('配置校验');
const allText = contents.join('\n');
const pkg = readJson(path.join(cwd, 'package.json'));
const deps = pkg.ok ? { ...(pkg.data.dependencies || {}), ...(pkg.data.devDependencies || {}) } : {};
const validated =
  /(REQUIRED_ENV|requiredEnv|required_env|envalid|envSchema|BaseSettings|zod[\s\S]{0,80}env)/i.test(allText)
  || Boolean(deps['@fastify/env']) || /@fastify\/env|register\(\s*env/i.test(allText);
r.check(validated, '启动时校验必填配置', 'warn');
const fdaConfig = path.join(cwd, 'fda.config.json');
if (fs.existsSync(fdaConfig)) {
  const parsed = readJson(fdaConfig);
  if (parsed.ok) r.ok('fda.config.json 是合法 JSON');
  else r.fail(("" + "fda.config.json 无法解析: " + (parsed.error)));
} else {
  r.info('没有 fda.config.json（可用它保存默认 base/jobs/timeout）');
}

jsonOut({ used: [...used], example: example ? path.relative(cwd, example) : null, tracked: isGitRepo(cwd) });

// strict 必须交给 done()：在 done 之前直接写 process.exitCode，会被 done 里的三态重算覆盖掉
r.done({
  exitWhen: strict && r.counts.warn > 0,
  extra: ['', c.gray('配置管理目标：一处定义、分层覆盖、密钥不进仓库、启动时校验。')],
});
