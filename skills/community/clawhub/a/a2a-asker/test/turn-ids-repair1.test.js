'use strict';
// a2a-asker — turn ids, phase 5 repair round 1 (a2a-two-way-followups S5
// fix4; R16, TC-S2-2; parent TC-S2-6, TC-S2-7). "## Two-way talk" and
// javis-server's talk_prompt.py (TURN_ID_RULE, SEND_RULES) sit in one
// AGENTS.md, so they must not contradict each other:
// - findings 1, 7, 9: a pure repeat gets no turn back (never an "ok" turn,
//   which would be a new turn with a fresh id);
// - finding 3: a report answered resent true means "send none" only for a
//   turn this run did not report before; a retry of the run's own report
//   goes on and sends its turn.
// Turn-id round 2 (H1): ### Turn ids is now the canonical turn-id text (the
// same words as javis-server's TURN_ID_RULE), so these pins read it; the
// example ids moved to README.md.
// Run: node --test (in this folder).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SKILL_DIR = path.join(__dirname, '..');
const MD = fs.readFileSync(path.join(SKILL_DIR, 'SKILL.md'), 'utf8');
const flat = (s) => s.replace(/\s+/g, ' ');

function section(name) {
  const out = [];
  let on = false;
  for (const line of MD.split('\n')) {
    const m = line.match(/^##\s+(.+?)\s*$/);
    if (m) { on = m[1].toLowerCase() === name.toLowerCase(); continue; }
    if (on) out.push(line);
  }
  return out.join('\n');
}

function part(title) {
  const s = section('Two-way talk');
  const i = s.search(new RegExp('^### ' + title + '\\s*$', 'm'));
  assert.ok(i >= 0, '### ' + title + ' exists');
  const rest = s.slice(i + 4);
  const j = rest.search(/^### /m);
  return j < 0 ? rest : rest.slice(0, j);
}

const TALK = flat(section('Two-way talk'));
const IDS = flat(part('Turn ids'));
const README = fs.readFileSync(path.join(SKILL_DIR, 'README.md'), 'utf8');

test('TC-S2-2 R16 repair1 F1/F7/F9: a pure repeat gets no turn back, never "ok"', () => {
  // H1 (LOW 96): a repeat is known by the report answer resent true, which
  // gets no turn back; the canonical text has no "same id as the turn
  // before" rule.
  assert.match(IDS, /answers resent true means that turn came twice: send no turn back/i);
  assert.ok(!/pure repeat[^.]*gets only/i.test(TALK), 'no "gets only ok" pure-repeat rule');
  assert.ok(!/gets only "ok"/.test(TALK), 'no turn of "ok" for a repeat');
});

test('TC-S2-2 R16 repair1 F3: a retry of the own report that answers resent goes on', () => {
  // H1: the canonical words, said once in ### Turn ids (Reporting no longer
  // repeats them).
  assert.match(IDS, /A peer report that answers resent true means that turn came twice: send no turn back, unless it answered a retry of your own report in this run; then send your turn/i);
});

test('TC-S2-2 R16 repair1: the example ids are examples only', () => {
  // H1: the examples moved to README.md; SKILL.md shows none for the agent to copy.
  assert.match(flat(README), /these two ids are examples only, and the agent never uses them/i);
  assert.equal((TALK.match(/\[turn [^\]<]*\]/g) || []).length, 0, 'no example marker in Two-way talk');
});

const SERVER_DIR = process.env.JAVIS_SERVER_DIR
  || path.join(SKILL_DIR, '..', '..', 'javis-server');
const TALK_PROMPT_PY = path.join(SERVER_DIR, 'app', 'services', 'a2a_match', 'talk_prompt.py');
const HAVE_SERVER = fs.existsSync(TALK_PROMPT_PY)
  && fs.readFileSync(TALK_PROMPT_PY, 'utf8').includes('TURN_ID_RULE');

test('TC-S2-2 R16 repair1: javis-server talk_prompt.py says the same resend rules',
  { skip: HAVE_SERVER ? false : 'javis-server with TURN_ID_RULE not checked out next to ClawSkills' }, () => {
    const prompt = flat(fs.readFileSync(TALK_PROMPT_PY, 'utf8')
      .replace(/"\s*\n\s*"/g, '').replace(/\\n/g, ' ').replace(/\\"/g, '"'));
    // H1: TURN_ID_RULE is the canonical text, so the same words as SKILL.md.
    for (const re of [
      /A peer report that answers resent true means that turn came twice: send no turn back, unless it answered a retry of your own report in this run; then send your turn/i,
      /the turn's words start on the next line/i,
    ]) {
      assert.match(prompt, re, 'talk_prompt.py: ' + re);
    }
    assert.match(TALK, /The turn's words start on the next line/i);
    assert.ok(!/pure repeat gets only/i.test(prompt), 'talk_prompt.py has no "ok" repeat rule');
  });
