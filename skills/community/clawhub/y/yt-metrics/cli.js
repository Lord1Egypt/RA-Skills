#!/usr/bin/env node
'use strict';
/**
 * cli.js — YouTube 关键词视频指标抓取 CLI (本地适配层 /api/yt/*)。
 *
 * 按关键词搜索视频, 再逐个拉详情页, 汇总播放量/点赞/评论/时长等指标。
 * 本地 8084 免费提交, 不扣点数。
 *
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数或业务失败 / 4 网络/超时 / 5 其它。
 */
const { LocalClient, LocalError } = require('./src/client');
const { resolveConfig } = require('./src/config');
const { UsageError, emit, fail, exportCsv } = require('./src/output');

const NAME = 'yt-metrics';
const VERSION = '1.0.0';
const DEFAULT_TIMEOUT_MS = 120000;

// ---------------------------------------------------------------- 参数解析

const VALUE_FLAGS = new Set(['keyword', 'upload-date', 'limit', 'delay',
  'csv', 'base-url', 'timeout']);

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
  node cli.js --keyword "AI news" --limit 10
  node cli.js --keyword "unboxing" --upload-date week --limit 20 --csv metrics.csv

参数:
  --keyword       搜索关键词 (必填)
  --upload-date   时间过滤: hour / today / week / month / year (默认不过滤)
  --limit         抓详情的视频数, 默认 10
  --delay         相邻详情请求间隔秒数, 默认 0.4
  --csv           导出 CSV (metrics 数组)
  --base-url      本地适配层地址, 默认 http://127.0.0.1:8084 (或 TWLOCAL_BASE_URL)
  --timeout       单请求超时秒数, 默认 120
`);
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) { usage(); return 0; }
  if (opts.version) { emit({ ok: true, name: NAME, version: VERSION }); return 0; }

  const keyword = String(opts.keyword || '').trim();
  if (!keyword) return fail('invalid_input', '请提供 --keyword');
  const uploadDate = String(opts['upload-date'] || '').trim();
  const VALID_DATES = new Set(['', 'hour', 'today', 'week', 'month', 'year']);
  if (!VALID_DATES.has(uploadDate)) {
    return fail('invalid_input', '--upload-date 只支持 hour/today/week/month/year');
  }
  const limit = Math.max(1, Math.min(50, parseInt(opts.limit || '10', 10) || 10));
  const delay = Math.max(0, parseFloat(opts.delay || '0.4') || 0.4) * 1000;
  const timeoutMs = (parseInt(opts.timeout || '120', 10) || 120) * 1000;

  const cfg = resolveConfig({ baseUrl: opts['base-url'] });
  const client = new LocalClient(cfg);

  try {
    const search = await client.post('/api/yt/search',
      { keyword, upload_date: uploadDate, sort_by: 'relevance', limit: Math.max(limit, 30) },
      timeoutMs);
    if (!search.ok) { emit(search); return 1; }

    const videos = (search.videos || []).slice(0, limit);
    const metrics = [];
    for (let i = 0; i < videos.length; i++) {
      const v = videos[i];
      const row = { ...v };
      let detailOk = false;
      try {
        const detail = await client.post('/api/yt/video/detail',
          { video_id: v.video_id, with_captions: false }, timeoutMs);
        detailOk = !!detail.ok;
        if (detail.ok && detail.video) {
          const d = detail.video;
          Object.assign(row, {
            view_count: d.view_count,
            length_seconds: d.length_seconds,
            likes: d.likes,
            comment_count: d.comment_count,
            publish_date: d.publish_date,
            description: String(d.description || '').slice(0, 200),
          });
        }
      } catch (err) {
        if (!(err instanceof LocalError)) throw err;
        // 单个详情失败不中断整体, detail_ok=false 标记
      }
      row.detail_ok = detailOk;
      metrics.push(row);
      if (delay && i < videos.length - 1) await sleep(delay);
    }

    const result = {
      ok: true,
      keyword,
      count: metrics.length,
      metrics,
      note: '指标来自 YouTube player 接口；点赞/评论数若该接口不返回则为 null。',
    };
    if (opts.csv) {
      const exported = exportCsv(result, 'metrics', opts.csv);
      emit({ summary: { ok: true, keyword, count: metrics.length }, export: exported });
      return exported.ok ? 0 : 1;
    }
    emit(result);
    return 0;
  } catch (err) {
    if (err instanceof LocalError) {
      return fail(err.kind === 'network' || err.kind === 'timeout' ? 'network_error' : 'client_error',
        err.message);
    }
    return fail('unexpected', err.message);
  }
}

main().then((code) => process.exit(code)).catch((err) => {
  process.stderr.write(`[yt-metrics] 未预期异常: ${err && err.stack}\n`);
  process.exit(5);
});
