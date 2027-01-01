#!/usr/bin/env node
// Checks HTML page metadata for SEO copy: title and meta description length, keyword stuffing, ranking claims, stock phrases and H1.
//   node seo.mjs page.html [more.html] [--json] [--redact] [--fail]
// Exit code: 0 printed the report, 2 with --fail when there is at least one finding, 1 wrong usage.
// The written guidance is in references/mediums/product/seo.md.
import { existsSync, readFileSync } from "node:fs";
import { extname } from "node:path";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";
import { redactText, redactValue } from "./redact.mjs";

const SUPPORTED = new Set([".html", ".htm"]);
const TITLE_MAX = 60, DESC_MIN = 70, DESC_MAX = 160;
const STOP = new Set("the and for with from your our you are this that have has was were will can not but all any new one two more than into page site shop store a an of to in on at by or as is it be we they their".split(" "));
const RANKING = /(?:^|[^\p{L}\p{N}])(?:#1|no\.?\s*1\b|number one|nomor\s*1|award[- ]winning|100\s*%\s*guaranteed|terpercaya|terbaik di\s+\p{L}+)(?=$|[^\p{L}\p{N}])/iu;
const SLOP = /\b(?:look no further|order now|click here|hubungi kami sekarang|klik di sini|in today['’]s digital world|one[- ]stop shop|unlock your potential|elevate your brand|game[- ]changer|limited time|last chance|act now)\b/iu;
const ATTR = /([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+))/g;

function decode(text) {
  const named = { amp: "&", quot: "\"", apos: "'", lt: "<", gt: ">", nbsp: " " };
  return text.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, code) => {
    if (/^#x/i.test(code)) { try { return String.fromCodePoint(parseInt(code.slice(2), 16)); } catch { return m; } }
    if (code.startsWith("#")) { try { return String.fromCodePoint(Number(code.slice(1))); } catch { return m; } }
    return named[code.toLowerCase()] ?? m;
  });
}
const cleanText = (raw) => decode(raw.replace(/<[^>]*>/g, " ")).replace(/\s+/g, " ").trim();
const blank = (match) => match.replace(/[^\n]/g, " ");
function mask(source) {
  return source.replace(/<!--[\s\S]*?-->/g, blank).replace(/<(script|style)\b[^>]*>[\s\S]*?<\/\1\s*>/gi, blank);
}
function lineAt(text, index) {
  let line = 1;
  for (let i = 0; i < index && i < text.length; i++) if (text.charCodeAt(i) === 10) line++;
  return line;
}
function attrs(body) {
  const out = {};
  for (const m of body.matchAll(ATTR)) out[m[1].toLowerCase()] = decode(m[2] ?? m[3] ?? m[4] ?? "").replace(/\s+/g, " ").trim();
  return out;
}
function stuffing(text, maxRepeat) {
  if (/#[\p{L}\d_]+/u.test(text)) return "hashtag";
  if ((text.match(/[|•]/gu) ?? []).length >= 2) return "separator list";
  const counts = new Map();
  for (const m of text.toLowerCase().matchAll(/[\p{L}\p{N}]{3,}/gu)) {
    if (STOP.has(m[0])) continue;
    counts.set(m[0], (counts.get(m[0]) ?? 0) + 1);
  }
  for (const [word, n] of counts) if (n >= maxRepeat) return `"${word}" repeated ${n} times`;
  return "";
}

/**
 * Inspect one HTML page for weak SEO title, meta description and H1 copy.
 * @param {string} source
 * @param {{ file?: string }} [options]
 * @returns {{ file: string, findings: Array<{ rule: string, line: number, quote: string, why: string, fix: string }> }}
 */
export function inspectSeo(source, { file = "" } = {}) {
  const masked = mask(source), findings = [];
  const add = (rule, line, quote, why, fix) => findings.push({ rule, line, quote, why, fix });
  const check = (kind, text, line, quote) => {
    if (!text) return;
    const length = [...text].length, label = kind === "title" ? "Title" : "Meta description";
    if (kind === "title" && length > TITLE_MAX) add("seo-title-long", line, quote, `${label} is ${length} characters; search results often cut after about ${TITLE_MAX}.`, "Put the specific promise first and shorten it to about 50 to 60 characters; move the brand to the end or drop it.");
    if (kind === "description" && length > DESC_MAX) add("seo-description-long", line, quote, `${label} is ${length} characters; search snippets often cut after about ${DESC_MAX}.`, "Keep one concrete fact and cut to about 140 to 160 characters.");
    if (kind === "description" && length < DESC_MIN) add("seo-description-short", line, quote, `${label} is only ${length} characters and may say too little about the page.`, "Add one concrete fact from the page (price, place, date, count) and aim for about 140 to 160 characters.");
    const stuff = stuffing(text, kind === "title" ? 3 : 4);
    if (stuff) add("seo-keyword-stuffing", line, quote, `${label} looks like a keyword list (${stuff}).`, "Write one plain phrase a reader would search for; remove repeated keywords, hashtags and pipe-separated lists.");
    if (RANKING.test(text)) add("seo-ranking-claim", line, quote, `${label} makes a ranking or absolute claim that copy cannot promise.`, "Remove it unless the page source has the award or ranking and its date; never invent one.");
    if (SLOP.test(text)) add("seo-slop-phrase", line, quote, `${label} uses stock sales phrasing that adds no fact.`, "Replace it with what the page has, using one concrete detail from the source.");
  };

  const title = masked.match(/<title\b[^>]*>([\s\S]*?)<\/title>/i);
  const titleText = title ? cleanText(title[1]) : "";
  if (!titleText) add("seo-missing-title", title ? lineAt(masked, title.index) : 1, "title missing", "The page has no title text, so search results have to guess what it is.", "Add a unique <title> that says what this page offers, usually about 50 to 60 characters.");
  else check("title", titleText, lineAt(masked, title.index), `title: "${titleText.slice(0, 100)}"`);

  let description = null;
  for (const m of masked.matchAll(/<meta\b((?:[^>"']|"[^"]*"|'[^']*')*)>/gi)) {
    const a = attrs(m[1]);
    if ((a.name ?? "").toLowerCase() === "description") { description = { text: (a.content ?? "").replace(/\s+/g, " ").trim(), line: lineAt(masked, m.index) }; break; }
  }
  if (!description || !description.text) add("seo-missing-description", description ? description.line : 1, "meta description missing", "The page has no meta description, so the search snippet is left to the engine.", "Add <meta name=\"description\"> with one or two plain sentences and one concrete fact, usually about 140 to 160 characters.");
  else check("description", description.text, description.line, `description: "${description.text.slice(0, 100)}"`);

  const h1s = [...masked.matchAll(/<h1\b[^>]*>([\s\S]*?)<\/h1>/gi)].filter((m) => cleanText(m[1]));
  if (!h1s.length) add("seo-missing-h1", 1, "h1 missing", "The page has no visible H1 naming what it is.", "Add one H1 that names the page; use H2 for sections.");
  else if (h1s.length > 1) add("seo-multiple-h1", lineAt(masked, h1s[1].index), `h1: "${cleanText(h1s[1][1]).slice(0, 100)}"`, `The page has ${h1s.length} H1 headings, which splits the page topic.`, "Keep one H1 for the page and change the others to H2 or H3.");

  return { file, findings: findings.sort((a, b) => a.line - b.line || a.rule.localeCompare(b.rule)) };
}

function report(result, redactOn) {
  const view = (s) => (redactOn ? redactText(s) : s);
  if (!result.findings.length) return view(`${result.file}: no SEO findings.`);
  const lines = [view(`${result.file}: ${result.findings.length} SEO finding${result.findings.length === 1 ? "" : "s"}`)];
  for (const f of result.findings) lines.push(view(`  line ${f.line} [${f.rule}] ${f.quote}\n    ${f.why} Fix: ${f.fix}`));
  return lines.join("\n");
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), json = args.includes("--json"), redactOn = args.includes("--redact"), fail = args.includes("--fail");
  try { assertFlags(args, { flags: ["--json", "--redact", "--fail"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const files = args.filter((x) => !x.startsWith("--"));
  if (!files.length) {
    console.error("Usage: node seo.mjs <file.html> [more.html] [--json] [--redact] [--fail]");
    console.error("The SEO copy guidance is in references/mediums/product/seo.md.");
    process.exit(1);
  }
  const results = [];
  for (const file of files) {
    if (!existsSync(file)) { console.error(`not-just-x: file not found: ${file}`); process.exit(1); }
    if (!SUPPORTED.has(extname(file).toLowerCase())) { console.error(`not-just-x: seo.mjs reads .html and .htm; use references/mediums/product/seo.md for ${file}`); process.exit(1); }
    results.push(inspectSeo(readFileSync(file, "utf8"), { file }));
  }
  if (json) console.log(JSON.stringify(redactOn ? redactValue(results) : results.length === 1 ? results[0] : results, null, 2));
  else for (const r of results) console.log(report(r, redactOn));
  if (fail && results.some((r) => r.findings.length)) process.exitCode = 2;
}
