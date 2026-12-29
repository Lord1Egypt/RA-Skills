#!/usr/bin/env node
'use strict';
/**
 * cli.js — X/Twitter 舆论聚合采集 CLI (本地适配层 /api/tw/aggregate)。
 *
 * 输入关键词一次产出: 热门推文 + 最新推文 + 作者榜 + 话题标签 + @提及 + 互动汇总。
 * 适配层内部并发跑 tw_search(top) + tw_search(latest) 两个任务并去重聚合。
 * 数据来自已登录 X/Twitter 的采集节点, 本地 8084 管理账号免费提交, 不扣点数。
 *
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数或业务失败 / 4 网络/超时 / 5 其它。
 */
const { LocalClient, LocalError } = require('./src/client');
const { resolveConfig } = require('./src/config');
const { UsageError, emit, fail, exportCsv } = require('./src/output');

const NAME = 'tw-aggregate';
const VERSION = '1.0.0';
const DEFAULT_ARRAY_PATH = 'top_tweets';
const DEFAULT_TIMEOUT_MS = 240000; // 两次搜索导航, 实测 25-60s, 留足余量

// ---------------------------------------------------------------- 参数解析

function parseArgs(argv) {
  const opts = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) { opts._.push(a); continue; }
    const key = a.slice(2);
    const eq = key.indexOf('=');
    if (eq >= 0) { opts[key.slice(0, eq)] = key.slice(eq + 1); continue; }
    if (['help', 'version'].includes(key)) { opts[key] = true; continue; }
    const val = argv[++i];
    if (val === undefined) throw new UsageError(`参数 --${key} 缺少值`);
    opts[key] = val;
  }
  return opts;
}

function usage() {
  process.stderr.write(`用法:
  node cli.js --keyword "OpenAI" [--limit 20] [--csv out.csv --array-path top_tweets]
              [--base-url http://127.0.0.1:8084] [--timeout 240]

参数:
  --keyword       关键词 (必填, 支持 X 搜索语法)
  --limit         聚合样本量 5-100, 默认 20 (热门取 limit, 最新取约一半)
  --csv           导出 CSV 文件路径
  --array-path    CSV 取的数组字段, 默认 top_tweets (也可 latest_tweets/authors)
  --base-url      本地适配层地址, 默认 http://127.0.0.1:8084 (或 TWLOCAL_BASE_URL)
  --timeout       请求超时秒数, 默认 240
`);
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) { usage(); return 0; }
  if (opts.version) { emit({ ok: true, name: NAME, version: VERSION }); return 0; }
  const keyword = String(opts.keyword || opts.query || '').trim();
  if (!keyword) return fail('invalid_input', '请提供 --keyword');
  const limit = Math.max(5, Math.min(100, parseInt(opts.limit || '20', 10) || 20));
  const timeoutMs = (parseInt(opts.timeout || '240', 10) || 240) * 1000;

  const cfg = resolveConfig({ baseUrl: opts['base-url'] });
  const client = new LocalClient(cfg);
  let result;
  try {
    result = await client.post('/api/tw/aggregate', { keyword, limit }, timeoutMs);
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
  process.stderr.write(`[tw-aggregate] 未预期异常: ${err && err.stack}\n`);
  process.exit(5);
});
