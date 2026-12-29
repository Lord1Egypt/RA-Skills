#!/usr/bin/env node
/**
 * Git 规范检查：.gitignore、敏感文件、大文件、用户配置、工作区状态
 *
 * 用法: node git-check.mjs [--max-size 10]
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  readText,
  envFileHasRealSecret,
  isGitRepo,
  git,
  gitTrackedFiles,
  gitUserConfig,
  humanSize,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🌿 Git 仓库规范检查');

if (!isGitRepo(cwd)) {
  r.fail('当前目录不是 Git 仓库');
  r.done();
  process.exit(1);
}
r.ok('是 Git 仓库');

// 跟踪的 .env 可能是“默认值模板”（如 fastify 全栈模板），先判定一次供后续复用
const trackedEnvFiles = gitTrackedFiles(cwd).filter(
  (file) => /(^|\/)\.env(\.|$)/.test(file) && !/\.(example|sample|template)$/.test(file),
);
const envRealSecret = trackedEnvFiles.some((file) => envFileHasRealSecret(readText(path.join(cwd, file)) || ''));
const envTemplateTracked = trackedEnvFiles.length > 0 && !envRealSecret;

const isNode = fs.existsSync(path.join(cwd, 'package.json'));
const isGo = fs.existsSync(path.join(cwd, 'go.mod'));

/* 1. .gitignore ------------------------------------------------------- */
r.section('.gitignore');
const ignoreFile = path.join(cwd, '.gitignore');
const required = isNode
  ? [
      ['node_modules', true],
      ['.env', true],
      ['dist', false],
      ['build', false],
    ]
  : isGo
    ? [
        ['.env', true],
        ['vendor', false],
        ['bin', false],
      ]
    : [
        ['.env', true],
        ['__pycache__', false],
        ['dist', false],
      ];
if (!fs.existsSync(ignoreFile)) {
  r.fail('.gitignore 不存在（node_modules/.env 会被误提交）');
} else {
  const content = fs.readFileSync(ignoreFile, 'utf8');
  const hasEnvFile = fs.existsSync(path.join(cwd, '.env')) || fs.existsSync(path.join(cwd, '.env.example'));
  for (const [entry, hard] of required) {
    const present = new RegExp(("" + "(^|" + "\\" + "n)" + "\\" + "s*/?" + (entry.replace('.', '\\.')) + "(/|" + "\\" + "s|$)"), 'm').test(content);
    if (present) r.ok(("" + "忽略 " + (entry)));
    else if (entry === '.env' && envTemplateTracked) r.info(("" + "未忽略 .env（项目以跟踪的 .env 作为默认值模板）"));
    else if (entry === '.env' && !hasEnvFile) r.info(("" + "项目未使用 .env 文件，可忽略此项"));
    else if (entry === '.env' && hard && fs.existsSync(path.join(cwd, '.env.example'))) r.warn(("" + "未忽略 .env（已有 .env.example，确保真实 .env 不入库）"));
    else if (hard) r.fail(("" + "未忽略 " + (entry)));
    else r.warn(("" + "未忽略 " + (entry) + "（如不使用可忽略）"));
  }
}

/* 2. 敏感文件 --------------------------------------------------------- */
r.section('敏感文件是否被跟踪');
const tracked = gitTrackedFiles(cwd);
const SENSITIVE = [
  /(^|\/)\.env(\.(?!example$|sample$|template$)[^/]+)?$/,
  /(^|\/)(id_rsa|id_dsa|id_ecdsa|id_ed25519)$/,
  /\.(pem|key|p12|pfx|jks|keystore)$/i,
  /(^|\/)(credentials|secrets?)\.[^.]+$/i,
];
const sensitive = tracked.filter(
  (file) => !/\.(example|sample|template)$/i.test(file) && SENSITIVE.some((re) => re.test(file)),
);
// testdata / fixtures 里的证书是测试夹具惯例（Go 项目常见），降级为建议
const testFixtureSensitive = sensitive.filter((file) =>
  /(^|[\\/])(testdata|fixtures?|test|tests|__tests__|mocks?)([\\/]|$)/i.test(file),
);
// examples 目录里的自签名证书/示例密钥（axum 等 Rust 库常见）降级
const exampleCerts = sensitive.filter((file) =>
  /(^|[\\/])examples?[\\/]|self[-_]signed/i.test(file),
);
const realSensitive = sensitive.filter(
  (file) => !testFixtureSensitive.includes(file) && !exampleCerts.includes(file),
);
// .env 类文件单独判断：很多项目把“只含默认值/占位符”的 .env 作为模板跟踪
const trackedEnvInSensitive = sensitive.filter((file) => /(^|\/)\.env(\.|$)/.test(file));
const otherSensitive = sensitive.filter(
  (file) =>
    !trackedEnvInSensitive.includes(file) && !testFixtureSensitive.includes(file) && !exampleCerts.includes(file),
);

const realSecretEnvs = trackedEnvFiles.filter((file) => envFileHasRealSecret(readText(path.join(cwd, file)) || ''));
// 测试夹具/examples 里的 .env 只报一次 warn（下面的 testFixtureSensitive 循环已覆盖），
// 否则 flask 的 tests/test_apps/.env 会被 fail + warn 各报一遍，自相矛盾。
const safeEnvFiles = trackedEnvFiles.filter(
  (file) =>
    !realSecretEnvs.includes(file) &&
    !testFixtureSensitive.includes(file) &&
    !exampleCerts.includes(file),
);

for (const file of realSecretEnvs) {
  r.fail(("" + "敏感文件被跟踪且疑似含真实密钥: " + (file)));
  r.note('处理: 从 Git 索引中取消跟踪（保留本地文件），改用 .env.example，并轮换已泄露的密钥');
}
for (const file of safeEnvFiles) {
  // .env 是本地配置，提交它就是事故；模板应该用 .env.example。
  // 即使当前值看着像默认值，历史提交里也可能有过真实凭据（Git 历史不会因为改了文件就消失）。
  // 注意：这一条是刻意的保守策略，不是「没做分级」——变异测试 lock-env-tracking 锁着它。
  // 官方模板项目（fastapi/fastify）会把无密钥的 .env 当默认值跟踪，此时报的是「隐患」
  // 而不是「当前有泄漏」，措辞上要把这两件事分开。
  r.fail(("" + "检测到敏感文件被跟踪: " + (file) + "（.env 应加入 .gitignore，模板用 .env.example；若为默认值模板，仍建议 git rm --cached 并确认历史无真实密钥）"));
}
for (const file of testFixtureSensitive) {
  r.warn(("" + "测试夹具中的证书/密钥（确认非生产证书）: " + (file)));
}
for (const file of exampleCerts) {
  r.warn(("" + "示例自签名证书（确认非生产证书）: " + (file)));
}
if (otherSensitive.length > 0) {
  otherSensitive.forEach((file) => r.fail(("" + "敏感文件被跟踪: " + (file))));
  r.note('处理: git rm --cached <file>，加入 .gitignore，并轮换已泄露的密钥');
}
if (realSensitive.length === 0 && trackedEnvFiles.length === 0) {
  r.ok('没有敏感文件被跟踪');
}
// 文件名里带 credential/secret/key 的普通源码（如 restore_credentials.py 这类辅助脚本）：
// 命名会误触发敏感文件规则，所以不判错，但必须提示人工确认内容。
const nameHints = tracked.filter(
  (file) =>
    !sensitive.includes(file) &&
    /(credential|secret|passwd|password|token|api[-_]?key)/i.test(path.basename(file)) &&
    /\.(?:[cm]?[jt]sx?|py|rb|go|rs|java|kt|php|cs|sh|ps1|md|ya?ml|json|toml|ini)$/i.test(file),
);
if (nameHints.length > 0) {
  r.warn(
    ("" + (nameHints.length) + " 个文件名含敏感词但内容不像凭据，请人工确认: " + (nameHints.slice(0, 5).join(', '))),
  );
}

/* 3. 大文件 ----------------------------------------------------------- */
r.section('大文件');
const maxMb = Number(flag('max-size', 10));
const big = [];
for (const file of tracked) {
  const full = path.join(cwd, file);
  try {
    const size = fs.statSync(full).size;
    if (size > maxMb * 1024 * 1024) big.push({ file, size });
  } catch {
    /* 文件可能已删除但仍在索引 */
  }
}
if (big.length === 0) {
  r.ok(("" + "没有超过 " + (maxMb) + "MB 的已跟踪文件"));
} else {
  for (const item of big.sort((a, b) => b.size - a.size)) {
    r.fail(("" + (item.file) + " " + (humanSize(item.size))));
  }
  r.note('大文件建议用 Git LFS：git lfs track "*.psd"');
}

/* 4. 工作区与配置 ----------------------------------------------------- */
r.section('仓库状态');
/* --branch 顺带把分支名放进首行（## main...origin/main），
 * 省掉一次单独 rev-parse。Windows 上每次 git 调用约 70–90ms，
 * 一个检查里串 7 次就是 0.5s 起，能合就合。 */
const status = git(['status', '--porcelain', '--branch'], { cwd });
const statusLines = status.stdout.split('\n').filter(Boolean);
const branchLine = statusLines.find((line) => line.startsWith('##'));
const changes = statusLines.filter((line) => !line.startsWith('##'));
if (changes.length > 0) r.warn(("" + "工作区有 " + (changes.length) + " 个未提交变更"));
else r.ok('工作区干净');

if (branchLine) {
  const name = branchLine.replace(/^##\s+/, '').split('...')[0].split(/\s+/)[0].trim();
  if (name && name !== 'HEAD') {
    if (['main', 'master'].includes(name) || /^(feat|fix|chore|docs|refactor)\//.test(name)) r.ok(("" + "当前分支: " + (name)));
    else r.warn(("" + "当前分支: " + (name) + "（建议使用 main / feat-xxx 等规范命名）"));
  } else {
    r.warn('当前处于 detached HEAD，提交前确认分支');
  }
}

const user = gitUserConfig(cwd);
r.check(Boolean(user.name), user.name ? ("" + "user.name: " + (user.name)) : '未配置 user.name（CI 克隆常见，可忽略）', 'warn');
r.check(Boolean(user.email), user.email ? ("" + "user.email: " + (user.email)) : '未配置 user.email（CI 克隆常见，可忽略）', 'warn');

const last = git(['log', '-1', '--pretty=%s'], { cwd });
if (last.ok && last.stdout.trim()) {
  const subject = last.stdout.trim();
  const conventional = /^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+\))?!?: .+/.test(subject);
  r.check(conventional, ("" + "最近提交: \"" + (subject) + "\"" + (conventional ? '' : '（不符合 Conventional Commits，仅供参考）')), 'warn');
}

r.done({
  /* 提交前三条要求是静态提示，每次跑都刷一遍就是重复成本。
   * 默认压成一行（关键约束不丢），--verbose 看完整版。 */
  extra: hasFlag('verbose')
    ? [
        '',
        '提交前最低要求:',
        '  - .env / 证书 / 私钥不进仓库',
        '  - 单文件 < 10MB，大资源用 LFS 或对象存储',
        '  - 提交信息写清楚“改了什么、为什么”',
        '',
        c.gray('提示：本检查只看已跟踪文件，不会修改任何内容。'),
      ]
    : ['', c.gray('提交前：.env/证书/私钥不进仓库 · 单文件<10MB（大资源用 LFS）· 提交信息写清改了什么为什么。本检查只读，不改任何内容。')],
});
