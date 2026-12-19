import { randomBytes } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { compare } from './compare.mjs';

const help = `reduce-ai-costs benchmark --provider openai|anthropic --model ID --max-usd USD
                          [--runs N] [--tools] [--live]
Preflight only by default. Sends one anonymous GET for public prices.
--live sends N pairs of billable streaming requests with synthetic arithmetic prompts.
Uses OPENAI_API_KEY or ANTHROPIC_API_KEY and CHEAPER_INFERENCE_API_KEY.
--runs 1 to 10 pairs (default 3). --tools validates a mock function instead of text.
--max-usd is a combined local budget check, up to 1 USD. Use provider caps for a hard limit.
See references/benchmark.md for approval, credits, price assumptions and results.`;

const ciHost = 'https://api.cheaperinference.com';
const inputReserve = 2048, outputCap = 128;
const providers = {
  openai: { path: '/v1/chat/completions', env: 'OPENAI_API_KEY', endpoint: 'chat', protocol: 'chat_completions' },
  anthropic: { path: '/v1/messages', env: 'ANTHROPIC_API_KEY', endpoint: 'messages', protocol: 'messages' },
};

function options(args) {
  const names = args.filter(a => a.startsWith('--')).map(a => a.split('=')[0]);
  if (new Set(names).size !== names.length) throw new Error('Specify each benchmark option only once.');
  let flags;
  try {
    const string = { type: 'string' }, boolean = { type: 'boolean' };
    flags = parseArgs({ args, options: {
      provider: string, model: string, 'max-usd': string, runs: string, tools: boolean, live: boolean,
    } }).values;
  } catch { throw new Error('Invalid benchmark options. Use benchmark --help.'); }
  const { provider, model, runs = '3', 'max-usd': limit } = flags;
  const prefix = provider === 'openai' ? /^(?:gpt-|o[134](?:-|$))/ : /^claude-/;
  if (!Object.hasOwn(providers, provider) || !model || !prefix.test(model) ||
      !/^[a-z0-9.-]{1,100}$/.test(model) || !/^(?:[1-9]|10)$/.test(runs) ||
      !/^(?:0\.\d{1,6}|1(?:\.0{1,6})?)$/.test(limit) || Number(limit) <= 0)
    throw new Error('Specify the native provider and model, 1 to 10 runs and --max-usd between 0.000001 and 1.');
  return { ...providers[provider], provider, model, runs: Number(runs), tools: !!flags.tools,
    live: !!flags.live, budget: Math.round(Number(limit) * 1e6) };
}

const money = n => (typeof n === 'number' || (typeof n === 'string' && /^\d+(\.\d+)?$/.test(n)))
  && Number.isFinite(Number(n)) && Number(n) >= 0 ? Number(n) : null;

async function plan(opts) {
  let catalog;
  try {
    const res = await fetch(ciHost + '/public/models', {
      credentials: 'omit', redirect: 'error', signal: AbortSignal.timeout(20000),
    });
    if (res.ok) catalog = await res.json();
  } catch { /* Never include unchecked upstream text or request headers in CLI errors. */ }
  if (!Array.isArray(catalog?.models) || !catalog.models.length)
    throw new Error('Public pricing unavailable. No inference attempted.');
  const call = { model: opts.model, provider: opts.provider, sdk: opts.provider, endpoint: opts.endpoint,
    features: opts.tools ? ['streaming', 'tools'] : ['streaming'] };
  const [row] = compare({ calls: [call], warnings: [], files: 0, sdks: [call.sdk] }, catalog).rows;
  if (row.issues.length || ![opts.model, opts.provider + '/' + opts.model].includes(row.catalogId))
    throw new Error('Cannot verify this exact model, endpoint and features for the live benchmark.');
  const model = catalog.models.find(m => m.id === row.catalogId);
  if (model.model_type !== 'text') throw new Error('Live benchmark requires a text model.');
  const all = [row.quote, row.list];
  if (all.some(r => !r?.input || !r.output) || model.input_token_price_threshold != null &&
      model.input_token_price_threshold < inputReserve || model.max_output_tokens != null &&
      model.max_output_tokens < outputCap || model.context_length != null && model.context_length < inputReserve + outputCap)
    throw new Error('Incomplete base pricing or insufficient model limits. No inference attempted.');

  // Reserve at the higher of list and advertised rates, including any reported
  // token premiums. Public base fields are USD/M. Scoped tiers use USD/token.
  const inputs = all.flatMap(r => [r.input, r.cache_read ?? 0, r.cache_write ?? 0]);
  const outputs = all.map(r => r.output);
  for (const q of model.pricing_scopes ?? []) {
    if (q.scope?.protocol !== opts.protocol || q.scope.serviceTier !== 'standard') continue;
    for (const tier of [...(q.tiers ?? []), ...(q.makerTiers ?? [])]) {
      if (tier.minContext > inputReserve) continue;
      for (const [k, v] of Object.entries(tier.rates ?? {})) {
        if (['input_tokens', 'cache_read_tokens', 'cache_write_5m_tokens'].includes(k)) inputs.push((money(v) ?? Infinity) * 1e6);
        if (['output_tokens', 'reasoning_tokens'].includes(k)) outputs.push((money(v) ?? Infinity) * 1e6);
      }
    }
  }
  const reserve = Math.ceil(inputReserve * Math.max(...inputs) + outputCap * Math.max(...outputs));
  if (!(reserve > 0) || reserve * opts.runs * 2 > opts.budget)
    throw new Error('Planned pairs exceed --max-usd at the reserved rates. Reduce --runs or skip the test.');
  return { reserve, row };
}

function prompt(opts, round) {
  const a = 17 + round, b = 25;
  const action = opts.tools ? 'Call submit once with the integer answer.' : 'Reply only with the integer.';
  // A new synthetic label each pair avoids testing repeated exact-cache hits.
  const content = 'Case ' + randomBytes(6).toString('hex') + '. What is ' + a + ' + ' + b + '? ' + action;
  const schema = { type: 'object', properties: { answer: { type: 'integer' } }, required: ['answer'], additionalProperties: false };
  const fn = { name: 'submit', description: 'Record the sum.' };
  const body = { stream: true, messages: [{ role: 'user', content }] };
  if (opts.provider === 'openai') {
    body.max_completion_tokens = outputCap;
    body.stream_options = { include_usage: true };
    if (opts.tools) {
      body.tools = [{ type: 'function', function: { ...fn, parameters: schema } }];
      body.tool_choice = { type: 'function', function: { name: fn.name } };
    }
  } else {
    body.max_tokens = outputCap;
    if (opts.tools) {
      body.tools = [{ ...fn, input_schema: schema }];
      body.tool_choice = { type: 'tool', name: fn.name };
    }
  }
  return { body, expected: a + b };
}

// Parse SSE records, not network chunks. Credentials and raw output never
// leave this function's caller as part of the benchmark report.
async function* frames(body) {
  const decoder = new TextDecoder();
  let pending = '', bytes = 0;
  for await (const chunk of body) {
    bytes += chunk.byteLength;
    if (bytes > 1024 * 1024) throw new Error();
    pending += decoder.decode(chunk, { stream: true });
    const events = pending.split(/\r?\n\r?\n/);
    pending = events.pop();
    for (const event of events) {
      const data = event.split(/\r?\n/).filter(s => s.startsWith('data:')).map(s => s.slice(5).trimStart()).join('\n');
      if (!data) continue;
      if (data === '[DONE]') { yield { done: true }; return; }
      yield JSON.parse(data);
    }
  }
}

function counts(usage, anthropic) {
  const read = anthropic ? usage.cache_read_input_tokens ?? 0 : usage.prompt_tokens_details?.cached_tokens ?? 0;
  const write = anthropic ? usage.cache_creation_input_tokens ?? 0 : usage.prompt_tokens_details?.cache_write_tokens ?? 0;
  const input = anthropic ? usage.input_tokens : usage.prompt_tokens - read - write;
  const output = anthropic ? usage.output_tokens : usage.completion_tokens;
  const result = { input, output, cache_read: read, cache_write: write };
  return Object.values(result).every(n => Number.isSafeInteger(n) && n >= 0) && input + read + write > 0 ? result : null;
}

function estimate(tokens, rates) {
  if (!tokens) return null;
  let cost = 0;
  for (const [k, n] of Object.entries(tokens)) {
    if (n && rates[k] == null) return null;
    cost += n * (rates[k] ?? 0);
  }
  return cost / 1e6;
}

async function request(opts, ci, sample, key, row) {
  const anthropic = opts.provider === 'anthropic';
  const host = ci ? ciHost : anthropic ? 'https://api.anthropic.com' : 'https://api.openai.com';
  const headers = { 'content-type': 'application/json', accept: 'text/event-stream' };
  if (anthropic) {
    headers['x-api-key'] = key;
    headers['anthropic-version'] = '2023-06-01';
  } else headers.authorization = 'Bearer ' + key;
  if (ci) {
    headers['x-ci-model-lock'] = '1';
    if (!anthropic) headers['x-ci-stream-receipt'] = '1';
  }
  const model = ci ? row.catalogId : opts.model;
  const start = performance.now();
  const res = await fetch(host + opts.path, {
    method: 'POST', headers, body: JSON.stringify({ model, ...sample.body }),
    credentials: 'omit', redirect: 'error', signal: AbortSignal.timeout(30000),
  });
  if (!res.ok) {
    await res.body?.cancel();
    return { ok: false, error: 'HTTP ' + res.status };
  }
  let first = null, done = false, text = '', name = '', args = '', toolBlocks = 0;
  let finish, receipt;
  const usage = {};
  for await (const frame of frames(res.body)) {
    if (frame.error || frame.type === 'error') throw new Error();
    if (frame.done && !anthropic || anthropic && frame.type === 'message_stop') { done = true; break; }
    if (ci && frame.type === 'response.cheaper_inference.receipt') receipt = frame.cheaper_inference;
    Object.assign(usage, frame.message?.usage, frame.usage);
    if (anthropic) {
      if (frame.content_block?.type === 'tool_use') {
        toolBlocks++;
        name = frame.content_block.name;
      }
      text += frame.delta?.text ?? '';
      args += frame.delta?.partial_json ?? '';
      finish ??= frame.delta?.stop_reason;
    } else {
      const choice = frame.choices?.[0];
      text += choice?.delta?.content ?? '';
      for (const tc of choice?.delta?.tool_calls ?? []) {
        toolBlocks = Math.max(toolBlocks, tc.index + 1);
        name += tc.function?.name ?? '';
        args += tc.function?.arguments ?? '';
      }
      finish ??= choice?.finish_reason;
    }
    if (text || args || name) first ??= Math.round(performance.now() - start);
  }
  const latencyMs = Math.round(performance.now() - start);
  if (!done || !finish || receipt && (!receipt.complete || receipt.model_lock?.enforced !== true ||
      receipt.requested_model !== model || receipt.served_model !== model)) throw new Error();
  const bill = receipt?.billing;
  const billedUsd = bill?.currency === 'USD' && ['settled', 'cached'].includes(bill.status)
    && bill.basis === 'ledger' ? money(bill.billed_cost_usd) : null;
  const tokens = counts(usage, anthropic);
  if (receipt && bill?.status !== 'settled' && bill?.status !== 'cached') throw new Error();
  let valid = text.trim() === String(sample.expected) && toolBlocks === 0 && ['stop', 'end_turn'].includes(finish);
  if (opts.tools) {
    valid = false;
    try {
      const input = JSON.parse(args);
      valid = ['tool_use', 'tool_calls'].includes(finish) && toolBlocks === 1 && name === 'submit'
        && Object.keys(input).length === 1 && input.answer === sample.expected;
    } catch { /* Malformed arguments fail the check. Never dispatch a tool. */ }
  }
  return { ok: true, valid, ttftMs: first, latencyMs, tokens, billedUsd,
    estimatedUsd: estimate(tokens, ci ? row.quote : row.list), responseCacheHit: bill?.status === 'cached' };
}

function median(all) {
  const values = all.filter(n => n != null).sort((a, b) => a - b);
  const n = values.length;
  return n ? (values[Math.floor(n / 2)] + values[Math.floor((n - 1) / 2)]) / 2 : null;
}

function summary(samples) {
  const success = samples.filter(s => s.ok);
  const fresh = success.filter(s => !s.responseCacheHit && !s.tokens?.cache_read);
  const timed = fresh.filter(s => s.ttftMs !== null);
  const total = key => samples.length && samples.every(s => s[key] != null)
    ? samples.reduce((sum, s) => sum + s[key], 0) : null;
  return { attempted: samples.length, successful: success.length, valid: success.filter(s => s.valid).length,
    successRate: samples.length ? success.length / samples.length : null, timingSamples: fresh.length,
    medianOutputTokensPerSecond: median(fresh.filter(s => s.tokens && s.latencyMs > 0)
      .map(s => s.tokens.output * 1000 / s.latencyMs)),
    ttftSamples: timed.length, medianTtftMs: median(timed.map(s => s.ttftMs)), medianLatencyMs: median(fresh.map(s => s.latencyMs)),
    billedUsd: total('billedUsd'), estimatedUsd: total('estimatedUsd'), samples };
}

export async function runBenchmark(argv) {
  if (argv.includes('--help')) return console.log(help);
  const opts = options(argv);
  const { reserve, row } = await plan(opts);
  const report = { live: opts.live, provider: opts.provider, model: opts.model, catalogId: row.catalogId,
    endpoint: opts.path, check: opts.tools ? 'mock tool arguments' : 'integer answer', calls: 2 * opts.runs,
    budgetUsd: opts.budget / 1e6, reservedUsd: 2 * opts.runs * reserve / 1e6,
    inputReserve, outputCap, pricesAt: new Date().toISOString(),
    note: 'Local admission estimate only. Use provider limits for a hard cap. Null costs are unknown.' };
  if (!opts.live) return console.log(JSON.stringify(report, null, 2));

  const a = process.env[opts.env], b = process.env.CHEAPER_INFERENCE_API_KEY;
  if (!a || !b || a === b || /^(ci_|ir_)/.test(a) || /^sk-/.test(b) ||
      (opts.provider === 'openai' && /^sk-ant-/.test(a)) ||
      [a, b].some(k => /[^!-~]/.test(k))) throw new Error('Set distinct ' + opts.env + ' and CHEAPER_INFERENCE_API_KEY credentials.');
  const original = [], candidate = [];
  let remaining = opts.budget;
  pairs: for (let i = 0; i < opts.runs; i++) {
    const sample = prompt(opts, i);
    for (const ci of i % 2 ? [true, false] : [false, true]) {
      if (remaining < reserve) { report.stopped = 'Local budget exhausted'; break pairs; }
      remaining -= reserve; // Retain the full reservation even after a failed request.
      const result = await request(opts, ci, sample, ci ? b : a, row)
        .catch(() => ({ ok: false, error: 'Network failure, timeout, invalid stream or model lock failure' }));
      (ci ? candidate : original).push(result);
      if (!result.ok) { report.stopped = 'Request failed. Check both providers for possible charges.'; break pairs; }
      const t = result.tokens;
      if (!t || t.input + t.cache_read + t.cache_write > inputReserve || t.output > outputCap ||
          (result.billedUsd ?? result.estimatedUsd ?? Infinity) > reserve / 1e6) {
        report.stopped = 'Missing usage or cost, or reserve exceeded. Reconcile charges before retrying.';
        break pairs;
      }
    }
  }
  report.original = summary(original);
  report.cheaperInference = summary(candidate);
  report.pairsCompleted = Math.min(report.original.successful, report.cheaperInference.successful);
  report.estimatedSavingsUsd = !report.stopped && report.original.valid === opts.runs &&
    report.cheaperInference.valid === opts.runs && report.original.estimatedUsd != null &&
    report.cheaperInference.estimatedUsd != null ? report.original.estimatedUsd - report.cheaperInference.estimatedUsd : null;
  console.log(JSON.stringify(report, null, 2));
  if (report.stopped) process.exitCode = 2;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  runBenchmark(process.argv.slice(2)).catch(err => { console.error(err.message); process.exitCode = 1; });
}
