#!/usr/bin/env node
/**
 * agent-card-writer — the two commands the cron run uses (spec Design 1, R1).
 *
 *   node scripts/agent-card-writer.js context
 *       GET /api/a2a-match/skill/context and print a COMPACT JSON (0.2.1; 0.3.0 adds updated):
 *       { enabled, role, total_pages, pages_shown,
 *         pages: [{slug, title, source_count, summary, updated}]  (at most 60, ranked by
 *           source_count desc then updated_at desc; summary clipped to 100 chars),
 *         existing: [{dedup_key, topic, summary, status}], discarded: [...],
 *         limits: {summary_max_chars, max_pages, pages_shown_max, page_summary_max_chars, ...} }
 *
 *   echo '<json>' | node scripts/agent-card-writer.js submit
 *       Read {"topics": [{topic, summary, wiki_pages, notes, source_page_ids, last_updated?}, ...]}
 *       (up to 3, strongest first; the 0.1.0 single-topic object also works) from
 *       stdin, validate every topic, and upsert one pending agent_card_summary row
 *       per topic (dedup_key = topic slug) in ONE POST /api/skill/data. Rows for
 *       topics not resent are kept. Prints the server's counts, or "nothing to
 *       write" for {"topics": []} / {"topic": null}.
 *
 * Errors exit 1 with a one-line message. The token is never printed.
 * Env: OPENCLAW_GATEWAY_TOKEN (required), JAVIS_SERVER_URL (default http://javis-server:8000).
 */
'use strict';

const lib = require('./lib');

const USAGE = [
  'Usage:',
  '  node scripts/agent-card-writer.js context',
  "  echo '<json>' | node scripts/agent-card-writer.js submit",
].join('\n');

async function readStdin() {
  let input = '';
  for await (const chunk of process.stdin) input += chunk;
  return input;
}

function parseJson(raw) {
  const s = String(raw == null ? '' : raw).trim();
  if (!s) throw new Error('submit expects the JSON object on stdin, got empty input.');
  try {
    return JSON.parse(s);
  } catch (_) {
    // The parser message can quote the input; keep only that it was not JSON.
    throw new Error('stdin is not valid JSON.');
  }
}

async function main(argv, io = {}) {
  const out = io.out || ((s) => process.stdout.write(`${s}\n`));
  const cmd = argv[0];
  if (cmd === 'context') {
    const token = lib.requireToken();
    out(lib.formatContext(lib.compactContext(await lib.getContext(token))));
    return 0;
  }
  if (cmd === 'submit') {
    const raw = io.stdin != null ? io.stdin : await readStdin();
    const subs = lib.validateSubmissions(parseJson(raw));
    if (subs.length === 0) {
      out('nothing to write');
      return 0;
    }
    const token = lib.requireToken();
    const counts = await lib.postSkillData(token, lib.buildBodyMany(subs));
    out(JSON.stringify(counts));
    return 0;
  }
  process.stderr.write(`${USAGE}\n`);
  return 2;
}

module.exports = { main, parseJson };

if (require.main === module) {
  main(process.argv.slice(2)).then((code) => {
    process.exitCode = code;
  }).catch((err) => {
    let msg = String((err && err.message) || err).split('\n')[0];
    const token = process.env.OPENCLAW_GATEWAY_TOKEN;
    if (token && token.trim()) msg = msg.split(token.trim()).join('[redacted]');
    process.stderr.write(`agent-card-writer: ${msg}\n`);
    process.exitCode = 1;
  });
}
