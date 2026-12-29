#!/usr/bin/env node
'use strict';
/**
 * cli.js — Twitter/X 数据助手 CLI (本地适配层 /api/tw/* 多能力编排)。
 *
 * 六种配方: tweet / user / search / comments / trends / overview。
 * overview 聚合多端点产出综合报告; 其余为单端点直达。
 * 本地 8084 免费提交, 不扣点数。
 *
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数或业务失败 / 4 网络/超时 / 5 其它。
 */
const { LocalClient, LocalError } = require('./src/client');
const { resolveConfig } = require('./src/config');
const { UsageError, emit, fail, exportCsv, dig } = require('./src/output');

const NAME = 'tw-datahub';
const VERSION = '1.0.0';
const RECIPES = new Set(['tweet', 'user', 'search', 'comments', 'trends', 'overview']);
const SHORT_TIMEOUT_MS = 120000;
const LONG_TIMEOUT_MS = 300000; // overview 内含 insights/aggregate 长任务

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['recipe', 'url', 'tweet-id', 'username', 'keyword', 'mode',
  'tab', 'limit', 'pages', 'delay', 'csv', 'array-path', 'base-url', 'timeout', 'cursor']);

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
    } else if (['help', 'version', 'include-comments', 'analyze'].includes(key)) {
      opts[key] = true;
    } else {
      throw new UsageError(`未知参数 --${key}`);
    }
  }
  return opts;
}

function usage() {
  process.stderr.write(`用法:
  node cli.js --recipe tweet    --url "https://x.com/<user>/status/<id>" [--include-comments]
  node cli.js --recipe user     --username elonmusk [--tab tweets] [--limit 20]
  node cli.js --recipe search   --keyword "AI" [--mode top] [--limit 20]
  node cli.js --recipe comments --url "..." [--limit 20] [--analyze] [--cursor <会话>]
  node cli.js --recipe trends   [--limit 20]
  node cli.js --recipe overview --url "..." | --keyword "..." [--pages 1] [--limit 20]

通用参数:
  --csv / --array-path  导出 CSV (点路径, 如 search.tweets / comments.comments)
  --base-url            本地适配层地址, 默认 http://127.0.0.1:8084 (或 TWLOCAL_BASE_URL)
  --timeout             请求超时秒数, 默认 120 (overview 自动放宽到 300)
`);
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) { usage(); return 0; }
  if (opts.version) { emit({ ok: true, name: NAME, version: VERSION }); return 0; }
  const recipe = String(opts.recipe || '').trim();
  if (!RECIPES.has(recipe)) {
    return fail('invalid_input', `--recipe 必须是 ${[...RECIPES].join(' / ')}`);
  }
  const limit = Math.max(1, Math.min(100, parseInt(opts.limit || '20', 10) || 20));
  const delay = Math.max(0, parseFloat(opts.delay || '0.3') || 0.3) * 1000;
  const shortMs = (parseInt(opts.timeout || '120', 10) || 120) * 1000;

  const cfg = resolveConfig({ baseUrl: opts['base-url'] });
  const client = new LocalClient(cfg);
  const tweetRef = { tweet_url: String(opts.url || '').trim(), tweet_id: String(opts['tweet-id'] || '').trim() };
  const report = { ok: true, recipe, source: 'local-adapter-8084' };
  let timeoutMs = shortMs;

  try {
    if (recipe === 'tweet') {
      if (!tweetRef.tweet_url && !tweetRef.tweet_id) return fail('invalid_input', 'tweet recipe 需要 --url 或 --tweet-id');
      report.tweet = await client.post('/api/tw/tweet', tweetRef, shortMs);
      if (opts['include-comments']) {
        await sleep(delay);
        report.comments = await client.post('/api/tw/comments',
          { ...tweetRef, limit, analyze: !!opts.analyze }, shortMs);
      }
    } else if (recipe === 'user') {
      const username = String(opts.username || '').trim();
      if (!username) return fail('invalid_input', 'user recipe 需要 --username');
      report.user = await client.post('/api/tw/user',
        { username, tab: String(opts.tab || 'tweets'), limit }, shortMs);
    } else if (recipe === 'search') {
      const keyword = String(opts.keyword || '').trim();
      if (!keyword) return fail('invalid_input', 'search recipe 需要 --keyword');
      report.search = await client.post('/api/tw/search',
        { keyword, mode: String(opts.mode || 'top'), limit }, shortMs);
    } else if (recipe === 'comments') {
      if (!tweetRef.tweet_url && !tweetRef.tweet_id && !opts.cursor) {
        return fail('invalid_input', 'comments recipe 需要 --url / --tweet-id 或 --cursor');
      }
      report.comments = await client.post('/api/tw/comments', {
        ...tweetRef, cursor: String(opts.cursor || ''), limit, analyze: !!opts.analyze,
      }, shortMs);
    } else if (recipe === 'trends') {
      report.trends = await client.post('/api/tw/trends',
        { limit: Math.min(50, Math.max(1, limit)) }, shortMs);
    } else if (recipe === 'overview') {
      timeoutMs = LONG_TIMEOUT_MS;
      if (tweetRef.tweet_url || tweetRef.tweet_id) {
        report.tweet = await client.post('/api/tw/tweet', tweetRef, shortMs);
        await sleep(delay);
        report.comments = await client.post('/api/tw/comments',
          { ...tweetRef, limit, analyze: true }, shortMs);
        await sleep(delay);
        report.insights = await client.post('/api/tw/insights',
          { ...tweetRef, max_comments: Math.max(20, limit), pages: Math.max(1, Math.min(5, parseInt(opts.pages || '1', 10) || 1)) }, LONG_TIMEOUT_MS);
      } else if (String(opts.keyword || '').trim()) {
        const keyword = String(opts.keyword).trim();
        report.search = await client.post('/api/tw/search',
          { keyword, mode: String(opts.mode || 'top'), limit }, shortMs);
        await sleep(delay);
        report.aggregate = await client.post('/api/tw/aggregate',
          { keyword, limit }, LONG_TIMEOUT_MS);
      } else {
        return fail('invalid_input', 'overview recipe 需要 --url / --tweet-id 或 --keyword');
      }
    }
  } catch (err) {
    if (err instanceof LocalError) {
      return fail(err.kind === 'network' || err.kind === 'timeout' ? 'network_error' : 'client_error',
        err.message);
    }
    return fail('unexpected', err.message);
  }

  // 整体 ok = 所有子结果都 ok (任一失败仍输出完整 report 供排查)
  const subs = Object.keys(report).filter((k) => ['ok', 'recipe', 'source'].indexOf(k) < 0);
  report.ok = subs.every((k) => report[k] && report[k].ok !== false);

  if (opts.csv) {
    const arrayPath = opts['array-path'] || (subs.length === 1 ? `${subs[0]}` : '');
    if (!arrayPath) return fail('invalid_input', 'overview 多源结果导出 CSV 需要显式 --array-path (如 search.tweets)');
    const exported = exportCsv(report, arrayPath, opts.csv);
    emit({ source: report, export: exported });
    return exported.ok && report.ok ? 0 : 1;
  }
  emit(report);
  return report.ok ? 0 : 1;
}

main().then((code) => process.exit(code)).catch((err) => {
  process.stderr.write(`[tw-datahub] 未预期异常: ${err && err.stack}\n`);
  process.exit(5);
});
