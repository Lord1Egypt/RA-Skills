#!/usr/bin/env node
/**
 * 测试执行：自动识别测试命令并解析结果
 *
 * 用法:
 *   node test-run.mjs                # 跑项目的默认测试
 *   node test-run.mjs --coverage
 *   node test-run.mjs --script test:unit
 *   node test-run.mjs --stage unit   # unit|integration|system|e2e|acceptance
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  detectProject,
  runShell,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🧪 测试执行');
const project = detectProject(cwd);
const timeout = Number(flag('timeout', 600)) * 1000;

const runCommand = (label, command) => {
  r.info(`命令: ${command}`);
  const started = Date.now();
  const result = runShell(command, { cwd, timeout });
  const seconds = ((Date.now() - started) / 1000).toFixed(1);
  const output = `${result.stdout}\n${result.stderr}`;
  const summary = output
    .split('\n')
    .filter((line) => /(Tests?|Test Suites|passed|failed|failing|✓|✗|PASS|FAIL|ok |--- FAIL)/i.test(line))
    .slice(-8);
  if (result.ok) {
    r.ok(`${label} 通过（${seconds}s）`);
    summary.forEach((line) => r.note(line.trim()));
  } else {
    r.fail(`${label} 失败（${seconds}s，退出码 ${result.status}）`);
  }
  // 始终打印尾部，失败时是定位依据
  const tail = output.split('\n').filter(Boolean).slice(-15);
  if (!result.ok || summary.length === 0) tail.forEach((line) => r.note(line));
  return result.ok;
};

let ran = false;
let passed = true;

/* 按测试阶段运行（V 模型：单元/集成/系统/验收） */
const STAGE_SCRIPTS = {
  unit: ['test:unit', 'unit', 'test:unit:run'],
  integration: ['test:integration', 'test:int', 'integration'],
  system: ['test:system', 'system'],
  e2e: ['test:e2e', 'e2e', 'playwright', 'cypress'],
  acceptance: ['test:acceptance', 'test:uat', 'acceptance'],
};
const stage = String(flag('stage', '')).toLowerCase();
if (stage && !flag('script')) {
  const candidates = STAGE_SCRIPTS[stage] || [];
  const found = candidates.find((name) => project.scripts && project.scripts[name]);
  if (found) {
    passed = runCommand(`${stage}: ${found}`, `${project.pm} run ${found}`);
    ran = true;
  } else if (candidates.length > 0) {
    r.warn(`没有找到 ${stage} 阶段脚本（建议添加 ${candidates[0]}）；本阶段未执行`);
    ran = true; // 不回退到其它阶段，避免误报
  } else {
    r.warn(`未知测试阶段: ${stage}（可选: ${Object.keys(STAGE_SCRIPTS).join(', ')}）`);
  }
}

if (project.type === 'node' && !ran) {
  const script = flag('script', project.scripts.test ? 'test' : null);
  const isPlaceholder =
    project.scripts.test && /no test specified/i.test(project.scripts.test);
  if (script && !isPlaceholder) {
    const coverage = hasFlag('coverage') ? ' -- --coverage' : '';
    passed = runCommand(`npm script: ${script}`, `${project.pm} run ${script}${coverage}`);
    ran = true;
  } else if (fs.existsSync(path.join(cwd, 'vitest.config.ts')) || fs.existsSync(path.join(cwd, 'vitest.config.js'))) {
    passed = runCommand('vitest', `npx vitest run${hasFlag('coverage') ? ' --coverage' : ''}`);
    ran = true;
  } else if (fs.existsSync(path.join(cwd, 'jest.config.js')) || fs.existsSync(path.join(cwd, 'jest.config.ts'))) {
    passed = runCommand('jest', `npx jest${hasFlag('coverage') ? ' --coverage' : ''}`);
    ran = true;
  } else {
    r.warn('没有 test 脚本，也没有 vitest/jest 配置');
  }
}

if (!ran && project.type !== 'node') {
  if (fs.existsSync(path.join(cwd, 'pyproject.toml')) || fs.existsSync(path.join(cwd, 'pytest.ini'))) {
    passed = runCommand('pytest', 'python -m pytest -q');
    ran = true;
  } else if (fs.existsSync(path.join(cwd, 'go.mod'))) {
    passed = runCommand('go test', 'go test ./...');
    ran = true;
  }
}

if (!ran && project.type === 'node') {
  // 兜底：看看有没有测试框架依赖
  const pkg = project.pkg || {};
  const deps = { ...(pkg.dependencies || {}), ...(pkg.devDependencies || {}) };
  if (deps.vitest) {
    passed = runCommand('vitest', 'npx vitest run');
    ran = true;
  } else if (deps.jest) {
    passed = runCommand('jest', 'npx jest');
    ran = true;
  }
}

if (!ran) {
  r.warn('未识别到测试命令；如果项目还没有测试，这就是当前最大风险');
}

r.done({
  failExit: ran && !passed,
  extra: [
    '',
    '没有测试时的最低要求:',
    '  - 至少覆盖登录、核心业务写入、支付/回调等关键路径',
    '  - API 用集成测试打真实路由，不要只测纯函数',
    '  - 前端关键流程用 Playwright 跑一遍',
    '',
    c.gray('提示：测试失败时先看最后 15 行输出，通常就是根因。'),
  ],
});
