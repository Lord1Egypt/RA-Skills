#!/usr/bin/env node
// No-spend self-test for tavily-search-pro-native-node.
// Exercises CLI parsing, stats/cache behavior, no-key failure, and mocked search/extract paths.

import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, linkSync, lstatSync, mkdirSync, mkdtempSync, rmSync, symlinkSync, readFileSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const cli = join(here, "tavily-pro.mjs");
const skillMd = join(here, "..", "SKILL.md");
const contractMd = join(here, "..", "references", "tavily-pro-contract.md");
const tempHome = mkdtempSync(join(tmpdir(), "tavily-pro-self-test-"));
const inherited = Object.fromEntries(["PATH", "Path", "SystemRoot", "WINDIR", "TEMP", "TMP", "TMPDIR", "COMSPEC"].filter(k => process.env[k] !== undefined).map(k => [k, process.env[k]]));
// Every subprocess starts with a deny-by-default fetch intercept. Explicit offline
// fixture imports run after it and may replace fetch; validation/mock gates never
// serve as the sole no-spend boundary.
const denyFetch = join(tempHome, "deny-fetch.mjs");
const baseEnv = {
  ...inherited,
  HOME: tempHome,
  USERPROFILE: tempHome,
};

delete baseEnv.TAVILY_API_KEY;
delete baseEnv.TAVILY_PRO_MOCK_JSON;
delete baseEnv.TAVILY_PRO_SELFTEST;
delete baseEnv.NODE_OPTIONS;

let failed = false;
// Totals count reported test groups; a skipped symlink group may cover multiple assertions.
const totals = { pass: 0, fail: 0, skip: 0 };
const originalLog = console.log.bind(console);
const originalError = console.error.bind(console);
console.log = (...args) => { if (typeof args[0] === "string") { if (args[0].startsWith("PASS ")) totals.pass++; else if (args[0].startsWith("SKIP ")) totals.skip++; } originalLog(...args); };
console.error = (...args) => { if (typeof args[0] === "string" && args[0].startsWith("FAIL ")) totals.fail++; originalError(...args); };
function symlinkUnavailable(e) { return ["EPERM", "EACCES", "ENOTSUP", "EOPNOTSUPP"].includes(e?.code); }
function skipSymlink(name, e) {
  if (symlinkUnavailable(e)) console.log(`SKIP ${name}: symlink privilege unavailable (${e.code})`);
  else { failed = true; console.error(`FAIL ${name}: ${e?.code || e?.message}`); }
}

function checkText(name, filePath, includes) {
  const text = readFileSync(filePath, "utf8");
  const missing = includes.filter((snippet) => !text.includes(snippet));
  if (missing.length) {
    failed = true;
    console.error(`FAIL ${name}`);
    for (const snippet of missing) console.error(`  missing: ${snippet}`);
  } else {
    console.log(`PASS ${name}`);
  }
}

function run(name, args, { env = {}, nodeArgs = [], expectCode = 0, stderrIncludes, stdoutIncludes, stderrExcludes, stdoutExcludes, jsonOutput = false } = {}) {
  const result = spawnSync(process.execPath, ["--import", pathToFileURL(denyFetch).href, ...nodeArgs, cli, ...args], {
    env: { ...baseEnv, ...env },
    encoding: "utf8",
  });
  const stdout = result.stdout || "";
  const stderr = result.stderr || "";
  const code = result.status ?? 1;
  let validJson = true;
  if (jsonOutput) { try { JSON.parse(stdout); } catch { validJson = false; } }
  const ok = code === expectCode &&
    validJson &&
    (!stderrIncludes || stderr.includes(stderrIncludes)) &&
    (!stdoutIncludes || stdout.includes(stdoutIncludes)) &&
    (!stderrExcludes || !stderrExcludes.some(s => stderr.includes(s))) &&
    (!stdoutExcludes || !stdoutExcludes.some(s => stdout.includes(s)));
  if (!ok) {
    failed = true;
    console.error(`FAIL ${name}`);
    console.error(`  code: ${code}, expected: ${expectCode}`);
    if (stdout) console.error(`  stdout: ${stdout.slice(0, 500)}`);
    if (stderr) console.error(`  stderr: ${stderr.slice(0, 500)}`);
  } else {
    console.log(`PASS ${name}`);
  }
}

const mockSearch = JSON.stringify({
  answer: "mock answer",
  response_time: 0.01,
  results: [{ title: "Mock Result", url: "https://example.com/", content: "mock content" }],
});
const mockExtract = JSON.stringify({
  results: [{ url: "https://example.com/", raw_content: "mock extracted content" }],
  failed_results: [],
});

function cacheKey(kind, body) {
  const h = createHash("sha256");
  h.update(kind + "\n" + JSON.stringify(body));
  return h.digest("hex").slice(0, 32);
}

try {
  writeFileSync(denyFetch, `globalThis.fetch = () => {
    process.stderr.write("SELFTEST UNEXPECTED FETCH BLOCKED\\n");
    process.exit(97);
  };\n`);
  const sourceDoc = readFileSync(skillMd, "utf8");
  const metadataVersion = sourceDoc.match(/^version: (\S+)$/m)?.[1];
  const bodyVersion = sourceDoc.match(/^Version: (\S+) is the local source version, not a verified registry version\.(?:\s|$)/m)?.[1];
  if (!metadataVersion || metadataVersion !== bodyVersion) {
    failed = true;
    console.error("FAIL local source version matches metadata without review claim");
  } else console.log("PASS local source version matches metadata without review claim");
  checkText("risk class documents local deletion", skillMd, [
    "risk_class: external-research-api-credit-cache-log-local-delete",
    "approval-gated local cache deletion",
    "expected hash-named regular cached response JSON files",
    "use `--no-log --no-cache` for approved sensitive external calls",
  ]);
  checkText("unknown privacy fails closed in SKILL", skillMd, [
    "`unknown` is a fail-closed state for `search` and `extract`",
    "do not run `search` or `extract` until sensitivity is classified",
  ]);
  checkText("unknown privacy fails closed in contract", contractMd, [
    "unknown/unclassified privacy sensitivity as fail-closed",
    "Classify privacy sensitivity before outbound `search` or `extract`",
  ]);
  // Procedure assertions only: these do not claim automatic CLI approval enforcement.
  for (const [label, doc] of [["SKILL", skillMd], ["contract", contractMd]]) {
    checkText("outbound privacy covers all fields in " + label, doc, ["Classify the entire outbound payload, including query text, extract URLs, and both include/exclude domain filters; obtain external-send approval for every sensitive/client/private field. A harmless query does not authorize sending private domain filters."]);
    checkText("send and retention approval are separate in " + label, doc, ["Approval to send is not approval for local retention. For an explicitly approved but still unknown-sensitivity request, use `--no-log --no-cache` unless separate local-retention approval is obtained. For approved sensitive/client/private requests, always use `--no-log --no-cache`."]);
  }
  const typoHome = join(tempHome, "privacy-typo-home");
  mkdirSync(typoHome);
  const refuseKeyRead = join(tempHome, "privacy-typo-no-key-read.mjs");
  writeFileSync(refuseKeyRead, `process.env = new Proxy(process.env, {
    get(target, key) {
      if (key === "TAVILY_API_KEY") {
        process.stderr.write("SELFTEST UNEXPECTED KEY ACCESS BLOCKED\\n");
        process.exit(96);
      }
      return Reflect.get(target, key);
    }
  });\n`);
  for (const flag of ["-no-log", "-no-cache"]) {
    const combinations = [["search", flag, "private fixture"], ["search", "private fixture", flag]];
    for (const help of ["-h", "--help"]) {
      combinations.push(["search", help, flag, "private fixture"], ["search", flag, "private fixture", help]);
    }
    for (const args of combinations) {
      for (const keyed of [false, true]) run("reject privacy typo " + flag + " keyed=" + keyed + " position=" + args.indexOf(flag), args, {
        env: { HOME: typoHome, USERPROFILE: typoHome, ...(keyed ? { TAVILY_API_KEY: "synthetic-test-key", TAVILY_PRO_SELFTEST: "1", TAVILY_PRO_MOCK_JSON: mockSearch } : {}) },
        nodeArgs: ["--import", pathToFileURL(refuseKeyRead).href],
        expectCode: 1, stderrIncludes: "malformed privacy flag", stderrExcludes: ["TAVILY_API_KEY not set", "using TAVILY_API_KEY", "MOCK TRANSPORT ACTIVE", "SELFTEST UNEXPECTED FETCH BLOCKED"], stdoutExcludes: ["private fixture"],
      });
    }
  }
  if (existsSync(join(typoHome, ".openclaw"))) { failed = true; console.error("FAIL privacy typo creates no persistent state"); }
  else console.log("PASS privacy typo creates no persistent state");
  for (const [url, diagnostic] of [["not-a-url", "invalid URL"], ["https://user@example.com/", "URL userinfo is not allowed"], ["http://127.0.0.1/", "refusing local/private URL"]]) {
    for (const keyed of [false, true]) run("extract URL refusal without key read " + diagnostic + " keyed=" + keyed, ["extract", url], {
      env: {HOME: typoHome, USERPROFILE: typoHome, ...(keyed ? {TAVILY_API_KEY: "synthetic-test-key"} : {})},
      nodeArgs: ["--import", pathToFileURL(refuseKeyRead).href], expectCode: 1, stderrIncludes: diagnostic,
      stderrExcludes: [url, "SELFTEST UNEXPECTED KEY ACCESS", "SELFTEST UNEXPECTED FETCH"],
    });
  }
  if (existsSync(join(typoHome, ".openclaw"))) {failed=true;console.error("FAIL URL refusals leave home empty");} else console.log("PASS URL refusals leave home empty");
  run("help", ["help"], { stdoutIncludes: "research-grade web search" });
  run("stats json empty", ["stats", "--json"], { stdoutIncludes: "total_calls" });
  run("stats human estimated credits", ["stats"], { stdoutIncludes: "Estimated credits used" });
  run("stats rejects unknown args", ["stats", "--json", "--bogus"], { expectCode: 1, stderrIncludes: "unknown argument for stats" });
  run("cache info json", ["cache", "info", "--json"], { stdoutIncludes: "count" });
  run("cache default info", ["cache"], { stdoutIncludes: "Cache dir:" });
  run("cache info rejects unknown args", ["cache", "info", "--json", "--bogus"], { expectCode: 1, stderrIncludes: "unknown argument for cache info" });
  for (const flag of ["-h", "--help"]) {
    run("search rejects " + flag + " before key loading", ["search", flag], { expectCode: 1, stderrIncludes: "search help flags are not supported", stderrExcludes: ["TAVILY_API_KEY not set"] });
    run("search rejects " + flag + " with synthetic key before transport", ["search", flag], { env: { TAVILY_API_KEY: "synthetic-test-key", TAVILY_PRO_SELFTEST: "1", TAVILY_PRO_MOCK_JSON: mockSearch }, expectCode: 1, stderrIncludes: "search help flags are not supported", stderrExcludes: ["MOCK TRANSPORT ACTIVE"] });
  }
  run("no-key search fails before spend", ["search", "no key smoke", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "TAVILY_API_KEY not set" });
  run("cache clear rejects unknown args", ["cache", "clear", "--bogus"], { expectCode: 1, stderrIncludes: "unknown argument for cache clear" });
  const cacheRoot = join(tempHome, ".openclaw", "cache", "tavily-search-pro-native-node", "cache");
  mkdirSync(cacheRoot, { recursive: true });
  const cacheOne = join(cacheRoot, "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.json");
  const cacheTwo = join(cacheRoot, "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.json");
  const nonCacheJson = join(cacheRoot, "not-a-cache-entry.json");
  writeFileSync(cacheOne, "{}", "utf8");
  writeFileSync(cacheTwo, "{}", "utf8");
  writeFileSync(nonCacheJson, "{}", "utf8");
  const beforeClear = [cacheOne, cacheTwo, nonCacheJson].map(p => readFileSync(p, 'utf8'));
  for (const [label, args, error] of [
    ['missing opt-in', ['cache', 'clear'], 'requires exactly one --confirm-cache-clear'],
    ['duplicate opt-in', ['cache', 'clear', '--confirm-cache-clear', '--confirm-cache-clear'], 'requires exactly one --confirm-cache-clear'],
    ['extra arg with opt-in', ['cache', 'clear', '--confirm-cache-clear', '--bogus'], 'unknown argument for cache clear'],
    ['opt-in value', ['cache', 'clear', '--confirm-cache-clear', 'false'], 'unknown argument for cache clear'],
    ['equals opt-in', ['cache', 'clear', '--confirm-cache-clear=true'], 'unknown argument for cache clear'],
    ['misplaced opt-in', ['cache', '--confirm-cache-clear', 'clear'], 'unknown cache subcommand'],
  ]) {
    run('cache clear refuses ' + label, args, {expectCode: 1, stderrIncludes: error, stdoutExcludes: ['cleared']});
    if ([cacheOne, cacheTwo, nonCacheJson].some((p, i) => !existsSync(p) || readFileSync(p, 'utf8') !== beforeClear[i])) { failed = true; console.error('FAIL refused clear preserves fixture ' + label); }
    else console.log('PASS refused clear preserves fixture ' + label);
  }
  for (const args of [['search', 'query', '--confirm-cache-clear'], ['extract', 'https://example.com', '--confirm-cache-clear'], ['stats', '--confirm-cache-clear'], ['cache', 'info', '--confirm-cache-clear']]) {
    run('clear opt-in rejected outside clear ' + args[0] + ' ' + args[1], args, {expectCode: 1, stderrIncludes: ['search', 'extract'].includes(args[0]) ? 'unknown flag' : 'unknown argument', stderrExcludes: ['TAVILY_API_KEY not set']});
  }
  const fsFault = join(tempHome, 'cache-clear-fault.mjs');
  writeFileSync(fsFault, `import fs from 'node:fs'; import {syncBuiltinESMExports} from 'node:module';
const originalLstat=fs.lstatSync, originalReaddir=fs.readdirSync, originalRm=fs.rmSync;
 let rmCalls=0;
const fail=()=>{throw Object.assign(new Error('PRIVATE-INJECTED-DETAIL'),{code:'EACCES'});};
if(process.env.CACHE_CLEAR_FAULT==='root') fs.lstatSync=(p,...args)=>String(p).endsWith('.openclaw')?fail():originalLstat(p,...args);
if(process.env.CACHE_CLEAR_FAULT==='entries') fs.readdirSync=(p,...args)=>String(p).endsWith('cache')?fail():originalReaddir(p,...args);
 if(process.env.CACHE_CLEAR_FAULT==='second-rm') fs.rmSync=(p,...args)=>{ if(String(p).endsWith('.json') && ++rmCalls===2) return fail(); return originalRm(p,...args); }; 
syncBuiltinESMExports();`);
  for (const fault of ['root','entries']) {
    run('cache clear sanitized injected '+fault,['cache','clear','--confirm-cache-clear'],{nodeArgs:['--import',pathToFileURL(fsFault).href],env:{CACHE_CLEAR_FAULT:fault},expectCode:1,stderrIncludes:'error: cache clear unavailable: filesystem error EACCES',stderrExcludes:['PRIVATE-INJECTED-DETAIL','at file:'],stdoutExcludes:['cleared']});
    if (!existsSync(cacheOne) || !existsSync(cacheTwo)) {failed=true;console.error('FAIL cache clear injected fault preserves entries '+fault);} else console.log('PASS cache clear injected fault preserves entries '+fault);
  }
  run("cache clear second-rm partial count and code-only diagnostic", ["cache", "clear", "--confirm-cache-clear"], {
    nodeArgs: ["--import", pathToFileURL(fsFault).href], env: { CACHE_CLEAR_FAULT: "second-rm" }, expectCode: 1,
    stderrIncludes: "error: cache clear failed after deleting 1 of 2 cache entries: filesystem error EACCES",
    stderrExcludes: ["PRIVATE-INJECTED-DETAIL", cacheRoot, "at file:"], stdoutExcludes: ["cleared"],
  });
  const remaining = [cacheOne, cacheTwo].filter(existsSync);
  if (remaining.length !== 1 || !existsSync(nonCacheJson)) { failed = true; console.error("FAIL cache clear second-rm partial deletion fixture state"); }
  else console.log("PASS cache clear second-rm partial deletion fixture state");
  writeFileSync(remaining[0] === cacheOne ? cacheTwo : cacheOne, "{}", "utf8");
  run("cache info counts expected entries only", ["cache", "info", "--json"], { stdoutIncludes: '"count": 2' });
  const refusedEntry = join(cacheRoot, "cccccccccccccccccccccccccccccccc.json");
  mkdirSync(refusedEntry);
  run("cache info refuses hash-named directory without partial summary", ["cache", "info", "--json"], {
    expectCode: 1, stderrIncludes: "cache info unavailable", stdoutExcludes: ['"count"', '"bytes"'],
  });
  rmSync(refusedEntry, { recursive: true });
  const linkedTarget = join(tempHome, "outside-cache-info-target.json");
  writeFileSync(linkedTarget, "safe", "utf8");
  try {
    symlinkSync(linkedTarget, refusedEntry, "file");
  } catch (e) { skipSymlink("cache info linked-entry regressions", e); }
  if (existsSync(refusedEntry)) {
    run("cache info refuses linked hash-named entry without partial summary", ["cache", "info", "--json"], {
      expectCode: 1, stderrIncludes: "cache info unavailable", stdoutExcludes: ['"count"', '"bytes"'],
    });
    rmSync(refusedEntry, { force: true });
    try { symlinkSync(join(tempHome, "missing-cache-info-target.json"), refusedEntry, "file"); }
    catch (e) { skipSymlink("cache info dangling linked-entry regression", e); }
  }
  {
    // lstat, not existsSync, is needed for a dangling final link.
    let danglingPresent = false;
    try { danglingPresent = lstatSync(refusedEntry).isSymbolicLink(); } catch {}
    if (danglingPresent) {
    run("cache info refuses dangling hash-named entry without partial summary", ["cache", "info", "--json"], {
      expectCode: 1, stderrIncludes: "cache info unavailable", stdoutExcludes: ['"count"', '"bytes"'],
    });
    rmSync(refusedEntry, { force: true });
    }
  }
  run("cache info ignores irrelevant entry", ["cache", "info", "--json"], { stdoutIncludes: '"count": 2' });
  run("cache clear deletes expected temp cache entries only", ["cache", "clear", "--confirm-cache-clear"], {
    stdoutIncludes: "cleared 2 cache entries",
    stdoutExcludes: ["cleared 0 cache entries"],
  });
  if (existsSync(cacheOne) || existsSync(cacheTwo) || !existsSync(nonCacheJson)) {
    failed = true;
    console.error("FAIL cache clear expected-file containment result");
  } else {
    console.log("PASS cache clear expected-file containment result");
  }
  rmSync(cacheRoot, { recursive: true, force: true });
  const outsideCache = join(tempHome, "outside-cache-target");
  mkdirSync(outsideCache, { recursive: true });
  const outsideVictim = join(outsideCache, "cccccccccccccccccccccccccccccccc.json");
  writeFileSync(outsideVictim, "{}", "utf8");
  let symlinkAvailable = true;
  try {
    symlinkSync(outsideCache, cacheRoot, "dir");
  } catch (e) {
    symlinkAvailable = false;
    skipSymlink("cache clear symlink-root rejection", e);
  }
  if (symlinkAvailable) {
    run("cache clear rejects symlinked cache root", ["cache", "clear", "--confirm-cache-clear"], {
      expectCode: 1,
      stderrIncludes: "refusing cache clear",
    });
    if (!existsSync(outsideVictim)) {
      failed = true;
      console.error("FAIL cache clear symlink-root victim was modified");
    } else {
      console.log("PASS cache clear symlink-root victim survived");
    }
    rmSync(cacheRoot, { recursive: false, force: true });
  }
  rmSync(outsideCache, { recursive: true, force: true });
  const danglingRootTarget = join(tempHome, "outside-dangling-cache-root");
  let danglingRootAvailable = true;
  try { symlinkSync(danglingRootTarget, cacheRoot, "dir"); }
  catch (e) { danglingRootAvailable = false; skipSymlink("dangling cache-root regression", e); }
  if (danglingRootAvailable) {
    run("cache clear rejects dangling cache root", ["cache", "clear", "--confirm-cache-clear"], { expectCode: 1, stderrIncludes: "refusing cache clear", stdoutExcludes: ["cleared 0 cache entries"] });
    run("cache info refuses dangling cache root", ["cache", "info", "--json"], { expectCode: 1, stderrIncludes: "cache info unavailable", stdoutExcludes: [`"count": 0`] });
    if (existsSync(danglingRootTarget)) { failed = true; console.error("FAIL dangling cache-root referent absent"); }
    else console.log("PASS dangling cache-root referent absent");
    rmSync(cacheRoot, { recursive: false, force: true });
  }
  rmSync(outsideCache, { recursive: true, force: true });
  mkdirSync(cacheRoot, { recursive: true });
  // Stub fetch inside the child: exercise real HTTP handling without sockets or spend.
  const stub = join(tempHome, "fetch-stub.mjs");
  writeFileSync(stub, `
const fixture = JSON.parse(process.env.PRO_TEST_FIXTURE);
let calls = 0;
const waits = [];
const nativeSetTimeout = globalThis.setTimeout;
globalThis.setTimeout = (fn, ms, ...rest) => {
  if (fixture.retryWaits && ms >= 1000) { waits.push(ms); return nativeSetTimeout(fn, 0, ...rest); }
  if (fixture.waitMs && ms === fixture.waitMs) { globalThis.waitSeen = true; return nativeSetTimeout(fn, 0, ...rest); }
  return nativeSetTimeout(fn, ms, ...rest);
};
globalThis.fetch = async (url, options) => {
  calls++;
  if (!['https://api.tavily.com/search','https://api.tavily.com/extract'].includes(url) || options.redirect !== 'manual') throw Error('transport contract mismatch');
  const body = JSON.parse(options.body);
  for (const [k,v] of Object.entries(fixture.body || {})) if (JSON.stringify(body[k]) !== JSON.stringify(v)) throw Error('body mismatch ' + k);
  for (const k of fixture.absent || []) if (k in body) throw Error('unexpected body field ' + k);
  if (fixture.networkError) throw Error(fixture.networkError);
  const status = fixture.retry && calls === 1 ? 429 : (fixture.status || 200);
   return {status, ok: status >= 200 && status < 300, headers: {get: () => fixture.retry ? (fixture.retryAfter ?? '0') : (fixture.header || null)},
    text: async () => {
      if ((!fixture.failFirstBodyOnly || calls === 1) && fixture.bodyError) throw Error('synthetic body read failure');
      if ((!fixture.failFirstBodyOnly || calls === 1) && fixture.neverBody) await new Promise((_,reject) => options.signal.addEventListener('abort', () => reject(Error('body aborted')), {once:true}));
      if (status >= 300 && status < 400) throw Error('redirect body must not be read');
      return fixture.text;
    }};
};
 process.on('exit', () => { if (calls !== (fixture.calls ?? 1) || (fixture.waitMs && !globalThis.waitSeen) || (fixture.retryWaits && JSON.stringify(waits) !== JSON.stringify(fixture.retryWaits))) process.exitCode = 97; });
`);
  const invalidBody = { query: "malformed cache fixture", topic: "general", search_depth: "basic", max_results: 5, include_answer: true, include_raw_content: false, include_images: false };
  const invalidFile = join(cacheRoot, cacheKey("search", invalidBody) + ".json");
  const invalidMarker = "SYNTHETIC_CACHE_CONTENT_NOT_FOR_DIAGNOSTICS";
  writeFileSync(invalidFile, invalidMarker);
  run("malformed cache diagnostic excludes contents and falls back", ["search", invalidBody.query, "--no-log", "--json"], {
    nodeArgs: ["--import", pathToFileURL(stub).href], env: { TAVILY_API_KEY: "synthetic-test-key", PRO_TEST_FIXTURE: JSON.stringify({ text: mockSearch }) },
    jsonOutput: true, stdoutIncludes: "Mock Result", stderrIncludes: "cache read failed: invalid JSON", stderrExcludes: [invalidMarker], stdoutExcludes: [invalidMarker],
  });
  rmSync(invalidFile);
  const outsideLogTarget = join(tempHome, "outside-usage-log-target.txt");
  writeFileSync(outsideLogTarget, "safe", "utf8");
  const usageLog = join(tempHome, ".openclaw", "cache", "tavily-search-pro-native-node", "usage.log");
  let usageSymlinkAvailable = true;
  try { symlinkSync(outsideLogTarget, usageLog, "file"); }
  catch (e) { usageSymlinkAvailable = false; skipSymlink("normal usage-log symlink-write rejection", e); }
  if (usageSymlinkAvailable) {
    run("normal search refuses symlinked usage log", ["search", "mock query", "--no-cache", "--timeout-ms", "1000"], {
      nodeArgs: ['--import', pathToFileURL(stub).href], env: { TAVILY_API_KEY: 'dummy-pro-test-key', PRO_TEST_FIXTURE: JSON.stringify({text:mockSearch}) },
      stdoutIncludes: "Mock Result",
      stderrIncludes: "usage log write failed",
    });
    if (readFileSync(outsideLogTarget, "utf8") !== "safe") {
      failed = true;
      console.error("FAIL normal usage-log symlink victim was modified");
    } else {
      console.log("PASS normal usage-log symlink victim survived");
    }
    rmSync(usageLog, { force: true });
  }
  const cacheBody = { query: "mock query", topic: "general", search_depth: "basic", max_results: 5, include_answer: true, include_raw_content: false, include_images: false };
  const cacheVictim = join(tempHome, "outside-cache-write-target.json");
  writeFileSync(cacheVictim, "safe", "utf8");
  const symlinkCacheFile = join(cacheRoot, cacheKey("search", cacheBody) + ".json");
  let cacheSymlinkAvailable = true;
  try { symlinkSync(cacheVictim, symlinkCacheFile, "file"); }
  catch (e) { cacheSymlinkAvailable = false; skipSymlink("normal cache symlink-write rejection", e); }
  if (cacheSymlinkAvailable) {
    run("normal search refuses symlinked cache entry write", ["search", "mock query", "--no-log", "--timeout-ms", "1000"], {
      nodeArgs: ['--import', pathToFileURL(stub).href], env: { TAVILY_API_KEY: 'dummy-pro-test-key', PRO_TEST_FIXTURE: JSON.stringify({text:mockSearch}) },
      stdoutIncludes: "Mock Result",
      stderrIncludes: "cache write failed",
    });
    if (readFileSync(cacheVictim, "utf8") !== "safe") {
      failed = true;
      console.error("FAIL normal cache symlink-write victim was modified");
    } else {
      console.log("PASS normal cache symlink-write victim survived");
    }
    rmSync(symlinkCacheFile, { force: true });
  }
  // A dangling link is not visible to existsSync: verify the final path itself
  // is rejected and no outside referent is created.
  const danglingLogTarget = join(tempHome, "outside-dangling-usage.log");
  let danglingLogAvailable = true;
  try { symlinkSync(danglingLogTarget, usageLog, "file"); }
  catch (e) { danglingLogAvailable = false; skipSymlink("dangling usage-log symlink regression", e); }
  if (danglingLogAvailable) {
    run("normal search refuses dangling usage-log symlink", ["search", "mock query", "--no-cache", "--timeout-ms", "1000"], {
      nodeArgs: ['--import', pathToFileURL(stub).href], env: { TAVILY_API_KEY: 'dummy-pro-test-key', PRO_TEST_FIXTURE: JSON.stringify({text:mockSearch}) },
      stdoutIncludes: "Mock Result",
      stderrIncludes: "usage log write failed",
    });
    run("stats refuses dangling usage log", ["stats", "--json"], { expectCode: 1, stderrIncludes: "usage stats unavailable", stdoutExcludes: [`"total_calls": 0`] });
    if (existsSync(danglingLogTarget)) { failed = true; console.error("FAIL dangling usage-log referent absent"); }
    else console.log("PASS dangling usage-log referent absent");
    rmSync(usageLog, { force: true });
  }
  const danglingCacheTarget = join(tempHome, "outside-dangling-cache.json");
  let danglingCacheAvailable = true;
  try { symlinkSync(danglingCacheTarget, symlinkCacheFile, "file"); }
  catch (e) { danglingCacheAvailable = false; skipSymlink("dangling cache-entry symlink regression", e); }
  if (danglingCacheAvailable) {
    run("normal search refuses dangling cache-entry symlink", ["search", "mock query", "--no-log", "--timeout-ms", "1000"], {
      nodeArgs: ['--import', pathToFileURL(stub).href], env: { TAVILY_API_KEY: 'dummy-pro-test-key', PRO_TEST_FIXTURE: JSON.stringify({text:mockSearch}) },
      stdoutIncludes: "Mock Result",
      stderrIncludes: "cache write failed",
    });
    if (existsSync(danglingCacheTarget)) { failed = true; console.error("FAIL dangling cache-entry referent absent"); }
    else console.log("PASS dangling cache-entry referent absent");
    rmSync(symlinkCacheFile, { force: true });
  }
  run("extract rejects localhost without echo", ["extract", "http://localhost:3000/reset?token=fake-local-token", "--no-cache", "--no-log"], {
    expectCode: 1,
    stderrIncludes: "refusing local/private URL",
    stderrExcludes: ["http://localhost:3000", "fake-local-token", "reset?token"],
  });
  for (const host of ["localhost.", "sub.localhost."]) run("extract rejects trailing-dot localhost " + host, ["extract", `http://${host}/private?token=fake-local-token`, "--no-cache", "--no-log"], {
    expectCode: 1, stderrIncludes: "refusing local/private URL", stderrExcludes: [host, "fake-local-token"],
  });
  for (const command of ["search", "extract"]) {
    const args = command === "search" ? ["search", "timeout bound"] : ["extract", "https://example.com/"];
    for (const value of ["2147483648", "3000000000"]) run(`reject ${command} timeout overflow ${value}`, [...args, "--timeout-ms", value, "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "--timeout-ms must be 1-120000" });
    run(`accept ${command} maximum timeout before key`, [...args, "--timeout-ms", "120000", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "TAVILY_API_KEY not set" });
  }
  run("extract rejects malformed http URL before key", ["extract", "http://[", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects malformed IPv6 URL before key", ["extract", "http://[::1", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects slashless http URL before key", ["extract", "http:example.com", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects slashless https URL before key", ["extract", "https:example.com", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects one-slash http URL before key", ["extract", "http:/example.com", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects extra-slash http URL before key", ["extract", "http:////example.com", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects backslash http URL before key", ["extract", "http:\\example.com", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects backslash after http authority before key", ["extract", String.raw`http://\example.com`, "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects backslash after https authority before key", ["extract", String.raw`https://\example.com`, "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects doubled backslash after http authority before key", ["extract", String.raw`http://\\example.com`, "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects non-http protocol before key", ["extract", "ftp://example.com/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "invalid URL" });
  run("extract rejects username userinfo before key without echo", ["extract", "https://user@example.com/", "--no-cache", "--no-log"], {
    expectCode: 1,
    stderrIncludes: "URL userinfo is not allowed",
    stderrExcludes: ["https://user@example.com/", "user@example.com"],
  });
  run("extract rejects encoded userinfo before key without echo", ["extract", "https://user%40corp@example.com/", "--no-cache", "--no-log"], {
    expectCode: 1,
    stderrIncludes: "URL userinfo is not allowed",
    stderrExcludes: ["https://user%40corp@example.com/", "user%40corp"],
  });
  run("extract rejects unspecified IPv4", ["extract", "http://0.0.0.0/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects RFC1918 without echo", ["extract", "https://192.168.1.10/private?oauth_code=fake-rfc1918-code", "--no-cache", "--no-log"], {
    expectCode: 1,
    stderrIncludes: "refusing local/private URL",
    stderrExcludes: ["192.168.1.10", "fake-rfc1918-code", "oauth_code"],
  });
  run("extract rejects IPv4-mapped loopback", ["extract", "http://[::ffff:127.0.0.1]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects IPv4-mapped loopback hex", ["extract", "http://[::ffff:7f00:1]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects IPv4-mapped RFC1918", ["extract", "http://[::ffff:192.168.1.10]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects IPv4-mapped link-local without echo", ["extract", "http://[::ffff:169.254.1.1]/metadata?sig=fake-linklocal-sig", "--no-cache", "--no-log"], {
    expectCode: 1,
    stderrIncludes: "refusing local/private URL",
    stderrExcludes: ["169.254.1.1", "fake-linklocal-sig", "metadata?sig"],
  });
  run("extract rejects IPv6 unspecified", ["extract", "http://[::]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects expanded IPv6 unspecified", ["extract", "http://[0:0:0:0:0:0:0:0]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects IPv6 link-local fe80", ["extract", "http://[fe80::1]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects IPv6 link-local fe90", ["extract", "http://[fe90::1]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects IPv6 link-local febf", ["extract", "http://[febf::1]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract rejects IPv6 ULA fc00 without echo", ["extract", "http://[fc00::1]/client/private?token=fake-ula-token", "--no-cache", "--no-log"], {
    expectCode: 1,
    stderrIncludes: "refusing local/private URL",
    stderrExcludes: ["fc00::1", "fake-ula-token", "client/private"],
  });
  run("extract rejects IPv6 ULA fdff", ["extract", "http://[fdff::1]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "refusing local/private URL" });
  run("extract allows public fd DNS before key", ["extract", "https://fda.gov/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "TAVILY_API_KEY not set" });
  run("extract allows public fdroid DNS before key", ["extract", "https://fdroid.org/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "TAVILY_API_KEY not set" });
  run("extract allows public fc DNS before key", ["extract", "https://fcbarcelona.com/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "TAVILY_API_KEY not set" });
  run("extract allows IPv4-mapped public DNS before key", ["extract", "http://[::ffff:8.8.8.8]/", "--no-cache", "--no-log"], { expectCode: 1, stderrIncludes: "TAVILY_API_KEY not set" });
  run("mock hook inert without selftest gate", ["search", "mock query", "--no-cache", "--no-log"], {
    env: { TAVILY_PRO_MOCK_JSON: mockSearch },
    expectCode: 1,
    stderrIncludes: "TAVILY_API_KEY not set",
    stderrExcludes: ["MOCK TRANSPORT ACTIVE"],
  });
  run("mock search marked without corrupting JSON", ["search", "mock query", "--no-cache", "--no-log", "--json", "--timeout-ms", "1000"], {
    env: { TAVILY_API_KEY: "dummy-pro-test-key", TAVILY_PRO_SELFTEST: "1", TAVILY_PRO_MOCK_JSON: mockSearch },
    stdoutIncludes: "Mock Result", stdoutExcludes: ["MOCK TRANSPORT ACTIVE"], stderrIncludes: "MOCK TRANSPORT ACTIVE", jsonOutput: true,
  });
  run("mock extract no spend", ["extract", "https://example.com/", "--no-cache", "--no-log", "--timeout-ms", "1000"], {
    env: { TAVILY_API_KEY: "dummy-pro-test-key", TAVILY_PRO_SELFTEST: "1", TAVILY_PRO_MOCK_JSON: mockExtract },
    stdoutIncludes: "mock extracted content", stderrIncludes: "MOCK TRANSPORT ACTIVE", stdoutExcludes: ["MOCK TRANSPORT ACTIVE"],
  });

  const dummy = 'dummy-pro-test-key';
  function probe(name, args, fixture, opts = {}) {
    run(name, args, { ...opts, nodeArgs: ['--import', pathToFileURL(stub).href], env: { TAVILY_API_KEY: dummy, PRO_TEST_FIXTURE: JSON.stringify(fixture), ...opts.env } });
  }
  for (const kind of ['search', 'extract']) {
    const body=kind==='search'?{query:'cached null regression',topic:'general',search_depth:'basic',max_results:5,include_answer:true,include_raw_content:false,include_images:false}:{urls:['https://example.com/cached-null'],extract_depth:'basic',include_images:false};
    const args=kind==='search'?['search','cached null regression','--no-log','--json']:['extract','https://example.com/cached-null','--no-log','--json'];
    const entry=join(cacheRoot,cacheKey(kind,body)+'.json');
    for (const invalid of ['null','false','0','[]','{}']) {
      writeFileSync(entry,invalid);
      probe('cached invalid shape refuses without fetch '+kind+' '+invalid,args,{calls:0},{expectCode:1,stderrIncludes:'invalid '+kind+' response shape'});
      if(readFileSync(entry,'utf8')!==invalid){failed=true;console.error('FAIL invalid cache unchanged '+kind);}else console.log('PASS invalid cache unchanged '+kind+' '+invalid);
    }
    writeFileSync(entry,'{bad json');
    probe('malformed JSON still refetches '+kind,args,{text:kind==='search'?mockSearch:mockExtract,calls:1},{stderrIncludes:'cache read failed: invalid JSON',jsonOutput:true});
    rmSync(entry);
    probe('absent cache still fetches '+kind,args,{text:kind==='search'?mockSearch:mockExtract,calls:1},{jsonOutput:true});
    rmSync(entry);
  }
  for (const kind of ['search', 'extract']) {
    const args = kind === 'search' ? ['search', 'body failure regression'] : ['extract', 'https://example.com/'];
    for (const status of [401, 432]) {
      for (const mode of ['bodyError', 'neverBody']) {
        probe(kind + ' retains HTTP ' + status + ' on ' + mode,
          [...args, '--no-cache', '--no-log', '--timeout-ms', '10'],
          {status, [mode]: true, calls: 1},
          {expectCode: 1, stderrIncludes: 'HTTP ' + status, stderrExcludes: ['HTTP 0', 'synthetic body read failure']});
      }
    }
  }
  for (const kind of ['search','extract']) {
    const args=kind==='search'?['search','mock isolation query','--json']:['extract','https://example.com/mock-isolation','--json'];
    const body=kind==='search'?{query:'mock isolation query',topic:'general',search_depth:'basic',max_results:5,include_answer:true,include_raw_content:false,include_images:false}:{urls:['https://example.com/mock-isolation'],extract_depth:'basic',include_images:false};
    const entry=join(cacheRoot,cacheKey(kind,body)+'.json');
    const prior=existsSync(usageLog)?readFileSync(usageLog,'utf8'):'';
    const mock=kind==='search'?JSON.stringify({results:[{title:'MOCK-ONLY',url:'https://example.com/',content:'fixture'}]}):JSON.stringify({results:[{url:'https://example.com/mock-isolation',raw_content:'MOCK-ONLY'}],failed_results:[]});
    const ordinary=kind==='search'?JSON.stringify({results:[{title:'ORDINARY-STUB',url:'https://example.com/',content:'fixture'}]}):JSON.stringify({results:[{url:'https://example.com/mock-isolation',raw_content:'ORDINARY-STUB'}],failed_results:[]});
    run('mock '+kind+' JSON disclosure without cache or credits',args,{env:{TAVILY_API_KEY:dummy,TAVILY_PRO_SELFTEST:'1',TAVILY_PRO_MOCK_JSON:mock},stdoutIncludes:'MOCK-ONLY',stderrIncludes:'MOCK TRANSPORT ACTIVE',jsonOutput:true});
    if(existsSync(entry)||(existsSync(usageLog)?readFileSync(usageLog,'utf8'):'')!==prior){failed=true;console.error('FAIL mock '+kind+' persisted cache or usage');}else console.log('PASS mock '+kind+' no cache and no estimated credit');
    probe('ordinary '+kind+' after mock uses transport',args,{text:ordinary},{stdoutIncludes:'ORDINARY-STUB',stdoutExcludes:['MOCK-ONLY'],stderrExcludes:['MOCK TRANSPORT ACTIVE'],jsonOutput:true});
    if(!existsSync(entry)||!readFileSync(entry,'utf8').includes('ORDINARY-STUB')){failed=true;console.error('FAIL ordinary '+kind+' cache persistence');}else console.log('PASS ordinary '+kind+' cache persistence');
  }
  const sq = ['search','safety query','--no-cache','--no-log','--no-retry'];
  const eq = ['extract','https://example.com/','--no-cache','--no-log','--no-retry'];
  probe('real transport has no mock marker', sq, {text:mockSearch}, {stdoutIncludes:'Mock Result',stderrExcludes:['MOCK TRANSPORT ACTIVE']});
  probe('mock JSON inert without gate on real transport', sq, {text:mockSearch}, {env:{TAVILY_PRO_MOCK_JSON:mockExtract},stdoutIncludes:'Mock Result',stderrExcludes:['MOCK TRANSPORT ACTIVE']});
  const ttlCases = [
    {kind:'search',body:{query:'ttl zero future search',topic:'general',search_depth:'basic',max_results:5,include_answer:true,include_raw_content:false,include_images:false},args:['search','ttl zero future search','--ttl','0','--no-log','--json'],fresh:mockSearch,old:JSON.stringify({results:[{title:'OLD CACHE',url:'https://example.com/',content:'old'}]})},
    {kind:'extract',body:{urls:['https://example.com/'],extract_depth:'basic',include_images:false},args:['extract','https://example.com/','--ttl','0','--no-log','--json'],fresh:mockExtract,old:JSON.stringify({results:[{url:'https://example.com/',raw_content:'OLD CACHE'}],failed_results:[]})},
  ];
  for (const c of ttlCases) {
    const p=join(cacheRoot,cacheKey(c.kind,c.body)+'.json');
    writeFileSync(p,c.old);
    const future=new Date(Date.now()+3600_000);utimesSync(p,future,future);
    probe('ttl zero bypasses future cache '+c.kind,c.args,{text:c.fresh,calls:1},{stdoutExcludes:['OLD CACHE','MOCK TRANSPORT ACTIVE'],stderrExcludes:['MOCK TRANSPORT ACTIVE'],jsonOutput:true});
    if (readFileSync(p,'utf8').includes('OLD CACHE')) {failed=true;console.error('FAIL ttl zero fresh cache write '+c.kind);} else console.log('PASS ttl zero fresh cache write '+c.kind);
  }
  for (const args of [sq,eq]) {
    for (const status of [301,302,303,307,308]) probe('redirect refused '+args[0]+status,args,{status,text:dummy},{expectCode:1,stderrIncludes:'redirect refused',stderrExcludes:[dummy,'body must not']});
    for (const text of ['null','[]','{}','{"results":null}','{"results":[null]}','{"results":[[]]}','not-json']) probe('malformed payload '+args[0]+text,args,{text},{expectCode:1,stderrIncludes:'invalid'});
    probe('empty results '+args[0],args,{text:'{"results":[]}'},{stdoutIncludes:args[0]==='search'?'Results:':'Extract:'});
    probe('HTTP error redaction '+args[0],args,{status:401,text:'{"detail":"'+dummy+'\\u001b[31m"}',header:dummy},{expectCode:1,stderrIncludes:'[redacted]',stderrExcludes:[dummy,'\x1b']});
    probe('network redaction '+args[0],args,{networkError:dummy},{expectCode:1,stderrIncludes:'[redacted]',stderrExcludes:[dummy]});
    probe('body timeout '+args[0],[...args,'--timeout-ms','15'],{neverBody:true},{expectCode:1,stderrIncludes:'body aborted'});
  }
  probe('429 retry preserves request',sq.filter(a=>a!=='--no-retry'),{retry:true,calls:2,text:mockSearch},{stdoutIncludes:'Mock Result'});
  probe('429 Retry-After capped at 5s without delay',sq.filter(a=>a!=='--no-retry'),{retry:true,retryAfter:'999999999',waitMs:5000,calls:2,text:mockSearch},{stdoutIncludes:'Mock Result'});
  probe('no retry on 429',sq,{status:429,text:'rate limit'},{expectCode:1,stderrIncludes:'HTTP 429'});
  // Same received 429 contract across readable, failed and timed-out response bodies.
  for (const kind of ['search', 'extract']) {
    const args = kind === 'search' ? ['search', '429 body regression'] : ['extract', 'https://example.com/'];
    for (const mode of ['readable', 'bodyError', 'neverBody']) {
      const bodyMode = mode === 'readable' ? {} : {[mode]: true};
      for (const noRetry of [false, true]) {
        const before = existsSync(usageLog) ? readFileSync(usageLog, 'utf8') : '';
        probe(kind+' 429 '+mode+' noRetry='+noRetry,
          [...args, '--no-cache', '--timeout-ms', '10', ...(noRetry ? ['--no-retry'] : [])],
          {status:429, header:'5', text:'rate limit', ...bodyMode, calls:noRetry?1:3, retryWaits:noRetry?[]:[5000,5000]},
          {expectCode:1, stderrIncludes:'HTTP 429', stderrExcludes:['HTTP 0', 'network error', 'synthetic body read failure']});
        const after = readFileSync(usageLog, 'utf8');
        const added = after.slice(before.length).trim().split('\n').filter(Boolean).map(line => JSON.parse(line));
        if (!after.startsWith(before) || added.length !== 1 || String(added[0]?.error) !== '429') {
          failed=true; console.error('FAIL '+kind+' 429 usage accounting '+mode+' noRetry='+noRetry);
        } else console.log('PASS '+kind+' 429 usage accounting '+mode+' noRetry='+noRetry);
      }
      probe(kind+' recovers after 429 '+mode,
        [...args, '--no-cache', '--no-log', '--timeout-ms', '10'],
        {retry:true, retryAfter:'5', ...bodyMode, failFirstBodyOnly:true, calls:2, retryWaits:[5000], text:kind==='search'?mockSearch:mockExtract},
        {stdoutIncludes:kind==='search'?'Mock Result':'mock extracted content', stderrExcludes:['HTTP 0']});
    }
  }
  const errorsBefore = (existsSync(usageLog) ? readFileSync(usageLog, 'utf8') : '').split('\n').filter(Boolean).map(line => JSON.parse(line)).filter(row => row.error).length;
  for (const kind of ['search','extract']) {
    const args = kind === 'search' ? ['search','network stats regression','--no-cache','--no-retry'] : ['extract','https://example.com/','--no-cache','--no-retry'];
    probe('network error logged '+kind,args,{networkError:'offline fixture'}, {expectCode:1,stderrIncludes:'network error'});
  }
  run('status-zero network failures counted in stats', ['stats','--json'], {stdoutIncludes:'"errors": '+(errorsBefore+2)});
  probe('partial extract supported',eq,{text:'{"results":[],"failed_results":[{"url":"https://example.com/","error":"unavailable"}]}'},{stdoutIncludes:'unavailable'});
  probe('malformed failed results refused',eq,{text:'{"results":[],"failed_results":{}}'},{expectCode:1,stderrIncludes:'invalid extract response shape'});
  for (const url of ['https://exa\tmple.com/', ' https://example.com/', 'https://example.com/\n']) {
    probe('extract rejects raw whitespace/control '+JSON.stringify(url), ['extract',url,'--no-cache','--no-log'], {calls:0}, {expectCode:1,stderrIncludes:'invalid URL'});
  }
  const echo = JSON.stringify({results:[{url:'https://example.com/',title:dummy,content:dummy}],answer:dummy,[dummy]:dummy});
  probe('JSON exact-key redaction', [...sq,'--json'],{text:echo},{stdoutIncludes:'[redacted]',stdoutExcludes:[dummy]});
  probe('human query/response redaction', ['search',dummy,'--no-cache','--no-log'],{text:echo},{stdoutIncludes:'[redacted]',stdoutExcludes:[dummy]});
  probe('filter last value wins', [...sq,'--include','old.example','--include','new.example'],{text:mockSearch,body:{include_domains:['new.example']}},{stdoutIncludes:'Mock Result'});
  probe('empty filter removes scoping', [...sq,'--include','old.example','--include',',,'],{text:mockSearch,absent:['include_domains']},{stdoutIncludes:'Mock Result'});
  probe('whole argv query intact', ['search','literal $(text) ; --json','--no-cache','--no-log'],{text:mockSearch,body:{query:'literal $(text) ; --json'}},{stdoutIncludes:'Mock Result'});
  run('whole flag query conflicts', ['search','--json','--no-cache','--no-log'],{expectCode:1,stderrIncludes:'search needs a query'});
  for(const days of ['0','366','1.5']) run('reject search days '+days,[...sq,'--days',days],{expectCode:1,stderrIncludes:'--days must be 1-365'});
  probe('news day boundary', [...sq,'--topic','news','--days','365'],{text:mockSearch,body:{days:365}},{stdoutIncludes:'Mock Result'});
  for(const key of ['dummy-\nkey','dummy-\u00e9']) probe('invalid key characters',sq,{calls:0},{env:{TAVILY_API_KEY:key},expectCode:1,stderrIncludes:'printable ASCII'});
  const cacheQuery = 'cache redaction safety';
  const redactionBody = {query:cacheQuery,topic:'general',search_depth:'basic',max_results:5,include_answer:true,include_raw_content:false,include_images:false};
  const entry = join(cacheRoot,cacheKey('search',redactionBody)+'.json');
  probe('fresh cache redaction',['search',cacheQuery,'--no-log','--json'],{text:echo},{stdoutExcludes:[dummy],stdoutIncludes:'[redacted]'});
  if(readFileSync(entry,'utf8').includes(dummy)){failed=true;console.error('FAIL cache persisted exact key');}else console.log('PASS cache persisted redaction');
  writeFileSync(entry,echo);
  probe('old cache sanitized before output',['search',cacheQuery,'--no-log','--json'],{calls:0},{stdoutExcludes:[dummy],stdoutIncludes:'[redacted]'});
  writeFileSync(entry,'{"results":{}}');
  probe('malformed cache fails closed',['search',cacheQuery,'--no-log'],{calls:0},{expectCode:1,stderrIncludes:'invalid search response shape'});
  for (const kind of ['search','extract']) {
    const priorLines=(existsSync(usageLog)?readFileSync(usageLog,'utf8'):'').trim().split('\n').filter(Boolean);
    const args=kind==='search' ? ['search','bad success accounting','--no-cache','--no-retry'] : ['extract','https://example.com/','--no-cache','--no-retry'];
    probe('malformed success logged as error '+kind,args,{text:'{}'},{expectCode:1,stderrIncludes:'invalid '+kind+' response shape'});
    const afterLines=readFileSync(usageLog,'utf8').trim().split('\n').filter(Boolean);
    const row=JSON.parse(afterLines.at(-1));
    if(afterLines.length!==priorLines.length+1 || row.kind!==kind || row.cached!==false || row.credits!==0 || row.error!=='invalid response shape') {
      failed=true;console.error('FAIL malformed success zero-estimate accounting '+kind);
    } else console.log('PASS malformed success zero-estimate accounting '+kind);
  }


  // Malformed usage records must neither affect totals nor echo stored fields.
  const statsHome=join(tempHome,'typed-stats-home');
  const statsBase=join(statsHome,'.openclaw','cache','tavily-search-pro-native-node');
  mkdirSync(statsBase,{recursive:true});
  const validRow={ts:Date.now(),kind:'search',cached:false,credits:2,depth:'advanced'};
  const invalidRows=[null,{},[],{...validRow,credits:'STORED_TEXT_MARKER'}, {...validRow,ts:'yesterday'}, {...validRow,ts:null}, {...validRow,ts:-1}, {...validRow,kind:'other'}, {...validRow,cached:'yes'}, {...validRow,credits:-1}, {...validRow,credits:1e308}, {...validRow,error:{}}, {...validRow,urls:[42]}];
  writeFileSync(join(statsBase,'usage.log'),[validRow,...invalidRows].map(JSON.stringify).join('\n')+'\n');
  const statsEnv={HOME:statsHome,USERPROFILE:statsHome};
  run('typed stats JSON excludes malformed records',['stats','--json'],{env:statsEnv,stdoutIncludes:'"total_calls": 1',stdoutExcludes:['STORED_TEXT_MARKER'],jsonOutput:true});
  run('typed stats JSON numeric credits',['stats','--json'],{env:statsEnv,stdoutIncludes:'"credits_used": 2',jsonOutput:true});
  run('typed stats human excludes malformed records',['stats'],{env:statsEnv,stdoutIncludes:'Estimated credits used: 2',stdoutExcludes:['STORED_TEXT_MARKER']});
  for(const kind of ['search','extract']) {
    const body=kind==='search'?{query:'typed result regression',topic:'general',search_depth:'basic',max_results:5,include_answer:true,include_raw_content:false,include_images:false}:{urls:['https://example.com/typed'],extract_depth:'basic',include_images:false};
    const args=kind==='search'?['search',body.query]:['extract',...body.urls];
    const p=join(cacheRoot,cacheKey(kind,body)+'.json');
    const badItems=[{}, {url:42}, {url:''}, {url:'  '}, {url:'https://example.com/',content:{}}, {url:'https://example.com/',raw_content:42}, {url:'https://example.com/',title:[]}, {url:'https://example.com/',score:'high'}];
    for(const [i,item]of badItems.entries()) {
      const text=JSON.stringify({results:[item]});
      probe('typed fresh result '+kind+i,[...args,'--no-cache','--no-log'],{text},{expectCode:1,stderrIncludes:'invalid '+kind+' response shape'});
      writeFileSync(p,text);
      probe('typed cached result '+kind+i,[...args,'--no-log'],{calls:0},{expectCode:1,stderrIncludes:'invalid '+kind+' response shape'});
    }
    const good=JSON.stringify({results:[{url:'https://example.com/',content:'',raw_content:null}]});
    writeFileSync(p,good);
    probe('minimal optional fields cached '+kind,[...args,'--no-log','--json'],{calls:0},{jsonOutput:true,stdoutIncludes:'https://example.com/'});
    probe('minimal optional fields fresh '+kind,[...args,'--no-cache','--no-log','--json'],{text:good},{jsonOutput:true});
    const future=new Date(Date.now()+3600_000);utimesSync(p,future,future);
    probe('positive TTL misses future cache '+kind,[...args,'--no-log','--json'],{calls:1,text:'{"results":[]}'},{jsonOutput:true,stdoutExcludes:['https://example.com/']});
  }
  for(const bad of [{url:42,error:'bad'},{url:'https://example.com/',error:{}}]) probe('typed failed extract record '+JSON.stringify(bad),eq,{text:JSON.stringify({results:[],failed_results:[bad]})},{expectCode:1,stderrIncludes:'invalid extract response shape'});


  // Optional fields remain optional, but malformed consumed values fail on both paths.
  for(const kind of ['search','extract']) {
    const body=kind==='search'?{query:'optional field regression',topic:'general',search_depth:'basic',max_results:5,include_answer:true,include_raw_content:false,include_images:false}:{urls:['https://example.com/optional'],extract_depth:'basic',include_images:false};
    const args=kind==='search'?['search',body.query]:['extract',...body.urls];
    const p=join(cacheRoot,cacheKey(kind,body)+'.json');
    const bad=[{results:[{url:'https://example.com/',published_date:{x:1}}]}, {results:[],answer:{}}, {results:[],response_time:'fast'}];
    if(kind==='extract')bad.push({results:[],failed_results:[{url:42}]},{results:[],failed_results:[{error:42}]});
    const good=[{results:[]},{results:[{url:'https://example.com/',published_date:null}],answer:null,response_time:null},{results:[{url:'https://example.com/',published_date:'2026-12-12'}],answer:'A',response_time:0.2}];
    if(kind==='extract')for(const failure of [{},{url:'https://example.com/'},{error:'unavailable'},{url:null,error:null},{url:'',error:''}])good.push({results:[{url:'https://example.com/',raw_content:'usable'}],failed_results:[failure]});
    for(const [label,payloads,code]of [['bad',bad,1],['good',good,0]])for(const [i,value]of payloads.entries()) {
      const text=JSON.stringify(value),expect=code?{expectCode:1,stderrIncludes:'invalid '+kind+' response shape'}:{jsonOutput:true};
      probe('optional fresh '+kind+label+i,[...args,'--no-cache','--no-log','--json'],{text},expect);
      writeFileSync(p,text);
      probe('optional cached '+kind+label+i,[...args,'--no-log','--json'],{calls:0},expect);
    }
    if(kind==='extract') {
      const text=JSON.stringify({results:[],failed_results:[{}]});
      probe('partial failure human fallback fresh',[...args,'--no-cache','--no-log'],{text},{stdoutIncludes:'(unknown) :: unknown error'});
      writeFileSync(p,text);
      probe('partial failure human fallback cached',[...args,'--no-log'],{calls:0},{stdoutIncludes:'(unknown) :: unknown error'});
    }
  }

  // Real local hardlinks only, all beneath a disposable home; transport is stubbed.
  const hardHome = join(tempHome, "hardlink-home");
  const hardBase = join(hardHome, ".openclaw", "cache", "tavily-search-pro-native-node");
  const hardCache = join(hardBase, "cache");
  mkdirSync(hardCache, { recursive: true });
  const hardEntry = join(hardCache, cacheKey("search", cacheBody) + ".json");
  const hardLog = join(hardBase, "usage.log");
  const hardEnv = { HOME: hardHome, USERPROFILE: hardHome, TAVILY_API_KEY: "dummy-pro-test-key", PRO_TEST_FIXTURE: JSON.stringify({text: mockSearch}) };
  const hardNode = ['--import', pathToFileURL(stub).href];
  run("single-link cache and log fresh writes", ["search", "mock query", "--json"], {env:hardEnv, nodeArgs:hardNode, jsonOutput:true});
  run("single-link cache hit without transport", ["search", "mock query", "--json"], {env:{...hardEnv, PRO_TEST_FIXTURE:JSON.stringify({calls:0})}, nodeArgs:hardNode, jsonOutput:true});
  run("single-link usage stats read", ["stats", "--json"], {env:hardEnv, jsonOutput:true, stdoutIncludes:'"total_calls": 2'});
  const raceHook = join(tempHome, "hardlink-open-hook.mjs");
  writeFileSync(raceHook, `import fs from 'node:fs'; import {syncBuiltinESMExports} from 'node:module';
const original = fs.openSync; let linked = false;
fs.openSync = function(p, flags, ...rest) {
  if (!linked && String(p) === process.env.PRO_LINK_TARGET && !(flags & fs.constants.O_EXCL)) {
    fs.linkSync(p, process.env.PRO_LINK_ALIAS); linked = true;
  }
  return original.call(this,p,flags,...rest);
}; syncBuiltinESMExports();
process.on('exit',()=>{if(!linked)process.exitCode=97;});\n`);
  const hardCanary = join(hardHome, "canary.json");
  let hardlinkProbed = false;
  try {
    // Probe link support before treating skips as an environmental limitation.
    writeFileSync(hardCanary, "probe");
    const probe = join(hardHome,"probe-link");linkSync(hardCanary,probe);rmSync(probe);
    hardlinkProbed = true;
    for (const [kind,target] of [["cache",hardEntry],["log",hardLog]]) {
      const original = readFileSync(target);
      rmSync(hardCanary, {force:true});linkSync(target,hardCanary);
      const args = ["search", "mock query", "--ttl", "0", "--json", ...(kind === "cache" ? ["--no-log"] : ["--no-cache"])];
      run(`hardlink ${kind} write refused`, args, {env:hardEnv,nodeArgs:hardNode,jsonOutput:true,stderrIncludes:"not a single-link file"});
      if (!readFileSync(hardCanary).equals(original)) { failed=true;console.error(`FAIL hardlink ${kind} canary preserved`); }
      else console.log(`PASS hardlink ${kind} canary preserved`);
      if (kind === "cache") {
        const ordinaryEntry=join(hardCache,'00000000000000000000000000000000.json');
        writeFileSync(ordinaryEntry,'ordinary cache canary');
        run("hardlink clear preflight refuses mixed entries",["cache","clear","--confirm-cache-clear"],{env:hardEnv,expectCode:1,stderrIncludes:"not a single-link file"});
        if(!existsSync(ordinaryEntry)||readFileSync(ordinaryEntry,'utf8')!=='ordinary cache canary'||!existsSync(target)||!readFileSync(target).equals(original)||!readFileSync(hardCanary).equals(original)){failed=true;console.error("FAIL hardlink clear zero deletions");}else console.log("PASS hardlink clear zero deletions");
        rmSync(ordinaryEntry);

        run("hardlink cache read skipped", ["search","mock query","--no-log","--json"], {env:hardEnv,nodeArgs:hardNode,jsonOutput:true,stderrIncludes:"refusing cache read: target is not a single-link file"});
        run("hardlink cache info refused", ["cache","info","--json"], {env:hardEnv,expectCode:1,stderrIncludes:"not a single-link file"});
      } else run("hardlink usage stats refused", ["stats","--json"], {env:hardEnv,expectCode:1,stderrIncludes:"not a single-link file"});
      rmSync(hardCanary);
      run(`hardlink ${kind} added during open refused`,args,{env:{...hardEnv,PRO_LINK_TARGET:target,PRO_LINK_ALIAS:hardCanary},nodeArgs:[...hardNode,'--import',pathToFileURL(raceHook).href],jsonOutput:true,stderrIncludes:"opened target is not a single-link file"});
      if (!readFileSync(hardCanary).equals(original)) { failed=true;console.error(`FAIL opened hardlink ${kind} canary preserved`); }
      else console.log(`PASS opened hardlink ${kind} canary preserved`);
      rmSync(hardCanary);
    }
  } catch(e) {
    if (!hardlinkProbed && ["EPERM","EACCES","ENOTSUP","EOPNOTSUPP","EXDEV"].includes(e?.code)) console.log(`SKIP hardlink regressions: ${e.code}`);
    else throw e;
  }
} finally {
  rmSync(tempHome, { recursive: true, force: true });
}

const summary = `tavily-search-pro-native-node self-test: ${failed || totals.fail ? "FAIL" : "PASS"} (pass=${totals.pass}, fail=${totals.fail}, skip=${totals.skip})`;
if (failed || totals.fail) { originalError(summary); process.exit(1); }
originalLog(summary);
