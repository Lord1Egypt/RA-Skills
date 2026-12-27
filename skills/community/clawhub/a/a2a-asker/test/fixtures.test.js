'use strict';
// a2a-asker — table-driven fixtures for the two-way talk rules in
// scripts/talk.js (a2a-two-way-conversation spec Design 6; R5, R6, R2, R13;
// test plan TC-S1-14, TC-S2-6, TC-S2-7). Replaces the plan's
// tests/run-fixtures.js: it lives in test/ so "node --test" runs it.
// Each case prints one fixture-table row (t.diagnostic).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SKILL_DIR = path.join(__dirname, '..');
const talk = require(path.join(SKILL_DIR, 'scripts', 'talk.js'));
const CASES = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures', 'scoring-cases.json'), 'utf8'));
const MD = fs.readFileSync(path.join(SKILL_DIR, 'SKILL.md'), 'utf8');

const close = (a, b) => Math.abs(a - b) < 1e-3;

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

// Runs a "turns" fixture: each turn scores side a's and side b's reply, then
// checks shouldEnd. Returns the reason after each turn and the final states.
function play(c) {
  let a = talk.newSide(c.a);
  let b = talk.newSide(c.b);
  const reasons = [];
  c.turns.forEach((t, i) => {
    a = talk.sideStep(a, t.a, { offTopic: Boolean(t.aOffTopic) });
    b = talk.sideStep(b, t.b, { offTopic: Boolean(t.bOffTopic) });
    reasons.push(talk.shouldEnd(a, b, { turn: (c.startTurn || 0) + i + 1 }));
  });
  return { a, b, reasons };
}

for (const c of CASES.decide) {
  test(`R5 TC-S1-14 TC-S2-6 fixture decide: ${c.id}`, (t) => {
    const n = talk.novelty(c.labels);
    const d = talk.decide(n);
    t.diagnostic(`| ${c.id} | ${c.labels.filter((l) => l === 'new').length}/${c.labels.length} | novelty ${n.toFixed(3)} | ${d} |`);
    assert.ok(close(n, c.novelty), `novelty ${n} != ${c.novelty}`);
    assert.equal(d, c.decision);
    assert.equal(talk.decide(c.novelty), c.decision, 'decide on the exact fixture value');
  });
}

for (const c of CASES.interest) {
  test(`R5 TC-S1-14 fixture interest: ${c.id}`, (t) => {
    let i = c.start;
    assert.equal(talk.START_INTEREST, c.start);
    c.novelties.forEach((n, k) => {
      i = talk.nextInterest(i, n);
      t.diagnostic(`| ${c.id} | turn ${k + 1} | novelty ${n.toFixed(3)} | interest ${i.toFixed(4)} |`);
      assert.ok(close(i, c.interests[k]), `turn ${k + 1}: ${i} != ${c.interests[k]}`);
    });
  });
}

for (const c of CASES.end) {
  test(`R6 R2 TC-S1-14 TC-S2-7 fixture end: ${c.id}`, (t) => {
    let a; let b; let got;
    if (c.state) {
      a = talk.newSide(c.state.a);
      b = talk.newSide(c.state.b);
      got = talk.shouldEnd(a, b, c.state);
      t.diagnostic(`| ${c.id} | a ${a.interest} b ${b.interest} turn ${c.state.turn} | end ${got} |`);
      assert.equal(got, c.expect);
    } else {
      const r = play(c);
      a = r.a; b = r.b;
      t.diagnostic(`| ${c.id} | ${c.turns.length} turns | a ${a.interest.toFixed(3)} b ${b.interest.toFixed(3)} | ends ${JSON.stringify(r.reasons)} |`);
      assert.deepEqual(r.reasons, c.expect);
    }
    if (c.sides) {
      for (const [k, want] of Object.entries(c.sides)) {
        const s = k === 'a' ? a : b;
        assert.equal(s.asking, want.asking, `side ${k} asking`);
        assert.equal(s.answering, want.answering, `side ${k} answering`);
      }
    }
  });
}

test('R6 TC-S2-7 talk.js: refusal line and constants', () => {
  assert.equal(talk.refusal('HiJavis'), 'I only talk about HiJavis here.');
  assert.equal(talk.DEEPER, 0.5);
  assert.equal(talk.FADE, 0.2);
  assert.equal(talk.START_INTEREST, 0.5);
  assert.equal(talk.MAX_TURNS, 30);
  assert.equal(talk.REFUSAL, 'I only talk about <topic> here.');
});

test('R5 talk.js: sideStep is pure and counts streaks', () => {
  const s0 = talk.newSide({ interest: 0.5, gaps: 2 });
  const s1 = talk.sideStep(s0, ['repeat']);
  assert.equal(s0.noNewStreak, 0, 'input state not mutated');
  assert.equal(s1.noNewStreak, 1);
  const s2 = talk.sideStep(s1, ['new']);
  assert.equal(s2.noNewStreak, 0, 'a new fact resets the no-new streak');
  const s3 = talk.sideStep(s2, ['off_topic']);
  assert.equal(s3.offTopicStreak, 1, 'an all-off_topic turn counts as off-topic by default');
});

test('R5 R6 R2 TC-S1-14 parity: SKILL.md states the same rules as talk.js', () => {
  const s = section('Two-way talk');
  assert.ok(s.trim().length > 0, '## Two-way talk exists');
  assert.ok(s.includes(`≥ ${talk.DEEPER}`), 'deeper threshold');
  assert.ok(s.includes(`< ${talk.FADE}`), 'fade threshold');
  assert.ok(s.includes(`${talk.FADE}–${talk.DEEPER}`), 'hold band');
  assert.ok(s.includes('novelty = new / all'), 'novelty formula');
  assert.ok(s.includes('interest = 0.5 × interest + 0.5 × novelty'), 'interest formula');
  assert.ok(s.includes(`starts at ${talk.START_INTEREST}`), 'start interest');
  assert.ok(s.includes(`${talk.MAX_TURNS} turns`), 'backstop turns');
  assert.ok(s.includes(talk.REFUSAL), 'refusal line');
  for (const code of talk.REASONS) assert.ok(s.includes(code), `reason code ${code}`);
});

// Self-repair round 3 (review findings F78, F79; R5, R6; TC-S1-14, TC-S2-9).
// A two-way link: each side sends one turn per inbound turn, the driver first.
// Plays turns until the conversation ends or nobody sends.
function converse({ driver, replier, replierLearns = () => ['new'], driverLearns = () => ['repeat'], maxTurns = 30 }) {
  let d = talk.newSide(driver);
  let r = talk.newSide(replier);
  let peerAsked = false;
  const log = [];
  for (let n = 1; n <= maxTurns; n++) {
    let dt = talk.driverTurn(d, { peerAsked });
    if (!dt.send && dt.claimEnd) {
      const reason = talk.shouldEnd(d, r, { turn: n }) || 'both_stopped_learning';
      const res = talk.shouldEnd(d, r, { turn: n }) ? { status: 'ended' } : { status: 'running', waiting_for: 'replier' };
      d = talk.claimEnd(d, talk.END_REASONS.includes(reason) ? reason : 'both_stopped_learning', res);
      log.push({ n, who: 'driver', claim: reason, status: res.status });
      if (d.ended) return { log, end: reason, d, r };
      dt = talk.driverTurn(d, { peerAsked });
    }
    if (!dt.send) return { log, end: null, d, r };
    log.push({ n, who: 'driver', ask: dt.ask, answer: dt.answer });
    r = talk.sideStep(r, replierLearns(n, r), { gaps: Math.max(0, talk.gapCount(r.gaps) - (r.asking ? 1 : 0)) });
    const end = talk.shouldEnd(d, r, { turn: n });
    if (end) return { log, end, d, r };
    const rt = talk.replierTurn(r, { asked: dt.ask });
    if (!rt.send) return { log, end: null, d, r };
    peerAsked = rt.ask;
    log.push({ n, who: 'replier', ask: rt.ask, answer: rt.answer });
    d = talk.sideStep(d, driverLearns(n, d));
  }
  return { log, end: 'backstop', d, r };
}

test('F79 R5 TC-S1-14 fixture: driver at 0.1, replier at 0.6 keeps going until the replier has asked everything', (t) => {
  const out = converse({ driver: { interest: 0.1, gaps: 0 }, replier: { interest: 0.6, gaps: 3 } });
  t.diagnostic('| F79 | driver 0.1 replier 0.6 gaps 3 | ' + out.log.length + ' steps | end ' + out.end + ' |');
  const driverAnswers = out.log.filter((e) => e.who === 'driver' && e.answer && !e.ask).length;
  assert.ok(driverAnswers >= 2, 'the driver keeps sending turns that answer the replier (' + driverAnswers + ')');
  assert.ok(out.log.filter((e) => e.who === 'replier' && e.ask).length >= 2, 'the replier keeps asking while learning');
  assert.equal(out.end, 'nothing_left_to_ask', 'ends on a Design 6 reason, not offline');
  assert.ok(out.log.every((e) => e.who !== 'driver' || !e.ask), 'the driver below 0.2 never asks');
});

test('F78 R5 R6 TC-S2-9 fixture: an end claim answered running keeps both sides talking to a Design 6 end', (t) => {
  // The driver stopped learning (0.15, no gaps); the replier is still at 0.6.
  const out = converse({ driver: { interest: 0.15, gaps: 0 }, replier: { interest: 0.6, gaps: 2 },
    replierLearns: (n) => (n <= 2 ? ['new'] : ['repeat']) });
  t.diagnostic('| F78 | ' + JSON.stringify(out.log.map((e) => e.who[0] + (e.claim ? ':' + e.status : ''))) + ' | end ' + out.end + ' |');
  const claim = out.log.findIndex((e) => e.claim);
  if (claim >= 0) {
    assert.equal(out.log[claim].status, 'running');
    assert.ok(out.log.slice(claim + 1).some((e) => e.who === 'driver' && !e.claim), 'the driver keeps sending after running');
  }
  assert.ok(['both_stopped_learning', 'nothing_left_to_ask', 'nothing_left_to_give'].includes(out.end), 'ends ' + out.end);
});
