#!/usr/bin/env node
import { ESPLORA_SOURCES } from '../public/core/esplora.mjs';
import { inspectBitcoinTarget } from '../public/core/exposure-engine.mjs';

const USAGE = '用法：btc-quantum-check <address-or-txid:vout> [--source mempool|blockstream] [--json]';
const args = process.argv.slice(2);
const json = args.includes('--json');

function printReport(report) {
  const { target, balance, exposure, coverage } = report;
  const btc = balance.totalSats === null ? '未知' : `${(balance.totalSats / 1e8).toFixed(8)} BTC`;
  const lines = [
    `比特币公钥暴露检查 · ${report.verdictLabel}`,
    report.headline,
    '',
    `目标       ${target.input}`,
    `脚本类型   ${(target.scriptType ?? 'unknown').toUpperCase()}`,
    `当前余额   ${btc}`,
    `UTXO       ${balance.utxoCount ?? '未知'}`,
    `数据源     ${coverage.sourceUsed}，检查 ${coverage.pagesScanned} 页 / ${coverage.txsScanned} 笔交易`,
  ];
  if (target.kind === 'outpoint') {
    lines.push(`花费状态   ${target.spent == null ? '未知' : target.spent ? '已花费' : '未花费'}`);
  } else {
    lines.push(`收款复用   ${balance.addressReusedReceive == null ? '未知' : balance.addressReusedReceive ? '是' : '否'}`);
  }
  if (exposure.exposedPubkeys.length) lines.push('', '公开公钥', ...exposure.exposedPubkeys.map(key => `  ${key}`));
  if (exposure.evidenceTxs.length) lines.push('', '证据交易', ...exposure.evidenceTxs.map(tx =>
    `  ${tx.txid} · 输入 ${tx.vin} · ${tx.confirmed ? '已确认' : '未确认'}`));
  if (coverage.caveats.length) lines.push('', ...coverage.caveats.map(caveat => `• ${caveat}`));
  lines.push('', exposure.bip360Impact, ...report.hygieneGuide.map(guidance => `• ${guidance}`));
  console.log(lines.join('\n'));
}

async function main() {
  if (args.length === 1 && ['--help', '-h'].includes(args[0])) {
    console.log(USAGE);
    return;
  }
  let target;
  let source = 'mempool';
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === '--json') continue;
    if (arg === '--source') {
      source = args[++i];
      if (!Object.hasOwn(ESPLORA_SOURCES, source)) return fail('INVALID_ARGUMENTS', USAGE, 2);
    } else if (!arg.startsWith('-') && target === undefined) {
      target = arg;
    } else {
      return fail('INVALID_ARGUMENTS', USAGE, 2);
    }
  }
  if (!target) return fail('INVALID_ARGUMENTS', USAGE, 2);
  const report = await inspectBitcoinTarget(target, { source });
  if (!report.ok) return fail(report.errorCode, report.message, 1);
  if (json) console.log(JSON.stringify(report, null, 2));
  else printReport(report);
  if (report.verdict === 'insufficient_evidence' && report.coverage.truncated) process.exitCode = 1;
}

function fail(errorCode, message, exitCode) {
  if (json) console.log(JSON.stringify({ ok: false, errorCode, message }));
  else console.error(message);
  process.exitCode = exitCode;
}

main().catch(() => fail('INSPECTION_FAILED', '检查失败，请稍后重试。', 1));
