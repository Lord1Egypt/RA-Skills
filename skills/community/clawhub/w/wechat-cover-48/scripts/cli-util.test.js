// Run with: node --test scripts/cli-util.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const { parseArgs, contentFromFlags } = require('./cli-util');

test('content flags parse into content fields', () => {
  const { flags } = parseArgs([
    '--style', '19',
    '--title', '测试标题',
    '--highlight', '测试',
    '--subtitle', '副标题',
    '--eyebrow', '栏目',
    '--meta', '2026',
    '--stat-label', '回滚率',
    '--stat-value', '0.47%',
    '--note', 'PR 809 → 10,926 · 贡献者 15 → 227',
    '--footer', '底部说明',
    '--bars', '809,1784,4203',
  ]);
  assert.deepEqual(contentFromFlags(flags), {
    title: '测试标题',
    highlight: '测试',
    subtitle: '副标题',
    eyebrow: '栏目',
    meta: '2026',
    statLabel: '回滚率',
    statValue: '0.47%',
    note: 'PR 809 → 10,926 · 贡献者 15 → 227',
    footer: '底部说明',
    bars: '809,1784,4203',
  });
});

test('non-content flags stay out of content', () => {
  const { flags } = parseArgs(['--style', '19', '--out', './out', '--formats', '235']);
  assert.deepEqual(contentFromFlags(flags), {});
});
