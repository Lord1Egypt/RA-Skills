import { modelId } from './scan.mjs';

// Keep the parser usable offline in the browser. Every diagnostic is fixed text:
// a SyntaxError from JSON.parse can contain snippets of prompts or credentials.
const importFormats = ['auto', 'openai', 'anthropic', 'openrouter', 'langfuse', 'omniroute'];
const importLimit = 200000;
const isRecord = x => x !== null && typeof x === 'object' && !Array.isArray(x);
const hasValue = x => x !== undefined && x !== null && x !== '';
const invalidImport = msg => { throw new Error('Invalid usage. ' + msg); };
const parseField = name => name.trim().replace(/([a-z0-9])([A-Z])/g, '$1_$2').toLowerCase()
  .replace(/[^\w]+/g, '_').replace(/^_+|_+$/g, '');

function importFields(raw) {
  if (typeof raw === 'string') {
    try { raw = JSON.parse(raw); } catch { invalidImport('Malformed JSON in usage details.'); }
  }
  if (!isRecord(raw)) invalidImport('Expected a usage record.');
  const row = Object.create(null);
  for (const [key, value] of Object.entries(raw)) {
    const k = parseField(key);
    if (Object.hasOwn(row, k)) invalidImport('Ambiguous field names.');
    row[k] = value;
  }
  return row;
}

// Strict CSV, including escaped quotes, CRLF and quoted multiline fields.
// Invalid widths must fail before reading any numeric column by position.
function importCsv(text) {
  const rows = [];
  let headers, pos = 0;
  while (pos < text.length) {
    const cells = [];
    if (text[pos] === '\n' || text[pos] === '\r') { pos++; continue; }
    for (;;) {
      let field = '';
      if (text[pos] === '"') {
        pos++;
        for (;;) {
          const end = text.indexOf('"', pos);
          if (end < 0) invalidImport('Unclosed CSV quote.');
          field += text.slice(pos, end);
          pos = end + 1;
          if (text[pos] !== '"') break;
          field += '"';
          pos++;
        }
        if (pos < text.length && !',\r\n'.includes(text[pos])) invalidImport('Invalid CSV quoting.');
      } else {
        const start = pos;
        while (pos < text.length && !',\r\n'.includes(text[pos])) {
          if (text[pos] === '"') invalidImport('Invalid CSV quoting.');
          pos++;
        }
        field = text.slice(start, pos);
      }
      cells.push(field.trim());
      if (cells.length > 512) invalidImport('Too many CSV columns.');
      if (text[pos++] !== ',') break;
    }
    if (!headers) {
      headers = cells.map(parseField);
      if (headers.includes('') || new Set(headers).size !== headers.length)
        invalidImport('CSV needs distinct, nonempty headers.');
    } else {
      if (cells.length !== headers.length) invalidImport('Incorrect CSV width on record ' + (rows.length + 1) + '.');
      rows.push(Object.fromEntries(headers.map((name, i) => [name, cells[i]])));
      if (rows.length > importLimit) invalidImport('Split the file into smaller periods.');
    }
  }
  return rows;
}

function parseExport(text) {
  if (typeof text !== 'string' || !text.trim()) invalidImport('The file is empty.');
  if (text.length > 64 * 1024 * 1024) invalidImport('Split the file into smaller periods.');
  text = text.trim();
  if (!text.startsWith('{') && !text.startsWith('[')) return { data: importCsv(text), shape: 'csv' };
  try { return { data: JSON.parse(text), shape: 'json' }; }
  catch {
    try {
      return { data: text.split(/\r?\n/).filter(line => line.trim()).map(line => JSON.parse(line)), shape: 'jsonl' };
    } catch { invalidImport('Malformed JSON or JSONL.'); }
  }
}

function importNumber(value, token = false) {
  const syntax = token ? /^\d+$/ : /^(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;
  if (typeof value === 'string' && syntax.test(value)) value = Number(value);
  if (!Number.isFinite(value) || value < 0 || value > Number.MAX_SAFE_INTEGER || (token && !Number.isSafeInteger(value)))
    invalidImport(token ? 'Use nonnegative whole token counts.' : 'Invalid cost or timing value.');
  return value;
}

// Different field names may repeat the same metric. Never sum aliases.
function importMetric(token, ...values) {
  const parsed = values.filter(hasValue).map(v => importNumber(v, token));
  if (new Set(parsed).size > 1) invalidImport('Conflicting totals or duplicate token buckets.');
  return parsed[0];
}
const tokenMetric = (...values) => importMetric(true, ...values);
const importFlag = value => value === true || value === 1 || /^(true|yes|1)$/i.test(value);
const importFalse = value => value === false || value === 0 || /^(false|no|0)$/i.test(value);

function importRows(data) {
  if (data?.has_more || data?.hasMore || data?.next_page || data?.nextPage)
    invalidImport('Incomplete page. Combine all pages of records for the period first.');
  // Embedding responses carry vectors under data. Only the outer usage is billable.
  if (data?.object === 'list' && data.model && data.usage && data.data?.[0]?.object === 'embedding')
    return { rows: [{ ...data, endpoint: 'embeddings' }], rollup: false };
  const sources = ['data', 'results', 'observations', 'logs', 'history', 'records', 'rows', 'generations']
    .filter(k => Array.isArray(data?.[k]));
  if (sources.length > 1) invalidImport('Choose one set of usage records.');
  const rows = Array.isArray(data) ? data : sources.length ? data[sources[0]] :
    isRecord(data?.data) && data.data.model ? [data.data] : [data];
  if (rows.some(r => Array.isArray(r?.results))) {
    if (rows.some(r => !Array.isArray(r?.results))) invalidImport('Mixed bucket and request records.');
    return { rows: rows.flatMap(r => r.results), rollup: true };
  }
  return { rows, rollup: sources[0] === 'results' };
}

function importDetails(row) {
  if (hasValue(row.usage_details)) return importFields(row.usage_details);
  if (hasValue(row.provided_usage_details)) return importFields(row.provided_usage_details);
  if (isRecord(row.usage) || (typeof row.usage === 'string' && row.usage.trim().startsWith('{')))
    return importFields(row.usage);
  if (isRecord(row.tokens)) return importFields(row.tokens);
  return row;
}

function importSource(r, u, format) {
  if (format !== 'auto') return format;
  if (r.usage_details || r.provided_usage_details || r.type === 'GENERATION' || r.type === 'EMBEDDING' || r.observation_id || r.calculated_total_cost !== undefined)
    return 'langfuse';
  if (r.model_permaslug || r.tokens_prompt !== undefined || r.native_tokens_prompt !== undefined ||
      u.is_byok !== undefined || u.cost_details?.upstream_inference_cost !== undefined || r.provider === 'openrouter' ||
      (hasValue(u.cost) && r.model?.includes?.('/') && (r.provider || r.id?.startsWith?.('gen-'))))
    return 'openrouter';
  if (r.tokens_in !== undefined || r.tokens_out !== undefined || r.combo_id !== undefined || r.cached_input_tokens_complete !== undefined || isRecord(r.tokens) ||
      r.provider === 'omniroute' || (r.provider && r.prompt_tokens !== undefined && (r.latency_ms !== undefined || r.cost_usd !== undefined || r.duration_ms !== undefined)))
    return 'omniroute';
  if (r.type === 'message' || r.provider === 'anthropic' || u.cache_creation !== undefined ||
      u.uncached_input_tokens !== undefined || u.cache_creation_input_tokens !== undefined ||
      u.cache_read_input_tokens !== undefined || /^claude-/.test(r.model)) return 'anthropic';
  if (r.object?.startsWith?.('organization.usage.') || ['response', 'chat.completion', 'list'].includes(r.object) ||
      r.provider === 'openai' || u.input_uncached_tokens !== undefined || u.input_cached_tokens !== undefined || u.input_tokens_details || u.prompt_tokens_details)
    return 'openai';
  return 'flat';
}

function importEndpoint(row) {
  const key = row.endpoint ?? row.endpoint_type ?? row.object ?? row.type;
  if (typeof key !== 'string') return;
  const endpoint = key.replace(/^\/?(?:api\/)?v1\//, '').toLowerCase();
  if (['chat', 'chat/completions', 'chat.completion', 'chat.completion.chunk'].includes(endpoint)) return 'chat';
  if (['response', 'responses'].includes(endpoint)) return 'responses';
  if (['message', 'messages'].includes(endpoint)) return 'messages';
  if (['embedding', 'embeddings', 'organization.usage.embeddings.result'].includes(endpoint)) return 'embeddings';
  if (endpoint === 'generatecontent') return 'generateContent';
}

function importCounts(row, u, source, endpoint) {
  const lang = source === 'langfuse';
  const native = hasValue(u.native_tokens_prompt) || hasValue(u.native_tokens_completion);
  const details = importFields(u.input_tokens_details || u.prompt_tokens_details || {});
  const outputDetails = importFields(u.output_tokens_details || u.completion_tokens_details || {});
  const creation = importFields(u.cache_creation || {});
  const read = tokenMetric(u.cache_read, u.cache_read_tokens, u.input_cache_read_tokens, u.cache_read_input_tokens, u.cached_tokens,
    u.cached_input_tokens, u.input_cached_tokens, u.tokens_cached, u.tokens_cache_read, u.native_tokens_cached,
    u.input_tokens_details_cached_tokens, u.prompt_tokens_details_cached_tokens, details.cached_tokens) ?? 0;
  const short = tokenMetric(creation.ephemeral_5m_input_tokens, u.cache_creation_ephemeral_5m_input_tokens,
    u.cache_creation_5m_input_tokens, u.ephemeral_5m_input_tokens, u.input_cache_write_30m_tokens);
  const long = tokenMetric(creation.ephemeral_1h_input_tokens, u.cache_creation_ephemeral_1h_input_tokens,
    u.cache_creation_1h_input_tokens, u.ephemeral_1h_input_tokens, u.input_cache_write_12h_tokens);
  const split = short !== undefined || long !== undefined ? (short ?? 0) + (long ?? 0) : undefined;
  const write = tokenMetric(u.cache_write, u.cache_write_tokens, u.cache_creation_tokens, u.cache_creation_input_tokens, u.cache_write_input_tokens,
    u.input_cache_write_tokens, u.tokens_cache_creation, u.tokens_cache_write, u.native_tokens_cache_write, details.cache_write_tokens, split) ?? 0;
  const explicitInput = hasValue(u.input_tokens) || hasValue(u.prompt_tokens) || hasValue(u.tokens_prompt) ||
    hasValue(u.tokens_in) || hasValue(u.uncached_input_tokens) || hasValue(u.input_uncached_tokens) || hasValue(u.n_context_tokens) || native;
  // Raw responses can contain actual prompt/output content under "input" and "output".
  const flat = !explicitInput && hasValue(u.input);
  let input = native ? tokenMetric(u.native_tokens_prompt) :
    tokenMetric(u.input_tokens, u.prompt_tokens, u.tokens_in, u.tokens_prompt, u.n_context_tokens, flat ? u.input : undefined);
  let output = native ? tokenMetric(u.native_tokens_completion) :
    tokenMetric(u.output_tokens, u.completion_tokens, u.tokens_out, u.tokens_completion, u.n_generated_tokens, flat ? u.output : undefined);
  const exclusive = source === 'anthropic' || lang || flat || hasValue(u.uncached_input_tokens);
  if (!exclusive && source === 'flat' && (read || write)) invalidImport('Ambiguous cache buckets. Set the provider format or supply disjoint counts.');
  if (input !== undefined && !exclusive) input -= read + write;
  input = tokenMetric(input, u.input_uncached_tokens, u.uncached_input_tokens);
  if (endpoint === 'embeddings' && output === undefined) output = 0;
  if (input === undefined || output === undefined) invalidImport('Need separate input and output token counts by model. A bill alone is insufficient.');
  // Langfuse usageDetails are mutually exclusive. Native provider output already includes reasoning.
  const reasoning = tokenMetric(u.output_reasoning_tokens, u.reasoning_tokens, u.output_reasoning,
    u.tokens_reasoning, outputDetails.reasoning_tokens) ?? 0;
  if (lang) output += reasoning;
  else if (!native && reasoning > output) invalidImport('Reasoning tokens exceed completion tokens.');
  const total = importNumber(input + output + read + write, true);
  if (!native) tokenMetric(total, u.total_tokens, lang && u !== row ? u.total : undefined);
  const counts = { input, output };
  if (read) counts.cache_read = read;
  if (write) counts.cache_write = write;
  if (long || tokenMetric(u.tokens_cache_write_1h)) counts.unsupported = 'extended cache pricing';
  if ([u.input_audio_tokens, u.output_audio_tokens, u.input_image_tokens, u.output_image_tokens, u.input_cached_audio_tokens,
    u.input_cached_image_tokens, details.audio_tokens, details.video_tokens, details.image_tokens, outputDetails.audio_tokens,
    outputDetails.image_tokens, u.num_media_prompt, u.num_media_completion].some(v => hasValue(v) && importNumber(v)))
    counts.unsupported = 'media pricing';
  if (lang && u !== row) {
    for (const [k, value] of Object.entries(u)) {
      if (!/^(?:input|output|total|(?:input|output|total|prompt|completion|reasoning|output_reasoning|input_cached|cache_read_input|cache_creation_input|cache_write_input|input_cache_write|cache_read|cache_write|cached)_tokens|output_reasoning|cache_read|cache_write|unit)$/.test(k)
          && hasValue(value) && value !== 0) counts.unsupported = 'additional usage buckets';
    }
  }
  return counts;
}

function importCost(row, u, source) {
  if (row.currency && !/^usd$/i.test(row.currency)) invalidImport('Only token costs in USD are supported.');
  const explicit = [row.current_usd, row.billed_usd, row.token_cost_usd];
  if (source === 'langfuse') {
    const provided = importFields(row.provided_cost_details || {});
    return importMetric(false, ...explicit, row.provided_total_cost, provided.total);
  }
  // Router list-price estimates may represent free subscriptions or local traffic.
  if (source === 'omniroute') return importMetric(false, ...explicit);
  if (source === 'openrouter') {
    return importMetric(false, ...explicit, row.cost_total, row.total_cost, row.cost_usd, u.cost,
      u === row && !isRecord(row.usage) ? row.usage : undefined);
  }
  return importMetric(false, ...explicit, row.cost_usd, row.total_cost_usd, row.amount_usd);
}

function importCaveats(row, u, result) {
  const tier = row.service_tier ?? u.service_tier;
  if (typeof row.object === 'string' && row.object.startsWith('organization.usage.') &&
      !['organization.usage.completions.result', 'organization.usage.embeddings.result'].includes(row.object))
    return 'unsupported usage category';
  if ((hasValue(row.batch) && !importFalse(row.batch)) || tier === 'batch' || row.batch_id)
    return 'batch pricing';
  if ((tier && !/^(?:default|standard|auto)$/i.test(tier)) || (u.speed && u.speed !== 'standard'))
    return 'nonstandard service tier';
  if (row.completion_window && row.completion_window !== 'unlabeled') return 'scheduled completion pricing';
  if (row.context_window && row.context_window !== '0-200k') return 'nonstandard context pricing';
  const geo = row.inference_geo ?? u.inference_geo;
  if (geo && !['global', 'not_available'].includes(geo)) return 'regional pricing';
  if (row.unsupported) return 'unverified pricing';
  if (importFlag(u.is_byok) || importFlag(row.is_byok) || (hasValue(row.byok_usage_inference) && importNumber(row.byok_usage_inference)))
    return 'BYOK pricing';
  if ([row.cost_web_search, row.cost_file_processing, row.num_search_results, row.web_search_requests,
    u.server_tool_use?.web_search_requests, u.server_tool_use?.web_fetch_requests, u.server_tool_use?.code_execution_requests,
    u.server_tool_use?.web_search_calls, u.server_tool_use?.web_fetch_calls].some(v => hasValue(v) && importNumber(v)))
    return 'hosted tool charges';
  if (u.multi_turn_usage || u.total_usage || u.run_usage) return 'multi-turn billing';
  if (importFalse(row.cached_input_tokens_complete) || importFalse(row.cache_complete) || (hasValue(row.cost_cache) && Number(row.cost_cache) !== 0 &&
        !result.cache_read && !result.cache_write)) return 'incomplete cache breakdown';
  if (hasValue(row.endpoint) && !result.endpoint) return 'unverified endpoint';
  return result.unsupported;
}

function importMetadata(r, result, source) {
  // Never trust arbitrary provider or endpoint labels from logs as printable text.
  const provider = source === 'openrouter' ? source : r.provider && typeof r.provider === 'string' ? r.provider.toLowerCase() :
    ['openai', 'anthropic', 'omniroute'].includes(source) ? source : undefined;
  if (provider) result.provider = ['openai', 'anthropic', 'openrouter', 'omniroute', 'google',
    'cheaper-inference'].includes(provider) ? provider : 'unknown';
  const path = r.source_path ?? r.callsite_path ?? r.path;
  if (typeof path === 'string' && /^(?!.*(?:^|\/)\.\.\/)[\w@./-]{1,512}\.(?:[cm]?[jt]sx?|py)$/i.test(path)
      && !path.startsWith('/') && !path.includes('//') && !/(?:sk-|ci_live_|ci_test_|AIza|gh[pousr]_|AKIA|eyJ)/.test(path)) {
    result.path = path;
    const line = r.source_line ?? r.callsite_line ?? r.line;
    if (hasValue(line)) result.line = importNumber(line, true);
  }
}

function importTiming(r, result, source) {
  const latency = importMetric(false, r.latency_ms, r.duration_ms, r.response_time_ms);
  if (latency !== undefined) result.latency_ms = latency;
  else if (source === 'langfuse' && hasValue(r.latency)) result.latency_ms = importNumber(r.latency) * 1000;
  const status = r.status_code ?? r.status;
  if (hasValue(r.success)) {
    if (!importFlag(r.success) && !importFalse(r.success)) invalidImport('Invalid success field.');
    result.success = importFlag(r.success);
  } else if (/^\d{3}$/.test(status)) result.success = Number(status) >= 200 && Number(status) < 300;
  else if (/^(?:success|ok|completed)$/i.test(status)) result.success = true;
  else if (/^(?:error|failed|failure|timeout|incomplete|rate_limited|cancelled|canceled)$/i.test(status) ||
           r.level === 'ERROR' || importFlag(r.cancelled)) result.success = false;
  if (hasValue(r.fingerprint)) {
    if (typeof r.fingerprint !== 'string' || !/^[a-f\d]{16,128}$/i.test(r.fingerprint))
      invalidImport('Use a hexadecimal digest for fingerprint.');
    result.fingerprint = r.fingerprint;
  }
}

function importRecord(raw, format, rollup, shape) {
  const outer = importFields(raw);
  const r = isRecord(outer.response?.body) && outer.response.body.usage ? importFields(outer.response.body) :
    isRecord(outer.message) && outer.message.usage ? importFields(outer.message) : outer;
  const u = importDetails(r), source = importSource(r, u, format);
  const model = r.model || r.model_permaslug || r.model_name || r.model_id || r.snapshot_id || r.provided_model_name;
  if (typeof model !== 'string' || !modelId(model)) invalidImport('Missing or invalid model ID. Group usage by model.');
  const endpoint = importEndpoint(r);
  const result = { model, ...importCounts(r, u, source, endpoint) };
  if (endpoint) result.endpoint = endpoint;
  importMetadata(r, result, source);
  const usd = importCost(r, u, source);
  if (usd !== undefined) result.current_usd = usd;
  const unsupported = outer.response?.body?.usage ? 'batch pricing' : importCaveats(r, u, result);
  if (unsupported) result.unsupported = unsupported;
  const aggregate = rollup || r.num_model_requests !== undefined || r.n_requests !== undefined ||
    hasValue(r.request_count) || hasValue(r.requests) || hasValue(r.uncached_input_tokens) ||
    hasValue(r.input_uncached_tokens) || hasValue(r.start_time_iso) || r.object?.startsWith?.('organization.usage.');
  const trace = u !== r || source === 'langfuse' || source === 'omniroute' || shape === 'jsonl' ||
    r.request_id || r.generation_id || r.timestamp || r.status_code || r.native_tokens_prompt !== undefined || r.tokens_prompt !== undefined ||
    hasValue(r.latency_ms) || hasValue(r.duration_ms) || hasValue(r.status) || hasValue(r.success) || r.fingerprint;
  const request = !aggregate && Boolean(trace);
  if (request) importTiming(r, result, source);
  if (!result.input && !result.output && !result.cache_read && !result.cache_write && result.success !== false)
    invalidImport('No token volume. Use token-bearing rows only.');
  return { result, request, id: r.generation_id || r.request_id || r.observation_id || r.id };
}

function mergeImport(rows) {
  const totals = new Map();
  for (const row of rows) {
    const key = JSON.stringify([row.model, row.provider, row.endpoint, row.path, row.line, row.unsupported]);
    const prior = totals.get(key);
    if (!prior) { totals.set(key, row); continue; }
    if ((row.current_usd === undefined) !== (prior.current_usd === undefined))
      invalidImport('Incomplete USD coverage. Provide cost for every row per route or omit it throughout.');
    for (const k of ['input', 'output', 'cache_read', 'cache_write', 'current_usd']) {
      if (row[k] !== undefined) prior[k] = importNumber((prior[k] ?? 0) + row[k], k !== 'current_usd');
    }
  }
  return [...totals.values()];
}

// Call validateUsage on this result before comparison. In particular, preserve
// strict canonical envelopes as supplied, without dropping unexpected fields.
export function normalizeUsage(text, { days, format = 'auto' } = {}) {
  if (!importFormats.includes(format)) invalidImport('Unknown import format.');
  const { data, shape } = parseExport(text);
  if (isRecord(data) && data.days !== undefined) {
    if (days !== undefined && days !== data.days) invalidImport('Conflicting usage periods.');
    days = data.days;
  }
  if (days !== undefined && (!Number.isSafeInteger(days) || days < 1)) invalidImport('Give a positive integer number of days.');
  const period = days === undefined ? {} : { days };
  // The OmniRoute analytics response contains multiple overlapping breakdowns.
  // Read only the model table and never add the dashboard summary to its rows.
  const analytics = Array.isArray(data?.models) && data.models.length && data.models.every(m =>
    isRecord(m) && (m.inputTokens !== undefined || m.promptTokens !== undefined) && !('input' in m) &&
    (format === 'omniroute' || m.cachedInputTokensComplete !== undefined));
  if (isRecord(data) && !analytics && ('models' in data || Array.isArray(data.requests))) {
    if (data.models?.length > importLimit || data.requests?.length > importLimit)
      invalidImport('Split the file into smaller periods.');
    return { ...data, ...period };
  }
  const { rows, rollup } = importRows(analytics ? { results: data.models } : data);
  if (!rows.length || rows.length > importLimit) invalidImport('Expected 1 to 200000 usage records.');
  const ids = new Set();
  let requests;
  const parsed = rows.map((raw, i) => {
    let row;
    try { row = importRecord(raw, analytics ? 'omniroute' : format, rollup, shape); }
    catch (e) {
      if (e.message?.startsWith('Invalid usage.')) throw new Error(e.message + ' Record ' + (i + 1) + '.');
      invalidImport('Cannot interpret record ' + (i + 1) + '.');
    }
    if (requests !== undefined && requests !== row.request) invalidImport('Keep request logs and period totals in separate files.');
    requests = row.request;
    if (requests && row.id) {
      if (ids.has(row.id)) invalidImport('Duplicate request identifier. Use one final usage record per request.');
      ids.add(row.id);
    }
    return row.result;
  });
  return requests ? { requests: parsed, ...period } : { models: mergeImport(parsed), ...period };
}

// Discovery lists names only. Do not open an arbitrary log, follow directory
// links or search recursively through home directories and dependencies.
export async function discoverUsage(root) {
  const { readdir, lstat } = await import('node:fs/promises');
  const { join, resolve } = await import('node:path');
  const allow = /^(?:(?:openai|anthropic|openrouter|omniroute|langfuse|llm|ai)[-_ ])?(?:usage(?:[-_ ](?:report|export|history|completions|messages|embeddings))?|activity|completions[-_ ]usage|embeddings[-_ ]usage|messages[-_ ]usage|generations|observations|call[-_ ]logs|request[-_ ]logs|token[-_ ]usage)(?:[-_ ]\d{4}[-_]?\d{2}(?:[-_]?\d{2})?(?:[-_ ](?:to[-_ ])?\d{4}[-_]?\d{2}(?:[-_]?\d{2})?)?)?\.(?:jsonl?|csv)$/i;
  const paths = [];
  root = resolve(root);
  if (!(await lstat(root)).isDirectory()) throw new Error('Choose a project directory without symlinks.');
  for (const dir of ['', 'exports', 'billing', 'usage', 'logs', 'data']) {
    try {
      const folder = join(root, dir);
      if (!(await lstat(folder)).isDirectory()) continue;
      for (const item of await readdir(folder, { withFileTypes: true })) {
        if (!item.isFile() || !allow.test(item.name)) continue;
        if (/^(?:activity|generations|observations|call[-_ ]logs|request[-_ ]logs)/i.test(item.name)) continue;
        paths.push(join(dir, item.name));
      }
    } catch (error) {
      if (!dir || !['ENOENT', 'EACCES', 'EPERM', 'ENOTDIR'].includes(error.code)) throw error;
    }
  }
  return paths.sort();
}
