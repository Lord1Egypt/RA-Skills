#!/usr/bin/env node
'use strict';
/**
 * cli.js — X/Twitter 评论洞察与楼中楼回复 CLI (本地适配层 /api/tw/replies)。
 *
 * 两种模式:
 *   insights  拉取多页一级评论 → 评论主题/痛点/提问/高频标签/提及分析
 *   replies   指定 --comment-id → 展开该楼的子回复
 * 本地 8084 免费提交, 不扣点数。
 *
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数或业务失败 / 4 网络/超时 / 5 其它。
 */
const { LocalClient, LocalError } = require('./src/client');
const { resolveConfig } = require('./src/config');
const { UsageError, emit, fail, exportCsv } = require('./src/output');

const NAME = 'tw-replies';
const VERSION = '1.0.0';
const DEFAULT_ARRAY_PATH = 'comments';
const DEFAULT_TIMEOUT_MS = 600000; // 建会话探测 + 多页步进, 留足余量

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['url', 'tweet-id', 'comment-id', 'cursor', 'pages',
  'max-comments', 'limit', 'csv', 'array-path', 'base-url', 'timeout']);

function parseArgs(argv) {
  const opts = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) { opts._.push(a); continue; }
    const key = a.slice(2);
    const eq = key.indexOf('=');
    if (eq >= 0) { opts[key.slice(0, eq)] = key.slice(eq + 1); continue; }
    if (VALUE_FLAGS.has(key)) {
      const val = argv[++i];
      if (val === undefined) throw new UsageError(`参数 --${key} 缺少值`);
      opts[key] = val;
    } else if (['help', 'version'].includes(key)) {
      opts[key] = true;
    } else {
      throw new UsageError(`未知参数 --${key}`);
    }
  }
  return opts;
}

function usage() {
  process.stderr.write(`用法:
  # 洞察模式: 拉取多页一级评论并输出主题/提问/标签/提及分析
  node cli.js --url "https://x.com/<user>/status/<id>" [--pages 1] [--max-comments 40]
  # 楼中楼模式: 展开指定评论的子回复
  node cli.js --url "..." --comment-id <评论ID> [--cursor <会话续页>]

通用参数:
  --csv / --array-path  导出 CSV (数组字段 comments)
  --base-url            本地适配层地址, 默认 http://127.0.0.1:8084 (或 TWLOCAL_BASE_URL)
  --timeout             请求超时秒数, 默认 600
`);
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) { usage(); return 0; }
  if (opts.version) { emit({ ok: true, name: NAME, version: VERSION }); return 0; }
  const body = {
    tweet_url: String(opts.url || opts.tweet || '').trim(),
    tweet_id: String(opts['tweet-id'] || '').trim(),
    comment_id: String(opts['comment-id'] || '').trim(),
    cursor: String(opts.cursor || '').trim(),
    pages: Math.max(1, Math.min(5, parseInt(opts.pages || '1', 10) || 1)),
    max_comments: Math.max(1, Math.min(200, parseInt(opts['max-comments'] || '40', 10) || 40)),
    limit: Math.max(1, Math.min(100, parseInt(opts.limit || '20', 10) || 20)),
  };
  if (!body.tweet_url && !body.tweet_id && !body.cursor) {
    return fail('invalid_input', '请提供 --url / --tweet-id 或 --cursor');
  }
  const timeoutMs = (parseInt(opts.timeout || '600', 10) || 600) * 1000;

  const cfg = resolveConfig({ baseUrl: opts['base-url'] });
  const client = new LocalClient(cfg);
  let result;
  try {
    result = await client.post('/api/tw/replies', body, timeoutMs);
  } catch (err) {
    if (err instanceof LocalError) {
      return fail(err.kind === 'network' || err.kind === 'timeout' ? 'network_error' : 'client_error',
        err.message);
    }
    return fail('unexpected', err.message);
  }
  if (opts.csv) {
    const exported = exportCsv(result, opts['array-path'] || DEFAULT_ARRAY_PATH, opts.csv);
    emit({ source: result, export: exported });
    return exported.ok && result.ok ? 0 : 1;
  }
  emit(result);
  return result.ok ? 0 : 1;
}

main().then((code) => process.exit(code)).catch((err) => {
  process.stderr.write(`[tw-replies] 未预期异常: ${err && err.stack}\n`);
  process.exit(5);
});
