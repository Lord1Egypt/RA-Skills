#!/usr/bin/env node
// Zero-dependency CLI for content-agent-kit.
//   node tools/kit.mjs init <dir> [--lang en|id|zh] [--format article] [--channel blog] [--title "..."] [--register neutral]
//   node tools/kit.mjs validate <workspace> [--json]
//   node tools/kit.mjs lint <format> <file> [--channel <name>] [--json]
//   node tools/kit.mjs check <file> --format <format> [--mode content] [--json] [--strict]
//   node tools/kit.mjs edit <before> <after> --format <format> [--mode content] [--json] [--strict]
//   node tools/kit.mjs prompt <brief|research|outline|draft|edit|qa|repurpose> --workspace <dir> [--targets a,b] [--json]
//   node tools/kit.mjs formats [--json]
//   node tools/kit.mjs channels [name] [--json]
import { existsSync, readFileSync } from "node:fs";
import { join, resolve, sep } from "node:path";
import { pathToFileURL } from "node:url";
import { CHANNELS, CHANNEL_KEYS, FORMATS, FORMAT_KEYS, channelGuide, formatGuide, getChannel, getFormat, lintFormat } from "./lib/formats.mjs";
import { DEFAULT_TARGETS, LANGUAGES, REGISTERS, ROOT, checkText, editText, readContentConfig, scaffoldWorkspace, validateWorkspace } from "./lib/workspace.mjs";
import { updateKit } from "./lib/self-update.mjs";
import { report as reportSlop } from "../skills/not-just-x/scripts/slop.mjs";

const STAGE_FILES = {
  brief: "01-brief.md",
  research: "02-research.md",
  outline: "03-outline.md",
  draft: "04-draft.md",
  edit: "05-edit.md",
  qa: "06-qa.md",
  repurpose: "07-repurpose.md",
};
const BOOLEAN_FLAGS = new Set(["json", "strict", "force", "help", "list", "check", "quiet"]);
const VALUE_FLAGS = new Set(["lang", "format", "channel", "title", "register", "targets", "mode", "workspace", "input", "split", "case", "runs", "out", "from", "dest", "manifest", "install"]);

function parseArgs(argv) {
  const positional = [];
  const flags = {};
  for (let index = 0; index < argv.length; index++) {
    const arg = argv[index];
    if (!arg.startsWith("--")) { positional.push(arg); continue; }
    const name = arg.slice(2);
    if (BOOLEAN_FLAGS.has(name)) { flags[name] = true; continue; }
    if (!VALUE_FLAGS.has(name)) throw new Error(`Unknown option: --${name}`);
    const value = argv[index + 1];
    if (value === undefined || value.startsWith("--")) throw new Error(`Missing value for --${name}`);
    flags[name] = value;
    index++;
  }
  return { positional, flags };
}

function readFileOrThrow(file, label = "file") {
  if (!existsSync(file)) throw new Error(`${label} not found: ${file}`);
  return readFileSync(file, "utf8");
}

const list = (items) => items.join(", ");

function printLint(result) {
  if (result.ok) console.log(`format ${result.format}: ok`);
  else {
    console.log(`format ${result.format}: ${result.errors.length} error${result.errors.length === 1 ? "" : "s"}`);
    for (const error of result.errors) console.log(`  [${error.code}] ${error.message}`);
  }
  for (const warning of result.warnings) console.log(`  [warn ${warning.code}] ${warning.message}`);
  const entries = Object.entries(result.stats ?? {}).filter(([, value]) => typeof value === "number" || typeof value === "string");
  if (entries.length) console.log(`  stats: ${entries.map(([key, value]) => `${key}=${value}`).join(", ")}`);
}

function cmdInit({ positional, flags }) {
  if (!positional[0]) throw new Error("Usage: node tools/kit.mjs init <dir> [--lang en|id|zh] [--format <format>] [--channel <channel>] [--title <title>]");
  const targets = flags.targets ? flags.targets.split(",").map((item) => item.trim()).filter(Boolean) : DEFAULT_TARGETS;
  const result = scaffoldWorkspace({
    dir: positional[0],
    lang: flags.lang ?? "en",
    format: flags.format ?? "article",
    channel: flags.channel,
    title: flags.title ?? "Untitled campaign",
    register: flags.register ?? "neutral",
    targets,
    force: Boolean(flags.force),
  });
  if (flags.json) console.log(JSON.stringify({ ok: true, ...result }, null, 2));
  else {
    console.log(`created workspace: ${result.dir}`);
    console.log(`primary: ${result.config.format} on ${result.config.channel} (${result.config.language}, ${result.config.register})`);
    console.log(`targets: ${list(result.config.targets)}`);
    console.log("next: fill brief.md and notes.md, then run: node tools/kit.mjs prompt brief --workspace " + result.dir);
  }
}

function cmdValidate({ positional, flags }) {
  if (!positional[0]) throw new Error("Usage: node tools/kit.mjs validate <workspace> [--json]");
  const result = validateWorkspace(positional[0]);
  if (flags.json) console.log(JSON.stringify(result, null, 2));
  else {
    console.log(result.ok ? `ok: workspace ${result.workspace}` : `not ready: workspace ${result.workspace}`);
    if (result.config) console.log(`primary: ${result.config.format} on ${result.config.channel} (${result.config.language}); repurpose targets: ${list(result.config.targets ?? [])}`);
    if (result.sources) console.log(`sources: ${result.sources.sources}, claims: ${result.sources.claims}`);
    for (const output of result.outputs) console.log(`  ${output.file}: ${output.ok ? "ok" : "needs work"}; slop score ${output.notJustX.score ?? "n/a"}; findings ${output.notJustX.findings.length}`);
    for (const warning of result.warnings) console.log(`  warning: ${warning}`);
    for (const error of result.errors) console.log(`  error: ${error}`);
  }
  if (!result.ok) process.exitCode = 1;
}

function cmdLint({ positional, flags }) {
  const [format, file] = positional;
  if (!format || !file) throw new Error("Usage: node tools/kit.mjs lint <format> <file> [--channel <channel>] [--json]");
  const result = lintFormat(format, readFileOrThrow(file), { channel: flags.channel });
  if (flags.json) console.log(JSON.stringify({ file: resolve(file), ...result }, null, 2));
  else { console.log(file); printLint(result); }
  if (!result.ok) process.exitCode = 1;
}

function cmdCheck({ positional, flags }) {
  if (!positional[0]) throw new Error("Usage: node tools/kit.mjs check <file> --format <format> [--mode content] [--json] [--strict]");
  if (!flags.format) throw new Error("check requires --format <format>");
  const file = positional[0];
  const result = checkText({ text: readFileOrThrow(file), file: resolve(file), format: flags.format, mode: flags.mode ?? "content", channel: flags.channel });
  if (flags.channel) getChannel(flags.channel);
  const strictFailure = Boolean(flags.strict) && (result.notJustX.findings.length > 0 || result.spelling.length > 0);
  const passed = result.ok && !strictFailure;
  if (flags.json) console.log(JSON.stringify({ ok: passed, strict: Boolean(flags.strict), ...result }, null, 2));
  else {
    console.log(file);
    printLint(result.lint);
    console.log(result.spelling.length ? `spelling: ${result.spelling.length} finding(s)` : "spelling: ok");
    for (const finding of result.spelling) console.log(`  ${finding.line ? `line ${finding.line}, ` : ""}${finding.rule}: "${finding.found}" -> ${finding.suggestion}`);
    console.log(reportSlop(result.notJustX));
    if (result.blockers.length) console.log(`blockers: ${result.blockers.length} (leftover chat or placeholder)`);
    console.log(result.gaps.length ? `gaps: ${result.gaps.join(", ")}` : "gaps: none");
    if (strictFailure) console.log(`strict: ${result.notJustX.findings.length} style finding(s), ${result.spelling.length} spelling finding(s)`);
    console.log(passed ? "Result: PASS" : `Result: FAIL${result.ok ? " (strict)" : ""}`);
  }
  if (!passed) process.exitCode = 1;
}

function cmdEdit({ positional, flags }) {
  const [beforeFile, afterFile] = positional;
  if (!beforeFile || !afterFile) throw new Error("Usage: node tools/kit.mjs edit <before> <after> --format <format> [--mode content] [--json] [--strict]");
  if (!flags.format) throw new Error("edit requires --format <format>");
  const result = editText({ before: readFileOrThrow(beforeFile, "before file"), after: readFileOrThrow(afterFile, "after file"), file: resolve(afterFile), format: flags.format, mode: flags.mode ?? "content" });
  const strictFailure = Boolean(flags.strict) && (result.remainingRules.length > 0 || result.after.spelling.length > 0);
  const passed = result.ok && !strictFailure;
  if (flags.json) console.log(JSON.stringify({ ok: passed, strict: Boolean(flags.strict), ...result }, null, 2));
  else {
    console.log(`${beforeFile} -> ${afterFile}`);
    printLint(result.after.lint);
    console.log(result.after.spelling.length ? `spelling: ${result.after.spelling.length} finding(s) in final` : "spelling: ok");
    const beforeScore = result.before.score == null ? `${result.before.findings.length} findings` : `slop score ${result.before.score}`;
    const afterScore = result.after.notJustX.score == null ? `${result.after.notJustX.findings.length} findings` : `slop score ${result.after.notJustX.score}`;
    console.log(`${beforeScore} -> ${afterScore}, words ${result.before.words} -> ${result.after.notJustX.words}`);
    console.log(result.newPatterns.length ? `new patterns: ${list(result.newPatterns)}` : "new patterns: none");
    if (result.after.notJustX.findings.length) console.log(`\nStill there:\n${reportSlop(result.after.notJustX, false)}`);
    else console.log("\nNo known anti-slop pattern left.");
    console.log(result.facts.items.length ? `\nFacts to review (${result.facts.changed} changed, ${result.facts.check} check):` : "\nFacts: nothing changed.");
    for (const item of result.facts.items) console.log(`  [${item.level}] ${item.message}: ${[item.from, item.to].filter((value) => value !== undefined).map((value) => JSON.stringify(value.length > 90 ? `${value.slice(0, 87)}...` : value)).join(" -> ")}`);
    if (result.facts.ignoredNameBoundaries) console.log(`  Ignored name-boundary adjustment${result.facts.ignoredNameBoundaries === 1 ? "" : "s"}: ${result.facts.ignoredNameBoundaries} (same name tokens joined or split by a connector)`);
    if (result.after.gaps.length) console.log(`\nGaps: ${result.after.gaps.join(", ")}`);
    if (strictFailure) console.log("strict: remaining style or spelling findings");
    console.log(passed ? "Result: PASS" : `Result: FAIL${result.ok ? " (strict)" : ""}`);
  }
  if (!passed) process.exitCode = 1;
}

export function buildPrompt({ stage, workspace, format, channel, lang, register, targets, input } = {}) {
  if (!STAGE_FILES[stage]) throw new Error(`Unknown prompt stage "${stage}". Choose one of: ${list(Object.keys(STAGE_FILES))}`);
  if (!workspace) throw new Error("prompt requires --workspace <dir>");
  const dir = resolve(workspace);
  const config = readContentConfig(dir);
  const chosenFormat = format ?? config.format;
  const chosenChannel = channel ?? config.channel;
  const chosenLang = lang ?? config.language;
  const chosenRegister = register ?? config.register;
  const chosenTargets = targets ?? config.targets ?? DEFAULT_TARGETS;
  getFormat(chosenFormat);
  getChannel(chosenChannel);
  if (!LANGUAGES.includes(chosenLang)) throw new Error(`Unknown language: ${chosenLang}`);
  if (!REGISTERS.includes(chosenRegister)) throw new Error(`Unknown register: ${chosenRegister}`);
  for (const target of chosenTargets) getFormat(target);
  let prompt = readFileOrThrow(join(ROOT, "skills", "content-agent-kit", "prompts", STAGE_FILES[stage]), "prompt template");
  const fileCache = new Map();
  const readWorkspaceFile = (relative) => {
    const safe = String(relative).trim().replace(/\\/g, "/");
    if (!/^[A-Za-z0-9._/-]+$/.test(safe) || safe.includes("..") || safe.startsWith("/")) throw new Error(`Invalid workspace file reference: ${relative}`);
    const absolute = resolve(dir, safe);
    if (absolute !== dir && !absolute.startsWith(dir + sep)) throw new Error(`File reference escapes workspace: ${relative}`);
    if (!fileCache.has(safe)) fileCache.set(safe, existsSync(absolute) ? readFileSync(absolute, "utf8").trim() : null);
    return fileCache.get(safe);
  };
  const languageLabels = { en: "English (en)", id: "Bahasa Indonesia (id)", zh: "简体中文 (zh)" };
  const replacements = {
    LANGUAGE: languageLabels[chosenLang],
    FORMAT: chosenFormat,
    CHANNEL: chosenChannel,
    REGISTER: chosenRegister,
    TARGETS: chosenTargets.join(", "),
    FORMAT_GUIDE: JSON.stringify(formatGuide(chosenFormat), null, 2),
    TARGET_GUIDES: JSON.stringify(Object.fromEntries(chosenTargets.map((target) => [target, formatGuide(target)])), null, 2),
    CHANNEL_GUIDE: JSON.stringify(channelGuide(chosenChannel), null, 2),
  };
  prompt = prompt.replace(/\{\{(LANGUAGE|FORMAT|CHANNEL|REGISTER|TARGETS|FORMAT_GUIDE|TARGET_GUIDES|CHANNEL_GUIDE)\}\}/g, (_, key) => replacements[key]);
  prompt = prompt.replace(/\{\{FILE:([^}]+)\}\}/g, (_, relative) => {
    const content = readWorkspaceFile(relative);
    return content === null ? `[missing workspace file: ${relative.trim()}]` : `### File: ${relative.trim()}\n\n${content}\n\n### End file: ${relative.trim()}`;
  });
  const extraInput = input ? readFileOrThrow(resolve(input), "input file").trim() : null;
  if (extraInput !== null) {
    if (!prompt.includes("{{INPUT}}")) prompt += `\n\n## Extra input\n\n${extraInput}\n`;
    else prompt = prompt.replace(/\{\{INPUT\}\}/g, extraInput);
  } else {
    prompt = prompt.replace(/\{\{INPUT\}\}/g, readWorkspaceFile("notes.md") ?? "[missing workspace file: notes.md]");
  }
  const unresolved = [...prompt.matchAll(/\{\{([A-Z][A-Z0-9_]*)\}\}/g)].map((match) => match[0]);
  if (unresolved.length) throw new Error(`Prompt template has unresolved placeholder(s): ${list([...new Set(unresolved)])}`);
  return {
    stage,
    workspace: dir,
    file: `skills/content-agent-kit/prompts/${STAGE_FILES[stage]}`,
    parameters: { language: chosenLang, format: chosenFormat, channel: chosenChannel, register: chosenRegister, targets: chosenTargets },
    prompt,
  };
}

function cmdPrompt({ positional, flags }) {
  const stage = positional[0];
  if (!stage) throw new Error("Usage: node tools/kit.mjs prompt <brief|research|outline|draft|edit|qa|repurpose> --workspace <dir> [--json]");
  const targets = flags.targets ? flags.targets.split(",").map((item) => item.trim()).filter(Boolean) : undefined;
  const result = buildPrompt({ stage, workspace: flags.workspace, format: flags.format, channel: flags.channel, lang: flags.lang, register: flags.register, targets, input: flags.input });
  if (flags.json) console.log(JSON.stringify(result, null, 2));
  else console.log(result.prompt);
}

function cmdFormats({ flags }) {
  if (flags.json) console.log(JSON.stringify({ formats: FORMATS, channels: CHANNELS }, null, 2));
  else for (const [key, entry] of Object.entries(FORMATS)) console.log(`${key.padEnd(13)} ${entry.group.padEnd(10)} ${entry.description}`);
}

function cmdChannels({ positional, flags }) {
  const name = positional[0];
  if (name) {
    const entry = getChannel(name);
    if (flags.json) console.log(JSON.stringify({ channel: name, ...entry }, null, 2));
    else {
      console.log(`${name}: ${entry.name}`);
      console.log(`default format: ${entry.default_format}; supports: ${list(entry.supports)}`);
      console.log(`limits: ${JSON.stringify(entry.limits)}`);
      for (const note of entry.notes) console.log(`  note: ${note}`);
      console.log(`  checklist: ${list(entry.checklist)}`);
      console.log(`  avoid: ${list(entry.avoid)}`);
    }
    return;
  }
  if (flags.json) console.log(JSON.stringify({ channels: CHANNELS }, null, 2));
  else for (const [key, entry] of Object.entries(CHANNELS)) console.log(`${key.padEnd(16)} default=${entry.default_format.padEnd(11)} supports=${entry.supports.join(",")}`);
}

function cmdUpdate({ flags }) {
  const result = updateKit({ repo: ROOT, installTarget: flags.install, check: Boolean(flags.check), force: Boolean(flags.force) });
  const git = result.git;
  const install = result.install;
  const gitProblem = Boolean(git.isGit && (git.error || !git.upToDate));
  const installProblem = Boolean(install && flags.check && !install.ok);
  const problem = gitProblem || installProblem;
  if (flags.json) console.log(JSON.stringify({ ok: !problem, ...result }, null, 2));
  else {
    if (git.isGit) {
      if (git.error) console.log(`git: ${git.error}`);
      else if (flags.check) console.log(git.upToDate ? `git: up to date (${git.head.slice(0, 7)})` : `git: ${git.behind} commit(s) behind ${git.remote}/${git.branch}${git.dirty ? " (working tree has local changes)" : ""}`);
      else console.log(git.updated ? `git: updated ${git.prevHead.slice(0, 7)} -> ${git.head.slice(0, 7)}` : `git: up to date (${git.head.slice(0, 7)})`);
    } else if (!flags.quiet) console.log(git.message);
    if (install) {
      if (flags.check) {
        if (install.ok) console.log(`skills: up to date (${install.target})`);
        else {
          console.log(`skills: update needed (${install.target})`);
          for (const difference of install.differences ?? []) console.log(`  ${difference}`);
        }
      } else console.log(`skills: ${install.changed ? "updated" : "already current"} (${install.target})`);
    }
    console.log(problem ? "Result: UPDATE AVAILABLE" : "Result: UP TO DATE");
  }
  if ((flags.check && problem) || (!flags.check && gitProblem)) process.exitCode = 1;
}

function usage() {
  return `content-agent-kit CLI (zero dependencies, Node 20+)

Usage:
  node tools/kit.mjs init <dir> [--lang en|id|zh] [--format <format>] [--channel <channel>] [--title "..."] [--register neutral] [--targets a,b] [--force]
  node tools/kit.mjs validate <workspace> [--json]
  node tools/kit.mjs lint <format> <file> [--channel <channel>] [--json]
  node tools/kit.mjs check <file> --format <format> [--mode content] [--channel <channel>] [--json] [--strict]
  node tools/kit.mjs edit <before> <after> --format <format> [--mode content] [--json] [--strict]
  node tools/kit.mjs prompt <brief|research|outline|draft|edit|qa|repurpose> --workspace <dir> [--format] [--channel] [--lang] [--register] [--targets a,b] [--input file] [--json]
  node tools/kit.mjs update [--check] [--install <skills-dir>] [--force] [--quiet] [--json]
  node tools/kit.mjs formats [--json]
  node tools/kit.mjs channels [name] [--json]

Formats: ${FORMAT_KEYS.join(", ")}
Channels: ${CHANNEL_KEYS.join(", ")}`;
}

export function main(argv = process.argv.slice(2)) {
  const parsed = parseArgs(argv);
  if (parsed.flags.help || !parsed.positional.length) { console.log(usage()); return; }
  const [command, ...rest] = parsed.positional;
  const sub = { positional: rest, flags: parsed.flags };
  const commands = {
    init: cmdInit,
    validate: cmdValidate,
    lint: cmdLint,
    check: cmdCheck,
    edit: cmdEdit,
    prompt: cmdPrompt,
    update: cmdUpdate,
    formats: cmdFormats,
    channels: cmdChannels,
  };
  if (!commands[command]) throw new Error(`Unknown command "${command}". Run: node tools/kit.mjs --help`);
  commands[command](sub);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try { main(); }
  catch (error) { console.error(`kit: ${error.message}`); process.exitCode = 1; }
}
