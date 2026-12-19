import { readdir, lstat, readFile } from 'node:fs/promises';
import { join, relative, sep } from 'node:path';

const ignored = /^(?:node_modules|vendor|dist|build|coverage|out|target|venv|env|__pycache__|__tests__|tests?|specs?|docs?|examples?|fixtures?|samples?|mocks?|generated|site-packages)$/i;
const sources = /\.(?:[mc]?[jt]sx?|py)$/i;
const sdkNames = new Set(['openai', 'anthropic', 'google-genai', 'google-generativeai', '@anthropic-ai/sdk',
  '@google/genai', '@google/generative-ai', '@ai-sdk/openai', '@ai-sdk/anthropic', '@ai-sdk/google', 'ai']);
const literal = s => /^['"`]/.test(s) ? s.slice(1, -1) : undefined;

// Preserve strings as single tokens. A prompt or comment that looks like code
// should never count as a call. No imports, eval or project commands.
function tokenize(source, python) {
  const t = [], lines = [], ends = [], stack = [];
  const token = python ? /#[^\n]*|"""|'''|[\w$]+|\S/g : /\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$)|[\w$]+|\S/g;
  let line = 1, last = 0, match;
  while ((match = token.exec(source))) {
    let word = match[0];
    if (word.startsWith(python ? '#' : '//') || word.startsWith('/*')) continue;
    while (last < match.index) if (source[last++] === '\n') line++;
    if (/^['"`]/.test(word)) {
      let j = token.lastIndex;
      while (j < source.length && !source.startsWith(word, j)) j += source[j] === '\\' ? 2 : 1;
      token.lastIndex = j + word.length;
      word = source.slice(match.index, token.lastIndex);
    }
    if (/^[({\[]$/.test(word)) stack.push(t.length);
    if (/^[)}\]]$/.test(word) && stack.length) {
      const open = stack.pop();
      ends[open] = t.length;
      ends[t.length] = open;
    }
    t.push(word);
    lines.push(line);
  }
  return { t, lines, ends };
}

// Only expose plausible model IDs. Never return source snippets, credentials,
// full URLs, or evaluated expressions in the inventory.
export function modelId(value) {
  if (typeof value !== 'string' || !/^\w[\w./:-]{0,149}$/.test(value) || value.includes('//')) return null;
  if (/^(?:sk-|ci_live_|ci_test_|AIza|gh[pousr]_|AKIA|eyJ)|[a-zA-Z0-9]{32}/.test(value)) return null;
  return value;
}

function route(value) {
  let host;
  try { host = new URL(value).hostname; } catch { return 'unknown'; }
  return new Map([
    ['api.openai.com', 'openai'], ['api.anthropic.com', 'anthropic'],
    ['generativelanguage.googleapis.com', 'google'], ['openrouter.ai', 'openrouter'],
    ['api.cheaperinference.com', 'cheaper-inference'], ['cheaperinference.com', 'cheaper-inference'],
  ]).get(host) || 'unknown';
}

const hosted = /^(?:web_search(?:_preview)?|web_fetch|file_search|code_interpreter|code_execution|image_generation|computer(?:_use)?(?:_preview)?|mcp|tool_search)(?:[_-]\d[\d-]*)?$/;

function classifyTools(t, ends, start, fields, found) {
  // A literal array can still contain spread values or provider-specific tools.
  if (t[start] === '[' && ends[start]) {
    for (let i = start + 1; i < ends[start]; i++) {
      if (t[i] === ',') continue;
      if (t[i] !== '{' || !ends[i]) {
        found.add('dynamic_tools');
        if (ends[i] > i) i = ends[i];
        continue;
      }
      const tool = fields(i);
      const type = literal(t[tool.get('type')]);
      if (hosted.test(type)) found.add('hosted_tools');
      else if (type !== 'function' && !(tool.has('input_schema') && tool.has('name') && !tool.has('type')))
        found.add('dynamic_tools');
      if (tool.has('...')) found.add('dynamic_tools');
      i = ends[i];
    }
  } else if (t[start] === '{') {
    const spec = fields(start);
    for (const i of spec.values()) {
      if (t[i+2] === 'tools' && /^(?:webSearch(?:Preview)?|fileSearch|codeInterpreter|imageGeneration)$/.test(t[i+4]))
        found.add('hosted_tools');
      else if (t[i] !== 'tool' || t[i+1] !== '(') found.add('dynamic_tools');
    }
  } else found.add('dynamic_tools');
}

function features(t, fields, start, end, method, ends, readFields) {
  const found = new Set();
  const has = (...keys) => keys.some(k => fields.has(k) && !['false', 'False', 'null', 'None'].includes(t[fields.get(k)]));
  if (/stream/i.test(method) || has('stream')) found.add('streaming');
  if (has('tools', 'tool_choice', 'functions', 'function_call')) found.add('tools');
  if (has('tools')) classifyTools(t, ends, fields.get('tools'), readFields, found);
  if (has('functions') && t[fields.get('functions')] !== '[') found.add('dynamic_tools');
  if (has('service_tier', 'serviceTier', 'zdr', 'region', 'extra_body')) found.add('pricing_options');
  if (fields.has('...') || (!fields.size && start + 1 < end)) found.add('dynamic_options');
  if (has('reasoning', 'reasoning_effort', 'thinking', 'thinkingConfig')) found.add('reasoning');
  if (has('previous_response_id')) found.add('previous_response_id');
  if (has('output_schema', 'response_schema', 'responseSchema') || /parse|Object$/.test(method)) found.add('json_schema');
  for (let j = start; j < end; j++) {
    const key = literal(t[j]) ?? t[j];
    if (t[j + 1] !== ':' && t[j + 1] !== '=') continue;
    const type = key === 'type' && literal(t[j + 2]);
    if (type === 'json_schema' || type === 'json_object') found.add(type);
    if (['image', 'image_url', 'input_image'].includes(type) || key === 'image_url') found.add('vision');
    if (key === 'cache_control') found.add('prompt_caching');
  }
  if (has('response_format') && !found.has('json_object')) found.add('json_schema');
  return [...found].sort();
}

function inspect(source, path, sdks, calls, modelMap) {
  const python = path.endsWith('.py');
  const { t, lines, ends } = tokenize(source, python);
  const sourceLines = source.split('\n');
  const imports = new Set(), constants = new Map(), clients = new Map(), models = new Map();
  const configs = new Map(), modelVars = new Map(), aliases = new Map();
  const anthropic = python ? 'anthropic' : '@anthropic-ai/sdk';
  const google = python ? 'google-genai' : '@google/genai';
  const legacyGoogle = python ? 'google-generativeai' : '@google/generative-ai';

  // Local signals for cost review. Keep counts and flags, never prompt text.
  function integer(options, ...names) {
    for (const name of names) {
      const index = options.get(name);
      if (/^\d{1,9}$/.test(t[index]) && boundary(index)) return Number(t[index]);
    }
  }
  function inLoop(i) {
    const indent = line => sourceLines[line - 1].search(/\S/);
    for (let j = i - 1; j >= 0 && i - j < 300; j--) {
      if (!python && ['map','forEach'].includes(t[j]) && t[j - 1] === '.' && ends[j + 1] > i) return true;
      if (t[j] !== 'for' && t[j] !== 'while') continue;
      if (python) {
        if (lines[j] < lines[i] && sourceLines.slice(lines[j], lines[i]).every(line =>
          !line.trim() || line.search(/\S/) > indent(lines[j]))) return true;
      } else {
        const body = ends[j + 1] + 1;
        if (t[body] === '{' && ends[body] > i && body < i) return true;
      }
    }
    return false;
  }
  function hints(i, params, client) {
    const h = {};
    const limit = integer(params, 'max_tokens', 'maxTokens', 'max_output_tokens', 'maxOutputTokens', 'max_completion_tokens');
    const retries = integer(params, 'maxRetries', 'max_retries') ?? client?.retries;
    const steps = integer(params, 'maxSteps', 'max_steps');
    if (limit !== undefined) h.outputLimit = limit;
    if (retries !== undefined) h.retries = retries;
    if (steps) h.steps = steps;
    if (inLoop(i)) h.inLoop = true;
    const message = params.get('messages') ?? params.get('input');
    let prefix = params.get('system') ?? params.get('instructions');
    if (t[message] === '[' && t[message + 1] === '{') {
      const first = fields(message + 1);
      if (['system','developer'].includes(value(first.get('role')))) prefix ??= first.get('content');
    }
    const chars = value(prefix)?.length;
    if (chars >= 1024) h.prefixChars = chars;
    if (/^(?:history|chat_history|conversation_history|chatHistory)$/i.test(t[message])) h.history = true;
    return h;
  }

  // Limit lookup to a simple, complete literal or identifier.
  function value(i) {
    if (t[i] == null || (lines[i] === lines[i + 1] && !/^[,;)}\]]$/.test(t[i + 1]))) return;
    return literal(t[i]) ?? constants.get(t[i]);
  }
  // Read only literal defaults and an explicit, nonsecret model map. Do not
  // read .env files, the host environment, or any imported code.
  function resolve(i) {
    if (i == null) return {};
    const prefix = t.slice(i, i + 6).join('');
    let env, fallback, end;
    if (prefix.startsWith('process.env.') || prefix.startsWith('process.env[') || prefix.startsWith('os.environ[')) {
      env = t[i + 3] === '.' ? t[i + 4] : literal(t[i + 4]);
      end = i + (t[i + 3] === '.' ? 4 : 5);
    } else if (prefix.startsWith('os.getenv(') || prefix === 'os.environ.get(' || prefix.startsWith('getenv(')) {
      const open = i + (t[i] === 'getenv' ? 1 : t[i+2] === 'environ' ? 5 : 3);
      env = literal(t[open + 1]);
      end = ends[open];
      if (t[open + 2] === ',') fallback = value(open + 3);
    } else {
      let key = t[i];
      if (configs.has(key)) {
        const prop = t[i + 1] === '.' ? t[i + 2] : t[i + 1] === '[' && literal(t[i + 2]);
        const at = configs.get(key).get(prop);
        if (at != null && at < i && (prop === 'model' || /model/i.test(prop))) {
          const last = t[i + 1] === '.' ? i + 2 : i + 3;
          if (boundary(last)) return modelVars.get(key + '.' + prop) ?? {};
        }
      }
      if (boundary(i) && modelVars.has(key)) return modelVars.get(key);
      return { model: modelId(value(i)) };
    }
    if (!envKey(env) || !end) return {};
    const op = t[end + 1] + t[end + 2];
    if (op === '||' || op === '??') fallback = value(end + 3);
    else if (t[end + 1] === 'or') fallback = value(end + 2);
    else if (!boundary(end)) return {};
    if (modelMap.has(env)) return { model: modelMap.get(env), modelSource: 'map', modelEnv: env };
    const model = modelId(fallback);
    return { model, ...(model && { modelSource: 'default' }), modelEnv: env };
  }
  function boundary(i) {
    return lines[i] !== lines[i + 1] || /^[,;)}\]]$/.test(t[i + 1]);
  }
  function fields(open) {
    if (t[open] === '(' && t[open + 1] === '{') open++;
    const result = new Map();
    for (let j = open + 1; j < ends[open]; j++) {
      if (ends[j] > j) { j = ends[j]; continue; }
      if (j !== open + 1 && t[j - 1] !== ',') continue;
      const key = literal(t[j]) ?? t[j];
      if ((key === '.' && t[j + 1] === '.' && t[j + 2] === '.') || (key === '*' && t[j + 1] === '*')) result.set('...', j);
      else if ([':', '='].includes(t[j + 1])) result.set(key, j + 2);
      else if (!python && [',', '}'].includes(t[j + 1])) result.set(key, j);
    }
    return result;
  }

  for (let i = 0; i < t.length; i++) {
    if (['from', 'import', 'require'].includes(t[i])) {
      const j = t[i + 1] === '(' ? i + 2 : i + 1;
      let name = literal(t[j]) ?? (python ? t[j] : undefined);
      if (python && name === 'google' && ['genai', 'generativeai'].includes(t[j + 2])) name = 'google-' + t[j + 2];
      if (sdkNames.has(name)) { imports.add(name); sdks.add(name); }
    }
    if (t[i] === '=' && /^\w+$/.test(t[i - 1]) && t[i + 1] !== '=' &&
        (!python || lines[i - 2] !== lines[i] || t[i - 2] === ';')) {
      const key = t[i - 1];
      const repeated = constants.has(key);
      modelVars.set(key, repeated ? {} : resolve(i + 1));
      constants.set(key, repeated ? undefined : value(i + 1));
      configs.delete(key);
      aliases.delete(key);
      if (!repeated && t[i + 1] === '{' && boundary(ends[i + 1])) {
        const config = fields(i + 1);
        if (!config.has('...')) {
          configs.set(key, config);
          for (const [prop, index] of config) {
            if (/model/i.test(prop)) modelVars.set(key + '.' + prop, resolve(index));
          }
        }
      }
      if (clients.has(t[i+1]) && t[i+2] === '.') {
        let j = i + 3;
        while (t[j+1] === '.' && t[j+2] !== 'bind') j += 2;
        if (boundary(j) || (t[j+2] === 'bind' && t[j+3] === '('))
          aliases.set(key, { chain: t.slice(i + 1, j + 1).join(''), client: clients.get(t[i+1]) });
      }
      const alias = clients.get(t[i + 1]);
      if (alias && (lines[i + 1] !== lines[i + 2] || t[i + 2] === ';')) clients.set(key, alias);
      else clients.delete(key);
    }
    if (t[i] !== '(' || !ends[i]) continue;
    const method = t[i - 1];
    let first = i - 1;
    while (t[first - 1] === '.' && /^[\w$]+$/.test(t[first - 2])) first -= 2;
    const assign = first - (t[first - 1] === 'new' ? 2 : 1);
    const dest = t[assign] === '=' ? t[assign - 1] : undefined;
    const alias = first === i - 1 ? aliases.get(method) : null;
    const chain = alias?.chain ?? t.slice(first, i).join('');
    const name = ['this', 'self'].includes(t[first]) ? t[first + 2] : t[first];
    const client = alias?.client ?? clients.get(name) ?? (t[first - 1] === '.' ? clients.get(first - 2) : undefined);
    let endpoint, sdk, provider, customBase = false, model, modelSource, modelEnv, args = i;

    if (/^(?:Async)?(?:AzureOpenAI|OpenAI|Anthropic)$|^create(?:OpenAI|Anthropic|GoogleGenerativeAI)$|^GoogleGen(?:erative)?AI$/.test(method)
        || /(?:^|\.)genai\.Client$/.test(chain)) {
      provider = /Anthropic/.test(method) ? 'anthropic' : /OpenAI/.test(method) ? 'openai' : 'google';
      sdk = method.startsWith('create') ? '@ai-sdk/' + provider
        : provider === 'google' ? google : provider === 'anthropic' ? anthropic : 'openai';
      const options = fields(i);
      if (method === 'GoogleGenerativeAI') sdk = legacyGoogle;
      const base = options.get('baseURL') ?? options.get('base_url') ?? options.get('azure_endpoint');
      const opaqueConfig = !python && !['{', ')'].includes(t[i + 1]) && method !== 'GoogleGenerativeAI';
      customBase = base !== undefined || method.includes('Azure') || opaqueConfig || options.has('...');
      if (customBase) provider = route(value(base));
      const meta = { provider, sdk, customBase, retries: integer(options, "max_retries", "maxRetries") };
      if (dest) clients.set(dest, meta);
      clients.set(ends[i], meta);
      sdks.add(sdk);
      continue;
    }

    if (method === 'GenerativeModel' || method === 'getGenerativeModel') {
      const key = fields(i).get('model') ?? fields(i).get('model_name') ?? i + 1;
      const meta = { sdk: legacyGoogle, provider: 'google', ...resolve(key), customBase: false };
      if (dest) clients.set(dest, meta);
      clients.set(ends[i], meta);
      sdks.add(legacyGoogle);
      continue;
    }

    const selector = /^(openai|anthropic|google)(?:\.(chat|responses))?$/.exec(chain);
    if (client?.sdk.startsWith('@ai-sdk/') || (selector && imports.has('@ai-sdk/' + selector[1]))) {
      const family = client?.sdk.split('/')[1] ?? selector[1];
      const meta = client ?? { sdk: '@ai-sdk/' + family, provider: family, customBase: false };
      const entry = { ...meta, ...resolve(i + 1),
        endpoint: family === 'anthropic' ? 'messages' : family === 'google' ? 'generateContent'
          : ['chat', 'responses'].includes(method) ? method : 'unknown' };
      if (dest) models.set(dest, entry);
      continue;
    }
    if (/^(?:stream|generate)(?:Text|Object)$/.test(method)) {
      const at = fields(i).get('model');
      const name = t[at], kind = t[at + 1] === '.' ? t[at + 2] : '';
      const meta = models.get(name) ?? clients.get(name);
      if (meta) ({ provider, sdk, customBase, endpoint, model, modelSource, modelEnv } = meta);
      else if (imports.has('@ai-sdk/' + name)) {
        provider = name;
        sdk = '@ai-sdk/' + name;
      } else if (imports.has('ai')) {
        provider = 'unknown';
        sdk = 'ai';
        ({ model, modelSource, modelEnv } = resolve(at));
      } else continue;
      endpoint ??= sdk.endsWith('/anthropic') ? 'messages' : sdk.endsWith('/google') ? 'generateContent'
        : ['chat', 'responses'].includes(kind) ? kind : 'unknown';
      const selectorOpen = at + (kind ? 3 : 1);
      if (model === undefined && t[selectorOpen] === '(') ({ model, modelSource, modelEnv } = resolve(selectorOpen + 1));
    } else if (['fetch', 'post', 'request'].includes(method)) {
      const url = value(i + 1) ?? value(fields(i).get('url'));
      if (!url) continue;
      const match = /\/(chat\/completions|responses|messages|embeddings|completions)(?:[/?#]|$)/.exec(url);
      const gemini = /\/models\/([\w.-]+):(?:streamG|g)enerateContent/.exec(url);
      if (!match && !gemini) continue;
      provider = route(url);
      if (provider === 'unknown' && !url.includes('/v1/')) continue;
      endpoint = gemini ? 'generateContent' : match[1] === 'chat/completions' ? 'chat'
        : match[1] === 'completions' ? 'unknown' : match[1];
      sdk = 'http';
      customBase = !['openai', 'anthropic', 'google'].includes(provider);
      if (gemini) model = modelId(gemini[1]);
      for (let j = i + 1; j < ends[i]; j++) {
        if (t[j] === '{' && fields(j).has('model')) { args = j; break; }
      }
    } else {
      if (/(?:^|\.)chat\.completions\.(create|parse|stream)$/.test(chain)) endpoint = 'chat';
      else if (/(?:^|\.)responses\.(create|parse|stream)$/.test(chain)) endpoint = 'responses';
      else if (/(?:^|\.)embeddings\.create$/.test(chain)) endpoint = 'embeddings';
      else if (/(?:^|\.)messages\.(create|stream)$/.test(chain) &&
               (client || imports.has(anthropic) || /anthropic|claude/i.test(chain) || fields(i).has('model'))) endpoint = 'messages';
      else if (/^generate(?:_content(?:_stream)?|Content(?:Stream)?)$/.test(method)) endpoint = 'generateContent';
      else continue;
      provider = endpoint === 'messages' ? 'anthropic' : endpoint === 'generateContent' ? 'google' : 'openai';
      sdk = provider === 'anthropic' ? anthropic : provider === 'google' ? google : 'openai';
      if (client) ({ provider, sdk, customBase, model, modelSource, modelEnv } = client);
      else if (!imports.has(name) || name !== provider) provider = 'unknown';
    }
    const params = fields(args);
    if (model === undefined) ({ model, modelSource, modelEnv } = resolve(params.get('model')));
    sdks.add(sdk);
    const call = { path, line: lines[i], sdk, provider, model: model ?? null, endpoint, customBase,
      features: features(t, params, args, ends[args], alias ? chain.split('.').pop() : method, ends, fields) };
    const signals = hints(i, params, client);
    if (Object.keys(signals).length) call.hints = signals;
    if (modelEnv) call.modelEnv = modelEnv;
    if (modelSource) call.modelSource = modelSource;
    calls.push(call);
  }
}

const envKey = key => typeof key === 'string' && /^[a-z_]\w*$/i.test(key)
  && !/(?:secret|key|token|pass|credential|authorization|private)/i.test(key);

export async function scan(root, modelMap = {}, { onSource } = {}) {
  if (!modelMap || typeof modelMap !== 'object' || Array.isArray(modelMap))
    throw new Error('Expected a JSON object for the model map.');
  const bindings = new Map(Object.entries(modelMap));
  for (const [key, id] of bindings) {
    if ((!envKey(key) && !/^[^\x00-\x1f:]+:[1-9]\d*$/.test(key)) || !modelId(id))
      throw new Error('Model maps accept only environment names or relative path:line keys and nonsecret model IDs.');
  }
  if (!(await lstat(root)).isDirectory()) throw new Error('Choose a project directory, not a symlink.');
  const calls = [], sdks = new Set(), warnings = [];
  let files = 0, bytes = 0, skipped = 0;
  async function walk(dir) {
    let entries;
    try { entries = await readdir(dir, { withFileTypes: true }); }
    catch (error) {
      if (dir === root) throw error;
      skipped++;
      return;
    }
    for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
      const name = entry.name;
      if (name.startsWith('.') || entry.isSymbolicLink()) continue;
      const file = join(dir, name);
      if (entry.isDirectory()) {
        if (!ignored.test(name)) await walk(file);
        continue;
      }
      if (!entry.isFile() || /(?:^|[.-])(?:spec|test|min|generated|d)\.|^test_|_test\.py$|^(?:secrets?|credentials?)\./i.test(name)) continue;
      const manifest = /^(?:package\.json|requirements\.txt|pyproject\.toml)$/.test(name);
      if (!manifest && !sources.test(name)) continue;
      let source;
      try {
        const info = await lstat(file);
        if (!info.isFile() || info.size > 1024 * 1024 || bytes + info.size > 64 * 1024 * 1024) { skipped++; continue; }
        bytes += info.size;
        source = await readFile(file, 'utf8');
      } catch { skipped++; continue; }
      if (manifest) {
        for (const sdk of sdkNames) {
          if (name === 'package.json' ? source.includes('"' + sdk + '"')
            : ['openai', 'anthropic', 'google-genai', 'google-generativeai'].includes(sdk) &&
              new RegExp('(?:^|[\\s"\'])' + sdk + '(?=[\\s"\'\\[<>=~!]|$)', 'm').test(source)) sdks.add(sdk);
        }
      } else {
        files++;
        const localPath = relative(root, file).split(sep).join('/');
        onSource?.(source, localPath);
        if (/ai|anthropic|claude|generat|stream|completions|responses|messages|embeddings|fetch|post/i.test(source)) {
          inspect(source, localPath, sdks, calls, bindings);
        }
      }
    }
  }
  await walk(root);
  if (skipped) warnings.push(`Skipped ${skipped} unreadable or oversized files or directories (1 MiB per file, 64 MiB total).`);
  const unused = new Set(bindings.keys());
  for (const c of calls) {
    const key = c.path + ':' + c.line;
    if (c.modelEnv) unused.delete(c.modelEnv);
    if (bindings.has(key)) {
      const id = bindings.get(key);
      if (!unused.delete(key) || (c.model && c.modelSource !== 'default' && c.model !== id))
        throw new Error('Ambiguous model map. Check for conflicting IDs or multiple calls on one line.');
      c.model = id;
      c.modelSource = 'map';
    }
    if (c.modelSource === 'default') c.features.push('unconfirmed_default');
  }
  if (unused.size) warnings.push(unused.size + ' model map entries did not match detected calls.');
  return { calls, sdks: [...sdks].sort(), warnings, files };
}
