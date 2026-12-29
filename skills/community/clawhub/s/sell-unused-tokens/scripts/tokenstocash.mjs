#!/usr/bin/env node
// Lists spare AI usage on tokensto.cash. One file, no dependencies, Node 20 or later.
// Provider keys are read from where they already are, sent only to tokensto.cash, and never printed or saved here.

import { chmodSync, mkdirSync, readdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { spawn } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";

const VERSION = "3.0.2";
const DISCONNECT_NOTICE = "Disconnecting the agent later leaves existing listings live.";
const DEFAULT_ORIGIN = "https://tokensto.cash";
const CONFIG_DIR = join(process.env.XDG_CONFIG_HOME || join(homedir(), ".config"), "tokenstocash");
const DEFAULT_DAILY_USD = 10_000;
const MAX_MODELS_PER_KEY = 8;
/** The least a listing's own daily limit can be. */
const MIN_MODEL_DAILY_USD = 0.5;
const PLAN_TTL_MS = 2 * 60 * 60 * 1000;
const LINK_TTL_MS = 60 * 60 * 1000;
/** Under the two minutes most agents give a command. */
const CONNECT_WAIT_MS = 90_000;
const WAITING_EXIT_CODE = 3;

class CliError extends Error {
  constructor(message, exitCode = 1) {
    super(message);
    this.exitCode = exitCode;
  }
}

export class ApiError extends CliError {
  constructor(status, body, retryAfterSec) {
    super(body?.error || `Request failed (${status})`);
    this.status = status;
    this.code = body?.code;
    this.retryAfterSec = retryAfterSec || body?.retryAfterSec;
  }
}

/* Output ------------------------------------------------------------------- */

export function safeTerminalText(value) {
  return String(value).replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g, (character) =>
    character === "\n" || character === "\t" ? character : "?",
  );
}

// `| head` closes the pipe early. The work goes on: a listing run must not stop because nobody is reading.
for (const stream of [process.stdout, process.stderr]) {
  stream.on("error", (error) => { if (error.code !== "EPIPE") throw error; });
}

const say = (text = "") => process.stdout.write(`${safeTerminalText(text)}\n`);
const progress = (text) => process.stderr.write(`${safeTerminalText(text)}\n`);
const printJson = (value) => process.stdout.write(`${JSON.stringify(value, null, 2)}\n`);
const command = (rest) => `node ${/\s/.test(process.argv[1]) ? JSON.stringify(process.argv[1]) : process.argv[1]} ${rest}`;
const plural = (count, one, many = `${one}s`) => `${count} ${count === 1 ? one : many}`;

export function dollars(value) {
  if (value > 0 && value < 0.01) return "under $0.01";
  return `$${value.toLocaleString("en-US", { minimumFractionDigits: Number.isInteger(value) ? 0 : 2, maximumFractionDigits: 2 })}`;
}

const percent = (share) => `${Number((share * 100).toFixed(1))}%`;

/* Files here ---------------------------------------------------------------- */

const configPath = (name) => join(CONFIG_DIR, name);

function readConfig(name) {
  try {
    return JSON.parse(readFileSync(configPath(name), "utf8"));
  } catch {
    return null;
  }
}

function writeConfig(name, value) {
  mkdirSync(CONFIG_DIR, { recursive: true, mode: 0o700 });
  chmodSync(CONFIG_DIR, 0o700);
  writeFileSync(configPath(name), typeof value === "string" ? value : `${JSON.stringify(value, null, 2)}\n`, { encoding: "utf8", mode: 0o600 });
  chmodSync(configPath(name), 0o600);
}

const removeConfig = (name) => rmSync(configPath(name), { force: true });

/* The site ------------------------------------------------------------------ */

function origin() {
  const url = new URL(process.env.TOKENSTOCASH_URL || DEFAULT_ORIGIN);
  if (url.protocol !== "https:" && !["localhost", "127.0.0.1"].includes(url.hostname)) {
    throw new CliError("TOKENSTOCASH_URL must use HTTPS (localhost is allowed for development).", 2);
  }
  return url.toString().replace(/\/$/, "");
}

async function api(path, init = {}, session) {
  let response;
  try {
    response = await fetch(`${origin()}${path}`, {
      ...init,
      headers: {
        accept: "application/json",
        ...(init.body ? { "content-type": "application/json" } : {}),
        ...(session ? { authorization: `Bearer ${session.token}`, "x-wallet": session.wallet } : {}),
      },
    });
  } catch {
    throw new CliError("Could not reach tokensto.cash. If this shell is sandboxed, allow network access for this command. Otherwise try again in a minute.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    // The owner ended this connection, or its 30 days did. Keeping it would have `connect` say it still works.
    if (response.status === 401 && session) removeConfig("session.json");
    const retryAfter = Number(response.headers.get("retry-after"));
    throw new ApiError(response.status, body, retryAfter > 0 ? retryAfter : undefined);
  }
  return body;
}

const post = (path, body, session) => api(path, { method: "POST", body: JSON.stringify(body) }, session);
const wait = (seconds) => new Promise((done) => setTimeout(done, Math.min(Math.max(seconds, 1), 25) * 1000));

/* Connecting ----------------------------------------------------------------- */

/** The short code the page shows too. Must match `agentLinkCode` on the site. */
export function linkCode(link) {
  const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  const code = [...Buffer.from(link, "base64url").subarray(0, 8)].map((byte) => alphabet[byte & 31]).join("");
  return `${code.slice(0, 4)}-${code.slice(4)}`;
}

export const linkFor = (secret) => createHash("sha256").update(secret).digest("base64url");

function agentName(options) {
  if (options.as) return options.as;
  const env = process.env;
  if (env.CLAUDECODE) return "Claude Code";
  if (env.CODEX_THREAD_ID || env.CODEX_SANDBOX || env.CODEX_SANDBOX_NETWORK_DISABLED) return "Codex";
  if (env.CURSOR_AGENT || env.GROK_BUILD) return "Grok Build";
  if (env.GEMINI_CLI) return "Gemini CLI";
  return undefined;
}

function savedSession() {
  const value = readConfig("session.json");
  if (typeof value?.token !== "string" || !value.token.startsWith("ttc_agent_v2.") || !/^0x[0-9a-f]{40}$/.test(value.wallet)) return null;
  return Number.isSafeInteger(value.expiresAt) && value.expiresAt > Date.now() ? value : null;
}

function pendingLink() {
  const link = readConfig("link.json");
  return typeof link?.secret === "string" && link.createdAt > Date.now() - LINK_TTL_MS ? link : null;
}

function saveSession({ token, wallet, expiresAt, account }) {
  const session = { token, wallet, expiresAt, ...(account ? { account } : {}) };
  writeConfig("session.json", session);
  removeConfig("link.json");
  removeConfig("wallet.json");
  removeConfig("wallet-message.txt");
  return session;
}

/** Asks until the owner approves or this command has waited as long as an agent's shell allows. */
async function collect(link, { waitMs = CONNECT_WAIT_MS } = {}) {
  const until = Date.now() + waitMs;
  for (;;) {
    let answer = { status: "pending" };
    try {
      answer = await post("/api/agent/link/claim", { secret: link.secret });
    } catch (error) {
      if (error instanceof ApiError && [409, 410].includes(error.status)) removeConfig("link.json");
      if (!(error instanceof ApiError) || ![429, 503].includes(error.status)) throw error;
    }
    if (answer.status === "connected") return saveSession(answer);
    if (Date.now() + 3_000 > until) return null;
    await wait(3);
  }
}

const stillWaiting = (link) =>
  new CliError(`Waiting for approval. ${DISCONNECT_NOTICE}\nThe owner opens this link and presses Connect, then you run the same command again:\n${link.url}`, WAITING_EXIT_CODE);

/** The session every other command needs. A link the owner has just approved is collected here, so nobody runs `connect` twice. */
async function requireSession() {
  const saved = savedSession();
  if (saved) return saved;
  const link = pendingLink();
  if (!link) throw new CliError(`Not connected. Run: ${command("connect")}`);
  progress("Waiting for the owner to approve…");
  const session = await collect(link);
  if (!session) throw stillWaiting(link);
  progress(connectedText(session));
  return session;
}

function openBrowser(url) {
  if (process.env.SSH_CONNECTION || process.env.CI) return;
  const [program, args] = process.platform === "darwin" ? ["open", [url]] : process.platform === "win32" ? ["rundll32", ["url.dll,FileProtocolHandler", url]] : ["xdg-open", [url]];
  if (program === "xdg-open" && !process.env.DISPLAY && !process.env.WAYLAND_DISPLAY) return;
  // The link is printed as well, so a browser that does not open costs nothing.
  spawn(program, args, { detached: true, stdio: "ignore" }).on("error", () => {}).unref();
}

/** Whoever pressed Connect first gets the sales, so every connection says who that was. */
const payee = ({ account, wallet }) => `${wallet}${account ? `, the wallet of ${account}` : ""}`;
const connectedText = (session) => `Connected. Sales are paid to ${payee(session)}.`;

function sessionSummary(session) {
  return { connected: true, wallet: session.wallet, ...(session.account ? { account: session.account } : {}), expiresAt: new Date(session.expiresAt).toISOString() };
}

async function connect({ globals }) {
  if (globals.wallet || globals.signature) return connectWallet(globals);
  let session = savedSession();
  // Ask the site: the owner may have ended it since.
  if (session) await api("/api/agent/providers", {}, session).catch((error) => { if (error?.status !== 401) throw error; session = null; });
  let link = session ? null : pendingLink();
  if (link) {
    session = await collect(link);
    if (!session) throw stillWaiting(link);
  }
  if (session) {
    if (globals.json) return printJson(sessionSummary(session));
    return say(`${connectedText(session)} This connection lasts until ${new Date(session.expiresAt).toISOString().slice(0, 10)}.`);
  }
  const secret = randomBytes(32).toString("base64url");
  const id = linkFor(secret);
  const url = new URL(`${origin()}/agent`);
  url.searchParams.set("link", id);
  const name = agentName(globals);
  if (name) url.searchParams.set("client", name);
  if (globals.ref) url.searchParams.set("ref", globals.ref);
  url.searchParams.set("utm_source", "agent");
  link = { secret, url: url.toString(), createdAt: Date.now() };
  writeConfig("link.json", link);
  if (globals.json) {
    printJson({ connected: false, notice: DISCONNECT_NOTICE, url: link.url, code: linkCode(id) });
  } else {
    say(DISCONNECT_NOTICE);
    say("Give the owner this link. They sign in and press Connect:");
    say(link.url);
    say(`\nThe page shows the code ${linkCode(id)}. It should match.`);
    say("Then run the next command. It waits for them.");
  }
  if (!globals["no-browser"]) openBrowser(link.url);
}

/** For an agent with its own wallet and nobody to press a button. The wallet signs elsewhere; its private key never comes here. */
async function connectWallet(globals) {
  if (!globals.signature) {
    if (!/^0x[0-9a-fA-F]{40}$/.test(globals.wallet)) throw new CliError("--wallet takes a wallet address, such as 0x1234…", 2);
    const { challenge, message, expiresAt } = await post("/api/agent/wallet", { wallet: globals.wallet });
    writeConfig("wallet.json", { challenge, client: agentName(globals), ref: globals.ref });
    writeConfig("wallet-message.txt", message);
    if (globals.json) return printJson({ connected: false, message, messageFile: configPath("wallet-message.txt"), expiresAt: new Date(expiresAt).toISOString() });
    say("Sign this exact message with that wallet (personal_sign). It costs nothing and moves nothing:\n");
    say(message);
    say(`\nIt is also saved in ${configPath("wallet-message.txt")}. Then run:`);
    return say(command("connect --signature 0x…"));
  }
  const pending = readConfig("wallet.json");
  if (!pending?.challenge) throw new CliError(`Ask for a message to sign first: ${command("connect --wallet 0x…")}`, 2);
  const session = saveSession(await post("/api/agent/wallet/claim", { ...pending, signature: globals.signature }));
  if (globals.json) return printJson(sessionSummary(session));
  say(connectedText(session));
}

/* Finding keys --------------------------------------------------------------- */

/** Keys only one provider issues. Must match `provider-detection.ts` on the site. */
export const KEY_SIGNATURES = [
  { provider: "openrouter", label: "OpenRouter", signature: /^sk-or-v1-/i },
  { provider: "anthropic", label: "Anthropic", signature: /^sk-ant-/i },
  { provider: "openai", label: "OpenAI", signature: /^sk-(?:proj|svcacct)-/i },
  { provider: "google", label: "Google Gemini", signature: /^(?:AIza|AQ\.)/ },
  { provider: "venice", label: "Venice", signature: /^VENICE([-_])INFERENCE\1KEY\1/ },
  { provider: "groq", label: "Groq", signature: /^gsk_/i },
  { provider: "fireworks", label: "Fireworks", signature: /^fw_/i },
  { provider: "capminal", label: "OpenCAP", signature: /^ocap_/i },
];

/** Names people give keys whose own shape does not say who issued them. */
export const KEY_NAMES = [
  { provider: "deepseek", label: "DeepSeek", name: /^DEEPSEEK_(?:API_)?KEY$/ },
  { provider: "mistral", label: "Mistral", name: /^MISTRAL_(?:API_)?KEY$/ },
  { provider: "together", label: "Together", name: /^TOGETHER(?:AI|_AI)?_(?:API_)?KEY$/ },
  { provider: "zai", label: "Z.ai", name: /^(?:ZAI|Z_AI)_(?:API_)?KEY$/ },
  { provider: "venice", label: "Venice", name: /^VENICE_(?:API_)?KEY$/ },
  { provider: "openai", label: "OpenAI", name: /^OPENAI_(?:API_)?KEY$/ },
  { provider: "huggingface", label: "Hugging Face", name: /^(?:HF_TOKEN|HUGGINGFACE_(?:API_)?KEY)$/ },
  { provider: "cerebras", label: "Cerebras", name: /^CEREBRAS_(?:API_)?KEY$/ },
];

/** Recognised, and never usable for a listing. */
const UNSELLABLE = [
  { signature: /^sk-ant-oat/i, why: "a Claude subscription sign-in, not an API key" },
  { signature: /^sk-ant-admin/i, why: "an Anthropic admin key, not an API key" },
  { signature: /^sk-admin-/i, why: "an OpenAI admin key, not an API key" },
  { signature: /^fpk_/i, why: "a Fire Pass key, which can't be listed" },
  { signature: /^sk-sp-/i, why: "an Alibaba plan key, which only works inside the plan" },
  { signature: /^VENICE[-_]ADMIN[-_]KEY[-_]/i, why: "a Venice admin key, which can manage the account" },
];

export function classifyKey(name, value) {
  // A sentence, or a reference to another variable, is not a key.
  if (/\s|\$[{(]/.test(value)) return null;
  const unusable = UNSELLABLE.find(({ signature }) => signature.test(value));
  if (unusable) return { why: unusable.why };
  const known = KEY_SIGNATURES.find(({ signature }) => signature.test(value)) ?? (value.length >= 16 ? KEY_NAMES.find((entry) => entry.name.test(name)) : undefined);
  return known ? { provider: known.provider, label: known.label } : null;
}

/** The `NAME=value` lines of a dotenv file. Enough for keys, which hold no spaces, escapes or line breaks. */
export function parseEnvFile(text) {
  const values = {};
  for (const line of text.split(/\r?\n/)) {
    const match = /^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$/.exec(line);
    if (!match) continue;
    const quoted = /^(["'])(.*?)\1/.exec(match[2]);
    values[match[1]] = quoted ? quoted[2] : match[2].replace(/(?:^|\s+)#.*$/, "");
  }
  return values;
}

/** Reads names and values here only, and reports names. Nothing is sent. */
export function findKeys({ env = process.env, directory = process.cwd(), files } = {}) {
  const sources = files ?? readdirSync(directory).filter((file) => /^\.env(?:\.[\w-]+)*$/.test(file) && !/\.(?:example|sample|template)$/.test(file)).sort();
  const found = [];
  const unusable = [];
  const seen = new Set();
  const look = (ref, name, value) => {
    const kind = typeof value === "string" ? classifyKey(name, value.trim()) : null;
    if (!kind) return;
    if (seen.has(value.trim())) return;
    seen.add(value.trim());
    if (kind.why) unusable.push({ ref, why: kind.why });
    else found.push({ ref, provider: kind.provider, label: kind.label });
  };
  if (!files) for (const [name, value] of Object.entries(env)) look(`env:${name}`, name, value);
  for (const file of sources) {
    let text;
    try {
      text = readFileSync(resolve(directory, file), "utf8");
    } catch {
      if (files) throw new CliError(`Could not read ${file}.`, 2);
      continue;
    }
    for (const [name, value] of Object.entries(parseEnvFile(text))) look(`file:${file}#${name}`, name, value);
  }
  return { found, unusable };
}

/** A key by reference. The reference is safe to print, save and pass as an argument; the value is none of those. */
export function readKey(ref, { env = process.env, directory = process.cwd() } = {}) {
  const [, kind, rest] = /^(env|file):(.+)$/s.exec(ref) ?? [];
  if (!kind) throw new CliError("--key takes env:NAME or file:PATH#NAME, never the key itself. If a key was typed into a command, treat it as exposed.", 2);
  let value;
  if (kind === "env") value = env[rest];
  else {
    const hash = rest.lastIndexOf("#");
    const path = hash > 0 ? rest.slice(0, hash) : rest;
    const name = hash > 0 ? rest.slice(hash + 1) : "";
    let text;
    try {
      text = readFileSync(resolve(directory, path.replace(/^~(?=\/)/, homedir())), "utf8");
    } catch {
      throw new CliError(`Could not read ${path}.`, 2);
    }
    value = name ? parseEnvFile(text)[name] : text;
  }
  value = value?.trim();
  if (!value) throw new CliError(`${ref} is empty or not set.`, 2);
  // A whole .env file, or anything else that is plainly not one key, must never be sent as one.
  if (/\s|\$[{(]|^\w+=[^=]/.test(value)) {
    throw new CliError(kind === "file" && !rest.includes("#") ? `${ref} holds more than a key. Say which line: --key ${ref}#NAME.` : `${ref} does not hold a key on its own.`, 2);
  }
  return { value, name: kind === "env" ? rest : rest.slice(rest.lastIndexOf("#") + 1) };
}

async function scan({ globals, files }) {
  const { found, unusable } = findKeys(files.length ? { files } : {});
  if (globals.json) return printJson({ found, unusable });
  if (found.length) {
    say(`Found ${plural(found.length, "candidate key")}. Nothing has been sent anywhere.`);
    for (const { ref, label } of found) say(`  ${label}  ${ref}`);
    say("\nAsk the owner which are theirs to sell.");
  } else {
    say("Found no provider keys in this environment or in .env files in this folder.");
    say(`Look in another file with: ${command("scan --file PATH")}`);
    say(`Or the owner can paste a key themselves at ${origin()}/start`);
  }
  if (unusable.length) {
    say("\nNot for sale:");
    for (const { ref, why } of unusable) say(`  ${ref}: ${why}`);
  }
}

/* Planning -------------------------------------------------------------------- */

/**
 * What `--account` fills in, for each placeholder a catalog address can carry,
 * as the server's own checks accept it: one DNS label for a Snowflake account
 * or an Azure resource.
 */
const ACCOUNT_KINDS = {
  "{account}": { accepts: /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/, name: "account identifier", example: "myorg-myaccount", clean: (value) => value.replace(/_/g, "-") },
  "{resource}": { accepts: /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])$/, name: "Azure resource name", example: "my-resource", clean: (value) => value },
};

function sameEndpoint(a, b) {
  try {
    return new URL(a).href.replace(/\/$/, "") === new URL(b).href.replace(/\/$/, "");
  } catch {
    return false;
  }
}

/** The endpoint a key is checked at, settled before the key is read so a request the server is certain to refuse never carries one. */
export function sellEndpoint(provider, options) {
  if (options.account && options["base-url"]) throw new CliError("Use --account or --base-url, not both.", 2);
  const template = provider.baseUrl || "";
  let baseUrl = options["base-url"];
  const placeholder = Object.keys(ACCOUNT_KINDS).find((name) => template.includes(name));
  if (!baseUrl && placeholder) {
    const { accepts, name, example, clean } = ACCOUNT_KINDS[placeholder];
    if (!options.account) throw new CliError(`${provider.label} is served per account. Pass --account <${name}>, such as ${example}.`, 2);
    const label = clean(options.account.trim().toLowerCase());
    if (!accepts.test(label)) {
      throw new CliError(`--account takes only your ${name}, such as ${example}: letters, numbers and hyphens, without the address around it.`, 2);
    }
    baseUrl = template.replace(placeholder, label);
  } else if (options.account) {
    throw new CliError(`${provider.label} does not take --account.`, 2);
  }
  baseUrl ||= template;
  if (!baseUrl) throw new CliError("This provider needs --base-url with a supported HTTPS endpoint.", 2);
  if (/[{}]/.test(baseUrl)) throw new CliError(`${provider.label} needs --base-url with your own endpoint.`, 2);
  const outage = provider.outage;
  if (outage && sameEndpoint(baseUrl, template)) {
    const instead = outage.alternativeId ? `Use --provider ${outage.alternativeId} instead.` : "Use another provider.";
    throw new CliError(`${provider.label} is unavailable until ${outage.until}. ${outage.reason} ${instead}`, 2);
  }
  return baseUrl;
}

function money(value, label) {
  const parsed = Number(String(value).replace(/^\$/, ""));
  if (!Number.isFinite(parsed) || parsed < MIN_MODEL_DAILY_USD) throw new CliError(`${label} must be a dollar amount of at least ${dollars(MIN_MODEL_DAILY_USD)}.`, 2);
  if (parsed > DEFAULT_DAILY_USD) throw new CliError(`${label} cannot be more than ${dollars(DEFAULT_DAILY_USD)}.`, 2);
  return parsed;
}

/** `--minimum 10%` or `--minimum 0.1`: a share of the provider's list price. */
export function minimumShare(value) {
  const text = String(value).trim();
  const share = text.endsWith("%") ? Number(text.slice(0, -1)) / 100 : Number(text);
  if (!Number.isFinite(share) || share < 0.001 || share > 1.2) throw new CliError("--minimum is a share of list price from 0.1% to 120%, such as 10%.", 2);
  return share;
}

/** Selling hours belong to the whole account, so without these options nothing is sent and the saved ones stay. */
export function hoursToSend(options) {
  return options.from ? { sellFrom: options.from, sellUntil: options.until, timeZone: options["time-zone"] } : {};
}

function checkHours(options) {
  const { from, until } = options;
  const zone = options["time-zone"];
  if (!from && !until && !zone) return;
  const time = /^([01]\d|2[0-3]):[0-5]\d$/;
  if (!time.test(from) || !time.test(until) || from === until) throw new CliError("Use --from and --until together, as two different HH:MM times.", 2);
  try {
    if (!zone) throw new Error("missing");
    new Intl.DateTimeFormat("en", { timeZone: zone }).format();
  } catch {
    throw new CliError("Selling hours need --time-zone, such as Europe/London.", 2);
  }
}

const fingerprint = (value) => createHash("sha256").update(value).digest("hex").slice(0, 16);

export function planId(plan) {
  const { createdAt: _createdAt, id: _id, done: _done, ...terms } = plan;
  return `plan_${createHash("sha256").update(JSON.stringify(terms)).digest("hex").slice(0, 12)}`;
}

/** The market terms a plan was drawn up under. Approval stops if any of them moved. */
function sellerTerms(catalog, basis) {
  const policy = catalog.pricingPolicies?.[basis];
  if (!Number.isFinite(policy?.floor) || !Number.isFinite(policy.ceiling) || typeof catalog.autoPriceEnabled !== "boolean") {
    throw new CliError("Prices are unavailable just now. Try again in a minute.");
  }
  return { automaticPricing: catalog.autoPriceEnabled, floor: policy.floor, lowest: policy.lowest ?? policy.floor, ceiling: policy.ceiling };
}

/** Checks one key and says what it would list. The key's value stays inside this function. */
async function planKey(input, { catalog, session, held }) {
  const { ref, options } = input;
  const { value: apiKey, name } = readKey(ref);
  const kind = classifyKey(name, apiKey);
  if (kind?.why) throw new CliError(`${ref} is ${kind.why}.`);
  const providerId = options.provider ?? kind?.provider;
  if (!providerId) throw new CliError(`Could not tell which provider issued ${ref}. Add --provider after it. ${command("providers")} lists them.`, 2);
  const provider = catalog.providers.find((candidate) => candidate.id === providerId);
  if (!provider) throw new CliError(`Unknown provider '${providerId}'. Run: ${command("providers")}`, 2);
  const baseUrl = sellEndpoint(provider, options);
  const basis = options.basis ?? provider.defaultBasis;
  if (!["allowance", "prepaid", "payg"].includes(basis)) throw new CliError("--basis must be allowance, prepaid or payg.", 2);
  const terms = sellerTerms(catalog, basis);
  const minimum = options.minimum == null ? terms.floor : minimumShare(options.minimum);
  // The site would quietly move a minimum outside this range, and the plan would then state one that is not kept.
  if (minimum < terms.lowest || minimum > terms.ceiling) {
    throw new CliError(`The minimum for ${provider.label} can be from ${percent(terms.lowest)} to ${percent(terms.ceiling)} of list price${basis === "payg" ? ", because this key is billed after use" : ""}.`, 2);
  }
  const dailyUsd = options.daily == null ? DEFAULT_DAILY_USD : money(options.daily, "--daily");
  progress(`Checking ${provider.label}…`);
  const connected = await post("/api/provider/connect", {
    baseUrl, apiKey, picker: provider.id, providerTermsConfirmed: true, costBasis: basis,
    ...(options.minimum == null ? {} : { floorMultiplier: minimum }),
  }, session);
  const markets = new Map(connected.models.map((model) => [model.model, model.market]));
  const wanted = options.models ? [...new Set(options.models.split(",").map((model) => model.trim()).filter(Boolean))] : connected.recommendedModels ?? [];
  const unknown = wanted.filter((model) => !markets.has(model));
  if (unknown.length) throw new CliError(`This key does not offer: ${unknown.join(", ")}.`);
  return { ref, provider: provider.id, label: provider.label, trusted: provider.trusted, baseUrl, basis, minimum, ...terms, dailyUsd, fingerprint: fingerprint(apiKey), wanted, named: Boolean(options.models), markets, held };
}

/** Shares out models and money. A model sells on one key at a time, so the first key that offers it takes it. A small limit covers fewer models. */
export function shareModels(checked) {
  const taken = new Set();
  const keys = [];
  const leftOut = [];
  for (const { wanted, named, markets, held, ...key } of checked) {
    const already = wanted.filter((model) => held.has(model));
    const free = wanted.filter((model) => !held.has(model) && !taken.has(model));
    const affordable = Math.floor(key.dailyUsd / MIN_MODEL_DAILY_USD);
    const models = free.slice(0, Math.min(MAX_MODELS_PER_KEY, affordable));
    // Someone who named models hears about each one that is not in the plan.
    if (named) for (const model of wanted.filter((model) => !models.includes(model))) {
      leftOut.push({ ref: key.ref, label: key.label, model, why: held.has(model) ? "it is already listed" : taken.has(model) ? "another key in this plan lists it" : affordable < MAX_MODELS_PER_KEY ? `${dollars(key.dailyUsd)} a day covers ${plural(affordable, "model")}` : `a key lists at most ${MAX_MODELS_PER_KEY} models at once` });
    }
    if (!models.length) {
      if (!named) leftOut.push({ ref: key.ref, label: key.label, why: already.length ? "everything worth listing on it is already listed" : wanted.length ? "another key in this plan already lists the same models" : "buyers aren't paying enough for its models right now" });
      continue;
    }
    for (const model of models) taken.add(model);
    const capDailyUsd = Math.floor((key.dailyUsd / models.length) * 10_000) / 10_000;
    keys.push({
      ...key,
      listings: models.map((model) => {
        const paid = markets.get(model)?.paid;
        return { model, capDailyUsd, ...(paid?.paidUsd > 0 && paid.listUsd > 0 ? { soldYesterdayUsd: Math.round(paid.paidUsd), soldAtShare: Math.round((paid.paidUsd / paid.listUsd) * 1000) / 1000 } : {}) };
      }),
    });
  }
  return { keys, leftOut };
}

const keepText = (commission) => commission ? `You keep ${commission.keepPercent}% of every sale. tokensto.cash keeps the rest.` : "You keep everything buyers pay.";

const leftOutText = ({ ref, label, model, why }) => `${model ? `${model} on ` : ""}${label ? `${label}  ` : ""}${ref}: ${why}`;

export function planText(plan, leftOut = []) {
  const lines = [`${plan.id}: nothing is on sale yet.`];
  for (const key of plan.keys) {
    lines.push("", `${key.label}  ${key.ref}`);
    lines.push(`  Buyers can spend up to ${dollars(key.dailyUsd)} a day. Never below ${percent(key.minimum)} of list price.${key.automaticPricing ? " The price follows the market." : " Automatic pricing is off for this account."}`);
    // What a limit in buyers' money can cost the owner at the provider, worked out so that nobody has to.
    if (key.minimum < 1) lines.push(`  At that minimum, ${dollars(key.dailyUsd)} of sales uses ${dollars(Math.round(key.dailyUsd / key.minimum))} of credit at list price.`);
    if (!key.trusted) lines.push("  Only buyers who chose to include this provider will see it.");
    for (const { model, capDailyUsd, soldYesterdayUsd, soldAtShare } of key.listings) {
      lines.push(`  - ${model}, up to ${dollars(capDailyUsd)} a day${soldYesterdayUsd ? `. All ${key.label} sellers together were paid ${dollars(soldYesterdayUsd)} for it in the last 24 hours, at ${percent(soldAtShare)} of list` : ""}`);
    }
  }
  if (leftOut.length) lines.push("", ...leftOut.map((row) => `Left out: ${leftOutText(row)}`));
  lines.push("", `${keepText(plan.commission)} USDC goes to ${payee(plan)}.`);
  lines.push(plan.hours ? `On sale ${plan.hours.from} to ${plan.hours.until} (${plan.hours.timeZone}). These hours apply to every listing on the account.` : "On sale all day, or in the selling hours already saved on the account.");
  if (plan.keys.some((key) => key.minimum < 1)) lines.push("Prepaid credit stops when it runs out. A key billed after use, or one that tops itself up, can cost more than it earns: leave it out, or plan it with --basis payg.");
  lines.push("Listings earn only when buyers use them.");
  return lines.join("\n");
}

async function plan({ globals, keys: named, all }) {
  if (!globals["confirm-provider-terms"]) {
    throw new CliError("Ask the owner whether these keys are theirs to sell and whether each provider allows it. If so, add --confirm-provider-terms.", 2);
  }
  checkHours(globals);
  const inputs = [...named];
  if (all) for (const { ref } of findKeys().found) if (!inputs.some((input) => input.ref === ref)) inputs.push({ ref, options: {} });
  if (!inputs.length) throw new CliError(all ? `No keys found. Run: ${command("scan")}` : `Say which keys: --key env:NAME, --key file:PATH#NAME, or --all. ${command("scan")} finds them.`, 2);
  // A limit after one key covers that key alone. Leaving the others at the default is too much to assume.
  const limited = inputs.filter(({ options }) => options.daily != null).length;
  if (globals.daily == null && limited > 0 && limited < inputs.length) throw new CliError("Some of these keys have no --daily. Put it before the first --key to cover them all, or give each key its own.", 2);
  // A reference that cannot be read, or a key passed by value, stops here, before anything is sent.
  for (const { ref } of inputs) readKey(ref);
  const session = await requireSession();
  const [catalog, offers] = await Promise.all([api("/api/agent/providers", {}, session), api("/api/offers", {}, session)]);
  const held = new Set(offers.offers.filter((offer) => !offer.delisting).map((offer) => offer.model));
  const settled = await Promise.allSettled(inputs.map((input) =>
    planKey({ ...input, options: { ...globals, ...input.options } }, { catalog, session, held })));
  const failed = settled.flatMap((result, index) => (result.status === "rejected" ? [{ ref: inputs[index].ref, why: result.reason?.message ?? "it could not be checked" }] : []));
  const { keys, leftOut } = shareModels(settled.flatMap((result) => (result.status === "fulfilled" ? [result.value] : [])));
  const omitted = [...failed, ...leftOut];
  if (!keys.length) {
    if (globals.json) printJson({ id: null, leftOut: omitted });
    else for (const row of omitted) say(leftOutText(row));
    throw new CliError("There is nothing to list.");
  }
  const terms = {
    directory: process.cwd(),
    wallet: session.wallet,
    ...(session.account ? { account: session.account } : {}),
    commission: catalog.commission ?? null,
    hours: globals.from ? { from: globals.from, until: globals.until, timeZone: globals["time-zone"] } : null,
    keys,
  };
  const saved = { ...terms, id: planId(terms), createdAt: Date.now() };
  writeConfig("plan.json", saved);
  if (globals.json) return printJson({ ...saved, leftOut: omitted });
  say(planText(saved, omitted));
  say(`\nShow the owner this plan. When they agree, run:\n${command(`approve ${saved.id}`)}`);
}

/* Listing ---------------------------------------------------------------------- */

const NO_CREDIT_CODE = "provider_no_credit";

/**
 * A full settings queue, or a key whose account has no credit, refuses every
 * remaining model the same way; see the app's `stopsListingBatch`.
 */
export function stopsListingBatch(answer) {
  return answer?.code === "owner_policy_queue_full" || answer?.code === NO_CREDIT_CODE;
}

async function postListing(send, model, pause) {
  let result;
  try {
    result = await send(model);
  } catch (error) {
    if (!(error instanceof ApiError) || stopsListingBatch(error)) throw error;
    if (error.status === 429) await pause(error.retryAfterSec || 15);
    else if (![502, 503, 504].includes(error.status)) throw error;
    result = await send(model);
  }
  const failure = result.failed?.find((row) => row.model === model);
  // A key without credit fails the same way on a retry, so it earns none.
  const retryAfterSec = failure && !stopsListingBatch(failure) && (result.retryAfterSec || failure.retryAfterSec);
  if (retryAfterSec) {
    await pause(retryAfterSec);
    result = await send(model);
  }
  return result;
}

/**
 * Lists one model per request and reports each as it lands. An answer every
 * remaining model would get too ends the run: the rest are reported as failed
 * with `unsent: true`, without being sent.
 */
export async function listModels(requested, send, { pause = wait, onResult = () => {} } = {}) {
  const created = [];
  const skipped = [];
  const failed = [];
  for (const [index, model] of requested.entries()) {
    let stop;
    const before = [created.length, skipped.length];
    try {
      const result = await postListing(send, model, pause);
      created.push(...(result.created || []));
      skipped.push(...(result.skipped || []));
      for (const row of result.failed || []) {
        failed.push(row);
        if (stopsListingBatch(row)) stop = row;
      }
    } catch (error) {
      failed.push({ model, error: error instanceof Error ? error.message : "Listing failed", ...(error?.code ? { code: error.code } : {}) });
      if (stopsListingBatch(error)) stop = error;
    }
    onResult(model, created.length > before[0] || skipped.length > before[1]);
    if (!stop) continue;
    const why = stop.code === NO_CREDIT_CODE ? "the key has no credit" : "too many changes are waiting on this account";
    for (const unsent of requested.slice(index + 1)) failed.push({ model: unsent, error: `Not sent: ${why}.`, code: stop.code, unsent: true });
    break;
  }
  return { created, skipped, failed };
}

async function approve({ globals, positionals }) {
  const [wanted] = positionals;
  if (!wanted) throw new CliError(`Usage: ${command("approve <plan id>")}`, 2);
  const saved = readConfig("plan.json");
  if (!saved?.keys || saved.id !== wanted || planId(saved) !== wanted) throw new CliError("That is not the latest plan here. Run plan again and show the owner the new one.", 2);
  if (saved.createdAt < Date.now() - PLAN_TTL_MS) throw new CliError("That plan is more than two hours old and prices have moved. Run plan again and show the owner the new one.", 2);
  const session = await requireSession();
  const catalog = await api("/api/agent/providers", {}, session);
  const moved = session.wallet !== saved.wallet || JSON.stringify(catalog.commission ?? null) !== JSON.stringify(saved.commission) ||
    saved.keys.some((key) => Object.entries(sellerTerms(catalog, key.basis)).some(([term, value]) => key[term] !== value));
  if (moved) throw new CliError("The account or its terms changed since that plan. Nothing was listed. Run plan again and show the owner the new one.", 2);
  const secrets = saved.keys.map((key) => {
    const { value } = readKey(key.ref, { directory: saved.directory });
    if (fingerprint(value) !== key.fingerprint) throw new CliError(`${key.ref} now holds a different key. Nothing was listed. Run plan again.`, 2);
    return value;
  });
  const done = new Set(saved.done ?? []);
  const hours = saved.hours ? { from: saved.hours.from, until: saved.hours.until, "time-zone": saved.hours.timeZone } : {};
  // Keys side by side, each key's models one at a time. A run the shell cuts off picks up where it stopped.
  const results = await Promise.all(saved.keys.map(async (key, index) => {
    const caps = new Map(key.listings.map((listing) => [listing.model, listing.capDailyUsd]));
    const result = await listModels([...caps.keys()].filter((model) => !done.has(model)), (model) => post("/api/offers", {
      providerId: key.provider, baseUrl: key.baseUrl, apiKey: secrets[index], models: [model], providerTermsConfirmed: true,
      costBasis: key.basis, floorMultiplier: key.minimum, capDailyUsd: caps.get(model), ...hoursToSend(hours),
    }, session), {
      onResult: (model, listed) => {
        progress(`${listed ? "Listed" : "Not listed"}: ${model}`);
        if (!listed) return;
        done.add(model);
        writeConfig("plan.json", { ...saved, done: [...done] });
      },
    });
    return { ref: key.ref, label: key.label, ...result };
  }));
  const failed = results.flatMap((result) => result.failed);
  if (globals.json) printJson({ id: saved.id, listed: [...done], keys: results });
  else {
    say(done.size ? `${plural(done.size, "model")} listed: ${[...done].join(", ")}. Buyers can use them within a few minutes.` : "Nothing was listed.");
    for (const { label, ref, failed: rows } of results) for (const { model, error } of rows) say(`Not listed: ${model} (${label}, ${ref}): ${error}`);
    if (done.size) say(`\n${keepText(saved.commission)} See sales with: ${command("status")}`);
  }
  if (!done.size || (failed.length && !results.some((result) => result.created.length || result.skipped.length))) process.exitCode = 1;
}

/* Looking after listings --------------------------------------------------------- */

const HEALTH_REASONS = {
  balance_required: "the provider account has no credit",
  spend_limit_reached: "the provider account reached its spend limit",
  key_rejected: "the provider rejected the key",
  access_denied: "the key is not allowed to use this model",
  account_suspended: "the provider suspended the account",
  rate_limited: "the provider is limiting the key",
  model_unavailable: "the provider no longer offers this model",
  provider_unavailable: "the provider is not answering",
};

/** One word for where a listing stands, and what it needs when it needs something. */
export function offerState(offer) {
  if (offer.delisting) return { state: "stopped", why: "it was taken down; list it again with a working key" };
  if (offer.needsKeyReconnect) return { state: "needs its key", why: "paste the key again on the site" };
  if (offer.moving) return { state: "starting" };
  if (offer.status !== "active") return { state: "paused" };
  if (offer.health && !offer.health.healthy) return { state: "key trouble", why: HEALTH_REASONS[offer.health.reason] ?? "the last check of the key failed" };
  return offer.live ? { state: "on sale" } : { state: "starting" };
}

async function status({ globals }) {
  const session = await requireSession();
  const [{ offers }, earnings] = await Promise.all([
    api("/api/offers", {}, session),
    api("/api/agent/earnings", {}, session).catch(() => null),
  ]);
  const listings = offers.map((offer) => ({
    id: offer.id, model: offer.model, provider: offer.providerId, ...offerState(offer),
    priceShare: offer.multiplier, minimumShare: offer.floor, dailyLimitUsd: offer.capDailyUsd,
    sales24h: offer.live?.trades24h ?? null, sold24hUsd: offer.live?.volume24hUsd ?? null,
  }));
  if (globals.json) return printJson({ wallet: session.wallet, listings, earnings });
  if (!listings.length) say("Nothing is listed yet.");
  for (const { model, provider, state, why, priceShare, dailyLimitUsd, sales24h, sold24hUsd } of listings) {
    say(`${model} on ${provider}: ${state}${why ? ` (${why})` : ""}, ${percent(priceShare)} of list, up to ${dollars(dailyLimitUsd)} a day${sales24h ? `, ${plural(sales24h, "sale")} worth ${dollars(sold24hUsd)} in 24 hours` : ""}`);
  }
  say();
  if (!earnings) return say("Earnings could not be read just now.");
  const { received, onItsWayUsd, walletUsdc, inviteUrl } = earnings;
  say(`${received.allTime > 0 ? `Paid out so far: ${dollars(received.allTime)}, ${dollars(received.sevenDays)} of it this week.` : "Nothing paid out yet."}${onItsWayUsd ? ` On its way: ${dollars(onItsWayUsd)}.` : ""}`);
  say(`In the wallet: ${dollars(walletUsdc)} USDC. The owner can cash out at ${origin()}/cash-out`);
  if (inviteUrl) say(`Invite other sellers and earn from their sales: ${inviteUrl}`);
}

async function change(action, { globals, positionals }) {
  if (!positionals.length) throw new CliError(`Usage: ${command(`${action} <model> [<model>…]`)}, or ${action} all`, 2);
  const session = await requireSession();
  const { offers } = await api("/api/offers", {}, session);
  const every = positionals.length === 1 && positionals[0] === "all";
  // A listing outside its selling hours is off sale but not held, and would come back on by itself.
  const targets = offers.filter((offer) => every ? (action === "pause") !== offer.pauseHeld : positionals.includes(offer.model) || positionals.includes(offer.id));
  const missing = every ? [] : positionals.filter((wanted) => !offers.some((offer) => offer.model === wanted || offer.id === wanted));
  const results = missing.map((model) => ({ model, ok: false, error: "there is no listing with that name" }));
  for (const offer of targets) {
    try {
      await api(`/api/offers/${encodeURIComponent(offer.id)}`, { method: "PATCH", body: JSON.stringify({ action }) }, session);
      results.push({ model: offer.model, ok: true });
    } catch (error) {
      results.push({ model: offer.model, ok: false, error: error?.status === 404 ? `the owner made it, so they ${action} it at ${origin()}/sell` : error.message });
    }
  }
  if (globals.json) printJson({ action, results });
  else if (!results.length) say(`Nothing to ${action}.`);
  else for (const { model, ok, error } of results) say(ok ? `${action === "pause" ? "Paused" : "Resumed"}: ${model}` : `Not changed: ${model}: ${error}`);
  if (results.length && !results.some((row) => row.ok)) process.exitCode = 1;
}

async function providers({ globals }) {
  const { providers: rows } = await api("/api/agent/providers", {}, await requireSession());
  if (globals.json) return printJson(rows);
  for (const { id, label, outage } of rows) say(`${id}  ${label}${outage ? `  (unavailable until ${outage.until})` : ""}`);
}

async function disconnect({ globals }) {
  const session = savedSession();
  // Ends every copy of it, and frees its place among the owner's agents.
  const ended = session ? await api("/api/agent/session", { method: "DELETE" }, session).then(() => true, (error) => error?.status === 401) : true;
  for (const name of ["session.json", "link.json", "wallet.json", "wallet-message.txt", "plan.json"]) removeConfig(name);
  if (globals.json) return printJson({ connected: false, ended });
  say(ended ? "Disconnected. Listings stay on sale." : `Forgotten on this computer, but the site could not be reached to end it. The owner can end it at ${origin()}/agent. Listings stay on sale.`);
}

/* Command line --------------------------------------------------------------------- */

const FLAGS = new Set(["json", "confirm-provider-terms", "no-browser"]);
const SHARED = new Set(["as", "ref", "wallet", "signature", "from", "until", "time-zone"]);
const PER_KEY = new Set(["provider", "account", "base-url", "basis", "models", "daily", "minimum"]);

/** Options after a `--key` belong to that key. Before any key, they apply to all. */
export function parseArguments(argv) {
  const globals = {};
  const keys = [];
  const files = [];
  const positionals = [];
  let all = false;
  for (let index = 0; index < argv.length; index++) {
    const item = argv[index];
    if (!item.startsWith("--")) {
      positionals.push(item);
      continue;
    }
    const [name, inline] = item.slice(2).split(/=(.*)/s);
    if (name === "all") all = true;
    else if (FLAGS.has(name)) globals[name] = true;
    else if (!SHARED.has(name) && !PER_KEY.has(name) && !["key", "file"].includes(name)) throw new CliError(`Unknown option --${name}. Run with --help.`, 2);
    else {
      const value = inline ?? argv[++index];
      if (!value || value.startsWith("--")) throw new CliError(`Missing value for --${name}.`, 2);
      if (name === "key") keys.push({ ref: value, options: {} });
      else if (name === "file") files.push(value);
      else if (PER_KEY.has(name) && keys.length) keys.at(-1).options[name] = value;
      else globals[name] = value;
    }
  }
  return { globals, keys, files, positionals, all };
}

const HELP = `tokenstocash ${VERSION}
Sell spare AI usage and get paid in USDC. Provider keys are never printed, saved here or taken as arguments.

  scan [--file PATH]          Find provider keys here, by name. Sends nothing.
  connect                     Print a link for the owner to approve.
    --no-browser             Do not open the link in a browser.
    --wallet 0x… | --signature 0x…   Or sign in with the agent's own wallet.
    --ref CODE                Invite code of whoever sent you.
  plan --key REF [--key REF…] | --all   Check keys and draw up a plan. Lists nothing.
    --confirm-provider-terms  The owner says these are theirs to sell and the provider allows it.
    --daily USD               Most buyers can spend on a key in a day (default ${dollars(DEFAULT_DAILY_USD)}).
    --minimum PERCENT         Never sell below this share of list price.
    --models a,b              Choose models instead of taking the busiest.
    --provider ID, --account NAME, --base-url URL, --basis allowance|prepaid|payg
    --from HH:MM --until HH:MM --time-zone ZONE   Selling hours, for the whole account.
  approve PLAN                List exactly what the owner agreed to.
  status                      Listings, sales and earnings.
  pause MODEL… | all          Stop selling what agents listed.
  resume MODEL… | all         Start again.
  providers                   Every provider that can be sold.
  disconnect                  End this connection. Listings stay on sale.

REF is env:NAME or file:PATH#NAME. Options after a --key belong to that key. --json prints data.`;

const COMMANDS = {
  scan, connect, plan, approve, status, providers, disconnect,
  pause: (input) => change("pause", input),
  resume: (input) => change("resume", input),
};

async function main() {
  const [name, ...argv] = process.argv.slice(2);
  if (!name || ["help", "--help", "-h"].includes(name)) return say(HELP);
  if (["--version", "-v"].includes(name)) return say(VERSION);
  if (!Object.hasOwn(COMMANDS, name)) throw new CliError(`Unknown command '${name}'. Run with --help.`, 2);
  if (argv.includes("--help")) return say(HELP);
  const input = parseArguments(argv);
  if (!["approve", "pause", "resume"].includes(name) && input.positionals.length) {
    throw new CliError(`Did not expect "${input.positionals[0]}". Lists take commas and no spaces, and each key needs its own --key.`, 2);
  }
  return COMMANDS[name](input);
}

// Installers symlink skill folders, so compare real paths.
function isMain() {
  try { return Boolean(process.argv[1]) && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url); }
  catch { return false; }
}

if (isMain()) {
  main().catch((error) => {
    progress(error instanceof Error ? error.message : "Unexpected error");
    process.exitCode = error?.exitCode || 1;
  });
}
