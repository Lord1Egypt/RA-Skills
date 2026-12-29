#!/usr/bin/env node
/**
 * CI/CD 配置检查：是否有流水线、是否覆盖安装/检查/测试/构建、缓存与触发条件
 *
 * 用法:
 *   node ci-check.mjs                 # 检查常见 CI 配置
 *   node ci-check.mjs --allow-missing # 没有 CI 时只提示，不失败
 *   node ci-check.mjs --dir .github/workflows
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  readJson,
  readText,
  walkFiles,
  jsonOut,
  c,
} from './_lib.mjs';

const root = targetDir();
const configRoot = flag('dir') ? path.resolve(root, flag('dir')) : root;
const r = report('🔁 CI/CD 配置检查');
const allowMissing = hasFlag('allow-missing');

const CONFIGS = [
  { name: 'GitHub Actions', dir: '.github/workflows', exts: ['.yml', '.yaml'] },
  { name: 'GitLab CI', files: ['.gitlab-ci.yml'] },
  { name: 'CircleCI', files: ['.circleci/config.yml', '.circleci/config.yaml'] },
  { name: 'Jenkins', files: ['Jenkinsfile'] },
  { name: 'Azure Pipelines', files: ['azure-pipelines.yml', 'azure-pipelines.yaml'] },
  { name: 'Bitbucket Pipelines', files: ['bitbucket-pipelines.yml'] },
];

const sources = [];
for (const config of CONFIGS) {
  if (config.dir) {
    const dir = path.join(configRoot, config.dir);
    if (fs.existsSync(dir)) {
      const files = walkFiles(dir, { exts: config.exts, maxFiles: 50, maxSize: 2 * 1024 * 1024 });
      files.forEach((file) => sources.push({ name: config.name, file }));
    }
  }
  for (const file of config.files || []) {
    const full = path.join(configRoot, file);
    if (fs.existsSync(full)) sources.push({ name: config.name, file: full });
  }
}

if (sources.length === 0) {
  const message = '没有找到 CI 配置（.github/workflows / .gitlab-ci.yml / Jenkinsfile 等）';
  if (allowMissing) r.warn(message);
  else r.fail(message);
  r.done({
    failExit: !allowMissing,
    extra: [
      '',
      '最小 GitHub Actions 示例（放到 .github/workflows/ci.yml）:',
      '  name: CI',
      '  on: [push, pull_request]',
      '  jobs:',
      '    verify:',
      '      runs-on: ubuntu-latest',
      '      steps:',
      '        - uses: actions/checkout@v4',
      "        - uses: actions/setup-node@v4",
      "          with: { node-version: '20', cache: 'npm' }",
      '        - run: npm ci',
      '        - run: npm run lint --if-present',
      '        - run: npm run typecheck --if-present',
      '        - run: npm test --if-present',
      '        - run: npm run build --if-present',
    ],
  });
  process.exit(allowMissing ? 0 : 1);
}

r.info(("" + "发现 " + (sources.length) + " 份 CI 配置"));
const pkg = readJson(path.join(root, 'package.json'));
const scripts = pkg.ok ? pkg.data.scripts || {} : {};

let hardFail = false;
for (const source of sources) {
  const rel = path.relative(root, source.file);
  const text = readText(source.file) || '';
  r.section(("" + (source.name) + " — " + (rel)));

  const hasRun = /\brun:/.test(text);
  const triggers = /(pull_request(?!_target)|^\s*push:)/im.test(text);

  // 纯 uses 复用的工作流（工具链包装）没有自己的步骤，跳过门禁检查
  if (!hasRun) {
    r.info('工具类工作流（纯 uses 复用），跳过门禁检查');
    continue;
  }

  // 定时/手动触发的维护类工作流不需要 checkout/安装/测试环节
  const maintenance = /\bschedule\b|workflow_dispatch/.test(text) && !triggers;
  if (maintenance) {
    r.info('维护类工作流（定时/手动触发），跳过安装/测试门禁检查');
    continue;
  }

  // 部署/发布工作流只要求门禁与密钥安全，不要求重复安装/测试
  const isDeploy = /deploy|release|preview/i.test(rel) || /deploy|release/i.test(text.slice(0, 200));
  const isUtility = !triggers;
  const isGo = fs.existsSync(path.join(root, 'go.mod'));
  const isRust = fs.existsSync(path.join(root, 'Cargo.toml'));
  // 安全扫描类工作流（codeql/trivy/zizmor）通常不需要安装依赖
  const isScan = /codeql|zizmor|trivy|scan/i.test(rel) || /codeql|zizmor|trivy/i.test(text.slice(0, 200));

  const baseChecks = [
    ['获取代码', /(actions\/checkout|git clone|checkout)/i, 'fail'],
    ['安装依赖', /(npm (ci|install|i\b)|pnpm (install|i\b)|yarn( install)?|bun install|uv (run|sync)|poetry install|pip3? install|python -m pip|docker compose (build|up --wait)|(?:\.)?(?:mvn|mvnw|gradle|gradlew)(\s|\.bat)|go mod download)/i, 'fail'],
    ['自动化测试', /(npm (run )?test|pnpm (run )?test|yarn test|vitest|jest|pytest|go test|mvn(?!w)( (test|verify))?( |\b)|\.?mvnw (test|verify)|gradlew (build|test)|gradle (test|check)|cargo test|playwright|curl\s+http|health[-_]?check)/i, 'warn'],
    ['生产构建', /(npm run build|pnpm (run )?build|yarn build|go build|mvn package|gradle build|docker build|docker compose|cargo (build|package))/i, 'warn'],
    ['代码检查', /(lint|eslint|prettier|ruff|golangci|pre-commit|flake8|mypy|cargo (clippy|fmt)|checkstyle)/i, 'warn'],
    ['依赖/安全检查', /(audit|snyk|trivy|semgrep|dependabot|osv-scanner|zizmor|pip-audit)/i, 'warn'],
    ['依赖缓存', /(cache:|actions\/cache|pnpm\/action-setup|setup-node.*cache|setup-python.*cache|uv-cache)/i, 'warn'],
    ['PR 触发', /(pull_request|merge_request|on:\s*\[[^\]]*pull_request|pr:)/i, 'warn'],
  ];

  // 部署/发布/工具类工作流：只看有没有 checkout 与明文密钥，不强制重复安装/测试
  const usesLocalAction = /uses:\s*\.\/\.github\/actions\//.test(text);
  let gateChecks = isDeploy || isUtility || isScan ? [baseChecks[0]] : baseChecks;
  if (isGo && !isDeploy && !isUtility) {
    gateChecks = gateChecks.filter((check) => check[0] !== '安装依赖');
    r.info('Go 项目：依赖随 go build/test 自动拉取，跳过安装依赖检查');
  }
  if (isRust && !isDeploy && !isUtility) {
    gateChecks = gateChecks.filter((check) => check[0] !== '安装依赖');
    r.info('Rust 项目：依赖随 cargo build/test 自动拉取，跳过安装依赖检查');
  }
  if (usesLocalAction) {
    gateChecks = gateChecks.filter((check) => check[0] !== '安装依赖');
    r.info('安装依赖由本地复合动作（.github/actions）提供，跳过检查');
  }

  for (const [label, re, level] of gateChecks) {
    if (re.test(text)) r.ok(label);
    else if (level === 'fail') {
      if (isDeploy || isUtility) r.info(("" + (label) + "：" + (isDeploy ? '部署' : '工具') + "类工作流不强制"));
      else {
        r.fail(("" + "缺少" + (label) + "步骤"));
        hardFail = true;
      }
    } else r.warn(("" + "缺少" + (label)));
  }

  if (isDeploy) {
    if (!/(if:|when:|only:|environment:|needs:|branches:)/i.test(text)) {
      r.warn('部署工作流没有看到分支/环境门禁');
    } else r.ok('部署有门禁条件');
  } else {
    if (scripts.test && !/(test)/i.test(text)) r.warn('package.json 有 test 脚本，但 CI 没跑');
    if (scripts.build && !/(build)/i.test(text)) r.warn('package.json 有 build 脚本，但 CI 没跑');
  }

  const secretPattern = /\b(password|passwd|token|secret|api[_-]?key)\s*[:=]\s*['"]?[A-Za-z0-9/_+=-]{12,}['"]?/i;
  if (secretPattern.test(text)) r.fail('CI 配置里疑似有明文密钥，改用 Secrets');
  else r.ok('没有明显明文密钥');
}

jsonOut({ configs: sources.map((item) => path.relative(root, item.file)), hardFail });

r.done({
  failExit: hardFail,
  extra: [
    '',
    c.gray('目标：每次 push/PR 都能自动安装、检查、测试、构建；部署只从主分支或手动触发。'),
  ],
});
