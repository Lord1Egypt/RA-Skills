#!/usr/bin/env node
'use strict';
/**
 * cli.js — YouTube 数据助手 CLI (本地适配层 /api/yt/* 多能力编排)。
 *
 * 五种配方: detail / channel / search / comments / overview。
 * overview = 单视频全量 (详情+评论+字幕+相关视频)。
 * 本地 8084 免费提交, 不扣点数。
 *
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数或业务失败 / 4 网络/超时 / 5 其它。
 */
const { LocalClient, LocalError } = require('./src/client');
const { resolveConfig } = require('./src/config');
const { UsageError, emit, fail, exportCsv } = require('./src/output');

const NAME = 'yt-datahub';
const VERSION = '1.0.0';
const RECIPES = new Set(['detail', 'channel', 'search', 'comments', 'overview']);
const SHORT_TIMEOUT_MS = 120000;

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['recipe', 'video-id', 'channel', 'keyword', 'tab',
  'limit', 'pages', 'delay', 'caption-language', 'cursor',
  'csv', 'array-path', 'base-url', 'timeout']);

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
    } else if (['help', 'version', 'include-captions'].includes(key)) {
      opts[key] = true;
    } else {
      throw new UsageError(`未知参数 --${key}`);
    }
  }
  return opts;
}

function usage() {
  process.stderr.write(`用法:
  node cli.js --recipe detail   --video-id <ID> [--include-captions] [--caption-language zh]
  node cli.js --recipe channel  --channel "@handle" [--tab videos] [--limit 30]
  node cli.js --recipe search   --keyword "AI" [--limit 20]
  node cli.js --recipe comments --video-id <ID> [--limit 20] [--cursor <会话>]
  node cli.js --recipe overview --video-id <ID> [--limit 20]

通用参数:
  --csv / --array-path  导出 CSV (点路径, 如 search.videos / comments.comments)
  --base-url            本地适配层地址, 默认 http://127.0.0.1:8084 (或 TWLOCAL_BASE_URL)
  --timeout             请求超时秒数, 默认 120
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
  const timeoutMs = (parseInt(opts.timeout || '120', 10) || 120) * 1000;
  const vid = String(opts['video-id'] || '').trim();

  const cfg = resolveConfig({ baseUrl: opts['base-url'] });
  const client = new LocalClient(cfg);
  const report = { ok: true, recipe, source: 'local-adapter-8084' };

  try {
    if (recipe === 'detail') {
      if (!vid) return fail('invalid_input', 'detail recipe 需要 --video-id');
      report.detail = await client.post('/api/yt/video/detail', { video_id: vid }, timeoutMs);
      if (opts['include-captions']) {
        await sleep(delay);
        report.captions = await client.post('/api/yt/captions', {
          video_id: vid, language: String(opts['caption-language'] || ''),
          format: 'json',
        }, timeoutMs);
      }
    } else if (recipe === 'channel') {
      const channel = String(opts.channel || '').trim();
      if (!channel) return fail('invalid_input', 'channel recipe 需要 --channel');
      report.channel = await client.post('/api/yt/channel/info', { channel }, timeoutMs);
      await sleep(delay);
      report.videos = await client.post('/api/yt/channel/videos',
        { channel, tab: String(opts.tab || 'videos'), limit }, timeoutMs);
    } else if (recipe === 'search') {
      const keyword = String(opts.keyword || '').trim();
      if (!keyword) return fail('invalid_input', 'search recipe 需要 --keyword');
      report.search = await client.post('/api/yt/search', { keyword, limit }, timeoutMs);
    } else if (recipe === 'comments') {
      if (!vid && !opts.cursor) return fail('invalid_input', 'comments recipe 需要 --video-id 或 --cursor');
      report.comments = await client.post('/api/yt/comments', {
        video_id: vid, cursor: String(opts.cursor || ''), limit,
      }, timeoutMs);
    } else if (recipe === 'overview') {
      if (!vid) return fail('invalid_input', 'overview recipe 需要 --video-id');
      report.detail = await client.post('/api/yt/video/detail', { video_id: vid }, timeoutMs);
      await sleep(delay);
      report.comments = await client.post('/api/yt/comments', { video_id: vid, limit }, timeoutMs);
      await sleep(delay);
      report.captions = await client.post('/api/yt/captions',
        { video_id: vid, format: 'json', language: String(opts['caption-language'] || '') }, timeoutMs);
    }
  } catch (err) {
    if (err instanceof LocalError) {
      return fail(err.kind === 'network' || err.kind === 'timeout' ? 'network_error' : 'client_error',
        err.message);
    }
    return fail('unexpected', err.message);
  }

  const subs = Object.keys(report).filter((k) => !['ok', 'recipe', 'source'].includes(k));
  // 字幕缺失 (no_captions) 是正常业务结果, 不拉低整体 ok
  report.ok = subs.every((k) => report[k] && (report[k].ok !== false
    || report[k].error === 'no_captions'));

  if (opts.csv) {
    const arrayPath = opts['array-path'] || (subs.length === 1 ? `${subs[0]}.videos` : '');
    if (!arrayPath) return fail('invalid_input', '多源结果导出 CSV 需要显式 --array-path (如 search.videos)');
    const exported = exportCsv(report, arrayPath, opts.csv);
    emit({ source: report, export: exported });
    return exported.ok && report.ok ? 0 : 1;
  }
  emit(report);
  return report.ok ? 0 : 1;
}

main().then((code) => process.exit(code)).catch((err) => {
  process.stderr.write(`[yt-datahub] 未预期异常: ${err && err.stack}\n`);
  process.exit(5);
});
