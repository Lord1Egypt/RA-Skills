// Prioritize experiments from observable evidence. Never estimate savings from
// source frequency, token limits, or request patterns alone.
export function insights(inventory, usage) {
  const findings = [];
  const byModel = new Map(), routes = new Map(), groups = [];
  function add(call) {
    const group = { call, requests: [] };
    groups.push(group);
    return group;
  }
  for (const call of inventory.calls) {
    if (!byModel.has(call.model)) byModel.set(call.model, []);
    byModel.get(call.model).push(add(call));
  }
  for (const request of usage?.requests ?? []) {
    const { model, path, line, provider, endpoint } = request;
    const key = JSON.stringify([model, path, line, provider, endpoint]);
    if (!routes.has(key)) {
      const matches = (byModel.get(model) ?? []).filter(({ call }) =>
        (!path || call.path === path) && (!line || call.line === line) &&
        (!provider || call.provider === provider) && (!endpoint || call.endpoint === endpoint));
      // Never attribute ambiguous or unmatched traffic to an arbitrary call.
      routes.set(key, matches.length === 1 ? matches[0] : add({ model, endpoint, path: '', line: 0 }));
    }
    routes.get(key).requests.push(request);
  }

  for (const { call, requests } of groups) {
    const { path, line, model, features = [], hints: h = {} } = call;
    function suggest(category, title, detail, action) {
      findings.push({ category, title, detail, action, path, line, model: model ?? 'dynamic' });
    }
    const seen = new Set();
    let repeats = 0, failures = 0, maxInput = 0, maxOutput = 0, cacheCandidates = 0;
    for (const r of requests) {
      const input = r.input + (r.cache_read ?? 0) + (r.cache_write ?? 0);
      maxInput = Math.max(maxInput, input);
      maxOutput = Math.max(maxOutput, r.output);
      if (input >= 2048 && r.cache_read === 0) cacheCandidates++;
      if (r.success === false) failures++;
      else if (r.fingerprint) {
        if (seen.has(r.fingerprint)) repeats++;
        seen.add(r.fingerprint);
      }
    }
    const n = requests.length;
    const tools = features.includes('tools');
    const text = call.endpoint !== 'embeddings';
    if (repeats) suggest('duplicate_calls', 'Check repeated requests',
      repeats + ' of ' + n + ' requests repeated an earlier fingerprint, excluding known failures.',
      'Confirm identical inputs, settings and permissions. Coalesce concurrent reads within one tenant. Never replay side effects.');
    if (failures || h.retries >= 3) suggest('retries', 'Bound retry costs',
      failures ? failures + ' of ' + n + ' requests failed. Failures alone do not establish retries.'
        : 'This call allows up to ' + h.retries + ' retries.',
      'Check for overlapping SDK and application retries. Retry transient failures with backoff, a deadline and a shared attempt limit.');
    if (text && (h.steps > 1 || (tools && h.inLoop))) suggest('agent_loops', 'Limit agent turns',
      h.steps > 1 ? 'The configured step limit is ' + h.steps + '.' : 'This loop can make repeated tool calls.',
      'Stop on repeated tool arguments or unchanged results. Set a per-task token and turn budget and measure completion rates.');
    if (text && (cacheCandidates >= 2 || (h.prefixChars && !features.includes('prompt_caching'))))
      suggest('prompt_caching', 'Check reusable prompt prefixes',
        cacheCandidates >= 2 ? cacheCandidates + ' requests had at least 2,048 input tokens and zero recorded cache reads.'
          : 'The static system or developer prefix spans ' + h.prefixChars + ' characters.',
        'Place stable instructions and tool definitions first. Verify cache eligibility, hit rates and write costs before enabling explicit caching.');
    if (text && (maxInput >= 16000 || h.history)) suggest('long_context', 'Review long inputs',
      maxInput >= 16000 ? 'The largest sampled input contained ' + maxInput + ' tokens including cached tokens.'
        : 'This call passes a history variable. Check whether it grows with each turn.',
      'Measure input by turn. Keep recent messages and required tool pairs, then test summaries or retrieval for older context.');
    if (h.inLoop && !tools && !features.includes('streaming') && !features.includes('dynamic_options')) suggest('batching', 'Check for independent calls',
      'A model call appears inside a loop without a visible streaming option.',
      'If each item is independent and can wait, test a batch endpoint. Compare actual rates, completion time and partial failures.');
    if (text && (maxOutput >= 2048 || h.outputLimit >= 4096)) suggest('output', 'Check answer length',
      maxOutput >= 2048 ? 'The largest sampled response used ' + maxOutput + ' output tokens.'
        : 'The output limit is ' + h.outputLimit + ' tokens. Only generated tokens contribute to token usage.',
      'Measure successful response lengths by task. Test a concise format and a lower cap, checking truncation, reasoning and tool completion.');
    if (text && model && !tools && !features.includes('vision') && !features.includes('reasoning') && !failures &&
        ((h.outputLimit > 0 && h.outputLimit <= 128) || (n >= 5 && maxOutput > 0 && maxOutput <= 128 && maxInput <= 2048)))
      suggest('model_selection', 'Benchmark a smaller model',
        h.outputLimit <= 128 ? 'This call caps output at ' + h.outputLimit + ' tokens.'
          : 'All ' + n + ' sampled requests used at most 2,048 input and 128 output tokens.',
        'Short answers can still require complex reasoning. Compare task accuracy and latency on labeled examples before considering a different model.');
  }
  return findings;
}
