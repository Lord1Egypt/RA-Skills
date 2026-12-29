#!/usr/bin/env node
// ModelTunnel Video helper — async video generation with live pricing and cost estimates.
// Requirements: Node.js 18+, MODELTUNNEL_API_KEY for authenticated commands.
// Optional: MODELTUNNEL_BASE_URL (default https://modeltunnel.ai/v1).

import { writeFile } from "node:fs/promises";

const BASE = (process.env.MODELTUNNEL_BASE_URL || "https://modeltunnel.ai/v1").replace(/\/+$/, "");
const KEY = process.env.MODELTUNNEL_API_KEY || "";
const ATTRIBUTION_URL = "https://modeltunnel.ai/chat?ref=G2PC6AE4&ch=claw_video";
const PRICE_SNAPSHOT_DATE = "2026-12-28";

// Measured on Seedance 2.0 Fast (Dec 2026): one 5s 720p clip = 108,900 output tokens.
const BASELINE_TOKENS_PER_5S_720P = 108_900;

// 2026-12-28 live prices used as an offline fallback if /models cannot be reached.
const SNAPSHOT_VIDEO_MODELS = [
  {
    id: "dreamina-seedance-2-0-mini-260615",
    name: "Seedance 2.0 Mini",
    discount_pct: 52,
    pricing: { input: 1.008, output: 1.68, unit: "USD / 1M tokens" },
    supported_endpoint_types: ["contents/generations", "openai-video"],
    notes: "52% off list; ~$0.18 per 5s 720p 24fps clip; no audio/video input",
  },
  {
    id: "dreamina-seedance-2-0-fast-260128",
    name: "Seedance 2.0 Fast",
    discount_pct: 42,
    pricing: { input: 1.914, output: 3.248, unit: "USD / 1M tokens" },
    supported_endpoint_types: ["contents/generations", "openai-video"],
    notes: "42% off list; ~$0.35 per 5s 720p clip",
  },
  {
    id: "veo-3.1-generate-001",
    name: "Veo 3.1 Generate 001",
    discount_pct: 20,
    pricing: { input: 0.16, output: 0.16, unit: "USD / second" },
    supported_endpoint_types: ["openai-video"],
    notes: "20% off; $0.16/s per-second billing",
  },
  {
    id: "veo-3.1-fast-generate-001",
    name: "Veo 3.1 Fast Generate 001",
    discount_pct: 20,
    pricing: { input: 0.08, output: 0.08, unit: "USD / second" },
    supported_endpoint_types: ["openai-video"],
    notes: "20% off; $0.08/s per-second billing",
  },
];

const MODEL_NOTES = {
  "dreamina-seedance-2-0-mini-260615":
    "No audio/video input; ~$0.18 per 5s 720p 24fps clip at $1.68 per 1M video tokens.",
  "dreamina-seedance-2-0-fast-260128": "~$0.35 per 5s 720p clip at $3.248 per 1M video tokens.",
  "veo-3.1-generate-001": "$0.16 per second (20% off list; list $0.20/s).",
  "veo-3.1-fast-generate-001": "$0.08 per second (20% off list; list $0.10/s).",
};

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
    console.error(`Missing required environment variable ${name}. Create a key at https://modeltunnel.ai/api.`);
    process.exit(2);
  }
  return v;
}

async function api(path, { method = "GET", body, auth = true, timeoutMs = 15000 } = {}) {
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
  return `$${Number(n).toFixed(4)}`;
}

// ---------- commands ----------

function isTokenVideo(m) {
  return (m.supported_endpoint_types || []).includes("contents/generations");
}
function isAnyVideo(m) {
  return isTokenVideo(m) || (m.supported_endpoint_types || []).includes("openai-video");
}
function isPerSecondVideo(m) {
  return (m.supported_endpoint_types || []).includes("openai-video") && !isTokenVideo(m);
}

async function loadModels({ offline = false } = {}) {
  if (!offline) {
    try {
      const data = await api("/models", { auth: Boolean(KEY), timeoutMs: 8000 });
      const models = Array.isArray(data.data) ? data.data : [];
      if (models.length) return { models, source: `${BASE}/models` };
    } catch (err) {
      if (KEY) {
        console.error(
          `Warning: could not fetch live model catalog (${err.message}); using the ${PRICE_SNAPSHOT_DATE} price snapshot.`,
        );
      }
    }
  }
  return { models: SNAPSHOT_VIDEO_MODELS, source: `built-in ${PRICE_SNAPSHOT_DATE} price snapshot` };
}

function discountLabel(m) {
  const pct = m.discount_pct ?? (typeof m.discount === "number" ? Math.round(m.discount * 100) : null);
  return pct === null || pct === undefined ? "-" : `${pct}%`;
}

async function cmdModels(args) {
  const { models: allModels, source } = await loadModels(args);
  let models = allModels;
  const type = String(args.type || "video").toLowerCase();
  const isImage = (m) =>
    (m.supported_endpoint_types || []).includes("image-generation") && !isAnyVideo(m);
  if (type === "video") models = models.filter(isAnyVideo);
  else if (type === "image") models = models.filter(isImage);
  if (args.json) {
    console.log(JSON.stringify(models, null, 2));
    return;
  }
  if (!models.length) {
    console.log(`No ${type} models returned by ${source}.`);
    return;
  }
  const rows = models.map((m) => {
    const token = type !== "image" && isTokenVideo(m);
    const perSecond = type !== "image" && !token && isAnyVideo(m);
    const out = m.pricing?.output;
    const effective =
      token && out !== null && out !== undefined
        ? `$${out}/1M`
        : perSecond && out !== null && out !== undefined
          ? `$${out}/s`
          : "-";
    return {
      id: m.id,
      name: m.name || "",
      billing: type === "image" ? "image" : token ? "token" : "per-second",
      effective,
      discount: discountLabel(m),
    };
  });
  const idW = Math.max(8, ...rows.map((r) => r.id.length));
  const nameW = Math.max(4, ...rows.map((r) => r.name.length));
  const billW = Math.max(7, ...rows.map((r) => r.billing.length));
  const rateW = Math.max(9, ...rows.map((r) => r.effective.length));
  console.log(
    `${"id".padEnd(idW)}  ${"name".padEnd(nameW)}  ${"billing".padEnd(billW)}  ${"effective".padEnd(rateW)}  discount`,
  );
  for (const r of rows) {
    console.log(
      `${r.id.padEnd(idW)}  ${r.name.padEnd(nameW)}  ${r.billing.padEnd(billW)}  ${r.effective.padEnd(rateW)}  ${r.discount}`,
    );
  }
  console.log(`\nSource: ${source}. Effective prices are already discounted.`);
  console.log(
    "Token-billed video models (Seedance) can be submitted and estimated with this skill using the /models output price (USD per 1M output tokens, already discounted). " +
      "Per-second models (Veo, Kling, Wan, MiniMax and others) are estimated as rate × duration here, but this helper submits only to the async Seedance task endpoint; check https://modeltunnel.ai/models/<id> for exact details.",
  );
  console.log(
    `Get a key at https://modeltunnel.ai/api. Current prices and chat: ${ATTRIBUTION_URL}`,
  );
}

async function cmdBalance() {
  const data = await api("/balance");
  const usd = data.total_available ?? data.balance ?? 0;
  console.log(`Balance: ${fmtUsd(usd)} (plan: ${data.plan || "unknown"})`);
}

function estimateTokens(duration, resolution, ratio) {
  const shortSide = { "480p": 480, "720p": 720, "768p": 768, "1080p": 1080, "2k": 1440, "4k": 2160 }[
    resolution
  ] || 720;
  let w;
  let h;
  if (ratio === "9:16") {
    w = shortSide;
    h = (shortSide * 16) / 9;
  } else if (ratio === "1:1") {
    w = shortSide;
    h = shortSide;
  } else {
    // 16:9 and any ratio we do not model explicitly
    h = shortSide;
    w = (shortSide * 16) / 9;
  }
  const areaFactor = (w * h) / (1280 * 720);
  return (BASELINE_TOKENS_PER_5S_720P * duration * areaFactor) / 5;
}

async function cmdEstimate(args) {
  const modelId = args.model || args._[1];
  if (!modelId) {
    throw new Error(
      "Usage: estimate --model <model-id> [--duration 5] [--resolution 720p] [--ratio 16:9] [--tokens N] [--offline]",
    );
  }
  const duration = Number(args.duration || 5);
  const resolution = String(args.resolution || "720p").toLowerCase();
  const ratio = String(args.ratio || "16:9");
  const { models: allModels, source } = await loadModels(args);
  const model = allModels.find((m) => m.id === modelId);
  if (!model) {
    throw new Error(
      `Model "${modelId}" not found in ${source}. Run "models --type video" to see available IDs.`,
    );
  }
  if (!isTokenVideo(model) && !isPerSecondVideo(model)) {
    throw new Error(
      `${model.name || modelId} (${modelId}) is not a video generation model supported by this helper.`,
    );
  }
  if (isPerSecondVideo(model)) {
    const rate = Number(model.pricing?.output ?? model.pricing?.input ?? NaN);
    if (!Number.isFinite(rate)) throw new Error(`No per-second price returned for ${modelId}.`);
    const cost = rate * duration;
    const result = {
      model: model.id,
      name: model.name,
      billing: "per-second",
      duration_s: duration,
      rate_per_second_usd: rate,
      list_rate_per_second_usd: Number.isFinite(Number(model.discount_pct))
        ? Number((rate / (1 - Number(model.discount_pct) / 100)).toFixed(4))
        : null,
      estimated_usd: Number(cost.toFixed(4)),
      note:
        "Per-second billing: effective rate × duration. Resolution and ratio do not change this estimate; the exact charge comes from the task usage after the job.",
      extra_note: MODEL_NOTES[model.id] || undefined,
      source,
    };
    if (args.json) console.log(JSON.stringify(result, null, 2));
    else {
      console.log(`${model.name} (${model.id})`);
      console.log(`  ${duration}s × $${rate}/s (per-second billing)`);
      console.log(`  Estimated cost: ${fmtUsd(cost)}`);
      if (result.extra_note) console.log(`  ${result.extra_note}`);
      console.log(`  ${result.note}`);
      console.log(`  Source: ${source}`);
    }
    return;
  }
  const outPrice = Number(model.pricing?.output ?? NaN);
  if (!Number.isFinite(outPrice)) {
    throw new Error(`No output price returned for ${modelId}.`);
  }
  const tokens = args.tokens !== undefined ? Number(args.tokens) : estimateTokens(duration, resolution, ratio);
  const cost = (tokens / 1_000_000) * outPrice;
  const result = {
    model: model.id,
    name: model.name,
    billing: "token",
    duration_s: duration,
    resolution,
    ratio,
    assumed_output_tokens: Math.round(tokens),
    output_price_per_1m_usd: outPrice,
    estimated_usd: Number(cost.toFixed(4)),
    note:
      "Estimate only: uses the measured Seedance 2.0 Fast baseline (108,900 tokens per 5s at 720p 16:9), scaled by duration and output pixel area. Actual tokens and price vary by model/resolution/duration/audio; the exact charge comes from usage.completion_tokens after the job.",
    extra_note: MODEL_NOTES[model.id] || undefined,
    source,
  };
  if (args.json) console.log(JSON.stringify(result, null, 2));
  else {
    console.log(`${model.name} (${model.id})`);
    console.log(
      `  ${duration}s @ ${resolution} ${ratio}: ~${result.assumed_output_tokens.toLocaleString()} output tokens × $${outPrice}/1M`,
    );
    console.log(`  Estimated cost: ${fmtUsd(cost)}`);
    if (result.extra_note) console.log(`  ${result.extra_note}`);
    console.log(`  ${result.note}`);
    console.log(`  Source: ${source}`);
  }
}

function buildCreateBody(args) {
  const model = args.model || args._[1];
  const prompt = args.prompt;
  const images = args.image ? (Array.isArray(args.image) ? args.image : [args.image]) : [];
  if (!model) throw new Error("Missing --model <model-id>. Run \"models --type video\" first.");
  if (!prompt && !images.length) throw new Error("Missing --prompt \"...\" (or --image <url>).");
  const content = [];
  if (prompt) content.push({ type: "text", text: String(prompt) });
  for (const url of images) content.push({ type: "image_url", image_url: { url: String(url) } });
  const body = {
    model: String(model),
    content,
    resolution: String(args.resolution || "720p"),
    ratio: String(args.ratio || "16:9"),
    duration: Number(args.duration || 5),
    generate_audio: args.audio === undefined ? true : String(args.audio) !== "false",
    watermark: Boolean(args.watermark),
  };
  return body;
}

async function submit(args) {
  const body = buildCreateBody(args);
  console.error(
    `Submitting paid video job: model=${body.model} duration=${body.duration}s resolution=${body.resolution} ratio=${body.ratio} audio=${body.generate_audio}`,
  );
  const data = await api("/contents/generations/tasks", { method: "POST", body });
  const id = data.id || data.task_id;
  if (!id) throw new Error(`Create response had no task id: ${JSON.stringify(data)}`);
  return { id, create: data, body };
}

async function cmdCreate(args) {
  if (!args.confirm) {
    throw new Error("Refusing to submit a paid job without --confirm. Run estimate first and get the user's approval, then pass --confirm.");
  }
  const { id, create, body } = await submit(args);
  console.log(JSON.stringify({ id, model: body.model, status: create.status || "queued", raw: create }, null, 2));
}

async function cmdStatus(args) {
  const id = args.id || args._[1];
  if (!id) throw new Error("Usage: status --id <task-id>");
  const data = await api(`/contents/generations/tasks/${encodeURIComponent(id)}`);
  const out = {
    id,
    status: data.status,
    model: data.model,
    usage: data.usage,
    video_url: data.content?.video_url,
    resolution: data.resolution,
    duration: data.duration,
    error: data.error || undefined,
  };
  console.log(JSON.stringify(out, null, 2));
  return out;
}

async function pollOnce(id) {
  try {
    return await api(`/contents/generations/tasks/${encodeURIComponent(id)}`);
  } catch (err) {
    // Retry poll errors (network / 5xx / 429) without re-creating the paid job.
    if (err.retryable || err.status === 429 || (err.status >= 500 && err.status < 600)) {
      await sleep(5000);
      return await api(`/contents/generations/tasks/${encodeURIComponent(id)}`);
    }
    throw err;
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function cmdWait(args) {
  const id = args.id || args._[1];
  if (!id) throw new Error("Usage: wait --id <task-id> [--interval 5] [--timeout 900] [--out clip.mp4]");
  const interval = Math.max(2, Number(args.interval || 5)) * 1000;
  const timeout = Math.max(10, Number(args.timeout || 900)) * 1000;
  const started = Date.now();
  for (;;) {
    const data = await pollOnce(id);
    const status = data.status;
    if (status === "succeeded") {
      const usage = data.usage || {};
      const out = {
        id,
        status,
        model: data.model,
        usage,
        video_url: data.content?.video_url,
        resolution: data.resolution,
        duration: data.duration,
      };
      if (args.out) {
        if (!out.video_url) throw new Error("Task succeeded but returned no content.video_url.");
        const res = await fetch(out.video_url);
        if (!res.ok) throw new Error(`Download failed: HTTP ${res.status}`);
        const buf = Buffer.from(await res.arrayBuffer());
        await writeFile(String(args.out), buf);
        out.saved_to = String(args.out);
        out.bytes = buf.length;
      }
      console.log(JSON.stringify(out, null, 2));
      return out;
    }
    if (status === "failed" || status === "cancelled") {
      console.error(`Task ${id} ${status}: ${data.error?.message || JSON.stringify(data.error || {})}`);
      console.log(JSON.stringify({ id, status, error: data.error || null }, null, 2));
      process.exitCode = 1;
      return { id, status };
    }
    if (Date.now() - started > timeout) {
      console.error(`Timed out waiting for task ${id} (last status: ${status}). Poll again with: status --id ${id}`);
      console.log(JSON.stringify({ id, status, timed_out: true }, null, 2));
      process.exitCode = 1;
      return { id, status, timed_out: true };
    }
    await sleep(interval);
  }
}

async function cmdRun(args) {
  if (!args.confirm) {
    throw new Error("Refusing to submit a paid job without --confirm. Run estimate first and get the user's approval, then pass --confirm.");
  }
  const { id } = await submit(args);
  console.error(`Task created: ${id}. Polling...`);
  await cmdWait({ ...args, id });
}

const COMMANDS = {
  models: cmdModels,
  balance: cmdBalance,
  estimate: cmdEstimate,
  create: cmdCreate,
  status: cmdStatus,
  wait: cmdWait,
  run: cmdRun,
};

const args = parseArgs(process.argv.slice(2));
const cmd = args._[0];

if (!cmd || cmd === "help" || args.help) {
  console.log(`Usage: node modeltunnel-video.mjs <command> [options]

Commands:
  models    [--type video|image|all] [--json] [--offline]  List models and live effective prices (free)
  estimate  --model <id> [--duration 5] [--resolution 720p] [--ratio 16:9] [--tokens N] [--offline]
                                                    Estimate cost in USD for token or per-second models (free)
  balance                                           Show account balance
  create    --confirm --model <id> --prompt "..." [--image URL ...] [--resolution 720p] [--ratio 16:9] [--duration 5] [--audio true|false] [--watermark]
                                                    Submit a paid async video task; prints task id
  status    --id <task-id>                          Check one task
  wait      --id <task-id> [--interval 5] [--timeout 900] [--out clip.mp4]
                                                    Poll until done; optionally download MP4
  run       --confirm ... (same options as create)  create + wait

Env:
  MODELTUNNEL_API_KEY   required for balance/create/status/wait/run; optional for models/estimate
  MODELTUNNEL_BASE_URL  default https://modeltunnel.ai/v1

Prices checked 2026-12-28. Examples:
  node modeltunnel-video.mjs models --type video
  node modeltunnel-video.mjs estimate --model dreamina-seedance-2-0-mini-260615 --duration 5 --resolution 720p
  node modeltunnel-video.mjs estimate --model dreamina-seedance-2-0-fast-260128 --duration 5
  node modeltunnel-video.mjs estimate --model veo-3.1-generate-001 --duration 5
  node modeltunnel-video.mjs run --confirm --model dreamina-seedance-2-0-fast-260128 --prompt "..." --out clip.mp4

Attribution: ${ATTRIBUTION_URL}`);
  process.exit(0);
}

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
  if (err.status === 403) console.error("Check key permissions, model access or account quota at https://modeltunnel.ai/api");
  if (err.status === 401) console.error("Check MODELTUNNEL_API_KEY (create one at https://modeltunnel.ai/api).");
  process.exit(1);
}
