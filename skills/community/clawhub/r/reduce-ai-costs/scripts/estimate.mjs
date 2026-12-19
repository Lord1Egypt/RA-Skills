import { compare } from './compare.mjs';
import { modelId } from './scan.mjs';

// Unknown token mix. The total price ratio is a weighted average of the
// input/output ratios, weighted by spend at the original list rates.
export function estimateRange(row, spend = 1000) {
  if (row.issues.length || !row.list || !row.quote || !Number.isFinite(spend) || spend <= 0) return null;
  const buckets = row.endpoint === 'embeddings' ? ['input'] : ['input', 'output'];
  const ratios = buckets.map(k => row.list[k] > 0 && Number.isFinite(row.quote[k]) ? row.quote[k] / row.list[k] : NaN);
  if (!ratios.every(Number.isFinite)) return null;
  const minCost = spend * Math.min(...ratios), maxCost = spend * Math.max(...ratios);
  if (![minCost, maxCost].every(Number.isFinite)) return null;
  const usd = n => Number(n.toFixed(6));
  return { spend, minCost: usd(minCost), maxCost: usd(maxCost),
    minSavings: usd(spend - maxCost), maxSavings: usd(spend - minCost) };
}

const money = n => Number(n.toFixed(2)).toLocaleString('en-US', { style: 'currency', currency: 'USD',
  minimumFractionDigits: Number.isInteger(Number(n.toFixed(2))) ? 0 : 2, maximumFractionDigits: 2 });
const range = (low, high) => money(low) === money(high) ? money(low) : money(low) + ' to ' + money(high);

export function describeRange({ minSavings, maxSavings }) {
  if (maxSavings === 0 && minSavings === 0) return 'No difference';
  if (minSavings >= 0) return range(minSavings, maxSavings) + ' less';
  if (maxSavings <= 0) return range(-maxSavings, -minSavings) + ' more';
  return 'From ' + money(-minSavings) + ' more to ' + money(maxSavings) + ' less, depending on token mix';
}

export const estimateHelp = `reduce-ai-costs estimate --model ID --spend USD [--catalog FILE] [--json]
Estimate a monthly range without a billing export. No source scan or account access.
Use the amount one model would cost at standard list rates for ordinary text tokens.
For actual discounts, cached traffic or negotiated contracts, run an audit with --usage FILE.`;

export async function estimate(argv, readCatalog) {
  const { parseArgs } = await import('node:util');
  const string = { type: 'string' }, bool = { type: 'boolean' };
  const { values: args } = parseArgs({ args: argv, options: {
    model: string, spend: string, catalog: string, json: bool, help: bool,
  } });
  if (args.help) return console.log(estimateHelp);
  if (!modelId(args.model) || !/^\d{1,12}(?:\.\d{1,6})?$/.test(args.spend) || !(Number(args.spend) > 0))
    throw new Error('Provide one --model ID and a positive --spend USD at reference list rates.');
  const { catalog, source } = await readCatalog(args.catalog);
  // Resolve using exactly the same ID and visibility rules as an audit.
  // Probe one input token for rate availability. Never report probe usage.
  const [row] = compare({ files: 0, calls: [], warnings: [], sdks: [] }, catalog,
    { models: [{ model: args.model, input: 1, output: 0 }] }).rows;
  const quote = estimateRange(row, Number(args.spend));
  if (!quote) throw new Error('No verified input and output rates for that model. Use --usage FILE to compare billed traffic.');
  const note = 'Scenario only. Assumes ordinary uncached text tokens at reference list prices. Excludes account discounts and special tiers. No compatibility check.';
  const result = { model: args.model, catalogId: row.catalogId, monthlyUsd: quote, priceOnly: true, source, note };
  if (args.json) return console.log(JSON.stringify(result, null, 2));
  console.log([
    args.model + '   ·   ' + describeRange(quote) + ' per month',
    'Monthly list spend  ' + money(quote.spend),
    'Cheaper Inference  ' + range(quote.minCost, quote.maxCost),
    note, source, 'For an application audit run reduce-ai-costs in your project directory.',
  ].join('\n'));
}
