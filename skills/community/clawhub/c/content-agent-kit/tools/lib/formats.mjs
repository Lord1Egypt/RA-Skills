// Format contracts and deterministic lint checks. No dependencies.
import { readFileSync } from "node:fs";
import { join } from "node:path";

const ROOT = join(import.meta.dirname, "..", "..");
const SKILL_DIR = join(ROOT, "skills", "content-agent-kit");
const FORMAT_DATA = JSON.parse(readFileSync(join(SKILL_DIR, "config", "formats.json"), "utf8"));
const CHANNEL_DATA = JSON.parse(readFileSync(join(SKILL_DIR, "config", "channels.json"), "utf8"));

export const FORMATS = FORMAT_DATA.formats;
export const CHANNELS = CHANNEL_DATA.channels;
export const FORMAT_KEYS = Object.keys(FORMATS);
export const CHANNEL_KEYS = Object.keys(CHANNELS);

export function getFormat(format) {
  const entry = FORMATS[format];
  if (!entry) throw new Error(`Unknown format "${format}". Choose one of: ${FORMAT_KEYS.join(", ")}`);
  return entry;
}

export function getChannel(channel) {
  const entry = CHANNELS[channel];
  if (!entry) throw new Error(`Unknown channel "${channel}". Choose one of: ${CHANNEL_KEYS.join(", ")}`);
  return entry;
}

export function countWords(text) {
  const cleaned = String(text).replace(/```[\s\S]*?```/g, " ").replace(/`[^`\n]*`/g, " ");
  const han = cleaned.match(/\p{Script=Han}/gu)?.length ?? 0;
  const rest = cleaned.replace(/\p{Script=Han}/gu, " ");
  return han + (rest.match(/[\p{L}\p{N}][\p{L}\p{N}'’]*/gu) ?? []).length;
}

export const countChars = (text) => [...String(text).trim()].length;
export const stripComments = (text) => String(text).replace(/<!--[\s\S]*?-->/g, "");
export const collapse = (text) => stripComments(text).replace(/\s+/g, " ").trim();
export const countHashtags = (text) => (String(text).match(/(?:^|\s)#[\p{L}\d_]+/gu) ?? []).length;
export const stripStageDirections = (text) => stripComments(text).replace(/\[[^\]\n]*\]/g, " ");

export function normalizeHeading(value) {
  return String(value)
    .replace(/[*_`]/g, "")
    .replace(/[:：]\s*$/, "")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}

function cleanInput(text) {
  return String(text ?? "").replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
}

export function parseSections(text) {
  const clean = cleanInput(text);
  const lines = clean.split("\n");
  const sections = [];
  let current = null;
  let offset = 0;
  for (const line of lines) {
    const match = line.match(/^#{1,2}[ \t]+(.+?)[ \t]*#*[ \t]*$/);
    if (match) {
      if (current) sections.push(current);
      current = { heading: match[1].trim(), level: line.startsWith("##") ? 2 : 1, normalized: normalizeHeading(match[1]), lines: [], index: offset };
    } else if (current) {
      current.lines.push(line);
    }
    offset += line.length + 1;
  }
  if (current) sections.push(current);
  return sections.map(({ lines: body, ...rest }) => ({ ...rest, content: body.join("\n").trim() }));
}

export function splitParts(text, delimiter = "---") {
  const lines = cleanInput(text).split("\n");
  const parts = [];
  let current = [];
  for (const line of lines) {
    if (line.trim() === delimiter) {
      parts.push(current.join("\n").trim());
      current = [];
    } else {
      current.push(line);
    }
  }
  parts.push(current.join("\n").trim());
  return parts.map((part) => stripComments(part).trim()).filter((part, index, all) => part.length > 0 || (index > 0 && index < all.length - 1));
}

function issue(code, message) {
  return { code, message };
}

function checkNumber(errors, code, label, value, min, max) {
  if (value < min) errors.push(issue(code, `${label} is ${value}; minimum is ${min}.`));
  if (value > max) errors.push(issue(code, `${label} is ${value}; maximum is ${max}.`));
}

function lintCaption(text, config, errors, warnings, stats) {
  const body = stripComments(cleanInput(text)).trim();
  const chars = countChars(body);
  const hashtags = countHashtags(body);
  stats.chars = chars;
  stats.hashtags = hashtags;
  stats.words = countWords(body);
  stats.headings = (body.match(/^#{1,6}[ \t]+\S/gm) ?? []).length;
  checkNumber(errors, "caption_too_short", "Caption length", chars, config.limits.min_chars, config.limits.max_chars);
  if (stats.headings > config.limits.max_headings) errors.push(issue("caption_has_markdown_heading", "Caption is plain text; remove Markdown headings."));
  if (hashtags > config.limits.max_hashtags) errors.push(issue("caption_hashtags", `Caption has ${hashtags} hashtags; maximum is ${config.limits.max_hashtags}.`));
  if (/\*\*[^*\n]+\*\*/.test(body)) warnings.push(issue("caption_markdown_bold", "Bold markers can show as literal asterisks on social platforms."));
}

function lintSections(text, config, errors, warnings, stats, { stripBrackets = false } = {}) {
  const body = cleanInput(text);
  const sections = parseSections(body).filter((section) => section.level === 2);
  const used = [];
  const sectionStats = {};
  let contentForWords = [];
  for (const spec of config.sections) {
    const matches = sections.filter((section) => spec.aliases.map(normalizeHeading).includes(section.normalized));
    if (!matches.length) {
      errors.push(issue(`missing_${spec.key}`, `Missing section "## ${spec.aliases[0]}".`));
      continue;
    }
    if (matches.length > 1) warnings.push(issue(`duplicate_${spec.key}`, `Section "${spec.aliases[0]}" appears ${matches.length} times; the first one is checked.`));
    const section = matches[0];
    used.push(section);
    const prepared = stripBrackets ? stripStageDirections(section.content) : stripComments(section.content);
    const words = countWords(prepared);
    const chars = countChars(collapse(section.content));
    const value = spec.unit === "chars" ? chars : words;
    sectionStats[spec.key] = spec.unit === "chars" ? chars : words;
    if (!value) errors.push(issue(`empty_${spec.key}`, `Section "## ${section.heading}" is empty.`));
    else if (value < spec.min) errors.push(issue(`${spec.key}_too_short`, `Section "${spec.heading}" has ${value} ${spec.unit}; minimum is ${spec.min}.`));
    else if (value > spec.max) errors.push(issue(`${spec.key}_too_long`, `Section "${section.heading}" has ${value} ${spec.unit}; maximum is ${spec.max}.`));
    if (spec.unit === "words" || stripBrackets) contentForWords.push(prepared);
  }
  if (stripBrackets) {
    const spoken = sections.filter((section) => used.includes(section)).map((section) => stripStageDirections(section.content)).join("\n\n");
    const words = countWords(spoken || contentForWords.join("\n\n"));
    stats.words = words;
    stats.spoken_words = words;
    stats.estimated_seconds = Math.round((words / 150) * 60);
    checkNumber(errors, "script_words", "Spoken word count", words, config.limits.min_words, config.limits.max_words);
  } else {
    stats.words = countWords(used.map((section) => section.content).join("\n\n"));
  }
  stats.sections = sectionStats;
}

function lintEmail(text, config, errors, warnings, stats) {
  const body = cleanInput(text).replace(/^\s+/, "");
  const lines = body.split("\n");
  const firstIndex = lines.findIndex((line) => line.trim());
  stats.subject = "";
  if (firstIndex < 0) {
    errors.push(issue("email_empty", "Email is empty."));
    return;
  }
  const prefixPattern = config.limits.subject_prefixes.map((word) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
  const match = lines[firstIndex].trim().match(new RegExp(`^(?:${prefixPattern})\\s*:\\s*(.*)$`, "i"));
  if (!match) {
    errors.push(issue("email_subject_missing", `First line must start with ${config.limits.subject_prefixes.map((word) => `${word}:`).join(" or ")}.`));
  } else {
    const subject = match[1].trim();
    stats.subject = subject;
    const subjectChars = countChars(subject);
    stats.subject_chars = subjectChars;
    if (!subjectChars) errors.push(issue("email_subject_empty", "Subject line is empty."));
    else checkNumber(errors, "email_subject_length", "Subject length", subjectChars, config.limits.min_chars, config.limits.max_chars);
  }
  const rest = lines.slice(firstIndex + 1).join("\n");
  if (/^#{1,6}[ \t]+\S/m.test(rest)) errors.push(issue("email_markdown_heading", "Email body must not contain Markdown headings."));
  const words = countWords(rest);
  stats.words = words;
  checkNumber(errors, "email_body_words", "Email body word count", words, config.limits.min_words, config.limits.max_words);
  if (/^\s*(?:subject|subjek)\s*:/im.test(rest)) warnings.push(issue("email_multiple_subjects", "More than one subject line found."));
}

function lintDocument(text, config, errors, warnings, stats) {
  const body = cleanInput(text);
  const firstLine = body.split("\n").find((line) => line.trim());
  const h1s = [...body.matchAll(/^#[ \t]+(.+?)[ \t]*#*[ \t]*$/gm)].map((match) => match[1].trim());
  const h2s = [...body.matchAll(/^##[ \t]+(.+?)[ \t]*#*[ \t]*$/gm)].map((match) => match[1].trim());
  stats.h1 = h1s.length;
  stats.h2 = h2s.length;
  stats.title = "";
  if (config.limits.require_h1) {
    if (!firstLine || !/^#[ \t]+\S/.test(firstLine)) errors.push(issue("document_h1_missing", "Document must start with one H1 title: # Title."));
    if (h1s.length !== 1) errors.push(issue("document_h1_count", `Document has ${h1s.length} H1 headings; exactly one is required.`));
    if (h1s[0]) {
      stats.title = h1s[0];
      stats.title_chars = countChars(h1s[0]);
      if (stats.title_chars > config.limits.max_title_chars) errors.push(issue("document_title_length", `Title has ${stats.title_chars} characters; maximum is ${config.limits.max_title_chars}.`));
    }
  }
  const bodyWithoutHeadings = stripComments(body).replace(/^#{1,6}[ \t]+.*$/gm, " ");
  const words = countWords(bodyWithoutHeadings);
  stats.words = words;
  checkNumber(errors, "document_words", "Body word count", words, config.limits.min_words, config.limits.max_words);
  if (h2s.length < config.limits.min_h2) errors.push(issue("document_h2_count", `Document has ${h2s.length} H2 sections; minimum is ${config.limits.min_h2}.`));
  const sections = parseSections(body).filter((section) => section.level === 2);
  const sectionStats = {};
  for (const spec of config.sections ?? []) {
    const matches = sections.filter((section) => spec.aliases.map(normalizeHeading).includes(section.normalized));
    if (!matches.length) {
      errors.push(issue(`missing_${spec.key}`, `Missing required section "## ${spec.aliases[0]}".`));
      continue;
    }
    if (matches.length > 1) warnings.push(issue(`duplicate_${spec.key}`, `Section "${spec.aliases[0]}" appears ${matches.length} times; the first one is checked.`));
    const content = stripComments(matches[0].content);
    const value = spec.unit === "chars" ? countChars(collapse(content)) : countWords(content);
    sectionStats[spec.key] = value;
    if (!value) errors.push(issue(`empty_${spec.key}`, `Section "## ${matches[0].heading}" is empty.`));
    else if (value < spec.min) errors.push(issue(`${spec.key}_too_short`, `Section "${matches[0].heading}" has ${value} ${spec.unit}; minimum is ${spec.min}.`));
    else if (value > spec.max) errors.push(issue(`${spec.key}_too_long`, `Section "${matches[0].heading}" has ${value} ${spec.unit}; maximum is ${spec.max}.`));
  }
  stats.sections = sectionStats;
}

function lintParts(text, config, errors, warnings, stats) {
  const parts = splitParts(text, config.limits.delimiter ?? "---");
  // Keep intentional empty parts visible as errors.
  const rawParts = [];
  let current = [];
  for (const line of cleanInput(text).split("\n")) {
    if (line.trim() === (config.limits.delimiter ?? "---")) { rawParts.push(stripComments(current.join("\n")).trim()); current = []; }
    else current.push(line);
  }
  rawParts.push(stripComments(current.join("\n")).trim());
  stats.parts = rawParts.filter(Boolean).length;
  checkNumber(errors, "parts_count", "Part count", stats.parts, config.limits.min_parts, config.limits.max_parts);
  if (parts.length !== rawParts.length) errors.push(issue("parts_empty", "One or more parts are empty."));
  rawParts.forEach((part, index) => {
    const label = `Part ${index + 1}`;
    if (!part) { errors.push(issue("part_empty", `${label} is empty.`)); return; }
    const chars = countChars(part);
    if (chars > config.limits.max_chars_per_part) errors.push(issue("part_too_long", `${label} has ${chars} characters; maximum is ${config.limits.max_chars_per_part}.`));
    if (index === 0 && config.limits.first_part_max_chars && chars > config.limits.first_part_max_chars) errors.push(issue("first_part_too_long", `${label} has ${chars} characters; maximum is ${config.limits.first_part_max_chars}.`));
    if (config.limits.require_heading) {
      const first = part.split("\n").find((line) => line.trim()) ?? "";
      if (!/^#{1,3}[ \t]+\S/.test(first)) errors.push(issue("part_heading_missing", `${label} must start with a Markdown heading such as "## Slide ${index + 1}: Claim".`));
      const bodyWords = countWords(part.replace(/^#{1,6}[ \t]+.*$/gm, " "));
      if (bodyWords < 3) errors.push(issue("part_body_missing", `${label} needs body text under its heading.`));
      if (config.limits.max_words_per_part && bodyWords > config.limits.max_words_per_part) errors.push(issue("part_too_wordy", `${label} has ${bodyWords} words; maximum is ${config.limits.max_words_per_part}.`));
    }
  });
  if (stats.parts) stats.chars = countChars(rawParts.join("\n\n"));
}

export function lintFormat(format, text, { channel } = {}) {
  const config = getFormat(format);
  if (channel) getChannel(channel); // validate the channel name when supplied
  const errors = [];
  const warnings = [];
  const stats = {};
  const clean = cleanInput(text);
  if (!clean.trim()) {
    errors.push(issue("empty", "File is empty."));
    return { format, group: config.group, ok: false, errors, warnings, stats };
  }
  if (config.linter === "caption") lintCaption(clean, config, errors, warnings, stats);
  else if (config.linter === "sections") lintSections(clean, config, errors, warnings, stats, { stripBrackets: format === "script" });
  else if (config.linter === "email") lintEmail(clean, config, errors, warnings, stats);
  else if (config.linter === "document") lintDocument(clean, config, errors, warnings, stats);
  else if (config.linter === "parts") lintParts(clean, config, errors, warnings, stats);
  else errors.push(issue("unknown_linter", `No linter is implemented for "${config.linter}".`));
  return { format, group: config.group, ok: errors.length === 0, errors, warnings, stats };
}

export function formatGuide(format) {
  return getFormat(format);
}

export function channelGuide(channel) {
  return getChannel(channel);
}
