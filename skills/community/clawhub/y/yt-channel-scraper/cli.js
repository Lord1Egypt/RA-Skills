#!/usr/bin/env node
'use strict';
/**
 * cli.js — YouTube 频道数据采集 CLI (本地适配层 /api/yt/channel/*)。
 *
 * 全场景频道采集: 频道资料 + 视频 / Shorts / 帖子列表, 支持批量多频道;
 * mode=search 按关键词搜频道。本地 8084 免费提交, 不扣点数。
 *
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数或业务失败 / 4 网络/超时 / 5 其它。
 */
const { LocalClient, LocalError } = require('./src/client');
const { resolveConfig } = require('./src/config');
const { UsageError, emit, fail, exportCsv } = require('./src/output');

const NAME = 'yt-channel-scraper';
const VERSION = '1.0.0';
const DEFAULT_TIMEOUT_MS = 120000;

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['channel', 'mode', 'search-keyword', 'limit',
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
  node cli.js --channel UCxxxx --mode videos
  node cli.js --channel "@handle" --mode all --limit 30
  node cli.js --channel "https://www.youtube.com/@x" --mode posts --csv posts.csv
  node cli.js --search-keyword "tech review" --mode search

参数:
  --channel         频道 ID / @handle / URL (逗号分隔可批量)
  --mode            all(资料+三标签页, 默认) / videos / shorts / posts / search
  --search-keyword  mode=search 时的频道搜索关键词
  --limit           每标签页条数, 默认 30
  --csv             导出 CSV (all/videos 模式汇总各频道视频)
  --base-url        本地适配层地址, 默认 http://127.0.0.1:8084 (或 TWLOCAL_BASE_URL)
  --timeout         单请求超时秒数, 默认 120
`);
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) { usage(); return 0; }
  if (opts.version) { emit({ ok: true, name: NAME, version: VERSION }); return 0; }
  const mode = String(opts.mode || 'all').trim().toLowerCase();
  const limit = Math.max(1, Math.min(100, parseInt(opts.limit || '30', 10) || 30));
  const timeoutMs = (parseInt(opts.timeout || '120', 10) || 120) * 1000;
  const cfg = resolveConfig({ baseUrl: opts['base-url'] });
  const client = new LocalClient(cfg);

  const call = (path, body, ms) => client.post(path, body, ms || timeoutMs);

  try {
    if (mode === 'search') {
      const kw = String(opts['search-keyword'] || '').trim();
      if (!kw) return fail('invalid_input', 'mode=search 需要 --search-keyword');
      const result = await call('/api/yt/search', { keyword: kw, limit });
      if (opts.csv) {
        const exported = exportCsv(result, opts['array-path'] || 'videos', opts.csv);
        emit({ source: result, export: exported });
        return exported.ok && result.ok ? 0 : 1;
      }
      emit(result);
      return result.ok ? 0 : 1;
    }

    const channels = String(opts.channel || '').split(',').map((s) => s.trim()).filter(Boolean);
    if (!channels.length) return fail('invalid_input', '请提供 --channel');

    const out = { ok: true, mode, channels: [] };
    for (const ch of channels) {
      const entry = { input: ch };
      if (mode === 'all' || ['videos', 'shorts', 'posts'].includes(mode)) {
        entry.info = await call('/api/yt/channel/info', { channel: ch });
        await sleep(300);
      }
      if (mode === 'all' || mode === 'videos') {
        entry.videos = await call('/api/yt/channel/videos', { channel: ch, tab: 'videos', limit });
        if (mode === 'all') await sleep(300);
      }
      if (mode === 'all' || mode === 'shorts') {
        entry.shorts = await call('/api/yt/channel/videos', { channel: ch, tab: 'shorts', limit });
        if (mode === 'all') await sleep(300);
      }
      if (mode === 'all' || mode === 'posts') {
        entry.posts = await call('/api/yt/channel/videos', { channel: ch, tab: 'posts', limit });
      }
      out.channels.push(entry);
    }
    out.ok = out.channels.every((e) => ['info', 'videos', 'shorts', 'posts']
      .filter((k) => e[k]).every((k) => e[k].ok !== false));

    if (opts.csv && (mode === 'all' || mode === 'videos')) {
      const rows = [];
      for (const entry of out.channels) {
        for (const v of (entry.videos || {}).videos || []) rows.push({ ...v, channel_input: entry.input });
      }
      const exported = exportCsv({ rows }, 'rows', opts.csv);
      emit({ summary: { ok: out.ok, channels: channels.length, rows: rows.length }, export: exported });
      return exported.ok && out.ok ? 0 : 1;
    }
    emit(out);
    return out.ok ? 0 : 1;
  } catch (err) {
    if (err instanceof LocalError) {
      return fail(err.kind === 'network' || err.kind === 'timeout' ? 'network_error' : 'client_error',
        err.message);
    }
    return fail('unexpected', err.message);
  }
}

main().then((code) => process.exit(code)).catch((err) => {
  process.stderr.write(`[yt-channel-scraper] 未预期异常: ${err && err.stack}\n`);
  process.exit(5);
});
