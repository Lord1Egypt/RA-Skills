#!/usr/bin/env node
/**
 * 开发验证：依赖 → 构建 → 类型检查 → Lint → 启动服务 → 端口/HTTP 探测
 *
 * 用法:
 *   node dev-verify.mjs                 # 只读验证（不构建、不装依赖）
 *   node dev-verify.mjs --build         # 额外真的跑一次生产构建
 *   node dev-verify.mjs --no-serve      # 不启动 dev server
 *   node dev-verify.mjs --install       # 缺 node_modules 时自动安装
 *   node dev-verify.mjs --port 5173 --script dev
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  detectProject,
  runScript,
  runShell,
  httpRequest,
  isPortFree,
  resetPortCache,
  killPid,
  c,
} from './_lib.mjs';;

const cwd = targetDir();
const r = report('🚀 开发验证');
const project = detectProject(cwd);

if (project.type !== 'node') {
  r.fail('当前目录不是 Node 项目（未找到 package.json）');
  r.done();
  process.exit(1);
}
if (project.errors.length > 0) project.errors.forEach((e) => r.fail(e));

const BUILD_TIMEOUT = Number(flag('timeout', 300)) * 1000;
const SERVE_TIMEOUT = Number(flag('serve-timeout', 60)) * 1000;
const serve = !hasFlag('no-serve');
const skipBuild = !hasFlag('build');
const candidatePorts = [
  Number(flag('port', 0)) || null,
  3000,
  5173,
  4173,
  3001,
  8080,
  4321,
].filter(Boolean);

r.info(`项目: ${project.name}（${project.pm}）`);
r.info(`脚本: ${Object.keys(project.scripts).join(', ') || '（无）'}`);

/* 1. 依赖 ------------------------------------------------------------ */
r.section('依赖安装');
if (fs.existsSync(path.join(cwd, 'node_modules'))) {
  r.ok('node_modules 已存在');
} else if (hasFlag('install')) {
  r.info(`执行 ${project.pm} install ...`);
  const install = runShell(`${project.pm} install`, { cwd, timeout: 600_000 });
  if (install.ok) r.ok('依赖安装完成');
  else {
    r.fail(`依赖安装失败: ${(install.stderr || install.stdout || '').slice(0, 300)}`);
  }
} else {
  r.fail('node_modules 不存在，先安装依赖（或加 --install）');
}

/* 2. 构建 ------------------------------------------------------------ */
r.section('生产构建');
// 默认不做有副作用的操作（构建/安装会改盘），只做只读检查；
// 要跑构建必须显式 --build，避免“检查一下”顺手改了产物还谎报验证过。
if (!project.scripts.build) {
  r.warn('没有 build 脚本，跳过构建检查');
} else if (skipBuild) {
  r.info('未验证: 生产构建（默认不执行，加 --build 才会真的构建）');
} else {
  const started = Date.now();
  const result = runScript(project, 'build', { cwd, timeout: BUILD_TIMEOUT });
  const seconds = ((Date.now() - started) / 1000).toFixed(1);
  if (result.ok) r.ok(`构建成功（${seconds}s）`);
  else {
    r.fail(`构建失败（${seconds}s）`);
    r.note((result.stderr || result.stdout || '').split('\n').slice(-20).join('\n   '));
  }
}

/* 3. 类型 / Lint ------------------------------------------------------ */
r.section('静态检查');
const typeScript = ['tsc', 'typecheck', 'type-check', 'check'].find((s) => project.scripts[s] && s !== 'check');
if (typeScript) {
  const result = runScript(project, typeScript, { cwd, timeout: 180_000 });
  if (result.ok) r.ok(`类型检查通过（${typeScript}）`);
  else {
    r.fail(`类型检查失败（${typeScript}）`);
    r.note((result.stdout || result.stderr).split('\n').slice(-15).join('\n   '));
  }
} else if (fs.existsSync(path.join(cwd, 'tsconfig.json')) && fs.existsSync(path.join(cwd, 'node_modules', 'typescript'))) {
  const result = runScript(project, 'tsc', { cwd, timeout: 180_000 });
  if (result.ok) r.ok('tsc --noEmit 通过');
  else {
    r.fail('类型检查失败（未配置 typecheck 脚本，回退到 tsc）');
    r.note((result.stdout || result.stderr).split('\n').slice(-15).join('\n   '));
  }
} else {
  r.info('未检测到 TypeScript 类型检查配置');
}

if (project.scripts.lint) {
  const result = runScript(project, 'lint', { cwd, timeout: 180_000 });
  if (result.ok) r.ok('Lint 通过');
  else {
    r.fail('Lint 未通过');
    r.note((result.stdout || result.stderr).split('\n').slice(-15).join('\n   '));
  }
} else {
  r.info('没有 lint 脚本，跳过');
}

/* 4. 启动服务 + 探测 -------------------------------------------------- */
r.section('服务启动与探测');
const devScript = flag('script', project.scripts.dev ? 'dev' : project.scripts.start ? 'start' : null);

async function detectListening() {
  resetPortCache();
  for (const port of candidatePorts) {
    if (!(await isPortFree(port))) return port;
  }
  return null;
}

if (!serve) {
  r.info('已通过 --no-serve 跳过');
} else if (!devScript) {
  r.warn('没有 dev/start 脚本，无法验证服务启动');
} else {
  const envPort = Number(flag('port', 0)) || candidatePorts[0];
  let child;
  let output = '';
  try {
    child = spawn(`${project.pm} run ${devScript}`, {
      cwd,
      shell: true,
      windowsHide: true,
      env: { ...process.env, PORT: String(envPort), BROWSER: 'none', CI: '1' },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    child.stdout.on('data', (chunk) => {
      output += chunk.toString();
      if (output.length > 200_000) output = output.slice(-100_000);
    });
    child.stderr.on('data', (chunk) => {
      output += chunk.toString();
      if (output.length > 200_000) output = output.slice(-100_000);
    });

    const deadline = Date.now() + SERVE_TIMEOUT;
    let port = null;
    while (Date.now() < deadline && !port) {
      port = await detectListening();
      if (!port) await new Promise((resolve) => setTimeout(resolve, 800));
    }

    if (!port) {
      r.fail(`服务在 ${SERVE_TIMEOUT / 1000}s 内未监听任何端口`);
      r.note((output || '').split('\n').slice(-25).join('\n   '));
    } else {
      const probe = await httpRequest(`http://127.0.0.1:${port}/`, { timeout: 10_000 });
      if (probe.ok && probe.status < 500) {
        r.ok(`服务已启动：http://localhost:${port}（HTTP ${probe.status}，${probe.time}ms）`);
      } else if (probe.ok) {
        r.fail(`端口 ${port} 已监听，但首页返回 HTTP ${probe.status}`);
      } else {
        r.warn(`端口 ${port} 已监听，但 HTTP 探测失败：${probe.error}`);
      }
      r.note(`进程 PID: ${child.pid}`);
    }
  } catch (error) {
    r.fail(`启动服务失败：${error.message}`);
  } finally {
    if (child && child.pid) {
      killPid(child.pid);
      await new Promise((resolve) => setTimeout(resolve, 500));
      r.info('已关闭测试用 dev server');
    }
  }
}

r.done({
  extra: [
    '',
    c.gray('说明：本脚本会真实启动服务并关闭；截图/浏览器级验收请用 E2E 工具。'),
  ],
});
