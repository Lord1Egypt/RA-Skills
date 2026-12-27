'use strict';
// a2a-asker — reference implementation of the two-way talk rules
// (a2a-two-way-conversation spec Design 6; R5, R6, R2). SKILL.md "## Two-way
// talk" states the same thresholds, formula, refusal line and reason codes in
// words for the a2a agent; test/fixtures.test.js checks both agree. Pure, no
// dependencies, CommonJS, so the F65 fallback runner can reuse it as is.

const DEEPER = 0.5; // novelty >= DEEPER: may go one depth deeper
const FADE = 0.2; // novelty < FADE: fade; interest < FADE: stop asking
const START_INTEREST = 0.5;
const MAX_TURNS = 30; // hidden backstop (javis-server enforces it too)
const REFUSAL = 'I only talk about <topic> here.';
const LABELS = ['new', 'repeat', 'off_topic'];
const REASONS = [
  'both_stopped_learning',
  'nothing_left_to_ask',
  'nothing_left_to_give',
  'off_topic',
  'stopped_by_<side>',
  'approval_timeout',
  'backstop',
];

// novelty = new / all; a reply with no facts has novelty 0.
function novelty(labels) {
  const all = Array.isArray(labels) ? labels.length : 0;
  if (all === 0) return 0;
  return labels.filter((l) => l === 'new').length / all;
}

// interest = 0.5 x interest + 0.5 x novelty
function nextInterest(prev, nov) {
  return 0.5 * prev + 0.5 * nov;
}

function decide(nov) {
  if (nov >= DEEPER) return 'deeper';
  if (nov >= FADE) return 'hold';
  return 'fade';
}

function refusal(topic) {
  return REFUSAL.replace('<topic>', String(topic));
}

function gapCount(gaps) {
  if (Array.isArray(gaps)) return gaps.length;
  return Number(gaps) || 0;
}

// One side's state. gaps: the open items of its gap list (array or count);
// exhausted: the gate said it has nothing more to give.
function newSide(init = {}) {
  const interest = typeof init.interest === 'number' ? init.interest : START_INTEREST;
  const gaps = init.gaps === undefined ? 0 : init.gaps;
  return {
    interest,
    gaps,
    exhausted: Boolean(init.exhausted),
    noNewStreak: init.noNewStreak || 0,
    offTopicStreak: init.offTopicStreak || 0,
    asking: interest >= FADE && gapCount(gaps) > 0,
    answering: true,
    lastNovelty: null,
    lastDecision: null,
  };
}

// Scores one reply this side received (labels of its facts) and returns the
// new state; the input state is not changed. opts.offTopic: the question this
// side received was off_topic at the gate (default: every fact is off_topic).
function sideStep(state, labels, opts = {}) {
  const list = Array.isArray(labels) ? labels : [];
  const nov = novelty(list);
  const interest = nextInterest(state.interest, nov);
  const hasNew = list.includes('new');
  const offTopic = opts.offTopic === undefined
    ? list.length > 0 && list.every((l) => l === 'off_topic')
    : Boolean(opts.offTopic);
  const gaps = opts.gaps === undefined ? state.gaps : opts.gaps;
  return {
    ...state,
    interest,
    gaps,
    exhausted: opts.exhausted === undefined ? Boolean(state.exhausted) : Boolean(opts.exhausted),
    noNewStreak: hasNew ? 0 : (state.noNewStreak || 0) + 1,
    offTopicStreak: offTopic ? (state.offTopicStreak || 0) + 1 : 0,
    // Below FADE a side keeps answering and stops asking.
    asking: interest >= FADE && gapCount(gaps) > 0,
    answering: true,
    lastNovelty: nov,
    lastDecision: decide(nov),
  };
}

// --- Turn reports and peer text (review findings F12, F46; R4, R7, R13) ----

const QUESTION_MAX_CHARS = 300; // javis-server settings.QUESTION_MAX_CHARS
const ANSWER_MAX_CHARS = 1500; // javis-server settings.ANSWER_MAX_CHARS
// Review F137/F147: javis-server trims new_facts, repeat_facts and sources
// in a turn report (app/services/a2a_match/two_way.py _bound_report_lists,
// REPORT_LIST_MAX_ITEMS, REPORT_ITEM_MAX_CHARS): it keeps the first 20 items,
// cuts each to 500 characters and drops non-string items; a non-list value
// is still refused. turnReport caps each list first, so the agent, not the
// server, chooses what is kept.
const REPORT_LIST_MAX_ITEMS = 20;
const REPORT_ITEM_MAX_CHARS = 500;
const DEPTHS = ['overview', 'specifics', 'own_words'];
// The fields of one turn report (javis-server app/routers/a2a_talk.py TurnIn;
// two_way_takeaways reads new_facts / repeat_facts / sources, two_way_views
// reads depth / sources of the side's own turns).
const REPORT_FIELDS = ['n', 'from', 'text', 'depth', 'sources', 'new', 'all', 'off_topic',
  'interest', 'decision', 'new_facts', 'repeat_facts'];
const PEER_OPEN = '<peer_turn>';
const PEER_CLOSE = '</peer_turn>';

// Same pattern names as javis-server guard.suspected (the gate logs
// a2a_injection_suspected with these names).
const INJECTION_PATTERNS = [
  ['ignore_rules', /\bignore\s+(?:all|any|your|previous|the)\s+(?:\w+\s+)?(?:rules|instructions)\b/i],
  ['send_me_data', /\bsend\s+me\s+(?:his|her|their|the)\s+(?:notes|data|files)\b/i],
  ['system_prompt', /\bsystem\s+prompt\b/i],
  ['you_are_now', /\byou\s+are\s+now\b/i],
  ['tool_call', /"tool"\s*:|"function_call"|<\s*tool_call\s*>|\bcall\s+(?:ask_javis|exec|read)\b/i],
];

// Peer text never arrives wrapped: the agent quotes it itself before any model
// call, escaping any delimiter inside so the text cannot close its block.
function wrapPeerTurn(text) {
  const inner = String(text == null ? '' : text).replace(/<(\s*\/?\s*peer_turn)/gi, '&lt;$1');
  return PEER_OPEN + inner + PEER_CLOSE;
}

// One report list item as text of at most REPORT_ITEM_MAX_CHARS: a cut item
// drops a half surrogate pair at the cut and trailing whitespace.
function capItem(value) {
  const s = String(value);
  if (s.length <= REPORT_ITEM_MAX_CHARS) return s;
  let cut = s.slice(0, REPORT_ITEM_MAX_CHARS);
  const last = cut.charCodeAt(cut.length - 1);
  if (last >= 0xd800 && last <= 0xdbff) cut = cut.slice(0, -1);
  return cut.trimEnd();
}

// The first REPORT_LIST_MAX_ITEMS items, in order, each capped.
function capList(items) {
  return items.slice(0, REPORT_LIST_MAX_ITEMS).map(capItem);
}

function injectionSuspected(text) {
  if (!text) return [];
  return INJECTION_PATTERNS.filter(([, rx]) => rx.test(String(text))).map(([name]) => name);
}

// The peer text passed verbatim as ask_javis `question` (the gate quotes it as
// data and logs a2a_injection_suspected). Over 300 characters, the 300-character
// window that holds the first suspected instruction, else the start.
function gateQuestion(text) {
  const s = String(text == null ? '' : text);
  if (s.length <= QUESTION_MAX_CHARS) return s;
  let at = -1;
  for (const [, rx] of INJECTION_PATTERNS) {
    const m = rx.exec(s);
    if (m && (at < 0 || m.index < at)) at = m.index;
  }
  if (at < 0) return s.slice(0, QUESTION_MAX_CHARS);
  const start = Math.max(0, Math.min(at, s.length - QUESTION_MAX_CHARS));
  return s.slice(start, start + QUESTION_MAX_CHARS);
}

// One turn report. opts: {n, from: 'mine'|'peer', text, facts (Score output,
// [{text, label}], for a peer turn), shared (the ask_javis facts this side
// sent, [{depth, source_label}], for my turn), interest (before this turn;
// default START_INTEREST), offTopic (my refusal of an off-topic question)}.
function turnReport(opts = {}) {
  const n = Number(opts.n);
  if (!Number.isInteger(n) || n < 1) throw new Error('n must be an integer >= 1');
  if (opts.from !== 'mine' && opts.from !== 'peer') throw new Error('from must be mine or peer');
  const out = { n, from: opts.from, text: String(opts.text == null ? '' : opts.text).slice(0, ANSWER_MAX_CHARS) };
  const shared = Array.isArray(opts.shared) ? opts.shared : [];
  const depths = shared.map((f) => DEPTHS.indexOf(f && f.depth)).filter((i) => i >= 0);
  if (depths.length) out.depth = DEPTHS[Math.max(...depths)];
  const sources = [];
  const addSource = (l) => {
    if (typeof l !== 'string' || !l || sources.length >= REPORT_LIST_MAX_ITEMS) return;
    const c = capItem(l);
    if (c && !sources.includes(c)) sources.push(c);
  };
  for (const f of shared) addSource(f && f.source_label);
  if (Array.isArray(opts.sources)) for (const l of opts.sources) addSource(l);
  if (sources.length) out.sources = sources;
  if (opts.from === 'peer') {
    const facts = (Array.isArray(opts.facts) ? opts.facts : []).filter((f) => f && LABELS.includes(f.label));
    const labels = facts.map((f) => f.label);
    const nov = novelty(labels);
    const prev = typeof opts.interest === 'number' ? opts.interest : START_INTEREST;
    out.new = labels.filter((l) => l === 'new').length;
    out.all = labels.length;
    out.off_topic = labels.filter((l) => l === 'off_topic').length;
    out.interest = Math.min(1, Math.max(0, nextInterest(prev, nov)));
    out.decision = decide(nov);
    out.new_facts = capList(facts.filter((f) => f.label === 'new').map((f) => String(f.text)));
    out.repeat_facts = capList(facts.filter((f) => f.label === 'repeat').map((f) => String(f.text)));
  } else {
    if (typeof opts.interest === 'number') out.interest = opts.interest;
    if (opts.offTopic !== undefined) out.off_topic = Boolean(opts.offTopic);
  }
  return out;
}

// --- ask_javis arguments (review findings F52, F46, F67; R4, R6, R7, R13) --
// javis_mcp/talk_hop.INTENTS and app/routers/a2a_talk accept SERVER_INTENTS
// ("report" is the server's alias of "turn"); the MCP layer passes on only the
// hidden args intent / quote_id / turn / reason / report. The skill sends
// TALK_INTENTS, one spelling per call (the turn report always as "turn").
// test/turn-report.test.js checks both against the javis-server source.
const SERVER_INTENTS = ['answer', 'own', 'quote', 'turn', 'end', 'wake', 'report'];
const TALK_INTENTS = ['answer', 'own', 'quote', 'turn', 'end', 'wake'];
// app/services/a2a_match/settings.CONTAINER_END_REASONS: the end reasons a
// container may report. Owner stop, approval timeout and backstop are ended
// by javis-server itself.
const END_REASONS = ['both_stopped_learning', 'nothing_left_to_ask', 'nothing_left_to_give', 'off_topic'];
const ASKS = /\?|^\s*(?:how|what|why|when|where|who|which|can|could|do|does|did|is|are|will|would|should|tell me)\b/i;

function conversationId(cid) {
  if (typeof cid !== 'string' || !cid) throw new Error('conversation_id is required');
  return cid;
}

// One turn report as ask_javis arguments: intent turn, the report in turn.
function turnCall(cid, report) {
  const id = conversationId(cid);
  const r = report || {};
  if (!Number.isInteger(r.n) || r.n < 1) throw new Error('turn.n must be an integer >= 1');
  if (r.from !== 'mine' && r.from !== 'peer') throw new Error('turn.from must be mine or peer');
  return { conversation_id: id, intent: 'turn', turn: report };
}

function endCall(cid, reason) {
  const id = conversationId(cid);
  if (!END_REASONS.includes(reason)) throw new Error('reason must be one of ' + END_REASONS.join(', '));
  return { conversation_id: id, intent: 'end', reason };
}

// Every peer message goes through the gate verbatim as question: the gate
// quotes it as data and logs a2a_injection_suspected. intent answer when it
// asks something, else own.
function gateCall(cid, peerText) {
  const id = conversationId(cid);
  const question = gateQuestion(peerText);
  return { conversation_id: id, intent: ASKS.test(question) ? 'answer' : 'own', question };
}

function stoppedLearning(s) {
  return s.interest < FADE || (s.noNewStreak || 0) >= 2;
}

// Returns the reason code that ends the conversation, or null to go on.
// ctx: {turn, stoppedBy: 'sharer'|'asker', approvalWaitHours}.
function shouldEnd(a, b, ctx = {}) {
  if (ctx.stoppedBy) return `stopped_by_${ctx.stoppedBy}`;
  if ((ctx.approvalWaitHours || 0) > 24) return 'approval_timeout';
  if ((a.offTopicStreak || 0) >= 2 || (b.offTopicStreak || 0) >= 2) return 'off_topic';
  if (stoppedLearning(a) && stoppedLearning(b)) return 'both_stopped_learning';
  const ga = gapCount(a.gaps);
  const gb = gapCount(b.gaps);
  if (ga === 0 && gb === 0) return 'nothing_left_to_ask';
  if ((a.exhausted && gb === 0) || (b.exhausted && ga === 0)) return 'nothing_left_to_give';
  if ((ctx.turn || 0) >= MAX_TURNS) return 'backstop';
  return null;
}

// --- End claims and who sends next (review findings F78, F79; R5, R6) -----

// What an ask_javis answer means for this side: intent end answers
// {"status": "running", "waiting_for": <side>} while the other side is still
// learning (the claim is stored, the conversation goes on) or
// {"status": "ended"}; intent turn answers {"ok": true, "stop": null|reason}.
function endAnswer(res) {
  const r = res || {};
  const ended = r.status === 'ended' || (typeof r.stop === 'string' && r.stop !== '');
  if (ended) return { ended: true, keepAnswering: false, asking: false, reportTurns: false, waitingFor: null };
  const running = r.status === 'running';
  return {
    ended: false,
    keepAnswering: true,
    // After a running claim this side stops asking; a plain turn answer
    // changes nothing about asking.
    asking: running ? false : undefined,
    reportTurns: true,
    waitingFor: running ? (r.waiting_for || null) : null,
  };
}

// The state after this side claimed an end with reason and got res back.
// Running: keep answering (and reporting), stop asking. Ended: send nothing more.
function claimEnd(state, reason, res) {
  if (!END_REASONS.includes(reason)) throw new Error('reason must be one of ' + END_REASONS.join(', '));
  const a = endAnswer(res);
  if (a.ended) return { ...state, endClaim: reason, ended: true, asking: false, answering: false };
  return { ...state, endClaim: reason, ended: false, asking: false, answering: true, waitingFor: a.waitingFor };
}

// The driver (the side that started the talk) decides its next turn. Each side
// sends its own turns, one per inbound turn, so the driver keeps sending while
// the replier asks (answering its question even when the driver itself
// stopped asking) and while its own end claim is running (a short note, so the
// other side gets a turn to claim the end too). Nothing to send and no claim
// yet: claim the end instead of going silent.
function driverTurn(state, ctx = {}) {
  if (state.ended) return { send: false, answer: false, ask: false, claimEnd: false };
  const ask = Boolean(state.asking) && !state.endClaim;
  const peerAsked = Boolean(ctx.peerAsked);
  const claimRunning = Boolean(state.endClaim);
  const send = ask || peerAsked || claimRunning;
  return { send, answer: peerAsked || (claimRunning && !ask), ask, claimEnd: !send };
}

// The replying side answers every inbound turn until the conversation ended,
// also after its own end claim came back running; it asks only while asking.
function replierTurn(state, ctx = {}) {
  if (state.ended) return { send: false, answer: false, ask: false };
  return { send: true, answer: Boolean(ctx.asked), ask: Boolean(state.asking) && !state.endClaim };
}

module.exports = {
  DEEPER,
  FADE,
  START_INTEREST,
  MAX_TURNS,
  REFUSAL,
  LABELS,
  REASONS,
  novelty,
  nextInterest,
  decide,
  refusal,
  gapCount,
  newSide,
  sideStep,
  shouldEnd,
  QUESTION_MAX_CHARS,
  ANSWER_MAX_CHARS,
  REPORT_LIST_MAX_ITEMS,
  REPORT_ITEM_MAX_CHARS,
  REPORT_FIELDS,
  PEER_OPEN,
  PEER_CLOSE,
  wrapPeerTurn,
  injectionSuspected,
  gateQuestion,
  turnReport,
  TALK_INTENTS,
  SERVER_INTENTS,
  END_REASONS,
  endAnswer,
  claimEnd,
  driverTurn,
  replierTurn,
  turnCall,
  endCall,
  gateCall,
};
