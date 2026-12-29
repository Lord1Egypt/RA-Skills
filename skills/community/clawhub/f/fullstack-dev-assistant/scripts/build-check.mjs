#!/usr/bin/env node
/**
 * 构建检查：安装（可选）→ 构建 → 产物与体积 → 产物中是否泄漏密钥
 *
 * 用法:
 *   node build-check.mjs                 # 构建并检查产物
 *   node build-check.mjs --install       # 缺 node_modules 时先安装
 *   node build-check.mjs --script build:prod
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  detectProject,
  runScript,
  runShell,
  walkFiles,
  readText,
  humanSize,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🏗️  构建检查');
const project = detectProject(cwd);

if (project.type !== 'node') {
  r.fail('当前目录不是 Node 项目');
  r.done();
  process.exit(1);
}
if (project.errors.length > 0) project.errors.forEach((e) => r.fail(e));

const script = flag('script', project.scripts.build ? 'build' : null);
if (!script) {
  r.fail('package.json 没有 build 脚本，无法验证构建');
  r.done();
  process.exit(1);
}
r.info(("" + "项目: " + (project.name) + "（" + (project.pm) + "），构建脚本: " + (script)));

if (!fs.existsSync(path.join(cwd, 'node_modules'))) {
  if (hasFlag('install')) {
    r.info(("" + "执行 " + (project.pm) + " install …"));
    // 必须带 cwd：不带就装到/构建在 process.cwd()，既会假失败，也可能污染另一个项目
    const install = runShell(("" + (project.pm) + " install"), { cwd, timeout: 600_000 });
    if (install.ok) r.ok('依赖安装完成');
    else {
      r.fail('依赖安装失败');
      r.note((install.stderr || install.stdout).split('\n').slice(-10).join('\n   '));
    }
  } else {
    r.fail('node_modules 不存在，先安装依赖或加 --install');
  }
}

const timeout = Number(flag('timeout', 600)) * 1000;
const started = Date.now();
const result = runScript(project, script, { cwd, timeout });
const seconds = ((Date.now() - started) / 1000).toFixed(1);

if (!result.ok) {
  r.fail(("" + "构建失败（" + (seconds) + "s）"));
  r.note((result.stderr || result.stdout || '').split('\n').slice(-25).join('\n   '));
  r.done();
  process.exit(1);
}
r.ok(("" + "构建成功（" + (seconds) + "s）"));

/* 产物 --------------------------------------------------------------- */
r.section('产物');
const distDirs = ['.next', 'dist', 'build', 'out', '.output'].filter((dir) => fs.existsSync(path.join(cwd, dir)));
if (distDirs.length === 0) {
  r.warn('构建成功但没找到常见产物目录（自定义输出可忽略）');
} else {
  for (const dir of distDirs) {
    const files = walkFiles(path.join(cwd, dir), { maxFiles: 8000, maxSize: 100 * 1024 * 1024 });
    let total = 0;
    for (const file of files) {
      try {
        total += fs.statSync(file).size;
      } catch {
        /* ignore */
      }
    }
    r.ok(("" + (dir) + "/ 共 " + (files.length) + " 个文件，" + (humanSize(total))));

    const maps = files.filter((file) => file.endsWith('.map'));
    if (maps.length > 0) r.warn(("" + (dir) + "/ 含 " + (maps.length) + " 个 sourcemap（生产环境通常关闭）"));

    const leaks = [];
    for (const file of files) {
      if (!/\.(js|mjs|html|json)$/i.test(file) || file.endsWith('.map')) continue;
      const content = readText(file);
      if (!content) continue;
      if (/\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}\b/.test(content) || /-----BEGIN (RSA|EC|OPENSSH) PRIVATE KEY-----/.test(content)) {
        leaks.push(path.relative(cwd, file));
      }
    }
    if (leaks.length > 0) r.fail(("" + "产物中发现疑似密钥: " + (leaks.slice(0, 5).join(', '))));
    else r.ok('产物中未发现明显密钥');
  }
}

r.done({
  extra: ['', c.gray('提示：构建通过不代表运行正常，接着跑 dev-verify / smoke-test。')],
});
