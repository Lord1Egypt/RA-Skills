#!/usr/bin/env node
// Checks image alt text in HTML, SVG and Markdown: missing alt, generic labels, filenames, redundant openers, keyword lists and long descriptions.
//   node alt.mjs page.html [more.html|.svg|.md] [--json] [--redact] [--fail]
// Exit code: 0 printed the report, 2 with --fail when there is at least one finding, 1 wrong usage.
// The written guidance is in references/mediums/ux/alt-text.md.
import { existsSync, readFileSync } from "node:fs";
import { extname } from "node:path";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";
import { redactText, redactValue } from "./redact.mjs";

const SUPPORTED = new Set([".html", ".htm", ".svg", ".md", ".markdown"]);
const IMG_TAG = /<img\b((?:[^>"']|"[^"]*"|'[^']*')*)>/gi;
const ALT_ATTR = /(?:^|\s)alt\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))/i;
const MD_IMAGE = /!\[((?:\\.|[^\]\\])*)\]\(\s*(?:<[^>\n]*>|[^)\n]*)\)|!\[((?:\\.|[^\]\\])*)\]\[[^\]\n]*\]/g;
const OPENER = /^(?:(?:an?|the|this|our)\s+)?(?:image|photo|picture|screenshot|illustration|drawing|graphic)\s+(?:of|showing|with|for)\b|^(?:image|photo)\s+de\b|^(?:photo|capture)\s+d['’]|^(?:gambar|foto)(?:\s+(?:produk|dari))?\b|^(?:图片|照片|图像|截图)|^(?:画像|写真|スクリーンショット)|^(?:사진|이미지|그림|스크린샷)/iu;
const GENERIC = new Set(["image", "photo", "picture", "screenshot", "graphic", "illustration", "drawing", "icon", "logo", "untitled", "img", "gambar", "foto", "gambar produk", "foto produk", "tangkapan layar", "图片", "照片", "图像", "截图", "画像", "写真", "사진", "이미지", "그림"]);
const GENERIC_NUMBERED = /^(?:image|photo|picture|screenshot|graphic|gambar|foto|img)[\s_-]*\d+$/iu;
const FILENAME = /^(?:(?:[\w.-]+[\\/])*[\w.-]+\.(?:jpe?g|png|gif|webp|svg|avif|bmp|tiff?|heic)|(?:img|dsc|pxl|photo|image|screenshot|screen[-_ ]?shot|gambar|foto)[-_ ]?\d{2,}(?:[-_.][\w-]+)?)$/iu;
const DYNAMIC = /^(?:\{[^{}]*\}|<%.*%>)$/;
const LONG = 125;
const RULES = {
  "alt-missing": { why: "This image has no alt attribute, so a screen reader cannot tell whether it is informative or decorative.", fix: "Add alt=\"\" for a decorative image, or a short description of what matters for the task." },
  "alt-generic": { why: "Alt text this generic names the file type or element, not what the image shows.", fix: "Describe the subject and what the reader needs, or use alt=\"\" for a decorative image." },
  "alt-filename": { why: "A filename or camera name is not a description.", fix: "Replace it with what the image shows, or alt=\"\" if the image is decorative." },
  "alt-redundant": { why: "Screen readers already announce an image; opening with the image type repeats it.", fix: "Start with the subject: drop \"image of\", \"photo of\", \"gambar\" or \"foto\"." },
  "alt-keywords": { why: "Alt text reads like a keyword list or ad copy, not a description of the image.", fix: "Describe the image in plain words; keep hashtags, separators and slogans out of alt text." },
  "alt-long": { why: "Alt text longer than about 125 characters is slow to listen to and often repeats the page.", fix: "Keep what the reader needs for this task and move extra detail into the page or a longer description." },
  "alt-duplicate": { why: "The same alt text is used on more than one image; one of them may be decorative or need its own description.", fix: "Describe each informative image on its own, or use alt=\"\" for decorative images." },
};

function decode(text) {
  const map = { "&amp;": "&", "&quot;": "\"", "&apos;": "'", "&#39;": "'", "&lt;": "<", "&gt;": ">", "&nbsp;": " " };
  return text.replace(/&(?:amp|quot|apos|#39|lt|gt|nbsp);/gi, (m) => map[m.toLowerCase()] ?? m);
}
const blank = (match) => match.replace(/[^\n]/g, " ");
function mask(source, ext) {
  let out = source;
  if (ext === ".md" || ext === ".markdown") out = out.replace(/^(```|~~~)[^\n]*\n[\s\S]*?^\1\s*$/gm, blank).replace(/`[^`\n]+`/g, blank);
  return out.replace(/<!--[\s\S]*?-->/g, blank).replace(/<(script|style|pre|code)\b[^>]*>[\s\S]*?<\/\1\s*>/gi, blank);
}
function lineAt(text, index) {
  let line = 1;
  for (let i = 0; i < index && i < text.length; i++) if (text.charCodeAt(i) === 10) line++;
  return line;
}
function keywordList(alt) {
  if (/#[\p{L}\d_]+/u.test(alt) || /[|•]/u.test(alt)) return true;
  const parts = alt.split(",").map((part) => part.trim()).filter(Boolean);
  return parts.length >= 4 && parts.every((part) => part.split(/\s+/).length <= 4);
}

/**
 * Inspect one HTML, SVG or Markdown source for weak image alt text.
 * @param {string} source
 * @param {{ file?: string }} [options]
 * @returns {{ file: string, findings: Array<{ rule: string, line: number, quote: string, why: string, fix: string }> }}
 */
export function inspectAlt(source, { file = "" } = {}) {
  const ext = extname(file).toLowerCase();
  const masked = mask(source, ext), findings = [], seen = new Map();
  const check = (raw, line) => {
    const alt = decode(raw).replace(/\s+/g, " ").trim();
    if (!alt || DYNAMIC.test(alt)) return;
    const key = alt.toLowerCase();
    let rule = "";
    if (GENERIC.has(key) || GENERIC_NUMBERED.test(alt)) rule = "alt-generic";
    else if (FILENAME.test(alt)) rule = "alt-filename";
    else if (OPENER.test(alt)) rule = "alt-redundant";
    else if (keywordList(alt)) rule = "alt-keywords";
    else if ([...alt].length > LONG) rule = "alt-long";
    else if (seen.has(key)) rule = "alt-duplicate";
    if (rule) findings.push({ rule, line, quote: `alt="${alt.slice(0, 100)}"`, ...RULES[rule] });
    if (!seen.has(key)) seen.set(key, line);
  };
  for (const m of masked.matchAll(IMG_TAG)) {
    const line = lineAt(masked, m.index), attrs = m[1].match(ALT_ATTR);
    if (!attrs) { findings.push({ rule: "alt-missing", line, quote: m[0].replace(/\s+/g, " ").slice(0, 120), ...RULES["alt-missing"] }); continue; }
    check(attrs[1] ?? attrs[2] ?? attrs[3] ?? "", line);
  }
  if (ext === ".md" || ext === ".markdown") {
    for (const m of masked.matchAll(MD_IMAGE)) check((m[1] ?? m[2] ?? "").replace(/\\([\\[\]])/g, "$1"), lineAt(masked, m.index));
  }
  return { file, findings: findings.sort((a, b) => a.line - b.line || a.rule.localeCompare(b.rule)) };
}

function report(result, redactOn) {
  const view = (s) => (redactOn ? redactText(s) : s);
  if (!result.findings.length) return view(`${result.file}: no alt text findings.`);
  const lines = [view(`${result.file}: ${result.findings.length} alt text finding${result.findings.length === 1 ? "" : "s"}`)];
  for (const f of result.findings) lines.push(view(`  line ${f.line} [${f.rule}] ${f.quote}\n    ${f.why} Fix: ${f.fix}`));
  return lines.join("\n");
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), json = args.includes("--json"), redactOn = args.includes("--redact"), fail = args.includes("--fail");
  try { assertFlags(args, { flags: ["--json", "--redact", "--fail"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const files = args.filter((x) => !x.startsWith("--"));
  if (!files.length) {
    console.error("Usage: node alt.mjs <file.html|file.svg|file.md> [more files] [--json] [--redact] [--fail]");
    console.error("The alt text guidance is in references/mediums/ux/alt-text.md.");
    process.exit(1);
  }
  const results = [];
  for (const file of files) {
    if (!existsSync(file)) { console.error(`not-just-x: file not found: ${file}`); process.exit(1); }
    if (!SUPPORTED.has(extname(file).toLowerCase())) { console.error(`not-just-x: alt.mjs reads .html, .htm, .svg and .md; use references/mediums/ux/alt-text.md for ${file}`); process.exit(1); }
    results.push(inspectAlt(readFileSync(file, "utf8"), { file }));
  }
  if (json) console.log(JSON.stringify(redactOn ? redactValue(results) : results.length === 1 ? results[0] : results, null, 2));
  else for (const r of results) console.log(report(r, redactOn));
  if (fail && results.some((r) => r.findings.length)) process.exitCode = 2;
}
