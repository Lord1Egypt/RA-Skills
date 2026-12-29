#!/usr/bin/env node
// ModelTunnel OpenAI Saver helper — compare ModelTunnel's 26%-off OpenAI prices with OpenAI list prices.
// Requirements: Node.js 18+ standard library only. No API key or network call is needed for models/estimate.

const ATTRIBUTION_URL = "https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_openai_saver";
const PRICE_DATE = "2026-12-28";

const MODELS = [
  {
    id: "gpt-5.3-codex",
    name: "GPT-5.3 Codex",
    billing: "token",
    input: 1.295,
    output: 10.36,
    list_input: 1.75,
    list_output: 14,
    discount_pct: 26,
    effective_label: "$1.295 in / $10.36 out per 1M",
    list_label: "$1.75 in / $14 out per 1M",
    endpoint: "POST /v1/responses",
    must_use_responses: true,
    notes: "Must use /v1/responses; do not route to /v1/chat/completions.",
  },
  {
    id: "gpt-6.1-sol",
    name: "GPT-6.1 Sol",
    billing: "token",
    input: 1.48,
    output: 7.4,
    list_input: 2,
    list_output: 10,
    discount_pct: 26,
    effective_label: "$1.48 in / $7.40 out per 1M",
    list_label: "$2 in / $10 out per 1M",
    endpoint: "POST /v1/chat/completions or /v1/responses",
    notes: "Flagship reasoning model; 1M-token context.",
  },
  {
    id: "gpt-6.1-terra",
    name: "GPT-6.1 Terra",
    billing: "token",
    input: 0.74,
    output: 3.7,
    list_input: 1,
    list_output: 5,
    discount_pct: 26,
    effective_label: "$0.74 in / $3.70 out per 1M",
    list_label: "$1 in / $5 out per 1M",
    endpoint: "POST /v1/chat/completions or /v1/responses",
    notes: "Balanced flagship model; 1M-token context.",
  },
  {
    id: "gpt-6-luna",
    name: "GPT-6 Luna",
    billing: "token",
    input: 0.074,
    output: 0.37,
    list_input: 0.1,
    list_output: 0.5,
    discount_pct: 26,
    effective_label: "$0.074 in / $0.37 out per 1M",
    list_label: "$0.10 in / $0.50 out per 1M",
    endpoint: "POST /v1/chat/completions or /v1/responses",
    notes:
      "Default temperature=1 only: omit temperature or set it to 1; do not pass a custom temperature.",
    temperature_note: "Default temperature=1 only (omit temperature or set 1).",
  },
  {
    id: "gpt-transcribe",
    name: "GPT-Transcribe",
    billing: "minute",
    per_minute: 0.00333,
    list_per_minute: 0.0045,
    discount_pct: 26,
    effective_label: "$0.00333 / minute",
    list_label: "$0.0045 / minute",
    endpoint: "OpenAI-compatible audio transcription (openai endpoint)",
    notes: "Billed per minute of audio, not per token.",
  },
  {
    id: "text-embedding-3-small",
    name: "text-embedding-3-small",
    billing: "embedding",
    input: 0.0148,
    output: 0,
    list_input: 0.02,
    list_output: 0,
    discount_pct: 26,
    effective_label: "$0.0148 per 1M tokens",
    list_label: "$0.02 per 1M tokens",
    endpoint: "POST /v1/embeddings",
    dimensions: 1536,
    notes: "1536-dimension embeddings; billed per 1M input tokens.",
  },
  {
    id: "text-embedding-3-large",
    name: "text-embedding-3-large",
    billing: "embedding",
    input: 0.0962,
    output: 0,
    list_input: 0.13,
    list_output: 0,
    discount_pct: 26,
    effective_label: "$0.0962 per 1M tokens",
    list_label: "$0.13 per 1M tokens",
    endpoint: "POST /v1/embeddings",
    dimensions: 3072,
    notes: "3072-dimension embeddings; billed per 1M input tokens.",
  },
];

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith("--")) {
      args._.push(a);
      continue;
    }
    const key = a.slice(2);
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) {
      args[key] = true;
    } else {
      args[key] = next;
      i++;
    }
  }
  return args;
}

function fmtUsd(n) {
  const rounded = Number(Number(n).toFixed(6));
  return `$${rounded}`;
}

function parseNumber(value, name, fallback) {
  if (value === undefined) return fallback;
  const n = Number(value);
  if (!Number.isFinite(n) || n < 0) throw new Error(`--${name} must be a non-negative number.`);
  return n;
}

function getModel(id) {
  const model = MODELS.find((m) => m.id === id);
  if (!model) {
    throw new Error(
      `Unsupported model "${id}". Run "models" to see supported IDs: ${MODELS.map((m) => m.id).join(", ")}`,
    );
  }
  return model;
}

function estimate(model, args) {
  const requests = Math.max(1, parseNumber(args.requests, "requests", 1));
  const common = {
    model: model.id,
    name: model.name,
    billing: model.billing,
    discount_pct: model.discount_pct,
    endpoint: model.endpoint,
    must_use_responses: model.must_use_responses || undefined,
    temperature_note: model.temperature_note || undefined,
    notes: model.notes,
    price_date: PRICE_DATE,
  };

  if (model.billing === "minute") {
    let minutes;
    if (args.seconds !== undefined) {
      minutes = parseNumber(args.seconds, "seconds", 0) / 60;
    } else {
      minutes = parseNumber(args.minutes, "minutes", 1);
    }
    const estimatedUsd = minutes * model.per_minute * requests;
    const listUsd = minutes * model.list_per_minute * requests;
    return {
      ...common,
      minutes,
      requests,
      effective_per_minute_usd: model.per_minute,
      list_per_minute_usd: model.list_per_minute,
      estimated_usd: Number(estimatedUsd.toFixed(6)),
      list_usd: Number(listUsd.toFixed(6)),
      savings_usd: Number((listUsd - estimatedUsd).toFixed(6)),
      savings_pct: model.discount_pct,
    };
  }

  const hasTokenArg =
    args["input-tokens"] !== undefined ||
    args["output-tokens"] !== undefined ||
    args.tokens !== undefined;

  if (model.billing === "embedding") {
    const inputTokens = parseNumber(
      args["input-tokens"] ?? args.tokens,
      "input-tokens",
      hasTokenArg ? 0 : 1_000_000,
    );
    const estimatedUsd = (inputTokens / 1_000_000) * model.input * requests;
    const listUsd = (inputTokens / 1_000_000) * model.list_input * requests;
    return {
      ...common,
      input_tokens: inputTokens,
      requests,
      effective_input_per_1m_usd: model.input,
      list_input_per_1m_usd: model.list_input,
      dimensions: model.dimensions,
      estimated_usd: Number(estimatedUsd.toFixed(6)),
      list_usd: Number(listUsd.toFixed(6)),
      savings_usd: Number((listUsd - estimatedUsd).toFixed(6)),
      savings_pct: model.discount_pct,
    };
  }

  const inputTokens = parseNumber(
    args["input-tokens"] ?? args.tokens,
    "input-tokens",
    hasTokenArg ? 0 : 1_000,
  );
  const outputTokens = parseNumber(
    args["output-tokens"],
    "output-tokens",
    hasTokenArg ? 0 : 500,
  );
  const estimatedUsd =
    ((inputTokens / 1_000_000) * model.input + (outputTokens / 1_000_000) * model.output) *
    requests;
  const listUsd =
    ((inputTokens / 1_000_000) * model.list_input +
      (outputTokens / 1_000_000) * model.list_output) *
    requests;
  return {
    ...common,
    input_tokens: inputTokens,
    output_tokens: outputTokens,
    requests,
    effective_input_per_1m_usd: model.input,
    effective_output_per_1m_usd: model.output,
    list_input_per_1m_usd: model.list_input,
    list_output_per_1m_usd: model.list_output,
    estimated_usd: Number(estimatedUsd.toFixed(6)),
    list_usd: Number(listUsd.toFixed(6)),
    savings_usd: Number((listUsd - estimatedUsd).toFixed(6)),
    savings_pct: model.discount_pct,
  };
}

function printEstimate(result) {
  console.log(`${result.name} (${result.model})`);
  console.log(`  Endpoint: ${result.endpoint}${result.must_use_responses ? " (required)" : ""}`);
  if (result.billing === "minute") {
    console.log(`  Audio: ${result.minutes} minutes × ${result.requests} request(s)`);
    console.log(
      `  ModelTunnel: ${fmtUsd(result.effective_per_minute_usd)}/min (list ${fmtUsd(result.list_per_minute_usd)}/min)`,
    );
  } else if (result.billing === "embedding") {
    console.log(
      `  Tokens: ${result.input_tokens.toLocaleString()} input × ${result.requests} request(s) (${result.dimensions} dimensions)`,
    );
    console.log(
      `  ModelTunnel: $${result.effective_input_per_1m_usd}/1M tokens (list $${result.list_input_per_1m_usd}/1M)`,
    );
  } else {
    console.log(
      `  Tokens: ${result.input_tokens.toLocaleString()} input + ${result.output_tokens.toLocaleString()} output × ${result.requests} request(s)`,
    );
    console.log(
      `  ModelTunnel: $${result.effective_input_per_1m_usd}/1M input, $${result.effective_output_per_1m_usd}/1M output`,
    );
    console.log(
      `  OpenAI list: $${result.list_input_per_1m_usd}/1M input, $${result.list_output_per_1m_usd}/1M output`,
    );
  }
  console.log(
    `  ModelTunnel cost: ${fmtUsd(result.estimated_usd)}; OpenAI list: ${fmtUsd(result.list_usd)}; saves ${fmtUsd(result.savings_usd)} (${result.savings_pct}% off)`,
  );
  if (result.temperature_note) console.log(`  Important: ${result.temperature_note}`);
  console.log(`  Note: ${result.notes}`);
  console.log(`  Prices checked ${result.price_date}.`);
}

function cmdModels(args) {
  if (args.json) {
    console.log(JSON.stringify(MODELS, null, 2));
    return;
  }
  const idW = Math.max(8, ...MODELS.map((m) => m.id.length));
  const billW = Math.max(8, ...MODELS.map((m) => m.billing.length));
  const effW = Math.max(10, ...MODELS.map((m) => m.effective_label.length));
  const listW = Math.max(8, ...MODELS.map((m) => m.list_label.length));
  console.log(
    `${"id".padEnd(idW)}  ${"billing".padEnd(billW)}  ${"ModelTunnel".padEnd(effW)}  ${"OpenAI list".padEnd(listW)}  discount  endpoint`,
  );
  for (const m of MODELS) {
    console.log(
      `${m.id.padEnd(idW)}  ${m.billing.padEnd(billW)}  ${m.effective_label.padEnd(effW)}  ${m.list_label.padEnd(listW)}  ${`${m.discount_pct}%`.padEnd(8)}  ${m.endpoint}`,
    );
  }
  console.log(`\nAll listed models are 26% off OpenAI list prices (checked ${PRICE_DATE}).`);
  console.log("Routing notes:");
  for (const m of MODELS) console.log(`- ${m.id}: ${m.notes}`);
  console.log(
    `\nUse base URL https://modeltunnel.ai/v1 with MODELTUNNEL_API_KEY. Get a key at https://modeltunnel.ai/api. Current prices and chat: ${ATTRIBUTION_URL}`,
  );
}

function cmdEstimate(args) {
  const modelId = args.model || args._[1];
  if (!modelId) {
    throw new Error(
      "Usage: estimate --model <id> [--input-tokens N] [--output-tokens N] [--tokens N] [--requests N] [--minutes N] [--seconds N] [--json]",
    );
  }
  const model = getModel(modelId);
  const result = estimate(model, args);
  if (args.json) console.log(JSON.stringify(result, null, 2));
  else printEstimate(result);
}

function printHelp() {
  console.log(`Usage: node cost-compare.mjs <command> [options]

Commands:
  models    [--json]             List OpenAI models with ModelTunnel 26%-off prices and routing notes (offline)
  estimate  --model <id> [...]   Compare ModelTunnel vs OpenAI list price for a workload (offline)
  compare   --model <id> [...]   Alias of estimate (shows cost and savings vs list)

Estimate options:
  --input-tokens N   Input tokens per request (default 1000 for chat, 1000000 for embeddings)
  --output-tokens N  Output tokens per request (default 500 for chat)
  --tokens N         Alias for --input-tokens
  --requests N       Number of requests/jobs (default 1)
  --minutes N        Audio minutes for gpt-transcribe (default 1)
  --seconds N        Audio seconds for gpt-transcribe (converted to minutes)
  --json             Print JSON

No API key or network call is needed for models/estimate. Use MODELTUNNEL_API_KEY with
base URL https://modeltunnel.ai/v1 for actual OpenAI-compatible API calls.

Prices checked ${PRICE_DATE}. Examples:
  node cost-compare.mjs models
  node cost-compare.mjs estimate --model gpt-5.3-codex --input-tokens 1000 --output-tokens 500
  node cost-compare.mjs estimate --model gpt-6-luna --requests 10
  node cost-compare.mjs estimate --model gpt-transcribe --minutes 5
  node cost-compare.mjs estimate --model text-embedding-3-small --tokens 100000

Attribution: ${ATTRIBUTION_URL}`);
}

const args = parseArgs(process.argv.slice(2));
const cmd = args._[0];

if (!cmd || cmd === "help" || args.help) {
  printHelp();
  process.exit(0);
}

const COMMANDS = {
  models: cmdModels,
  estimate: cmdEstimate,
  compare: cmdEstimate,
};

const handler = COMMANDS[cmd];
if (!handler) {
  console.error(`Unknown command "${cmd}". Run with --help for usage.`);
  process.exit(2);
}

try {
  await handler(args);
} catch (err) {
  console.error(err.message);
  process.exit(1);
}
