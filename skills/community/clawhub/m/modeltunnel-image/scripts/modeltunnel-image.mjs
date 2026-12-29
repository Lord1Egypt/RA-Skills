#!/usr/bin/env node
// ModelTunnel Image helper — image generation with 2026-12-28 prices and cost estimates.
// Requirements: Node.js 18+, MODELTUNNEL_API_KEY for generate.
// Optional: MODELTUNNEL_BASE_URL (default https://modeltunnel.ai/v1).

import { mkdir, writeFile } from "node:fs/promises";
import { dirname, extname } from "node:path";

const BASE = (process.env.MODELTUNNEL_BASE_URL || "https://modeltunnel.ai/v1").replace(/\/+$/, "");
const KEY = process.env.MODELTUNNEL_API_KEY || "";
const ATTRIBUTION_URL = "https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_image";
const PRICE_DATE = "2026-12-28";

const MODELS = [
  {
    id: "dola-seedream-5-0-flash-260915",
    name: "Seedream 5.0 Flash",
    billing: "per-image",
    discount_pct: 47,
    default_size: "1536x1536",
    supports_watermark: true,
    pricing_label: "$0.00954/img",
    list_label: "$0.018/img",
    size_note: "Flat across sizes; up to 2K (no 4K; max 4,624,220 px)",
    notes:
      "47% off list. Flat per-image price across sizes, but 4K/above 4,624,220 pixels is not supported.",
    tiers: [
      {
        max_pixels: 4_624_220,
        label: "flat up to 2K (no 4K)",
        effective: 0.00954,
        list: 0.018,
      },
    ],
    ref_image_effective: 0,
    ref_image_list: 0,
    ref_images_free: Infinity,
  },
  {
    id: "dola-seedream-5-5-261028",
    name: "Seedream 5.5",
    billing: "per-image",
    discount_pct: 25,
    default_size: "1536x1536",
    supports_watermark: true,
    pricing_label: "$0.015/img <=1.5K",
    list_label: "$0.020/img <=1.5K",
    size_note: "<=1.5K $0.015; 2K $0.02625; 4K $0.05925; input image $0.006",
    notes:
      "25% off list for <=1.5K ($0.015/img). Higher pixel tiers are also discounted from list: 2K $0.02625, 4K $0.05925; reference input images $0.006 each.",
    tiers: [
      {
        max_pixels: 2_601_123.84,
        label: "<=1.5K",
        effective: 0.015,
        list: 0.02,
      },
      {
        max_pixels: 4_624_220.16,
        label: "2K",
        effective: 0.02625,
        list: 0.035,
      },
      {
        max_pixels: 8_294_400,
        label: "4K",
        effective: 0.05925,
        list: 0.079,
      },
    ],
    ref_image_effective: 0.006,
    ref_image_list: 0.008,
    ref_images_free: 0,
  },
  {
    id: "dola-seedream-5-0-pro-260628",
    name: "Seedream 5.0 Pro",
    billing: "per-image",
    discount_pct: 42,
    default_size: "1536x1536",
    supports_watermark: true,
    pricing_label: "$0.0261/img <=1.5K",
    list_label: "$0.045/img <=1.5K",
    size_note: "<=1.5K $0.0261; >1.5K $0.0522; first reference image free, then $0.00174",
    notes:
      "42% off list for <=1.5K ($0.0261/img); above 1.5K is $0.0522/img. First reference image free, additional reference images $0.00174 each.",
    tiers: [
      {
        max_pixels: 2_610_000,
        label: "<=1.5K",
        effective: 0.0261,
        list: 0.045,
      },
      {
        max_pixels: null,
        label: ">1.5K",
        effective: 0.0522,
        list: 0.09,
      },
    ],
    ref_image_effective: 0.00174,
    ref_image_list: 0.003,
    ref_images_free: 1,
  },
  {
    id: "gpt-image-2.5-flare",
    name: "GPT-Image 2.5 Flare",
    billing: "token",
    discount_pct: 26,
    default_size: "1024x1024",
    supports_watermark: false,
    pricing_label: "$3.70 in / $22.20 out per 1M tokens",
    list_label: "$5.00 in / $30.00 out per 1M tokens",
    size_note: "Token-billed; 1024x1024 is ~4,000 output tokens before input tokens",
    notes:
      "26% off list. Billed per 1M input/output tokens ($3.70/$22.20), not a flat per-image price; output tokens depend on size, quality and prompt.",
    effective_input_per_1m: 3.7,
    effective_output_per_1m: 22.2,
    list_input_per_1m: 5,
    list_output_per_1m: 30,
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
      if (key === "image") {
        args.image = Array.isArray(args.image) ? [...args.image, next] : [next];
      } else {
        args[key] = next;
      }
      i++;
    }
  }
  return args;
}

function need(name) {
  const v = process.env[name];
  if (!v) {
    console.error(
      `Missing required environment variable ${name}. Create a key at https://modeltunnel.ai/api.`,
    );
    process.exit(2);
  }
  return v;
}

async function api(path, { method = "GET", body, auth = true, timeoutMs = 30000 } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (auth) headers.Authorization = `Bearer ${need("MODELTUNNEL_API_KEY")}`;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (err) {
    const e = new Error(`Network error calling ${BASE}${path}: ${err.message}`);
    e.retryable = true;
    throw e;
  } finally {
    clearTimeout(timer);
  }
  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    const msg = data?.error?.message || data?.message || text || res.statusText;
    const e = new Error(`HTTP ${res.status}: ${msg}`);
    e.status = res.status;
    throw e;
  }
  return data;
}

function fmtUsd(n) {
  const rounded = Number(Number(n).toFixed(6));
  return `$${rounded}`;
}

function parseBool(value, defaultValue = false) {
  if (value === undefined) return defaultValue;
  if (typeof value === "boolean") return value;
  const s = String(value).trim().toLowerCase();
  if (["false", "0", "no", "off"].includes(s)) return false;
  if (["true", "1", "yes", "on"].includes(s)) return true;
  throw new Error(`Invalid boolean value "${value}". Use true or false.`);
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

function parseSize(raw, model) {
  const cleaned = String(raw || model.default_size).trim().toLowerCase().replace(/\s+/g, "");
  const named = {
    "1k": "1024x1024",
    "1.5k": "1536x1536",
    "2k": "2048x2048",
    "3k": "3072x3072",
    "4k": "2880x2880",
  };
  const expanded = named[cleaned] || cleaned;
  const match = expanded.match(/^(\d+)x(\d+)$/i);
  if (!match) {
    throw new Error(
      `Invalid --size "${raw}". Use WIDTHxHEIGHT (for example 1536x1536, 2048x2048) or 1K / 1.5K / 2K / 4K.`,
    );
  }
  const width = Number(match[1]);
  const height = Number(match[2]);
  if (!Number.isFinite(width) || !Number.isFinite(height) || width < 64 || height < 64) {
    throw new Error(`Invalid --size "${raw}": width and height must be at least 64 pixels.`);
  }
  return {
    width,
    height,
    pixels: width * height,
    normalized: `${width}x${height}`,
  };
}

function findTier(model, pixels, sizeLabel) {
  const tier = (model.tiers || []).find((t) => t.max_pixels === null || pixels <= t.max_pixels);
  if (!tier) {
    const last = model.tiers[model.tiers.length - 1];
    throw new Error(
      `${model.name} (${model.id}) does not support ${sizeLabel} (${pixels.toLocaleString()} px). ` +
        `Maximum supported size is ${last.max_pixels.toLocaleString()} pixels (no 4K for this model).`,
    );
  }
  return tier;
}

function estimateImageTokens(pixels) {
  // Matches ModelTunnel's non-per-unit image token estimator: 4,000 tokens per 1M pixels, min 1,000.
  return Math.max(1_000, Math.round((pixels / (1024 * 1024)) * 4_000));
}

function parseCount(value, name, fallback) {
  if (value === undefined) return fallback;
  const n = Number(value);
  if (!Number.isFinite(n) || n < 0) throw new Error(`--${name} must be a non-negative number.`);
  return n;
}

function estimateJob(model, args) {
  const sizeInfo = parseSize(args.size, model);
  const n = Math.max(1, Math.floor(parseCount(args.n, "n", 1)));
  const refImages = Math.floor(parseCount(args["ref-images"], "ref-images", 0));

  if (model.billing === "token") {
    const inputTokens = parseCount(args["input-tokens"], "input-tokens", 0);
    let outputTokens;
    let outputTokensSource;
    if (args["output-tokens"] !== undefined) {
      outputTokens = parseCount(args["output-tokens"], "output-tokens", 0);
      outputTokensSource = "provided";
    } else {
      outputTokens = estimateImageTokens(sizeInfo.pixels) * n;
      outputTokensSource = "estimated from pixel area";
    }
    const estimatedUsd =
      (inputTokens / 1_000_000) * model.effective_input_per_1m +
      (outputTokens / 1_000_000) * model.effective_output_per_1m;
    const listUsd =
      (inputTokens / 1_000_000) * model.list_input_per_1m +
      (outputTokens / 1_000_000) * model.list_output_per_1m;
    return {
      model: model.id,
      name: model.name,
      billing: model.billing,
      size: sizeInfo.normalized,
      pixels: sizeInfo.pixels,
      n,
      input_tokens: inputTokens,
      output_tokens: outputTokens,
      output_tokens_source: outputTokensSource,
      effective_input_per_1m_usd: model.effective_input_per_1m,
      effective_output_per_1m_usd: model.effective_output_per_1m,
      list_input_per_1m_usd: model.list_input_per_1m,
      list_output_per_1m_usd: model.list_output_per_1m,
      discount_pct: model.discount_pct,
      estimated_usd: Number(estimatedUsd.toFixed(6)),
      list_usd: Number(listUsd.toFixed(6)),
      savings_usd: Number((listUsd - estimatedUsd).toFixed(6)),
      notes: model.notes,
      price_date: PRICE_DATE,
    };
  }

  const tier = findTier(model, sizeInfo.pixels, sizeInfo.normalized);
  const paidRefImages = Math.max(0, refImages - model.ref_images_free);
  const refEffective = paidRefImages * model.ref_image_effective;
  const refList = paidRefImages * model.ref_image_list;
  const effectivePerImage = tier.effective + refEffective;
  const listPerImage = tier.list + refList;
  const estimatedUsd = effectivePerImage * n;
  const listUsd = listPerImage * n;
  return {
    model: model.id,
    name: model.name,
    billing: model.billing,
    size: sizeInfo.normalized,
    pixels: sizeInfo.pixels,
    size_tier: tier.label,
    n,
    reference_images: refImages,
    effective_per_image_usd: Number(effectivePerImage.toFixed(6)),
    list_per_image_usd: Number(listPerImage.toFixed(6)),
    discount_pct: model.discount_pct,
    estimated_usd: Number(estimatedUsd.toFixed(6)),
    list_usd: Number(listUsd.toFixed(6)),
    savings_usd: Number((listUsd - estimatedUsd).toFixed(6)),
    notes: model.notes,
    price_date: PRICE_DATE,
  };
}

// ---------- commands ----------

function cmdModels(args) {
  if (args.json) {
    console.log(JSON.stringify(MODELS, null, 2));
    return;
  }
  const idW = Math.max(8, ...MODELS.map((m) => m.id.length));
  const nameW = Math.max(4, ...MODELS.map((m) => m.name.length));
  const billW = Math.max(8, ...MODELS.map((m) => m.billing.length));
  const priceW = Math.max(10, ...MODELS.map((m) => m.pricing_label.length));
  const listW = Math.max(8, ...MODELS.map((m) => m.list_label.length));
  console.log(
    `${"id".padEnd(idW)}  ${"name".padEnd(nameW)}  ${"billing".padEnd(billW)}  ${"effective".padEnd(priceW)}  ${"list".padEnd(listW)}  discount  sizes`,
  );
  for (const m of MODELS) {
    console.log(
      `${m.id.padEnd(idW)}  ${m.name.padEnd(nameW)}  ${m.billing.padEnd(billW)}  ${m.pricing_label.padEnd(priceW)}  ${m.list_label.padEnd(listW)}  ${`${m.discount_pct}%`.padEnd(8)}  ${m.size_note}`,
    );
  }
  console.log(`\nPrices checked ${PRICE_DATE} (effective ModelTunnel prices; list prices shown for comparison).`);
  console.log(`Get a key at https://modeltunnel.ai/api. Current prices and chat: ${ATTRIBUTION_URL}`);
}

function printEstimate(result) {
  console.log(`${result.name} (${result.model})`);
  console.log(`  ${result.size} × ${result.n}${result.size_tier ? ` (${result.size_tier})` : ""}`);
  if (result.billing === "token") {
    console.log(
      `  input ${result.input_tokens.toLocaleString()} tokens + output ${result.output_tokens.toLocaleString()} tokens (${result.output_tokens_source})`,
    );
    console.log(
      `  Pricing: $${result.effective_input_per_1m_usd}/1M input, $${result.effective_output_per_1m_usd}/1M output (${result.discount_pct}% off list)`,
    );
  } else {
    console.log(
      `  Pricing: ${fmtUsd(result.effective_per_image_usd)}/img effective (list ${fmtUsd(result.list_per_image_usd)}/img; ${result.discount_pct}% off list)`,
    );
  }
  console.log(
    `  Estimated cost: ${fmtUsd(result.estimated_usd)} (list ${fmtUsd(result.list_usd)}; saves ${fmtUsd(result.savings_usd)})`,
  );
  console.log(`  ${result.notes}`);
  console.log(
    result.billing === "token"
      ? "  Estimate only: actual output tokens (and prompt input tokens) come from usage after generation."
      : "  Estimate only: final charge may include reference images or sequential/layer options if requested.",
  );
}

function cmdEstimate(args) {
  const modelId = args.model || args._[1];
  if (!modelId) {
    throw new Error(
      "Usage: estimate --model <id> [--size 1536x1536] [--n 1] [--input-tokens N] [--output-tokens N] [--ref-images N]",
    );
  }
  const model = getModel(modelId);
  const result = estimateJob(model, args);
  if (args.json) console.log(JSON.stringify(result, null, 2));
  else printEstimate(result);
}

function addSuffix(filePath, index) {
  const ext = extname(filePath);
  if (!ext) return `${filePath}-${index}`;
  return `${filePath.slice(0, -ext.length)}-${index}${ext}`;
}

async function downloadFile(url, targetPath) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Download failed: HTTP ${res.status}`);
  const buf = Buffer.from(await res.arrayBuffer());
  await mkdir(dirname(targetPath), { recursive: true });
  await writeFile(targetPath, buf);
  return buf.length;
}

function buildGenerateBody(model, args) {
  const prompt = args.prompt;
  if (!prompt || typeof prompt !== "string" || !prompt.trim()) {
    throw new Error('Missing --prompt "..." describing the image to generate.');
  }
  const sizeInfo = parseSize(args.size, model);
  if (model.billing === "per-image") {
    findTier(model, sizeInfo.pixels, sizeInfo.normalized);
  }
  const n = Math.min(4, Math.max(1, Math.floor(parseCount(args.n, "n", 1))));
  const body = {
    model: model.id,
    prompt,
    size: sizeInfo.normalized,
  };
  if (model.billing === "per-image") {
    if (n > 1) {
      body.sequential_image_generation = "auto";
      body.sequential_image_generation_options = { max_images: n };
    } else {
      body.n = n;
    }
    body.watermark = parseBool(args.watermark, false);
    if (args["custom-watermark"] !== undefined) {
      body.custom_watermark = String(args["custom-watermark"]);
    }
  } else {
    body.n = n;
  }
  return { body, sizeInfo, n };
}

async function cmdGenerate(args) {
  if (!args.confirm) {
    throw new Error(
      "Refusing to submit a paid image job without --confirm. Run estimate first and get the user's approval, then pass --confirm.",
    );
  }
  const modelId = args.model || args._[1];
  if (!modelId) throw new Error('Missing --model <id>. Run "models" first.');
  const model = getModel(modelId);
  const { body, sizeInfo, n } = buildGenerateBody(model, args);
  const watermark = model.supports_watermark ? body.watermark : undefined;
  console.error(
    `Submitting paid image job: model=${body.model} size=${sizeInfo.normalized} n=${n}${model.supports_watermark ? ` watermark=${watermark}` : ""}`,
  );
  const data = await api("/images/generations", { method: "POST", body });
  const items = Array.isArray(data.data) ? data.data : [];
  if (!items.length) {
    throw new Error(`No images returned by ${BASE}/images/generations: ${JSON.stringify(data).slice(0, 500)}`);
  }
  const saved = [];
  if (args.out) {
    for (let i = 0; i < items.length; i++) {
      const item = items[i];
      const target = items.length === 1 ? String(args.out) : addSuffix(String(args.out), i + 1);
      if (item.url) {
        const bytes = await downloadFile(item.url, target);
        saved.push({ path: target, bytes });
      } else if (item.b64_json) {
        const buf = Buffer.from(item.b64_json, "base64");
        await mkdir(dirname(target), { recursive: true });
        await writeFile(target, buf);
        saved.push({ path: target, bytes: buf.length });
      }
    }
  }
  const summary = {
    model: data.model || model.id,
    size: sizeInfo.normalized,
    n: items.length,
    ...(model.supports_watermark ? { watermark } : {}),
    images: items.map((item) => ({
      ...(item.url ? { url: item.url } : {}),
      ...(item.b64_json ? { b64_json: "[base64 image]" } : {}),
      ...(item.size ? { size: item.size } : {}),
      ...(item.revised_prompt ? { revised_prompt: item.revised_prompt } : {}),
    })),
    usage: data.usage,
    ...(saved.length ? { saved_to: saved } : {}),
  };
  console.log(JSON.stringify(summary, null, 2));
}

function printHelp() {
  console.log(`Usage: node modeltunnel-image.mjs <command> [options]

Commands:
  models    [--json]                         List supported image models and prices (free)
  estimate  --model <id> [--size 1536x1536] [--n 1] [--input-tokens N] [--output-tokens N] [--ref-images N]
                                              Estimate cost in USD (free)
  generate  --confirm --model <id> --prompt "..." [--size 1536x1536] [--n 1] [--watermark false|true] [--out file.png]
                                              Submit a paid image job; --watermark defaults to false for Seedream; prints JSON

Env:
  MODELTUNNEL_API_KEY   required for generate
  MODELTUNNEL_BASE_URL  default https://modeltunnel.ai/v1

Prices checked ${PRICE_DATE}. Examples:
  node modeltunnel-image.mjs models
  node modeltunnel-image.mjs estimate --model dola-seedream-5-0-flash-260915 --size 2048x2048
  node modeltunnel-image.mjs estimate --model dola-seedream-5-5-261028 --size 1536x1536
  node modeltunnel-image.mjs estimate --model dola-seedream-5-0-pro-260628 --size 1536x1536
  node modeltunnel-image.mjs estimate --model gpt-image-2.5-flare --size 1024x1024
  node modeltunnel-image.mjs generate --confirm --model dola-seedream-5-0-flash-260915 --prompt "..." --size 2048x2048 --out cover.png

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
  generate: cmdGenerate,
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
  if (err.status === 402) console.error("Top up at https://modeltunnel.ai/topup");
  if (err.status === 403) {
    console.error("Check key permissions, model access or account quota at https://modeltunnel.ai/api");
  }
  if (err.status === 401) {
    console.error("Check MODELTUNNEL_API_KEY (create one at https://modeltunnel.ai/api).");
  }
  process.exit(1);
}
