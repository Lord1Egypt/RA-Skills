#!/usr/bin/env node
// Checks Markdown slide decks for dense slides, long or missing titles, long lines, buzzwords, all-caps, emoji bullets, generic closers and placeholder claims.
//   node slides.mjs deck.md [more.md] [--json] [--redact] [--fail]
// Decks separate slides with ---; a first heading is the slide title; Notes: or Catatan: paragraphs are ignored; fenced code counts as one block.
// Exit code: 0 printed the report, 2 with --fail when there is at least one finding, 1 wrong usage.
// The written guidance is in references/mediums/formal/slides.md.
import { existsSync, readFileSync } from "node:fs";
import { extname } from "node:path";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";
import { redactText, redactValue } from "./redact.mjs";

const SUPPORTED = new Set([".md", ".markdown"]);
const TITLE_MAX = 80, LINES_MAX = 5, WORDS_MAX = 20, MESSAGE_MAX = 100;
const CLOSER = /^(?:(?:thank(?:s| you)(?: (?:so|very) much)?|(?:any )?questions?|q ?& ?a|faq|terima kasih(?: banyak)?|tanya jawab|ada pertanyaan)\s*[!.?]*)$/iu;
const GENERIC_HEADING = /^(?:let['’]?s dive in|our journey|in today['’]s fast-paced world|mari(?: kita)? mulai|perjalanan (?:kami|kita))[\s!.?]*$/iu;
const BUZZ = /\b(?:synerg(?:y|ies)|best[- ]in[- ]class|game[- ]chang(?:ing|er)|leveraging|cutting[- ]edge|world[- ]class|seamless(?:ly)?|revolutionary|sinergi|terbaik di kelasnya|mengubah permainan)\b/iu;
const PLACEHOLDER = /\b(?:John|Jane) Doe\b|\bLorem ipsum\b|\$\s*[Xx]\b|\bX{2,}%/iu;
const UNSOURCED = /\b(?:studies|research|experts)\s+(?:show|shows|say|says)\b|\bpenelitian (?:menunjukkan|membuktikan)\b|\bpara ahli (?:mengatakan|menyebut)\b/iu;
const EMOJI_START = /^\p{Extended_Pictographic}/u;
const NOTES_START = /^(?:notes?|catatan(?:\s+pembicara)?)\s*:/iu;
const BULLET = /^(?:[-*+]|\d+[.)])\s+(.*)$/;
const PLACEHOLDER_SLOT = /^\[[^\[\]]+\]$/;
const RULES = {
  "slides-empty": { why: "The deck has no slide text or title to check.", fix: "Add slides separated by --- lines, with a Markdown heading for each slide title." },
  "slides-missing-title": { why: "A slide with several lines has no heading, so the eye lands on detail before the point.", fix: "Add one short heading that states the point, or cut the slide to a single line." },
  "slides-title-long": { why: `The slide title is longer than about ${TITLE_MAX} characters and is slow to read from across a room.`, fix: "Put the point in one short sentence and move the detail into speaker notes." },
  "slides-too-many-lines": { why: `A slide has more than ${LINES_MAX} content lines, so the audience reads instead of listening.`, fix: "Keep three to five lines, one phrase each, and move explanation into speaker notes." },
  "slides-long-line": { why: `A line has more than about ${WORDS_MAX} words, so it is a paragraph rather than a slide line.`, fix: "Cut it to a short phrase and move the full sentence into speaker notes." },
  "slides-buzzword": { why: "Stacked buzzwords label the slide without saying what happened or what to decide.", fix: "Replace the buzzword with the number, action or concrete claim from the notes." },
  "slides-all-caps": { why: "An all-caps line reads as shouting and is slower to scan than sentence case.", fix: "Use sentence case and let the words carry the emphasis." },
  "slides-emoji-bullets": { why: "An emoji on every bullet is decoration, not a visual cue.", fix: "Remove the emoji or keep one icon only where it marks a real category." },
  "slides-generic-closer": { why: "A stock closer such as Thank you! or Questions? spends the last slide on nothing the room can act on.", fix: "End on the decision, next step or a real contact with a name and date." },
  "slides-placeholder": { why: "A placeholder person, amount or filler line is presented as if it were real content.", fix: "Replace it with a real name or figure from the notes, use [fill in: ...] as a visible gap, or cut it." },
  "slides-unsourced-claim": { why: "An appeal to unnamed studies, research or experts is an unsupported claim.", fix: "Name the source and date from the notes, mark [fill in: source], or cut the claim." },
};

function blank(match) { return match.replace(/[^\n]/g, " "); }
const plain = (text) => text.replace(/!\[[^\]]*\]\([^)]*\)/g, " ").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/[*_`~]/g, " ").replace(/\s+/g, " ").trim();
const wordCount = (text) => plain(text).split(/\s+/).filter(Boolean).length;

function stripFrontmatter(lines) {
  if ((lines[0] ?? "").trim() !== "---") return lines;
  let end = -1;
  for (let i = 1; i < lines.length; i++) if (lines[i].trim() === "---") { end = i; break; }
  if (end < 2) return lines;
  const body = lines.slice(1, end);
  const looksLikeYaml = body.some((line) => /^[A-Za-z0-9_-]+:\s*\S/.test(line.trim())) &&
    body.every((line) => !line.trim() || /^[A-Za-z0-9_-]+:/.test(line.trim()) || /^\s+/.test(line) || /^#/.test(line.trim()));
  return looksLikeYaml ? [...Array(end + 1).fill(""), ...lines.slice(end + 1)] : lines;
}

function splitSlides(source) {
  const lines = stripFrontmatter(source.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n").split("\n"));
  const marked = [];
  let fence = "";
  for (let i = 0; i < lines.length; i++) {
    const text = lines[i], trimmed = text.trim(), match = trimmed.match(/^(```+|~~~+)/);
    let inFence = Boolean(fence);
    if (match) {
      if (!fence) { fence = match[1][0]; inFence = true; }
      else if (match[1][0] === fence) { inFence = true; fence = ""; }
    }
    marked.push({ text, line: i + 1, inFence });
  }
  const slides = [];
  let current = { startLine: 1, lines: [] };
  for (const entry of marked) {
    if (!entry.inFence && /^---\s*$/.test(entry.text)) {
      slides.push(current);
      current = { startLine: entry.line + 1, lines: [] };
    } else {
      current.lines.push(entry);
    }
  }
  slides.push(current);
  return slides;
}

/**
 * Inspect one Markdown slide deck for slide copy problems.
 * @param {string} source
 * @param {{ file?: string }} [options]
 * @returns {{ file: string, findings: Array<{ rule: string, line: number, quote: string, why: string, fix: string }> }}
 */
export function inspectSlides(source, { file = "" } = {}) {
  const cleaned = source.replace(/<!--[\s\S]*?-->/g, blank);
  const slides = splitSlides(cleaned), findings = [];
  const add = (rule, line, quote, extra = "") => findings.push({ rule, line, quote: quote.replace(/\s+/g, " ").slice(0, 140), why: RULES[rule].why + extra, fix: RULES[rule].fix });

  const parsed = [];
  for (const slide of slides) {
    const titleParts = { text: "", line: 0 };
    const content = [];
    let inCode = false, notesMode = false;
    for (const { text, line } of slide.lines) {
      const trimmed = text.trim();
      if (/^(```+|~~~+)/.test(trimmed)) {
        if (!inCode) content.push({ text: trimmed, line, code: true, bullet: false, placeholder: false, heading: false });
        inCode = !inCode;
        continue;
      }
      if (inCode) continue;
      if (notesMode) { if (!trimmed) notesMode = false; continue; }
      if (NOTES_START.test(trimmed)) { notesMode = true; continue; }
      if (!trimmed) continue;
      const heading = trimmed.match(/^#{1,6}\s+(.*)$/);
      if (heading) {
        const value = heading[1].trim();
        if (!titleParts.text) { titleParts.text = value; titleParts.line = line; }
        else content.push({ text: value, line, bullet: false, placeholder: PLACEHOLDER_SLOT.test(value), heading: true, code: false });
        continue;
      }
      const bullet = trimmed.match(BULLET);
      const value = bullet ? bullet[1].trim() : trimmed;
      content.push({ text: value, line, bullet: Boolean(bullet), placeholder: PLACEHOLDER_SLOT.test(value), heading: false, code: false });
    }
    if (titleParts.text || content.length) parsed.push({ slide, title: titleParts, content });
  }

  if (!parsed.length) {
    add("slides-empty", 1, "no slide content");
    return { file, findings };
  }

  parsed.forEach(({ title, content }, index) => {
    const isLast = index === parsed.length - 1;
    const textItems = [];
    if (title.text) textItems.push({ text: title.text, line: title.line, kind: "title", placeholder: false, heading: true, bullet: false });
    else if (content.length && (content.length > 1 || wordCount(content.map((c) => c.text).join(" ")) > 12)) add("slides-missing-title", content[0].line, content[0].text);
    if (content.length > LINES_MAX) add("slides-too-many-lines", content[LINES_MAX].line, `${content.length} lines: ${content.map((c) => c.text).join(" / ")}`);
    for (const item of content) textItems.push({ text: item.text, line: item.line, kind: "line", placeholder: item.placeholder, heading: item.heading, bullet: item.bullet, code: item.code });

    for (const item of textItems) {
      if (item.placeholder || item.code) continue;
      if (item.kind === "title" && [...item.text].length > TITLE_MAX) add("slides-title-long", item.line, item.text);
      if (item.heading && (CLOSER.test(item.text) || GENERIC_HEADING.test(item.text))) add("slides-generic-closer", item.line, item.text);
      if (item.kind === "line" && wordCount(item.text) > WORDS_MAX) add("slides-long-line", item.line, item.text);
      const buzz = item.text.match(BUZZ);
      if (buzz) add("slides-buzzword", item.line, item.text, ` ("${buzz[0]}")`);
      if (isAllCaps(item.text)) add("slides-all-caps", item.line, item.text);
      if (PLACEHOLDER.test(item.text)) add("slides-placeholder", item.line, item.text);
      if (UNSOURCED.test(item.text)) add("slides-unsourced-claim", item.line, item.text);
    }

    const bullets = content.filter((item) => item.bullet && !item.placeholder && !item.code);
    if (bullets.length >= 2 && bullets.every((item) => EMOJI_START.test(item.text))) add("slides-emoji-bullets", bullets[0].line, `${bullets.length} bullets start with emoji: ${bullets.map((b) => b.text).join(" / ")}`);

    if (isLast) {
      const visible = content.filter((item) => !item.placeholder && !item.code);
      if (!title.text && visible.length && visible.every((item) => CLOSER.test(item.text) || GENERIC_HEADING.test(item.text))) add("slides-generic-closer", visible[0].line, visible.map((item) => item.text).join(" "));
      else if (visible.length === 1 && CLOSER.test(visible[0].text)) add("slides-generic-closer", visible[0].line, visible[0].text);
    }
  });

  return { file, findings: findings.sort((a, b) => a.line - b.line || a.rule.localeCompare(b.rule)) };
}

function isAllCaps(text) {
  const value = plain(text);
  const words = value.split(/\s+/).filter((word) => /\p{L}/u.test(word));
  if (words.length < 2) return false;
  const letters = value.replace(/[^\p{L}]/gu, "");
  return letters.length >= 6 && !/\p{Ll}/u.test(letters);
}

function report(result, redactOn) {
  const view = (s) => (redactOn ? redactText(s) : s);
  if (!result.findings.length) return view(`${result.file}: no slide findings.`);
  const lines = [view(`${result.file}: ${result.findings.length} slide finding${result.findings.length === 1 ? "" : "s"}`)];
  for (const f of result.findings) lines.push(view(`  line ${f.line} [${f.rule}] ${f.quote}\n    ${f.why} Fix: ${f.fix}`));
  return lines.join("\n");
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), json = args.includes("--json"), redactOn = args.includes("--redact"), fail = args.includes("--fail");
  try { assertFlags(args, { flags: ["--json", "--redact", "--fail"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); process.exit(1); }
  const files = args.filter((x) => !x.startsWith("--"));
  if (!files.length) {
    console.error("Usage: node slides.mjs <deck.md> [more.md] [--json] [--redact] [--fail]");
    console.error("The slide-deck guidance is in references/mediums/formal/slides.md.");
    process.exit(1);
  }
  const results = [];
  for (const file of files) {
    if (!existsSync(file)) { console.error(`not-just-x: file not found: ${file}`); process.exit(1); }
    if (!SUPPORTED.has(extname(file).toLowerCase())) { console.error(`not-just-x: slides.mjs reads .md and .markdown; use references/mediums/formal/slides.md for ${file}`); process.exit(1); }
    results.push(inspectSlides(readFileSync(file, "utf8"), { file }));
  }
  if (json) console.log(JSON.stringify(redactOn ? redactValue(results) : results.length === 1 ? results[0] : results, null, 2));
  else for (const r of results) console.log(report(r, redactOn));
  if (fail && results.some((r) => r.findings.length)) process.exitCode = 2;
}
