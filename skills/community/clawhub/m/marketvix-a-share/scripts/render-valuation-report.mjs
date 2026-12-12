import { readFileSync, writeFileSync } from 'node:fs';
import { parseArgs } from 'node:util';

import { renderValuationReport } from './valuation-report.mjs';

let args;
try {
  args = parseArgs({ options: { force: { type: 'boolean' } }, allowPositionals: true });
} catch (err) {
  console.error(err.message);
}
if (args?.positionals.length !== 2 || args.positionals.includes('')) {
  console.error('用法：node scripts/render-valuation-report.mjs [--force] response.json report.html');
  process.exit(2);
}
const { positionals: [input, output], values: { force } } = args;

const response = JSON.parse(readFileSync(input, 'utf8').replace(/^\uFEFF/, ''));
const html = renderValuationReport(response.content ?? response);
try {
  writeFileSync(output, html, { encoding: 'utf8', flag: force ? 'w' : 'wx' });
} catch (err) {
  if (force || err.code !== 'EEXIST') throw err;
  console.error(`输出文件已存在：${output}。如需覆盖，请传入 --force。`);
  process.exitCode = 1;
}
