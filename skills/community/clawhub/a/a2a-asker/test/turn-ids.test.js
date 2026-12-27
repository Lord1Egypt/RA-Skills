'use strict';
// a2a-asker — turn ids (a2a-two-way-followups S5 fix4 redesign; R16, TC-S2-2;
// parent TC-S2-6, TC-S2-7, TC-S2-12). Every turn a side sends starts with one
// marker line, `[turn <id>]` or `[turn <id> re <id2>]`. The id travels inside
// the turn text, both sides report it, and javis-server
// (app/services/a2a_match/turn_ids.py) spots resends and numbers turns by it.
// "## Two-way talk" must state the same rules as javis-server's
// talk_prompt.py (SEND_RULES and FALLBACK_TALK_INSTRUCTIONS).
// Turn-id round 2 (H1): ### Turn ids is the canonical turn-id text, word for
// word the same as javis-server's TURN_ID_RULE (after "Turn ids: "), so the
// pins below read that text; the example markers moved to README.md, because
// the AGENTS.md has no room for them (openclaw's 20,000-character limit).
// Run: node --test (in this folder).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SKILL_DIR = path.join(__dirname, '..');
const MD = fs.readFileSync(path.join(SKILL_DIR, 'SKILL.md'), 'utf8');
const README = fs.readFileSync(path.join(SKILL_DIR, 'README.md'), 'utf8');
const flat = (s) => s.replace(/\s+/g, ' ');

// Copy of javis-server's id rule and marker line (turn_ids.py): an id is 8 to
// 16 letters and digits (ids2 repair 1, finding 3: the skill makes 12, so an
// id slot holds no words); the marker is case-insensitive and may have
// spaces inside and around it.
const ID_CHARS = '[A-Za-z0-9]{8,16}';
const MARKER_RE = new RegExp(
  '^\\s*\\[\\s*turn\\s+(' + ID_CHARS + ')(?:\\s+re\\s+(' + ID_CHARS + '))?\\s*\\]\\s*$', 'i');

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
  // The heading line itself ("### Limits" also appears inside Reporting text).
  const i = s.search(new RegExp('^### ' + title.replace(/[()]/g, '\\$&'), 'm'));
  assert.ok(i >= 0, '### ' + title + ' exists');
  const rest = s.slice(i + 4);
  const j = rest.search(/^### /m);
  return j < 0 ? rest : rest.slice(0, j);
}

const TALK = flat(section('Two-way talk'));

test('TC-S2-2 R16 a2a-asker: Two-way talk has ### Turn ids with the marker format', () => {
  assert.match(section('Two-way talk'), /^### Turn ids\s*$/m);
  const t = flat(part('Turn ids'));
  // H1: the canonical text quotes the marker forms instead of code spans.
  assert.ok(t.includes('"[turn <id>]"'), 'plain marker');
  assert.ok(t.includes('"[turn <id> re <id2>]"'), 'marker of an answer or refusal');
  assert.match(t, /the first line of every turn you send is its marker line/i);
});

test('TC-S2-2 R16 a2a-asker: each turn gets a new id from the message_id, its count and random letters', () => {
  const t = flat(part('Turn ids'));
  // Fix4 repair 2 (findings 1, 4): a new id for every turn, not one per run.
  // H1: the same rules in the canonical words. "Each turn gets a new <id>"
  // with "the turn's count in this run" still gives two turns of one run two
  // ids; "the inbound id goes after re" still keeps the inbound id out of
  // the own id.
  assert.match(t, /each turn gets a new <id> of 12 letters and digits/i);
  assert.match(t, /the first 6 of the inbound message_id in this run's conversation info/i);
  assert.match(t, /the turn's count in this run, then random ones/i);
  assert.match(t, /no message_id: 12 random ones/i);
  assert.match(t, /never reuse an id; the inbound id goes after re/i);
});

test('TC-S2-2 R16 a2a-asker: an answer or refusal names the turn it answers after re', () => {
  assert.match(flat(part('Turn ids')), /when it answers or refuses inbound turn <id2>/i);
  assert.match(flat(part('Off-topic questions')), /after its marker line[^.]*`re` naming the refused question's id/i);
});

test('TC-S2-2 R16 a2a-asker: the gate question starts with the inbound marker line', () => {
  const s = flat(part('Safety'));
  assert.match(s, /`question` starts with the inbound turn's marker line/i);
  // H1: the 300-character rule is said once, in the canonical text.
  assert.match(flat(part('Turn ids')),
    /a gate question for an inbound turn starts with its marker line \(the 300-character limit leaves it out\)/i);
  // The earlier rules stay: verbatim and the injection log.
  assert.match(s, /verbatim as `question`/);
});

test('TC-S2-2 R16 a2a-asker: report text is the whole turn, marker line first; resent means send nothing', () => {
  const r = flat(part('Reporting'));
  assert.match(r, /`text`: the turn's whole text with its marker line first, word for word/i);
  assert.match(r, /`mine` is what you sent, `peer` is what came in/i);
  assert.match(r, /javis-server numbers turns by id/i);
  // H1: the resend rule is said once, in the canonical text.
  const t = flat(part('Turn ids'));
  assert.match(t, /a report's text is the whole turn, marker line first/i);
  assert.match(t, /a peer report that answers resent true means that turn came twice: send no turn back/i);
});

test('TC-S2-2 R16 a2a-asker: a send retry and a report retry keep the id', () => {
  const t = flat(part('Turn ids'));
  // H1: canonical words; the send rules name wake and invalid_request.
  assert.match(t, /a hop or report retry keeps the text and the id/i);
});

test('TC-S2-2 R16 a2a-asker: a fixed line sent in two turns is two turns; a repeat is known by resent only', () => {
  // H1 (LOW 96): the canonical text gives every turn a new id, so a fixed line
  // ('ok', the refusal line, a quote line) sent twice is two turns, and it
  // names a repeat by the report answer resent true, never by text or by "the
  // same id as the turn before".
  const t = flat(part('Turn ids'));
  assert.match(t, /each turn gets a new <id>/i);
  assert.match(t, /answers resent true means that turn came twice/i);
  assert.doesNotMatch(TALK, /same (?:turn )?id as the inbound turn right before it/i);
  assert.doesNotMatch(TALK, /same text as the (?:inbound )?turn/i, 'no repeat by text');
});

test('TC-S2-2 R16 a2a-asker: the 1,500-character turn includes the marker line', () => {
  assert.match(flat(part('Limits')), /1,500 characters, the marker line included/i);
});

test('TC-S2-2 R16 a2a-asker: every example marker in SKILL.md and README.md matches the javis-server marker regex', () => {
  // H1: the examples moved from SKILL.md to README.md (no room in AGENTS.md);
  // any example left in SKILL.md must still match.
  const found = (MD + '\n' + README).match(/\[turn [^\]\n]*\]/gi) || [];
  const examples = found.filter((m) => !m.includes('<'));
  assert.ok((README.match(/\[turn [^\]\n<]*\]/gi) || []).length >= 2, 'README.md shows at least two example markers');
  for (const m of examples) {
    const got = m.match(MARKER_RE);
    assert.ok(got, 'example marker matches: ' + m);
  }
  assert.ok(examples.some((m) => / re /i.test(m)), 'one example names the turn it answers');
  // Sanity of the copied regex itself.
  assert.ok(MARKER_RE.test('  [Turn abcd1234 RE wxyz9876]  '));
  assert.ok(!MARKER_RE.test('[turn abc]'), 'too short');
  assert.ok(!MARKER_RE.test('[turn ab!cd]'), 'bad letter');
});

test('TC-S2-2 R16 a2a-asker: README names the turn ids', () => {
  const r = flat(README);
  assert.ok(r.includes('`[turn <id>]`'));
  assert.match(r, /resent: true/);
});

// When javis-server is checked out next to ClawSkills (or JAVIS_SERVER_DIR names
// it), its turn_ids.py and talk_prompt.py must agree with SKILL.md.
const SERVER_DIR = process.env.JAVIS_SERVER_DIR
  || path.join(SKILL_DIR, '..', '..', 'javis-server');
const TURN_IDS_PY = path.join(SERVER_DIR, 'app', 'services', 'a2a_match', 'turn_ids.py');
const TALK_PROMPT_PY = path.join(SERVER_DIR, 'app', 'services', 'a2a_match', 'talk_prompt.py');
const HAVE_SERVER = fs.existsSync(TURN_IDS_PY) && fs.existsSync(TALK_PROMPT_PY);

test('TC-S2-2 R16 a2a-asker: javis-server turn_ids.py and talk_prompt.py agree with SKILL.md',
  { skip: HAVE_SERVER ? false : 'javis-server with turn_ids.py not checked out next to ClawSkills' }, () => {
    const ids = fs.readFileSync(TURN_IDS_PY, 'utf8');
    assert.ok(ids.includes(ID_CHARS), 'turn_ids.py uses the same id rule ' + ID_CHARS);
    assert.match(ids, /turn/i);
    assert.match(ids, /\bre\b/);
    // Python string literals wrap over lines: join them before comparing.
    const prompt = flat(fs.readFileSync(TALK_PROMPT_PY, 'utf8')
      .replace(/"\s*\n\s*"/g, '').replace(/\\n/g, ' '));
    for (const phrase of ['[turn <id>]', '[turn <id> re <id2>]', 'message_id', 'resent']) {
      assert.ok(prompt.includes(phrase), 'talk_prompt.py names ' + phrase);
      assert.ok(TALK.includes(phrase), 'SKILL.md names ' + phrase);
    }
    // H1: one canonical text in both repos. TURN_ID_RULE is "Turn ids: " +
    // the ### Turn ids body, word for word (stronger than the earlier list of
    // shared phrases, which the canonical words replace).
    const body = flat(part('Turn ids').split('\n').slice(1).join('\n')).trim();
    const unq = flat(fs.readFileSync(TALK_PROMPT_PY, 'utf8')
      .replace(/"\s*\n\s*"/g, '').replace(/'\s*\n\s*'/g, '')
      .replace(/\\n/g, ' ').replace(/\\"/g, '"').replace(/\\'/g, "'"));
    assert.ok(unq.includes('Turn ids: ' + body), 'talk_prompt.py TURN_ID_RULE is "Turn ids: " + the ### Turn ids body');
    for (const re of [/12 letters and digits/i, /12 random ones/i, /the turn's count in this run/i]) {
      assert.match(unq, re, 'talk_prompt.py: ' + re);
      assert.match(TALK, re, 'SKILL.md: ' + re);
    }
  });
