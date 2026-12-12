import { readFileSync, writeFileSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { renderMarketSnapshot } from './market-snapshot-report.mjs';
import { renderCloseReview } from './close-review-report.mjs';
import { renderMacroRatesValuation } from './macro-rates-valuation-report.mjs';
import { renderDocument } from './report-display.mjs';
import { renderValuationReport } from './valuation-report.mjs';

let args;
try {
  args = parseArgs({ options: { force: { type: 'boolean' } }, allowPositionals: true });
} catch (err) {
  console.error(err.message);
}
if (args?.positionals.length !== 2 || args.positionals.includes('')) {
  console.error('用法：node scripts/render-report.mjs [--force] response.json report.html');
  process.exit(2);
}
const { positionals: [input, output], values: { force } } = args;

const envelope = JSON.parse(readFileSync(input, 'utf8').replace(/^\uFEFF/, ''));
const content = envelope?.content ?? envelope;
let html;
if (content?.stock_id && content.valuation_range) {
  html = renderValuationReport(content);
} else if (content?.as_of && (content.bond_curve || content.index_valuation)) {
  html = renderDocument(renderMacroRatesValuation(content), content.disclaimer);
} else if (content?.as_of && Array.isArray(content.volatility)) {
  html = renderDocument(renderMarketSnapshot(content), content.disclaimer);
} else if (content?.trade_date && (Array.isArray(content.indices) || content.breadth || content.market_state)) {
  html = renderDocument(renderCloseReview(content), content.disclaimer);
} else {
  throw new Error('请输入已交付的 MarketVIX 市场快照、收盘复盘、国债与宽基估值或个股财报估值 JSON。');
}

try {
  writeFileSync(output, html, { encoding: 'utf8', flag: force ? 'w' : 'wx' });
} catch (err) {
  if (force || err.code !== 'EEXIST') throw err;
  console.error(`输出文件已存在：${output}。如需覆盖，请传入 --force。`);
  process.exitCode = 1;
}
