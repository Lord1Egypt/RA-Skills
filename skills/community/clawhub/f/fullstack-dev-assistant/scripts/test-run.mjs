#!/usr/bin/env node
/**
 * 测试执行：自动识别测试命令并解析结果
 *
 * 用法:
 *   node test-run.mjs                # 跑项目的默认测试
 *   node test-run.mjs --coverage
 *   node test-run.mjs --coverage --min-coverage 70   # 覆盖率门禁：行覆盖率低于阈值判失败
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
  run,
  runShell,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🧪 测试执行');
const project = detectProject(cwd);
const timeout = Number(flag('timeout', 600)) * 1000;
const minCoverageRaw = flag('min-coverage');
let minCoverage = null;
if (minCoverageRaw !== undefined && minCoverageRaw !== true) {
  minCoverage = Number(minCoverageRaw);
  if (!Number.isFinite(minCoverage) || minCoverage < 0 || minCoverage > 100) {
    console.error(("" + "❌ --min-coverage 需要 0-100 的数字，收到: " + (minCoverageRaw)));
    process.exit(2);
  }
} else if (minCoverageRaw === true) {
  console.error('❌ --min-coverage 需要跟阈值，例如 --min-coverage 70');
  process.exit(2);
}
const coverageRequested = hasFlag('coverage');
const runStartedAt = Date.now();

const reportResult = (label, result, seconds) => {
  const output = ("" + (result.stdout) + "\n" + (result.stderr));
  const summary = output
    .split('\n')
    .filter((line) => /(Tests?|Test Suites|passed|failed|failing|✓|✗|PASS|FAIL|ok |--- FAIL)/i.test(line))
    .slice(-8);
  if (result.ok) {
    r.ok(("" + (label) + " 通过（" + (seconds) + "s）"));
    summary.forEach((line) => r.note(line.trim()));
  } else {
    r.fail(("" + (label) + " 失败（" + (seconds) + "s，退出码 " + (result.status) + "）"));
  }
  // 始终打印尾部，失败时是定位依据
  const tail = output.split('\n').filter(Boolean).slice(-15);
  if (!result.ok || summary.length === 0) tail.forEach((line) => r.note(line));
  return result.ok;
};

const runCommand = (label, command) => {
  r.info(("" + "命令: " + (command)));
  const started = Date.now();
  const result = runShell(command, { cwd, timeout });
  return reportResult(label, result, ((Date.now() - started) / 1000).toFixed(1));
};

// 本地测试框架：用 node + 包内入口直接跑，不经过 npx（避免项目没装依赖时自动下载未固定版本）
const localEntry = (...parts) => {
  const file = path.join(cwd, ...parts);
  return fs.existsSync(file) ? file : null;
};
const vitestEntry = () => localEntry('node_modules', 'vitest', 'vitest.mjs');
const jestEntry = () => localEntry('node_modules', 'jest', 'bin', 'jest.js');
const runNodeTool = (label, entry, extra) => {
  r.info(("" + "命令: " + (path.relative(cwd, entry).split(path.sep).join('/')) + " " + (extra.join(' '))).trim());
  const started = Date.now();
  const result = run(process.execPath, [entry, ...extra], { cwd, timeout });
  return reportResult(label, result, ((Date.now() - started) / 1000).toFixed(1));
};

let ran = false;
let passed = true;
// 请求了某个阶段但该阶段脚本不存在/阶段名不认识：没跑任何用例，结论必须是「未验证」（exit 2）
let stageUnverified = null;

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
    passed = runCommand(("" + (stage) + ": " + (found)), ("" + (project.pm) + " run " + (found)));
    ran = true;
  } else if (candidates.length > 0) {
    r.warn(("" + "没有找到 " + (stage) + " 阶段脚本（建议添加 " + (candidates[0]) + "）；本阶段未执行"));
    stageUnverified = ("" + (stage) + " 阶段脚本不存在，本阶段未执行");
    ran = true; // 不回退到其它阶段，避免误报
  } else {
    r.warn(("" + "未知测试阶段: " + (stage) + "（可选: " + (Object.keys(STAGE_SCRIPTS).join(', ')) + "）"));
    stageUnverified = ("" + "未知测试阶段 " + (stage) + "，未执行任何用例");
    ran = true;
  }
}

if (project.type === 'node' && !ran) {
  const scriptRaw = flag('script', project.scripts.test ? 'test' : null);
  if (scriptRaw !== null && scriptRaw !== undefined && !/^[\w:.-]+$/.test(String(scriptRaw))) {
    console.error(("" + "❌ --script 需要合法的 package.json 脚本名（字母/数字/:/./-），收到: " + (scriptRaw)));
    process.exit(2);
  }
  const script = scriptRaw == null ? null : String(scriptRaw);
  const isPlaceholder =
    project.scripts.test && /no test specified/i.test(project.scripts.test);
  if (script && !isPlaceholder) {
    const coverage = hasFlag('coverage') ? ' -- --coverage' : '';
    passed = runCommand(("" + "npm script: " + (script)), ("" + (project.pm) + " run " + (script) + (coverage)));
    ran = true;
  } else if (fs.existsSync(path.join(cwd, 'vitest.config.ts')) || fs.existsSync(path.join(cwd, 'vitest.config.js'))) {
    const entry = vitestEntry();
    if (entry) {
      passed = runNodeTool('vitest', entry, hasFlag('coverage') ? ['run', '--coverage'] : ['run']);
      ran = true;
    } else {
      r.warn('检测到 vitest 配置但未安装本地 vitest；先 npm i -D vitest@2.1.8（不自动下载未固定版本）');
    }
  } else if (fs.existsSync(path.join(cwd, 'jest.config.js')) || fs.existsSync(path.join(cwd, 'jest.config.ts'))) {
    const entry = jestEntry();
    if (entry) {
      passed = runNodeTool('jest', entry, hasFlag('coverage') ? ['--coverage'] : []);
      ran = true;
    } else {
      r.warn('检测到 jest 配置但未安装本地 jest；先 npm i -D jest@29.7.0（不自动下载未固定版本）');
    }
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
    const entry = vitestEntry();
    if (entry) {
      passed = runNodeTool('vitest', entry, ['run']);
      ran = true;
    } else {
      r.warn('package.json 声明了 vitest 但未安装 node_modules；先安装依赖（npm ci / npm ci --ignore-scripts）');
    }
  } else if (deps.jest) {
    const entry = jestEntry();
    if (entry) {
      passed = runNodeTool('jest', entry, []);
      ran = true;
    } else {
      r.warn('package.json 声明了 jest 但未安装 node_modules；先安装依赖（npm ci / npm ci --ignore-scripts）');
    }
  }
}

if (!ran) {
  r.warn('未识别到测试命令；如果项目还没有测试，这就是当前最大风险');
}

/* 覆盖率门禁：只认本次运行重新生成的 coverage/coverage-summary.json。
 * 旧报告或缺失报告都记「未验证」，绝不拿上次的覆盖率冒充本次结果。 */
let coverage = null;
let coverageUnverified = null;
let coverageFailed = false;
if (coverageRequested) {
  const summaryFile = path.join(cwd, 'coverage', 'coverage-summary.json');
  let stat = null;
  try {
    stat = fs.statSync(summaryFile);
  } catch {
    stat = null;
  }
  if (!stat) {
    coverageUnverified = '未找到 coverage/coverage-summary.json（测试运行器需配置 json-summary 报告器）';
  } else if (stat.mtimeMs < runStartedAt - 2000) {
    coverageUnverified = 'coverage/coverage-summary.json 不是本次运行生成的（旧报告不能当本次证据）';
  } else {
    try {
      const data = JSON.parse(fs.readFileSync(summaryFile, 'utf8'));
      const total = data.total || {};
      const pct = Number(total.lines && total.lines.pct);
      if (!Number.isFinite(pct)) {
        coverageUnverified = 'coverage-summary.json 缺少 total.lines.pct';
      } else {
        coverage = {
          lines: pct,
          statements: Number(total.statements && total.statements.pct),
          functions: Number(total.functions && total.functions.pct),
          branches: Number(total.branches && total.branches.pct),
        };
        r.info(
          ("" + "覆盖率（行）" + (pct) + "%（语句 " + (coverage.statements) + "% / 函数 " + (coverage.functions) + "% / 分支 " + (coverage.branches) + "%）"),
        );
        if (minCoverage !== null) {
          if (pct < minCoverage) {
            coverageFailed = true;
            r.fail(("" + "行覆盖率 " + (pct) + "% 低于阈值 " + (minCoverage) + "%"));
          } else {
            r.ok(("" + "行覆盖率 " + (pct) + "% ≥ 阈值 " + (minCoverage) + "%"));
          }
        } else {
          r.note('未给 --min-coverage，只报告不设门禁');
        }
      }
    } catch (error) {
      coverageUnverified = ("" + "coverage-summary.json 解析失败: " + (error.message));
    }
  }
  if (coverageUnverified) r.warn(("" + "未验证：" + (coverageUnverified) + "。结论是「未验证」，不是通过。"));
}

if (!ran) r.warn('结论是「未验证」：没有执行任何测试，不等于测试通过');
if (stageUnverified) r.warn(("" + "结论是「未验证」：" + (stageUnverified)));

jsonOut({ ran, passed, coverage, coverageUnverified, minCoverage });

r.done({
  failExit: (ran && !passed) || coverageFailed,
  toolError: !ran || Boolean(stageUnverified) || Boolean(coverageUnverified),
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
