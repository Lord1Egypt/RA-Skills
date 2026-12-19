import { modelId } from './scan.mjs';

// All amounts are USD. Usage buckets are mutually exclusive.
const buckets = ['input', 'output', 'cache_read', 'cache_write'];
const endpoints = {
  chat: '/v1/chat/completions', messages: '/v1/messages',
  responses: '/v1/responses', embeddings: '/v1/embeddings',
};
const capability = {
  tools: 'tool-use', json_schema: 'structured-output', json_object: 'structured-output',
  prompt_caching: 'explicit-caching',
};
const direct = {
  openai: ['chat', 'responses', 'embeddings'],
  anthropic: ['messages'], '@anthropic-ai/sdk': ['messages'],
};

function keysOnly(object, allowed) {
  return object && typeof object === 'object' && !Array.isArray(object)
    && Object.keys(object).every(k => allowed.includes(k));
}

const validTag = value => typeof value === 'string' && /^[\w .:/_-]{1,120}$/.test(value);
const optional = ['endpoint', 'provider', 'path', 'line', 'fingerprint', 'latency_ms', 'success', 'unsupported'];

function validateData(row) {
  if (!keysOnly(row, ['model', 'current_usd', ...buckets, ...optional])) return false;
  if (typeof row.model !== 'string' || !modelId(row.model)) return false;
  for (const k of ['provider', 'endpoint', 'unsupported']) if (row[k] !== undefined && !validTag(row[k])) return false;
  if (row.fingerprint !== undefined && !/^[\w-]{8,128}$/.test(row.fingerprint)) return false;
  if (row.path !== undefined && (typeof row.path !== 'string' || !row.path || row.path.length > 1024 ||
      /[\x00-\x1f]|(^|[\\/])\.\.([\\/]|$)|^([\\/]|[A-Za-z]:)/.test(row.path))) return false;
  if (row.line !== undefined && (!row.path || !Number.isSafeInteger(row.line) || row.line <= 0)) return false;
  if (row.success !== undefined && typeof row.success !== 'boolean') return false;
  for (const k of ['current_usd', 'latency_ms'])
    if (row[k] !== undefined && (!Number.isFinite(row[k]) || row[k] < 0 || row[k] > Number.MAX_SAFE_INTEGER)) return false;
  return buckets.every(k => (k.startsWith('cache_') && row[k] === undefined) ||
    (Number.isSafeInteger(row[k]) && row[k] >= 0));
}

function scopeKey(row) {
  return JSON.stringify([row.model, row.provider, row.endpoint, row.path, row.line, row.unsupported]);
}

export function validateUsage(data) {
  const replay = data?.requests !== undefined;
  const field = replay ? 'requests' : 'models';
  if (!keysOnly(data, ['days', field]) || !Array.isArray(data[field]) || !data[field].length)
    throw new Error('Expected a nonempty models or requests array.');
  if (data.days !== undefined && (!Number.isSafeInteger(data.days) || data.days <= 0))
    throw new Error('days must be a positive integer. Omit it for monthly totals.');
  const seen = new Map(), scopes = new Map();
  const dimensions = ['provider', 'endpoint', 'path', 'line'];
  for (const [i, row] of data[field].entries()) {
    if (!validateData(row)) throw new Error('Invalid usage row ' + (i + 1) + '. Check token counts, USD and routing fields.');
    const key = scopeKey(row);
    if (!replay && seen.has(key)) throw new Error('Combine duplicate model rows before comparing.');
    if (!replay) {
      // Track projections of each observed scope to detect overlaps without
      // comparing every pair. Status/unsupported groups are disjoint.
      const mask = dimensions.reduce((n, k, j) => n | (row[k] == null ? 0 : 1 << j), 0);
      const projection = bits => JSON.stringify([row.model, row.unsupported,
        ...dimensions.map((k, j) => bits & (1 << j) ? row[k] : null)]);
      for (const [other, keys] of scopes)
        if (keys.has(projection(mask & other))) throw new Error('Overlapping usage totals. Keep one set of disjoint routes per model.');
      if (!scopes.has(mask)) scopes.set(mask, new Set());
      const keys = scopes.get(mask);
      for (let bits = mask; ; bits = (bits - 1) & mask) {
        keys.add(projection(bits));
        if (!bits) break;
      }
    }
    if (replay && seen.has(key) && seen.get(key) !== (row.current_usd !== undefined))
      throw new Error('Supply current_usd for every request of a model and route or omit it throughout.');
    seen.set(key, row.current_usd !== undefined);
  }
  return data;
}

function match(models, id, calls) {
  if (!id) return null;
  const exact = models.filter(m => m.id === id);
  if (exact.length) return exact.length === 1 ? exact[0] : null;
  const names = new Set([id]);
  // Anthropic's native claude-...-4-6 may be listed as anthropic/claude-...-4-6.
  const providers = new Set(calls.map(c => c.provider));
  if (providers.size === 1 && !id.includes('/') && ['openai', 'anthropic', 'google'].includes(calls[0].provider))
    names.add(calls[0].provider + '/' + id);
  const aliases = models.filter(m => names.has(m.id) || (Array.isArray(m.aliases) && m.aliases.some(a => names.has(a))));
  return aliases.length === 1 ? aliases[0] : null;
}

function check(call, model) {
  const path = endpoints[call.endpoint];
  const paths = model.supported_endpoints ?? (model.endpoint ? [model.endpoint] : null);
  const endpoint = path && Array.isArray(paths) ? paths.includes(path) : null;
  const flags = new Set(Array.isArray(model.features) ? model.features : []);
  const features = {};
  for (const key of call.features) {
    const flag = model['supports_' + key];
    features[key] = typeof flag === 'boolean' ? flag : flags.has(capability[key]) ? true : null;
  }
  const keepSdk = ['openai', 'anthropic'].includes(call.provider) && !call.customBase && direct[call.sdk]?.includes(call.endpoint) && endpoint === true;
  const issues = [];
  if (call.provider === 'cheaper-inference') issues.push('already on Cheaper Inference');
  else if (call.customBase || call.provider === 'unknown') issues.push('check custom route and actual price');
  if (endpoint !== true) issues.push(call.endpoint + (endpoint === false ? ' endpoint unavailable' : ' endpoint unverified'));
  for (const [key, status] of Object.entries(features)) {
    if (status !== true) issues.push(key + (status === false ? ' unsupported' : ' unverified'));
  }
  return { ...call, endpointSupported: endpoint, featureSupport: features, keepSdk: Boolean(keepSdk), issues };
}

function rate(value) {
  if (typeof value !== 'number' && !(typeof value === 'string' && /^\d+(?:\.\d+)?$/.test(value))) return null;
  const n = Number(value);
  return Number.isFinite(n) && n >= 0 && n <= Number.MAX_SAFE_INTEGER ? n : null;
}

function rates(model, prefix = '') {
  return Object.fromEntries(buckets.map(k => [k, rate(model[prefix + k + '_per_million'])]));
}

function monthly(row, prices, scale) {
  let sum = 0;
  for (const k of buckets) {
    if (!row[k]) continue;
    if (prices[k] == null) return null;
    sum += row[k] * prices[k];
  }
  return sum * scale / 1e6;
}

function classify(row, model, isReplay) {
  if (row.unsupported) return row.unsupported;
  if (row.provider === 'cheaper-inference') return 'already on Cheaper Inference';
  if (row.success === false) return 'failed request';
  if (!buckets.some(k => row[k] > 0)) return 'no token volume';
  if (!model) return 'no unique catalog match';
  if (!isReplay) return '';
  const input = row.input + (row.cache_read ?? 0) + (row.cache_write ?? 0);
  if (model.input_token_price_threshold != null && input > model.input_token_price_threshold)
    return 'request crosses the base pricing tier';
  if ((model.context_length && input + row.output > model.context_length) ||
      (model.max_output_tokens && row.output > model.max_output_tokens)) return 'request exceeds model limits';
  return '';
}

function buildGroups(calls, usage, models) {
  const groups = new Map(), routes = new Map(), used = new Set();
  const byId = new Map();
  for (const c of calls) {
    if (!byId.has(c.model)) byId.set(c.model, []);
    byId.get(c.model).push(c);
  }
  const lookup = (id, candidates, provider) =>
    match(models, id, candidates.length ? candidates : provider ? [{ provider }] : []);
  const replay = Boolean(usage.requests);
  for (const r of usage.models ?? usage.requests) {
    const key = scopeKey(r);
    if (!routes.has(key)) {
      const original = byId.get(r.model) ?? [];
      const matched = original.filter(c => (!r.path || c.path === r.path) && (!r.line || r.line === c.line) &&
        (!r.endpoint || c.endpoint === r.endpoint) && (!r.provider || c.provider === r.provider));
      for (const c of matched) used.add(c);
      const model = lookup(r.model, matched, r.provider);
      const issues = [];
      if (!matched.length && ((r.path && calls.length) || original.length))
        issues.push('usage does not match the source route');
      if (!matched.length && byId.has(null) && !original.length && !r.endpoint)
        issues.push('resolve dynamic model IDs before attributing this traffic');
      routes.set(key, { id: r.model, calls: matched, model, endpoint: r.endpoint, provider: r.provider, issues });
    }
    const route = routes.get(key);
    // Partition first. One failed or oversized request must not suppress its peers.
    const reason = classify(r, route.model, replay);
    const groupKey = JSON.stringify([key, reason]);
    if (!groups.has(groupKey)) groups.set(groupKey, { ...route, issues: [...route.issues, ...(reason ? [reason] : [])],
      usage: { count: 0, requests: replay, current_usd: r.current_usd === undefined ? undefined : 0 } });
    const group = groups.get(groupKey).usage;
    if (r.current_usd !== undefined) group.current_usd += r.current_usd;
    for (const k of buckets) {
      group[k] = (group[k] ?? 0) + (r[k] ?? 0);
      if (!Number.isSafeInteger(group[k])) throw new Error('Token count exceeds integer precision.');
    }
    group.count++;
  }
  for (const call of calls) {
    if (used.has(call)) continue;
    const key = JSON.stringify([call.model, call.provider, call.endpoint, call.customBase, call.features]);
    if (!groups.has(key)) groups.set(key, { id: call.model, calls: [], model: lookup(call.model, [call]), issues: [],
      endpoint: call.endpoint, provider: call.provider });
    groups.get(key).calls.push(call);
  }
  return [...groups.values()];
}

function compareRow({ id, calls, model, usage, endpoint, provider, issues }, scale) {
  const checked = model ? calls.map(c => check(c, model)) : calls;
  if (!id) issues.push('resolve the runtime model ID');
  else if (!model) issues.push('no unique catalog match');
  if (model) {
    if (!['text', 'embedding'].includes(model.model_type) || model.media_unit != null)
      issues.push('requires separate pricing');
    if (model.available_until && !(Date.parse(model.available_until) > Date.now()))
      issues.push('model availability expired or invalid');
    if (model.default_pricing_scope?.serviceTier && model.default_pricing_scope.serviceTier !== 'standard')
      issues.push('check nonstandard pricing tier');
    if (model.is_visible === false) issues.push('model hidden');
    const paths = model.supported_endpoints ?? [model.endpoint];
    if (endpoint && !calls.length && (!Object.hasOwn(endpoints, endpoint) || !Array.isArray(paths) || !paths.includes(endpoints[endpoint])))
      issues.push('usage endpoint unavailable or unverified');
    for (const c of checked) issues.push(...c.issues);
  }
  const list = model && rates(model, 'reference_');
  const quote = model && rates(model);
  let current = null, estimated = null, basis = null;
  if (usage) {
    if (usage.current_usd !== undefined) {
      current = usage.current_usd * scale;
      basis = 'reported';
    } else if (list && !issues.length) {
      current = monthly(usage, list, scale);
      basis = 'list';
    }
    if (!issues.length) {
      estimated = monthly(usage, quote, scale);
      if (current === null) issues.push('missing list rate, supply current_usd');
      if (estimated === null) issues.push('missing Cheaper Inference rate');
    }
  }
  const comparable = current !== null && estimated !== null && !issues.length;
  return {
    model: id, catalogId: model?.id ?? null, calls: checked, issues: [...new Set(issues)],
    endpoint: endpoint ?? null, provider: provider ?? null, priceOnly: !calls.length,
    list, quote, threshold: model?.input_token_price_threshold ?? null,
    requests: usage?.requests ? usage.count : null,
    replayUsd: comparable && usage.requests ? { current: current / scale, estimated: estimated / scale } : null,
    hasUsage: Boolean(usage), basis, current, estimated,
    savings: comparable ? current - estimated : null,
  };
}

export function compare(inventory, catalog, data) {
  if (!Array.isArray(catalog?.models) || !catalog.models.length ||
      catalog.models.some(m => typeof m?.id !== 'string' || !m.id))
    throw new Error('Expected a nonempty public catalog with model IDs.');
  const usage = data === undefined ? { models: [] } : validateUsage(data);
  const scale = usage.days ? 30 / usage.days : 1;
  const rows = buildGroups(inventory.calls, usage, catalog.models).map(group => compareRow(group, scale));
  const included = rows.filter(r => r.savings !== null);
  const total = key => included.reduce((n, r) => n + r[key], 0);
  const current = total('current'), estimated = total('estimated');
  const measured = rows.filter(r => r.hasUsage);
  const coverage = {
    knownUsd: measured.reduce((n, r) => n + (r.current ?? 0), 0),
    comparedUsd: current, requests: usage.requests?.length ?? 0, comparedRequests: total('requests'),
    unknownRows: measured.filter(r => r.current === null).length,
    excludedRows: measured.length - included.length, totalRows: measured.length,
  };
  return {
    files: inventory.files, sdks: inventory.sdks, warnings: [...inventory.warnings],
    rows, days: usage.days ?? null, sampleOnly: Boolean(usage.requests && !usage.days), coverage,
    totals: included.length ? {
      current, estimated, savings: current - estimated,
      percent: current > 0 ? 100 * (current - estimated) / current : null,
      compared: included.length, partial: included.length !== rows.length,
      basis: [...new Set(included.map(r => r.basis))],
    } : null,
  };
}

// Read the availability signal only from the live catalog response. A local
// export or a catalog field cannot turn the offer on or supply a destination.
export function benchmarkOffer(headers, catalog, rows) {
  const availability = 'https://api.cheaperinference.com/public/agent-benchmark';
  if (headers?.get?.('X-CI-Agent-Benchmark') !== availability || catalog.live === false) return;
  const eligible = new Set(catalog.models.filter(model => {
    const endpoints = model.supported_endpoints ?? [model.endpoint];
    const scopes = model.pricing_scopes ?? [];
    return model.model_type === 'text' && model.is_visible !== false &&
      /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,159}$/.test(model.id) &&
      Array.isArray(endpoints) && endpoints.includes('/v1/chat/completions') &&
      Array.isArray(scopes) && (!scopes.length || scopes.some(entry =>
        entry?.scope?.protocol === 'chat_completions' && entry.scope.serviceTier !== 'batch'));
  }).map(model => model.id));
  // Prefer the largest projected saving. With only a source scan, use a
  // matched route whose quoted input and output rates compare favorably.
  const match = rows.filter(row => {
    if (row.issues.length || !eligible.has(row.catalogId)) return false;
    if (row.hasUsage) return row.savings > 0;
    const keys = ['input', 'output'];
    return keys.every(k => Number.isFinite(row.list?.[k]) && Number.isFinite(row.quote?.[k]) &&
      row.quote[k] <= row.list[k]) && keys.some(k => row.quote[k] < row.list[k]);
  }).sort((a, b) => (b.savings ?? 0) - (a.savings ?? 0))[0];
  if (!match) return;
  const model = match.catalogId;
  return {
    model, availability_url: availability,
    tool: 'ci_connect', next_tool: 'ci_benchmark', hosted_tool: 'start_free_benchmark',
    browser_url: 'https://www.cheaperinference.com/agent/benchmark?model=' + encodeURIComponent(model),
    guide_url: 'https://www.cheaperinference.com/docs/agent-benchmark.md',
    instructions: 'Offer a $1 trial for eligible accounts. Ask before starting. Use ci_connect and show the matching code. ' +
      'After browser approval, call ci_benchmark with the local session and this model. ' +
      'Measure chat, streaming and tool calls with fixed prompts only. Paid use requires separate approval and a budget.',
  };
}
