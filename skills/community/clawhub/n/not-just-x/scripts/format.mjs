#!/usr/bin/env node
// Checks typography habits in CSS, HTML and SVG: font families, body text size, line height, line length and page margins.
//   node format.mjs styles.css [more.css|.html|.svg] [--json] [--redact] [--fail]
// Exit code: 0 printed the report, 2 with --fail when there is at least one finding, 1 wrong usage.
// The written guidance for every medium is in references/formatting.md.
import { existsSync, readFileSync } from "node:fs";
import { extname } from "node:path";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";
import { redactText, redactValue } from "./redact.mjs";

const GENERIC_FONTS = new Set(["serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-serif", "ui-sans-serif", "ui-monospace", "ui-rounded", "emoji", "math", "fangsong", "inherit", "initial", "unset", "revert"]);
const BODY_SELECTOR = /(?:^|[\s,>+~])(?:body|html|main|article|p|li|td|th|dd|blockquote|\.prose|\.content|\.post|\.article|\.entry)(?:$|[\s,.:#[])/i;
const HEADING_SELECTOR = /(?:^|[\s,>+~])h[1-6](?:$|[\s,.:#[])/i;
const TWO_FAMILY_LIMIT = 3; // display + text + one monospace is plenty

function lineAt(text, index) {
  let line = 1;
  for (let i = 0; i < index && i < text.length; i++) if (text.charCodeAt(i) === 10) line++;
  return line;
}

function parseDeclarations(body, text, baseOffset, selector) {
  const out = [];
  for (const m of body.matchAll(/([-\w]+)\s*:\s*([^;]+)/g)) {
    out.push({ selector, prop: m[1].toLowerCase(), value: m[2].replace(/\s+/g, " ").trim(), line: lineAt(text, baseOffset + m.index) });
  }
  return out;
}

function parseCss(css, text, baseOffset, file) {
  const decls = [];
  for (const block of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const rawSelector = block[1].trim();
    if (!rawSelector || rawSelector.startsWith("@keyframes") || rawSelector.startsWith("@font-face")) continue;
    const selector = rawSelector.split("{").pop().trim();
    if (!selector || /^(?:@media|@supports|@container|@layer)\b/i.test(selector)) continue;
    decls.push(...parseDeclarations(block[2], text, baseOffset + block.index + block[0].indexOf("{") + 1, selector));
  }
  return decls;
}

function parseHtml(html, text, file) {
  const decls = [];
  for (const m of html.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/gi)) {
    decls.push(...parseCss(m[1], text, m.index + m[0].indexOf(">") + 1, file));
  }
  for (const m of html.matchAll(/\sstyle\s*=\s*(?:"([^"]*)"|'([^']*)')/gi)) {
    decls.push(...parseDeclarations(m[1] ?? m[2], text, m.index + m[0].indexOf("=") + 1, "inline"));
  }
  for (const m of html.matchAll(/<font\b[^>]*\bsize\s*=\s*["']?([^"'\s>]+)/gi)) {
    decls.push({ selector: "font", prop: "font-size", value: m[1], line: lineAt(text, m.index), legacyTag: true });
  }
  return decls;
}

function px(value) {
  const m = value.match(/^(-?\d*\.?\d+)\s*(px|rem|em|pt)?$/i);
  if (!m) return null;
  const n = Number(m[1]), unit = (m[2] ?? "px").toLowerCase();
  if (unit === "px") return n;
  if (unit === "pt") return n * 4 / 3;
  return n * 16; // rem and em approximated against a 16px root
}

function mm(value) {
  const m = value.match(/^(-?\d*\.?\d+)\s*(mm|cm|in|pt|px)?$/i);
  if (!m) return null;
  const n = Number(m[1]), unit = (m[2] ?? "px").toLowerCase();
  if (unit === "mm") return n;
  if (unit === "cm") return n * 10;
  if (unit === "in") return n * 25.4;
  if (unit === "pt") return n * 25.4 / 72;
  return n * 25.4 / 96;
}

function families(value) {
  return value.split(",").map((f) => f.trim().replace(/^["']|["']$/g, "").toLowerCase()).filter((f) => f && !GENERIC_FONTS.has(f));
}

function zeroShorthand(value) {
  return /^0(?:px|em|rem|%|pt|mm|cm|in)?(?:\s+0(?:px|em|rem|%|pt|mm|cm|in)?)*$/i.test(value.trim());
}

/**
 * Inspect one CSS or HTML/SVG text for typography habits that hurt readability.
 * @param {string} source
 * @param {{ file?: string }} [options]
 * @returns {{ file: string, findings: Array<{ rule: string, line: number, selector: string, quote: string, why: string, fix: string }> }}
 */
export function inspectFormat(source, { file = "" } = {}) {
  const ext = extname(file).toLowerCase();
  const decls = ext === ".css" ? parseCss(source, source, 0, file) : parseHtml(source, source, file);
  const findings = [];
  const add = (rule, line, selector, quote, why, fix) => findings.push({ rule, line, selector: selector || "all", quote, why, fix });
  const bodyState = new Map();

  const familyDecls = decls.filter((d) => d.prop === "font-family" && families(d.value).length);
  const uniqueFamilies = [...new Set(familyDecls.flatMap((d) => families(d.value)))];
  if (uniqueFamilies.length > TWO_FAMILY_LIMIT) {
    const first = familyDecls[0];
    add("format-font-pile", first.line, first.selector, uniqueFamilies.slice(0, 6).join(", "), `${uniqueFamilies.length} font families compete for attention; most pages read better with two or three (display, text, mono).`, "Keep one or two text families plus one monospace, and remove the rest or move them to a brand asset.");
  }

  for (const d of decls) {
    const isBody = BODY_SELECTOR.test(d.selector) || d.selector === "inline" || d.selector === "font";
    if (d.prop === "font-size") {
      const size = px(d.value);
      if (d.legacyTag) { add("format-tiny-text", d.line, d.selector, `<font size="${d.value}">`, "The old <font size> tag bypasses the stylesheet and usually produces tiny or inconsistent text.", "Set the size in CSS with rem units and at least 14px for body text."); continue; }
      if (size === null) continue;
      if (isBody && !HEADING_SELECTOR.test(d.selector) && size < 14) add("format-tiny-text", d.line, d.selector, `font-size: ${d.value}`, "Body text below 14px is hard to read on phones and laptops.", "Set body text to 16px (1rem) or at least 14px, and use 12px only for short metadata.");
      else if (size < 12) add("format-tiny-text", d.line, d.selector, `font-size: ${d.value}`, "Text below 12px is unreadable for many readers without zooming.", "Raise it to at least 12px, or 14px for anything a reader needs.");
    }
    if (d.prop === "line-height" && isBody && !HEADING_SELECTOR.test(d.selector)) {
      const raw = d.value.trim(), pct = raw.match(/^(\d*\.?\d+)\s*%$/), unitless = raw.match(/^(\d*\.?\d+)$/);
      const ratio = pct ? Number(pct[1]) / 100 : unitless ? Number(unitless[1]) : null;
      if (ratio !== null && ratio < 1.3) add("format-tight-leading", d.line, d.selector, `line-height: ${d.value}`, "Lines closer than about 1.3 collide on long paragraphs.", "Use 1.4 to 1.6 for body text; keep 1.15 to 1.3 for headings.");
    }
    if (d.prop === "max-width" && BODY_SELECTOR.test(d.selector) && !HEADING_SELECTOR.test(d.selector)) {
      const ch = d.value.match(/^(\d*\.?\d+)\s*ch$/i), size = px(d.value);
      if ((ch && Number(ch[1]) > 85) || (size !== null && size > 900)) add("format-wide-measure", d.line, d.selector, `max-width: ${d.value}`, "Long lines make the eye lose its place when returning to the next line.", "Limit reading columns to about 45-75 characters (60ch to 75ch, roughly 640px to 760px).");
    }
    if (d.selector.toLowerCase().includes("@page") && d.prop === "margin") {
      const m = mm(d.value);
      if (m !== null && m < 10) add("format-cramped-margin", d.line, d.selector, `margin: ${d.value}`, "Print pages with margins under 10mm feel cramped and get clipped by some printers.", "Use 15mm to 25mm page margins (0.6in to 1in).");
    }
    if (/^(?:body|html)$/i.test(d.selector.trim())) {
      const key = d.selector.trim().toLowerCase(), state = bodyState.get(key) ?? {};
      if ((d.prop === "margin" || d.prop === "padding") && zeroShorthand(d.value)) state[d.prop] = true;
      if ((d.prop === "margin" || d.prop === "padding") && !zeroShorthand(d.value)) state[d.prop] = false;
      state.line ??= d.line;
      bodyState.set(key, state);
    }
  }
  for (const [selector, state] of bodyState) {
    if (state.margin && state.padding) add("format-cramped-margin", state.line, selector, "margin: 0; padding: 0", "Text that touches every edge feels cramped, especially on phones.", "Give the page or main container 16px to 32px of padding and keep readable side margins.");
  }
  return { file, findings: findings.sort((a, b) => a.line - b.line || a.rule.localeCompare(b.rule)) };
}

const FIXED_SUPPORTED = new Set([".css", ".html", ".htm", ".svg"]);

function report(result, redactOn) {
  const view = (s) => (redactOn ? redactText(s) : s);
  if (!result.findings.length) return view(`${result.file}: no typography findings.`);
  const lines = [view(`${result.file}: ${result.findings.length} typography finding${result.findings.length === 1 ? "" : "s"}`)];
  for (const f of result.findings) lines.push(view(`  line ${f.line} [${f.rule}] ${f.selector}: ${f.quote}\n    ${f.why} Fix: ${f.fix}`));
  return lines.join("\n");
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), json = args.includes("--json"), redactOn = args.includes("--redact"), fail = args.includes("--fail");
  try { assertFlags(args, { flags: ["--json", "--redact", "--fail"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const files = args.filter((x) => !x.startsWith("--"));
  if (!files.length) {
    console.error("Usage: node format.mjs <file.css|file.html|file.svg> [more files] [--json] [--redact] [--fail]");
    console.error("For print documents, slides and other formats, use references/formatting.md.");
    process.exit(1);
  }
  const results = [];
  for (const file of files) {
    if (!existsSync(file)) { console.error(`not-just-x: file not found: ${file}`); process.exit(1); }
    if (!FIXED_SUPPORTED.has(extname(file).toLowerCase())) { console.error(`not-just-x: format.mjs reads .css, .html and .svg; use references/formatting.md for ${file}`); process.exit(1); }
    results.push(inspectFormat(readFileSync(file, "utf8"), { file }));
  }
  if (json) console.log(JSON.stringify(redactOn ? redactValue(results) : results.length === 1 ? results[0] : results, null, 2));
  else for (const r of results) console.log(report(r, redactOn));
  if (fail && results.some((r) => r.findings.length)) process.exitCode = 2;
}
