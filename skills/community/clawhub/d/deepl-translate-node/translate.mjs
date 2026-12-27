#!/usr/bin/env node
// See SKILL.md for credentials, CLI examples and offline translation checks.
const host = (process.env.DEEPL_API_HOST || "api-free.deepl.com").toLowerCase();

function fail(msg) {
  // stderr, not stdout: stdout carries the translation and nothing else, so a caller doing
  // `t=$(node translate.mjs ...)` cannot end up with "ERROR: ..." as the translated text.
  const key = process.env.DEEPL_API_KEY?.trim();
  console.error("ERROR: " + (key ? msg.replaceAll(key, "[redacted]") : msg));
  process.exitCode = 1;
}

const VALUE_FLAGS = new Set([
  "--text", "-t", "--target", "--target-lang", "--source", "--source-lang", "--glossary",
]);
const FLAG_LIST = "--text/-t, --target/--target-lang, --source/--source-lang, --glossary";

// Every flag takes a value, so anything unrecognised is a mistake worth naming. Dropping it
// quietly turned a typo into "No text provided." — an error message pointing somewhere else.
function parseArgs(argv) {
  const opt = {};
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    const equals = arg.startsWith("-") ? arg.indexOf("=") : -1;
    const flag = equals < 0 ? arg : arg.slice(0, equals);
    if (!VALUE_FLAGS.has(flag)) {
      fail(flag.startsWith("-") ? `unknown option ${flag} (flags: ${FLAG_LIST})` : `unexpected argument "${flag}"`);
      return null;
    }
    const value = equals < 0 ? argv[++i] : arg.slice(equals + 1);
    if (value === undefined || (equals < 0 && /^(?:--|-t(?:=|$))/.test(value))) {
      fail(`${flag} needs a value`);
      return null;
    }
    if (flag === "--text" || flag === "-t") opt.text = value;
    else if (flag.startsWith("--target")) opt.target = value;
    else if (flag.startsWith("--source")) opt.source = value;
    else opt.glossary = value;
  }
  return opt;
}

async function main() {
  const opt = parseArgs(process.argv.slice(2));
  if (!opt) return;

  const key = process.env.DEEPL_API_KEY;
  if (!key || !key.trim()) {
    return fail('DEEPL_API_KEY is not set. Set it first, e.g.  export DEEPL_API_KEY="your-key"  (PowerShell: $env:DEEPL_API_KEY="your-key"; persistent on Windows: setx DEEPL_API_KEY "your-key").');
  }
  if (!opt.target?.trim()) return fail("--target <lang> is required (e.g. ZH, EN-US, JA).");
  if (opt.source !== undefined && !opt.source.trim()) return fail("--source needs a language code, or omit it for auto-detection.");
  if (!opt.text?.trim()) return fail('No text provided. Use --text "..." (the whole string, newlines allowed).');

  if (!["api-free.deepl.com", "api.deepl.com"].includes(host))
    return fail("Use a bare DEEPL_API_HOST of api-free.deepl.com or api.deepl.com.");

  const body = { text: [opt.text], target_lang: opt.target.trim() };
  if (opt.source) body.source_lang = opt.source.trim();

  let resp;
  try {
    resp = await fetch("https://" + host + "/v2/translate", {
      redirect: "error",
      method: "POST",
      headers: { Authorization: "DeepL-Auth-Key " + key, "Content-Type": "application/json" },
      body: JSON.stringify(body),
      // fetch has no default timeout: a connection that is accepted and then never answered
      // (a throttled or blackholed endpoint, a captive portal, a stalled proxy) leaves this
      // hanging forever with no output and no exit — the caller waits until it is killed.
      signal: AbortSignal.timeout(60_000),
    });
  } catch (e) {
    if (e.name === "TimeoutError")
      return fail("DeepL did not respond within 60s. The endpoint may be unreachable or throttled from this network; check connectivity (and DEEPL_API_HOST if you are on Pro).");
    return fail("DeepL request failed: " + e.message);
  }

  if (!resp.ok) {
    if (resp.status === 403) return fail("403 Forbidden — bad or missing DEEPL_API_KEY, or the key lacks the permission scope for this endpoint.");
    if (resp.status === 456) return fail("456 — DeepL usage limit reached (character quota for the billing period, a Cost Control or key-level limit, or the number of glossaries the plan allows). Read the details from the DeepL console.");
    // The reason lives in the body, not the status: a bad language code answers 400 with
    // {"message":"Bad request. Reason: Value for 'target_lang' not supported."} Truncating
    // keeps a stray HTML error page from burying the ERROR: line.
    const detail = await resp.text().catch(() => "");
    const trimmed = detail.replaceAll(key.trim(), "[redacted]").trim().slice(0, 300);
    return fail("DeepL request failed: HTTP " + resp.status + (trimmed ? " — " + trimmed : ""));
  }

  let data;
  try {
    data = await resp.json();
  } catch (e) {
    // A body that starts and then stalls trips the same AbortSignal as a connection that
    // never answers, but surfaces here rather than at the fetch. Name it for what it is
    // instead of blaming DeepL's JSON.
    if (e.name === "TimeoutError" || /aborted|timeout/i.test(e.message))
      return fail("DeepL started replying but the response never finished within 60s. Treat it as a network problem, not a bad key or bad input.");
    return fail("Invalid JSON from DeepL: " + e.message);
  }
  const translations = data?.translations;
  let result = Array.isArray(translations) && translations.length === 1
    ? translations[0]?.text
    : undefined;
  if (typeof result !== "string" || !result.trim()) return fail("DeepL returned no translation.");

  // Optional exact-match glossary post-processing (replace ALL occurrences).
  if (opt.glossary) {
    for (const pair of opt.glossary.split(";")) {
      if (!pair.trim()) continue;
      const m = pair.match(/^(.*?)=(.*)$/);
      if (!m) {
        // stderr keeps stdout pure, and saying so beats a pair that quietly does nothing —
        // `term:translation` is an easy typo and the output still looks like a translation.
        console.error('WARNING: glossary pair has no "=" and was skipped.');
        continue;
      }
      const from = m[1].trim();
      const to = m[2].trim();
      if (from) result = result.replaceAll(from, () => to);
    }
  }

  if (!result.trim()) return fail("Glossary replacements removed the entire translation.");
  process.stdout.write(result.endsWith("\n") ? result : result + "\n");
}

main();
