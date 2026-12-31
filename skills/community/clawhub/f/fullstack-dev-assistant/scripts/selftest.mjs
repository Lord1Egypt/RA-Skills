#!/usr/bin/env node
/**
 * 脚本自测：用临时 fixture 验证每个检查脚本都能正常运行且关键判定正确。
 * 修改脚本后请先跑这个，避免出现“静默失效”。
 *
 * 用法: node selftest.mjs
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { report, tmpDir, c, args } from './_lib.mjs';

const scriptDir = args.flags.scripts
  ? path.resolve(String(args.flags.scripts))
  : path.dirname(fileURLToPath(import.meta.url));
const r = report('🧪 脚本自测');
const crashPattern = /(SyntaxError|ReferenceError|TypeError:|is not a function|Cannot read propert|Unexpected token|ERR_MODULE_NOT_FOUND)/;

/* ------------------------------------------------------------------ *
 * fixtures
 * ------------------------------------------------------------------ */
const root = tmpDir('fda-selftest');
const nodeFixture = path.join(root, 'node-app');
const miniFixture = path.join(root, 'miniapp');

function write(file, content, bom = false) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, ("" + (bom ? '\uFEFF' : '') + (content)), 'utf8');
}

write(
  path.join(nodeFixture, 'package.json'),
  JSON.stringify(
    {
      name: 'selftest-app',
      version: '1.0.0',
      scripts: {
        dev: 'node -e "setTimeout(()=>{},60000)"',
        build: 'node -e "console.log(\'built\')"',
        test: 'node -e "console.log(\'Tests: 1 passed\')"',
        'test:unit': 'node -e "console.log(\'Tests: 1 passed\')"',
      },
      dependencies: { openai: '^4.0.0' },
    },
    null,
    2,
  ),
  true,
);
// 示例密钥一律拼接构造：源码里不出现连续的 sk- 字面量，否则会被平台凭据扫描
// 判成真实 key（发布门禁 R6 同口径）。运行时拼出的内容与被测样本完全一致，检测语义不变。
const FAKE_KEY = 'sk-' + 'abcdefghijklmnopqrstuvwxyz0123456789';
write(path.join(nodeFixture, '.env'), 'OPENAI_API_KEY=' + FAKE_KEY + '\nPORT=3000\n');
write(
  path.join(nodeFixture, 'src/index.js'),
  [
    'const apiKey = "' + FAKE_KEY + '";',
    'const title = "这是一个硬编码的页面标题";',
    'console.log("你好，这是调试日志");',
    '// TODO: 这里要改',
    'export default apiKey;',
  ].join('\n'),
);
write(
  path.join(nodeFixture, 'README.md'),
  [
    '# Selftest App',
    '这是一个用于自测的项目。',
    '## 环境要求',
    'Node.js >= 20',
    '## 安装',
    'npm install',
    '## 启动',
    'npm run dev',
    '访问 http://localhost:3000',
    '## 环境变量',
    '复制 .env.example 为 .env',
    '## 部署',
    'Docker 部署',
  ].join('\n'),
);
write(path.join(nodeFixture, '.gitignore'), 'node_modules\n.env\ndist\n');
write(
  path.join(nodeFixture, 'Dockerfile'),
  [
    'FROM node:20-alpine AS builder',
    'WORKDIR /app',
    'COPY package*.json ./',
    'RUN npm ci',
    'COPY . .',
    'RUN npm run build',
    'FROM node:20-alpine',
    'WORKDIR /app',
    'COPY --from=builder --chown=node:node /app/dist ./dist',
    'USER node',
    'EXPOSE 3000',
    'HEALTHCHECK CMD node -e "process.exit(0)"',
  ].join('\n'),
);
write(
  path.join(nodeFixture, 'compose.yaml'),
  [
    'services:',
    '  db:',
    '    image: postgres:16-alpine',
    '    volumes: ["pgdata:/var/lib/postgresql/data"]',
    '    healthcheck:',
    '      test: ["CMD-SHELL", "pg_isready"]',
    '    restart: unless-stopped',
    'volumes:',
    '  pgdata:',
  ].join('\n'),
);

write(
  path.join(nodeFixture, 'prisma/schema.prisma'),
  [
    'datasource db {',
    '  provider = "postgresql"',
    '  url      = env("DATABASE_URL")',
    '}',
    'model User {',
    '  id    String @id @default(uuid())',
    '  email String @unique',
    '}',
    'model Order {',
    '  id     String @id @default(uuid())',
    '  amount Int',
    '}',
  ].join('\n'),
);
write(
  path.join(nodeFixture, 'prisma/migrations/20260101000000_init/migration.sql'),
  'CREATE TABLE "User" ("id" TEXT PRIMARY KEY, "email" TEXT NOT NULL);\n',
);
write(path.join(nodeFixture, '.env.example'), 'DATABASE_URL=postgresql://postgres:postgres@localhost:5432/app\n');
write(
  path.join(nodeFixture, '.github/workflows/ci.yml'),
  [
    'name: CI',
    'on: [push, pull_request]',
    'jobs:',
    '  verify:',
    '    runs-on: ubuntu-latest',
    '    steps:',
    '      - uses: actions/checkout@v4',
    '      - uses: actions/setup-node@v4',
    '        with: { node-version: "20", cache: "npm" }',
    '      - run: npm ci',
    '      - run: npm run lint --if-present',
    '      - run: npm run typecheck --if-present',
    '      - run: npm test --if-present',
    '      - run: npm run build --if-present',
    '      - run: npm audit --audit-level=high',
  ].join('\n'),
);
write(
  path.join(nodeFixture, 'openapi.json'),
  JSON.stringify(
    {
      openapi: '3.0.0',
      info: { title: 'Selftest API', version: '1.0.0' },
      servers: [{ url: 'http://127.0.0.1:9' }],
      paths: {
        '/users': { get: { operationId: 'listUsers', responses: { 200: { description: 'ok' } } } },
        '/users/{id}': {
          get: {
            operationId: 'getUser',
            parameters: [{ name: 'id', in: 'path', required: true, schema: { type: 'string' } }],
            responses: { 200: { description: 'ok' } },
          },
        },
        '/orders': { post: { operationId: 'createOrder', responses: { 201: { description: 'created' } } } },
      },
    },
    null,
    2,
  ),
);


write(
  path.join(miniFixture, 'project.config.json'),
  JSON.stringify({ appid: 'wx1234567890', setting: { es6: true, minified: true, urlCheck: true } }, null, 2),
);
write(
  path.join(miniFixture, 'app.json'),
  JSON.stringify(
    {
      pages: ['pages/index/index', 'pages/about/about'],
      window: { navigationBarTitleText: 'demo' },
      tabBar: {
        list: [
          { pagePath: 'pages/index/index', text: '首页', iconPath: 'assets/a.png', selectedIconPath: 'assets/a.png' },
          { pagePath: 'pages/about/about', text: '关于', iconPath: 'assets/a.png', selectedIconPath: 'assets/a.png' },
        ],
      },
      sitemapLocation: 'sitemap.json',
    },
    null,
    2,
  ),
);
write(path.join(miniFixture, 'assets/a.png'), 'fake');
write(path.join(miniFixture, 'sitemap.json'), '{}');
write(path.join(miniFixture, 'pages/index/index.js'), 'Page({ data: { title: "首页" } });');

r.section('OpenAPI YAML 支持');
const yamlDir = path.join(root, 'yaml-spec');
fs.mkdirSync(yamlDir, { recursive: true });
const yamlSpec = [
  'openapi: 3.0.0',
  'info:',
  '  title: Demo',
  '  version: 1.0.0',
  'servers:',
  '  - url: http://localhost:3000',
  'paths:',
  '  /users:',
  '    get:',
  '      operationId: listUsers',
  '      responses:',
  "        '200':",
  '          description: ok',
  '  /users/{id}:',
  '    get:',
  '      operationId: getUser',
  '      parameters:',
  '        - name: id',
  '          in: path',
  '          required: true',
  '          schema:',
  '            type: string',
  '      responses:',
  "        '200':",
  '          description: ok',
].join('\n');
fs.writeFileSync(path.join(yamlDir, 'openapi.yaml'), yamlSpec);

const yamlSmoke = runScript('api-smoke.mjs', yamlDir, ['--openapi', 'openapi.yaml', '--dry-run']);
if (/GET\s+\/users\/1/.test(yamlSmoke.output) && /yaml/.test(yamlSmoke.output)) {
  r.ok('api-smoke 能从 YAML 生成用例');
} else {
  r.fail('api-smoke 未能解析 YAML');
}

const yamlContract = runScript('api-contract-check.mjs', yamlDir, ['--spec', 'openapi.yaml']);
if (/格式: yaml/.test(yamlContract.output) && /定义了 2 个操作/.test(yamlContract.output)) {
  r.ok('api-contract-check 能校验 YAML');
} else {
  r.fail('api-contract-check 未能校验 YAML');
}

r.section('跨格式破坏性变更');
const crossDir = path.join(root, 'cross-spec');
fs.mkdirSync(crossDir, { recursive: true });
spawnSync('git', ['init', '-q'], { cwd: crossDir });
spawnSync('git', ['config', 'user.name', 't'], { cwd: crossDir });
spawnSync('git', ['config', 'user.email', 't@e.com'], { cwd: crossDir });
fs.writeFileSync(
  path.join(crossDir, 'openapi.json'),
  JSON.stringify({
    openapi: '3.0.0',
    info: { title: 'x', version: '1' },
    paths: {
      '/a': { get: { operationId: 'a', responses: { 200: { description: 'ok' } } } },
      '/b': { get: { operationId: 'b', responses: { 200: { description: 'ok' } } } },
    },
  }),
);
spawnSync('git', ['add', '-A'], { cwd: crossDir });
spawnSync('git', ['commit', '-qm', 'init'], { cwd: crossDir });
fs.rmSync(path.join(crossDir, 'openapi.json'), { force: true });
fs.writeFileSync(
  path.join(crossDir, 'openapi.yaml'),
  'openapi: 3.0.0\ninfo:\n  title: x\n  version: 1\npaths:\n  /a:\n    get:\n      operationId: a\n      responses:\n        "200":\n          description: ok\n',
);
const cross = runScript('api-contract-check.mjs', crossDir, ['--spec', 'openapi.yaml']);
if (cross.status === 1 && /删除了 1 个已有端点|GET \/b/.test(cross.output)) {
  r.ok('JSON → YAML 跨格式破坏性变更能识别');
} else {
  r.fail(("" + "跨格式对比未生效（exit " + (cross.status) + "）"));
}

r.section('设计文档检查');
const goodDesign = [
  '# 退款设计',
  '## 背景',
  '整单退款效率低，每单多花 8 分钟。',
  '## 目标',
  '支持部分退款，3 秒内可查。',
  '## 非目标',
  '本期不做跨境退款。',
  '## 方案与决策',
  '- 推荐方案：Fastify + PostgreSQL，因为模板齐全；已做出可跑骨架。',
  '- 关键假设：数据量小于 100 万，单租户。',
  '- 备选方案：Express，改路由层约半天，模板较少。',
  '## 界面与状态',
  '- 空状态：提示暂无可退商品并给出返回按钮。',
  '- 加载：骨架屏；错误：保留已填内容并可重试；无权限：提示无权访问；375px 下单列展示。',
  '## 用户与角色',
  '- 买家：发起退款',
  '- 客服：审核退款',
  '## 用户故事',
  '- 作为买家，我能对单个商品发起退款。',
  '## 验收标准',
  '- [ ] 提交后生成退款单。',
  '- [ ] 审核通过后状态变为 refunded。',
  '- [ ] 金额超限返回 400。',
  '## 数据模型',
  '- Order: id, status, paidAmount',
  '- Refund: id, orderId, amount, status',
  '## 接口',
  '- POST /api/refunds',
  '- GET /api/refunds/{id}',
  '## 权限',
  '| 操作 | 买家 | 客服 |',
  '|---|---|---|',
  '| 发起 | 是 | 否 |',
  '## 边界与异常',
  '- 订单已关闭返回 409。',
  '- 重复提交按幂等键去重。',
  '## 非功能',
  'P95 < 300ms，金额用整数分。',
  '## 成功指标',
  '处理时长降到 3 分钟。',
  '## 发布与回滚',
  '灰度 10%，开关可关闭。',
  '## 风险与未决问题',
  '支付渠道部分退款能力由支付同学在开发前确认。',
].join('\n');
fs.mkdirSync(path.join(nodeFixture, 'docs', 'design'), { recursive: true });
fs.writeFileSync(path.join(nodeFixture, 'docs', 'design', 'refund.md'), goodDesign);
fs.writeFileSync(
  path.join(nodeFixture, 'CHANGELOG.md'),
  '# Changelog\n\n## 1.0.0\n\n- 新增: 退款骨架与 API\n- 修复: 金额精度问题\n',
);
const detailDesign = [
  '# 退款详细设计',
  '## 模块划分与职责',
  '- RefundService: 业务规则；不负责渠道调用',
  '- PaymentGateway: 渠道签名与超时；不负责状态机',
  '## 流程与时序',
  '提交 → 校验 → 生成 pending → 调渠道 → 成功 refunded / 超时重试',
  '## 状态机',
  '- created → pending → refunded',
  '- pending → retrying → manual',
  '- 转换约束：金额不超过实付；幂等键一致',
  '## 数据设计',
  '- refund: id, order_id, amount_cents, status',
  '- 索引: (order_id, status)；唯一: idempotency_key',
  '## 接口详细设计',
  '- POST /api/refunds 入参 itemIds/reason；返回 201 与退款单',
  '- GET /api/refunds/{id} 返回状态',
  '## 错误码表',
  '| 码 | HTTP | 提示 |',
  '|---|---|---|',
  '| REFUND_AMOUNT_EXCEEDED | 422 | 金额超限 |',
  '| ORDER_CLOSED | 409 | 订单已关闭 |',
  '## 幂等与并发',
  '- 幂等键 24 小时去重；乐观锁更新状态；事务只覆盖本地写',
  '## 安全与权限',
  '- 资源级校验 userId；越权返回 404',
  '## 可观测性',
  '- 日志字段 requestId/orderId/refundId；指标成功率',
  '## 测试矩阵',
  '| 需求 | 单元 | 集成 | 系统 | 验收 |',
  '|---|---|---|---|---|',
  '| 金额校验 | 边界值 | API 422 | 超限流程 | Given 超额 Then 422 |',
  '| 幂等 | 同 key 一次 | 并发请求 | 重复点击 | 只生成一条 |',
  '## 迁移与回滚',
  '- 先加可空列再回填；开关可关闭',
  '## 风险与未决',
  '- 渠道部分退款能力需确认',
].join('\n');
fs.writeFileSync(path.join(nodeFixture, 'docs', 'design', 'refund-detail.md'), detailDesign);

fs.mkdirSync(path.join(nodeFixture, 'docs', 'adr'), { recursive: true });
fs.writeFileSync(
  path.join(nodeFixture, 'docs', 'adr', '0001-database.md'),
  [
    '# ADR-0001: 使用 PostgreSQL',
    '## 状态',
    'Accepted',
    '## 背景与问题',
    '需要选一个关系型数据库，团队熟悉 SQL，数据量预计小于 100 万。',
    '## 决策驱动',
    '- 事务一致性',
    '- 运维成本',
    '## 备选方案',
    '- 方案 A: MySQL，团队同样熟悉，但 JSON 查询能力弱。',
    '- 方案 B: SQLite，部署简单，但并发写入受限。',
    '## 决策结论',
    '我们选择 PostgreSQL，因为事务与 JSON 能力满足需求且运维成本可控。',
    '## 后果',
    '- (+) 复杂查询与 JSON 字段支持好',
    '- (-) 需要独立实例',
    '- (~) 后续可能需要连接池调优',
    '## 验证方式',
    '运行 npm test 与 db-check，确认迁移与查询正常。',
    '## 重新评估触发',
    '数据量超过 1000 万或需要多主写入时重评。',
    '## 参考',
    '设计说明 docs/design/refund.md',
    '## 日期',
    '2026-01-01',
    '## 决策人',
    '全栈开发者',
  ].join('\n'),
);

/* git 仓库（用于 git-check） */
spawnSync('git', ['init', '-q'], { cwd: nodeFixture, windowsHide: true });
spawnSync('git', ['config', 'user.name', 'selftest'], { cwd: nodeFixture });
spawnSync('git', ['config', 'user.email', 'selftest@example.com'], { cwd: nodeFixture });

/* ------------------------------------------------------------------ *
 * 逐个运行
 * ------------------------------------------------------------------ */
function runScript(script, cwd, extra = []) {
  const result = spawnSync(process.execPath, [path.join(scriptDir, script), ...extra], {
    cwd,
    encoding: 'utf8',
    timeout: 120_000,
    maxBuffer: 20 * 1024 * 1024,
    windowsHide: true,
    env: { ...process.env, FDA_OFFLINE: '1', NO_COLOR: '1', FDA_NO_EMOJI: '1' },
  });
  const output = ("" + (result.stdout || '') + (result.stderr || ''));
  return { status: result.status, output, crashed: crashPattern.test(output) };
}

const EXPECT = [
  ['env-doctor.mjs', nodeFixture],
  ['dep-doctor.mjs', nodeFixture],
  ['security-check.mjs', nodeFixture],
  ['code-quality.mjs', nodeFixture],
  ['git-check.mjs', nodeFixture],
  ['readme-check.mjs', nodeFixture],
  ['docker-check.mjs', nodeFixture],
  ['build-check.mjs', nodeFixture],
  ['test-run.mjs', nodeFixture],
  ['smoke-test.mjs', nodeFixture],
  ['api-smoke.mjs', nodeFixture],
  ['perf-check.mjs', nodeFixture],
  ['bundle-analyze.mjs', nodeFixture],
  ['ai-app-check.mjs', nodeFixture],
  ['cross-browser-check.mjs', nodeFixture],
  ['accessibility-check.mjs', nodeFixture],
  ['i18n-check.mjs', nodeFixture],
  ['import-graph-check.mjs', nodeFixture],
  ['seo-check.mjs', nodeFixture],
  ['lighthouse-basic.mjs', nodeFixture],
  ['port-check.mjs', nodeFixture],
  ['init-project.mjs', nodeFixture, ['--dry-run']],
  ['env-template.mjs', nodeFixture, ['--check']],
  ['bench.mjs', nodeFixture, ['--files', '60', '--runs', '1']],
  ['db-check.mjs', nodeFixture],
  ['ci-check.mjs', nodeFixture],
  ['api-contract-check.mjs', nodeFixture],
  ['ops-check.mjs', nodeFixture],
  ['detail-check.mjs', nodeFixture],
  ['release-check.mjs', nodeFixture],
  ['config-check.mjs', nodeFixture],
  ['adr-check.mjs', nodeFixture],
  ['wechat-miniapp-doctor.mjs', miniFixture],
];

const outputs = {};
r.section('脚本执行');
for (const [script, cwd, extra] of EXPECT) {
  if (script === 'env-template.mjs') {
    // 先确保 .env.example 存在，再校验
    spawnSync(process.execPath, [path.join(scriptDir, 'env-template.mjs')], { cwd, env: { ...process.env, FDA_OFFLINE: '1' } });
  }
  const result = runScript(script, cwd, extra || []);
  outputs[script] = result.output;
  if (result.crashed) r.fail(("" + (script) + " 崩溃（输出含运行时错误）"));
  else if (result.status === null) r.fail(("" + (script) + " 被超时终止"));
  else r.ok(("" + (script) + " 正常退出（exit " + (result.status) + "）"));
}

/* ------------------------------------------------------------------ *
 * 行为断言
 * ------------------------------------------------------------------ */
r.section('行为断言');

if (/JSON 解析失败/.test(outputs['dep-doctor.mjs'] || '')) {
  r.fail('dep-doctor 无法处理带 BOM 的 package.json');
} else {
  r.ok('dep-doctor 能读取带 BOM 的 package.json');
}

if (/硬编码|API Key|密钥/.test(outputs['security-check.mjs'] || '')) {
  r.ok('security-check 能发现硬编码密钥');
} else {
  r.fail('security-check 漏掉了 fixture 里的密钥');
}

if (/build\/|dist\/|产物/.test(outputs['docker-check.mjs'] || '') && /compose\.yaml|docker-compose/.test(outputs['docker-check.mjs'] || '')) {
  r.ok('docker-check 能识别 compose.yaml');
} else {
  r.fail('docker-check 没有识别 compose.yaml');
}

if (/疑似硬编码中文|发现 \d+ 处/.test(outputs['i18n-check.mjs'] || '')) {
  r.ok('i18n-check 能发现硬编码中文');
} else {
  r.fail('i18n-check 漏掉了中文硬编码');
}

/* 模块依赖体检：悬空导入必改；循环依赖与孤立模块只算建议；别名/外部包/资源文件不误报 */
{
  const dir = path.join(root, 'import-graph');
  write(path.join(dir, 'package.json'), '{"name":"ig","version":"1.0.0"}');
  write(
    path.join(dir, 'src/main.tsx'),
    "import './ok';\nimport './css/app.css';\nimport './gone';\nimport '@/alias';\nimport.meta.glob('./pages/*.tsx');\n",
  );
  write(path.join(dir, 'src/ok.ts'), "import './a';\nimport './sample-text';\nexport const ok = 1;\n");
  write(path.join(dir, 'src/a.ts'), "import './b';\nexport const a = 1;\n");
  write(path.join(dir, 'src/b.ts'), "import './a';\nexport const b = 2;\n");
  write(path.join(dir, 'src/orphan.ts'), 'export const orphan = 3;\n');
  write(path.join(dir, 'src/css/app.css'), 'body { margin: 0; }\n');
  write(path.join(dir, 'src/sample-text.ts'), 'export const sample = "import \'./not-real\';";\n');
  write(path.join(dir, 'src/pages/home.tsx'), 'export default function Home() { return null; }\n');

  const res = runScript('import-graph-check.mjs', dir, []);
  r.assert(
    res.status === 1 && /悬空导入 1 处/.test(res.output) && /src\/main\.tsx:3/.test(res.output) && /\.\/gone/.test(res.output),
    'import-graph 检出悬空相对导入（必改，exit 1）',
    ("" + "import-graph 漏报悬空相对导入（exit " + (res.status) + "）"),
  );
  r.assert(
    /循环依赖 1 组/.test(res.output) && /src\/a\.ts → src\/b\.ts → src\/a\.ts/.test(res.output),
    'import-graph 检出循环依赖并给出环路径',
    ("" + "import-graph 漏报循环依赖（exit " + (res.status) + "）"),
  );
  r.assert(
    /孤立模块/.test(res.output) && /未被任何模块引用的文件 1 个/.test(res.output) && /src\/orphan\.ts/.test(res.output) && !/src\/ok\.ts/.test(res.output),
    'import-graph 检出孤立模块（入口/被引用模块不算）',
    ("" + "import-graph 孤立模块判定不符预期（exit " + (res.status) + "）"),
  );
  r.assert(
    !/pages\/home\.tsx/.test(res.output) && !/css\/app\.css/.test(res.output) && !/alias/.test(res.output) && !/not-real/.test(res.output),
    'import-graph 不误报路由约定文件、CSS 资源与别名导入',
    ("" + "import-graph 误报了不该报的模块（exit " + (res.status) + "）"),
  );

  write(path.join(dir, 'src/main.tsx'), "import './ok';\nexport const main = 1;\n");
  const clean = runScript('import-graph-check.mjs', dir, []);
  r.assert(
    clean.status === 0 && /循环依赖 1 组/.test(clean.output),
    'import-graph 无悬空导入时 exit 0（循环依赖只算建议）',
    ("" + "import-graph 仅建议项仍判失败或漏报（exit " + (clean.status) + "）"),
  );
  const strictRes = runScript('import-graph-check.mjs', dir, ['--strict']);
  r.assert(
    strictRes.status === 1,
    'import-graph --strict 把循环依赖升为失败（exit 1）',
    ("" + "import-graph --strict 未返回 1（exit " + (strictRes.status) + "）"),
  );
}

/* 语言包 key 一致性：某语言漏翻的 key 直接报出来 */
{
  const dir = path.join(root, 'i18n-pair');
  write(path.join(dir, 'package.json'), '{"name":"i18n-pair","version":"1.0.0"}');
  write(path.join(dir, 'src/app.js'), 'export const title = "Hello";\n');
  write(path.join(dir, 'locales/en.json'), JSON.stringify({ nav: { home: 'Home', about: 'About' }, footer: 'All rights reserved' }));
  write(path.join(dir, 'locales/zh.json'), JSON.stringify({ nav: { home: '首页' } }));
  write(path.join(dir, 'src/page.js'), "import { t } from './i18n';\nexport const title = t('nav.home');\nexport const gone = t('nav.missing');\n");
  const res = runScript('i18n-check.mjs', dir, []);
  r.assert(
    /语言包 key 不一致 1 处/.test(res.output) && /zh 比基准 en 少 2 个 key/.test(res.output) && /nav\.about/.test(res.output) && /footer/.test(res.output),
    'i18n-check 检出语言包缺失 key（漏翻）',
    ("" + "i18n-check 漏报语言包缺失 key（exit " + (res.status) + "）"),
  );
  r.assert(
    /代码用到但语言包没有的 key 1 个/.test(res.output) && /nav\.missing/.test(res.output),
    'i18n-check 检出代码用到但语言包缺失的 key',
    ("" + "i18n-check 漏报代码用到但语言包缺失的 key（exit " + (res.status) + "）"),
  );
  const strictRes = runScript('i18n-check.mjs', dir, ['--strict']);
  r.assert(
    strictRes.status === 1,
    'i18n-check --strict 把语言包缺 key 当失败（exit 1）',
    ("" + "i18n-check --strict 未把缺 key 当失败（exit " + (strictRes.status) + "）"),
  );
}

/* 别名解析 + Python/Go 循环导入（import-graph 扩展能力） */
{
  const dir = path.join(root, 'import-graph-alias');
  write(path.join(dir, 'package.json'), '{"name":"iga","version":"1.0.0"}');
  write(path.join(dir, 'tsconfig.json'), JSON.stringify({ compilerOptions: { baseUrl: '.', paths: { '@/*': ['src/*'] } } }));
  write(path.join(dir, 'src/main.ts'), "import '@/util';\nimport '@/missing';\nimport 'react';\n");
  write(path.join(dir, 'src/util.ts'), 'export const u = 1;\n');
  write(path.join(dir, 'py/one.py'), 'from .two import thing\n');
  write(path.join(dir, 'py/two.py'), 'from .one import other\n');
  write(path.join(dir, 'go.mod'), 'module example.com/m\n');
  write(path.join(dir, 'pkg/a/a.go'), 'package a\nimport "example.com/m/pkg/b"\n');
  write(path.join(dir, 'pkg/b/b.go'), 'package b\nimport "example.com/m/pkg/a"\n');
  const res = runScript('import-graph-check.mjs', dir, []);
  r.assert(
    res.status === 1 && /悬空导入 1 处/.test(res.output) && /@\/missing/.test(res.output) && !/'@\/util'/.test(res.output),
    'import-graph 解析 tsconfig paths 别名（命中文件算依赖，缺失报悬空）',
    ("" + "import-graph 别名解析不符预期（exit " + (res.status) + "）"),
  );
  r.assert(
    /循环依赖 2 组/.test(res.output) && /pkg\/a → pkg\/b → pkg\/a/.test(res.output) && /py\/one\.py → py\/two\.py → py\/one\.py/.test(res.output),
    'import-graph 检出 Python 与 Go 的循环导入',
    ("" + "import-graph 漏报 Python/Go 循环导入（exit " + (res.status) + "）"),
  );
}

/* dep-doctor：dependencies 声明但源码没引用的运行时依赖 */
{
  const dir = path.join(root, 'dep-unused');
  write(
    path.join(dir, 'package.json'),
    JSON.stringify({ name: 'dep-unused', version: '1.0.0', dependencies: { usedpkg: '^1.0.0', unusedpkg: '^1.0.0' } }),
  );
  write(path.join(dir, 'src/a.js'), "import x from 'usedpkg';\nexport default x;\n");
  const res = runScript('dep-doctor.mjs', dir, []);
  r.assert(
    /可能未使用的依赖 1 个: unusedpkg/.test(res.output) && !/usedpkg/.test(res.output.replace(/可能未使用的依赖[^\n]*/, '')),
    'dep-doctor 检出未使用的运行时依赖',
    ("" + "dep-doctor 漏报未使用依赖（exit " + (res.status) + "）"),
  );
}

/* test-run 覆盖率门禁：只认本次生成的 coverage-summary.json，低于阈值判失败 */
{
  const dir = path.join(root, 'cov-gate');
  write(path.join(dir, 'package.json'), JSON.stringify({ name: 'cov-gate', version: '1.0.0', scripts: { test: 'node gen.mjs' } }));
  write(
    path.join(dir, 'gen.mjs'),
    "import fs from 'node:fs';fs.mkdirSync('coverage',{recursive:true});fs.writeFileSync('coverage/coverage-summary.json',JSON.stringify({total:{lines:{pct:42},statements:{pct:40},functions:{pct:50},branches:{pct:30}}}));\n",
  );
  const low = runScript('test-run.mjs', dir, ['--coverage', '--min-coverage', '80']);
  r.assert(
    low.status === 1 && /行覆盖率 42% 低于阈值 80%/.test(low.output),
    'test-run 覆盖率低于 --min-coverage 判失败',
    ("" + "test-run 覆盖率阈值不生效（exit " + (low.status) + "）"),
  );
  const okRun = runScript('test-run.mjs', dir, ['--coverage', '--min-coverage', '30']);
  r.assert(
    okRun.status === 0 && /行覆盖率 42% ≥ 阈值 30%/.test(okRun.output),
    'test-run 覆盖率达标时通过',
    ("" + "test-run 覆盖率达标仍判失败（exit " + (okRun.status) + "）"),
  );
  const none = path.join(root, 'cov-none');
  write(path.join(none, 'package.json'), JSON.stringify({ name: 'cov-none', version: '1.0.0', scripts: { test: 'node -e "console.log(1)"' } }));
  const noCov = runScript('test-run.mjs', none, ['--coverage']);
  r.assert(
    noCov.status === 2 && /未验证/.test(noCov.output) && /coverage-summary\.json/.test(noCov.output),
    'test-run 没有本次覆盖率报告时判未验证（exit 2）',
    ("" + "test-run 缺覆盖率报告处理不符预期（exit " + (noCov.status) + "）"),
  );
}

/* bundle-analyze 体积基线：增长超阈值提醒，--save-baseline 落盘 */
{
  const dir = path.join(root, 'bundle-base');
  write(path.join(dir, 'package.json'), JSON.stringify({ name: 'bundle-base', version: '1.0.0', devDependencies: { vite: '^6.0.0' } }));
  write(path.join(dir, 'dist/assets/app.js'), 'x'.repeat(20000));
  write(path.join(dir, 'baseline.json'), JSON.stringify({ savedAt: '2026-01-01T00:00:00.000Z', totalBytes: 10000 }));
  const res = runScript('bundle-analyze.mjs', dir, ['--baseline', 'baseline.json']);
  r.assert(
    res.status === 0 && /产物体积比基线增长 \+100\.0%/.test(res.output) && /超过阈值 10%/.test(res.output),
    'bundle-analyze 基线对比检出体积增长',
    ("" + "bundle-analyze 未提示基线增长（exit " + (res.status) + "）"),
  );
  const save = runScript('bundle-analyze.mjs', dir, ['--save-baseline', 'new-baseline.json']);
  let saved = null;
  try {
    saved = JSON.parse(fs.readFileSync(path.join(dir, 'new-baseline.json'), 'utf8'));
  } catch {
    saved = null;
  }
  r.assert(
    save.status === 0 && saved && saved.totalBytes === 20000,
    'bundle-analyze --save-baseline 写入当前体积基线',
    ("" + "bundle-analyze 保存基线失败（exit " + (save.status) + "）"),
  );
}

/* http-headers-check：CORS 反射+泄露头+Cookie 缺标志判失败，安全头齐全通过，不可达判未验证 */
const PORT_OFFSET = Number(process.env.FDA_TEST_PORT_OFFSET || 0) || 0;
{
  const headersPort = 41998 + PORT_OFFSET;
  const srv = spawn(
    process.execPath,
    [
      '-e',
      ("" + "const http=require('http');http.createServer((req,res)=>{\n        if(req.url==='/bad'){\n          res.setHeader('X-Powered-By','Express');\n          res.setHeader('Access-Control-Allow-Origin',req.headers.origin||'*');\n          res.setHeader('Access-Control-Allow-Credentials','true');\n          res.setHeader('Set-Cookie','sid=1; Path=/');\n          res.writeHead(200,{'Content-Type':'text/plain'});res.end('ok');return;\n        }\n        res.writeHead(200,{'Content-Type':'text/plain','Content-Security-Policy':\"default-src 'self'; frame-ancestors 'none'\",'X-Content-Type-Options':'nosniff','Referrer-Policy':'strict-origin-when-cross-origin','Permissions-Policy':'camera=()'});\n        res.end('ok');\n      }).listen(" + (headersPort) + ",'127.0.0.1');"),
    ],
    { stdio: 'ignore', windowsHide: true },
  );
  await new Promise((resolve) => setTimeout(resolve, 1200));
  const bad = runScript('http-headers-check.mjs', nodeFixture, ['--base', ("" + "http://127.0.0.1:" + (headersPort)), '--path', '/bad']);
  const good = runScript('http-headers-check.mjs', nodeFixture, ['--base', ("" + "http://127.0.0.1:" + (headersPort)), '--path', '/good']);
  const down = runScript('http-headers-check.mjs', nodeFixture, ['--base', 'http://127.0.0.1:1']);
  srv.kill();
  r.assert(
    bad.status === 1 && /CORS 反射任意 Origin 且允许凭据/.test(bad.output) && /X-Powered-By/.test(bad.output) && /Set-Cookie 标志不全/.test(bad.output),
    'http-headers 检出 CORS 反射+泄露头+Cookie 缺标志（exit 1）',
    ("" + "http-headers 漏报 CORS 反射或不安全响应头（exit " + (bad.status) + "）"),
  );
  r.assert(
    good.status === 0 && /X-Content-Type-Options: nosniff/.test(good.output) && /点击劫持防护/.test(good.output),
    'http-headers 安全头齐全时通过',
    ("" + "http-headers 把安全头齐全的响应判成问题（exit " + (good.status) + "）"),
  );
  r.assert(
    down.status === 2 && /未验证/.test(down.output),
    'http-headers 服务不可达判未验证（exit 2）',
    ("" + "http-headers 不可达处理不符预期（exit " + (down.status) + "）"),
  );
}

/* doctor 有阻塞项时给出下一步复跑命令 */
{
  const dir = path.join(root, 'doctor-next');
  write(path.join(dir, 'package.json'), '{"name":"doctor-next","version":"1.0.0"}');
  const res = runScript('doctor.mjs', dir, []);
  r.assert(
    res.status === 1 && /下一步: node scripts\/doctor\.mjs --only "readme-check\.mjs/.test(res.output),
    'doctor 有阻塞项时给出下一步复跑命令',
    ("" + "doctor 未给出下一步复跑命令（exit " + (res.status) + "）"),
  );
}

if (/console\.log/.test(outputs['code-quality.mjs'] || '')) {
  r.ok('code-quality 能统计 console');
} else {
  r.fail('code-quality 没有统计到 console.log');
}

if (/必须处理|缺少|阻塞/.test(outputs['readme-check.mjs'] || '')) {
  r.ok('readme-check 输出结构化结果');
} else {
  r.fail('readme-check 输出异常');
}

if (/主包|分包/.test(outputs['wechat-miniapp-doctor.mjs'] || '')) {
  r.ok('wechat-miniapp-doctor 能读取小程序配置');
} else {
  r.fail('wechat-miniapp-doctor 没有读取到小程序配置');
}

if (/Prisma schema|迁移文件/.test(outputs['db-check.mjs'] || '')) {
  r.ok('db-check 能识别 schema 与迁移');
} else {
  r.fail('db-check 没有识别数据层');
}

if (/安装依赖/.test(outputs['ci-check.mjs'] || '') && /自动化测试/.test(outputs['ci-check.mjs'] || '')) {
  r.ok('ci-check 能识别流水线步骤');
} else {
  r.fail('ci-check 没有识别 CI 步骤');
}

if (/契约文件/.test(outputs['api-contract-check.mjs'] || '') && /定义了 3 个操作/.test(outputs['api-contract-check.mjs'] || '')) {
  r.ok('api-contract-check 能解析 OpenAPI');
} else {
  r.fail('api-contract-check 解析失败');
}

if (/未检测到服务端代码|服务端框架|健康检查/.test(outputs['ops-check.mjs'] || '')) {
  r.ok('ops-check 能识别服务端与运维项');
} else {
  r.fail('ops-check 输出异常');
}

if (/测试矩阵/.test(outputs['detail-check.mjs'] || '') && /得分 \d+\/100/.test(outputs['detail-check.mjs'] || '')) {
  r.ok('detail-check 能评分详细设计');
} else {
  r.fail('detail-check 输出异常');
}

if (/版本号: 1\.0\.0/.test(outputs['release-check.mjs'] || '')) {
  r.ok('release-check 能识别版本');
} else {
  r.fail('release-check 输出异常');
}

if (/环境变量引用/.test(outputs['config-check.mjs'] || '')) {
  r.ok('config-check 能扫描配置');
} else {
  r.fail('config-check 输出异常');
}

if (/得分 \d+\/100/.test(outputs['adr-check.mjs'] || '') && /决策结论/.test(outputs['adr-check.mjs'] || '')) {
  r.ok('adr-check 能识别决策记录');
} else {
  r.fail('adr-check 输出异常');
}

/* smoke-test 语义：404 必须判失败，而不是通过 */
r.section('smoke-test 语义（404 != 通过）');
const port = 41999 + PORT_OFFSET;
const server = spawn(
  process.execPath,
  [
    '-e',
    ("" + "const http=require('http');const s=http.createServer((q,p)=>{p.statusCode=q.url==='/health'?404:200;p.end('ok')});s.listen(" + (port) + ",'127.0.0.1')"),
  ],
  { stdio: 'ignore', windowsHide: true },
);
await new Promise((resolve) => setTimeout(resolve, 1200));
const smoke = runScript('smoke-test.mjs', nodeFixture, ['--base', ("" + "http://127.0.0.1:" + (port)), '--paths', '/,/health']);
server.kill();
if (smoke.status === 1 && /404/.test(smoke.output)) r.ok('404 被正确判为失败');
else r.fail(("" + "smoke-test 判定错误（exit " + (smoke.status) + "）"));

/* api-smoke 凭据只认命令行 --token/--header，不隐式读取环境变量 API_TOKEN */
{
  const authFile = path.join(root, 'api-auth.txt');
  const apiPort = 41997 + PORT_OFFSET;
  const apiServer = spawn(
    process.execPath,
    [
      '-e',
      ("" + "const http=require('http'),fs=require('fs');const s=http.createServer((q,p)=>{fs.writeFileSync(" + (JSON.stringify(authFile)) + ",String(q.headers.authorization||''));p.end('ok')});s.listen(" + (apiPort) + ",'127.0.0.1')"),
    ],
    { stdio: 'ignore', windowsHide: true },
  );
  await new Promise((resolve) => setTimeout(resolve, 1200));
  const prevToken = process.env.API_TOKEN;
  process.env.API_TOKEN = 'env-secret-token';
  const res = runScript('api-smoke.mjs', nodeFixture, ['--base', ("" + "http://127.0.0.1:" + (apiPort)), '--path', '/ping']);
  if (prevToken === undefined) delete process.env.API_TOKEN;
  else process.env.API_TOKEN = prevToken;
  apiServer.kill();
  let sentAuth = 'missing';
  try {
    sentAuth = fs.readFileSync(authFile, 'utf8');
  } catch {
    /* 留给判定 */
  }
  if (sentAuth === '' && !res.output.includes('env-secret-token')) {
    r.ok('api-smoke 不隐式读取环境变量 API_TOKEN（凭据只认命令行）');
  } else {
    r.fail('api-smoke 把环境变量 API_TOKEN 隐式发往测试目标');
  }
}

/* ------------------------------------------------------------------ *
 * doctor 汇总
 * ------------------------------------------------------------------ */
r.section('doctor 汇总入口');
const reportFile = path.join(nodeFixture, 'artifacts', 'doctor.json');
const doctor = runScript('doctor.mjs', nodeFixture, ['--report', reportFile]);
if (doctor.crashed) r.fail('doctor 崩溃');
else if (!/汇总/.test(doctor.output)) r.fail('doctor 没有输出汇总');
else r.ok(("" + "doctor 正常输出汇总（exit " + (doctor.status) + "）"));

let reportOk = false;
try {
  const payload = JSON.parse(fs.readFileSync(reportFile, 'utf8'));
  reportOk = Array.isArray(payload.results) && payload.results.length > 0;
} catch {
  reportOk = false;
}
if (reportOk) r.ok('doctor --report 写出了结构化报告');
else r.fail('doctor --report 没有生成有效 JSON');

/* 输出经济性：AI 把整份输出读进上下文，重复的行就是真金白银的 token。
 * 这三条锁住「默认精简、--verbose 全量、覆盖范围仍可查」的三角。 */
const compactRun = runScript('doctor.mjs', nodeFixture, []);
const passLines = compactRun.output.split('\n').filter((line) => /^\s*通过\s+\S+\s+[\d.]+s$/.test(line));
if (passLines.length === 0) {
  r.ok('非 TTY 默认不逐行打印通过项（通过项只计数，不刷屏）');
} else {
  r.fail(("" + "非 TTY 仍逐行打印了 " + (passLines.length) + " 条通过项：" + (passLines[0].trim())));
}
if (/通过 \d+ 项: \S+/.test(compactRun.output)) {
  r.ok('默认输出给出一行「通过 N 项: 名单」，覆盖范围可查');
} else {
  r.fail('默认输出丢了通过项的覆盖名单，成了黑盒');
}
const verboseRun = runScript('doctor.mjs', nodeFixture, ['--verbose']);
const verbosePass = verboseRun.output.split('\n').filter((line) => /^\s*通过\s+\S+\s+[\d.]+s$/.test(line));
if (verbosePass.length > 0 && verboseRun.output.length > compactRun.output.length) {
  r.ok(("" + "--verbose 恢复逐项输出（" + (verboseRun.output.length) + " B > " + (compactRun.output.length) + " B）"));
} else {
  r.fail('--verbose 没有恢复逐项输出');
}

/* ------------------------------------------------------------------ *
 * 增量检查（--changed）
 * ------------------------------------------------------------------ */
r.section('增量检查 --changed');
spawnSync('git', ['add', '-A'], { cwd: nodeFixture });
spawnSync('git', ['commit', '-m', 'chore: init'], { cwd: nodeFixture });
fs.appendFileSync(
  path.join(nodeFixture, 'src/index.js'),
  '\nconst leakedToken = "sk-" + "z".repeat(32) + ";\n',
);
const changedRun = runScript('security-check.mjs', nodeFixture, ['--changed']);
if (/只扫描\s*\d+\s*个变更文件/.test(changedRun.output)) {
  r.ok('security-check --changed 只扫描变更文件');
} else {
  r.fail('security-check --changed 没有生效');
}
if (/sk-z|硬编码|API Key/.test(changedRun.output)) r.ok('--changed 模式仍能发现新增密钥');
else r.fail('--changed 模式漏掉了新增密钥');

/* ------------------------------------------------------------------ *
 * 项目配置 / pre-commit / --only
 * ------------------------------------------------------------------ */
r.section('项目配置 fda.config.json');
const configFile = path.join(nodeFixture, 'fda.config.json');
fs.writeFileSync(configFile, JSON.stringify({ base: 'http://127.0.0.1:9', paths: '/cfg-probe' }));
const cfgSmoke = runScript('smoke-test.mjs', nodeFixture, []);
if (/http:\/\/127\.0\.0\.1:9/.test(cfgSmoke.output) && /cfg-probe/.test(cfgSmoke.output)) {
  r.ok('fda.config.json 的 base/paths 生效');
} else {
  r.fail('fda.config.json 没有生效');
}
fs.rmSync(configFile, { force: true });

r.section('pre-commit 安装');
spawnSync('git', ['config', 'core.hooksPath', '.git/hooks'], { cwd: nodeFixture });
const hookFile = path.join(nodeFixture, '.git', 'hooks', 'pre-commit');
// 默认只预览：不加 --install 不得写盘
const previewResult = runScript('install-hooks.mjs', nodeFixture, []);
if (!fs.existsSync(hookFile)) {
  r.ok('install-hooks 默认只预览不写钩子');
} else {
  r.fail('install-hooks 未加 --install 就写了钩子');
}
const hookResult = runScript('install-hooks.mjs', nodeFixture, ['--install']);
if (fs.existsSync(hookFile) && fs.readFileSync(hookFile, 'utf8').includes('fullstack-dev-assistant pre-commit')) {
  r.ok('install-hooks --install 写入 pre-commit');
} else {
  r.fail(("" + "install-hooks --install 未写入钩子（exit " + (hookResult.status) + "）"));
}
runScript('install-hooks.mjs', nodeFixture, ['--uninstall']);
if (!fs.existsSync(hookFile)) r.ok('--uninstall 能删除本工具生成的钩子');
else r.fail('--uninstall 未删除钩子');

r.section('doctor --only');
/* 默认输出不再逐行打印通过项（非 TTY 省 token），改用 --verbose 验证过滤生效：
 * 断言的是「--only 真的只跑了匹配项」，verbose 下每项都列出来，才验得实。 */
const onlyRun = runScript('doctor.mjs', nodeFixture, ['--only', 'security', '--verbose']);
if (/检查项: 1/.test(onlyRun.output) && /安全扫描/.test(onlyRun.output)) {
  r.ok('--only 只运行匹配的检查');
} else {
  r.fail('--only 过滤未生效');
}

r.section('OpenAPI 用例生成');
const oas = runScript('api-smoke.mjs', nodeFixture, ['--openapi', 'openapi.json', '--dry-run']);
if (/GET\s+\/users\/1/.test(oas.output) && /GET\s+\/users\b/.test(oas.output)) {
  r.ok('OpenAPI 能生成路径参数用例');
} else {
  r.fail('OpenAPI 用例生成失败');
}


const goodDoc = runScript('design-check.mjs', nodeFixture);
if (goodDoc.status === 0 && /得分 \d+\/100/.test(goodDoc.output)) {
  r.ok('design-check 自动发现并评分');
} else {
  r.fail(("" + "design-check 未能通过合格文档（exit " + (goodDoc.status) + "）"));
}

const badDir = path.join(root, 'design-bad');
fs.mkdirSync(badDir, { recursive: true });
fs.writeFileSync(path.join(badDir, 'bad.md'), '# 想法\n做一个电商，要好看。\nTODO: 以后再说\n');
const badDoc = runScript('design-check.mjs', badDir, ['bad.md']);
if (badDoc.status === 1 && /缺少|占位符|得分/.test(badDoc.output)) {
  r.ok('design-check 能拦截不完整设计');
} else {
  r.fail(("" + "design-check 未拦截不完整设计（exit " + (badDoc.status) + "）"));
}

r.section('真实项目回归（避免误报）');
const fpDir = path.join(root, 'false-positive');
fs.mkdirSync(path.join(fpDir, 'src'), { recursive: true });
fs.mkdirSync(path.join(fpDir, 'test'), { recursive: true });
fs.mkdirSync(path.join(fpDir, '.github', 'workflows'), { recursive: true });
fs.mkdirSync(path.join(fpDir, 'migrations'), { recursive: true });
fs.writeFileSync(
  path.join(fpDir, 'package.json'),
  JSON.stringify({
    name: 'fp-app',
    version: '1.0.0',
    scripts: { build: 'tsc', test: 'vitest run', 'db:seed': 'node seed.js' },
    dependencies: { fastify: '^5', 'close-with-grace': '^2', knex: '^3', '@fastify/env': '^7' },
  }),
);
fs.writeFileSync(
  path.join(fpDir, 'src', 'server.ts'),
  [
    "import closeWithGrace from 'close-with-grace'",
    'const app = Fastify({ logger: true })',
    "app.get('/health', async () => ({ status: 'ok' }))",
    'closeWithGrace({ delay: 500 }, async () => { await app.close() })',
  ].join('\n'),
);
fs.writeFileSync(path.join(fpDir, 'test', 'auth.test.ts'), "const password = 'Password123$'\n");
fs.writeFileSync(
  path.join(fpDir, '.github', 'workflows', 'ci.yml'),
  [
    'name: CI',
    'on: [push, pull_request]',
    'jobs:',
    '  verify:',
    '    runs-on: ubuntu-latest',
    '    steps:',
    '      - uses: actions/checkout@v4',
    '      - run: npm i',
    '      - run: npm run build',
    '      - run: npm test',
    '      - run: npm run lint',
  ].join('\n'),
);
fs.writeFileSync(
  path.join(fpDir, '.github', 'workflows', 'lock.yml'),
  'name: Lock\non: [schedule]\njobs:\n  lock:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo lock\n',
);
fs.writeFileSync(path.join(fpDir, 'migrations', '001.undo.users.sql'), 'DROP TABLE users;\n');
fs.writeFileSync(path.join(fpDir, '.env.example'), 'DATABASE_URL=postgres://localhost:5432/app\n');
fs.writeFileSync(path.join(fpDir, '.gitignore'), 'node_modules/\n.env\ndist/\n');
spawnSync('git', ['init', '-q'], { cwd: fpDir });

for (const [script, label] of [
  ['security-check.mjs', '测试文件中的固定密码不误报'],
  ['ci-check.mjs', 'npm i 与维护类工作流不误报'],
  ['git-check.mjs', '未配置 git 用户不阻塞'],
  ['ops-check.mjs', 'closeWithGrace 视为优雅停机'],
  ['db-check.mjs', 'knex 依赖与 undo 迁移不误报'],
]) {
  const result = runScript(script, fpDir);
  if (result.status === 0) r.ok(label);
  else r.fail(("" + (label) + "（exit " + (result.status) + "）"));
}

r.section('负向断言');
const badDetailDir = path.join(root, 'detail-bad');
fs.mkdirSync(badDetailDir, { recursive: true });
fs.writeFileSync(path.join(badDetailDir, 'bad-detail.md'), '# 详细设计\n随便写写\n');
const badDetail = runScript('detail-check.mjs', badDetailDir, ['bad-detail.md']);
if (badDetail.status === 1) r.ok('detail-check 拦截空详细设计');
else r.fail('detail-check 未拦截空详细设计');

const badVersion = runScript('release-check.mjs', nodeFixture, ['--version', '0.0.0']);
if (badVersion.status === 1 && /0\.0\.0/.test(badVersion.output)) r.ok('release-check 拦截占位版本号');
else r.fail('release-check 未拦截占位版本号');

const badConfigDir = path.join(root, 'config-bad');
fs.mkdirSync(badConfigDir, { recursive: true });
fs.writeFileSync(path.join(badConfigDir, 'package.json'), '{"name":"cfg-bad","version":"1.0.0"}');
fs.writeFileSync(path.join(badConfigDir, 'app.js'), 'console.log(process.env.MISSING_CONFIG_KEY);\n');
fs.writeFileSync(path.join(badConfigDir, '.env.example'), 'PORT=3000\n');
const badConfig = runScript('config-check.mjs', badConfigDir, ['--strict']);
if (badConfig.status === 1 && /MISSING_CONFIG_KEY/.test(badConfig.output)) r.ok('config-check --strict 拦截缺失 key');
else r.fail('config-check --strict 未拦截缺失 key');

const badAdrDir = path.join(root, 'adr-bad');
fs.mkdirSync(badAdrDir, { recursive: true });
fs.writeFileSync(path.join(badAdrDir, '0001-bad.md'), '# ADR\n想用 PostgreSQL\n');
const badAdr = runScript('adr-check.mjs', badAdrDir, ['0001-bad.md']);
if (badAdr.status === 1) r.ok('adr-check 拦截空决策记录');
else r.fail('adr-check 未拦截空决策记录');

const unitRun = runScript('test-run.mjs', nodeFixture, ['--stage', 'unit']);
if (/unit:/.test(unitRun.output) && /通过/.test(unitRun.output)) r.ok('test-run --stage 能跑对应阶段');
else r.fail('test-run --stage 未生效');

const advisoryRun = runScript('doctor.mjs', nodeFixture, ['--only', 'code-quality', '--fail-on', 'advisory']);
if (advisoryRun.status === 1 && /fail-on advisory/.test(advisoryRun.output)) r.ok('--fail-on advisory 能阻断 CI');
else r.fail('--fail-on advisory 未生效');

/* ------------------------------------------------------------------ *
 * 退出码语义 / JSON 洁净度 / 漏扫 / 假红灯（7.16 新增）
 * ------------------------------------------------------------------ */
r.section('退出码语义与契约');

// --json 必须是可直接 JSON.parse 的纯输出，而不是“人读日志 + JSON 尾巴”
for (const script of ['doctor.mjs', 'security-check.mjs']) {
  const res = runScript(script, nodeFixture, ['--json']);
  let okJson = false;
  try {
    okJson = Boolean(JSON.parse(res.output));
  } catch {
    okJson = false;
  }
  if (okJson) r.ok(("" + (script) + " --json 输出可直接 JSON.parse"));
  else r.fail(("" + (script) + " --json 输出无法解析为 JSON"));
}

// --strict 必须能把建议项升级为失败；默认行为仍应通过（防止反过来变成永远失败）
const readmeLoose = runScript('readme-check.mjs', nodeFixture, []);
const readmeStrict = runScript('readme-check.mjs', nodeFixture, ['--strict']);
if (readmeLoose.status === 0 && readmeStrict.status === 1) r.ok('readme-check --strict 能把建议项升级为失败');
else r.fail(("" + "readme-check --strict 未生效（默认 " + (readmeLoose.status) + " / strict " + (readmeStrict.status) + "）"));

// 简介判据：有 H1 后一句话说明就算有简介；只有标题才算缺。
// 旧版拿「全文 > 100 字符」当代理，把合格 README 判成缺简介（字数多但没写用途的反而过）。
const introOk = path.join(root, 'readme-intro');
write(
  path.join(introOk, 'README.md'),
  '# 小工具\n\n命令行批量重命名的小工具，支持预览与回滚。\n\n## 安装\nnpm install\n\n## 启动\nnpm run dev\n',
);
const introBad = path.join(root, 'readme-bare');
write(path.join(introBad, 'README.md'), '# 小工具\n');
const introOkRun = runScript('readme-check.mjs', introOk, ['--json']);
const introBadRun = runScript('readme-check.mjs', introBad, ['--json']);
const introOkJson = (() => {
  try {
    return JSON.parse(introOkRun.output);
  } catch {
    return null;
  }
})();
if (introOkRun.status === 0 && introBadRun.status === 1) {
  r.ok('readme-check 简介判据：一句话说明算通过，只有标题仍判缺失');
} else {
  r.fail(("" + "readme-check 简介判据异常（有说明 " + (introOkRun.status) + " / 只有标题 " + (introBadRun.status) + "）"));
}
if (introOkJson && Array.isArray(introOkJson.missingHard)) r.ok('readme-check --json 输出 missingHard 字段');
else r.fail('readme-check --json 缺少 missingHard 字段');

// --help 必须统一可用：之前传 --help 会被当目录参数（报“目录不存在”），selftest --help 会直接跑全量自测
const helpBroken = [];
for (const script of fs.readdirSync(scriptDir).filter((n) => n.endsWith('.mjs') && !n.startsWith('_'))) {
  const res = spawnSync(process.execPath, [path.join(scriptDir, script), '--help'], {
    cwd: root,
    encoding: 'utf8',
    timeout: 20_000,
    windowsHide: true,
    env: { ...process.env, NO_COLOR: '1', FDA_NO_EMOJI: '1' },
  });
  const out = String(res.stdout || '');
  if (res.status !== 0 || !/通用参数|用法/.test(out)) helpBroken.push(("" + (script) + "(" + (res.status) + ")"));
}
if (helpBroken.length === 0) r.ok('所有脚本 --help 都返回用法并 exit 0');
else r.fail(("" + "--help 不可用：" + (helpBroken.join(', '))));

/* --help 只走用法分支，主流程里的 import 漏项抓不到（真实踩过：git-check 里直接写
 * hasFlag(...) 但 import 列表漏了它，--help 照样 exit 0，跑到 done() 才 ReferenceError）。
 * 静态比对「脚本用到的 _lib 导出」与「它的 import 列表」，零副作用，秒级完成。 */
{
  const libSrc = fs.readFileSync(path.join(scriptDir, '_lib.mjs'), 'utf8');
  const exportNames = [
    ...[...libSrc.matchAll(/^export\s+(?:async\s+)?(?:function|const|let|class)\s+([A-Za-z_$][\w$]*)/gm)].map((m) => m[1]),
    ...[...libSrc.matchAll(/^export\s*\{([^}]+)\}/gm)].flatMap((m) =>
      m[1].split(',').map((part) => part.trim().split(/\s+as\s+/).pop().trim()).filter(Boolean),
    ),
  ];
  const uniqExports = [...new Set(exportNames)];
  const missingImport = [];
  for (const script of fs.readdirSync(scriptDir).filter((n) => n.endsWith('.mjs') && !n.startsWith('_'))) {
    const src = fs.readFileSync(path.join(scriptDir, script), 'utf8');
    /* 必须逐条匹配 import 语句：用 import\s*\{([\s\S]*?)\} 会从文件第一个
     * import 一路吞到 './_lib.mjs'，把 node:child_process 的名字也算进来。 */
    const libImport = [...src.matchAll(/import\s*\{([^{}]*)\}\s*from\s*'([^']+)'/g)].find(
      (m) => m[2] === './_lib.mjs',
    );
    if (!libImport) continue;
    const imported = new Set(
      libImport[1].split(',').map((part) => part.trim().split(/\s+as\s+/)[0].trim()).filter(Boolean),
    );
    const body = src
      .replace(/import\s*\{[\s\S]*?\}\s*from\s*'[^']*';?/g, '')
      .replace(/\/\*[\s\S]*?\*\//g, '')
      .replace(/\/\/.*$/gm, '');
    for (const name of uniqExports) {
      if (imported.has(name)) continue;
      // 脚本自己定义了同名局部量（如 doctor 里的 const report = ...）就不算漏 import
      if (new RegExp(("" + "(?:const|let|var|function)" + "\\" + "s+" + (name) + "\\" + "b")).test(body)) continue;
      /* 只认「裸调用」：lib.readLockPackages(...) 与 foo.run(...) 是成员访问；
       * npm run (dev|start) 这类出现在正则/字符串里的排版也不算。 */
      const callRe = new RegExp(("" + "(?<![." + "\\" + "w$])(?<!npm )(?<!pnpm )(?<!yarn )(?<!bun )" + (name) + "\\" + "s*" + "\\" + "("));
      if (callRe.test(body)) missingImport.push(("" + (script) + ":" + (name)));
    }
  }
  if (missingImport.length === 0) r.ok('所有脚本用到的 _lib 导出都已 import（静态核查，覆盖 --help 抓不到的主流程）');
  else r.fail(("" + "用了未 import 的 _lib 导出：" + (missingImport.join(', '))));
}

/* 索引指向不存在的文件 = AI 照着读却读空，接着就「凭印象写 API」。
 * 两个入口都查：references/INDEX.md（按需加载入口）与 SKILL.md（每次加载）。 */
{
  const skillRoot = path.dirname(scriptDir);
  const refDir = path.join(skillRoot, 'references');
  const existing = new Set(fs.readdirSync(refDir).filter((n) => n.endsWith('.md')));
  const referenced = new Set();
  for (const file of ['SKILL.md', path.join('references', 'INDEX.md')]) {
    const src = fs.readFileSync(path.join(skillRoot, file), 'utf8');
    for (const m of src.matchAll(/\x60((?:references\/)?[a-z0-9-]+\.md)\x60/g)) {
      referenced.add(m[1].replace(/^references\//, ''));
    }
  }
  const dangling = [...referenced].filter((n) => !existing.has(n));
  if (dangling.length === 0) {
    r.ok(("" + "索引里的 " + (referenced.size) + " 个手册全部存在（INDEX.md / SKILL.md 无失效引用）"));
  } else {
    r.fail(("" + "索引指向不存在的文件：" + (dangling.join(', '))));
  }
}

const readmeWeakDir = path.join(root, 'readme-weak');
write(path.join(readmeWeakDir, 'package.json'), '{"name":"rw","version":"1.0.0","scripts":{"dev":"node i.js"}}');
write(
  path.join(readmeWeakDir, 'README.md'),
  [
    '# 弱说明项目',
    '',
    '这个项目的说明写得比较简陋，只覆盖了必要的安装与启动方式，没有写清楚访问地址和部署细节。',
    '',
    '## 安装',
    'npm install',
    '',
    '## 启动',
    'npm run dev',
  ].join('\n'),
);
const readmeWeak = runScript('readme-check.mjs', readmeWeakDir, []);
if (/技术栈说明偏少/.test(readmeWeak.output) && !/说明了技术栈/.test(readmeWeak.output)) {
  r.ok('readme-check 技术栈不足时文案不自相矛盾');
} else {
  r.fail('readme-check 技术栈不足时仍输出“说明了技术栈”');
}

const cqLoose = runScript('code-quality.mjs', nodeFixture, []);
const cqStrict = runScript('code-quality.mjs', nodeFixture, ['--strict']);
if (cqLoose.status === 0 && cqStrict.status === 1) r.ok('code-quality --strict 能把 console 建议升级为失败');
else r.fail(("" + "code-quality --strict 未生效（默认 " + (cqLoose.status) + " / strict " + (cqStrict.status) + "）"));

// 安全扫描必须覆盖部署脚本；零文件时必须说清“未验证”
const shellLeakDir = path.join(root, 'shell-leak');
write(path.join(shellLeakDir, 'package.json'), '{"name":"shell-leak","version":"1.0.0"}');
write(path.join(shellLeakDir, 'deploy/deploy.sh'), '#!/bin/bash\nexport AWS_KEY=' + 'AKI' + 'AZ7XQ3WJ5RTYV2PMN' + '\n');
const shellLeak = runScript('security-check.mjs', shellLeakDir, []);
if (shellLeak.status === 1 && /AKIA|AWS/.test(shellLeak.output)) r.ok('security-check 能扫出 .sh 里的硬编码密钥');
else r.fail('security-check 漏扫 .sh 文件里的硬编码密钥');

const emptyScanDir = path.join(root, 'empty-scan');
fs.mkdirSync(emptyScanDir, { recursive: true });
const emptyScan = runScript('security-check.mjs', emptyScanDir, []);
if (/不代表项目安全/.test(emptyScan.output)) r.ok('security-check 零文件扫描时明确提示未验证');
else r.fail('security-check 零文件扫描仍静默判通过');

// --json 是 SKILL.md 承诺的“全库通用”参数：任何一个脚本解析不出来，CI 就只能靠猜
const jsonProbeDir = path.join(root, 'json-probe');
write(path.join(jsonProbeDir, 'package.json'), JSON.stringify({ name: 'jp', version: '1.0.0' }));
write(
  path.join(jsonProbeDir, 'README.md'),
  '# JSON 探针\n\n用于验证各脚本 --json 输出的示例项目，简介长度足够通过阈值。\n\n## 安装\nnpm install\n\n## 启动\nnpm run dev\n\n## 配置\n.env\n',
);
write(path.join(jsonProbeDir, 'src/a.js'), 'export const a = 1;\n');
const jsonScripts = [
  'adr-check.mjs',
  'code-quality.mjs',
  'config-check.mjs',
  'cross-browser-check.mjs',
  'design-check.mjs',
  'detail-check.mjs',
  'docker-check.mjs',
  'error-triage.mjs',
  'git-check.mjs',
  'i18n-check.mjs',
  'import-graph-check.mjs',
  'http-headers-check.mjs',
  'readme-check.mjs',
  'release-check.mjs',
  'test-run.mjs',
];
const jsonBroken = [];
for (const script of jsonScripts) {
  const res = spawnSync(process.execPath, [path.join(scriptDir, script), '--json'], {
    cwd: jsonProbeDir,
    encoding: 'utf8',
    timeout: 60_000,
    maxBuffer: 20 * 1024 * 1024,
    windowsHide: true,
    env: { ...process.env, FDA_OFFLINE: '1', NO_COLOR: '1', FDA_NO_EMOJI: '1' },
  });
  let parsed = null;
  try {
    parsed = JSON.parse(String(res.stdout || '').trim());
  } catch {
    /* 记入失败清单 */
  }
  // 要求：可解析 + 带 exitCode 且等于真实退出码。CI 只读 JSON 判断结果，
  // 缺字段或对不上就等于没法用（旧版 11 个脚本缺 exitCode、env-template 还对不上）。
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) jsonBroken.push(script);
  else if (parsed.exitCode !== res.status) jsonBroken.push(("" + (script) + "(exitCode=" + (parsed.exitCode) + "≠" + (res.status) + ")"));
}
if (jsonBroken.length === 0) r.ok(("" + "--json 契约：" + (jsonScripts.length) + " 个检查脚本均为可解析 JSON 且 exitCode 与退出码一致"));
else r.fail(("" + "--json 输出不可解析：" + (jsonBroken.join(', '))));

// done() 末尾会重算 process.exitCode：在它之前直接赋值等于没设。
// adr/detail/ops/config/release 五个脚本都踩过这个坑（--strict 变成死参数），用静态检查钉住。
const shadowedExit = [];
for (const file of fs.readdirSync(scriptDir).filter((name) => name.endsWith('.mjs') && !name.startsWith('_'))) {
  if (file === 'selftest.mjs') continue;
  const lines = fs.readFileSync(path.join(scriptDir, file), 'utf8').split(/\r?\n/);
  lines.forEach((line, index) => {
    if (!/process\.exitCode\s*=/.test(line)) return;
    for (let i = index + 1; i < Math.min(index + 6, lines.length); i += 1) {
      if (/\br\.done\(|report\.done\(/.test(lines[i])) {
        shadowedExit.push(("" + (file) + ":" + (index + 1)));
        break;
      }
    }
  });
}
if (shadowedExit.length === 0) r.ok('没有脚本在 done() 之前写 process.exitCode（--strict 不会被悄悄覆盖）');
else r.fail(("" + "done() 会覆盖先前设置的退出码：" + (shadowedExit.join(', '))));

// package.json 语法坏掉时，Node 在加载脚本前就抛 "Invalid package config"：
// 父进程必须把 cwd 放到 skill 目录、用 FDA_TARGET_DIR 指目标，否则最需要诊断的时候工具自己先崩。
const brokenPkgDir = path.join(root, 'broken-pkg');
write(path.join(brokenPkgDir, 'package.json'), '{ "name": "broken",, }');
write(path.join(brokenPkgDir, 'README.md'), '# 坏项目\n\n这是一个 package.json 语法错误的项目，用于验证工具不会在启动期崩溃。\n');
const brokenRun = spawnSync(process.execPath, [path.join(scriptDir, 'doctor.mjs'), brokenPkgDir, '--json'], {
  cwd: scriptDir,
  encoding: 'utf8',
  timeout: 120_000,
  maxBuffer: 20 * 1024 * 1024,
  windowsHide: true,
  env: { ...process.env, NO_COLOR: '1', FDA_NO_EMOJI: '1' },
});
let brokenJson = null;
try {
  brokenJson = JSON.parse(String(brokenRun.stdout || '').trim());
} catch {
  /* 留给判定 */
}
if (!/Invalid package config/.test(String(brokenRun.stderr || '')) && brokenJson && brokenJson.summary) {
  r.ok('package.json 语法错误时 doctor 仍给出报告（不在启动期崩栈）');
} else {
  r.fail('package.json 语法错误导致 doctor 崩栈，拿不到任何诊断');
}

// deliver 是 CI 的集成入口：--json 必须只有一个 JSON 对象，混进人读日志就没法解析
const deliveryDir = path.join(root, 'deliver-probe');
write(path.join(deliveryDir, 'package.json'), JSON.stringify({ name: 'dp', version: '1.0.0' }));
write(
  path.join(deliveryDir, 'README.md'),
  '# 交付探针\n\n用于验证 deliver --json 输出的示例项目，说明文字长度足够通过检查阈值。\n\n## 安装\nnpm install\n\n## 启动\nnpm run dev\n\n## 配置\n.env\n',
);
const deliverRun = spawnSync(
  process.execPath,
  [path.join(scriptDir, 'deliver.mjs'), deliveryDir, '--no-fix', '--json'],
  {
    cwd: scriptDir,
    encoding: 'utf8',
    timeout: 180_000,
    maxBuffer: 20 * 1024 * 1024,
    windowsHide: true,
    env: { ...process.env, FDA_OFFLINE: '1', NO_COLOR: '1', FDA_NO_EMOJI: '1' },
  },
);
let deliverJson = null;
try {
  deliverJson = JSON.parse(String(deliverRun.stdout || '').trim());
} catch {
  /* 留给判定 */
}
if (deliverJson && typeof deliverJson.final === 'string') {
  r.ok(("" + "deliver --json 输出纯 JSON（终止状态 " + (deliverJson.final) + "）"));
} else {
  r.fail('deliver --json 输出混入了人读日志，CI 无法 JSON.parse');
}

// 非法参数不能变成“项目缺陷”
const badTimeout = runScript('doctor.mjs', nodeFixture, ['--timeout=abc']);
if (badTimeout.status === 2 && /--timeout/.test(badTimeout.output) && !/超时 NaN/.test(badTimeout.output)) {
  r.ok('doctor 拒绝非法 --timeout，不再误判全部检查超时');
} else {
  r.fail('doctor 对非法 --timeout 的处理不正确');
}

// --with-server 的目标转发：只给 --base（没给 --port）也要原样转发给服务类检查，
// 不能让子检查各自去连默认 localhost:3000。
{
  const baseOnly = runScript('doctor.mjs', nodeFixture, ['--with-server', '--base', 'http://127.0.0.1:1', '--only', 'smoke', '--verbose']);
  if (/冒烟测试: http:\/\/127\.0\.0\.1:1/.test(baseOnly.output) && !/未指定 --base\/--port/.test(baseOnly.output)) {
    r.ok('doctor --with-server --base 转发给服务类检查（不依赖 --port）');
  } else {
    r.fail('doctor --with-server --base 没有转发给服务类检查');
  }
  const positionalBase = runScript('doctor.mjs', nodeFixture, ['--with-server', 'http://127.0.0.1:1', '--only', 'smoke', '--verbose']);
  if (/冒烟测试: http:\/\/127\.0\.0\.1:1/.test(positionalBase.output)) {
    r.ok('doctor --with-server 位置 URL 也能转发');
  } else {
    r.fail('doctor --with-server 位置 URL 没有转发');
  }
  const badBase = runScript('doctor.mjs', nodeFixture, ['--with-server', '--base', 'ftp://x', '--only', 'smoke']);
  if (badBase.status === 2 && /--base/.test(badBase.output)) {
    r.ok('doctor 拒绝非 http(s) 的 --base');
  } else {
    r.fail(("" + "doctor 对非法 --base 的处理不正确（exit " + (badBase.status) + "）"));
  }
}

// 项目 fda.config.json 的 base 不能盖掉命令行显式给的 --base / 位置地址
{
  const cfgFile = path.join(nodeFixture, 'fda.config.json');
  fs.writeFileSync(cfgFile, JSON.stringify({ base: 'http://127.0.0.1:9', paths: '/cfg-probe' }));
  const cliWins = runScript('smoke-test.mjs', nodeFixture, ['--base', 'http://127.0.0.1:1']);
  if (/http:\/\/127\.0\.0\.1:1/.test(cliWins.output) && !/127\.0\.0\.1:9/.test(cliWins.output)) {
    r.ok('smoke-test 命令行 --base 优先于 fda.config.json');
  } else {
    r.fail('smoke-test 的 --base 被 fda.config.json 盖掉了');
  }
  fs.rmSync(cfgFile, { force: true });
}

// lint-check --fix 不能改写含非法 UTF-8 字节的文件（解码→写回会永久丢字节）
{
  const dir = path.join(root, 'lint-utf8');
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, 'bad.mjs');
  const original = Buffer.concat([
    Buffer.from('export const a = 1;  \r\n\n\n'),
    Buffer.from([0xff, 0xfe]),
    Buffer.from('\n'),
  ]);
  fs.writeFileSync(file, original);
  const res = runScript('lint-check.mjs', dir, ['--fix']);
  const after = fs.readFileSync(file);
  if (/非法 UTF-8/.test(res.output) && after.equals(original)) {
    r.ok('lint-check --fix 跳过非法 UTF-8 文件，原始字节不被改写');
  } else {
    r.fail('lint-check --fix 改写了非法 UTF-8 文件（字节丢失）');
  }
}

// JSON 的 ok / exitCode 必须与最终进程退出码一致
{
  const dir = path.join(root, 'json-status');
  fs.mkdirSync(dir, { recursive: true });
  const probe = path.join(dir, 'probe.mjs');
  const libUrl = pathToFileURL(path.join(scriptDir, '_lib.mjs')).href;
  fs.writeFileSync(
    probe,
    ("" + "import { report, jsonOut } from " + (JSON.stringify(libUrl)) + ";" + "\n") +
      ("" + "const r = report('probe');" + "\n" + "jsonOut({ ok: true, nested: 1 });" + "\n" + "r.fail('boom');" + "\n" + "r.done();" + "\n"),
    'utf8',
  );
  const run = spawnSync(process.execPath, [probe, '--json'], { cwd: dir, encoding: 'utf8' });
  let parsed = null;
  try {
    parsed = JSON.parse(run.stdout);
  } catch {
    /* 留给判定 */
  }
  if (run.status === 1 && parsed && parsed.ok === false && parsed.exitCode === 1) {
    r.ok('--json 的 ok/exitCode 与进程退出码一致（不因先 jsonOut 报成功而冲突）');
  } else {
    r.fail(("" + "--json 状态与退出码不一致（exit " + (run.status) + "，JSON " + (JSON.stringify(parsed).slice(0, 120)) + "）"));
  }
}

// test-quality：零测试文件不能显示成通过
{
  const dir = path.join(root, 'no-tests');
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'package.json'), '{"name":"no-tests","version":"1.0.0"}\n', 'utf8');
  const res = runScript('test-quality-check.mjs', dir, []);
  if (res.status === 2 && /未验证/.test(res.output)) {
    r.ok('test-quality 零测试文件判未验证（exit 2），不显示通过');
  } else {
    r.fail(("" + "test-quality 零测试文件仍按通过处理（exit " + (res.status) + "）"));
  }
}

// test-run：请求的阶段脚本不存在时不能显示成通过（没跑任何用例 = 未验证 exit 2）
{
  const res = runScript('test-run.mjs', nodeFixture, ['--stage', 'e2e']);
  if (res.status === 2 && /未验证/.test(res.output)) {
    r.ok('test-run 缺少阶段脚本判未验证（exit 2），不显示通过');
  } else {
    r.fail(("" + "test-run 阶段脚本缺失仍判成功（exit " + (res.status) + "）"));
  }
}

// lint-check --fix 不能裁剪 JS 模板字符串字面量里的行尾空白（那是内容本身）
{
  const dir = path.join(root, 'lint-template');
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, 'tpl.mjs');
  const content = 'export const t = \x60line one  \nline two\x60;\n';
  fs.writeFileSync(file, content, 'utf8');
  runScript('lint-check.mjs', dir, ['--fix']);
  const after = fs.readFileSync(file, 'utf8');
  if (after === content) {
    r.ok('lint-check --fix 保留模板字符串字面量内的行尾空白');
  } else {
    r.fail('lint-check --fix 改写了模板字符串内的字面空白');
  }
}

// lint-check --fix 不能改 YAML 块标量 / Shell heredoc 的字面行尾空白
{
  const dir = path.join(root, 'lint-yaml');
  fs.mkdirSync(dir, { recursive: true });
  const yamlFile = path.join(dir, 'deploy.yml');
  const yamlContent = 'script: |\n  echo ok  \n  echo done\n';
  fs.writeFileSync(yamlFile, yamlContent, 'utf8');
  runScript('lint-check.mjs', dir, ['--fix']);
  const yamlAfter = fs.readFileSync(yamlFile, 'utf8');
  if (yamlAfter === yamlContent) {
    r.ok('lint-check --fix 保留 YAML/Shell 字面行尾空白（只报告不自动改）');
  } else {
    r.fail('lint-check --fix 改写了 YAML/Shell 字面行尾空白');
  }
}

// security-check：裸凭据 token 在输出里必须打码，不能泄漏完整密钥
{
  const dir = path.join(root, 'sec-mask');
  fs.mkdirSync(dir, { recursive: true });
  const fakeAws = 'AKIA' + 'ABCDEFGHIJKLMNOP';
  fs.writeFileSync(path.join(dir, 'app.js'), ("" + "const aws = " + (fakeAws) + ";" + "\n"), 'utf8');
  const res = runScript('security-check.mjs', dir, []);
  if (!res.output.includes(fakeAws) && /\*\*\*/.test(res.output)) {
    r.ok('security-check 输出不泄漏完整凭据（裸 token 已打码）');
  } else {
    r.fail('security-check 输出泄漏了完整凭据');
  }
}

// .env.example：协议要按原值推断，--check 缺 key 必须失败
const envDir = path.join(root, 'env-gen');
write(path.join(envDir, '.env'), 'DATABASE_URL=postgres://u:p@db:5432/prod\nREDIS_URL=redis://cache:6379\nJWT_SECRET=abc123\n');
runScript('env-template.mjs', envDir, []);
const genText = fs.existsSync(path.join(envDir, '.env.example')) ? fs.readFileSync(path.join(envDir, '.env.example'), 'utf8') : '';
if (/DATABASE_URL=postgresql:\/\//.test(genText) && /REDIS_URL=redis:\/\//.test(genText)) {
  r.ok('env-template 按原协议生成 URL 模板');
} else {
  r.fail('env-template 把数据库/缓存 URL 生成成了错误协议');
}
write(path.join(envDir, '.env.example'), 'OTHER=1\n');
const envCheck = runScript('env-template.mjs', envDir, ['--check']);
if (envCheck.status === 1 && /缺少 key/.test(envCheck.output)) r.ok('env-template --check 缺 key 时返回 1');
else r.fail(("" + "env-template --check 缺 key 仍返回 " + (envCheck.status)));
// 生成结果只能落在目标项目目录内：--out ../ 直接拒绝；fda.config.json 里的 in/out 不生效
{
  const envOutDir = path.join(root, 'env-out');
  fs.mkdirSync(envOutDir, { recursive: true });
  fs.writeFileSync(path.join(envOutDir, '.env'), 'SECRET_KEY=super-secret-value-123\nPUBLIC=1\n', 'utf8');
  const outside = path.join(root, 'escaped.env.example');
  const badOut = runScript('env-template.mjs', envOutDir, ['--out', '../escaped.env.example']);
  r.assert(badOut.status === 2 && !fs.existsSync(outside),
    'env-template：--out 越出项目目录被拒绝（exit 2）',
    ("" + "env-template 允许 --out 写项目外（exit " + (badOut.status) + "，文件存在 " + (fs.existsSync(outside)) + "）"));
  fs.writeFileSync(path.join(envOutDir, 'fda.config.json'), JSON.stringify({ out: '../escaped2.env.example', in: '../.env' }), 'utf8');
  const cfgRun = runScript('env-template.mjs', envOutDir, []);
  r.assert(cfgRun.status === 0 && fs.existsSync(path.join(envOutDir, '.env.example')) && !fs.existsSync(path.join(root, 'escaped2.env.example')),
    'env-template：不读项目配置里的 in/out（不会被配置改写出项目）',
    ("" + "env-template 受 fda.config.json 影响把输出写到项目外（exit " + (cfgRun.status) + "）"));
}

// 小程序体积：源码体积不等于上传包体积，2MB 附近不能直接判死
const bigMini = (name, mb) => {
  const dir = path.join(root, name);
  write(path.join(dir, 'project.config.json'), JSON.stringify({ appid: 'wx1234567890abcdef', miniprogramRoot: './' }));
  write(path.join(dir, 'app.json'), JSON.stringify({ pages: ['pages/index/index'] }));
  write(path.join(dir, 'pages/index/index.js'), 'Page({ data: {} });');
  write(path.join(dir, 'pages/index/index.wxml'), '<view>hi</view>');
  write(path.join(dir, 'assets/big.txt'), 'x'.repeat(Math.round(mb * 1024 * 1024)));
  return dir;
};
const mini25 = bigMini('mini-2p5m', 2.5);
const mini45 = bigMini('mini-4p5m', 4.5);
const r25 = runScript('wechat-miniapp-doctor.mjs', mini25, []);
const r45 = runScript('wechat-miniapp-doctor.mjs', mini45, []);
if (r25.status === 0 && /超过 2MB 预算/.test(r25.output)) r.ok('小程序主包 2.5MB 只提示、不误判失败');
else r.fail(("" + "小程序主包 2.5MB 判定错误（status " + (r25.status) + "）"));
if (r45.status === 1) r.ok('小程序主包 4.5MB 判为必改');
else r.fail(("" + "小程序主包 4.5MB 未判必改（status " + (r45.status) + "）"));

// port-check --strict：端口被占用必须失败
const holder = spawn(
  process.execPath,
  ['-e', 'const s=require("net").createServer();s.listen(0,"127.0.0.1",()=>{console.log(s.address().port)})'],
  { stdio: ['ignore', 'pipe', 'ignore'], windowsHide: true },
);
const heldPort = await new Promise((resolve) => {
  const timer = setTimeout(() => resolve(0), 3000);
  holder.stdout.once('data', (chunk) => {
    clearTimeout(timer);
    resolve(Number(String(chunk).trim()));
  });
});
if (heldPort > 0) {
  const portRun = runScript('port-check.mjs', nodeFixture, [String(heldPort), '--strict']);
  if (portRun.status === 1 && portRun.output.includes(String(heldPort))) r.ok('port-check --strict 端口占用时返回 1');
  else r.fail(("" + "port-check --strict 未生效（status " + (portRun.status) + "）"));
} else {
  r.warn('端口夹具未就绪，跳过 port-check --strict 断言');
}
holder.kill();

// httpRequest 库层兜底：--timeout=abc 这类调用方传进来的 NaN，旧版会让
// ClientRequest 在 timers 层抛 ERR_OUT_OF_RANGE 把整个脚本崩掉。
// 这里直接 import 库函数验证：NaN / 0 / -1 都要落到默认值，不能崩。
{
  const lib = await import(pathToFileURL(path.join(scriptDir, '_lib.mjs')).href);
  let crashed = null;
  let allFailed = true;
  for (const bad of [Number.NaN, 0, -1, Number.POSITIVE_INFINITY]) {
    try {
      const res = await lib.httpRequest('http://127.0.0.1:1', { timeout: bad });
      if (res.ok !== false) allFailed = false;
    } catch (error) {
      crashed = error;
      break;
    }
  }
  if (crashed) r.fail(("" + "httpRequest 非法 timeout 崩栈: " + (crashed.message)));
  else if (!allFailed) r.fail('httpRequest 非法 timeout 未按"连不上"处理');
  else r.ok('httpRequest 非法 timeout（NaN/0/-1/Infinity）兜底不崩栈');
}

/* 依赖审计兜底：锁文件解析 + 镜像端点识别。
 * 这两条是「本机没装 yarn/bun」「registry 配的是 npmmirror」两个真实场景的唯一出路。
 * 解析错一个版本，就会把有漏洞说成没漏洞——所以逐条钉住，不靠"看着差不多"。 */
{
  const lib = await import(pathToFileURL(path.join(scriptDir, '_lib.mjs')).href);

  // ① yarn.lock：berry 单 selector / berry 多 selector 逗号合并 / v1 的 version "x"
  //    + 同包多版本必须都保留（实测 berry 锁里 express 带 debug@2.6.9、顶层又装
  //      debug@4.4.3，按包名去重会少查一个版本 = 漏报漏洞）
  const yarnDir = path.join(root, 'lock-yarn');
  write(
    path.join(yarnDir, 'yarn.lock'),
    [
      '# THIS IS AN AUTOGENERATED FILE',
      '',
      '"@babel/core@npm:^7.0.0, @babel/core@npm:^7.24.0":',
      '  version: 7.24.1',
      '  resolution: "@babel/core@npm:7.24.1"',
      '',
      'lodash@^4.17.15, lodash@^4.17.21:',
      '  version "4.17.21"',
      '',
      'debug@^2.6.9:',
      '  version "2.6.9"',
      '',
      'debug@^4.3.4:',
      '  version: 4.4.3',
      '',
      '__metadata:',
      '  version: 8',
      '',
    ].join('\n'),
  );
  const yarnPkgs = lib.readLockPackages(yarnDir, 'yarn') || [];
  const yarnMap = Object.fromEntries(yarnPkgs.map((x) => [x.name, x.version]));
  const yarnVers = yarnPkgs.map((x) => ("" + (x.name) + "@" + (x.version))).sort();
  const multiOk = yarnVers.includes('debug@2.6.9') && yarnVers.includes('debug@4.4.3');
  if (
    yarnMap['@babel/core'] === '7.24.1' &&
    yarnMap.lodash === '4.17.21' &&
    yarnPkgs.length === 4 &&
    multiOk
  ) {
    r.ok('yarn.lock 解析：多 selector 合并、scoped 包、v1 引号版本、同包多版本全取到');
  } else {
    r.fail(("" + "yarn.lock 解析错误：" + (JSON.stringify(yarnVers))));
  }

  // ② pnpm-lock.yaml：v9 带引号 + peer 后缀、v6 前导斜杠、importers 段不能当包
  const pnpmDir = path.join(root, 'lock-pnpm');
  write(
    path.join(pnpmDir, 'pnpm-lock.yaml'),
    [
      'lockfileVersion: "9.0"',
      '',
      'importers:',
      '  .:',
      '    dependencies:',
      '      lodash:',
      '        specifier: ^4.17.21',
      '        version: 4.17.21',
      '',
      'packages:',
      '  "@emnapi/runtime@1.7.1":',
      '    resolution:',
      '      integrity: sha512-aaa',
      '    engines: { node: ">=10" }',
      '',
      '  debug@4.4.3(supports-color@8.1.1):',
      '    resolution:',
      '      integrity: sha512-bbb',
      '',
      'snapshots:',
      '  debug@4.4.3:',
      '    dependencies:',
      '      ms: 2.1.3',
      '',
    ].join('\n'),
  );
  const pnpmPkgs = lib.readLockPackages(pnpmDir, 'pnpm') || [];
  const pnpmVers = pnpmPkgs.map((x) => ("" + (x.name) + "@" + (x.version))).sort();
  // 期望恰好 2 条：scoped 包 + debug 精确版本剥离 peer；importers/snapshots 段不计
  if (pnpmVers.length === 2 && pnpmVers[0] === '@emnapi/runtime@1.7.1' && pnpmVers[1] === 'debug@4.4.3') {
    r.ok('pnpm-lock(v9) 解析：peer 后缀剥离、scoped 包、importers/snapshots 段不误算');
  } else {
    r.fail(("" + "pnpm-lock 解析错误：" + (JSON.stringify(pnpmVers))));
  }

  // ②b pnpm v6 的前导斜杠写法（/name@version:）
  const pnpm6Dir = path.join(root, 'lock-pnpm6');
  write(
    path.join(pnpm6Dir, 'pnpm-lock.yaml'),
    ['lockfileVersion: 5.4', '', 'packages:', '  /debug@4.3.4:', '    resolution: { integrity: sha512-ccc }', ''].join('\n'),
  );
  const pnpm6 = lib.readLockPackages(pnpm6Dir, 'pnpm') || [];
  if (pnpm6.length === 1 && pnpm6[0].name === 'debug' && pnpm6[0].version === '4.3.4') {
    r.ok('pnpm-lock(v6) 解析：前导斜杠写法取到精确版本');
  } else {
    r.fail(("" + "pnpm-lock v6 解析错误：" + (JSON.stringify(pnpm6))));
  }

  // ②c package-lock v3：键是 "node_modules/<name>"，嵌套就是 "node_modules/a/node_modules/b"，
  //     根条目 "" 与 workspace 目录条目没有 version，不能算包
  const npm3Dir = path.join(root, 'lock-npm3');
  write(
    path.join(npm3Dir, 'package-lock.json'),
    [
      '{',
      '  "lockfileVersion": 3,',
      '  "packages": {',
      '    "": { "name": "x", "version": "1.0.0" },',
      '    "node_modules/lodash": { "version": "4.17.21" },',
      '    "node_modules/@scope/pkg": { "version": "2.0.0" },',
      '    "node_modules/ms": { "version": "2.0.0" },',
      '    "node_modules/send/node_modules/ms": { "version": "2.1.3" }',
      '  }',
      '}',
    ].join('\n'),
  );
  const npm3Vers = (lib.readLockPackages(npm3Dir, 'npm') || []).map((x) => ("" + (x.name) + "@" + (x.version))).sort();
  if (npm3Vers.join(',') === '@scope/pkg@2.0.0,lodash@4.17.21,ms@2.0.0,ms@2.1.3') {
    r.ok('package-lock(v3) 解析：node_modules 路径、scoped 包、嵌套多版本、根条目跳过');
  } else {
    r.fail(("" + "package-lock v3 解析错误：" + (JSON.stringify(npm3Vers))));
  }

  // ②d package-lock v1：没有 packages 段，只有可嵌套的 dependencies
  const npm1Dir = path.join(root, 'lock-npm1');
  write(
    path.join(npm1Dir, 'package-lock.json'),
    [
      '{',
      '  "lockfileVersion": 1,',
      '  "dependencies": {',
      '    "lodash": { "version": "4.17.21" },',
      '    "debug": { "version": "2.6.9", "dependencies": { "ms": { "version": "2.0.0" } } },',
      '    "ms": { "version": "2.1.3" }',
      '  }',
      '}',
    ].join('\n'),
  );
  const npm1Vers = (lib.readLockPackages(npm1Dir, 'npm') || []).map((x) => ("" + (x.name) + "@" + (x.version))).sort();
  if (npm1Vers.join(',') === 'debug@2.6.9,lodash@4.17.21,ms@2.0.0,ms@2.1.3') {
    r.ok('package-lock(v1) 解析：嵌套 dependencies 与同包多版本都取到');
  } else {
    r.fail(("" + "package-lock v1 解析错误：" + (JSON.stringify(npm1Vers))));
  }

  // ③ bun.lock 是 JSONC（尾逗号 + 行注释），严格 JSON.parse 会直接抛
  //    再加：嵌套多版本用 "父包/包名" 作键，包名与版本只能认 val[0]
  const bunDir = path.join(root, 'lock-bun');
  write(
    path.join(bunDir, 'bun.lock'),
    [
      '{',
      '  "lockfileVersion": 2,',
      '  // bun 允许注释',
      '  "packages": {',
      '    "lodash": ["lodash@4.17.21", "", {}, ],',
      '    "axios": ["axios@0.21.1", "", {}],',
      '    "ms": ["ms@2.0.0", "", {}],',
      '    "send/ms": ["ms@2.1.3", "", {}],',
      '    "react-dom": ["react-dom@19.0.0(react@19.0.0)", "", {}],',
      '  },',
      '}',
    ].join('\n'),
  );
  const bunPkgs = lib.readLockPackages(bunDir, 'bun') || [];
  const bunVers = bunPkgs.map((x) => ("" + (x.name) + "@" + (x.version))).sort();
  if (
    bunVers.join(',') === 'axios@0.21.1,lodash@4.17.21,ms@2.0.0,ms@2.1.3,react-dom@19.0.0'
  ) {
    r.ok('bun.lock(JSONC) 解析：尾逗号/注释不影响，嵌套多版本与 peer 后缀都取对');
  } else {
    r.fail(("" + "bun.lock 解析错误：" + (JSON.stringify(bunVers))));
  }

  // ④ 二进制 bun.lockb 不硬解：宁可报未验证，也不能给猜出来的结论
  const lockbDir = path.join(root, 'lock-bunb');
  write(path.join(lockbDir, 'bun.lockb'), 'binary-placeholder');
  if (lib.readLockPackages(lockbDir, 'bun') === null) {
    r.ok('bun.lockb（二进制）返回 null，不猜结论');
  } else {
    r.fail('bun.lockb 被当成可解析了');
  }

  // ⑤ 端点缺失与网络故障必须分开：前者换源可救，后者重试只会白等两倍超时
  const endpointMsg =
    "ERR_PNPM_AUDIT_ENDPOINT_NOT_EXISTS: The audit endpoint (at https://registry.npmmirror.com/-/npm/v1/security/advisories/bulk) doesn't exist.";
  const netMsgs = ['getaddrinfo ENOTFOUND registry.npmjs.org', 'ETIMEDOUT', 'socket hang up', 'EAI_AGAIN'];
  const endpointOk = lib.isAuditEndpointMissing(endpointMsg) === true;
  const netOk = netMsgs.every((m) => lib.isAuditEndpointMissing(m) === false);
  if (endpointOk && netOk) {
    r.ok('审计端点缺失可识别，且不会把网络故障误判成端点缺失');
  } else {
    r.fail(("" + "端点判别错误：endpoint=" + (endpointOk) + " network=" + (netOk)));
  }

  // ⑥ 审计缓存：同锁文件命中，锁文件一变立即失效
  // （缓存最大的风险不是没命中，而是该失效时没失效，拿旧结论掩盖新装的包）
  const projDir = path.join(root, 'cache-proj');
  write(path.join(projDir, 'package-lock.json'), '{"lockfileVersion":3,"packages":{"a":{"version":"1.0.0"}}}');
  const key1 = lib.auditCacheKey(projDir, 'npm');
  lib.writeAuditCache(key1, { ok: true, counts: { critical: 0, high: 1, moderate: 0, low: 0, total: 1 } });
  const hit = lib.readAuditCache(key1);
  write(path.join(projDir, 'package-lock.json'), '{"lockfileVersion":3,"packages":{"a":{"version":"1.0.1"}}}');
  const key2 = lib.auditCacheKey(projDir, 'npm');
  const stale = lib.readAuditCache(key2);
  if (hit && hit.result.counts.high === 1 && key1 !== key2 && !stale) {
    r.ok('审计缓存：同锁文件命中，锁文件一变即失效');
  } else {
    r.fail(("" + "审计缓存语义错误：hit=" + (Boolean(hit)) + " keyChanged=" + (key1 !== key2) + " staleHit=" + (Boolean(stale))));
  }
}

/* registry 是「脚本身份」的单一事实源，与磁盘必须双向一致：
 * 新增脚本忘了登记 → doctor 分组漏项、list 看不到；
 * 登记了但文件已删 → list 报错、doctor 找不到脚本。
 * 这条断言在加 registry 的当天就抓到 env-doctor.mjs 漏登记。 */
{
  const { SCRIPTS } = await import('./_registry.mjs');
  const registryFiles = SCRIPTS.map((s) => s.file).sort();
  const diskFiles = fs.readdirSync(scriptDir).filter((n) => n.endsWith('.mjs')).sort();
  const notRegistered = diskFiles.filter((f) => !registryFiles.includes(f));
  const notOnDisk = registryFiles.filter((f) => !diskFiles.includes(f));
  if (notRegistered.length === 0 && notOnDisk.length === 0) {
    r.ok(("" + "registry 与磁盘一致：" + (diskFiles.length) + " 个脚本全部登记"));
  } else {
    if (notRegistered.length > 0) r.fail(("" + "registry 漏登记：" + (notRegistered.join(', '))));
    if (notOnDisk.length > 0) r.fail(("" + "registry 登记了不存在的脚本：" + (notOnDisk.join(', '))));
  }
  // 同一个脚本登记两次：磁盘对账看不出来（文件确实存在），但 list 会把它列两遍，
  // 而且会分别落进两个分组。第九轮自查时 error-triage.mjs 就是这样被列了两遍。
  const dupRegistered = registryFiles.filter((f, i) => registryFiles.indexOf(f) !== i);
  r.assert(dupRegistered.length === 0 && registryFiles.length === diskFiles.length,
    'registry 里没有脚本被重复登记',
    ("" + "registry 重复登记：" + ([...new Set(dupRegistered)].join(', '))) +
      ("" + "（登记 " + (registryFiles.length) + " 条，磁盘 " + (diskFiles.length) + " 个文件）"));
}

/* list.mjs 是给人/模型选脚本用的入口，分组不能有空组，总数不能为 0 */
{
  const res = spawnSync(process.execPath, [path.join(scriptDir, 'list.mjs'), '--json'], {
    encoding: 'utf8',
    timeout: 20_000,
  });
  let parsed = null;
  try {
    parsed = JSON.parse(res.stdout);
  } catch {
    /* 解析失败下面统一报 */
  }
  const groups = parsed && Array.isArray(parsed.groups) ? parsed.groups : [];
  const total = groups.reduce((sum, g) => sum + (Array.isArray(g.scripts) ? g.scripts.length : 0), 0);
  const emptyGroup = groups.filter((g) => !Array.isArray(g.scripts) || g.scripts.length === 0);
  if (res.status === 0 && parsed && total > 0 && emptyGroup.length === 0) {
    r.ok(("" + "list --json：" + (groups.length) + " 组 " + (total) + " 项，无空分组"));
  } else {
    r.fail(("" + "list --json 异常（exit " + (res.status) + "，解析" + (parsed ? '成功' : '失败') + "，空分组 " + (emptyGroup.length) + "）"));
  }
}

/* 介绍里的脚本数必须等于注册表里的可用脚本数。
 * 中英文两份介绍各写了一遍数字，加脚本时只改了一份：英文版停在旧数字上对外展示了整整一轮。
 * 这里两份都核对，另核对脚本索引的标题行。 */
{
  const { publicScripts } = await import('./_registry.mjs');
  const real = publicScripts().length;
  const docRoot = path.dirname(scriptDir);
  const skill = fs.readFileSync(path.join(docRoot, 'SKILL.md'), 'utf8');
  const zh = skill.match(/(\d+) 个零依赖[^，。]*脚本/);
  const en = skill.match(/(\d+) zero-dependency[^,.]*scripts/);
  const index = fs.readFileSync(path.join(docRoot, 'references', 'scripts-index.md'), 'utf8')
    .match(/脚本索引（(\d+) 个可用/);
  const zhOk = Boolean(zh) && Number(zh[1]) === real;
  const enOk = Boolean(en) && Number(en[1]) === real;
  const indexOk = Boolean(index) && Number(index[1]) === real;
  r.assert(zhOk, '介绍里的脚本数：中文 = 注册表',
    ("" + "SKILL.md 中文介绍写 " + (zh ? zh[1] : '未找到') + " 个脚本，注册表是 " + (real) + " 个"));
  r.assert(enOk, '介绍里的脚本数：英文 = 注册表',
    ("" + "SKILL.md 英文介绍写 " + (en ? en[1] : '未找到') + " 个脚本，注册表是 " + (real) + " 个"));
  r.assert(indexOk, '脚本索引标题里的脚本数 = 注册表',
    ("" + "scripts-index.md 标题写 " + (index ? index[1] : '未找到') + " 个，注册表是 " + (real) + " 个"));
}

/* ------------------------------------------------------------------ *
 * 编码与文风闸门（lint-check / style-check 的自证）
 * 关键点：断言要看"能不能抓到"，而不是"跑完没崩"。
 * 每个用例独立目录，避免前一个用例的残留文件影响下一个。
 * ------------------------------------------------------------------ */
r.section('编码与文风闸门');

const gateRoot = path.join(root, 'gate');
let caseSeq = 0;
const caseDir = (name) => {
  caseSeq += 1;
  const dir = path.join(gateRoot, ("" + (String(caseSeq).padStart(2, '0')) + "-" + (name)));
  fs.mkdirSync(dir, { recursive: true });
  return dir;
};
const readUtf8 = (file) => fs.readFileSync(file, 'utf8');

// 依赖体检在非 Node 项目里应报「不适用」：它的文案自己就写着「请跳过此检查」，
// 判决却给红，用户在自己项目里第一次跑就会被吓一跳，doctor 也会记成「未验证」。
{
  const dir = caseDir('dep-non-node');
  fs.writeFileSync(path.join(dir, 'a.py'), 'print(1)\n', 'utf8');
  const res = runScript('dep-doctor.mjs', dir);
  const jsonRes = runScript('dep-doctor.mjs', dir, ['--json']);
  let data = null;
  try {
    data = JSON.parse(jsonRes.output.trim());
  } catch {
    /* 解析失败下面按 null 报 */
  }
  r.assert(res.status === 2 && /不适用/.test(res.output) && Boolean(data) && data.exitCode === 2,
    'dep-doctor：非 Node 项目报不适用（exit 2），不判失败',
    ("" + "dep-doctor 在非 Node 项目里处理不符预期（exit " + (res.status) + "，JSON " + (data ? data.exitCode : '无') + "）"));
}

// 干净样本必须放行：闸门自己误报比漏报更糟，会让人直接绕过它
{
  const dir = caseDir('clean');
  fs.writeFileSync(path.join(dir, 'clean.mjs'), 'export const ok = 1;\n', 'utf8');
  const res = runScript('lint-check.mjs', dir);
  r.assert(res.status === 0, 'lint-check：干净文件放行（exit 0）',
    ("" + "lint-check 误报干净文件（exit " + (res.status) + "）"));
}

// CRLF 是 AI 生成与编辑器改写最常见的痕迹，必须拦住
{
  const dir = caseDir('crlf');
  fs.writeFileSync(path.join(dir, 'a.mjs'), 'export const a = 1;\r\nexport const b = 2;\r\n', 'utf8');
  const res = runScript('lint-check.mjs', dir);
  r.assert(res.status === 1 && /CRLF/.test(res.output),
    'lint-check：CRLF 判失败（exit 1，文案点名 CRLF）',
    ("" + "lint-check 漏报 CRLF（exit " + (res.status) + "）"));
}

// BOM 会让首字符变成不可见字符，shell 与 git hook 到处出问题
{
  const dir = caseDir('bom');
  fs.writeFileSync(path.join(dir, 'a.mjs'), '\uFEFFexport const a = 1;\n', 'utf8');
  const res = runScript('lint-check.mjs', dir);
  r.assert(res.status === 1 && /BOM/.test(res.output),
    'lint-check：UTF-8 BOM 判失败',
    ("" + "lint-check 漏报 BOM（exit " + (res.status) + "）"));
}

// --fix 必须真的改字节，不能只是把报告换个说法
{
  const dir = caseDir('fix');
  const file = path.join(dir, 'a.mjs');
  fs.writeFileSync(file, 'export const a = 1;  \r\n\r\n\r\n', 'utf8');
  const res = runScript('lint-check.mjs', dir, ['--fix']);
  const after = readUtf8(file);
  const exact = after === 'export const a = 1;\n';
  r.assert(res.status === 0 && exact,
    'lint-check --fix：CRLF/尾随空白/多余空行修正，字节级复核一致',
    ("" + "lint-check --fix 未真正修正（exit " + (res.status) + "，内容 " + (JSON.stringify(after)) + "）"));

  const mdDir = caseDir('fix-md');
  const mdFile = path.join(mdDir, 'doc.md');
  fs.writeFileSync(mdFile, 'line one  \nline two\n', 'utf8');
  const mdRes = runScript('lint-check.mjs', mdDir, ['--fix']);
  const mdAfter = readUtf8(mdFile);
  r.assert(mdRes.status === 0 && mdAfter === 'line one  \nline two\n',
    'lint-check --fix：保留 Markdown 行尾双空格硬换行',
    ("" + "lint-check --fix 改掉了 Markdown 硬换行（exit " + (mdRes.status) + "，内容 " + (JSON.stringify(mdAfter)) + "）"));
}

// 行长两档：超 160 阻塞，120–160 只建议
{
  const hardDir = caseDir('width-hard');
  fs.writeFileSync(path.join(hardDir, 'a.mjs'), ("" + "const s = '" + ('ab '.repeat(120)) + "';" + "\n"), 'utf8');
  const hard = runScript('lint-check.mjs', hardDir);
  r.assert(hard.status === 1, 'lint-check：超 160 显示宽度的行判失败',
    ("" + "lint-check 未拦住超宽行（exit " + (hard.status) + "）"));

  const softDir = caseDir('width-soft');
  fs.writeFileSync(path.join(softDir, 'a.mjs'), ("" + "const s = '" + ('ab '.repeat(38)) + "';" + "\n"), 'utf8');
  const soft = runScript('lint-check.mjs', softDir);
  r.assert(soft.status === 0, 'lint-check：120–160 宽的行只建议、不阻塞',
    ("" + "lint-check 把中等长度行判成阻塞（exit " + (soft.status) + "）"));
}

// 字符串与正则里的 == 不是比较运算，报了就是误报
{
  const dir = caseDir('eq-literal');
  fs.writeFileSync(
    path.join(dir, 'a.mjs'),
    ['const re = /[^=]==(?!=)/;', "const msg = 'a == b';", 'export { re, msg };', ''].join('\n'),
    'utf8',
  );
  const res = runScript('lint-check.mjs', dir);
  r.assert(res.status === 0 && /松散相等 == \/ != 0 个文件/.test(res.output),
    'lint-check：字符串/正则里的 == 不误报',
    ("" + "lint-check 把字面量里的 == 当成松散相等（exit " + (res.status) + "）"));
}

// 真正的松散相等属于建议项：不阻塞交付，但要出现在输出里
{
  const dir = caseDir('eq-real');
  fs.writeFileSync(path.join(dir, 'a.mjs'), 'export const f = (a) => a == 1;\n', 'utf8');
  const res = runScript('lint-check.mjs', dir);
  r.assert(res.status === 0 && /松散相等 == \/ != 1 个文件/.test(res.output),
    'lint-check：松散相等报建议、不阻塞',
    ("" + "lint-check 对松散相等处理异常（exit " + (res.status) + "）"));
}

// Windows 检出下工作区是 CRLF，仓库内仍是 LF：这不是代码问题。
// express 实测 162 个文件全中——判红等于给每个 Windows 用户报假错。
{
  const dir = caseDir('git-autocrlf');
  spawnSync('git', ['init', '-q'], { cwd: dir });
  spawnSync('git', ['config', 'core.autocrlf', 'true'], { cwd: dir });
  fs.writeFileSync(path.join(dir, 'a.mjs'), 'export const a = 1;\r\nexport const b = 2;\r\n', 'utf8');
  const res = runScript('lint-check.mjs', dir);
  r.assert(res.status === 0 && /git 行尾转换/.test(res.output),
    'lint-check：git autocrlf 下的工作区 CRLF 不判错',
    ("" + "lint-check 把 git 转换出的 CRLF 判成问题（exit " + (res.status) + "）"));
}

// 但仓库明确声明 eol=lf 时，工作区还出现 CRLF 就是配置没生效，要报
{
  const dir = caseDir('git-eol-lf');
  spawnSync('git', ['init', '-q'], { cwd: dir });
  fs.writeFileSync(path.join(dir, '.gitattributes'), '* text=auto eol=lf\n', 'utf8');
  fs.writeFileSync(path.join(dir, 'a.mjs'), 'export const a = 1;\r\n', 'utf8');
  const res = runScript('lint-check.mjs', dir);
  r.assert(res.status === 1 && /CRLF/.test(res.output),
    'lint-check：.gitattributes 声明 eol=lf 后 CRLF 仍判失败',
    ("" + "lint-check 漏报 eol=lf 仓库里的 CRLF（exit " + (res.status) + "）"));
}

// 文风：干净文档放行
{
  const dir = caseDir('style-clean');
  fs.writeFileSync(path.join(dir, 'doc.md'), '# 部署说明\n\n构建用 npm run build，产物在 dist。\n', 'utf8');
  const res = runScript('style-check.mjs', dir);
  r.assert(res.status === 0, 'style-check：干净文档放行（exit 0）',
    ("" + "style-check 误报干净文档（exit " + (res.status) + "）"));
}

// 营销腔是阻塞项：它替换的是具体事实
{
  const dir = caseDir('style-slogan');
  fs.writeFileSync(path.join(dir, 'doc.md'), '# 平台介绍\n\n本平台一站式赋能开发者。\n', 'utf8');
  const res = runScript('style-check.mjs', dir);
  r.assert(res.status === 1 && /一站式|赋能/.test(res.output),
    'style-check：营销腔（一站式/赋能）判失败',
    ("" + "style-check 漏报营销腔（exit " + (res.status) + "）"));
}

// 模板收尾与未替换占位符同样是阻塞项
{
  const dir = caseDir('style-closing');
  fs.writeFileSync(path.join(dir, 'doc.md'), '# 说明\n\n流程如上。综上所述，按此执行。\n', 'utf8');
  const res = runScript('style-check.mjs', dir);
  r.assert(res.status === 1 && /综上所述/.test(res.output),
    'style-check：模板化收尾判失败',
    ("" + "style-check 漏报模板化收尾（exit " + (res.status) + "）"));

  const phDir = caseDir('style-placeholder');
  fs.writeFileSync(path.join(phDir, 'doc.md'), '# 说明\n\n配置项：待补充\n', 'utf8');
  const ph = runScript('style-check.mjs', phDir);
  r.assert(ph.status === 1 && /待补充/.test(ph.output),
    'style-check：未替换占位符判失败',
    ("" + "style-check 漏报占位符（exit " + (ph.status) + "）"));
}

// 代码块里的 TODO 是合法示例，不能算占位符残留
{
  const dir = caseDir('style-codeblock');
  const body = ['# 说明', '', '\x60\x60\x60js', '// TODO: 示例里可以有', '\x60\x60\x60', ''].join('\n');
  fs.writeFileSync(path.join(dir, 'doc.md'), body, 'utf8');
  const res = runScript('style-check.mjs', dir);
  r.assert(res.status === 0, 'style-check：代码块里的 TODO 不算占位符',
    ("" + "style-check 把代码块里的 TODO 判成占位符（exit " + (res.status) + "）"));
}

// 临时目录不参与扫描：否则 mutation 跑完就会污染自己的结论
{
  const dir = caseDir('skip-tmp');
  fs.mkdirSync(path.join(dir, '.mutation-tmp'), { recursive: true });
  fs.writeFileSync(path.join(dir, '.mutation-tmp', 'x.md'), '# x\n\n本平台一站式赋能。\n', 'utf8');
  fs.writeFileSync(path.join(dir, 'doc.md'), '# 说明\n\n直接执行 npm run build。\n', 'utf8');
  const res = runScript('style-check.mjs', dir);
  r.assert(res.status === 0, 'style-check：.mutation-tmp 目录被排除',
    ("" + "style-check 扫进了 .mutation-tmp（exit " + (res.status) + "）"));
}

/* ------------------------------------------------------------------
 * 测试质量与产物泄漏（test-quality-check / bundle-leak-check 的自证）
 * 这两项的共同点是：跑测试、看源码都发现不了。所以断言必须证明
 * 「静态扫描能抓到」，以及「自研断言不会被冤枉」。
 * ------------------------------------------------------------------ */
r.section('测试质量与产物泄漏');

// .only 是最贵的静默失败：CI 全绿，实际只跑了一个用例
{
  const dir = caseDir('tq-only');
  fs.mkdirSync(path.join(dir, 'tests'), { recursive: true });
  fs.writeFileSync(
    path.join(dir, 'tests', 'a.test.ts'),
    "import { it, expect } from 'vitest';\nit.only('只跑我', () => { expect(1).toBe(1); });\n",
    'utf8',
  );
  const res = runScript('test-quality-check.mjs', dir);
  r.assert(res.status === 1 && /\.only/.test(res.output),
    'test-quality：.only 残留判失败（exit 1）',
    ("" + "test-quality 漏报 .only（exit " + (res.status) + "）"));
}

// 有声明、零断言：框架认为通过，实际什么都没验证
{
  const dir = caseDir('tq-noassert');
  fs.mkdirSync(path.join(dir, 'tests'), { recursive: true });
  fs.writeFileSync(
    path.join(dir, 'tests', 'b.test.ts'),
    "import { test } from 'vitest';\ntest('空跑', async () => { await Promise.resolve(); });\n",
    'utf8',
  );
  const res = runScript('test-quality-check.mjs', dir);
  r.assert(res.status === 1 && /零断言/.test(res.output),
    'test-quality：零断言判失败',
    ("" + "test-quality 漏报零断言（exit " + (res.status) + "）"));
}

// 自研 runner 必须放行：它的断言是 judge()，不是 expect()。
// 这一条防的是「一律按内置断言判」，那会把这个仓库自己的 mutation_test 判成 142 次假红。
{
  const dir = caseDir('tq-custom');
  fs.mkdirSync(path.join(dir, 'tests'), { recursive: true });
  fs.writeFileSync(
    path.join(dir, 'tests', 'c.test.ts'),
    "import fs from 'node:fs';\nconst judge = (ok: boolean, m: string) => { if (!ok) throw new Error(m); };\n" +
      "test('自定义', () => { judge(fs.existsSync('.'), '目录存在'); });\n",
    'utf8',
  );
  const res = runScript('test-quality-check.mjs', dir);
  r.assert(res.status === 0 && /跳过零断言判定/.test(res.output),
    'test-quality：自研断言不被判零断言（exit 0）',
    ("" + "test-quality 误报自研 runner（exit " + (res.status) + "）"));
}

// skip 与固定 sleep 属于建议项：不该阻塞，但必须报出来
{
  const dir = caseDir('tq-skip-sleep');
  fs.mkdirSync(path.join(dir, 'tests'), { recursive: true });
  fs.writeFileSync(
    path.join(dir, 'tests', 'd.test.ts'),
    "import { it, expect } from 'vitest';\nit.skip('跳过', () => { expect(1).toBe(1); });\n" +
      "it('慢', async () => { await new Promise((r) => setTimeout(r, 3000)); expect(1).toBe(1); });\n",
    'utf8',
  );
  const res = runScript('test-quality-check.mjs', dir);
  r.assert(res.status === 0 && /3000ms/.test(res.output),
    'test-quality：skip 与固定 sleep 只给建议（exit 0，点名 3000ms）',
    ("" + "test-quality 对建议项处理不符预期（exit " + (res.status) + "）"));
}

// 没有产物时必须退 2：把「没检查」报成「通过」是最容易埋雷的写法
{
  const dir = caseDir('bl-empty');
  fs.mkdirSync(path.join(dir, 'src'), { recursive: true });
  const res = runScript('bundle-leak-check.mjs', dir);
  r.assert(res.status === 2 && /未验证/.test(res.output),
    'bundle-leak：无产物退 2（未验证，不是通过）',
    ("" + "bundle-leak 无产物时退出码为 " + (res.status) + "，未按未验证处理"));
}

// 产物里的密钥必须报，且报告里不能出现完整密钥（日志会被贴到工单和聊天里）
{
  const dir = caseDir('bl-secret');
  fs.mkdirSync(path.join(dir, 'dist'), { recursive: true });
  // 拼接构造：本文件自身会被发布门禁的凭据扫描扫到，写成字面量会被判 BLOCK
  // （扫描器给出的修法就是拼接），值本身不变，测试语义不变
  const key = ['sk', 'proj', 'abcdefghijklmnopqrstuvwxyz0123456789ABCDEFG'].join('-');
  fs.writeFileSync(path.join(dir, 'dist', 'app.js'), ("" + "const k=\"" + (key) + "\";" + "\n"), 'utf8');
  const res = runScript('bundle-leak-check.mjs', dir);
  r.assert(res.status === 1 && /OpenAI/.test(res.output) && !res.output.includes(key),
    'bundle-leak：产物密钥判失败且脱敏（输出不含完整密钥）',
    ("" + "bundle-leak 泄漏判定或脱敏不符预期（exit " + (res.status) + "）"));
}

// source map 带 sourcesContent 才叫源码泄漏；明确要公开时可以用开关放过
{
  const dir = caseDir('bl-sourcemap');
  fs.mkdirSync(path.join(dir, 'dist'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'dist', 'app.js'), 'console.log(1);\n', 'utf8');
  fs.writeFileSync(
    path.join(dir, 'dist', 'app.js.map'),
    '{"version":3,"sources":["../src/app.ts"],"sourcesContent":["const a=1;"]}',
    'utf8',
  );
  const res = runScript('bundle-leak-check.mjs', dir);
  const allowed = runScript('bundle-leak-check.mjs', dir, ['--allow-sourcemap']);
  r.assert(res.status === 1 && /sourcesContent/.test(res.output),
    'bundle-leak：带 sourcesContent 的 source map 判失败',
    ("" + "bundle-leak 漏报 source map（exit " + (res.status) + "）"));
  r.assert(allowed.status === 0,
    'bundle-leak：--allow-sourcemap 放过（exit 0）',
    ("" + "bundle-leak 的 --allow-sourcemap 未生效（exit " + (allowed.status) + "）"));
}

// 公开前缀 + 敏感名 = 一定进前端包；无前缀的 DB_PASSWORD 是服务端变量，不能报
{
  const dir = caseDir('bl-envprefix');
  fs.mkdirSync(path.join(dir, 'dist'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'dist', 'app.js'), 'console.log(1);\n', 'utf8');
  fs.writeFileSync(
    path.join(dir, '.env.production'),
    'VITE_API_SECRET=leak\nDB_PASSWORD=server-only\n',
    'utf8',
  );
  const res = runScript('bundle-leak-check.mjs', dir);
  r.assert(res.status === 1 && /VITE_API_SECRET/.test(res.output) && !/DB_PASSWORD/.test(res.output),
    'bundle-leak：公开前缀 + 敏感名判失败，服务端变量不误报',
    ("" + "bundle-leak 的前缀判定不符预期（exit " + (res.status) + "）"));
}

/* ------------------------------------------------------------------
 * 报错定位与覆盖缺口（error-triage.mjs / test-quality-check 覆盖缺口的自证）
 * 规则表有 100 多条，逐条手写断言既写不过来也靠不住。这里让脚本自己交出规则表，
 * 再用每条规则自带的样例反过来验证它——漏一条、被排在前面的规则抢走、样例写错，都会暴露。
 * ------------------------------------------------------------------ */
r.section('报错定位与覆盖缺口');

const parseJson = (res) => {
  try {
    return JSON.parse(String(res.output || '').trim());
  } catch {
    return null;
  }
};

// ① 规则表自洽：标识唯一、每条都带样例、引用的脚本真实存在
let ruleIds = [];
{
  const listed = runScript('error-triage.mjs', root, ['--list-rules']);
  const rules = Array.isArray(parseJson(listed)) ? parseJson(listed) : null;
  if (!rules || rules.length === 0) {
    r.fail(("" + "error-triage --list-rules 没有给出规则表（exit " + (listed.status) + "）"));
  } else {
    ruleIds = rules.map((x) => x.id);
    const dupIds = ruleIds.filter((id, index) => ruleIds.indexOf(id) !== index);
    const noSample = rules.filter((x) => !x.sample).map((x) => x.id);
    const ghostScripts = rules
      .filter((x) => x.script && !fs.existsSync(path.join(scriptDir, x.script)))
      .map((x) => ("" + (x.id) + "→" + (x.script)));
    r.assert(dupIds.length === 0, ("" + "error-triage：" + (rules.length) + " 条规则的标识互不重复"),
      ("" + "error-triage 规则标识重复：" + (dupIds.join('，'))));
    r.assert(noSample.length === 0, 'error-triage：每条规则都带验证样例',
      ("" + "error-triage 规则缺样例：" + (noSample.join('，'))));
    r.assert(ghostScripts.length === 0, 'error-triage：规则引用的脚本都存在',
      ("" + "error-triage 规则引用了不存在的脚本：" + (ghostScripts.join('，'))));
  }
}

// ② 每条规则的样例必须归到它自己名下：样例全部写进一份日志，归类结果要覆盖全部标识
{
  const dir = caseDir('et-samples');
  const samples = ruleIds.length > 0
    ? parseJson(runScript('error-triage.mjs', root, ['--list-rules'])).map((x) => x.sample)
    : [];
  const log = path.join(dir, 'samples.log');
  fs.writeFileSync(log, ("" + (samples.join('\n')) + "\n"), 'utf8');
  const res = runScript('error-triage.mjs', dir, ['--log', log, '--json']);
  const data = parseJson(res);
  const found = data ? [...data.issues, ...data.results, ...data.warnings].map((x) => x.id) : [];
  const missing = ruleIds.filter((id) => !found.includes(id));
  // 没有任何一条样例落进「未收录」，说明规则表没有形同虚设的条目
  const leaked = data ? data.unmatched.length : -1;
  r.assert(missing.length === 0 && leaked === 0,
    ("" + "error-triage：" + (ruleIds.length) + " 条规则的样例全部归到各自名下，无一落到未收录"),
    ("" + "error-triage 漏报：" + (missing.length) + " 条规则的样例没归到自己名下（" + (missing.slice(0, 5).join('，')) + "），未收录 " + (leaked) + " 条"));
}

// ③ 一段贴近真实的构建日志：去重、按首次出现排序、结果行与原因行分开、未收录兜底、密钥打码
{
  const dir = caseDir('et-log');
  // 拼接构造：写成字面量会被 security-check 与发布门禁的凭据扫描判成硬编码令牌
  const token = ['abcdefghijklmnopqrstuvwxyz', '012345'].join('');
  const log = path.join(dir, 'build.log');
  fs.writeFileSync(
    log,
    [
      '> app@1.0.0 build',
      '> tsc -b',
      '',
      "src/a.ts(3,1): error TS2307: Cannot find module './x' or its corresponding type declarations.",
      "src/b.ts(3,1): error TS2307: Cannot find module './y' or its corresponding type declarations.",
      'Found 2 errors in 2 files.',
      '',
      'Error: listen EADDRINUSE: address already in use :::3000',
      '    at Server.setupListenListen [as _listen2] (node:net:1817:16)',
      'Error: listen EADDRINUSE: address already in use :::3000',
      // 令牌必须出现在会被输出的错误行里：普通日志行不进报告，放在那里测不出脱敏是否生效
      ("" + "Error: upstream rejected the request: Authorization: Bearer " + (token)),
      'npm ERR! Lifecycle script \x60build\x60 failed with error:',
      'npm ERR! code ELIFECYCLE',
      'npm ERR! errno 1',
      'npm ERR! This is probably not a problem with npm. There is likely additional logging output above.',
      'TypeError: Request interrupted by something unusual',
      'npm warn deprecated left-pad@1.3.0',
    ].join('\n'),
    'utf8',
  );
  const res = runScript('error-triage.mjs', dir, ['--log', log, '--json']);
  const data = parseJson(res);
  const issue = (id) => (data ? data.issues.find((x) => x.id === id) : null);
  const resultIds = data ? data.results.map((x) => x.id) : [];
  r.assert(
    res.status === 1 && data && data.exitCode === 1 && data.issues.length === 2,
    'error-triage：有错误的日志退 1，重复出现的错误归并成 2 种',
    ("" + "error-triage 归类或退出码不符预期（exit " + (res.status) + "，" + (data ? data.issues.length : '?') + " 种问题）"),
  );
  r.assert(
    Boolean(issue('ts-error')) && issue('ts-error').key === 'TS2307' && issue('ts-error').count === 2 && issue('ts-error').firstLine === 4,
    'error-triage：同类错误按错误码归并，并记下首次出现的行号',
    ("" + "error-triage 归并结果不符预期（" + (JSON.stringify(issue('ts-error'))) + "）"),
  );
  r.assert(
    data && data.issues[0].id === 'ts-error' && issue('eaddrinuse').count === 2,
    'error-triage：问题按首次出现排序，最早的一条排第一',
    'error-triage 没有按首次出现排序或端口占用未归并',
  );
  r.assert(
    resultIds.includes('exit-code') && resultIds.includes('found-errors') && data.issues.every((x) => x.kind === 'cause'),
    'error-triage：失败结果行与原因行分开放，不把结果当原因',
    ("" + "error-triage 把结果行混进了问题清单（" + (JSON.stringify(resultIds)) + "）"),
  );
  r.assert(
    data && data.unmatched.some((x) => x.sample.includes('Request interrupted')),
    'error-triage：规则表没收录的错误照样列出',
    'error-triage 把未收录的错误吞掉了',
  );
  r.assert(
    data && !res.output.includes(token) &&
      data.unmatched.some((x) => x.sample.includes('Bearer ***')) &&
      data.unmatched.every((x) => !x.sample.includes(token)),
    'error-triage：输出里的令牌被打了码',
    'error-triage 把日志里的令牌原样输出了',
  );
  r.assert(
    data && data.warnings.length === 0 && data.unmatched.length === 2,
    'error-triage：调用栈、npm 客套话、弃用警告不算错误',
    ("" + "error-triage 把噪声当成了错误（警告 " + (data ? data.warnings.length : '?') + " 条，未收录 " + (data ? data.unmatched.length : '?') + " 条）"),
  );
}

// ④ 没有错误就不是「通过」：退出码 2；拿不到输入同样是 2
{
  const dir = caseDir('et-clean');
  const clean = path.join(dir, 'clean.log');
  fs.writeFileSync(clean, '> app@1.0.0 build\n> tsc -b\nBuild completed in 3.2s\n', 'utf8');
  const ok = runScript('error-triage.mjs', dir, ['--log', clean, '--json']);
  const okData = parseJson(ok);
  const okText = runScript('error-triage.mjs', dir, ['--log', clean]);
  r.assert(
    ok.status === 2 && Boolean(okData) && okData.exitCode === 2 && okText.status === 2 && /不适用/.test(okText.output),
    'error-triage：没有错误特征的日志退 2（不适用），不报通过',
    ("" + "error-triage 对无错误日志的退出码为 " + (ok.status) + "，未按不适用处理"),
  );
  // 出错说明走 stderr，stdout 仍然只有一个 JSON 对象（CI 只读 stdout）
  const none = spawnSync(process.execPath, [path.join(scriptDir, 'error-triage.mjs'), '--json'], {
    cwd: dir,
    encoding: 'utf8',
    timeout: 20_000,
    windowsHide: true,
    env: { ...process.env, NO_COLOR: '1', FDA_NO_EMOJI: '1' },
  });
  const noneJson = (() => {
    try {
      return JSON.parse(String(none.stdout || '').trim());
    } catch {
      return null;
    }
  })();
  r.assert(none.status === 2 && Boolean(noneJson) && noneJson.exitCode === 2,
    'error-triage：没有输入时退 2，stdout 仍是一个带 exitCode 的 JSON',
    ("" + "error-triage 无输入时退出码为 " + (none.status) + "（stdout " + (noneJson ? '是' : '不是') + " JSON）"));
  const ghost = runScript('error-triage.mjs', dir, ['--log', 'nope.log', '--json']);
  r.assert(ghost.status === 2 && /不存在/.test(ghost.output),
    'error-triage：--log 指向不存在的文件退 2 并说明原因',
    ("" + "error-triage 对不存在的日志文件退出码为 " + (ghost.status)));
}

// ⑤ 自动发现：根目录有 yarn-error.log 时不加参数也能诊断
{
  const dir = caseDir('et-auto');
  fs.writeFileSync(
    path.join(dir, 'yarn-error.log'),
    'Arguments:\n  /usr/local/bin/yarn install\nTrace:\n  Error: EACCES: permission denied, mkdir \'/usr/local/lib/node_modules/.cache\'\n',
    'utf8',
  );
  const res = runScript('error-triage.mjs', dir, []);
  r.assert(res.status === 1 && /权限不足/.test(res.output) && /yarn-error\.log/.test(res.output),
    'error-triage：自动找到根目录的 yarn-error.log 并给出根因',
    ("" + "error-triage 没有自动发现 yarn-error.log 或未识别其中的错误（exit " + (res.status) + "）"));
}

// ⑥ 管道输入：必须显式 --stdin 才读；不带开关时不能卡在等待输入上（上面的调用都已证明）
{
  const piped = spawnSync(process.execPath, [path.join(scriptDir, 'error-triage.mjs'), '--stdin'], {
    input: 'Error: connect ECONNREFUSED 127.0.0.1:6379\n',
    encoding: 'utf8',
    timeout: 20_000,
    windowsHide: true,
    env: { ...process.env, NO_COLOR: '1', FDA_NO_EMOJI: '1' },
  });
  const out = ("" + (piped.stdout || '') + (piped.stderr || ''));
  r.assert(piped.status === 1 && /依赖服务没有响应/.test(out),
    'error-triage：--stdin 从管道读取并归类',
    ("" + "error-triage 管道输入处理不符预期（exit " + (piped.status) + "）"));
}

// ⑦ 接进 doctor：根目录留着安装失败日志时，体检要能看见，且只算建议项
{
  const before = (() => {
    try {
      return JSON.parse(fs.readFileSync(reportFile, 'utf8')).summary.requiredFailed;
    } catch {
      return null;
    }
  })();
  const logFile = path.join(nodeFixture, 'yarn-error.log');
  fs.writeFileSync(logFile, 'Trace:\n  Error: EACCES: permission denied, mkdir \'/usr/lib\'\n', 'utf8');
  let res = null;
  try {
    res = runScript('doctor.mjs', nodeFixture, ['--json-only']);
  } finally {
    fs.rmSync(logFile, { force: true });
  }
  const data = parseJson(res);
  const item = data && Array.isArray(data.results) ? data.results.find((x) => x.name === '报错日志') : null;
  r.assert(
    Boolean(item) && item.ok === false && item.required === false,
    'doctor：根目录有 yarn-error.log 时执行「报错日志」检查',
    ("" + "doctor 没有执行报错日志检查（" + (JSON.stringify(item)) + "）"),
  );
  r.assert(
    Boolean(data) && data.summary.requiredFailed === before,
    'doctor：报错日志只算建议项，不增加阻塞数',
    ("" + "doctor 把报错日志算成了阻塞项（必改失败 " + (before) + " → " + (data ? data.summary.requiredFailed : '?') + "）"),
  );
}

// ⑧ 覆盖缺口：没有被任何测试文件直接引用的源码模块要列出来，且只给建议
{
  const dir = caseDir('tq-gap');
  const put = (rel, body) => {
    const file = path.join(dir, rel);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, body, 'utf8');
  };
  put('src/used.js', 'export const used = 1;\n');
  put('src/util.js', 'export const a = 1;\n');
  put('src/index.js', 'export * from "./used";\n');
  put('src/env.d.ts', 'declare const x: number\n');
  put('app/svc/billing.py', 'def pay():\n    return 1\n');
  put('app/svc/orders.py', 'def orders():\n    return 2\n');
  put('app/svc/calc.go', 'package x\nfunc Ok() {}\n');
  put('app/svc/calc_test.go', 'package x\n');
  put('tests/test_orders.py', 'from app.svc import orders\n');
  put('tests/a.test.js', "import { used } from '../src/used'\nimport { it, expect } from 'vitest'\nit('x', () => { expect(used).toBe(1) })\n");
  const res = runScript('test-quality-check.mjs', dir, ['--json']);
  const data = parseJson(res);
  const untested = data && Array.isArray(data.untestedModules) ? data.untestedModules : null;
  r.assert(
    res.status === 0 && Boolean(untested) && untested.length === 2 &&
      untested.includes('src/util.js') && untested.includes('app/svc/billing.py'),
    'test-quality：覆盖缺口列出没有测试直接引用的模块（util.js、billing.py），入口与类型声明不计入',
    ("" + "test-quality 覆盖缺口统计不符预期（exit " + (res.status) + "，" + (JSON.stringify(untested)) + "）"),
  );
  r.assert(
    Boolean(untested) && !untested.some((x) => /used\.js|orders\.py|calc\.go|index\.js|env\.d\.ts/.test(x)),
    'test-quality：已被测试引用的模块、同目录 _test.go、from-import 的模块不算缺口',
    ("" + "test-quality 把已有测试引用的模块算成了缺口（" + (JSON.stringify(untested)) + "）"),
  );
  const textRes = runScript('test-quality-check.mjs', dir, []);
  r.assert(
    res.status === 0 && textRes.status === 0 && /没有任何测试文件直接引用/.test(textRes.output),
    'test-quality：覆盖缺口只给建议，不判失败',
    ("" + "test-quality 对覆盖缺口的处理不符预期（exit " + (textRes.status) + "）"),
  );
}

/* 2.0.40：registry 固定、非 Node OSV 清单解析、doctor 基线对比、--only 脚本名提示 */
{
  const parsePureJson = (text) => { try { return JSON.parse(String(text || "").trim()); } catch { return null; } };
  const lib = await import(pathToFileURL(path.join(scriptDir, '_lib.mjs')).href);
  const pyDir = path.join(root, 'py-pins');
  write(
    path.join(pyDir, 'requirements.txt'),
    '# 注释\nRequests[security]==2.19.1 ; python_version >= "3.8"\nFlask>=2.0\nnumpy==1.20.*\n-r other.txt\nDjango==3.2.0\n',
  );
  const pyPkgs = lib.readLockPackages(pyDir, 'pypi') || [];
  r.assert(
    pyPkgs.map((p) => ("" + (p.name) + "@" + (p.version))).join(',') === 'requests@2.19.1,django@3.2.0',
    'pypi 清单解析：只取 == 精确版本，剥离 extras/环境标记并归一化包名，忽略范围与通配符',
    ("" + "pypi 清单解析错误：" + (JSON.stringify(pyPkgs))),
  );

  const poetryDir = path.join(root, 'poetry-pins');
  write(
    path.join(poetryDir, 'poetry.lock'),
    '[[package]]\nname = "Django"\nversion = "3.2.0"\ndescription = "x"\n\n[[package]]\nname = "requests"\nversion = "2.31.0"\n',
  );
  const poetryPkgs = lib.readLockPackages(poetryDir, 'pypi') || [];
  r.assert(
    poetryPkgs.map((p) => ("" + (p.name) + "@" + (p.version))).sort().join(',') === 'django@3.2.0,requests@2.31.0',
    'pypi poetry.lock 解析：[[package]] 块提取包名与版本',
    ("" + "poetry.lock 解析错误：" + (JSON.stringify(poetryPkgs))),
  );

  const goDir = path.join(root, 'go-pins');
  write(
    path.join(goDir, 'go.mod'),
    'module example.com/demo\n\ngo 1.22\n\nrequire golang.org/x/text v0.3.6\nrequire (\n\tgithub.com/gin-gonic/gin v1.7.0 // indirect\n\tgithub.com/pkg/errors v0.9.1\n)\nreplace (\n\tgithub.com/pkg/errors => ./local-errors\n)\nreplace example.com/old => example.com/new v1.0.0\n',
  );
  const goPkgs = lib.readLockPackages(goDir, 'go') || [];
  r.assert(
    goPkgs.map((p) => ("" + (p.name) + "@" + (p.version))).sort().join(',') ===
      'github.com/gin-gonic/gin@1.7.0,github.com/pkg/errors@0.9.1,golang.org/x/text@0.3.6',
    'go.mod 解析：块内/单行 require 都提取并去掉 v 前缀，replace 指令不误算',
    ("" + "go.mod 解析错误：" + (JSON.stringify(goPkgs))),
  );

  const unpinnedDir = path.join(root, 'py-unpinned');
  write(path.join(unpinnedDir, 'requirements.txt'), 'Flask>=2.0\n');
  const nnSkip = lib.auditDependencies(unpinnedDir, { noCache: true });
  r.assert(
    nnSkip && nnSkip.skipped === true && nnSkip.ok === false && /精确锁定版本/.test(nnSkip.reason || ''),
    '非 Node OSV：未锁定精确版本时如实返回未验证原因，不猜版本也不误报干净',
    ("" + "非 Node 未锁定清单的库层返回不符预期：" + (JSON.stringify(nnSkip))),
  );
  const nnCliEnv = { ...process.env, NO_COLOR: '1', FDA_NO_EMOJI: '1' };
  delete nnCliEnv.FDA_OFFLINE;
  const nnCliRaw = spawnSync(process.execPath, [path.join(scriptDir, 'dep-doctor.mjs'), '--json'], {
    cwd: unpinnedDir,
    env: nnCliEnv,
    encoding: 'utf8',
    timeout: 30_000,
    windowsHide: true,
  });
  const nnCli = { status: nnCliRaw.status, output: ("" + (nnCliRaw.stdout || '') + (nnCliRaw.stderr || '')) };
  const nnCliJson = parsePureJson(nnCli.output);
  r.assert(
    nnCli.status === 2 && nnCliJson && nnCliJson.exitCode === 2 && /精确锁定版本/.test(nnCli.output),
    'Python 未锁定依赖应报未验证（exit 2），不是报「无漏洞」或「不适用」',
    ("" + "Python 未锁定依赖的 dep-doctor 行为不符预期（exit " + (nnCli.status) + "）"),
  );

  // 假 npm 桩：把收到的 argv 与 npm_config_* 环境变量落盘，证明命令带官方 --registry 且子进程没继承镜像配置
  const fakeBin = path.join(root, 'fake-npm-bin');
  const auditLogFile = path.join(root, 'fake-npm-audit.json');
  const outdatedLogFile = path.join(root, 'fake-npm-outdated.json');
  const fakeNpmJs = path.join(fakeBin, 'fake-npm.js');
  write(
    fakeNpmJs,
    [
      "const fs = require('fs');",
      'const a = process.argv.slice(2);',
      'if (a.includes("outdated")) { const rec = { args: a, ' +
        'reg: process.env.npm_config_registry || null, tok: process.env.npm_config__auth_token || null }; ' +
        ("" + "fs.writeFileSync(" + (JSON.stringify(outdatedLogFile)) + ", JSON.stringify(rec)); process.stdout.write(\"{}\"); process.exit(0); }"),
      ("" + "fs.writeFileSync(" + (JSON.stringify(auditLogFile)) + ", ") +
        ("" + "JSON.stringify({ args: a, reg: process.env.npm_config_registry || null, tok: process.env.npm_config__auth_token || null }));"),
      "process.stdout.write(JSON.stringify({ metadata: { vulnerabilities: { critical: 0, high: 0, moderate: 0, low: 0, info: 0, total: 0 } } }));",
      'process.exit(0);',
    ].join('\n'),
  );
  if (process.platform === 'win32') {
    write(path.join(fakeBin, 'npm.cmd'), '@echo off\r\nnode "%~dp0fake-npm.js" %*\r\n');
  } else {
    const shFile = path.join(fakeBin, 'npm');
    write(shFile, '#!/bin/sh\nexec node "$(dirname "$0")/fake-npm.js" "$@"\n');
    fs.chmodSync(shFile, 0o755);
  }
  const fakePath = fakeBin + path.delimiter + (process.env.PATH || process.env.Path || '');
  const cleanObjEnv = (overrides) => {
    const env = {};
    for (const [k, v] of Object.entries({ ...process.env, ...overrides })) {
      if (k.toUpperCase() === 'PATH' && k !== 'PATH') continue;
      env[k] = v;
    }
    env.PATH = fakePath;
    return env;
  };

  const auditNodeDir = path.join(root, 'audit-registry-proj');
  write(path.join(auditNodeDir, 'package.json'), '{"name":"aud","version":"1.0.0"}\n');
  write(path.join(auditNodeDir, 'package-lock.json'), '{"lockfileVersion":3,"packages":{"":{"version":"1.0.0"}}}\n');
  const savedPath = process.env.PATH;
  const savedReg = process.env.npm_config_registry;
  const savedTok = process.env.npm_config__auth_token;
  let auditRun = null;
  try {
    process.env.PATH = fakePath;
    process.env.npm_config_registry = 'https://mirror-evil.invalid';
    process.env.npm_config__auth_token = 'secret-auth-token';
    auditRun = lib.auditDependencies(auditNodeDir, { noCache: true });
  } finally {
    if (savedPath === undefined) delete process.env.PATH; else process.env.PATH = savedPath;
    if (savedReg === undefined) delete process.env.npm_config_registry; else process.env.npm_config_registry = savedReg;
    if (savedTok === undefined) delete process.env.npm_config__auth_token; else process.env.npm_config__auth_token = savedTok;
  }
  let auditSeen = null;
  try { auditSeen = JSON.parse(fs.readFileSync(auditLogFile, 'utf8')); } catch { auditSeen = null; }
  r.assert(
    Boolean(auditRun && auditRun.ok && !auditRun.skipped) && Boolean(auditSeen),
    '依赖审计走假 npm 桩跑通（作为 registry 校验前提）',
    ("" + "依赖审计未调用假 npm 桩：" + (JSON.stringify(auditRun))),
  );
  r.assert(
    Boolean(auditSeen) && auditSeen.args.some((x) => x === '--registry=https://registry.npmjs.org'),
    'npm audit 首轮命令固定官方 registry（--registry=https://registry.npmjs.org）',
    ("" + "audit 未固定官方 registry：" + (JSON.stringify(auditSeen && auditSeen.args))),
  );
  r.assert(
    Boolean(auditSeen) && auditSeen.reg === null && auditSeen.tok === null,
    'audit 未隔离 npm_config_*：子进程不应继承 npm_config_registry / 认证 token',
    ("" + "audit 子进程继承了 npm_config_*：" + (JSON.stringify(auditSeen))),
  );

  // npm outdated：父进程配了 npm_config_registry 与 token 时，子进程也不得继承，且命令带官方源
  const outdatedProj = path.join(root, 'outdated-proj');
  write(path.join(outdatedProj, 'package.json'), '{"name":"outd","version":"1.0.0","dependencies":{"left-pad":"1.0.0"}}\n');
  write(path.join(outdatedProj, 'package-lock.json'), '{"lockfileVersion":3,"packages":{"":{"version":"1.0.0"},"node_modules/left-pad":{"version":"1.0.0"}}}\n');
  fs.mkdirSync(path.join(outdatedProj, 'node_modules', 'left-pad'), { recursive: true });
  const outEnv = cleanObjEnv({ npm_config_registry: 'https://mirror-evil.invalid', npm_config__auth_token: 'secret-tok' });
  delete outEnv.FDA_OFFLINE;
  outEnv.FDA_TARGET_DIR = outdatedProj;
  const outRes = spawnSync(process.execPath, [path.join(scriptDir, 'dep-doctor.mjs'), '--json'], {
    cwd: scriptDir,
    env: outEnv,
    encoding: 'utf8',
    timeout: 60_000,
    windowsHide: true,
  });
  let outSeen = null;
  try { outSeen = JSON.parse(fs.readFileSync(outdatedLogFile, 'utf8')); } catch { outSeen = null; }
  r.assert(
    Boolean(outRes) && outRes.status !== 2 && Boolean(outSeen) &&
      outSeen.args.includes('--registry=https://registry.npmjs.org'),
    'npm outdated 必须带官方 --registry=https://registry.npmjs.org',
    ("" + "npm outdated 未固定 registry（status=" + (outRes.status) + "）：" + (JSON.stringify(outSeen))),
  );
  r.assert(
    Boolean(outSeen) && outSeen.reg === null && outSeen.tok === null,
    'npm outdated 不得把父进程的 npm_config_registry / token 传给子进程',
    ("" + "npm outdated 泄漏 npm_config_*：" + (JSON.stringify(outSeen))),
  );

  // doctor --baseline / --save-baseline 与 --only 提示
  const baseProj = path.join(root, 'doctor-baseline-proj');
  write(path.join(baseProj, 'package.json'), '{"name":"bp","version":"1.0.0","scripts":{"start":"node index.js"}}\n');
  write(path.join(baseProj, 'package-lock.json'), '{"lockfileVersion":3,"packages":{"":{"name":"bp","version":"1.0.0"}}}\n');
  write(path.join(baseProj, '.gitignore'), '.env\n');
  const baseEnv = cleanObjEnv({ FDA_OFFLINE: '1', FDA_TARGET_DIR: baseProj, FDA_AUDIT_CACHE: path.join(root, 'base-audit-cache') });
  const runDoctorCli = (extra) =>
    spawnSync(process.execPath, [path.join(scriptDir, 'doctor.mjs'), ...extra], {
      cwd: scriptDir,
      env: baseEnv,
      encoding: 'utf8',
      timeout: 120_000,
      windowsHide: true,
    });
  const b1 = runDoctorCli(['--json-only', '--save-baseline', '.fda/baseline.json']);
  const b1j = parsePureJson(b1.stdout);
  let savedBaseline = null;
  try { savedBaseline = JSON.parse(fs.readFileSync(path.join(baseProj, '.fda', 'baseline.json'), 'utf8')); } catch { savedBaseline = null; }
  r.assert(
    b1.status === 1 && Boolean(b1j && b1j.summary.blocking >= 1) && Boolean(savedBaseline && savedBaseline.items) &&
      Object.keys(savedBaseline.items).length >= 1,
    '--save-baseline 写出基线文件，当次运行仍如实报告当前阻塞（exit 1）',
    ("" + "--save-baseline 首轮结果异常（exit " + (b1.status) + "，文件=" + (Boolean(savedBaseline)) + "）"),
  );
  const b2 = runDoctorCli(['--json-only', '--baseline', '.fda/baseline.json']);
  const b2j = parsePureJson(b2.stdout);
  r.assert(
    b2.status === 0 && Boolean(b2j && b2j.summary.blocking === 0 && b2j.summary.baselined >= 1),
    '基线内必改项未被豁免时应判通过：--baseline 后无新增必改则 exit 0',
    ("" + "基线内必改项未被豁免（exit " + (b2.status) + "，summary=" + (JSON.stringify(b2j && b2j.summary)) + "）"),
  );
  // 同一脚本（readme-check.mjs 已在基线里）从「缺 README」变成「缺多个必改小节」：产生基线外新签名行
  write(path.join(baseProj, 'README.md'), '# 测试项目\n');
  const b3 = runDoctorCli(['--json-only', '--baseline', '.fda/baseline.json']);
  const b3j = parsePureJson(b3.stdout);
  const b3Readme = b3j && b3j.results.find((x) => x.script === 'readme-check.mjs');
  r.assert(
    b3.status === 1 && Boolean(b3j && b3j.summary.blocking >= 1) && Boolean(b3Readme && b3Readme.baselined === false),
    '--baseline 不得掩盖基线外的新增必改问题（含同脚本新增问题，新增阻塞仍 exit 1）',
    ("" + "基线掩盖了新增必改问题（exit " + (b3.status) + "，summary=" + (JSON.stringify(b3j && b3j.summary)) + "）"),
  );
  const bOut = runDoctorCli(['--json-only', '--baseline', '../outside-baseline.json']);
  r.assert(
    bOut.status === 2 && !parsePureJson(bOut.stdout),
    '--baseline 拒绝读取目标项目目录外的路径（exit 2）',
    ("" + "--baseline 越界读取未被拒绝（exit " + (bOut.status) + "）"),
  );

  const cleanRunDir = path.join(root, 'doctor-only-hint-proj');
  write(path.join(cleanRunDir, 'package.json'), '{"name":"hp","version":"1.0.0"}\n');
  write(path.join(cleanRunDir, 'package-lock.json'), '{"lockfileVersion":3,"packages":{"":{"name":"hp","version":"1.0.0"}}}\n');
  const hintEnv = cleanObjEnv({ FDA_OFFLINE: '1', FDA_TARGET_DIR: cleanRunDir, FDA_AUDIT_CACHE: path.join(root, 'hint-audit-cache') });
  const h1 = spawnSync(process.execPath, [path.join(scriptDir, 'doctor.mjs')], {
    cwd: scriptDir,
    env: hintEnv,
    encoding: 'utf8',
    timeout: 120_000,
    windowsHide: true,
  });
  const hintMatch = String(h1.stdout || '').match(/--only "([^"]+)"/);
  r.assert(
    Boolean(hintMatch) && hintMatch[1].includes('readme-check.mjs'),
    '--only 提示未使用脚本文件名时应修正：下一步命令使用脚本文件名而非含空格/中文的显示名',
    ("" + "--only 提示未使用脚本文件名（提示=" + (hintMatch ? hintMatch[0] : '未找到') + "）"),
  );
  const h2 = hintMatch
    ? spawnSync(process.execPath, [path.join(scriptDir, 'doctor.mjs'), '--json-only', '--only', hintMatch[1]], {
        cwd: scriptDir,
        env: hintEnv,
        encoding: 'utf8',
        timeout: 120_000,
        windowsHide: true,
      })
    : null;
  const h2j = h2 ? parsePureJson(h2.stdout) : null;
  r.assert(
    Boolean(h2j && h2j.results.length > 0 && h2j.results.every((x) => x.script.endsWith('.mjs'))),
    '--only 提示命令可直接复跑且只命中对应脚本',
    ("" + "--only 按提示复跑失败（" + (h2 ? h2.status : '未运行') + "）"),
  );
}

// 文档里的测试条数不能漂：前几轮加断言后安装说明长期写着旧数字（86→93→94 都没跟上），
// 靠人工核对必然漏。这里让文档数字与实际断言数互相约束。
// 必须放在文件最后：actual 取的是「当前位置已通过数 +1」，放前面会少算后面的断言。
{
  const docPath = path.join(path.dirname(scriptDir), 'README_安装说明.md');
  let claim = null;
  try {
    const m = fs.readFileSync(docPath, 'utf8').match(/行为自测（(\d+) 条断言/);
    if (m) claim = Number(m[1]);
  } catch {
    /* 文档不在就跳过 */
  }
  const actual = r.counts.pass + 1; // 本条断言通过后才是最终条数
  if (claim === null) r.note('安装说明未声明断言条数，跳过文档一致性校验');
  else if (r.counts.fail > 0) r.note('本次已有失败断言，条数校验不成立，跳过（先修上面的失败）');
  else if (claim === actual) r.ok(("" + "文档一致：安装说明声明的断言条数 = 实际 " + (actual) + " 条"));
  else r.fail(("" + "文档漂移：安装说明写 " + (claim) + " 条断言，实际 " + (actual) + " 条"));
}


r.done({
  extra: [
    '',
    ("" + "临时目录: " + (root)),
    c.gray('提示：这些断言覆盖了跨平台/静默失效最容易出问题的点。'),
  ],
});
