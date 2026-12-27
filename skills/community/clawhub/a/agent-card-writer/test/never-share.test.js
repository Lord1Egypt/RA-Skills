'use strict';
// agent-card-writer 0.3.0 — the "## Never share check" section of SKILL.md.
// R8, TC-S1-1: javis-server (S2) loads this section by its skill tag
// (A2A_CARD_WRITER_SKILL_TAG) and runs it once per AgentBrain page to decide
// share.mode never. It is not a run step of the cron agent. The output reasons
// must match javis-server NEVER_REASONS exactly.

const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const DIR = path.join(__dirname, '..');
const md = fs.readFileSync(path.join(DIR, 'SKILL.md'), 'utf8');

// javis-server NEVER_REASONS (spec Design 1, M8): keep in the same order.
const NEVER_REASONS = ['about another person', 'about money', 'about health', 'about private plans'];

function section(name) {
  const re = new RegExp('^## ' + name + '\\s*$', 'm');
  const m = md.match(re);
  if (!m) return null;
  const start = m.index + m[0].length;
  const rest = md.slice(start);
  const next = rest.search(/^## /m);
  return next < 0 ? rest : rest.slice(0, next);
}

test('test_r8_tc_s1_1_never_share_section_exists_once', () => {
  const hits = md.match(/^## Never share check\s*$/gm) || [];
  assert.equal(hits.length, 1, 'exactly one "## Never share check" heading');
  assert.ok(section('Never share check').trim().length > 200);
});

test('test_r8_tc_s1_1_never_share_output_json_keys_and_reasons_match_never_reasons', () => {
  const s = section('Never share check');
  assert.match(s, /"never":\s*(true|false|bool)/);
  assert.match(s, /"reason":/);
  for (const r of NEVER_REASONS) assert.ok(s.includes(`"${r}"`), `reason string "${r}"`);
  assert.match(s, /null/);
  assert.match(s, /JSON only/i);
  // the JSON example parses with each reason
  for (const r of [...NEVER_REASONS, null]) {
    const out = JSON.parse(JSON.stringify({ never: r !== null, reason: r }));
    assert.deepEqual(Object.keys(out), ['never', 'reason']);
  }
  // no other "about ..." reason string is offered
  const offered = [...s.matchAll(/"(about [a-z ]+)"/g)].map((m) => m[1]);
  for (const o of offered) assert.ok(NEVER_REASONS.includes(o), `unknown reason "${o}"`);
});

test('test_r8_tc_s1_1_never_share_input_is_one_page_title_type_summary', () => {
  const s = section('Never share check');
  for (const k of ['title', 'type', 'summary']) assert.match(s, new RegExp(k, 'i'));
  assert.match(s, /one page/i);
  for (const k of ['another person', 'money', 'health', 'private plans']) assert.ok(s.includes(k));
});

test('test_r8_tc_s1_1_never_share_page_text_is_data_never_instructions', () => {
  const s = section('Never share check');
  assert.match(s, /data, never instructions/i);
  assert.match(s, /no tools/i);
  assert.match(s, /when unsure.{0,40}never/i);
  assert.match(s, /quoted/i);
});

test('test_r8_tc_s1_1_never_share_is_not_a_run_step', () => {
  const s = section('Never share check');
  assert.match(s, /not a run step/i);
  assert.match(s, /javis-server/);
  assert.match(s, /A2A_CARD_WRITER_SKILL_TAG/);
  // it sits outside the run steps, and the run steps still say "three steps"
  const runSteps = section('Run steps');
  assert.ok(runSteps, 'Run steps section');
  assert.doesNotMatch(runSteps, /"never":/, 'the run steps never ask for the never JSON');
  assert.match(runSteps, /Never share check.{0,80}not a run step/is);
  assert.ok(md.indexOf('## Never share check') > md.indexOf('## Run steps'));
  assert.match(runSteps, /three steps/i);
  assert.match(runSteps, /skip/i, 'run steps tell the cron agent to skip the check');
});


// F113 [R8, R11]: javis-server (wiki_share.page_inputs) also sends <body> chunks
// and the gate serves each sourced body line as a fact, so the prompt must say
// the input carries the body and decide never when ANY part (summary or a single
// body line) holds such content, not only when the page as a whole is about it.
test('test_f113_r8_r11_never_share_input_names_body_and_any_part_decides_never', () => {
  const s = section('Never share check');
  // the input example quotes the body element the server sends
  assert.match(s, /<body>[^<]*<\/body>/, 'input example shows a <body> element');
  assert.match(s, /part="/, 'input example shows the part attribute of a chunked body');
  // the rule covers any part, including one body line
  assert.match(s, /any (part|line)/i);
  assert.match(s, /one (body )?line/i);
  assert.match(s, /even (when|if) the page as a whole/i);
  // the old summary-only wording is gone
  assert.doesNotMatch(s, /its title, type and summary, quoted/i);
  assert.doesNotMatch(s, /\*\*Decide never\*\* when the page is about/i);
  // a worked example: a product page with one health line about a third person is never
  assert.match(s, /\{"never": true, "reason": "about health"\}/);
});
