// Decisions for chatgpt-image-gen. No browser and no process.exit.
import path from "node:path";
import { DOMAINS, MATCH_ORDER } from "./domains.mjs";

export const SKILL = "chatgpt-image-gen";
export const HOME_URL = "https://chatgpt.com/";
export const SPACE_NAME = "chatgpt-image-gen";
export const RESULT_TAG = "CHATGPT_IMAGE_GEN ";
export const MIN_WORDS = 60;
export const MAX_WORDS = 120;
export const MAX_IMAGE_BYTES = 20 * 1024 * 1024;
export const IMAGE_PREFIX = "Create one image from the following description. Do not answer with text only.";
export const IMAGE_EXTENSIONS = new Set([".png", ".jpg", ".jpeg", ".webp", ".gif"]);

export const HOW_TO_LOGIN = [
  "Install Ego Lite and put ego-browser on PATH (often ~/.local/bin). Open the Ego Lite app.",
  "Visit https://chatgpt.com/ and sign in to the free ChatGPT account that should create the image.",
  "Leave that chatgpt.com session signed in inside Ego. Do not paste cookies, tokens, or a password.",
  "Re-run check-login. Generate only after exit 0, and only with --yes after the enriched prompt is shown.",
  "Sessions expire. Check login again before the next image. Never type a password.",
];

export const HOW_TO_LOGIN_ZH = [
  "先安装 Ego Lite，并把 ego-browser 放进 PATH（常见 ~/.local/bin）。打开 Ego Lite。",
  "访问 https://chatgpt.com/ ，登录用来生图的免费 ChatGPT 账号。",
  "保持 Ego 里的 chatgpt.com 为登录状态。不要粘贴 Cookie、token 或密码。",
  "重新跑 check-login。只有退出码 0 之后才生成，而且要先给人看扩写结果，确认后再加 --yes。",
  "登录态会过期。每次生图前都要再检查。不要代填密码。",
];

export const LOGIN_TIP =
  "Tell the user: image generation uses the ChatGPT website inside Ego Lite, not the Codex CLI and not an API key. If check-login exits 2, ask them to sign in at https://chatgpt.com/ in Ego, then re-run. Show the enriched prompt and wait for --yes. Never type a password or paste cookies.";

export const LOGIN_TIP_ZH =
  "请告诉用户：生图走 Ego Lite 里的 ChatGPT 网页，不走 Codex CLI，也不用 API key。若 check-login 退出码是 2，请人在 Ego 里打开 https://chatgpt.com/ 登录后再跑。先展示扩写，等人确认后再加 --yes。不要代填密码，不要粘贴 Cookie。";

export const USAGE = `chatgpt-image-gen — domain-aware prompt expansion, then one image on the free ChatGPT website

The enrichment engine is offline. Nothing is typed into ChatGPT without --yes.
Diagrams are not generated: the result tells the agent to draw an SVG instead.
This skill does not call codex exec and does not read an API key.

  node scripts/check-login.mjs [--json] [--keep]
  node scripts/enrich.mjs --idea "a ceramic cup" [--domain photo] [--style "..."] [--palette "..."] [--aspect 3:2]
  node scripts/generate.mjs --idea "a ceramic cup" --out /absolute/path/to/image.png
  node scripts/generate.mjs --idea "a ceramic cup" --out /absolute/path/to/image.png --yes
  node scripts/cleanup.mjs

check-login exits 0 when an account control is visible, and 2 when login is required, unproven, or ego-browser is missing.
enrich prints the English prompt and does not open a browser.
generate without --yes prints the prompt and exits 3.
generate --yes saves one image to --out. Success is that file, with matching image bytes.
A flowchart, timeline, or sequence request exits 0 without sending, and generate is false.
`;

const LIMIT_RE = /image creation limit|reached your image|limit for creating images|图片生成上限|图像生成上限|已达到.{0,12}(?:图片|图像).{0,8}上限/i;
const REFUSAL_RE = /can(?:not|'t) (?:create|generate)|unable to (?:create|generate)|无法生成|不能生成|无法创建/i;
const FILLERS = [
  "Keep the subject specific and in one readable pose.",
  "Separate the foreground, the middle ground, and the background.",
  "Name one light source and the shadow it casts.",
];

export function strip(obj) {
  for (const key of Object.keys(obj)) {
    if (obj[key] === undefined || obj[key] === null || obj[key] === "") delete obj[key];
  }
  return obj;
}

export function wordCount(text) {
  return String(text || "").trim().split(/\s+/).filter(Boolean).length;
}

export function isAuthUrl(url) {
  try {
    const parsed = new URL(String(url || ""));
    const host = parsed.hostname.toLowerCase();
    if (host === "auth.openai.com" || host.endsWith(".auth.openai.com")) return true;
    if ((host === "chatgpt.com" || host.endsWith(".chatgpt.com")) && /^\/auth(?:\/|$)/.test(parsed.pathname)) return true;
    return false;
  } catch {
    return false;
  }
}

export function classifyLogin(snapshot = {}) {
  const url = String(snapshot.url || "");
  const auth = isAuthUrl(url) || Boolean(snapshot.authUrl);
  const account = Boolean(snapshot.accountControl);
  const loginCta = Boolean(snapshot.loginCta);
  if (auth || (loginCta && !account)) {
    return { logged_in: false, login_required: true, code: "login-required" };
  }
  if (account && !loginCta && !auth) {
    return { logged_in: true, login_required: false, code: "logged-in" };
  }
  return { logged_in: false, login_required: true, code: "login-unproven" };
}

export function needsRepaint(snapshot = {}) {
  if (!snapshot || snapshot.ok === false || snapshot.evaluateFailed) return true;
  if (snapshot.accountControl || snapshot.loginCta) return false;
  if (isAuthUrl(snapshot.url)) return false;
  return true;
}

export function limitNotice(text) {
  const source = String(text || "");
  const match = source.match(LIMIT_RE);
  if (!match) return "";
  const start = Math.max(0, match.index - 40);
  return source.slice(start, match.index + match[0].length + 40).replace(/\s+/g, " ").trim();
}

export function refusalNotice(text) {
  const source = String(text || "");
  return REFUSAL_RE.test(source) ? source.slice(0, 180) : "";
}

export function imageKey(src) {
  const value = String(src || "");
  if (value.startsWith("blob:") || value.startsWith("data:")) return value;
  try {
    const parsed = new URL(value);
    return `${parsed.origin}${parsed.pathname}`;
  } catch {
    return value;
  }
}

export function freshImages(before = {}, after = {}) {
  const seen = new Set((before.images || []).map((img) => imageKey(img && img.src)));
  return (after.images || []).filter((img) => img && img.src && !seen.has(imageKey(img.src)));
}

export function classifyGeneration(before = {}, after = {}) {
  const notice = limitNotice(after.assistantText || "") || limitNotice(after.text || "");
  if (notice) return { terminal: true, ok: false, code: "rate-limited", notice };
  const fresh = freshImages(before, after);
  if (fresh.length) return { terminal: true, ok: true, code: "image-ready", image: fresh[fresh.length - 1] };
  if (refusalNotice(after.assistantText || "")) {
    return { terminal: true, ok: false, code: "generation-failed", reason: "refused" };
  }
  return { terminal: false, ok: false, code: "pending" };
}

export function isAllowedImageSrc(src) {
  const value = String(src || "");
  if (value.startsWith("blob:")) return true;
  if (/^data:image\/(png|jpeg|jpg|webp|gif);base64,/i.test(value)) return true;
  try {
    const parsed = new URL(value);
    if (parsed.protocol !== "https:") return false;
    const host = parsed.hostname.toLowerCase();
    if (host === "oaiusercontent.com" || host.endsWith(".oaiusercontent.com")) return true;
    if (host === "openai.com" || host.endsWith(".openai.com")) return true;
    if (host === "chatgpt.com" || host.endsWith(".chatgpt.com")) return true;
    return false;
  } catch {
    return false;
  }
}

export function decodeDataUrl(src) {
  const match = String(src || "").match(/^data:image\/(png|jpeg|jpg|webp|gif);base64,([A-Za-z0-9+/=\s]+)$/);
  if (!match) return null;
  return Buffer.from(match[2].replace(/\s+/g, ""), "base64");
}

export function sniffImage(bytes) {
  const buf = Buffer.isBuffer(bytes) ? bytes : Buffer.from(bytes || []);
  if (buf.length < 32) return "";
  if (buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47) return "png";
  if (buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return "jpeg";
  if (buf.toString("ascii", 0, 4) === "RIFF" && buf.toString("ascii", 8, 12) === "WEBP") return "webp";
  if (buf.toString("ascii", 0, 6) === "GIF87a" || buf.toString("ascii", 0, 6) === "GIF89a") return "gif";
  return "";
}

export function extensionKind(file) {
  const ext = path.extname(String(file || "")).toLowerCase();
  if (ext === ".jpg" || ext === ".jpeg") return "jpeg";
  if (ext === ".png" || ext === ".webp" || ext === ".gif") return ext.slice(1);
  return "";
}

export function assertOutputPath(file) {
  const raw = String(file || "");
  if (!raw) throw new Error("Missing --out");
  if (!path.isAbsolute(raw)) throw new Error("--out must be an absolute path");
  if (raw.includes("\0")) throw new Error("--out is not a file path");
  const resolved = path.resolve(raw);
  if (resolved === path.parse(resolved).root) throw new Error("Refuse to use the filesystem root as --out");
  if (!IMAGE_EXTENSIONS.has(path.extname(resolved).toLowerCase())) {
    throw new Error("--out must end in .png, .jpg, .jpeg, .webp, or .gif");
  }
  return resolved;
}

export async function saveImage({ fsImpl, file, bytes, force = false }) {
  const kind = sniffImage(bytes);
  if (!kind) return { ok: false, code: "not-an-image" };
  if (bytes.length > MAX_IMAGE_BYTES) return { ok: false, code: "image-too-large" };
  const expected = extensionKind(file);
  if (!expected) return { ok: false, code: "type-mismatch", media_type: kind };
  if (expected !== kind) return { ok: false, code: "type-mismatch", media_type: kind };
  if (!force && fsImpl.existsSync(file)) return { ok: false, code: "output-exists" };
  await fsImpl.promises.mkdir(path.dirname(file), { recursive: true });
  await fsImpl.promises.writeFile(file, bytes);
  const written = await fsImpl.promises.readFile(file);
  if (!written.equals(Buffer.from(bytes))) return { ok: false, code: "write-mismatch" };
  return { ok: true, code: "saved", path: file, bytes: written.length, media_type: kind };
}

function keywordHit(idea, patterns) {
  const text = String(idea || "");
  return patterns.some((pattern) => new RegExp(pattern, "i").test(text));
}

export function resolveDomain(idea, explicit) {
  if (explicit) {
    const domain = DOMAINS[explicit];
    if (!domain) return { ok: false, code: "unknown-domain", error: `Unknown --domain ${explicit}` };
    return { ok: true, domain };
  }
  for (const id of MATCH_ORDER) {
    if (keywordHit(idea, DOMAINS[id].keywords || [])) return { ok: true, domain: DOMAINS[id] };
  }
  return { ok: true, domain: DOMAINS.general };
}

function cleanPiece(value, label, max) {
  const text = String(value || "").replace(/\s+/g, " ").trim();
  if (!text) return "";
  if (text.length > max) throw new Error(`${label} is longer than ${max} characters`);
  return text;
}

export function assemblePrompt({ idea, domain, style, palette, aspect, constraints }) {
  const userStyle = cleanPiece(style, "--style", 80);
  const userPalette = cleanPiece(palette, "--palette", 80);
  const chosenStyle = userStyle || domain.defaultStyle;
  const chosenPalette = userPalette || domain.defaultPalette;
  const frame = aspect ? `Frame ${aspect}.` : domain.defaultFrame;
  const extra = constraints.length ? ` Also keep: ${constraints.join("; ")}.` : "";
  const head = [`Subject: ${idea}.`];
  const optional = [
    `Composition: ${domain.composition}`,
    `Environment: ${domain.environment}`,
    `Light: ${domain.light}`,
    `Details: ${domain.details}`,
  ];
  const tail = [
    `Style: ${chosenStyle}.`,
    `Palette: ${chosenPalette}.`,
    `Constraints: ${domain.constraint}${extra} ${frame}`.replace(/\s+/g, " ").trim(),
  ];
  let chosen = optional.slice();
  const count = (extraFill = []) => wordCount([...head, ...chosen, ...extraFill, ...tail].join(" "));
  while (count() > MAX_WORDS && chosen.length) chosen = chosen.slice(0, -1);
  if (count() > MAX_WORDS) return { ok: false, code: "prompt-too-long", words: count() };
  const fillers = [];
  for (const filler of FILLERS) {
    if (count(fillers) >= MIN_WORDS) break;
    if (count([...fillers, filler]) > MAX_WORDS) break;
    fillers.push(filler);
  }
  const words = count(fillers);
  if (words < MIN_WORDS || words > MAX_WORDS) return { ok: false, code: words > MAX_WORDS ? "prompt-too-long" : "prompt-length", words };
  const prompt = [...head, ...chosen, ...fillers, ...tail].join(" ");
  return { ok: true, prompt, words, style: chosenStyle, palette: chosenPalette };
}

export function enrich(input = {}) {
  let idea = "";
  let constraints = [];
  try {
    idea = cleanPiece(input.idea, "--idea", 240);
    constraints = (input.constraints || []).map((item, index) => cleanPiece(item, `--constraint ${index + 1}`, 80)).filter(Boolean);
  } catch (error) {
    return { ok: false, code: "bad-input", error: error.message };
  }
  if (!idea) return { ok: false, code: "missing-idea", error: "Missing --idea" };
  if (constraints.length > 4) return { ok: false, code: "too-many-constraints", error: "At most 4 --constraint values" };
  const resolved = resolveDomain(idea, input.domain || "");
  if (!resolved.ok) return { ok: false, code: resolved.code, error: resolved.error };
  const domain = resolved.domain;
  const base = {
    ok: true,
    domain: domain.id,
    title: domain.title,
    generate: Boolean(domain.generate),
    directions: domain.directions,
    axes: domain.axes,
  };
  if (!domain.generate) {
    return {
      ...base,
      words: 0,
      prompt: "",
      message: "",
      svg: true,
      svg_notes: "Draw an SVG with real text labels. Do not generate an image. Use a vertical stack of short labels, a warm first box, cool later boxes, and arrows. See references/diagram.md.",
    };
  }
  let aspect = "";
  if (input.aspect) {
    aspect = String(input.aspect).trim();
    if (!/^\d{1,2}:\d{1,2}$/.test(aspect)) return { ok: false, code: "bad-aspect", error: "--aspect must look like 16:9" };
  }
  let built;
  try {
    built = assemblePrompt({ idea, domain, style: input.style, palette: input.palette, aspect, constraints });
  } catch (error) {
    return { ok: false, code: "bad-input", error: error.message };
  }
  if (!built.ok) return { ok: false, code: built.code, error: `Prompt is ${built.words} words; keep the English prompt between ${MIN_WORDS} and ${MAX_WORDS}.`, words: built.words };
  return {
    ...base,
    words: built.words,
    prompt: built.prompt,
    message: `${IMAGE_PREFIX}\n\n${built.prompt}`,
    svg: false,
    style: built.style,
    palette: built.palette,
  };
}

function parseFlags(argv, out, handlers) {
  const args = argv || [];
  if (args.includes("--help") || args.includes("-h")) {
    out.help = true;
    return out;
  }
  for (let i = 0; i < args.length; i += 1) {
    const arg = args[i];
    if (!arg.startsWith("--")) throw new Error(`Unexpected argument: ${arg}`);
    const handler = handlers[arg];
    if (!handler) throw new Error(`Unknown argument: ${arg}`);
    const needs = handler.length > 0;
    if (needs) {
      const value = args[i + 1];
      if (value === undefined || value.startsWith("--")) throw new Error(`Missing value for ${arg}`);
      handler(value);
      i += 1;
    } else {
      handler();
    }
  }
  return out;
}

export function parseCheckArgs(argv) {
  const out = { help: false, json: false, keep: false, taskName: SPACE_NAME };
  return parseFlags(argv, out, {
    "--json": () => { out.json = true; },
    "--keep": () => { out.keep = true; },
    "--task-name": (value) => { out.taskName = value || out.taskName; },
  });
}

export function parseCleanupArgs(argv) {
  const out = { help: false, json: false, taskName: SPACE_NAME };
  return parseFlags(argv, out, {
    "--json": () => { out.json = true; },
    "--task-name": (value) => { out.taskName = value || out.taskName; },
  });
}

function sharedIdeaHandlers(out) {
  return {
    "--idea": (value) => { out.idea = value == null ? "" : String(value); },
    "--domain": (value) => { out.domain = String(value || ""); },
    "--style": (value) => { out.style = String(value || ""); },
    "--palette": (value) => { out.palette = String(value || ""); },
    "--aspect": (value) => { out.aspect = String(value || ""); },
    "--constraint": (value) => { out.constraints.push(String(value || "")); },
    "--json": () => { out.json = true; },
    "--task-name": (value) => { out.taskName = value || out.taskName; },
  };
}

export function parseEnrichArgs(argv) {
  const out = {
    help: false,
    json: false,
    idea: "",
    domain: "",
    style: "",
    palette: "",
    aspect: "",
    constraints: [],
    taskName: SPACE_NAME,
  };
  const parsed = parseFlags(argv, out, sharedIdeaHandlers(out));
  if (parsed.help) return parsed;
  if (!String(parsed.idea || "").trim()) throw new Error("Missing --idea");
  return parsed;
}

export function parseGenerateArgs(argv) {
  const out = {
    help: false,
    json: false,
    yes: false,
    force: false,
    idea: "",
    domain: "",
    style: "",
    palette: "",
    aspect: "",
    constraints: [],
    out: "",
    timeoutMs: 180000,
    taskName: SPACE_NAME,
  };
  const handlers = sharedIdeaHandlers(out);
  handlers["--out"] = (value) => { out.out = String(value || ""); };
  handlers["--yes"] = () => { out.yes = true; };
  handlers["--force"] = () => { out.force = true; };
  handlers["--timeout-ms"] = (value) => { out.timeoutMs = value; };
  const parsed = parseFlags(argv, out, handlers);
  if (parsed.help) return parsed;
  if (!String(parsed.idea || "").trim()) throw new Error("Missing --idea");
  const timeout = Number(parsed.timeoutMs);
  if (!Number.isInteger(timeout) || timeout < 1000 || timeout > 600000) {
    throw new Error("--timeout-ms must be an integer from 1000 to 600000");
  }
  parsed.timeoutMs = timeout;
  if (parsed.yes) parsed.out = assertOutputPath(parsed.out);
  else if (parsed.out) parsed.out = assertOutputPath(parsed.out);
  return parsed;
}

export function pollPlan(timeoutMs) {
  const wait = 5000;
  const attempts = Math.max(1, Math.ceil(Number(timeoutMs) / wait));
  return { pollWaitMs: wait, pollAttempts: attempts };
}

export function formatResult(summary, { asJson = false } = {}) {
  if (!summary || typeof summary !== "object") return "";
  if (!asJson && summary.command === "enrich" && summary.ok) {
    const body = summary.prompt || summary.svg_notes || "";
    return `domain: ${summary.domain}\nwords: ${summary.words}\ngenerate: ${summary.generate}\n---\n${body}\n`;
  }
  if (!asJson && summary.confirmation_required) {
    return [
      "prompt (not sent)",
      `domain: ${summary.domain}`,
      `words: ${summary.words}`,
      `out: ${summary.out || "(missing)"}`,
      "---",
      summary.prompt || summary.svg_notes || "",
      "---",
      "Nothing is sent without --yes.",
      "",
    ].join("\n");
  }
  if (!asJson && summary.exitCode === 0 && summary.path) return `${summary.path}\n`;
  return `${JSON.stringify(summary, null, 2)}\n`;
}

export function egoMissingSummary(command = "check-login") {
  return strip({
    skill: SKILL,
    command,
    ok: false,
    logged_in: false,
    login_required: true,
    exitCode: 2,
    submitted: false,
    code: "ego-missing",
    error: "ego-browser not found on PATH",
    login_tip: LOGIN_TIP,
    login_tip_zh: LOGIN_TIP_ZH,
    how_to_login: [
      "Install Ego Lite, then ensure `ego-browser` is on PATH (often ~/.local/bin).",
      ...HOW_TO_LOGIN,
    ],
    how_to_login_zh: [
      "先安装 Ego Lite，并把 ego-browser 放进 PATH（常见 ~/.local/bin）。",
      ...HOW_TO_LOGIN_ZH,
    ],
  });
}

export function extractTaggedJson(text) {
  const source = String(text || "");
  let from = 0;
  let found = null;
  while (from < source.length) {
    const at = source.indexOf(RESULT_TAG, from);
    if (at < 0) break;
    const raw = source.slice(at + RESULT_TAG.length).trim();
    const end = raw.indexOf("\n");
    const line = (end === -1 ? raw : raw.slice(0, end)).trim();
    try {
      found = JSON.parse(line);
    } catch {
      // A later log line can mention the tag without being the summary.
    }
    from = at + RESULT_TAG.length;
  }
  return found;
}

export function resolveProcessExit(text, code) {
  const summary = extractTaggedJson(text);
  if (summary && typeof summary.exitCode === "number") return summary.exitCode;
  if (code === 0) return 1;
  return code || 1;
}
