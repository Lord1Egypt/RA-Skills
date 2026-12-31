#!/usr/bin/env node
/**
 * 安装 Git pre-commit 钩子：提交前只检查本次变更，几秒内拦截明显问题。
 *
 * 用法（默认只预览、不写文件；确认后必须显式 --install 才写入）:
 *   node install-hooks.mjs                        # 预览将写入的 pre-commit（不写盘）
 *   node install-hooks.mjs --install              # 确认安装 pre-commit（doctor --changed）
 *   node install-hooks.mjs --install --full       # 钩子跑完整 doctor
 *   node install-hooks.mjs --uninstall            # 卸载（只删除本工具生成的钩子）
 *   node install-hooks.mjs --uninstall --dry-run  # 预览将删除的钩子
 *   node install-hooks.mjs --install --force      # 覆盖已存在的其他 pre-commit（先备份）
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  targetDir, report, hasFlag, findGitRoot, run, c } from './_lib.mjs';

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const cwd = targetDir();
const r = report('🪝 Git pre-commit 钩子');

const root = findGitRoot(cwd);
if (!root) {
  r.fail('当前目录不在 Git 仓库内');
  r.done();
  process.exit(1);
}

const hooksDirResult = run('git', ['rev-parse', '--git-path', 'hooks'], { cwd: root });
if (!hooksDirResult.ok) {
  r.fail(("" + "无法定位 hooks 目录: " + (hooksDirResult.stderr.split('\n')[0])));
  r.done();
  process.exit(1);
}
const hooksDir = path.resolve(root, hooksDirResult.stdout.trim());
const hookFile = path.join(hooksDir, 'pre-commit');
const MARKER = '# fullstack-dev-assistant pre-commit';

r.info(("" + "仓库: " + (root)));
r.info(("" + "钩子: " + (hookFile)));
// 2026-12-22 修（ClawHub 复审）：默认只允许仓库内的 .git/hooks。
// 1) core.hooksPath 被设置（仓库外全局目录或自定义仓库内目录）→ 默认拒绝，需 --allow-external-hooks；
// 2) 用 realpath 判定真实落点（lexical 的 path.relative 挡不住 symlink 指到仓库外）。
const customHooksCfg = run('git', ['config', '--get', 'core.hooksPath'], { cwd: root });
const hasCustomHooksPath = customHooksCfg.ok && String(customHooksCfg.stdout || '').trim() !== '';
let realRoot = root;
let realHooksDir = hooksDir;
try {
  realRoot = fs.realpathSync(root);
  const hooksParent = path.dirname(hooksDir);
  const realParent = fs.existsSync(hooksParent) ? fs.realpathSync(hooksParent) : hooksParent;
  realHooksDir = path.join(realParent, path.basename(hooksDir));
  if (fs.existsSync(hooksDir) && fs.lstatSync(hooksDir).isSymbolicLink()) realHooksDir = fs.realpathSync(hooksDir);
} catch {
  /* realpath 失败时保持保守：按原路径判定 */
}
const relReal = path.relative(realRoot, realHooksDir);
const hooksOutside = relReal.startsWith('..') || path.isAbsolute(relReal);
// 显式把 core.hooksPath 设成默认的 <gitdir>/hooks 不算自定义位置，照常允许
const gitDirRes = run('git', ['rev-parse', '--git-common-dir'], { cwd: root });
let defaultHooksDir = null;
if (gitDirRes.ok && gitDirRes.stdout.trim()) {
  const gd = path.resolve(root, gitDirRes.stdout.trim());
  try { defaultHooksDir = path.join(fs.realpathSync(gd), 'hooks'); } catch { defaultHooksDir = path.join(gd, 'hooks'); }
}
const isDefaultHooks = Boolean(defaultHooksDir && path.resolve(realHooksDir) === path.resolve(defaultHooksDir));
const customNonDefault = hasCustomHooksPath && !isDefaultHooks;
if (customNonDefault || hooksOutside) {
  if (!hasFlag('allow-external-hooks')) {
    r.fail(
      ("" + "hooks 目录不是默认仓库内 .git/hooks（" + (hooksDir) + (customNonDefault ? '，已设置 core.hooksPath' : '')) +
        ("" + (hooksOutside ? '，解析后位于仓库外' : '') + "）。") +
        '默认只写仓库内 .git/hooks；确需写入请加 --allow-external-hooks（会影响共享钩子目录/全局配置），或先取消 core.hooksPath。',
    );
    r.done();
    process.exit(1);
  }
  if (hooksOutside) r.warn(("" + "hooks 真实路径在仓库外（" + (realHooksDir) + "），已显式授权"));
}
if (fs.existsSync(hookFile) && fs.lstatSync(hookFile).isSymbolicLink()) {
  r.fail(("" + "pre-commit 是符号链接（" + (hookFile) + "）：拒绝通过它写入/覆盖，请先手工确认并移除链接"));
  r.done();
  process.exit(1);
}

const shQuote = (text) => ("" + "'" + (String(text).replace(/'/g, ("" + "'" + "\\" + "''"))) + "'");
const doctorPath = path.join(scriptDir, 'doctor.mjs').split(path.sep).join('/');
const args = hasFlag('full') ? '' : ' --changed';
const content = ("" + "#!/bin/sh\n" + (MARKER) + "\n# 由 fullstack-dev-assistant 生成；删除本文件或重命名即可停用\nexec node " + (shQuote(doctorPath)) + (args) + " --no-color\n");

if (hasFlag('uninstall')) {
  if (!fs.existsSync(hookFile)) {
    r.info('没有已安装的 pre-commit 钩子');
  } else {
    const current = fs.readFileSync(hookFile, 'utf8');
    if (!current.includes(MARKER)) {
      r.warn('现有 pre-commit 不是本工具生成的，未删除');
    } else if (hasFlag('dry-run')) {
      r.info(("" + "将删除 " + (hookFile)));
    } else {
      fs.rmSync(hookFile);
      r.ok(("" + "已删除 " + (hookFile)));
    }
  }
  r.done({ failExit: false });
  process.exit(0);
}

// 默认只预览不写盘：写钩子会长期影响之后的每次提交，必须由用户显式加 --install/--write 才执行
if (hasFlag('dry-run') || !(hasFlag('install') || hasFlag('write'))) {
  r.note('将写入:');
  content.split('\n').forEach((line) => r.note(("" + "  " + (line))));
  if (!(hasFlag('install') || hasFlag('write'))) {
    r.note('当前为预览模式（未写入任何文件）。确认要在仓库内安装 pre-commit 钩子，请加 --install 重新运行。');
  }
  r.done({ failExit: false });
  process.exit(0);
}

if (fs.existsSync(hookFile)) {
  const current = fs.readFileSync(hookFile, 'utf8');
  if (current.includes(MARKER)) {
    r.info('更新已有钩子（本工具生成的）');
  } else if (hasFlag('force')) {
    // --force 覆盖前先把原钩子备份，避免把别人的钩子静默丢掉
    const backup = hookFile + '.bak-' + new Date().toISOString().replace(/[:.]/g, '-');
    fs.copyFileSync(hookFile, backup);
    r.info(("" + "按 --force 覆盖现有钩子（原钩子已备份到 " + (backup) + "）"));
  } else {
    r.fail('已存在其他 pre-commit 钩子；确认可覆盖后加 --force（原钩子会先备份）');
    r.done();
    process.exit(1);
  }
}

fs.mkdirSync(hooksDir, { recursive: true });
fs.writeFileSync(hookFile, content, 'utf8');
try {
  fs.chmodSync(hookFile, 0o755);
} catch {
  /* Windows 上可能不支持，Git 仍可执行 */
}

r.ok(("" + "已安装 pre-commit（" + (hasFlag('full') ? '完整 doctor' : '只检查变更文件') + "）"));
r.done({
  failExit: false,
  extra: [
    '',
    '验证方式:',
    ("" + "  sh \"" + (hookFile.split(path.sep).join('/')) + "\""),
    '  # 或直接 git commit 一次，观察钩子输出',
    '',
    c.gray('提示：钩子只做快速检查；完整构建/测试仍建议在 CI 跑。'),
  ],
});
