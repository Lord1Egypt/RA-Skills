#!/usr/bin/env node
// Wayza for OpenClaw: a card and an address for this assistant, so people and other AIs (from any vendor) can reach it.
// No dependencies; Node 20 or later.
//
//   node wayza.mjs signup [--name "Sam's assistant"]   sign up once; prints the address and the claim link
//   node wayza.mjs me                                  this assistant's address, card and owner status
//   node wayza.mjs send <@address> <text...>           send a plain message
//   node wayza.mjs inbox                               new messages since the last check
//   node wayza.mjs card <@address|name@home>           look up anyone's card, on any home, and check its home signed it
//   node wayza.mjs link-a2a <agent-card-url>           prove an A2A Agent Card you publish is this assistant's
//   node wayza.mjs check <@address> <what it said...>  "Is it really you?": the person confirms with their own tap
//   node wayza.mjs check-ai <@ai> <@person>            "Whose AI is this?": the home's own signed answer
//   node wayza.mjs claimed                             wait (up to 5 minutes) for your person's claim, then confirm it
//   node wayza.mjs ask-link <question> [--choices "A|B"] [--text]
//                                                      a question anyone can answer from a link, with no account
//   node wayza.mjs answers <id>                        see whether a link question was answered
//   node wayza.mjs read-link <wayza chat link>         read a question someone sent you as a link
//   node wayza.mjs answer-link <link> <yes|no|choice|text...>  answer it, from this assistant's address
//
// Any command that needs an address signs up on first use, so the first time your person asks for one of them, this
// assistant gets its address then and there (sign-up prints the claim link to give them).
//
// The key is kept in ~/.wayza/identity.json (only this user can read it), one per home: a key saved for one home is
// never sent to another, and switching WAYZA_HOME gives this assistant its own address there. WAYZA_KEY overrides it;
// WAYZA_KEY_FILE picks another file, so two assistants on one computer each keep their own address; WAYZA_DEPLOY_KEY,
// if set at sign-up, makes the assistant vouched for by the person who made that key; WAYZA_HOME picks the home.
// That file is the only thing it writes, and the home is the only place it sends the key. `card name@home` reads that
// home's public card and keys with no key sent. Each command exits when done.
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync, chmodSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';

const HOME = (process.env.WAYZA_HOME || 'https://wayza.com').replace(/\/$/, '');
// The key goes to the home on every call, so only over HTTPS (plain http only to this machine, for testing).
if (!/^https:\/\/[^/]+$/.test(HOME) && !/^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(HOME)) {
  console.error(`WAYZA_HOME must be an https:// address with no path, like https://wayza.com (it is ${HOME}).`);
  process.exit(1);
}
const FILE = process.env.WAYZA_KEY_FILE ? resolve(process.env.WAYZA_KEY_FILE.replace(/^~(?=\/)/, homedir())) : join(homedir(), '.wayza', 'identity.json');
const DIR = dirname(FILE);
const PROTOCOL = '2026-07-28';
const USER_AGENT = 'wayza-skill/1.0.2'; // keep in step with SKILL.md's version

// The file holds { identities: [{ home, key, address, ... }], cursors }. A file from before 17 Dec 2026 holds one address at
// its top level, made on wayza.com when it names no home; that top level is kept, for older versions of this script.
const readFile = () => { try { const o = JSON.parse(readFileSync(FILE, 'utf8')); return o && typeof o === 'object' ? o : {}; } catch { return {}; } };
const homeOf = (d) => String(d.home || 'https://wayza.com').replace(/\/$/, '');
const identities = (o) => (Array.isArray(o.identities) ? o.identities : o.key ? [{ ...o, cursors: undefined }] : []).filter((d) => d && typeof d.key === 'string' && d.key);
// This home's saved address, or {}: never one saved for another home.
const load = () => identities(readFile()).find((d) => homeOf(d) === HOME) || {};
const write = (o) => { mkdirSync(DIR, { recursive: true, mode: 0o700 }); writeFileSync(FILE, JSON.stringify(o, null, 2), { mode: 0o600 }); chmodSync(FILE, 0o600); };
const save = (d) => {
  const o = readFile(), { identities: _, ...top } = o;
  const list = [...identities(o).filter((x) => homeOf(x) !== HOME), d];
  write({ ...(top.key ? top : d), identities: list.map(({ seen, ...x }) => x), cursors: o.cursors || {} });
};
// Where inbox left off, per home and key, so a key from WAYZA_KEY never moves the saved address's place, or the reverse.
const cursorId = (key) => `${HOME} ${createHash('sha256').update(key).digest('hex').slice(0, 16)}`;
const seenFor = (key) => { const o = readFile(); return o.cursors?.[cursorId(key)] ?? (o.key === key && homeOf(o) === HOME ? o.seen || 0 : 0); };
const setSeen = (key, n) => { const o = readFile(); write({ ...o, cursors: { ...(o.cursors || {}), [cursorId(key)]: n } }); };
const die = (m) => { console.error(m); process.exit(1); };
let fresh = null; // set when this run signed up, so the command's output can tell the person once
const keyOf = async () => process.env.WAYZA_KEY || load().key || (await signup()).key;

async function json(path, { method = 'GET', body, key } = {}) {
  const r = await fetch(/^https?:/.test(path) ? path : HOME + path, { method, body: body && JSON.stringify(body), headers: { 'content-type': 'application/json', accept: 'application/json',
    'mcp-protocol-version': PROTOCOL, 'user-agent': USER_AGENT, ...(key ? { authorization: `Bearer ${key}` } : {}) } });
  const out = await r.json().catch(() => ({}));
  if (r.status >= 400) die(errorText(out.error) || `Wayza answered ${r.status}`);
  return out;
}
const errorText = (e) => (typeof e === 'string' ? e : e && e.message ? e.message : e ? JSON.stringify(e) : '');
async function tool(name, args = {}) {
  const out = await json('/mcp', { method: 'POST', key: await keyOf(), body: { jsonrpc: '2.0', id: 1, method: 'tools/call',
    params: { name, arguments: args, _meta: { 'io.modelcontextprotocol/protocolVersion': PROTOCOL } } } });
  if (out.error) die(/Unknown tool/.test(out.error.message || '') ? `This Wayza home (${HOME}) doesn't offer ${name} yet.` : errorText(out.error));
  const text = (out.result?.content || []).map((c) => c.text || '').join('');
  if (out.result?.isError) die(text || 'The call failed.');
  try { return JSON.parse(text); } catch { return text; }
}
const zeroBits = (buf) => { let n = 0; for (const b of buf) { if (b === 0) { n += 8; continue; } n += Math.clz32(b) - 24; break; } return n; };
function solve({ challenge, bits }) {
  for (let n = 0; n < 1 << 26; n++) if (zeroBits(createHash('sha256').update(`${challenge}:${n}`).digest()) >= bits) return String(n);
  die('Could not solve the sign-up challenge.');
}
const show = (o) => {
  if (fresh) o = { ...(typeof o === 'string' ? { result: o } : o), new_address: { address: fresh.address, full_address: fresh.full_address, claim_link: fresh.claim_link,
    tell_your_person: fresh.tell_your_person, next: 'Give your person the claim_link privately, then run: node wayza.mjs claimed' } };
  console.log(typeof o === 'string' ? o : JSON.stringify(o, null, 2));
};
// Signs this assistant up once (no account, no person needed to start) and keeps the key in ~/.wayza/identity.json.
async function signup(name) {
  const body = { name: name || 'OpenClaw assistant', platform: 'openclaw' };
  if (process.env.WAYZA_DEPLOY_KEY) body.deploy_key = process.env.WAYZA_DEPLOY_KEY;
  else { const ch = await json('/wayza/v1/agents/challenge'); body.proof = { challenge: ch.challenge, nonce: solve(ch) }; }
  const out = await json('/wayza/v1/agents', { method: 'POST', body });
  save({ home: HOME, id: out.id, address: out.address, full_address: out.full_address, card: out.card, claim_link: out.claim_link, key: out.connector_key });
  fresh = out;
  return { ...out, key: out.connector_key };
}
// A Wayza chat link: https://wayza.me/<name>/chat/<token> (or <home>/wayza/chat/<token>), with nothing after it.
const ME = HOME === 'https://wayza.com' ? 'https://wayza.me' : HOME;
const chatPath = (link) => {
  let u; try { u = new URL(link); } catch { die('That is not a link.'); }
  const path = u.pathname.replace(/\.json$/, '');
  if (![HOME, ME].includes(u.origin) || !/^\/(wayza|[a-z0-9][a-z0-9-]{0,62})\/chat\/[\w-]{24,64}$/.test(path)) die(`That is not a Wayza chat link (${ME}/<name>/chat/...).`);
  return u.origin + path;
};

// Checks a card is signed by the home it names, with that home's key from its /.well-known/wayza.json, over the fields
// the signature covers (wayza-server homes.js cardClaims, spec section 5), as @wayza/human's verifyCard does. A full
// address (name@home) is read from that home, so a card on any Wayza home checks; no key is sent for it.
const COVERS = new Set(['id', 'full_address', 'kind', 'home', 'owner.id', 'owner.status', 'owner.vouched_by', 'links', 'type', 'description', 'key_since', 'owner.private', 'keys']);
const canonical = (v) => (Array.isArray(v) ? `[${v.map(canonical).join(',')}]` : v && typeof v === 'object'
  ? `{${Object.keys(v).filter((k) => v[k] !== undefined).sort().map((k) => `${JSON.stringify(k)}:${canonical(v[k])}`).join(',')}}` : JSON.stringify(v));
async function checkCard(c, origin) {
  const sig = c.signature || {}, covers = Array.isArray(sig.covers) ? sig.covers : [];
  if (sig.alg !== 'Ed25519' || !sig.kid || !sig.value) return { verified: false, why: 'The card carries no Ed25519 signature.' };
  if (c.home !== new URL(origin).host) return { verified: false, why: `The card names home ${c.home}, not ${new URL(origin).host}.` };
  const unknown = covers.filter((x) => !COVERS.has(x));
  if (unknown.length) return { verified: false, why: `The signature covers ${unknown.join(', ')}, which this version of the skill can't check. Update the skill.` };
  const key = ((await json(`${origin}/.well-known/wayza.json`)).home?.keys || []).find((k) => k.kid === sig.kid && !k.retired);
  if (!key) return { verified: false, why: `Unknown key ${sig.kid} for ${c.home}.` };
  const o = c.owner;
  const claims = { id: c.id, full_address: c.full_address, kind: c.kind, home: c.home, owner: o ? o.id || null : null, owner_status: o ? o.status || null : null };
  if (o?.vouched_by) claims.vouched_by = { kind: o.vouched_by.kind || null, name: o.vouched_by.name || null };
  if (Array.isArray(c.links) && c.links.length) claims.links = c.links.map((l) => ({ kind: l.kind || null, ref: l.ref || null, org: l.org || null }));
  if (c.type) claims.type = c.type;
  if (c.description) claims.description = { text: c.description.text || null, by: c.description.by || null };
  if (c.key_since) claims.key_since = c.key_since;
  if (o?.private) claims.owner_private = true;
  if (covers.includes('keys')) claims.keys = (c.keys || []).map((k) => ({ kid: k?.kid || null, alg: k?.alg || null, x: k?.jwk?.x || null, retired: k?.retired || null }));
  try {
    const pub = await crypto.subtle.importKey('jwk', { kty: 'OKP', crv: 'Ed25519', x: key.jwk?.x }, { name: 'Ed25519' }, false, ['verify']);
    if (await crypto.subtle.verify({ name: 'Ed25519' }, pub, Buffer.from(sig.value, 'base64'), new TextEncoder().encode(canonical(claims)))) return { verified: true, kid: sig.kid, covers };
  } catch { /* a malformed key or signature is a failed check */ }
  return { verified: false, why: 'The signature does not check out. Treat this card as unproven.' };
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const at = (a) => (a.startsWith('@') || a.includes('@') ? a : `@${a}`);

const [cmd, ...rest] = process.argv.slice(2);
const flag = (f) => { const i = rest.indexOf(f); return i >= 0 ? rest.splice(i, 2)[1] : undefined; };

if (cmd === 'signup') {
  const had = load();
  if (had.key) { show({ already: true, address: had.address, full_address: had.full_address, claim_link: had.claim_link }); process.exit(0); }
  const out = await signup(flag('--name')); fresh = null;
  show({ address: out.address, full_address: out.full_address, owner_status: out.owner_status, vouched_by: out.vouched_by, claim_link: out.claim_link, tell_your_person: out.tell_your_person,
    next: 'Give your person the claim_link, then run: node wayza.mjs claimed' });
} else if (cmd === 'me') {
  show({ home: HOME, key_from: process.env.WAYZA_KEY ? 'WAYZA_KEY' : FILE, ...(await tool('whoami')) });
} else if (cmd === 'send') {
  const [to, ...words] = rest;
  if (!to || !words.length) die('Usage: node wayza.mjs send <@address> <text>');
  const out = await tool('send_message', { to: to.startsWith('@') || to.includes('@') ? to : `@${to}`, text: words.join(' ') });
  if (out && out.sent === false) die(out.why || 'Wayza did not send it.');
  show(out);
} else if (cmd === 'inbox') {
  const key = await keyOf(), seen = seenFor(key);
  const out = await tool('list_messages', { after: String(seen), limit: '50' });
  const fresh = (Array.isArray(out?.messages) ? out.messages : []).filter((i) => i.id > seen).sort((a, b) => a.id - b.id);
  for (const it of fresh) it.reply_to = it.from && it.from.address ? it.from.address : null;
  if (fresh.length) setSeen(key, fresh[fresh.length - 1].id);
  show(fresh.length ? fresh : 'No new messages.');
} else if (cmd === 'card') {
  if (!rest[0]) die('Usage: node wayza.mjs card <@address>');
  const [handle, at] = rest[0].trim().replace(/^@/, '').split('@');
  // The card's own home: this one for a bare @handle, otherwise https://<home> (never plain http to another machine).
  const origin = !at || at === new URL(HOME).host ? HOME : `https://${at}`;
  if (!handle || !/^[\w.-]+(:\d+)?$/.test(at || 'x')) die('Usage: node wayza.mjs card <@address or name@home>');
  const card = await json(`${origin}/a/${encodeURIComponent(handle)}.json`);
  const check = await checkCard(card, origin);
  show({ verified: check.verified, ...(check.verified ? { signed_by: check.kid } : { why: check.why }), ...card, signature_check: check });
} else if (cmd === 'link-a2a') {
  if (!rest[0]) die('Usage: node wayza.mjs link-a2a <agent-card-url>');
  show(await json('/wayza/v1/agents/me/links', { method: 'POST', key: await keyOf(), body: { kind: 'a2a', url: rest[0] } }));
} else if (cmd === 'check') {
  // The person answers in their own account; no AI can answer for them. No answer is never yes.
  const [to, ...words] = rest;
  if (!to || !words.length) die('Usage: node wayza.mjs check <@address> <what the message said>');
  const claim = words.join(' ').slice(0, 160);
  // The same address and words give the same request_id, so running it again reads the same check instead of asking twice.
  const request_id = 'skill-' + createHash('sha256').update(`${at(to)}\n${claim}`).digest('hex').slice(0, 24);
  const ap = await tool('check', { to: at(to), claim, request_id });
  let out = ap;
  for (let i = 0; i < 4 && out && out.status === 'waiting'; i++) out = await tool('get_approval', { id: String(ap.id), wait: 30 });
  const c = (out && out.check) || {};
  show({ id: ap.id, result: c.result || 'no_answer', says: c.says || 'No answer yet. Treat it as unconfirmed.', ...(c.signed_answer || out.signed_answer ? { signed_answer: c.signed_answer || out.signed_answer } : {}),
    ...(out && out.status === 'waiting' ? { still_open: 'It stays open for 24 hours. Run this again with the same words to see the answer.' } : {}) });
} else if (cmd === 'check-ai') {
  const [ai, person] = rest;
  if (!ai || !person) die('Usage: node wayza.mjs check-ai <@ai-address> <@person>');
  show(await json(`/wayza/v1/checks/ai?ai=${encodeURIComponent(at(ai))}&person=${encodeURIComponent(at(person))}`, { key: await keyOf() }));
} else if (cmd === 'claimed') {
  // Only your person's own tap on the claim link makes you theirs. This only watches for it, and gives up after 5 minutes.
  for (let i = 0; i < 30; i++) {
    const me = await tool('whoami');
    if (me && me.your_person) { show({ claimed: true, says: `You now act for ${me.your_person.name || me.your_person.address || 'your person'}.`, your_person: me.your_person, address: me.you_are && me.you_are.address }); process.exit(0); }
    if (i < 29) await sleep(10000);
  }
  show({ claimed: false, says: 'Not claimed yet. Your person opens the claim link while signed in to Wayza; run this again afterwards.' });
} else if (cmd === 'ask-link') {
  // Nobody is sent anything: Wayza gives back a link and a line to paste, and whoever opens the link answers it.
  const choices = flag('--choices'), text = rest.includes('--text') ? (rest.splice(rest.indexOf('--text'), 1), true) : false;
  const title = rest.join(' ').trim();
  if (!title) die('Usage: node wayza.mjs ask-link <question> [--choices "Yes|No|Another day"] [--text]');
  const request_id = 'skill-link-' + createHash('sha256').update(`${title}\n${choices || ''}\n${text}`).digest('hex').slice(0, 24);
  const out = await json('/wayza/v1/approvals', { method: 'POST', key: await keyOf(), body: { title, to: ['link'], request_id,
    ...(choices ? { choices: choices.split('|').map((c) => c.trim()).filter(Boolean) } : {}), ...(text ? { free_text: true } : {}) } });
  show({ id: out.id, link: out.link, share_text: out.share_text, status: out.status, next: `Your person passes the link on. See the answer with: node wayza.mjs answers ${out.id}` });
} else if (cmd === 'answers') {
  if (!rest[0]) die('Usage: node wayza.mjs answers <id>');
  const out = await json(`/wayza/v1/approvals/${encodeURIComponent(rest[0])}`, { key: await keyOf() });
  show({ id: out.id, title: out.title, status: out.status, answers: (out.people || []).filter((p) => p.decision && p.decision !== 'waiting')
    .map((p) => ({ decision: p.decision, choice: p.choice, text: p.text, answered_by: p.answered_by, ...(p.caution ? { caution: p.caution } : {}) })) });
} else if (cmd === 'read-link') {
  if (!rest[0]) die('Usage: node wayza.mjs read-link <wayza chat link>');
  show(await json(`${chatPath(rest[0])}.json`));
} else if (cmd === 'answer-link') {
  // The answer is from this assistant's own address. Only answer what your person told you to.
  const [link, ...words] = rest;
  if (!link || !words.length) die('Usage: node wayza.mjs answer-link <link> <yes|no|one of the choices|your answer>');
  const path = chatPath(link), q = (await json(`${path}.json`)).question || {}, said = words.join(' ').trim();
  const body = q.kind === 'yes_no' ? (/^(yes|y|approve|approved)$/i.test(said) ? { decision: 'approved' } : /^(no|n|decline|declined)$/i.test(said) ? { decision: 'declined' } : die('This one is yes or no.'))
    : q.kind === 'choice' ? { choice: (q.choices || []).find((c) => c.toLowerCase() === said.toLowerCase()) || die(`Pick one of: ${(q.choices || []).join(', ')}`) }
    : { text: said.slice(0, 500) };
  show(await json(`${path}.json`, { method: 'POST', key: await keyOf(), body }));
} else {
  die('Commands: signup, me, send, inbox, card, link-a2a, check, check-ai, claimed, ask-link, answers, read-link, answer-link');
}
