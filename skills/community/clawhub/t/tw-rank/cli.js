#!/usr/bin/env node
'use strict';
/**
 * cli.js — X/Twitter 企业家影响力榜单 CLI (本地适配层 /api/tw/rank)。
 *
 * 批量采集账号资料与近期推文 (适配层内部并发 tw_user 任务), 按粉丝量级 +
 * 近期互动 + 认证加权给出影响力排名。本地 8084 免费提交, 不扣点数。
 *
 * 输出规约: stdout 只输出 JSON, 提示走 stderr。
 * 退出码: 0 成功 / 1 参数或业务失败 / 4 网络/超时 / 5 其它。
 */
const { LocalClient, LocalError } = require('./src/client');
const { resolveConfig } = require('./src/config');
const { UsageError, emit, fail, exportCsv } = require('./src/output');

const NAME = 'tw-rank';
const VERSION = '1.0.0';
const DEFAULT_ACCOUNTS = 'elonmusk,sama,pmarca,naval,billgates,markcuban';
const DEFAULT_ARRAY_PATH = 'ranking';
const DEFAULT_TIMEOUT_MS = 600000; // 每账号一个 tw_user 任务, 多账号串行排队, 留足余量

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
  node cli.js --accounts "elonmusk,sama,naval" [--tweets-per-account 3]
              [--csv rank.csv] [--base-url http://127.0.0.1:8084] [--timeout 600]

参数:
  --accounts            账号列表 (screen_name, 逗号分隔, 最多 20 个); 缺省用内置企业家名单
  --tweets-per-account  每人纳入互动统计的最近推文数 1-20, 默认 3
  --csv                 导出 CSV 文件路径 (数组字段 ranking)
  --base-url            本地适配层地址, 默认 http://127.0.0.1:8084 (或 TWLOCAL_BASE_URL)
  --timeout             请求超时秒数, 默认 600
`);
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) { usage(); return 0; }
  if (opts.version) { emit({ ok: true, name: NAME, version: VERSION }); return 0; }
  const accounts = String(opts.accounts || DEFAULT_ACCOUNTS)
    .replace(/\n/g, ',').split(',').map((s) => s.trim().replace(/^@+/, '')).filter(Boolean);
  if (!accounts.length) return fail('invalid_input', '请提供 --accounts 账号列表');
  const per = Math.max(1, Math.min(20, parseInt(opts['tweets-per-account'] || '3', 10) || 3));
  const timeoutMs = (parseInt(opts.timeout || '600', 10) || 600) * 1000;

  const cfg = resolveConfig({ baseUrl: opts['base-url'] });
  const client = new LocalClient(cfg);
  let result;
  try {
    result = await client.post('/api/tw/rank',
      { accounts, tweets_per_account: per }, timeoutMs);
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
  process.stderr.write(`[tw-rank] 未预期异常: ${err && err.stack}\n`);
  process.exit(5);
});
