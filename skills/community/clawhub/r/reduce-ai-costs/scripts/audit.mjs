import { readFile, writeFile, lstat } from 'node:fs/promises';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { scan } from './scan.mjs';
import { benchmarkOffer, compare, validateUsage } from './compare.mjs';
import { insights } from './insights.mjs';
import { render } from './report.mjs';

const source = 'https://api.cheaperinference.com/public/models';
const help = `Reduce AI Costs   |   local audit, one anonymous catalog GET
  reduce-ai-costs [--root DIR] [--usage FILE|-] [--catalog FILE] [--json] [--html FILE]
  install --agent NAME            Install the skill in a project or use --global
  estimate --model ID --spend USD Estimate a range for one model at list prices
  save [--usage FILE]             Preview only cost-reducing changes, use save --help
  --version                       Print the installed CLI version
  --demo                          Offline sample with illustrative rates
  --scan-only                     No network or billing imports
  --no-discover                   Skip automatic export discovery
  --usage-template                Print detected models as a fillable JSON template
  --share-html FILE               Save a report without code paths or model names
  --model-map FILE                Resolve dynamic IDs using JSON {"ENV_NAME":"model-id"}
  --format NAME                   auto, openai, anthropic, openrouter, langfuse or omniroute
  --days N                        Extrapolate N complete days to 30 days
  --sqlite FILE --table TABLE     Read token counts from a local table with Node 22.13+
  --connect PROVIDER --scope ID   Read scoped usage with --days from OpenAI, Anthropic, OpenRouter or Langfuse
  benchmark --help                Plan a capped live test (no inference until --live)
  migrate --help                  Preview a reversible patch (no edits until --apply)
  monitor --help                  Check for cost regressions
Use disjoint token counts. See skills/reduce-ai-costs/references/usage.md.`;

async function input(path) {
  if (path !== '-') {
    const stat = await lstat(path);
    if (!stat.isFile() || stat.size > 64 * 1024 * 1024) throw new Error('Expected a regular file up to 64 MiB.');
    return readFile(path, 'utf8');
  }
  let body = '';
  for await (const chunk of process.stdin.setEncoding('utf8')) {
    body += chunk;
    if (body.length > 64 * 1024 * 1024) throw new Error('Input exceeds 64 MiB.');
  }
  return body;
}

async function load(path) {
  const body = await input(path);
  try { return JSON.parse(body); } catch { throw new Error('Invalid JSON input. See --help.'); }
}

async function live() {
  const res = await fetch(source, {
    signal: AbortSignal.timeout(20000), redirect: 'error', credentials: 'omit',
    headers: { accept: 'application/json' },
  });
  if (!res.ok) throw new Error('HTTP ' + res.status);
  try { return { catalog: await res.json(), headers: res.headers }; } catch { throw new Error('Invalid public catalog response.'); }
}

async function usageFor(args, warnings) {
  const days = args.days === undefined ? undefined : Number(args.days);
  if (days !== undefined && (!Number.isSafeInteger(days) || days <= 0))
    throw new Error('--days must be a positive whole number.');
  if (args.sqlite) {
    const { readSqlite } = await import('./sqlite.mjs');
    return { ...await readSqlite(args.sqlite, args.table), days };
  }
  if (args.connect) {
    if (!days) throw new Error('Supply --days when connecting a provider.');
    const { connectUsage } = await import('./connect.mjs');
    return connectUsage(args.connect, days, args.scope);
  }
  if (!args.usage && args['no-discover']) return;
  const { normalizeUsage, discoverUsage } = await import('./imports.mjs');
  let path = args.usage;
  if (!path) {
    const paths = await discoverUsage(args.root);
    if (paths.length > 1) {
      warnings.push('Multiple exports found. Choose one with --usage to avoid double counting. ' + JSON.stringify(paths));
      return;
    }
    if (!paths.length) return;
    path = join(args.root, paths[0]);
    warnings.push('Discovered ' + JSON.stringify(paths[0]) + '. Confirm this export covers the intended app and period.');
  }
  try {
    const data = normalizeUsage(await input(path), { format: args.format || 'auto', days });
    if (days !== undefined) {
      if (data.days !== undefined && days !== data.days) throw new Error('The requested period conflicts with the export.');
      data.days = days;
    }
    return validateUsage(data);
  } catch (error) {
    if (args.usage) throw error;
    warnings.push('Automatic import skipped. ' + error.message);
  }
}

async function readCatalog(path) {
  const { catalog, headers } = path ? { catalog: await load(path) } : await live();
  if (!Array.isArray(catalog?.models) || !catalog.models.length) throw new Error('Invalid catalog.');
  return { catalog, headers, source: path ? 'Local snapshot' : source + ' at ' + new Date().toISOString() };
}

async function main() {
  const argv = process.argv.slice(2);
  if (argv[0] === 'estimate') {
    const { estimate } = await import('./estimate.mjs');
    return estimate(argv.slice(1), readCatalog);
  }
  const saving = argv[0] === 'save';
  if (saving) argv.shift();
  const options = { root: { type: 'string', default: '.' } };
  for (const k of ['usage','catalog','html','share-html','model-map','format','days','sqlite','table','connect','scope'])
    options[k] = { type: 'string' };
  for (const k of ['scan-only','usage-template','json','no-discover','help']) options[k] = { type: 'boolean' };
  if (saving) {
    for (const key of ['scan-only', 'usage-template', 'html', 'share-html', 'model-map']) delete options[key];
    options.model = { type: 'string' };
    options.file = { type: 'string' };
    options.apply = { type: 'boolean' };
  }
  const { values: args } = parseArgs(saving ? { options, args: argv } : { options });
  const save = saving ? await import('./save.mjs') : null;
  if (args.help) return console.log(save ? save.saveHelp : help);
  if (save) save.validateSave(args);
  const explicit = [args.usage, args.sqlite, args.connect].filter(Boolean).length;
  if (explicit > 1 || Boolean(args.table) !== Boolean(args.sqlite) || Boolean(args.scope) !== Boolean(args.connect))
    throw new Error('Select one source with --usage, --sqlite and --table, or --connect and --scope.');
  if ((args['scan-only'] || args['usage-template']) && (explicit || args.catalog || args.html || args['share-html']))
    throw new Error('Inventory and template modes cannot be combined with pricing, usage or HTML options.');
  if (args.html && args['share-html']) throw new Error('Choose --html or --share-html.');
  if ([args.usage, args.catalog, args['model-map']].filter(x => x === '-').length > 1)
    throw new Error('Only one input can come from stdin.');
  const inventory = await scan(args.root, args['model-map'] ? await load(args['model-map']) : {});
  if (args['usage-template']) {
    const ids = new Set(inventory.calls.filter(c => c.model && c.provider !== 'cheaper-inference').map(c => c.model));
    if (!ids.size) throw new Error('No model IDs found. Supply --model-map for dynamic models.');
    return console.log(JSON.stringify({models: [...ids].map(model => ({ model, input: null, output: null }))}, null, 2));
  }
  const usage = args['scan-only'] ? undefined : await usageFor(args, inventory.warnings);
  const suggestions = insights(inventory, usage);
  let result = { ...inventory, insights: suggestions, source: null };
  if (!args['scan-only']) {
    let prices;
    try {
      prices = await readCatalog(args.catalog);
    } catch (err) {
      result.warnings.push('Pricing unavailable. ' + err.message + ' No savings calculated.');
      process.exitCode = 2;
    }
    if (!process.exitCode) {
      result = { ...compare(inventory, prices.catalog, usage), insights: suggestions, source: prices.source };
      result.benchmark = benchmarkOffer(prices.headers, prices.catalog, result.rows);
      if (save) return save.runSave(args, result, prices.catalog, usage, inventory.calls);
      if (process.env.REDUCE_AI_COSTS_DEMO === '1') {
        result.source += ' (illustrative demo only)';
        result.warnings.push('Illustrative rates and usage only.');
      }
      const dest = args.html || args['share-html'];
      if (dest) {
        const { renderHTML } = await import('./html.mjs');
        await writeFile(dest, renderHTML(result, { anonymous: !!args['share-html'] }), { flag: 'wx', mode: 0o600 });
        console.error('Saved local report to ' + JSON.stringify(dest) + '. Review paths and cost data before sharing.');
      }
    }
  }
  console.log(args.json ? JSON.stringify(result, null, 2) : render(result));
}

main().catch(err => {
  console.error(err.message);
  process.exitCode = 1;
});
