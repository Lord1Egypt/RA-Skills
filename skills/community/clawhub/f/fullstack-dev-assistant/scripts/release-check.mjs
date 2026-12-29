#!/usr/bin/env node
/**
 * 版本管理检查：版本号、CHANGELOG、Git 标签、工作区状态、发布脚本
 *
 * 用法:
 *   node release-check.mjs
 *   node release-check.mjs --strict      # 建议项也视为失败
 *   node release-check.mjs --version 1.2.3  # 校验指定版本
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir, report, flag, hasFlag, readJson, readText, run, jsonOut, c } from './_lib.mjs';

const cwd = targetDir();
const r = report('🏷️  版本管理检查');
const strict = hasFlag('strict');

const pkg = readJson(path.join(cwd, 'package.json'));
const pyproject = readText(path.join(cwd, 'pyproject.toml')) || '';
let pyprojectVersion = (pyproject.match(/^\s*version\s*=\s*["']([^"']+)["']/m) || [])[1] || '';if (!pyprojectVersion && /dynamic\s*=\s*\[["']version["']\]/.test(pyproject)) {
  // setuptools 动态版本：version = { attr = "pkg.__version__" }
  const attr = (pyproject.match(/attr\s*=\s*["']([\w.]+)__version__["']/) || [])[1] || '';
  if (attr) {
    const modulePath = attr.split('.').join('/');
    const candidates = [
      path.join(cwd, ("" + (modulePath) + ".py")),
      path.join(cwd, 'src', ("" + (modulePath) + ".py")),
      path.join(cwd, modulePath, '__init__.py'),
      path.join(cwd, 'src', modulePath, '__init__.py'),
    ];
    const init = candidates.map((file) => readText(file)).find((text) => text);
    if (init) pyprojectVersion = (init.match(/__version__\s*=\s*["']([^"']+)["']/) || [])[1] || '';
  }
}
const version = flag('version') || (pkg.ok ? pkg.data.version : '') || pyprojectVersion
  || (readText(path.join(cwd, 'pom.xml')) || '').match(/<version>([^<]+)<\/version>/)?.[1]
  || (readText(path.join(cwd, 'build.gradle')) || readText(path.join(cwd, 'build.gradle.kts')) || '')
    .match(/^\s*version\s*=\s*["']([^"']+)["']/m)?.[1] || '';

if (!version) {
  r.warn('未找到版本号（package.json / pyproject.toml 都没有）');
} else {
  const semver = /^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$/;
  if (!semver.test(version)) r.fail(("" + "版本号不合法: \"" + (version) + "\"（应为 x.y.z）"));
  else if (/^0\.0\.0$/.test(version)) r.fail('版本号仍是 0.0.0，发布前必须更新');
  else r.ok(("" + "版本号: " + (version)));
}

/* CHANGELOG ---------------------------------------------------------- */
r.section('变更记录');
const changelog = ['CHANGELOG.md', 'CHANGELOG.zh-CN.md', 'docs/CHANGELOG.md']
  .map((file) => path.join(cwd, file))
  .find((file) => fs.existsSync(file));
if (!changelog) {
  r.warn('没有 CHANGELOG（用户不知道每版改了什么）');
} else {
  const text = readText(changelog) || '';
  const head = text.split('\n').slice(0, 30).join('\n');
  if (head.includes(version)) r.ok(("" + "CHANGELOG 最新版本包含 " + (version)));
  else r.warn(("" + "CHANGELOG 顶部没有 " + (version)));
  if (/(新增|Added|修复|Fixed|变更|Changed|移除|Removed)/.test(head)) r.ok('按类别记录了变更');
  else r.warn('变更记录没有分类（新增/修复/变更）');
}

/* Git ---------------------------------------------------------------- */
r.section('Git 状态');
const status = run('git', ['status', '--porcelain'], { cwd });
if (!status.ok) {
  r.info('不是 Git 仓库，跳过标签/状态检查');
} else {
  const changes = status.stdout.split('\n').filter(Boolean).length;
  if (changes === 0) r.ok('工作区干净');
  else r.warn(("" + "工作区有 " + (changes) + " 个未提交变更"));

  if (version) {
    const tag = run('git', ['tag', '--list', ("" + "v" + (version))], { cwd });
    const plainTag = run('git', ['tag', '--list', version], { cwd });
    const tags = ("" + (tag.stdout) + "\n" + (plainTag.stdout)).split('\n').filter(Boolean);
    if (tags.length > 0) r.ok(("" + "已有版本标签: " + (tags.join(', '))));
    else r.warn(("" + "没有 v" + (version) + " 标签（建议发布时打 tag）"));
  }

  const branch = run('git', ['rev-parse', '--abbrev-ref', 'HEAD'], { cwd });
  if (branch.ok) {
    const name = branch.stdout.trim();
    if (name === 'main' || name === 'master') r.ok(("" + "当前分支: " + (name)));
    else r.warn(("" + "当前分支: " + (name) + "（发布通常从 main 打 tag）"));
  }
}

/* 发布脚本与说明 ----------------------------------------------------- */
r.section('发布配套');
const scripts = pkg.ok ? (pkg.data.scripts || {}) : {};
const releaseScript = Object.keys(scripts).find((name) => /release|publish|version/i.test(name));
if (releaseScript) r.ok(("" + "发布脚本: " + (releaseScript)));
else r.warn('没有 release/version 脚本');

const releaseDoc = ['RELEASE.md', 'docs/RELEASE.md', 'docs/deployment-playbook.md', 'DEPLOYMENT.md']
  .some((file) => fs.existsSync(path.join(cwd, file)));
if (releaseDoc) r.ok('发布说明/部署文档存在');
else r.warn('缺少发布/回滚说明');

const ci = fs.existsSync(path.join(cwd, '.github/workflows')) || fs.existsSync(path.join(cwd, '.gitlab-ci.yml'));
if (ci) r.ok('发现 CI 配置');
else r.warn('没有 CI 配置（发布前无法自动验证）');

jsonOut({ version, changelog: changelog ? path.relative(cwd, changelog) : null });

// 同上：strict 交给 done()，否则设了也被覆盖
r.done({
  exitWhen: strict && r.counts.warn > 0,
  extra: ['', c.gray('版本管理目标：版本可追溯、变更可解释、发布可回滚。')],
});
