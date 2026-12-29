// Workspace contract, source ledger validation, and combined checks.
// Anti-slop and fact guarding are imported from the vendored not-just-x scripts, never reimplemented.
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { basename, join, resolve } from "node:path";
import { CHANNELS, CHANNEL_KEYS, FORMATS, FORMAT_KEYS, getChannel, getFormat, lintFormat, normalizeHeading, parseSections, countWords, stripComments } from "./formats.mjs";
import { checkSpelling } from "../spelling.mjs";
import { inspect } from "../../skills/not-just-x/scripts/slop.mjs";
import { compare, extract } from "../../skills/not-just-x/scripts/facts.mjs";

export const ROOT = join(import.meta.dirname, "..", "..");
export const LANGUAGES = ["en", "id", "zh"];
export const REGISTERS = ["formal", "neutral", "relaxed", "casual"];
export const DEFAULT_TARGETS = ["caption", "thread", "newsletter", "email", "script", "carousel"];
export const BLOCKER_RULE = /leftover|chat-wrapper/;
export const GAP_PATTERN = /\[(?:fill in|isi|待补)[:：][^\]\n]+\]/gi;

const BRIEF_SECTIONS = [
  ["objective", ["objective", "goal", "tujuan", "目标"]],
  ["audience", ["audience", "audiens", "受众"]],
  ["format", ["format and channel", "format & channel", "format dan kanal", "格式与渠道"]],
  ["language", ["language and register", "bahasa dan register", "语言与语域"]],
  ["message", ["core message", "gagasan utama", "核心信息"]],
  ["evidence", ["evidence and sources", "bukti dan sumber", "证据与来源"]],
  ["cta", ["call to action", "ajakan", "行动号召"]],
  ["constraints", ["constraints", "batasan", "限制条件"]],
  ["success", ["success signal", "ukuran keberhasilan", "成功指标"]],
];

export function defaultChannelForFormat(format) {
  getFormat(format);
  const match = Object.entries(CHANNELS).find(([, channel]) => channel.default_format === format);
  return match ? match[0] : "documents";
}

export function readContentConfig(dir) {
  const file = join(dir, "content.json");
  if (!existsSync(file)) throw new Error(`Missing content.json in ${dir}`);
  return JSON.parse(readFileSync(file, "utf8"));
}

export function validateContentConfig(config) {
  const errors = [];
  const warnings = [];
  if (!config || typeof config !== "object" || Array.isArray(config)) return { errors: ["content.json must be an object"], warnings };
  if (config.schema !== 1) errors.push("content.json schema must be 1");
  if (typeof config.title !== "string" || !config.title.trim()) errors.push("content.json title must be a non-empty string");
  if (!LANGUAGES.includes(config.language)) errors.push(`content.json language must be one of: ${LANGUAGES.join(", ")}`);
  if (!FORMAT_KEYS.includes(config.format)) errors.push(`content.json format must be one of: ${FORMAT_KEYS.join(", ")}`);
  if (!CHANNEL_KEYS.includes(config.channel)) errors.push(`content.json channel must be one of: ${CHANNEL_KEYS.join(", ")}`);
  if (!REGISTERS.includes(config.register)) errors.push(`content.json register must be one of: ${REGISTERS.join(", ")}`);
  if (config.format && config.channel && FORMAT_KEYS.includes(config.format) && CHANNEL_KEYS.includes(config.channel)) {
    if (!CHANNELS[config.channel].supports.includes(config.format)) warnings.push(`Channel "${config.channel}" usually does not use format "${config.format}"; supported: ${CHANNELS[config.channel].supports.join(", ")}`);
  }
  if (!Array.isArray(config.targets) || config.targets.length === 0) errors.push("content.json targets must be a non-empty array of formats");
  else {
    if (new Set(config.targets).size !== config.targets.length) errors.push("content.json targets contains duplicates");
    for (const target of config.targets) if (!FORMAT_KEYS.includes(target)) errors.push(`content.json target is not a known format: ${target}`);
  }
  return { errors, warnings };
}

export function validateBrief(text) {
  const errors = [];
  const warnings = [];
  const body = String(text ?? "").replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
  const sections = parseSections(body).filter((section) => section.level === 2);
  const found = [];
  for (const [key, aliases] of BRIEF_SECTIONS) {
    const matches = sections.filter((section) => aliases.map(normalizeHeading).includes(section.normalized));
    if (!matches.length) {
      errors.push(`brief.md: missing required section "## ${aliases[0]}" (or its Indonesian or Chinese equivalent)`);
      continue;
    }
    if (matches.length > 1) warnings.push(`brief.md: section "${aliases[0]}" appears ${matches.length} times; the first is checked`);
    const content = stripComments(matches[0].content).trim();
    const withoutGaps = content.replace(GAP_PATTERN, "").replace(/[\s.,;:()\[\]]+/g, "");
    if (!withoutGaps) errors.push(`brief.md: section "## ${matches[0].heading}" is empty or still only a placeholder`);
    const gaps = content.match(GAP_PATTERN) ?? [];
    if (gaps.length) errors.push(`brief.md: unresolved placeholder in "## ${matches[0].heading}": ${gaps[0]}`);
    found.push(key);
  }
  return { errors, warnings, found };
}

const SOURCE_KINDS = ["primary", "interview", "report", "article", "dataset", "book", "paper", "official", "other"];
const SOURCE_STATUS = ["provided", "opened", "abstract-only", "not-opened"];
const SOURCE_PRIVACY = ["public", "private", "restricted"];
const CLAIM_TYPES = ["fact", "number", "quote", "opinion"];
const CLAIM_STATUS = ["verified", "user-provided", "unverified"];
const BAD_LICENSE = /^(?:unknown|unclear|tbd|todo|none|n\/a|-)$/i;
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

export function validateSourcesLedger(data) {
  const errors = [];
  const warnings = [];
  if (!data || typeof data !== "object" || Array.isArray(data)) return { errors: ["sources.json must be an object"], warnings, sources: [], claims: [] };
  if (data.schema !== 1) errors.push("sources.json schema must be 1");
  if (!Array.isArray(data.sources)) errors.push("sources.json sources must be an array");
  if (!Array.isArray(data.claims)) errors.push("sources.json claims must be an array");
  const sources = Array.isArray(data.sources) ? data.sources : [];
  const claims = Array.isArray(data.claims) ? data.claims : [];
  const sourceMap = new Map();
  for (const [index, source] of sources.entries()) {
    const label = `sources[${index}]`;
    if (!source || typeof source !== "object") { errors.push(`${label} must be an object`); continue; }
    const id = typeof source.id === "string" ? source.id.trim() : "";
    if (!id) errors.push(`${label}.id is required`);
    else if (sourceMap.has(id)) errors.push(`duplicate source id: ${id}`);
    else sourceMap.set(id, source);
    if (typeof source.title !== "string" || !source.title.trim()) errors.push(`${label}.title is required`);
    if (!SOURCE_KINDS.includes(source.kind)) errors.push(`${label}.kind must be one of: ${SOURCE_KINDS.join(", ")}`);
    if (typeof source.license !== "string" || !source.license.trim() || BAD_LICENSE.test(source.license.trim())) errors.push(`${label}.license must name a clear license or "User-provided"`);
    if (!SOURCE_STATUS.includes(source.status)) errors.push(`${label}.status must be one of: ${SOURCE_STATUS.join(", ")}`);
    if (!SOURCE_PRIVACY.includes(source.privacy)) errors.push(`${label}.privacy must be one of: ${SOURCE_PRIVACY.join(", ")}`);
    if (source.accessed && !DATE_PATTERN.test(source.accessed)) errors.push(`${label}.accessed must be YYYY-MM-DD`);
    if (source.published && !DATE_PATTERN.test(source.published)) errors.push(`${label}.published must be YYYY-MM-DD`);
    if (["opened", "abstract-only"].includes(source.status) && !source.accessed) errors.push(`${label}.accessed is required when status is ${source.status}`);
    if (source.url && !/^https?:\/\//i.test(source.url)) errors.push(`${label}.url must start with http:// or https:// when provided`);
    if (source.privacy !== "public" && source.status === "opened") warnings.push(`${label} is private or restricted; do not publish its raw text or identifying details`);
  }
  const claimIds = new Set();
  for (const [index, claim] of claims.entries()) {
    const label = `claims[${index}]`;
    if (!claim || typeof claim !== "object") { errors.push(`${label} must be an object`); continue; }
    const id = typeof claim.id === "string" ? claim.id.trim() : "";
    if (!id) errors.push(`${label}.id is required`);
    else if (claimIds.has(id)) errors.push(`duplicate claim id: ${id}`);
    else claimIds.add(id);
    if (typeof claim.text !== "string" || !claim.text.trim()) errors.push(`${label}.text is required`);
    if (!CLAIM_TYPES.includes(claim.type)) errors.push(`${label}.type must be one of: ${CLAIM_TYPES.join(", ")}`);
    if (!CLAIM_STATUS.includes(claim.status)) errors.push(`${label}.status must be one of: ${CLAIM_STATUS.join(", ")}`);
    if (claim.status === "unverified") errors.push(`${label} (${id || "no id"}) is still unverified; resolve it or remove the claim before final QA`);
    if (!Array.isArray(claim.source_ids) || claim.source_ids.length === 0) errors.push(`${label}.source_ids must list at least one source`);
    else {
      for (const sourceId of claim.source_ids) {
        const source = sourceMap.get(sourceId);
        if (!source) errors.push(`${label}.source_ids references unknown source: ${sourceId}`);
        else if (source.status === "not-opened") errors.push(`${label} relies on source ${sourceId}, which is marked not-opened`);
      }
    }
    if (claim.status === "verified" && Array.isArray(claim.source_ids) && claim.source_ids.some((sourceId) => sourceMap.get(sourceId)?.status === "abstract-only")) warnings.push(`${label} (${id || "no id"}) is verified from an abstract only; do not claim details beyond the abstract`);
  }
  return { errors, warnings, sources, claims };
}

export function gapsIn(text) {
  return [...String(text ?? "").matchAll(GAP_PATTERN)].map((match) => match[0]);
}

// Stage directions in square brackets are not prose. For scripts, run style inspection on the spoken text only.
export function styleInput(text, format) {
  return format === "script" ? String(text).replace(/\[[^\]\n]*\]/g, (match) => " ".repeat(match.length)) : text;
}

export function checkText({ text, file = "", format, mode = "content", channel }) {
  const lint = lintFormat(format, text, { channel });
  const slop = inspect(styleInput(text, format), { file, mode });
  const spelling = checkSpelling(text);
  const gaps = gapsIn(text);
  const blockers = slop.findings.filter((finding) => BLOCKER_RULE.test(finding.rule));
  return {
    format,
    mode,
    file,
    ok: lint.ok && blockers.length === 0 && spelling.findings.length === 0,
    lint,
    notJustX: { language: slop.language, words: slop.words, score: slop.score, findings: slop.findings },
    blockers,
    gaps,
    spelling: spelling.findings,
  };
}

const NAME_CONNECTORS = new Set(["and", "dan", "of", "de", "bin", "van", "von"]);

function nameTokens(name) {
  return String(name).toLowerCase().replace(/[’']s\b/g, "").split(/[^\p{L}\p{N}]+/u).filter((token) => token && !NAME_CONNECTORS.has(token));
}

// The upstream facts guard treats a connector merge or split of the same names as a changed name.
// Example: "Oak Station to Riverside Clinic" becomes "Oak Station and Riverside Clinic".
// Ignore only boundary-only changes where every name token already existed and the flagged name spans at least two names.
// Any genuinely new or missing name token still counts as a changed fact.
export function compareFacts(before, after) {
  const raw = compare(before, after);
  const flagged = raw.items.filter((item) => item.level === "changed" && item.kind === "name");
  if (!flagged.length) return { ...raw, ignoredNameBoundaries: 0 };
  const beforeNames = extract(before).name.map(nameTokens).filter((tokens) => tokens.length);
  const afterNames = extract(after).name.map(nameTokens).filter((tokens) => tokens.length);
  const beforeUnion = new Set(beforeNames.flat());
  const afterUnion = new Set(afterNames.flat());
  const ignored = new Set();
  for (const item of flagged) {
    if (item.to !== undefined && item.from === undefined) {
      const tokens = nameTokens(item.to);
      const covered = beforeNames.filter((name) => name.every((token) => tokens.includes(token)));
      if (tokens.length && tokens.every((token) => beforeUnion.has(token)) && covered.length >= 2) ignored.add(item);
    } else if (item.from !== undefined && item.to === undefined) {
      const tokens = nameTokens(item.from);
      const covered = afterNames.filter((name) => name.every((token) => tokens.includes(token)));
      if (tokens.length && tokens.every((token) => afterUnion.has(token)) && covered.length >= 2) ignored.add(item);
    }
  }
  const items = raw.items.filter((item) => !ignored.has(item));
  return {
    changed: items.filter((item) => item.level === "changed").length,
    check: items.filter((item) => item.level === "check").length,
    items,
    ignoredNameBoundaries: ignored.size,
  };
}

export function editText({ before, after, file = "", format, mode = "content" }) {
  const afterCheck = checkText({ text: after, file, format, mode });
  const beforeInspect = inspect(styleInput(before, format), { file: "", mode });
  const facts = compareFacts(before, after);
  const afterRules = afterCheck.notJustX.findings.map((finding) => finding.rule);
  const beforeFeatures = inspect(styleInput(before, format), { file: "", mode }).features;
  const afterInspect = inspect(styleInput(after, format), { file, mode });
  const newPatterns = [...new Set(afterCheck.notJustX.findings.map((finding) => finding.rule))].filter((rule) => (afterInspect.features[rule] ?? 0) > (beforeFeatures[rule] ?? 0));
  return {
    format,
    mode,
    file,
    ok: afterCheck.ok && facts.changed === 0,
    before: { score: beforeInspect.score, words: beforeInspect.words, findings: beforeInspect.findings },
    after: afterCheck,
    facts,
    newPatterns,
    remainingRules: [...new Set(afterRules)],
  };
}

function readIfExists(path) {
  return existsSync(path) ? readFileSync(path, "utf8") : null;
}

export function validateWorkspace(inputDir) {
  const dir = resolve(inputDir);
  const errors = [];
  const warnings = [];
  const outputs = [];
  let config = null;
  let sourceSummary = null;
  const content = readIfExists(join(dir, "content.json"));
  if (content === null) errors.push("missing content.json");
  else {
    try { config = JSON.parse(content); } catch { errors.push("content.json is not valid JSON"); }
  }
  if (config) {
    const result = validateContentConfig(config);
    errors.push(...result.errors);
    warnings.push(...result.warnings);
  }
  const required = ["brief.md", "sources.json", "research.md", "outline.md", "draft.md", "final.md", "qa.md"];
  for (const file of required) if (!existsSync(join(dir, file))) errors.push(`missing required file: ${file}`);

  const brief = readIfExists(join(dir, "brief.md"));
  if (brief !== null) {
    const result = validateBrief(brief);
    errors.push(...result.errors);
    warnings.push(...result.warnings);
  }
  for (const [file, minimum] of [["research.md", 30], ["outline.md", 15]]) {
    const text = readIfExists(join(dir, file));
    if (text === null) continue;
    if (countWords(stripComments(text)) < minimum) errors.push(`${file} is too thin to be useful (${countWords(stripComments(text))} words; minimum ${minimum})`);
    if (gapsIn(text).length) warnings.push(`${file} still contains ${gapsIn(text).length} open gap placeholder(s)`);
  }
  const sourcesText = readIfExists(join(dir, "sources.json"));
  if (sourcesText !== null) {
    try {
      const data = JSON.parse(sourcesText);
      const result = validateSourcesLedger(data);
      errors.push(...result.errors.map((error) => `sources.json: ${error}`));
      warnings.push(...result.warnings.map((warning) => `sources.json: ${warning}`));
      sourceSummary = { sources: result.sources.length, claims: result.claims.length };
    } catch { errors.push("sources.json is not valid JSON"); }
  }
  const qa = readIfExists(join(dir, "qa.md"));
  if (qa !== null) {
    const decision = qa.match(/(?:^|\n)\s*(?:\*\*)?(?:Decision|Keputusan)(?:\*\*)?\s*:?\s*(?:\*\*)?\s*(PASS|LULUS|REVISE|REVISI|BLOCKED|DITAHAN)\b/i);
    const passed = decision && ["PASS", "LULUS"].includes(decision[1].toUpperCase());
    if (!decision) errors.push("qa.md: missing a machine-readable decision line: Decision: PASS");
    else if (!passed) errors.push(`qa.md: decision is ${decision[1].toUpperCase()}, not PASS`);
  }
  if (config && FORMAT_KEYS.includes(config.format)) {
    const primary = checkText({ text: readIfExists(join(dir, "final.md")) ?? "", file: join(dir, "final.md"), format: config.format, mode: "content" });
    outputs.push({ file: "final.md", primary: true, ...primary });
    if (existsSync(join(dir, "final.md"))) {
      for (const error of primary.lint.errors) errors.push(`final.md: ${error.message}`);
      for (const blocker of primary.blockers) errors.push(`final.md: blocker ${blocker.rule}: ${blocker.quote}`);
      for (const gap of primary.gaps) errors.push(`final.md: unresolved gap ${gap}`);
      for (const finding of primary.spelling) errors.push(`final.md: spelling (${finding.rule}) "${finding.found}" -> ${finding.suggestion}`);
      if (primary.notJustX.findings.length) warnings.push(`final.md: ${primary.notJustX.findings.length} not-just-x finding(s), score ${primary.notJustX.score}; review them`);
    }
  }
  const repurposeDir = join(dir, "repurpose");
  if (existsSync(repurposeDir) && statSync(repurposeDir).isDirectory()) {
    for (const name of readdirSync(repurposeDir).filter((entry) => entry.endsWith(".md")).sort()) {
      const format = basename(name, ".md");
      const file = join(repurposeDir, name);
      if (!FORMAT_KEYS.includes(format)) {
        errors.push(`repurpose/${name}: filename must be a known format key, got "${format}"`);
        continue;
      }
      const result = checkText({ text: readFileSync(file, "utf8"), file, format, mode: "content" });
      outputs.push({ file: `repurpose/${name}`, primary: false, ...result });
      for (const error of result.lint.errors) errors.push(`repurpose/${name}: ${error.message}`);
      for (const blocker of result.blockers) errors.push(`repurpose/${name}: blocker ${blocker.rule}: ${blocker.quote}`);
      for (const gap of result.gaps) errors.push(`repurpose/${name}: unresolved gap ${gap}`);
      for (const finding of result.spelling) errors.push(`repurpose/${name}: spelling (${finding.rule}) "${finding.found}" -> ${finding.suggestion}`);
      if (result.notJustX.findings.length) warnings.push(`repurpose/${name}: ${result.notJustX.findings.length} not-just-x finding(s), score ${result.notJustX.score}; review them`);
    }
  }
  if (config && Array.isArray(config.targets)) {
    for (const target of config.targets) {
      if (!existsSync(join(repurposeDir, `${target}.md`))) warnings.push(`repurpose/${target}.md is listed in content.json targets but not present yet`);
    }
  }
  return { ok: errors.length === 0, workspace: dir, config, errors, warnings, outputs, sources: sourceSummary };
}

export function scaffoldWorkspace({ dir: inputDir, lang = "en", format = "article", channel, title = "Untitled campaign", register = "neutral", targets = DEFAULT_TARGETS, force = false } = {}) {
  const dir = resolve(inputDir);
  if (!LANGUAGES.includes(lang)) throw new Error(`--lang must be one of: ${LANGUAGES.join(", ")}`);
  getFormat(format);
  const chosenChannel = channel ?? defaultChannelForFormat(format);
  getChannel(chosenChannel);
  if (!REGISTERS.includes(register)) throw new Error(`--register must be one of: ${REGISTERS.join(", ")}`);
  for (const target of targets) getFormat(target);
  if (existsSync(dir) && readdirSync(dir).length && !force) throw new Error(`Target directory is not empty: ${dir}. Pass --force to overwrite workspace templates.`);
  mkdirSync(join(dir, "repurpose"), { recursive: true });
  const templateDir = join(ROOT, "templates", lang);
  const copyTemplate = (from, to) => {
    const text = readFileSync(join(templateDir, from), "utf8").replace(/\[(?:title|judul|标题)\]/g, () => title);
    writeFileSync(join(dir, to), text);
  };
  copyTemplate("brief.md", "brief.md");
  copyTemplate("notes.md", "notes.md");
  copyTemplate("research.md", "research.md");
  copyTemplate("outline.md", "outline.md");
  copyTemplate("qa-report.md", "qa.md");
  const sourcesTemplate = readFileSync(join(ROOT, "templates", "sources.json"), "utf8");
  writeFileSync(join(dir, "sources.json"), sourcesTemplate);
  const config = { schema: 1, title, language: lang, format, channel: chosenChannel, register, targets };
  writeFileSync(join(dir, "content.json"), `${JSON.stringify(config, null, 2)}\n`);
  return { dir, config, files: ["content.json", "brief.md", "notes.md", "research.md", "outline.md", "qa.md", "sources.json"], repurposeDir: join(dir, "repurpose") };
}
