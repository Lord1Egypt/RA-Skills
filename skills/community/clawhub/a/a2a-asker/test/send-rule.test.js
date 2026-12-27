'use strict';
// a2a-asker — review finding F94 (fix-up 2; R5, R10): the Two-way talk
// section is the talker's AGENTS.md with javis-server's SEND_RULES appended
// (app/services/a2a_match/talk_prompt.agents_md). SEND_RULES says each side sends
// its turns with the message tool to a2a:<conversation peer>. The section
// must not contradict that by calling ask_javis the agent's only tool, and its
// Driver loop step that sends a turn must name the message tool and the target.
// Run: node --test (in this folder).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const MD = fs.readFileSync(path.join(__dirname, '..', 'SKILL.md'), 'utf8');
const FM = MD.match(/^---\n([\s\S]*?)\n---\n?/);
const BODY = FM ? MD.slice(FM[0].length) : MD;
const FRONT = FM ? FM[1] : '';

function section(name) {
  const re = new RegExp('^## ' + name + '\\s*$', 'mi');
  const m = BODY.match(re);
  assert.ok(m, 'section ' + name);
  const rest = BODY.slice(m.index + m[0].length);
  const next = rest.search(/^## /m);
  return next === -1 ? rest : rest.slice(0, next);
}

test('F94 R5 R10 a2a-asker: Two-way talk never says ask_javis is the only tool outright', () => {
  const s = section('Two-way talk');
  assert.doesNotMatch(s, /^Your only tool is `ask_javis`/m, 'no bare "Your only tool is ask_javis"');
  assert.doesNotMatch(s, /You have no tool but `ask_javis` for this/, 'no "no tool but ask_javis for this"');
  // Every "only tool" / "no tool but" mention is scoped next to the message tool.
  const re = /only tool|no tool but/gi;
  let m;
  while ((m = re.exec(s)) !== null) {
    const around = s.slice(Math.max(0, m.index - 200), m.index + 200);
    assert.match(around, /message tool/i, 'mention at ' + m.index + ' is scoped beside the message tool');
  }
  assert.doesNotMatch(FRONT, /ask_javis is its only tool/i, 'description does not call ask_javis the only tool');
});

test('F94 R5 R10 a2a-asker: Two-way talk names the message tool for sending turns and ask_javis for facts', () => {
  const s = section('Two-way talk');
  assert.match(s, /message tool/i, 'names the message tool');
  assert.match(s, /a2a:<conversation_id>|a2a:c-/, 'names the a2a target of the conversation peer');
  assert.match(s, /already starts with `c-`/, 'the conversation_id already starts with c-');
  assert.match(s, /`ask_javis`[^.]*every fact|every fact[^.]*`ask_javis`/i, 'ask_javis for every fact');
});

test('F94 R5 R10 a2a-asker: Driver loop step 2 sends the turn with the message tool', () => {
  const s = section('Two-way talk');
  const loop = s.slice(s.indexOf('### Driver loop'), s.indexOf('### Replying side'));
  const step2 = loop.slice(loop.indexOf('2. Send a turn'), loop.indexOf('\n3. '));
  assert.ok(step2.length > 0, 'step 2 present');
  assert.match(step2, /message tool/i, 'step 2 names the message tool');
  assert.match(step2, /a2a:/, 'step 2 names the target');
});

test('F94 R5 R14 a2a-asker: the replying side sends its one turn with the message tool', () => {
  const s = section('Two-way talk');
  const rep = s.slice(s.indexOf('### Replying side'), s.indexOf('### Stop rules'));
  assert.match(rep, /send\s+exactly\s+one\s+turn[^.]*message\s+tool[^.]*`a2a:<conversation_id>`/i, 'one turn, message tool, a2a target');
  assert.doesNotMatch(rep, /never\s+(?:send|use)\s[^.]*message\s+tool/i, 'no ban on the message tool');
});
