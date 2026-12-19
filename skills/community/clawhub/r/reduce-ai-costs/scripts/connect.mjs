import { normalizeUsage } from './imports.mjs';
import { modelId } from './scan.mjs';

// Explicit, scoped usage reads only. No SDK base URL overrides or account mutations.
const day = 86400000;
const maxBytes = 16 * 1024 * 1024;
const invalid = () => { throw new Error('Incomplete or unexpected usage report. Try a smaller period or a local usage export.'); };

function credential(name) {
  const key = process.env[name];
  if (!key || /\s/.test(key)) throw new Error('Set ' + name + ' for this process or use a local usage export.');
  return key;
}

function configure(provider, days, scope) {
  if (!['openai', 'anthropic'].includes(provider)) throw new Error('Choose --connect openai, anthropic, openrouter or langfuse.');
  if (!Number.isSafeInteger(days) || days < 1 || days > 90) throw new Error('Choose --days from 1 to 90.');
  const openai = provider === 'openai';
  if (typeof scope !== 'string' || !(openai ? /^proj_[\w-]{1,120}$/ : /^wrkspc_[\w-]{1,120}$/).test(scope))
    throw new Error(openai ? 'Provide one OpenAI project ID with --scope proj_...'
      : 'Provide one Anthropic workspace ID with --scope wrkspc_...');
  const key = credential(openai ? 'OPENAI_ADMIN_KEY' : 'ANTHROPIC_ADMIN_KEY');
  const end = Math.floor(Date.now() / day) * day, start = end - days * day;
  const url = new URL(openai ? 'https://api.openai.com/v1/organization/usage/completions'
    : 'https://api.anthropic.com/v1/organizations/usage_report/messages');
  const query = url.searchParams;
  query.set('bucket_width', '1d');
  query.set('limit', '31');
  if (openai) {
    query.set('start_time', String(start / 1000));
    query.set('end_time', String(end / 1000));
    query.set('project_ids', scope);
    for (const k of ['model', 'project_id', 'batch', 'service_tier', 'completion_window']) query.append('group_by', k);
  } else {
    query.set('starting_at', new Date(start).toISOString());
    query.set('ending_at', new Date(end).toISOString());
    query.set('workspace_ids[]', scope);
    for (const k of ['model', 'workspace_id', 'service_tier', 'speed', 'context_window', 'inference_geo'])
      query.append('group_by[]', k);
  }
  const headers = openai ? { Authorization: 'Bearer ' + key }
    : { 'x-api-key': key, 'anthropic-version': '2026-10-21' };
  return { url, headers, openai, start, end };
}

async function readPage(url, headers, signal, budget) {
  let response;
  try {
    response = await fetch(url.href, { method: 'GET', headers, credentials: 'omit', redirect: 'error', signal });
  } catch {
    throw new Error('Usage service unreachable. Check connectivity or use a local export.');
  }
  if (!response.ok) throw new Error('Usage request failed (HTTP ' + response.status + '). Check read access or use a local export.');
  // Bound decompressed bytes across all pages. Never echo a response body.
  try {
    const chunks = [];
    for await (const chunk of response.body) {
      budget.left -= chunk.length;
      if (budget.left < 0) invalid();
      chunks.push(chunk);
    }
    return JSON.parse(Buffer.concat(chunks).toString('utf8'));
  } catch { invalid(); }
}

function checkRow(r, openai, scope) {
  if (!r || (openai ? r.project_id : r.workspace_id) !== scope || typeof r.model !== 'string' ||
      !r.service_tier || typeof r.service_tier !== 'string') invalid();
  if (openai) {
    if (typeof r.batch !== 'boolean' || !Number.isSafeInteger(r.input_tokens) ||
        !Number.isSafeInteger(r.input_cached_tokens)) invalid();
    if (r.completion_window != null && r.completion_window !== 'unlabeled')
      throw new Error('Scheduled completions require separate pricing. Use an export for standard traffic.');
    if (r.input_cache_write_tokens > 0 && r.input_cache_write_30m_tokens == null && r.input_cache_write_12h_tokens == null)
      throw new Error('Missing cache-write duration. Supply usage with cache durations.');
  } else {
    if (!Number.isSafeInteger(r.uncached_input_tokens) || !Number.isSafeInteger(r.cache_read_input_tokens)
        || !Number.isSafeInteger(r.cache_creation?.ephemeral_5m_input_tokens)
        || !Number.isSafeInteger(r.cache_creation?.ephemeral_1h_input_tokens)) invalid();
    if (!['global', 'not_available', null].includes(r.inference_geo) || r.context_window !== '0-200k')
      throw new Error('Regional or long-context traffic requires separate pricing. Use an export for standard traffic.');
  }
}

async function openRouterUsage(days, scope) {
  if (!Number.isSafeInteger(days) || days < 1 || days > 30) throw new Error('Choose --days from 1 to 30 for OpenRouter.');
  if (typeof scope !== 'string' || !/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(scope))
    throw new Error('Provide one OpenRouter workspace UUID with --scope.');
  const url = new URL('https://openrouter.ai/api/v1/activity');
  url.searchParams.set('workspace_id', scope.toLowerCase());
  url.searchParams.set('group_by', 'workspace');
  const headers = { Authorization: 'Bearer ' + credential('OPENROUTER_MANAGEMENT_KEY') };
  const signal = AbortSignal.timeout(30000), budget = { left: maxBytes };
  const end = Math.floor(Date.now() / day) * day;
  const dates = Array.from({ length: days }, (_, i) => new Date(end - (i + 1) * day).toISOString().slice(0, 10));
  const seen = new Set(), results = [];
  // Activity supports a single date or the last 30 complete days. Never
  // download dates outside the requested period for a shorter audit.
  for (const date of days === 30 ? [null] : dates) {
    if (date) url.searchParams.set('date', date);
    const page = await readPage(url, headers, signal, budget);
    if (!Array.isArray(page?.data) || page.has_more || page.next_page) invalid();
    for (const r of page.data) {
      if (r?.workspace_id !== scope.toLowerCase() || !(date ? r.date === date : dates.includes(r.date)) ||
          typeof r.endpoint_id !== 'string' || !r.endpoint_id || typeof r.model !== 'string' ||
          ![r.prompt_tokens, r.cached_tokens, r.completion_tokens, r.reasoning_tokens, r.requests]
            .every(n => Number.isSafeInteger(n) && n >= 0) ||
          ![r.usage, r.byok_usage_inference].every(n => Number.isFinite(n) && n >= 0)) invalid();
      const key = JSON.stringify([r.date, r.model, r.endpoint_id]);
      if (seen.has(key)) invalid();
      seen.add(key);
      if (r.cached_tokens > r.prompt_tokens)
        throw new Error('Ambiguous OpenRouter cache replays. Use an export with separate token counts.');
      const { model, prompt_tokens, cached_tokens, completion_tokens, reasoning_tokens, usage, byok_usage_inference } = r;
      results.push({ model, prompt_tokens, cached_tokens, completion_tokens, reasoning_tokens, usage, byok_usage_inference });
    }
  }
  if (!results.length) throw new Error('No model usage for this scope and period.');
  return normalizeUsage(JSON.stringify({ results }), { format: 'openrouter', days });
}

async function langfuseUsage(days, scope) {
  if (!Number.isSafeInteger(days) || days < 1 || days > 90) throw new Error('Choose --days from 1 to 90.');
  const match = typeof scope === 'string' && /^(eu|us|jp):([\w-]{1,120}):(.+)$/.exec(scope);
  if (!match || !modelId(match[3]))
    throw new Error('Use --scope REGION:PROJECT_ID:MODEL_ID with a Langfuse Cloud region (eu, us or jp).');
  const [, region, project, model] = match;
  const hosts = { eu: 'cloud.langfuse.com', us: 'us.cloud.langfuse.com', jp: 'jp.cloud.langfuse.com' };
  const url = new URL('https://' + hosts[region] + '/api/public/v2/observations');
  const headers = { Authorization: 'Bearer ' + credential('LANGFUSE_SECRET_KEY'), 'langfuse-project-id': project };
  const end = Math.floor(Date.now() / day) * day, start = end - days * day;
  // Filter one exact model server-side. Requesting the model field group
  // would also fetch free-form modelParameters, which we do not need.
  url.search = new URLSearchParams({
    fromStartTime: new Date(start).toISOString(), toStartTime: new Date(end).toISOString(),
    fields: 'core,usage', type: 'GENERATION', limit: '1000',
    filter: JSON.stringify([{ type: 'string', column: 'model', operator: '=', value: model }]),
  });
  const signal = AbortSignal.timeout(30000), budget = { left: maxBytes };
  const cursors = new Set(), seen = new Set(), results = [];
  for (let i = 0; i < 10; i++) {
    const page = await readPage(url, headers, signal, budget);
    if (!Array.isArray(page?.data) || page.data.length > 1000 ||
        !page.meta || typeof page.meta !== 'object' || Array.isArray(page.meta)) invalid();
    for (const row of page.data) {
      const time = Date.parse(row?.startTime);
      if (row?.projectId !== project || row.type !== 'GENERATION' || !Number.isFinite(time) || time < start || time >= end ||
          typeof row.id !== 'string' || !row.id || seen.has(row.id) || !row.usageDetails ||
          typeof row.usageDetails !== 'object' || Array.isArray(row.usageDetails) ||
          ['model', 'modelParameters', 'metadata', 'input', 'output', 'prompt'].some(k => k in row)) invalid();
      seen.add(row.id);
      // Langfuse's inferred costDetails are not an invoice. Keep only
      // disjoint token buckets and discard trace IDs and other metadata.
      results.push({ model, usageDetails: row.usageDetails });
    }
    const cursor = page.meta.cursor;
    if (cursor == null) {
      if (!results.length) throw new Error('No model usage for this scope and period.');
      return normalizeUsage(JSON.stringify({ results }), { format: 'langfuse', days });
    }
    if (!cursor || typeof cursor !== 'string' || cursor.length > 2048 || cursors.has(cursor)) invalid();
    cursors.add(cursor);
    url.searchParams.set('cursor', cursor);
  }
  invalid();
}

export async function connectUsage(provider, days, scope) {
  if (provider === 'openrouter') return openRouterUsage(days, scope);
  if (provider === 'langfuse') return langfuseUsage(days, scope);
  const { url, headers, openai, start, end } = configure(provider, days, scope);
  const cursors = new Set(), buckets = new Set(), results = [];
  const signal = AbortSignal.timeout(30000), budget = { left: maxBytes };
  for (let i = 0; i < 10; i++) {
    const page = await readPage(url, headers, signal, budget);
    if (!Array.isArray(page?.data) || typeof page.has_more !== 'boolean') invalid();
    for (const bucket of page.data) {
      if (!Array.isArray(bucket?.results)) invalid();
      const from = openai ? bucket.start_time * 1000 : Date.parse(bucket.starting_at);
      const to = openai ? bucket.end_time * 1000 : Date.parse(bucket.ending_at);
      if (!Number.isFinite(from) || from % day || from < start || to > end || to !== from + day || buckets.has(from)) invalid();
      buckets.add(from);
      for (const row of bucket.results) {
        checkRow(row, openai, scope);
        results.push(row);
      }
    }
    if (!page.has_more) {
      if (page.next_page || buckets.size !== days) invalid();
      if (!results.length) throw new Error('No model usage for this scope and period.');
      // Share cache accounting and exclusions with the file importer. Usage is
      // a token volume, never evidence of actual contracted cost.
      return normalizeUsage(JSON.stringify({ results }), { format: provider, days });
    }
    const cursor = page.next_page;
    if (!cursor || typeof cursor !== 'string' || cursor.length > 2048 || cursors.has(cursor)) invalid();
    cursors.add(cursor);
    url.searchParams.set('page', cursor);
  }
  invalid();
}
