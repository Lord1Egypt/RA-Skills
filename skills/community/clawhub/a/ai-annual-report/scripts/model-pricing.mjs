// Universal 2026 official API pricing catalog & model display-name normalizer.
// Zero dependencies. 100% generic. Rates are stored in USD per 1M tokens
// (domestic CNY official prices converted at 7.20; exact CNY rates noted in priceTierLabel).

const PROVIDER_PREFIXES = [
  'openrouter/',
  'openai/',
  'anthropic/',
  'google/',
  'qwen/',
  'alibaba/',
  'dashscope/',
  'deepseek/',
  'minimax/',
  'moonshot/',
  'moonshotai/',
  'z-ai/',
  'zhipu/',
  'bytedance/',
  'volcengine/',
  'x-ai/',
  'xai/',
  'mistralai/',
  'mistral/',
  'meta-llama/',
  'meta/',
  'baidu/',
  'tencent/',
  'xiaomi/',
  'stepfun/',
];

const LOCAL_PREFIX_RE = /^(?:ollama|lmstudio|vllm|custom-local|local)[:/-]/i;

export function stripProviderPrefix(rawModel) {
  let m = String(rawModel || '').trim().toLowerCase();
  if (!m) return '';
  if (LOCAL_PREFIX_RE.test(m)) return m;
  let changed = true;
  while (changed) {
    changed = false;
    for (const p of PROVIDER_PREFIXES) {
      if (m.startsWith(p)) {
        m = m.slice(p.length);
        changed = true;
      }
    }
  }
  return m;
}

export function formatModelName(rawModel, platform = '') {
  const raw = String(rawModel || 'unknown').trim();
  const lowerRaw = raw.toLowerCase();
  if (lowerRaw === 'unknown' || !lowerRaw) {
    return { displayName: '默认模型 (未标记)', family: 'Other', tier: 'medium' };
  }
  if (/\.gguf$/i.test(raw) || /[a-z]:[\\/]/i.test(raw)) {
    const base = raw.split(/[\\/]/).pop().replace(/\.gguf$/i, '');
    const short = base.length > 26 ? 'Local GGUF Model' : base;
    return { displayName: short.includes('Local GGUF') ? 'Local GGUF Model' : `Local ${short}`, family: 'Local LLM', tier: 'local' };
  }
  if (lowerRaw.startsWith('custom-local:')) {
    const suffix = raw.slice('custom-local:'.length).replace(/[-_]+/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
    return { displayName: `Local ${suffix}`, family: 'Local LLM', tier: 'local' };
  }
  if (/^(ollama|lmstudio|vllm|local)[:/-]/i.test(lowerRaw)) {
    const suffix = raw.replace(/^(ollama|lmstudio|vllm|local)[:/-]/i, '').replace(/[-_:/]+/g, ' ').trim();
    const pretty = suffix ? suffix.replace(/\b\w/g, (c) => c.toUpperCase()) : 'Model';
    return { displayName: `Local ${pretty}`, family: 'Local LLM', tier: 'local' };
  }

  const m = stripProviderPrefix(raw);

  // Google Gemini 4 & 3 & 2.x
  if (m.includes('gemini-4-neon-xhigh')) return { displayName: 'Gemini Neon XHigh', family: 'Gemini Neon', tier: 'high' };
  if (m.includes('gemini-4-neon-high')) return { displayName: 'Gemini Neon High', family: 'Gemini Neon', tier: 'high' };
  if (m.includes('gemini-4-neon-medium')) return { displayName: 'Gemini Neon Medium', family: 'Gemini Neon', tier: 'medium' };
  if (m.includes('gemini-4-hydrogen-tiered-xhigh')) return { displayName: 'Gemini Hydrogen XHigh', family: 'Gemini Hydrogen', tier: 'high' };
  if (m.includes('gemini-4-hydrogen-tiered-high')) return { displayName: 'Gemini Hydrogen High', family: 'Gemini Hydrogen', tier: 'high' };
  if (m.includes('gemini-4-hydrogen-xhigh')) return { displayName: 'Gemini Hydrogen XHigh', family: 'Gemini Hydrogen', tier: 'high' };
  if (m.includes('gemini-4-hydrogen-medium')) return { displayName: 'Gemini Hydrogen Medium', family: 'Gemini Hydrogen', tier: 'medium' };
  if (m.includes('gemini-helium-high')) return { displayName: 'Gemini Helium High', family: 'Gemini Helium', tier: 'high' };
  if (m.includes('gemini-helium-medium')) return { displayName: 'Gemini Helium Medium', family: 'Gemini Helium', tier: 'medium' };
  if (m.includes('gemini-4-carbon-high')) return { displayName: 'Gemini Carbon High', family: 'Gemini Carbon', tier: 'high' };
  if (m.includes('gemini-4-argon-high')) return { displayName: 'Gemini Argon High', family: 'Gemini Argon', tier: 'high' };
  if (m.includes('gemini-pro-orchestrator')) return { displayName: 'Gemini Orchestrator', family: 'Gemini Orchestrator', tier: 'high' };
  if (/gemini-3(\.[0-9])?-pro/.test(m)) return { displayName: 'Gemini 3 Pro', family: 'Gemini', tier: 'high' };
  if (/gemini-3\.8-flash/.test(m)) return { displayName: 'Gemini 3.8 Flash', family: 'Gemini', tier: 'flash' };
  if (/gemini-3(\.[0-9])?-flash-lite/.test(m)) return { displayName: 'Gemini 3 Flash Lite', family: 'Gemini', tier: 'flash' };
  if (/gemini-3(\.[0-9])?-flash/.test(m)) return { displayName: 'Gemini 3 Flash', family: 'Gemini', tier: 'flash' };
  if (/gemini-2\.5-pro/.test(m)) return { displayName: 'Gemini 2.5 Pro', family: 'Gemini', tier: 'high' };
  if (/gemini-2\.5-flash-lite/.test(m)) return { displayName: 'Gemini 2.5 Flash Lite', family: 'Gemini', tier: 'flash' };
  if (/gemini-2\.5-flash/.test(m)) return { displayName: 'Gemini 2.5 Flash', family: 'Gemini', tier: 'flash' };
  if (/gemini-2\.0-flash/.test(m)) return { displayName: 'Gemini 2.0 Flash', family: 'Gemini', tier: 'flash' };

  // Anthropic Claude 5.5 / Fable / 4.x / 3.x
  if (m.includes('claude-opus-5-5')) return { displayName: 'Claude Opus 5.5', family: 'Claude Opus', tier: 'high' };
  if (m.includes('claude-sonnet-5-5')) return { displayName: 'Claude Sonnet 5.5', family: 'Claude Sonnet', tier: 'medium' };
  if (m.includes('claude-fable')) return { displayName: 'Claude Fable', family: 'Claude Fable', tier: 'high' };
  if (/claude-(opus-4|4.*opus)/.test(m)) return { displayName: 'Claude Opus 4', family: 'Claude Opus', tier: 'high' };
  if (/claude-(sonnet-4|4.*sonnet)/.test(m)) return { displayName: 'Claude Sonnet 4', family: 'Claude Sonnet', tier: 'medium' };
  if (/claude-(haiku-4|4.*haiku)/.test(m)) return { displayName: 'Claude Haiku 4.5', family: 'Claude Haiku', tier: 'flash' };
  if (/claude-3-7-sonnet/.test(m)) return { displayName: 'Claude 3.7 Sonnet', family: 'Claude Sonnet', tier: 'medium' };
  if (/claude-3-5-sonnet/.test(m)) return { displayName: 'Claude 3.5 Sonnet', family: 'Claude Sonnet', tier: 'medium' };
  if (/claude-3-5-haiku/.test(m)) return { displayName: 'Claude 3.5 Haiku', family: 'Claude Haiku', tier: 'flash' };
  if (m.includes('claude-opus')) return { displayName: 'Claude Opus', family: 'Claude Opus', tier: 'high' };
  if (m.includes('claude-sonnet')) return { displayName: 'Claude Sonnet', family: 'Claude Sonnet', tier: 'medium' };
  if (m.includes('claude-haiku')) return { displayName: 'Claude Haiku', family: 'Claude Haiku', tier: 'flash' };

  // OpenAI GPT-6 / 5.x / 4.x / o-series
  if (m.includes('gpt-6.1-sol')) return { displayName: 'GPT-6.1 Sol', family: 'GPT-6.1', tier: 'high' };
  if (m.includes('gpt-6.1-terra')) return { displayName: 'GPT-6.1 Terra', family: 'GPT-6.1', tier: 'medium' };
  if (m.includes('gpt-6-sol')) return { displayName: 'GPT-6 Sol', family: 'GPT-6', tier: 'high' };
  if (m.includes('gpt-6-astra')) return { displayName: 'GPT-6 Astra', family: 'GPT-6', tier: 'high' };
  if (m.includes('gpt-6-luna')) return { displayName: 'GPT-6 Luna', family: 'GPT-6', tier: 'flash' };
  if (m.includes('gpt-5.6-luna')) return { displayName: 'GPT-5.6 Luna', family: 'GPT-5.6', tier: 'flash' };
  if (m.includes('gpt-5.6-terra')) return { displayName: 'GPT-5.6 Terra', family: 'GPT-5.6', tier: 'medium' };
  if (m.includes('codex-auto-review')) return { displayName: 'Codex Auto Review', family: 'Codex Review', tier: 'medium' };
  if (/gpt-5(\.[0-9])?-pro/.test(m)) return { displayName: 'GPT-5 Pro', family: 'OpenAI', tier: 'high' };
  if (/gpt-5-mini/.test(m)) return { displayName: 'GPT-5 Mini', family: 'OpenAI', tier: 'flash' };
  if (/gpt-5-nano/.test(m)) return { displayName: 'GPT-5 Nano', family: 'OpenAI', tier: 'flash' };
  if (/\bgpt-5\b/.test(m)) return { displayName: 'GPT-5', family: 'OpenAI', tier: 'high' };
  if (/gpt-4\.1-mini/.test(m)) return { displayName: 'GPT-4.1 Mini', family: 'OpenAI', tier: 'flash' };
  if (/gpt-4\.1-nano/.test(m)) return { displayName: 'GPT-4.1 Nano', family: 'OpenAI', tier: 'flash' };
  if (/gpt-4\.1/.test(m)) return { displayName: 'GPT-4.1', family: 'OpenAI', tier: 'medium' };
  if (/gpt-4o-mini/.test(m)) return { displayName: 'GPT-4o Mini', family: 'OpenAI', tier: 'flash' };
  if (/gpt-4o/.test(m)) return { displayName: 'GPT-4o', family: 'OpenAI', tier: 'high' };
  if (/o4-mini/.test(m)) return { displayName: 'o4-mini', family: 'OpenAI', tier: 'medium' };
  if (/o3-mini/.test(m)) return { displayName: 'o3-mini', family: 'OpenAI', tier: 'medium' };
  if (/\bo3\b|^o3-/.test(m)) return { displayName: 'o3', family: 'OpenAI', tier: 'high' };
  if (/\bo1\b|^o1-/.test(m)) return { displayName: 'o1', family: 'OpenAI', tier: 'high' };
  if (/codex-mini/.test(m)) return { displayName: 'Codex Mini', family: 'OpenAI', tier: 'flash' };

  // DeepSeek
  if (m === 'deepseek-v4.1-flash') return { displayName: 'DeepSeek V4.1 Flash', family: 'DeepSeek', tier: 'flash' };
  if (m === 'deepseek-v4-flash' || m === 'deepseek-flash') return { displayName: 'DeepSeek V4 Flash', family: 'DeepSeek', tier: 'flash' };
  if (m === 'deepseek-v4-pro') return { displayName: 'DeepSeek V4 Pro', family: 'DeepSeek', tier: 'high' };
  if (/deepseek-(r1|reasoner)/.test(m)) return { displayName: 'DeepSeek R1', family: 'DeepSeek', tier: 'high' };
  if (/deepseek-(v3|chat)/.test(m)) return { displayName: 'DeepSeek V3', family: 'DeepSeek', tier: 'medium' };

  // Zhipu GLM
  if (m === 'glm-5.3-flash') return { displayName: 'GLM 5.3 Flash', family: 'GLM', tier: 'flash' };
  if (m === 'glm-5.3') return { displayName: 'GLM 5.3', family: 'GLM', tier: 'medium' };
  if (m === 'glm-5.4') return { displayName: 'GLM 5.4', family: 'GLM', tier: 'medium' };
  if (m === 'glm-5.2-x') return { displayName: 'GLM 5.2 X', family: 'GLM', tier: 'medium' };
  if (/glm-4\.7/.test(m)) return { displayName: 'GLM 4.7', family: 'GLM', tier: 'medium' };
  if (/glm-4\.5/.test(m)) return { displayName: 'GLM 4.5', family: 'GLM', tier: 'medium' };
  if (/glm-4-plus/.test(m)) return { displayName: 'GLM 4 Plus', family: 'GLM', tier: 'medium' };
  if (/glm-4-flash/.test(m)) return { displayName: 'GLM 4 Flash', family: 'GLM', tier: 'flash' };

  // Tencent Hunyuan
  if (m === 'hy4free' || m === 'hy4-free') return { displayName: 'Hunyuan 4 Free', family: 'Hunyuan', tier: 'free' };
  if (m === 'hy4flash-free' || m === 'hy4-flash-free') return { displayName: 'Hunyuan 4 Flash Free', family: 'Hunyuan', tier: 'free' };
  if (m === 'hy4.1-flash-free') return { displayName: 'Hunyuan 4.1 Flash Free', family: 'Hunyuan', tier: 'free' };
  if (m === 'hy4-preview-dev' || m === 'hy4-preview') return { displayName: 'Hunyuan 4 Preview', family: 'Hunyuan', tier: 'medium' };
  if (m === 'hy4') return { displayName: 'Hunyuan 4', family: 'Hunyuan', tier: 'medium' };
  if (m === 'hy3') return { displayName: 'Hunyuan 3', family: 'Hunyuan', tier: 'medium' };

  // Alibaba Qwen / 通义千问
  if (/qwen(3\.[5-9]|4)-max/.test(m)) return { displayName: 'Qwen Max (Flagship)', family: 'Qwen', tier: 'high' };
  if (/qwen3-max/.test(m)) return { displayName: 'Qwen 3 Max', family: 'Qwen', tier: 'high' };
  if (/qwen-max/.test(m)) return { displayName: 'Qwen Max', family: 'Qwen', tier: 'high' };
  if (/qwen3?-coder-plus/.test(m)) return { displayName: 'Qwen Coder Plus', family: 'Qwen', tier: 'high' };
  if (/qwen3?-coder-flash/.test(m)) return { displayName: 'Qwen Coder Flash', family: 'Qwen', tier: 'flash' };
  if (/qwen3?-coder/.test(m)) return { displayName: 'Qwen Coder', family: 'Qwen', tier: 'medium' };
  if (/qwen3\.7-plus/.test(m)) return { displayName: 'Qwen 3.7 Plus', family: 'Qwen', tier: 'medium' };
  if (/qwen-plus/.test(m)) return { displayName: 'Qwen Plus', family: 'Qwen', tier: 'medium' };
  if (/qwen3\.8-flash/.test(m)) return { displayName: 'Qwen 3.8 Flash', family: 'Qwen', tier: 'flash' };
  if (/qwen-flash/.test(m)) return { displayName: 'Qwen Flash', family: 'Qwen', tier: 'flash' };
  if (/qwen-turbo/.test(m)) return { displayName: 'Qwen Turbo', family: 'Qwen', tier: 'flash' };
  if (/qwq-plus/.test(m)) return { displayName: 'QwQ Plus', family: 'Qwen', tier: 'medium' };
  if (/qwen3-235b/.test(m)) return { displayName: 'Qwen 3 235B', family: 'Qwen', tier: 'high' };
  if (/qwen/.test(m)) return { displayName: 'Qwen', family: 'Qwen', tier: 'medium' };

  // MiniMax
  if (/minimax-m4/.test(m)) return { displayName: 'MiniMax M4', family: 'MiniMax', tier: 'high' };
  if (/minimax-m3\.1-flash/.test(m)) return { displayName: 'MiniMax M3.1 Flash', family: 'MiniMax', tier: 'flash' };
  if (/minimax-m3/.test(m)) return { displayName: 'MiniMax M3', family: 'MiniMax', tier: 'medium' };
  if (/minimax-m2\.7/.test(m)) return { displayName: 'MiniMax M2.7', family: 'MiniMax', tier: 'medium' };
  if (/minimax-m2\.5/.test(m)) return { displayName: 'MiniMax M2.5', family: 'MiniMax', tier: 'medium' };
  if (/abab/.test(m)) return { displayName: 'MiniMax ABAB', family: 'MiniMax', tier: 'medium' };

  // ByteDance Doubao / 豆包 Seed
  if (/doubao-seed.*code/.test(m)) return { displayName: 'Doubao Seed Code', family: 'Doubao', tier: 'high' };
  if (/doubao-seed.*(pro)/.test(m)) return { displayName: 'Doubao Seed Pro', family: 'Doubao', tier: 'high' };
  if (/doubao-seed.*(lite|mini|flash)/.test(m)) return { displayName: 'Doubao Seed Lite', family: 'Doubao', tier: 'flash' };
  if (/doubao-1\.5-pro/.test(m)) return { displayName: 'Doubao 1.5 Pro', family: 'Doubao', tier: 'medium' };
  if (/doubao-1\.5-lite/.test(m)) return { displayName: 'Doubao 1.5 Lite', family: 'Doubao', tier: 'flash' };
  if (/doubao/.test(m)) return { displayName: 'Doubao', family: 'Doubao', tier: 'medium' };

  // Moonshot / Kimi
  if (/kimi.*k3\.1.*pro.*highspeed/.test(m)) return { displayName: 'Kimi K3.1 Pro HS', family: 'Kimi', tier: 'high' };
  if (/kimi.*k3\.1.*pro/.test(m)) return { displayName: 'Kimi K3.1 Pro', family: 'Kimi', tier: 'high' };
  if (/kimi.*k3\.2.*flash/.test(m)) return { displayName: 'Kimi K3.2 Flash', family: 'Kimi', tier: 'flash' };
  if (/kimi.*k2\.6/.test(m)) return { displayName: 'Kimi K2.6', family: 'Kimi', tier: 'medium' };
  if (/kimi.*k2\.5/.test(m)) return { displayName: 'Kimi K2.5', family: 'Kimi', tier: 'medium' };
  if (/kimi.*k2/.test(m)) return { displayName: 'Kimi K2', family: 'Kimi', tier: 'medium' };
  if (/moonshot-v1/.test(m)) return { displayName: 'Moonshot v1', family: 'Kimi', tier: 'medium' };

  // Baidu ERNIE
  if (/ernie-5\.1/.test(m)) return { displayName: 'ERNIE 5.1', family: 'ERNIE', tier: 'high' };
  if (/ernie-5\.5-flash/.test(m)) return { displayName: 'ERNIE 5.5 Flash', family: 'ERNIE', tier: 'flash' };
  if (/ernie-4\.5-turbo/.test(m)) return { displayName: 'ERNIE 4.5 Turbo', family: 'ERNIE', tier: 'flash' };
  if (/ernie-x1-turbo/.test(m)) return { displayName: 'ERNIE X1 Turbo', family: 'ERNIE', tier: 'medium' };
  if (/ernie-4\.5/.test(m)) return { displayName: 'ERNIE 4.5', family: 'ERNIE', tier: 'medium' };

  // Xiaomi MiMo & StepFun
  if (m === 'mimo-v2.6-pro') return { displayName: 'MiMo V2.6 Pro', family: 'MiMo', tier: 'medium' };
  if (/step-3/.test(m)) return { displayName: 'Step 3', family: 'StepFun', tier: 'high' };
  if (/step-2/.test(m)) return { displayName: 'Step 2', family: 'StepFun', tier: 'medium' };

  // xAI Grok
  if (/grok-4\.7/.test(m)) return { displayName: 'Grok 4.7', family: 'Grok', tier: 'high' };
  if (/grok-4\.6/.test(m)) return { displayName: 'Grok 4.6', family: 'Grok', tier: 'high' };
  if (/grok-4\.3/.test(m)) return { displayName: 'Grok 4.3', family: 'Grok', tier: 'medium' };
  if (/grok-4/.test(m)) return { displayName: 'Grok 4', family: 'Grok', tier: 'high' };
  if (/grok-3-mini/.test(m)) return { displayName: 'Grok 3 Mini', family: 'Grok', tier: 'flash' };
  if (/grok-3/.test(m)) return { displayName: 'Grok 3', family: 'Grok', tier: 'medium' };
  if (/grok-build/.test(m)) return { displayName: 'Grok Build', family: 'Grok', tier: 'flash' };
  if (/grok-code/.test(m)) return { displayName: 'Grok Code', family: 'Grok', tier: 'flash' };

  // Mistral AI
  if (/mistral-large/.test(m)) return { displayName: 'Mistral Large', family: 'Mistral', tier: 'medium' };
  if (/codestral/.test(m)) return { displayName: 'Codestral', family: 'Mistral', tier: 'flash' };
  if (/devstral/.test(m)) return { displayName: 'Devstral', family: 'Mistral', tier: 'flash' };
  if (/mistral-medium/.test(m)) return { displayName: 'Mistral Medium', family: 'Mistral', tier: 'medium' };
  if (/mistral-small/.test(m)) return { displayName: 'Mistral Small', family: 'Mistral', tier: 'flash' };
  if (/ministral/.test(m)) return { displayName: 'Ministral', family: 'Mistral', tier: 'flash' };

  // Meta Llama
  if (/llama-4-maverick/.test(m)) return { displayName: 'Llama 4 Maverick', family: 'Llama', tier: 'medium' };
  if (/llama-4-scout/.test(m)) return { displayName: 'Llama 4 Scout', family: 'Llama', tier: 'flash' };
  if (/llama-3\.3-70b/.test(m)) return { displayName: 'Llama 3.3 70B', family: 'Llama', tier: 'medium' };
  if (/llama-3\.1-405b/.test(m)) return { displayName: 'Llama 3.1 405B', family: 'Llama', tier: 'high' };

  const pretty = raw.replace(/[-_]+/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
  const tier = /high|opus|sol|pro|astra/i.test(m) ? 'high' : /flash|haiku|mini|lite|luna/i.test(m) ? 'flash' : 'medium';
  return { displayName: pretty, family: pretty.split(' ').slice(0, 2).join(' ') || platform || 'Model', tier };
}

// Ordered universal 2026 official API pricing catalog (USD per 1M tokens).
// Domestic CNY official rates are converted at 7.20 CNY/USD.
export const MODEL_PRICING_CATALOG = [
  // Local / Free
  { match: /\.gguf$|^custom-local:|^[a-z]:[\\/]|^(ollama|lmstudio|vllm|local)[:/-]/, provider: 'Local', rateIn: 0, rateCache: 0, rateOut: 0, isFreeOrLocal: true, commercialRateIn: 0.20, commercialRateCache: 0.02, commercialRateOut: 0.60, priceTierLabel: '本地部署' },
  { match: /hy4.*free|hunyuan.*free/, provider: 'Tencent', rateIn: 0, rateCache: 0, rateOut: 0, isFreeOrLocal: true, commercialRateIn: 0.069, commercialRateCache: 0.0028, commercialRateOut: 0.278, priceTierLabel: '混元免费版' },
  { match: /:free$|[-_]free$/, provider: 'Free', rateIn: 0, rateCache: 0, rateOut: 0, isFreeOrLocal: true, commercialRateIn: 0.20, commercialRateCache: 0.02, commercialRateOut: 0.80, priceTierLabel: '免费额度档' },

  // Alibaba Qwen / 通义千问 (DashScope, CNY ÷ 7.20)
  { match: /qwen(3\.[5-9]|4)-max/, provider: 'Qwen', rateIn: 1.667, rateCache: 0.167, rateOut: 5.000, priceTierLabel: '通义百炼 ¥12/36' },
  { match: /qwen3-max/, provider: 'Qwen', rateIn: 0.347, rateCache: 0.035, rateOut: 1.389, priceTierLabel: '通义百炼 ¥2.5/10' },
  { match: /qwen-max/, provider: 'Qwen', rateIn: 0.333, rateCache: 0.033, rateOut: 1.333, priceTierLabel: '通义百炼 ¥2.4/9.6' },
  { match: /qwen3?-coder-plus/, provider: 'Qwen', rateIn: 0.556, rateCache: 0.056, rateOut: 2.222, priceTierLabel: '通义百炼 ¥4/16' },
  { match: /qwen3?-coder/, provider: 'Qwen', rateIn: 0.139, rateCache: 0.014, rateOut: 0.556, priceTierLabel: '通义百炼 ¥1/4' },
  { match: /qwq/, provider: 'Qwen', rateIn: 0.222, rateCache: 0.022, rateOut: 0.556, priceTierLabel: '通义百炼 ¥1.6/4' },
  { match: /qwen.*(plus|flash|235b)/, provider: 'Qwen', rateIn: 0.111, rateCache: 0.011, rateOut: 0.278, priceTierLabel: '通义百炼 ¥0.8/2' },
  { match: /qwen/, provider: 'Qwen', rateIn: 0.051, rateCache: 0.010, rateOut: 0.204, priceTierLabel: '通义百炼 ¥0.37/1.47' },

  // MiniMax (CNY ÷ 7.20 / official USD)
  { match: /minimax-m4/, provider: 'MiniMax', rateIn: 0.694, rateCache: 0.042, rateOut: 2.778, priceTierLabel: 'MiniMax 官方 ¥5/20' },
  { match: /minimax-m3(\.1)?-flash/, provider: 'MiniMax', rateIn: 0.150, rateCache: 0.015, rateOut: 0.600, priceTierLabel: 'MiniMax 官方 $0.15/0.60' },
  { match: /minimax|abab/, provider: 'MiniMax', rateIn: 0.292, rateCache: 0.058, rateOut: 1.167, priceTierLabel: 'MiniMax 官方 ¥2.1/8.4' },

  // ByteDance Doubao / 豆包 Seed (Volcengine, CNY ÷ 7.20)
  { match: /doubao.*(pro|code)/, provider: 'Doubao', rateIn: 0.444, rateCache: 0.089, rateOut: 2.222, priceTierLabel: '豆包官方 ¥3.2/16' },
  { match: /doubao.*(lite|mini|flash)/, provider: 'Doubao', rateIn: 0.042, rateCache: 0.008, rateOut: 0.278, priceTierLabel: '豆包官方 ¥0.3/2' },
  { match: /doubao/, provider: 'Doubao', rateIn: 0.111, rateCache: 0.022, rateOut: 1.111, priceTierLabel: '豆包官方 ¥0.8/8' },

  // Moonshot / Kimi (CNY ÷ 7.20)
  { match: /kimi.*k3.*highspeed/, provider: 'Kimi', rateIn: 3.611, rateCache: 0.181, rateOut: 18.889, priceTierLabel: 'Kimi 官方 ¥26/136' },
  { match: /kimi.*k3.*flash/, provider: 'Kimi', rateIn: 0.278, rateCache: 0.0056, rateOut: 1.111, priceTierLabel: 'Kimi 官方 ¥2/8' },
  { match: /kimi.*k3/, provider: 'Kimi', rateIn: 1.806, rateCache: 0.181, rateOut: 9.444, priceTierLabel: 'Kimi 官方 ¥13/68' },
  { match: /kimi.*k2\.[567]|kimi.*code/, provider: 'Kimi', rateIn: 0.903, rateCache: 0.090, rateOut: 3.750, priceTierLabel: 'Kimi 官方 ¥6.5/27' },
  { match: /kimi|moonshot/, provider: 'Kimi', rateIn: 0.556, rateCache: 0.056, rateOut: 2.222, priceTierLabel: 'Kimi 官方 ¥4/16' },

  // DeepSeek
  { match: /deepseek-v4-pro/, provider: 'DeepSeek', rateIn: 1.32, rateCache: 0.044, rateOut: 3.96, priceTierLabel: 'DeepSeek 官方高峰价' },
  { match: /deepseek-v4(\.1)?-flash|deepseek-flash/, provider: 'DeepSeek', rateIn: 0.30, rateCache: 0.006, rateOut: 1.20, priceTierLabel: 'DeepSeek 官方高峰价' },
  { match: /deepseek-(r1|reasoner)/, provider: 'DeepSeek', rateIn: 0.55, rateCache: 0.14, rateOut: 2.19, priceTierLabel: 'DeepSeek R1 官价' },
  { match: /deepseek/, provider: 'DeepSeek', rateIn: 0.28, rateCache: 0.028, rateOut: 0.42, priceTierLabel: 'DeepSeek V3 官价' },

  // Zhipu GLM (CNY ÷ 7.20)
  { match: /glm-.*(flash|air)/, provider: 'Zhipu', rateIn: 0.111, rateCache: 0.032, rateOut: 0.389, priceTierLabel: '智谱官方 ¥0.8/2.8' },
  { match: /glm-/, provider: 'Zhipu', rateIn: 1.111, rateCache: 0.222, rateOut: 3.889, priceTierLabel: '智谱官方 ¥8/28' },

  // Tencent Hunyuan (CNY ÷ 7.20)
  { match: /^hy4|hunyuan-(4|t1|turbos|large)/, provider: 'Tencent', rateIn: 0.833, rateCache: 0.042, rateOut: 2.500, priceTierLabel: '混元官方 ¥6/18' },
  { match: /^hy3|hunyuan/, provider: 'Tencent', rateIn: 0.139, rateCache: 0.035, rateOut: 0.556, priceTierLabel: '混元官方 ¥1/4' },

  // Baidu ERNIE (CNY ÷ 7.20)
  { match: /ernie-.*(flash|turbo|speed|lite)/, provider: 'Baidu', rateIn: 0.111, rateCache: 0.028, rateOut: 0.444, priceTierLabel: '文心官方 ¥0.8/3.2' },
  { match: /ernie-x1/, provider: 'Baidu', rateIn: 0.139, rateCache: 0.035, rateOut: 0.556, priceTierLabel: '文心 X1 ¥1/4' },
  { match: /ernie/, provider: 'Baidu', rateIn: 0.556, rateCache: 0.139, rateOut: 2.500, priceTierLabel: '文心官方 ¥4/18' },

  // Xiaomi MiMo & StepFun
  { match: /mimo/, provider: 'Xiaomi', rateIn: 0.435, rateCache: 0.0036, rateOut: 0.870, priceTierLabel: '小米官方 ¥3/6' },
  { match: /step-[123]/, provider: 'StepFun', rateIn: 0.556, rateCache: 0.056, rateOut: 2.222, priceTierLabel: '阶跃星辰参考价' },

  // OpenAI
  { match: /gpt-6-astra|gpt-5(\.[0-9])?-pro|o[13]-pro/, provider: 'OpenAI', rateIn: 10.00, rateCache: 1.00, rateOut: 50.00, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-6(\.[0-9])?-sol/, provider: 'OpenAI', rateIn: 2.00, rateCache: 0.10, rateOut: 10.00, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-6(\.[0-9])?-terra|gpt-5\.6-terra|codex-auto-review/, provider: 'OpenAI', rateIn: 1.00, rateCache: 0.05, rateOut: 5.00, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-6(\.[0-9])?-luna|gpt-5\.6-luna|gpt-5-nano|gpt-4\.1-nano/, provider: 'OpenAI', rateIn: 0.10, rateCache: 0.005, rateOut: 0.50, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-5-mini|codex-mini/, provider: 'OpenAI', rateIn: 0.25, rateCache: 0.025, rateOut: 2.00, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-5/, provider: 'OpenAI', rateIn: 1.25, rateCache: 0.125, rateOut: 10.00, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-4\.1-mini/, provider: 'OpenAI', rateIn: 0.40, rateCache: 0.10, rateOut: 1.60, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-4\.1/, provider: 'OpenAI', rateIn: 2.00, rateCache: 0.50, rateOut: 8.00, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-4o-mini/, provider: 'OpenAI', rateIn: 0.15, rateCache: 0.075, rateOut: 0.60, priceTierLabel: 'OpenAI 官方价' },
  { match: /gpt-4o/, provider: 'OpenAI', rateIn: 2.50, rateCache: 1.25, rateOut: 10.00, priceTierLabel: 'OpenAI 官方价' },
  { match: /o[34]-mini/, provider: 'OpenAI', rateIn: 1.10, rateCache: 0.275, rateOut: 4.40, priceTierLabel: 'OpenAI 官方价' },
  { match: /\bo3\b|^o3-/, provider: 'OpenAI', rateIn: 2.00, rateCache: 0.50, rateOut: 8.00, priceTierLabel: 'OpenAI 官方价' },
  { match: /\bo1\b|^o1-/, provider: 'OpenAI', rateIn: 15.00, rateCache: 7.50, rateOut: 60.00, priceTierLabel: 'OpenAI 官方价' },

  // Anthropic Claude
  { match: /claude-fable/, provider: 'Anthropic', rateIn: 6.00, rateCache: 0.30, rateOut: 30.00, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-(opus-5|5.*opus)/, provider: 'Anthropic', rateIn: 4.00, rateCache: 0.20, rateOut: 20.00, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-(opus-4|4.*opus|3-opus)/, provider: 'Anthropic', rateIn: 5.00, rateCache: 0.50, rateOut: 25.00, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-opus/, provider: 'Anthropic', rateIn: 4.00, rateCache: 0.20, rateOut: 20.00, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-(sonnet-5|5.*sonnet)/, provider: 'Anthropic', rateIn: 2.00, rateCache: 0.10, rateOut: 10.00, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-(sonnet-4|4.*sonnet|3-[57]-sonnet|sonnet-3)/, provider: 'Anthropic', rateIn: 3.00, rateCache: 0.30, rateOut: 15.00, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-sonnet/, provider: 'Anthropic', rateIn: 2.00, rateCache: 0.10, rateOut: 10.00, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-(haiku-5|5.*haiku)/, provider: 'Anthropic', rateIn: 0.10, rateCache: 0.01, rateOut: 0.50, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-(haiku-4|4.*haiku|3-5-haiku)/, provider: 'Anthropic', rateIn: 1.00, rateCache: 0.10, rateOut: 5.00, priceTierLabel: 'Anthropic 官方价' },
  { match: /claude-haiku/, provider: 'Anthropic', rateIn: 0.10, rateCache: 0.01, rateOut: 0.50, priceTierLabel: 'Anthropic 官方价' },

  // Google Gemini
  { match: /gemini-4-(carbon|argon)/, provider: 'Google', rateIn: 4.00, rateCache: 0.20, rateOut: 20.00, priceTierLabel: 'Google 官方价' },
  { match: /gemini-4-neon|gemini-pro-orchestrator/, provider: 'Google', rateIn: 3.00, rateCache: 0.15, rateOut: 15.00, priceTierLabel: 'Google 官方价' },
  { match: /gemini-4-hydrogen|gemini-helium/, provider: 'Google', rateIn: 1.50, rateCache: 0.075, rateOut: 7.50, priceTierLabel: 'Google 官方价' },
  { match: /gemini-3(\.[0-9])?-pro/, provider: 'Google', rateIn: 2.00, rateCache: 0.20, rateOut: 12.00, priceTierLabel: 'Google 官方价' },
  { match: /gemini-3(\.[0-9])?-flash-lite/, provider: 'Google', rateIn: 0.15, rateCache: 0.015, rateOut: 0.60, priceTierLabel: 'Google 官方价' },
  { match: /gemini-3(\.[0-9])?-flash/, provider: 'Google', rateIn: 0.75, rateCache: 0.075, rateOut: 3.75, priceTierLabel: 'Google 官方价' },
  { match: /gemini-2\.5-pro/, provider: 'Google', rateIn: 1.25, rateCache: 0.125, rateOut: 10.00, priceTierLabel: 'Google 官方价' },
  { match: /gemini-2\.(5-flash-lite|0-flash)/, provider: 'Google', rateIn: 0.10, rateCache: 0.01, rateOut: 0.40, priceTierLabel: 'Google 官方价' },
  { match: /gemini-2\.5-flash/, provider: 'Google', rateIn: 0.30, rateCache: 0.03, rateOut: 2.50, priceTierLabel: 'Google 官方价' },

  // xAI Grok
  { match: /grok-4\.[5-9]|grok-4-heavy|grok-4(?!\.3|-fast|-mini)/, provider: 'xAI', rateIn: 2.00, rateCache: 0.40, rateOut: 6.00, priceTierLabel: 'xAI 官方价' },
  { match: /grok-build|grok-code|grok-.*(fast|mini)/, provider: 'xAI', rateIn: 0.50, rateCache: 0.10, rateOut: 1.50, priceTierLabel: 'xAI 官方价' },
  { match: /grok/, provider: 'xAI', rateIn: 1.25, rateCache: 0.20, rateOut: 2.50, priceTierLabel: 'xAI 官方价' },

  // Mistral AI
  { match: /mistral-large/, provider: 'Mistral', rateIn: 0.50, rateCache: 0.05, rateOut: 1.50, priceTierLabel: 'Mistral 官方价' },
  { match: /codestral|devstral|mistral-medium/, provider: 'Mistral', rateIn: 0.30, rateCache: 0.03, rateOut: 0.90, priceTierLabel: 'Mistral 官方价' },
  { match: /mistral|ministral|pixtral/, provider: 'Mistral', rateIn: 0.15, rateCache: 0.015, rateOut: 0.60, priceTierLabel: 'Mistral 官方价' },

  // Meta Llama (Hosted Reference)
  { match: /llama-(4-maverick|3\.[13]-405b)/, provider: 'Meta', rateIn: 0.50, rateCache: 0.10, rateOut: 1.50, priceTierLabel: 'Llama 托管参考价' },
  { match: /llama-(4-scout|3\.[13]-70b)/, provider: 'Meta', rateIn: 0.20, rateCache: 0.04, rateOut: 0.60, priceTierLabel: 'Llama 托管参考价' },
  { match: /llama/, provider: 'Meta', rateIn: 0.10, rateCache: 0.02, rateOut: 0.25, priceTierLabel: 'Llama 托管参考价' },
];

export function getModelPricing(rawModel, platform = '') {
  const raw = String(rawModel || 'unknown').trim().toLowerCase();
  const normalized = stripProviderPrefix(raw);
  const { tier } = formatModelName(rawModel, platform);

  if (tier === 'local' || /\.gguf$/i.test(raw) || raw.startsWith('custom-local:') || /[a-z]:[\\/]/i.test(raw) || LOCAL_PREFIX_RE.test(raw)) {
    return {
      rateIn: 0, rateCache: 0, rateOut: 0,
      isFreeOrLocal: true,
      commercialRateIn: 0.20, commercialRateCache: 0.02, commercialRateOut: 0.60,
      priceTierLabel: '本地部署',
    };
  }
  if (tier === 'free') {
    if (/hy4.*free|hunyuan.*free/.test(normalized)) {
      return {
        rateIn: 0, rateCache: 0, rateOut: 0,
        isFreeOrLocal: true,
        commercialRateIn: 0.069, commercialRateCache: 0.0028, commercialRateOut: 0.278,
        priceTierLabel: '混元免费版',
      };
    }
    return {
      rateIn: 0, rateCache: 0, rateOut: 0,
      isFreeOrLocal: true,
      commercialRateIn: 0.20, commercialRateCache: 0.02, commercialRateOut: 0.80,
      priceTierLabel: '免费额度档',
    };
  }

  for (const rule of MODEL_PRICING_CATALOG) {
    if (rule.match.test(normalized) || rule.match.test(raw)) {
      if (rule.isFreeOrLocal) {
        return {
          rateIn: 0, rateCache: 0, rateOut: 0,
          isFreeOrLocal: true,
          commercialRateIn: rule.commercialRateIn ?? 0.20,
          commercialRateCache: rule.commercialRateCache ?? 0.02,
          commercialRateOut: rule.commercialRateOut ?? 0.60,
          priceTierLabel: rule.priceTierLabel,
        };
      }
      return {
        rateIn: rule.rateIn,
        rateCache: rule.rateCache,
        rateOut: rule.rateOut,
        isFreeOrLocal: false,
        commercialRateIn: rule.rateIn,
        commercialRateCache: rule.rateCache,
        commercialRateOut: rule.rateOut,
        priceTierLabel: rule.priceTierLabel,
      };
    }
  }

  // Fallback reference tiers
  if (tier === 'high') {
    return { rateIn: 3.00, rateCache: 0.15, rateOut: 15.00, isFreeOrLocal: false, commercialRateIn: 3.00, commercialRateCache: 0.15, commercialRateOut: 15.00, priceTierLabel: '通用高阶档' };
  }
  if (tier === 'flash') {
    return { rateIn: 0.30, rateCache: 0.015, rateOut: 1.20, isFreeOrLocal: false, commercialRateIn: 0.30, commercialRateCache: 0.015, commercialRateOut: 1.20, priceTierLabel: '通用轻量档' };
  }
  return { rateIn: 1.50, rateCache: 0.075, rateOut: 7.50, isFreeOrLocal: false, commercialRateIn: 1.50, commercialRateCache: 0.075, commercialRateOut: 7.50, priceTierLabel: '通用均衡档' };
}
