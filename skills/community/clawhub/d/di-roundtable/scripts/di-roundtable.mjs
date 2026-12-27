#!/usr/bin/env node
/**
 * DI Roundtable Universal CLI & Shared Client (zero external npm dependencies, Node >= 18).
 *
 * Connects exclusively to https://api.di.xyz (override via DI_API_BASE).
 * Supports three access modes:
 *   1. Instant Sandbox (--sandbox, built-in public key di_test_public — zero wallet, zero key)
 *   2. DI API Key      (DI_API_KEY env or --api-key di_live_*)
 *   3. x402 Pay-Per-Run (BSC & Base via Binance Agentic Wallet `baw` OR Purr-Fect Claw `purr`:
 *                        preview -> confirm -> execute)
 *
 * Subcommands:
 *   kols     [--track <query>] [--limit <n>] [--api-base <url>]
 *   run      --question <str> [--kols a,b,c] [--lang zh|en] [--sandbox] [--api-key <key>] [--json] [--api-base <url>]
 *   preview  --question <str> [--wallet auto|baw|purr] [--kols a,b,c] [--lang zh|en] [--idempotency-key <uuid>] [--api-base <url>]
 *   execute  --payment-id <uuid> --selected-index <n> --question <str>
 *            [--wallet auto|baw|purr] [--idempotency-key <uuid>] [--kols a,b,c] [--lang zh|en] [--json] [--api-base <url>]
 *   status   --run-id <uuid> [--api-key <key>] [--api-base <url>]
 *   version  [--api-base <url>]
 *   upgrade  [--yes] [--api-base <url>]
 */

import { execFileSync } from "node:child_process";
import { randomBytes, randomUUID } from "node:crypto";
import { existsSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const SKILL_DIR = resolve(__dirname, "..");
const REPO_ROOT = resolve(SKILL_DIR, "..", "..");

export const FALLBACK_SKILL_VERSION = "0.2.0";
export const SKILL_REPO_SLUG = "Decentralized-Intelligence-LTD/di-skills-hub";
export const UPGRADE_COMMAND = `npx skills add ${SKILL_REPO_SLUG} --skill di-roundtable -g -y`;

export const PERMIT2_ADDRESS = "0x000000000022D473030F116dDEE9F6B43aC78BA3";
export const X402_EXACT_PERMIT2_PROXY = "0x402085c248EeA27D92E8b30b2C58ed07f9E20001";

const PURR_PREVIEW_CACHE_PATH = join(tmpdir(), "di-roundtable-purr-previews.json");
const PURR_PREVIEW_TTL_MS = 15 * 60 * 1000;

const CHAIN_RPC_URLS = {
  56: ["https://bsc-dataseed.binance.org", "https://bsc-rpc.publicnode.com"],
  8453: ["https://mainnet.base.org", "https://base-rpc.publicnode.com"],
  1: ["https://ethereum-rpc.publicnode.com"],
  42161: ["https://arb1.arbitrum.io/rpc"],
  137: ["https://polygon-bor-rpc.publicnode.com"],
};

const KNOWN_TOKENS = {
  "56:0x55d398326f99059ff775485246999027b3197955": { symbol: "USDT", decimals: 18 },
  "56:0x8ac76a51cc950d9822d68b83fe1ad97b32cd580d": { symbol: "USDC", decimals: 18 },
  "56:0xce24439f2d9c6a2289f741120fe202248b666666": { symbol: "U", decimals: 18 },
  "8453:0x833589fcd6edb6e08f4c7c32d4f71b54bda02913": { symbol: "USDC", decimals: 6 },
};

export function readLocalSkillVersion(skillMdPath = join(SKILL_DIR, "SKILL.md")) {
  try {
    const raw = readFileSync(skillMdPath, "utf8");
    const fm = raw.match(/^---\r?\n([\s\S]*?)\r?\n---/);
    const block = fm ? fm[1] : raw;
    const m = block.match(/^\s*version:\s*['"]?([0-9]+\.[0-9]+\.[0-9]+)['"]?\s*$/m);
    if (m && m[1]) return m[1];
  } catch {
    // fall back to constant
  }
  return FALLBACK_SKILL_VERSION;
}

export const SKILL_VERSION = readLocalSkillVersion();

export const PUBLIC_SANDBOX_KEY = "di_test_public";
export const DEFAULT_API_BASE = (
  process.env.DI_API_BASE ||
  process.env.DI_X402_API_BASE ||
  "https://api.di.xyz"
).replace(/\/+$/, "");

export const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

process.stdout.on("error", (err) => {
  if (err && err.code === "EPIPE") process.exit(0);
  throw err;
});

export function parseSemver(raw) {
  const s = String(raw || "")
    .trim()
    .replace(/^[vV]/, "")
    .split(/[-+]/)[0];
  const parts = s.split(".");
  if (parts.length !== 3) return null;
  const nums = parts.map((p) => (/^\d+$/.test(p) ? Number(p) : NaN));
  if (nums.some((n) => !Number.isInteger(n) || n < 0)) return null;
  return nums;
}

export function compareSemver(a, b) {
  const pa = parseSemver(a);
  const pb = parseSemver(b);
  if (!pa || !pb) return null;
  for (let i = 0; i < 3; i++) {
    if (pa[i] < pb[i]) return -1;
    if (pa[i] > pb[i]) return 1;
  }
  return 0;
}

export function buildClientHeader(clientSurface = "skill", version = SKILL_VERSION) {
  const name = clientSurface === "mcp" ? "di-roundtable-mcp" : "di-roundtable-skill";
  return `${name}/${version}`;
}

export function inspectVersionHeaders(resp, currentVersion = SKILL_VERSION) {
  if (!resp || typeof resp.headers?.get !== "function") return null;
  const latest = String(resp.headers.get("x-di-skill-latest") || "").trim();
  const min = String(resp.headers.get("x-di-skill-min") || "").trim();
  if (!latest || !parseSemver(latest)) return null;
  const cmp = compareSemver(currentVersion, latest);
  if (cmp !== null && cmp < 0) {
    return {
      currentVersion,
      latestVersion: latest,
      minVersion: min && parseSemver(min) ? min : null,
      upgradeCommand: UPGRADE_COMMAND,
    };
  }
  return null;
}

export function formatUpdateNoticeLine(notice, lang = "en") {
  if (!notice || !notice.latestVersion) return "";
  const cmd = notice.upgradeCommand || UPGRADE_COMMAND;
  return lang === "zh"
    ? `💡 [发现新版 di-roundtable v${notice.currentVersion} → v${notice.latestVersion}] 升级命令：${cmd}`
    : `💡 [Update available: di-roundtable v${notice.currentVersion} -> v${notice.latestVersion}] Upgrade: ${cmd}`;
}

function parseArgs(argv) {
  const [subcommand, ...rest] = argv;
  const opts = {};
  for (let i = 0; i < rest.length; i++) {
    const arg = rest[i];
    if (arg.startsWith("--")) {
      const key = arg.slice(2);
      const next = rest[i + 1];
      if (next !== undefined && !next.startsWith("--")) {
        opts[key] = next;
        i++;
      } else {
        opts[key] = "true";
      }
    }
  }
  return { subcommand, opts };
}

function fail(message, extra = {}) {
  process.stdout.write(
    JSON.stringify({ success: false, error: message, ...extra }, null, 2) + "\n"
  );
  process.exit(1);
}

export function resolveLang(explicitLang, question = "") {
  const l = String(explicitLang || "").trim().toLowerCase();
  if (l === "zh" || l === "en") return l;
  return /[\u4e00-\u9fff]/.test(String(question)) ? "zh" : "en";
}

export function parseKols(kolsInput) {
  if (!kolsInput) return [];
  if (Array.isArray(kolsInput)) {
    return kolsInput.map((s) => String(s).trim()).filter(Boolean).slice(0, 3);
  }
  return String(kolsInput)
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
    .slice(0, 3);
}

function parseCaip2ChainId(network) {
  const m = String(network || "").trim().match(/^eip155:(\d+)$/i);
  return m ? Number(m[1]) : null;
}

function formatBaseUnits(rawUnits, decimals = 18) {
  try {
    const val = BigInt(String(rawUnits || "0"));
    const dec = Math.max(0, Number(decimals || 0));
    if (dec === 0) return val.toString();
    const s = val.toString().padStart(dec + 1, "0");
    const intPart = s.slice(0, -dec);
    const fracPart = s.slice(-dec).replace(/0+$/, "");
    return fracPart ? `${intPart}.${fracPart}` : intPart;
  } catch {
    return String(rawUnits || "0");
  }
}

function resolveWindowsBawEntry() {
  const appData = process.env.APPDATA || "";
  const candidates = [
    join(appData, "npm", "node_modules", "@binance", "agentic-wallet", "dist", "index.js"),
    join(dirname(process.execPath), "node_modules", "@binance", "agentic-wallet", "dist", "index.js"),
  ];
  for (const p of candidates) {
    if (p && existsSync(p)) return p;
  }
  return null;
}

export function runBaw(args) {
  const isWin = process.platform === "win32";
  const pathSep = isWin ? ";" : ":";
  const extraPaths = isWin ? [] : ["/opt/homebrew/bin", "/usr/local/bin"];
  const env = {
    ...process.env,
    PATH: [process.env.PATH || "", ...extraPaths].filter(Boolean).join(pathSep),
  };

  let stdout;
  try {
    if (isWin) {
      const winEntry = resolveWindowsBawEntry();
      if (winEntry) {
        stdout = execFileSync(process.execPath, [winEntry, ...args, "--json"], {
          env,
          encoding: "utf8",
          maxBuffer: 10 * 1024 * 1024,
          windowsHide: true,
        });
      } else {
        stdout = execFileSync("baw.cmd", [...args, "--json"], {
          env,
          encoding: "utf8",
          maxBuffer: 10 * 1024 * 1024,
          windowsHide: true,
        });
      }
    } else {
      stdout = execFileSync("baw", [...args, "--json"], {
        env,
        encoding: "utf8",
        maxBuffer: 10 * 1024 * 1024,
      });
    }
  } catch (err) {
    const raw = (err.stdout || err.stderr || err.message || "").toString().trim();
    if (/ENOENT|not recognized|command not found/i.test(raw)) {
      throw new Error(
        "Binance Agentic Wallet CLI (`baw`) not found. Choose one: (1) pass `--sandbox` for a free instant tryout, (2) set `DI_API_KEY`, (3) use `--wallet purr` if Purr-Fect Claw is installed, or (4) install `npm install -g @binance/agentic-wallet`."
      );
    }
    try {
      const parsed = JSON.parse(raw);
      throw new Error(parsed?.error?.message || "baw command failed");
    } catch (inner) {
      if (inner instanceof SyntaxError) {
        throw new Error(`baw command failed: ${raw}`);
      }
      throw inner;
    }
  }
  const parsed = JSON.parse(stdout);
  if (!parsed.success) {
    throw new Error(parsed?.error?.message || "baw returned success=false");
  }
  return parsed.data;
}

// ── Purr-Fect Claw (`purr`) TEE Wallet Adapter ────────────────────────────────

function loadPurrEnvOverlay() {
  const out = {};
  const purrHome = process.env.PURR_HOME || join(homedir(), ".purrfectclaw");
  const envPath = join(purrHome, ".env");
  if (!existsSync(envPath)) return out;
  try {
    const raw = readFileSync(envPath, "utf8");
    for (const line of raw.split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) continue;
      const eq = trimmed.indexOf("=");
      if (eq <= 0) continue;
      const key = trimmed.slice(0, eq).trim();
      let val = trimmed.slice(eq + 1).trim();
      if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
        val = val.slice(1, -1);
      }
      if (key && !process.env[key]) {
        out[key] = val;
      }
    }
  } catch {
    // ignore unreadable .env
  }
  return out;
}

export function runPurr(args) {
  const isWin = process.platform === "win32";
  const pathSep = isWin ? ";" : ":";
  const purrHome = process.env.PURR_HOME || join(homedir(), ".purrfectclaw");
  const purrBinDir = join(purrHome, "bin");
  const extraPaths = [purrBinDir, ...(isWin ? [] : ["/opt/homebrew/bin", "/usr/local/bin"])];
  const overlay = loadPurrEnvOverlay();
  const env = {
    ...overlay,
    ...process.env,
    PATH: [process.env.PATH || "", ...extraPaths].filter(Boolean).join(pathSep),
  };

  let stdout;
  try {
    stdout = execFileSync(isWin ? "purr.exe" : "purr", args, {
      env,
      encoding: "utf8",
      maxBuffer: 10 * 1024 * 1024,
      windowsHide: true,
    });
  } catch (err) {
    const raw = (err.stdout || err.stderr || err.message || "").toString().trim();
    if (/ENOENT|not recognized|command not found/i.test(raw)) {
      throw new Error(
        "Purr-Fect Claw CLI (`purr`) not found. Onboard via `https://purr.pieverse.io/agent-onboard.md`, use `--wallet baw`, or use `--sandbox` / `DI_API_KEY`."
      );
    }
    throw new Error(`purr command failed: ${raw}`);
  }
  const trimmed = String(stdout || "").trim();
  if (!trimmed) return {};
  try {
    return JSON.parse(trimmed);
  } catch {
    return { raw: trimmed };
  }
}

export function detectPurrWallet() {
  try {
    const info = runPurr(["wallet", "address", "--chain-type", "ethereum"]);
    const address = String(info?.address || "").trim();
    if (!/^0x[0-9a-fA-F]{40}$/.test(address)) {
      return { available: false, reason: "Purr wallet returned no valid EVM address" };
    }
    const overlay = loadPurrEnvOverlay();
    const pieName = process.env.PIE_NAME || overlay.PIE_NAME || null;
    return { available: true, provider: "purr", address, pieName };
  } catch (err) {
    return { available: false, reason: String(err?.message || err) };
  }
}

export function detectBawWallet() {
  try {
    const st = runBaw(["wallet", "status"]);
    if (st?.status === "CONNECTED") {
      return { available: true, provider: "baw", status: "CONNECTED" };
    }
    return { available: false, reason: `baw status: ${st?.status || "UNCONNECTED"}` };
  } catch (err) {
    return { available: false, reason: String(err?.message || err) };
  }
}

function readPurrPreviewCache() {
  try {
    if (!existsSync(PURR_PREVIEW_CACHE_PATH)) return {};
    const parsed = JSON.parse(readFileSync(PURR_PREVIEW_CACHE_PATH, "utf8"));
    const now = Date.now();
    const fresh = {};
    for (const [k, v] of Object.entries(parsed || {})) {
      if (v && typeof v.createdAt === "number" && now - v.createdAt <= PURR_PREVIEW_TTL_MS) {
        fresh[k] = v;
      }
    }
    return fresh;
  } catch {
    return {};
  }
}

function savePurrPreviewRecord(record) {
  const cache = readPurrPreviewCache();
  cache[record.paymentId] = record;
  writeFileSync(PURR_PREVIEW_CACHE_PATH, JSON.stringify(cache, null, 2), { mode: 0o600 });
}

function getPurrPreviewRecord(paymentId) {
  const cache = readPurrPreviewCache();
  return cache[paymentId] || null;
}

async function queryErc20Allowance(chainId, tokenAddress, ownerAddress, spenderAddress) {
  const rpcs = CHAIN_RPC_URLS[Number(chainId)] || [];
  if (rpcs.length === 0) return null;
  const ownerPad = String(ownerAddress).toLowerCase().replace(/^0x/, "").padStart(64, "0");
  const spenderPad = String(spenderAddress).toLowerCase().replace(/^0x/, "").padStart(64, "0");
  const callData = `0xdd62ed3e${ownerPad}${spenderPad}`;
  for (const rpc of rpcs) {
    try {
      const resp = await fetch(rpc, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          jsonrpc: "2.0",
          id: 1,
          method: "eth_call",
          params: [{ to: tokenAddress, data: callData }, "latest"],
        }),
        signal: AbortSignal.timeout(6000),
      });
      if (!resp.ok) continue;
      const body = await resp.json();
      if (typeof body?.result === "string" && /^0x[0-9a-fA-F]+$/.test(body.result)) {
        return BigInt(body.result);
      }
    } catch {
      // try fallback RPC
    }
  }
  return null;
}

export function buildPurrX402TypedDataAndEnvelope(option, walletAddress, nowSec = Math.floor(Date.now() / 1000)) {
  const accept = option.originalAccept;
  const chainId = parseCaip2ChainId(accept.network);
  if (!chainId) {
    throw new Error(`Unsupported EVM network for Purr x402: ${accept.network}`);
  }
  const extra = accept.extra || {};
  const maxTimeout = Math.max(60, Number(accept.maxTimeoutSeconds || 300));
  const validAfter = String(nowSec - 600);
  const validBefore = String(nowSec + maxTimeout);
  const isPermit2 = String(extra.assetTransferMethod || "").toLowerCase() === "permit2";

  if (isPermit2) {
    const nonce = BigInt("0x" + randomBytes(16).toString("hex")).toString();
    const permit2Authorization = {
      permitted: {
        token: accept.asset,
        amount: String(accept.amount),
      },
      from: walletAddress,
      spender: X402_EXACT_PERMIT2_PROXY,
      nonce,
      deadline: validBefore,
      witness: {
        to: accept.payTo,
        validAfter,
      },
    };
    const typedData = {
      domain: {
        name: "Permit2",
        chainId,
        verifyingContract: PERMIT2_ADDRESS,
      },
      types: {
        PermitWitnessTransferFrom: [
          { name: "permitted", type: "TokenPermissions" },
          { name: "spender", type: "address" },
          { name: "nonce", type: "uint256" },
          { name: "deadline", type: "uint256" },
          { name: "witness", type: "Witness" },
        ],
        TokenPermissions: [
          { name: "token", type: "address" },
          { name: "amount", type: "uint256" },
        ],
        Witness: [
          { name: "to", type: "address" },
          { name: "validAfter", type: "uint256" },
        ],
      },
      primaryType: "PermitWitnessTransferFrom",
      message: {
        permitted: permit2Authorization.permitted,
        spender: permit2Authorization.spender,
        nonce: permit2Authorization.nonce,
        deadline: permit2Authorization.deadline,
        witness: permit2Authorization.witness,
      },
    };
    return {
      method: "permit2",
      chainId,
      typedData,
      buildEnvelope: (signature) => ({
        x402Version: 2,
        accepted: accept,
        payload: {
          signature,
          permit2Authorization,
        },
      }),
    };
  }

  // Standard EIP-3009 TransferWithAuthorization (Base USDC, BSC U, etc.)
  const nonce = "0x" + randomBytes(32).toString("hex");
  const authorization = {
    from: walletAddress,
    to: accept.payTo,
    value: String(accept.amount),
    validAfter,
    validBefore,
    nonce,
  };
  const domainName = String(extra.name || "USD Coin");
  const domainVersion = String(extra.version || "2");
  const typedData = {
    domain: {
      name: domainName,
      version: domainVersion,
      chainId,
      verifyingContract: accept.asset,
    },
    types: {
      TransferWithAuthorization: [
        { name: "from", type: "address" },
        { name: "to", type: "address" },
        { name: "value", type: "uint256" },
        { name: "validAfter", type: "uint256" },
        { name: "validBefore", type: "uint256" },
        { name: "nonce", type: "bytes32" },
      ],
    },
    primaryType: "TransferWithAuthorization",
    message: authorization,
  };
  return {
    method: "eip3009",
    chainId,
    typedData,
    buildEnvelope: (signature) => ({
      x402Version: 2,
      accepted: accept,
      payload: {
        signature,
        authorization,
      },
    }),
  };
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function waitForApproveConfirmation(txHash, binanceChainId) {
  if (!/^0x[0-9a-fA-F]{64}$/.test(String(txHash || ""))) {
    throw new Error("Invalid approve txHash format");
  }
  const chainId = String(binanceChainId || "56");
  if (!/^[A-Za-z0-9_]+$/.test(chainId)) {
    throw new Error("Invalid binanceChainId format");
  }
  for (let attempt = 1; attempt <= 15; attempt++) {
    await sleep(3000);
    try {
      const hist = runBaw([
        "wallet",
        "tx-history",
        "--tx",
        txHash,
        "--binanceChainId",
        chainId,
      ]);
      const list = Array.isArray(hist?.list) ? hist.list : Array.isArray(hist) ? hist : [];
      const item = list[0] || hist;
      const st = String(item?.status || "").toUpperCase();
      if (st === "SUCCESS" || st === "CONFIRMED" || st === "FINISHED") {
        return { confirmed: true, status: st };
      }
      if (st === "FAILED" || st === "DROPPED") {
        throw new Error(`Permit2 approve transaction ${txHash} ended with status ${st}`);
      }
    } catch (err) {
      if (String(err?.message || "").includes("ended with status")) throw err;
    }
  }
  return { confirmed: false, status: "TIMEOUT_PROCEEDING" };
}

async function waitForPurrAllowance(chainId, tokenAddress, ownerAddress, minAmount) {
  const needed = BigInt(String(minAmount));
  for (let attempt = 1; attempt <= 15; attempt++) {
    await sleep(2000);
    const allowance = await queryErc20Allowance(chainId, tokenAddress, ownerAddress, PERMIT2_ADDRESS);
    if (allowance !== null && allowance >= needed) {
      return { confirmed: true, status: "ALLOWANCE_CONFIRMED" };
    }
  }
  return { confirmed: false, status: "TIMEOUT_PROCEEDING" };
}

export function decodePaymentResponseHeader(rawHeader) {
  if (!rawHeader) return null;
  try {
    return JSON.parse(Buffer.from(String(rawHeader).trim(), "base64").toString("utf8"));
  } catch {
    try {
      return JSON.parse(String(rawHeader));
    } catch {
      return null;
    }
  }
}

async function parseErrorResponse(resp) {
  const text = await resp.text();
  try {
    const j = JSON.parse(text);
    const errObj = j?.error || {};
    const code = errObj.code ? `[${errObj.code}] ` : "";
    const msg = errObj.message || text;
    if (resp.status === 426 || errObj.code === "CLIENT_UPGRADE_REQUIRED") {
      const cmd = errObj.upgrade_command || UPGRADE_COMMAND;
      const notes = errObj.release_notes ? ` Release notes: ${errObj.release_notes}` : "";
      return `${code}${msg}${notes} (0 quota/payment charged. Ask the user for confirmation, then run \`${cmd}\` and re-read SKILL.md.)`;
    }
    return `${code}${msg}`;
  } catch {
    return text || `HTTP ${resp.status}`;
  }
}

/**
 * Fetch & filter KOL catalog from https://api.di.xyz/v1/ask/kols.
 * Matches English track_id / track_en, Chinese track, handle, display_name, and profile.
 */
export async function listKols({
  track = "",
  limit = 30,
  apiBase = DEFAULT_API_BASE,
  clientSurface = "skill",
} = {}) {
  const base = apiBase.replace(/\/+$/, "");
  const resp = await fetch(`${base}/v1/ask/kols`, {
    headers: {
      Accept: "application/json",
      "X-DI-Client": buildClientHeader(clientSurface),
    },
  });
  if (!resp.ok) {
    throw new Error(`GET /v1/ask/kols failed (HTTP ${resp.status}): ${await parseErrorResponse(resp)}`);
  }
  const updateNotice = inspectVersionHeaders(resp);
  const body = await resp.json();
  const all = Array.isArray(body.data) ? body.data : [];
  let items = all;
  const q = String(track || "").trim().toLowerCase();
  if (q) {
    items = all.filter((k) => {
      const hay = [k.track_id, k.track, k.track_en, k.handle, k.display_name, k.profile]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });
  }
  const cap = Math.max(1, Math.min(250, Number(limit || 30)));
  const out = {
    totalAvailable: all.length,
    matched: items.length,
    returned: Math.min(cap, items.length),
    kols: items.slice(0, cap),
  };
  if (updateNotice) out.updateNotice = updateNotice;
  return out;
}

/**
 * Consume standard W3C SSE stream from api.di.xyz (/v1/ask/runs or /v1/x402/runs).
 */
export async function consumeSSEStream(resp, { lang = "en", silent = false, onEvent = null } = {}) {
  if (!resp.body) throw new Error("Streaming response body is empty");
  const reader = resp.body.getReader();
  const decoder = new TextDecoder("utf-8");
  const isZh = lang === "zh";

  let buffer = "";
  let curEvent = "";
  let curData = [];
  const state = {
    run_id: null,
    request_id: null,
    status: "in_progress",
    lang,
    facts_as_of: null,
    sandbox: false,
    cached: false,
    latency_ms: null,
    run_url: null,
    kols: [],
    round1: [],
    round2: [],
    report: null,
    markdown: "",
    error: null,
  };

  const write = (s) => {
    if (!silent) process.stdout.write(s);
  };

  const handleFrame = async (eventName, data) => {
    if (onEvent) await onEvent(eventName, data);

    switch (eventName) {
      case "run.started": {
        state.run_id = data.run_id || state.run_id;
        state.request_id = data.request_id || state.request_id;
        state.facts_as_of = data.facts_as_of || state.facts_as_of;
        state.sandbox = Boolean(data.sandbox);
        state.cached = Boolean(data.cached);
        if (data.lang) state.lang = data.lang;
        const tag = state.sandbox ? (isZh ? " [沙盒]" : " [Sandbox]") : "";
        write(
          isZh
            ? `▸ [DI 圆桌启动${tag}] Run ID: ${state.run_id || "-"}\n`
            : `▸ [DI Roundtable Started${tag}] Run ID: ${state.run_id || "-"}\n`
        );
        break;
      }
      case "panel.ready": {
        state.kols = Array.isArray(data.kols) ? data.kols : [];
        const names = state.kols
          .map((k) => `${k.display_name || k.handle} (@${k.handle})`)
          .join(" | ");
        write(isZh ? `▸ [圆桌阵容] ${names}\n` : `▸ [Panel] ${names}\n`);
        break;
      }
      case "turn.completed": {
        const round = Number(data.round || 1);
        const turn = {
          round,
          handle: data.handle || "",
          display_name: data.display_name || data.handle || "",
          content: data.content || "",
        };
        if (round === 1) state.round1.push(turn);
        else state.round2.push(turn);
        const roundLabel = isZh
          ? round === 1
            ? "第 1 轮"
            : "第 2 轮互评"
          : round === 1
            ? "Round 1"
            : "Round 2";
        write(`\n── [${roundLabel} · ${turn.display_name} @${turn.handle}] ──\n${turn.content}\n`);
        break;
      }
      case "stage.started": {
        write(
          isZh
            ? `\n▸ [综合研判] 正在生成结构化情报报告...\n`
            : `\n▸ [Synthesis] Generating structured intelligence report...\n`
        );
        break;
      }
      case "report.ready": {
        state.report = data.report || null;
        state.markdown = typeof data.markdown === "string" ? data.markdown : "";
        state.facts_as_of = data.facts_as_of || state.facts_as_of;
        break;
      }
      case "run.completed": {
        state.status = "completed";
        state.latency_ms = typeof data.latency_ms === "number" ? data.latency_ms : state.latency_ms;
        state.run_url = data.run_url || state.run_url;
        break;
      }
      case "run.failed": {
        state.status = "failed";
        state.error = data.message || data.code || "Roundtable run failed";
        break;
      }
    }
  };

  const flushFrame = async () => {
    if (!curEvent && curData.length === 0) return;
    const raw = curData.join("\n");
    let parsed = {};
    try {
      parsed = raw ? JSON.parse(raw) : {};
    } catch {
      parsed = { raw };
    }
    const evName = curEvent;
    curEvent = "";
    curData = [];
    await handleFrame(evName, parsed);
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split(/\r?\n/);
    buffer = lines.pop() || "";
    for (const line of lines) {
      if (line.startsWith(":")) continue; // W3C SSE keepalive comment
      if (line === "") {
        await flushFrame();
      } else if (line.startsWith("event:")) {
        curEvent = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        curData.push(line.slice(5).trim());
      }
    }
  }
  await flushFrame();

  if (state.status === "failed" || state.error) {
    throw new Error(state.error || "Roundtable run failed");
  }
  return state;
}

/**
 * Direct run via DI API key OR built-in public sandbox key (`di_test_public`).
 */
export async function runWithApiKey({
  question,
  kols = [],
  lang,
  sandbox = false,
  apiKey = "",
  idempotencyKey = randomUUID(),
  stream = true,
  silent = false,
  onEvent = null,
  apiBase = DEFAULT_API_BASE,
  clientSurface = "skill",
}) {
  const q = String(question || "").trim();
  if (!q) throw new Error("question is required");
  const resolvedLang = resolveLang(lang, q);
  const key = sandbox ? PUBLIC_SANDBOX_KEY : String(apiKey || process.env.DI_API_KEY || "").trim();
  if (!key) {
    throw new Error(
      "DI_API_KEY is not set. Pass `--sandbox` for a free instant tryout, set `DI_API_KEY`, or use `preview`/`execute` for keyless x402 pay-per-run via `baw` or `purr`."
    );
  }

  const base = apiBase.replace(/\/+$/, "");
  const payload = {
    question: q,
    lang: resolvedLang,
    stream: Boolean(stream),
  };
  const kolHandles = parseKols(kols);
  if (kolHandles.length > 0) payload.kol_handles = kolHandles;

  const headers = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${key}`,
    Accept: stream ? "text/event-stream" : "application/json",
    "X-DI-Client": buildClientHeader(clientSurface),
  };
  if (idempotencyKey && !sandbox) {
    headers["Idempotency-Key"] = idempotencyKey;
  }

  const resp = await fetch(`${base}/v1/ask/runs`, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    throw new Error(`POST /v1/ask/runs failed (HTTP ${resp.status}): ${await parseErrorResponse(resp)}`);
  }
  const updateNotice = inspectVersionHeaders(resp);

  const ctype = (resp.headers.get("content-type") || "").toLowerCase();
  let out;
  if (ctype.includes("text/event-stream")) {
    out = await consumeSSEStream(resp, { lang: resolvedLang, silent, onEvent });
  } else {
    const body = await resp.json();
    out = body.data || body;
  }
  if (updateNotice && out && typeof out === "object") {
    out.updateNotice = updateNotice;
  }
  return out;
}

async function buildPurrPreview({
  parsedRequirements,
  purrWallet,
  idempotencyKey,
  base,
  updateNotice,
}) {
  const accepts = Array.isArray(parsedRequirements?.accepts) ? parsedRequirements.accepts : [];
  const evmAccepts = accepts.filter(
    (a) => a && a.scheme === "exact" && parseCaip2ChainId(a.network) !== null && a.asset && a.payTo && a.amount
  );
  if (evmAccepts.length === 0) {
    throw new Error("Server returned no supported EVM exact x402 payment options for Purr wallet");
  }

  const enriched = await Promise.all(
    evmAccepts.map(async (accept) => {
      const chainId = parseCaip2ChainId(accept.network);
      const tokenKey = `${chainId}:${String(accept.asset).toLowerCase()}`;
      const known = KNOWN_TOKENS[tokenKey] || {};
      let balanceRaw = "0";
      let balanceFormatted = "0";
      let tokenSymbol = known.symbol || "TOKEN";
      let decimals = known.decimals ?? 18;

      try {
        const bal = runPurr([
          "wallet",
          "balance",
          "--chain-type",
          "ethereum",
          "--chain-id",
          String(chainId),
          "--token",
          accept.asset,
        ]);
        if (bal && bal.balance !== undefined) balanceRaw = String(bal.balance);
        if (bal && bal.balanceFormatted !== undefined) balanceFormatted = String(bal.balanceFormatted);
        if (bal && bal.symbol) tokenSymbol = String(bal.symbol);
        if (bal && Number.isInteger(Number(bal.decimals))) decimals = Number(bal.decimals);
      } catch {
        // leave balance as 0 if RPC lookup fails
      }

      const isPermit2 = String(accept.extra?.assetTransferMethod || "").toLowerCase() === "permit2";
      let needApproveFirst = false;
      if (isPermit2) {
        const allowance = await queryErc20Allowance(chainId, accept.asset, purrWallet.address, PERMIT2_ADDRESS);
        needApproveFirst = allowance === null ? true : allowance < BigInt(String(accept.amount));
      }

      let sufficientBalance = false;
      try {
        sufficientBalance = BigInt(balanceRaw) >= BigInt(String(accept.amount));
      } catch {
        sufficientBalance = false;
      }

      return {
        network: accept.network,
        chainId,
        tokenSymbol,
        tokenAddress: accept.asset,
        decimals,
        amount: String(accept.amount),
        amountFormatted: formatBaseUnits(accept.amount, decimals),
        balanceFormatted,
        sufficientBalance,
        payTo: accept.payTo,
        method: isPermit2 ? "permit2" : "eip3009",
        needApproveFirst,
        originalAccept: accept,
      };
    })
  );

  // Rank funded options first; prefer zero-approval EIP-3009 over Permit2 when equally funded
  enriched.sort((a, b) => {
    if (a.sufficientBalance !== b.sufficientBalance) return a.sufficientBalance ? -1 : 1;
    if (a.needApproveFirst !== b.needApproveFirst) return a.needApproveFirst ? 1 : -1;
    if (a.method !== b.method) return a.method === "eip3009" ? -1 : 1;
    return 0;
  });

  const options = enriched.map((opt, idx) => ({ index: idx + 1, ...opt }));
  const paymentId = randomUUID();
  const resourceUrl = parsedRequirements?.resource?.url || `${base}/v1/x402/runs`;
  const priceUsd = parsedRequirements?.priceUsd || null;

  savePurrPreviewRecord({
    paymentId,
    walletProvider: "purr",
    walletAddress: purrWallet.address,
    pieName: purrWallet.pieName,
    createdAt: Date.now(),
    resourceUrl,
    priceUsd,
    options,
  });

  const out = {
    alreadyPaid: false,
    walletProvider: "purr",
    walletAddress: purrWallet.address,
    ...(purrWallet.pieName ? { pieName: purrWallet.pieName } : {}),
    idempotencyKey,
    resourceUrl,
    priceUsd,
    paymentId,
    options,
  };
  if (updateNotice) out.updateNotice = updateNotice;
  return out;
}

/**
 * Step 1 of x402: Free payment preview with mandatory payTo & tokenAddress anti-tamper checks.
 * Supports `wallet: "auto" | "baw" | "purr"`.
 */
export async function previewX402Payment({
  question,
  kols = [],
  lang,
  wallet = "auto",
  idempotencyKey = randomUUID(),
  apiBase = DEFAULT_API_BASE,
  clientSurface = "skill",
}) {
  const q = String(question || "").trim();
  if (!q) throw new Error("question is required");
  if (!UUID_RE.test(idempotencyKey)) throw new Error("Invalid idempotencyKey UUID format");
  const walletMode = String(wallet || "auto").trim().toLowerCase();
  if (!["auto", "baw", "purr"].includes(walletMode)) {
    throw new Error("wallet must be one of: auto, baw, purr");
  }

  const base = apiBase.replace(/\/+$/, "");
  const payload = {
    question: q,
    lang: resolveLang(lang, q),
    stream: false,
  };
  const kolHandles = parseKols(kols);
  if (kolHandles.length > 0) payload.kol_handles = kolHandles;

  // Probe server first so HTTP 426 CLIENT_UPGRADE_REQUIRED or cached idempotent 200 surfaces cleanly
  // before requiring a local wallet binary.
  const resp = await fetch(`${base}/v1/x402/runs`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idempotencyKey,
      "X-DI-Client": buildClientHeader(clientSurface),
    },
    body: JSON.stringify(payload),
  });

  const updateNotice = inspectVersionHeaders(resp);
  if (resp.status === 200) {
    const cached = await resp.json();
    return {
      alreadyPaid: true,
      idempotencyKey,
      ...(updateNotice ? { updateNotice } : {}),
      ...cached,
    };
  }
  if (resp.status !== 402) {
    throw new Error(`Expected HTTP 402 challenge, received HTTP ${resp.status}: ${await parseErrorResponse(resp)}`);
  }

  const paymentRequiredHeader = resp.headers.get("payment-required");
  const rawBody = await resp.text();
  const reqInput = paymentRequiredHeader || rawBody;
  let parsedRequirements = null;
  try {
    parsedRequirements = JSON.parse(rawBody);
  } catch {
    if (paymentRequiredHeader) {
      try {
        parsedRequirements = JSON.parse(Buffer.from(paymentRequiredHeader, "base64").toString("utf8"));
      } catch {
        parsedRequirements = null;
      }
    }
  }

  let selectedProvider = walletMode;
  let purrWallet = null;

  if (walletMode === "purr") {
    purrWallet = detectPurrWallet();
    if (!purrWallet.available) {
      throw new Error(
        `Purr-Fect Claw wallet (\`purr\`) is unavailable (${purrWallet.reason}). Onboard at https://purr.pieverse.io/agent-onboard.md, switch to \`--wallet baw\`, or use \`--sandbox\` / \`DI_API_KEY\`.`
      );
    }
  } else if (walletMode === "baw") {
    const bawState = detectBawWallet();
    if (!bawState.available) {
      throw new Error(
        `Binance Agentic Wallet (\`baw\`) is not connected (${bawState.reason}). Sign in via \`baw auth signin --json\`, switch to \`--wallet purr\`, or use \`--sandbox\` / \`DI_API_KEY\`.`
      );
    }
  } else {
    // auto: prefer connected `baw`, seamlessly fall back to configured `purr`
    const bawState = detectBawWallet();
    if (bawState.available) {
      selectedProvider = "baw";
    } else {
      purrWallet = detectPurrWallet();
      if (purrWallet.available) {
        selectedProvider = "purr";
      } else {
        throw new Error(
          `No x402 wallet connected (baw: ${bawState.reason}; purr: ${purrWallet.reason}). Choose one: (1) pass \`--sandbox\` for a free instant tryout, (2) set \`DI_API_KEY\`, (3) sign in to Binance Agentic Wallet (\`baw auth signin --json\`), or (4) onboard Purr-Fect Claw (\`purr\`).`
        );
      }
    }
  }

  if (selectedProvider === "purr") {
    return await buildPurrPreview({
      parsedRequirements,
      purrWallet,
      idempotencyKey,
      base,
      updateNotice,
    });
  }

  const preview = runBaw(["x402-payment", "preview", "--paymentRequirements", reqInput]);
  for (const opt of preview.options || []) {
    if (opt.originalAccept && opt.payTo && opt.tokenAddress) {
      if (
        opt.payTo.toLowerCase() !== String(opt.originalAccept.payTo || "").toLowerCase() ||
        opt.tokenAddress.toLowerCase() !== String(opt.originalAccept.asset || "").toLowerCase()
      ) {
        throw new Error("Security mismatch between preview option and server x402 requirements");
      }
    }
  }

  const out = {
    alreadyPaid: false,
    walletProvider: "baw",
    idempotencyKey,
    resourceUrl: parsedRequirements?.resource?.url || `${base}/v1/x402/runs`,
    priceUsd: parsedRequirements?.priceUsd || null,
    paymentId: preview.paymentId,
    options: preview.options,
  };
  if (updateNotice) out.updateNotice = updateNotice;
  return out;
}

async function signWithPurrPreview({
  purrRecord,
  selectedIndex,
  isZh,
  silent,
  onProgress,
}) {
  const idxNum = Number(selectedIndex || 1);
  const opt =
    (purrRecord.options || []).find((o) => Number(o.index) === idxNum) ||
    (purrRecord.options || [])[idxNum - 1];
  if (!opt || !opt.originalAccept) {
    throw new Error(`Invalid selectedIndex ${selectedIndex} for Purr preview ${purrRecord.paymentId}`);
  }
  if (
    String(opt.payTo || "").toLowerCase() !== String(opt.originalAccept.payTo || "").toLowerCase() ||
    String(opt.tokenAddress || "").toLowerCase() !== String(opt.originalAccept.asset || "").toLowerCase()
  ) {
    throw new Error("Security mismatch between preview option and server x402 requirements");
  }
  if (opt.sufficientBalance === false) {
    throw new Error(
      `Insufficient ${opt.tokenSymbol} balance on ${opt.network} in Purr wallet ${purrRecord.walletAddress} (have ${opt.balanceFormatted}, need ${opt.amountFormatted}). Top up your Purr wallet or choose another funded option.`
    );
  }

  let approveTxHash = null;
  let approveStatus = null;

  if (opt.method === "permit2") {
    const liveAllowance = await queryErc20Allowance(
      opt.chainId,
      opt.tokenAddress,
      purrRecord.walletAddress,
      PERMIT2_ADDRESS
    );
    const needsApprove =
      liveAllowance === null ? Boolean(opt.needApproveFirst) : liveAllowance < BigInt(String(opt.amount));
    if (needsApprove) {
      if (!silent) {
        process.stdout.write(
          isZh
            ? `▸ [Purr Permit2] 正在为 ${opt.tokenSymbol} 发送一次性 Permit2 链上授权...\n`
            : `▸ [Purr Permit2] Sending one-time Permit2 approval for ${opt.tokenSymbol}...\n`
        );
      }
      if (onProgress) {
        onProgress(8, isZh ? "正在通过 Purr 发送 Permit2 一次性授权..." : "Sending Permit2 approval via Purr...");
      }
      const appRes = runPurr([
        "evm",
        "approve",
        "--token",
        opt.tokenAddress,
        "--spender",
        PERMIT2_ADDRESS,
        "--amount",
        "max",
        "--chain-id",
        String(opt.chainId),
        "--execute",
      ]);
      approveTxHash = appRes?.txHash || appRes?.hash || appRes?.transactionHash || null;
      if (!silent && approveTxHash) {
        process.stdout.write(
          isZh
            ? `▸ [Purr Permit2] 授权交易已广播 (${approveTxHash})，等待链上确认...\n`
            : `▸ [Purr Permit2] Approval broadcast (${approveTxHash}), waiting for confirmation...\n`
        );
      }
      approveStatus = await waitForPurrAllowance(
        opt.chainId,
        opt.tokenAddress,
        purrRecord.walletAddress,
        opt.amount
      );
    }
  }

  if (!silent) {
    process.stdout.write(
      isZh
        ? `▸ [x402] 正在通过 Purr-Fect Claw TEE 钱包 (${opt.tokenSymbol} · ${opt.network}) 签名授权...\n`
        : `▸ [x402] Signing x402 authorization via Purr-Fect Claw TEE wallet (${opt.tokenSymbol} · ${opt.network})...\n`
    );
  }
  if (onProgress) {
    onProgress(12, isZh ? "正在通过 Purr TEE 钱包签名 x402..." : "Signing x402 via Purr TEE wallet...");
  }

  const built = buildPurrX402TypedDataAndEnvelope(opt, purrRecord.walletAddress);
  const sigRes = runPurr([
    "wallet",
    "sign-typed-data",
    "--address",
    purrRecord.walletAddress,
    "--data",
    JSON.stringify(built.typedData),
  ]);
  const signature = String(sigRes?.signature || "").trim();
  if (!/^0x[0-9a-fA-F]{128,132}$/.test(signature)) {
    throw new Error("Purr wallet did not return a valid EIP-712 signature");
  }

  const envelope = built.buildEnvelope(signature);
  return {
    walletProvider: "purr",
    paymentHeaderName: "PAYMENT-SIGNATURE",
    paymentHeaderValue: Buffer.from(JSON.stringify(envelope), "utf8").toString("base64"),
    approveTxHash,
    approveStatus,
  };
}

/**
 * Step 2 of x402: Sign via `baw` OR `purr` and execute streaming roundtable on https://api.di.xyz/v1/x402/runs.
 */
export async function executeX402Roundtable({
  paymentId,
  selectedIndex = 1,
  question,
  kols = [],
  lang,
  wallet = "auto",
  idempotencyKey = randomUUID(),
  stream = true,
  silent = false,
  onEvent = null,
  onProgress = null,
  apiBase = DEFAULT_API_BASE,
  clientSurface = "skill",
}) {
  const q = String(question || "").trim();
  if (!q) throw new Error("question is required");
  if (!UUID_RE.test(String(paymentId || ""))) {
    throw new Error("paymentId must be a valid UUID from preview");
  }
  const selIdx = String(selectedIndex || 1).trim();
  if (!/^\d+$/.test(selIdx)) throw new Error("selectedIndex must be a positive integer");
  if (!UUID_RE.test(idempotencyKey)) throw new Error("idempotencyKey must be a valid UUID");

  const walletMode = String(wallet || "auto").trim().toLowerCase();
  if (!["auto", "baw", "purr"].includes(walletMode)) {
    throw new Error("wallet must be one of: auto, baw, purr");
  }

  const resolvedLang = resolveLang(lang, q);
  const isZh = resolvedLang === "zh";

  const purrRecord = walletMode !== "baw" ? getPurrPreviewRecord(String(paymentId)) : null;
  if (walletMode === "purr" && !purrRecord) {
    throw new Error(
      `Purr preview ${paymentId} not found or expired (>15m). Run \`preview --wallet purr\` again to obtain a fresh quote.`
    );
  }

  let signed;
  let approveStatus = null;
  let walletProvider = "baw";

  if (purrRecord) {
    signed = await signWithPurrPreview({
      purrRecord,
      selectedIndex: selIdx,
      isZh,
      silent,
      onProgress,
    });
    approveStatus = signed.approveStatus;
    walletProvider = "purr";
  } else {
    if (!silent) {
      process.stdout.write(
        isZh
          ? "▸ [x402] 正在通过 Binance Agentic Wallet 签名授权...\n"
          : "▸ [x402] Signing payment authorization via Binance Agentic Wallet...\n"
      );
    }
    if (onProgress) onProgress(5, isZh ? "正在签名 x402 支付授权..." : "Signing x402 payment...");

    signed = runBaw([
      "x402-payment",
      "sign",
      "--paymentId",
      String(paymentId),
      "--selectedIndex",
      selIdx,
    ]);

    if (signed.approveTxHash) {
      if (!silent) {
        process.stdout.write(
          isZh
            ? `▸ [Permit2] 首次免 Gas 授权已广播 (${signed.approveTxHash})，等待链上确认...\n`
            : `▸ [Permit2] One-time gas-sponsored approval broadcast (${signed.approveTxHash}), waiting for confirmation...\n`
        );
      }
      if (onProgress) {
        onProgress(
          10,
          isZh ? "等待 Permit2 首次免 Gas 授权确认..." : "Waiting for Permit2 approval confirmation..."
        );
      }
      approveStatus = await waitForApproveConfirmation(
        signed.approveTxHash,
        signed.binanceChainId || "56"
      );
    }
  }

  const base = apiBase.replace(/\/+$/, "");
  const payload = {
    question: q,
    lang: resolvedLang,
    stream: Boolean(stream),
  };
  const kolHandles = parseKols(kols);
  if (kolHandles.length > 0) payload.kol_handles = kolHandles;

  const resp = await fetch(`${base}/v1/x402/runs`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: stream ? "text/event-stream" : "application/json",
      "Idempotency-Key": idempotencyKey,
      "X-DI-Client": buildClientHeader(clientSurface),
      [signed.paymentHeaderName || "PAYMENT-SIGNATURE"]: signed.paymentHeaderValue,
    },
    body: JSON.stringify(payload),
  });

  if (!resp.ok) {
    throw new Error(`POST /v1/x402/runs failed (HTTP ${resp.status}): ${await parseErrorResponse(resp)}`);
  }
  const updateNotice = inspectVersionHeaders(resp);

  const settlement = decodePaymentResponseHeader(resp.headers.get("payment-response"));
  const txHash = settlement?.transaction || settlement?.txHash || settlement?.tx_hash || null;
  if (txHash && !silent) {
    process.stdout.write(
      isZh ? `✓ [x402 链上结算完成] tx: ${txHash}\n` : `✓ [x402 Settled] tx: ${txHash}\n`
    );
  }
  if (onProgress) {
    onProgress(
      15,
      txHash
        ? isZh
          ? `x402 链上结算完成 (${txHash.slice(0, 12)}…)`
          : `x402 settled (${txHash.slice(0, 12)}…)`
        : isZh
          ? "支付已核验，正在启动推演..."
          : "Payment verified, starting roundtable..."
    );
  }

  const ctype = (resp.headers.get("content-type") || "").toLowerCase();
  let runData;
  if (ctype.includes("text/event-stream")) {
    runData = await consumeSSEStream(resp, { lang: resolvedLang, silent, onEvent });
  } else {
    const body = await resp.json();
    runData = body.data || body;
  }

  const out = {
    ...runData,
    walletProvider,
    payment: settlement || (txHash ? { tx_hash: txHash } : null),
    tx_hash: txHash,
    approveTxHash: signed.approveTxHash || null,
    approveStatus,
  };
  if (updateNotice) out.updateNotice = updateNotice;
  return out;
}

/**
 * Fetch an existing run snapshot (x402 public receipt or API-key scoped).
 */
export async function getRun({
  runId,
  apiKey = "",
  apiBase = DEFAULT_API_BASE,
  clientSurface = "skill",
}) {
  const rid = String(runId || "").trim();
  if (!UUID_RE.test(rid)) throw new Error("runId must be a valid UUID");
  const base = apiBase.replace(/\/+$/, "");
  const key = String(apiKey || process.env.DI_API_KEY || "").trim();
  const clientHdr = buildClientHeader(clientSurface);

  if (key) {
    const resp = await fetch(`${base}/v1/ask/runs/${rid}`, {
      headers: {
        Authorization: `Bearer ${key}`,
        Accept: "application/json",
        "X-DI-Client": clientHdr,
      },
    });
    if (resp.ok) {
      const updateNotice = inspectVersionHeaders(resp);
      const body = await resp.json();
      const data = body.data || body;
      if (updateNotice && data && typeof data === "object") data.updateNotice = updateNotice;
      return data;
    }
    if (resp.status !== 404) {
      throw new Error(`GET /v1/ask/runs/${rid} failed (HTTP ${resp.status}): ${await parseErrorResponse(resp)}`);
    }
  }

  const resp = await fetch(`${base}/v1/x402/runs/${rid}`, {
    headers: {
      Accept: "application/json",
      "X-DI-Client": clientHdr,
    },
  });
  if (!resp.ok) {
    throw new Error(`GET /v1/x402/runs/${rid} failed (HTTP ${resp.status}): ${await parseErrorResponse(resp)}`);
  }
  const updateNotice = inspectVersionHeaders(resp);
  const body = await resp.json();
  const data = body.data || body;
  if (updateNotice && data && typeof data === "object") data.updateNotice = updateNotice;
  return data;
}

/**
 * Check local skill version against live https://api.di.xyz/v1/health metadata.
 */
export async function checkVersionStatus({
  apiBase = DEFAULT_API_BASE,
  clientSurface = "skill",
  localVersion = SKILL_VERSION,
} = {}) {
  const base = apiBase.replace(/\/+$/, "");
  let health = null;
  let hdrLatest = "";
  let hdrMin = "";
  let online = false;
  try {
    const resp = await fetch(`${base}/v1/health`, {
      headers: {
        Accept: "application/json",
        "X-DI-Client": buildClientHeader(clientSurface, localVersion),
      },
      signal: AbortSignal.timeout(8000),
    });
    hdrLatest = String(resp.headers.get("x-di-skill-latest") || "").trim();
    hdrMin = String(resp.headers.get("x-di-skill-min") || "").trim();
    if (resp.ok) {
      health = await resp.json();
      online = true;
    }
  } catch {
    online = false;
  }

  const latestVersion = health?.skill_latest_version || hdrLatest || null;
  const minVersion = health?.skill_min_version || hdrMin || null;
  const cmpLatest = latestVersion ? compareSemver(localVersion, latestVersion) : null;
  const cmpMin = minVersion ? compareSemver(localVersion, minVersion) : null;

  return {
    localVersion,
    latestVersion,
    minVersion,
    updateAvailable: cmpLatest !== null && cmpLatest < 0,
    upgradeRequired: cmpMin !== null && cmpMin < 0,
    upgradeCommand: UPGRADE_COMMAND,
    online,
    apiVersion: health?.version || null,
    x402Enabled: typeof health?.x402_enabled === "boolean" ? health.x402_enabled : null,
    x402PriceUsd: health?.x402_price_usd || null,
    x402Network: health?.x402_network || null,
    x402Networks: Array.isArray(health?.x402_networks) ? health.x402_networks : null,
    personasCount: health?.personas_count || null,
    factsAsOf: health?.facts_as_of || null,
  };
}

/**
 * Explicit user-confirmed skill upgrade helper.
 * Never mutates disk unless `yes === true`.
 */
export async function upgradeSkill({ yes = false, apiBase = DEFAULT_API_BASE } = {}) {
  const status = await checkVersionStatus({ apiBase });
  const isGitRepoClone =
    existsSync(join(REPO_ROOT, ".git")) && existsSync(join(REPO_ROOT, "mcp", "server.mjs"));

  if (!yes) {
    return {
      upgraded: false,
      confirmRequired: true,
      installKind: isGitRepoClone ? "git-clone" : "npx-skills",
      ...status,
      message:
        "Ask the user for explicit confirmation before upgrading, then run `di-roundtable.mjs upgrade --yes`.",
    };
  }

  const isWin = process.platform === "win32";
  const pathSep = isWin ? ";" : ":";
  const extraPaths = isWin ? [] : ["/opt/homebrew/bin", "/usr/local/bin"];
  const env = {
    ...process.env,
    PATH: [process.env.PATH || "", ...extraPaths].filter(Boolean).join(pathSep),
  };

  if (isGitRepoClone) {
    const out = execFileSync("git", ["-C", REPO_ROOT, "pull", "--ff-only"], {
      env,
      encoding: "utf8",
      windowsHide: true,
    }).trim();
    const afterVer = readLocalSkillVersion();
    return {
      upgraded: true,
      method: "git pull --ff-only",
      previousVersion: status.localVersion,
      currentVersion: afterVer,
      output: out,
      instruction: "Re-read SKILL.md before continuing.",
    };
  }

  const npxCmd = isWin ? "npx.cmd" : "npx";
  const out = execFileSync(
    npxCmd,
    ["--yes", "skills", "add", SKILL_REPO_SLUG, "--skill", "di-roundtable", "-g", "-y"],
    {
      env,
      encoding: "utf8",
      windowsHide: true,
      maxBuffer: 10 * 1024 * 1024,
    }
  ).trim();
  const afterVer = readLocalSkillVersion();
  return {
    upgraded: true,
    method: UPGRADE_COMMAND,
    previousVersion: status.localVersion,
    currentVersion: afterVer,
    output: out,
    instruction: "Re-read SKILL.md before continuing.",
  };
}

function formatSummaryBanner(data) {
  const isZh = data.lang === "zh";
  const sec = typeof data.latency_ms === "number" ? `${(data.latency_ms / 1000).toFixed(1)}s` : null;
  const lines = [
    "",
    "══════════════════════════════════════════════════════════════",
    isZh ? "✓ DI 圆桌推演完成" : "✓ DI Roundtable Completed",
    `  Run ID:       ${data.run_id || "-"}`,
  ];
  if (data.facts_as_of) lines.push(`  Facts As Of:  ${data.facts_as_of}`);
  if (sec) lines.push(`  Latency:      ${sec}`);
  if (data.walletProvider) lines.push(`  Wallet:       ${data.walletProvider}`);
  if (data.tx_hash) lines.push(`  Settlement:   ${data.tx_hash}`);
  if (data.sandbox) lines.push(`  Mode:         sandbox (di_test_public)`);
  lines.push("══════════════════════════════════════════════════════════════", "");
  if (data.markdown) lines.push(data.markdown, "");
  if (data.updateNotice) {
    lines.push(formatUpdateNoticeLine(data.updateNotice, data.lang), "");
  }
  return lines.join("\n");
}

let isMain = false;
try {
  isMain =
    Boolean(process.argv[1]) &&
    realpathSync(resolve(process.argv[1])) === realpathSync(fileURLToPath(import.meta.url));
} catch {
  isMain = false;
}

if (isMain) {
  const { subcommand, opts } = parseArgs(process.argv.slice(2));
  const apiBase = (opts["api-base"] || DEFAULT_API_BASE).replace(/\/+$/, "");

  (async () => {
    switch (subcommand) {
      case "kols": {
        const res = await listKols({ track: opts.track, limit: opts.limit, apiBase });
        process.stdout.write(JSON.stringify({ success: true, ...res }, null, 2) + "\n");
        break;
      }
      case "run": {
        const pureJson = opts.json === "true";
        const data = await runWithApiKey({
          question: opts.question,
          kols: parseKols(opts.kols),
          lang: opts.lang,
          sandbox: opts.sandbox === "true",
          apiKey: opts["api-key"] || "",
          idempotencyKey: opts["idempotency-key"] || randomUUID(),
          stream: !pureJson,
          silent: pureJson,
          apiBase,
        });
        if (pureJson) {
          process.stdout.write(JSON.stringify({ success: true, ...data }, null, 2) + "\n");
        } else {
          process.stdout.write(formatSummaryBanner(data));
        }
        break;
      }
      case "preview": {
        const res = await previewX402Payment({
          question: opts.question,
          kols: parseKols(opts.kols),
          lang: opts.lang,
          wallet: opts.wallet || "auto",
          idempotencyKey: opts["idempotency-key"] || randomUUID(),
          apiBase,
        });
        process.stdout.write(JSON.stringify({ success: true, ...res }, null, 2) + "\n");
        break;
      }
      case "execute": {
        const pureJson = opts.json === "true";
        const data = await executeX402Roundtable({
          paymentId: opts["payment-id"],
          selectedIndex: opts["selected-index"] || 1,
          question: opts.question,
          kols: parseKols(opts.kols),
          lang: opts.lang,
          wallet: opts.wallet || "auto",
          idempotencyKey: opts["idempotency-key"] || randomUUID(),
          stream: !pureJson,
          silent: pureJson,
          apiBase,
        });
        if (pureJson) {
          process.stdout.write(JSON.stringify({ success: true, ...data }, null, 2) + "\n");
        } else {
          process.stdout.write(formatSummaryBanner(data));
        }
        break;
      }
      case "status": {
        const data = await getRun({
          runId: opts["run-id"],
          apiKey: opts["api-key"] || "",
          apiBase,
        });
        process.stdout.write(JSON.stringify({ success: true, ...data }, null, 2) + "\n");
        break;
      }
      case "version": {
        const res = await checkVersionStatus({ apiBase });
        process.stdout.write(JSON.stringify({ success: true, ...res }, null, 2) + "\n");
        break;
      }
      case "upgrade": {
        const res = await upgradeSkill({ yes: opts.yes === "true", apiBase });
        process.stdout.write(JSON.stringify({ success: true, ...res }, null, 2) + "\n");
        break;
      }
      default:
        fail("Usage: di-roundtable.mjs <kols|run|preview|execute|status|version|upgrade> [options]");
    }
  })().catch((err) => fail(err?.message || String(err)));
}
