#!/usr/bin/env node
// Clawback: the ledger and deadline engine behind the Clawback OpenClaw skill.
// Zero dependencies; runs on the Node that OpenClaw already needs.
//
// The agent does the reading (emails, receipt photos, chat) and the talking.
// This script does the parts that must be exact: date math, merchant policy rules,
// the ledger, the money totals, and scheduling OpenClaw automations.

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SKILL_DIR = path.resolve(HERE, '..');
const BUNDLED_POLICIES = path.join(SKILL_DIR, 'policies.json');

const home = () => process.env.CLAWBACK_HOME || path.join(os.homedir(), '.clawback');
const ledgerPath = () => path.join(home(), 'ledger.json');
const userPoliciesPath = () => path.join(home(), 'policies.json');
const openclawBin = () => process.env.CLAWBACK_OPENCLAW_BIN || 'openclaw';
// Which OpenClaw agent owns the reminder jobs: set by setup.sh, else inferred from the agent dir.
const agentId = () => process.env.CLAWBACK_AGENT || (process.env.OPENCLAW_AGENT_DIR ?? '').match(/agents\/([^/]+)\/agent\/?$/)?.[1];

// ───────────────────────────── dates ─────────────────────────────
// All dates are calendar days (YYYY-MM-DD). A deadline is the last day the action still counts.

const DAY = 86400000;
const isDate = (s) => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s);
const toUTC = (s) => {
  const [y, m, d] = s.split('-').map(Number);
  return Date.UTC(y, m - 1, d);
};
const fromUTC = (t) => new Date(t).toISOString().slice(0, 10);
export const addDays = (s, n) => fromUTC(toUTC(s) + n * DAY);
export const daysBetween = (a, b) => Math.round((toUTC(b) - toUTC(a)) / DAY);
export const addMonths = (s, n) => {
  const [y, m, d] = s.split('-').map(Number);
  const target = new Date(Date.UTC(y, m - 1 + n, 1));
  const last = new Date(Date.UTC(target.getUTCFullYear(), target.getUTCMonth() + 1, 0)).getUTCDate();
  target.setUTCDate(Math.min(d, last));
  return fromUTC(target.getTime());
};
export function today() {
  if (process.env.CLAWBACK_TODAY) return process.env.CLAWBACK_TODAY;
  const n = new Date();
  return `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, '0')}-${String(n.getDate()).padStart(2, '0')}`;
}
const pretty = (s) =>
  new Date(toUTC(s)).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' });

function parseDate(v, field) {
  if (v == null || v === '') return undefined;
  const s = String(v).trim();
  if (isDate(s)) return s;
  // European day-first dates: 17.12.2026 always, and 21/12/2026 when the first number can't be a month.
  const dm = s.match(/^(\d{1,2})([./-])(\d{1,2})\2(\d{4})$/);
  if (dm && (dm[2] === '.' || Number(dm[1]) > 12)) {
    const iso = `${dm[4]}-${dm[3].padStart(2, '0')}-${dm[1].padStart(2, '0')}`;
    if (isDate(iso)) return iso;
  }
  // Without a year, Date.parse("Jan 31") quietly says 2001.
  const t = /\d{4}/.test(s) ? Date.parse(s) : NaN;
  if (Number.isNaN(t)) throw new CbError('BAD_DATE', `Can't read ${field} "${s}". Use YYYY-MM-DD.`);
  const d = new Date(t);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

// ───────────────────────────── money ─────────────────────────────

// "$1,234.56", "€ 24,99", "1.234,56 €", "24.99": the last separator followed by exactly two digits is
// the decimal point. A lone comma before three digits ("1,234") is a thousands separator.
export function parseMoney(v) {
  if (v == null || v === '') return undefined;
  if (typeof v === 'number') return Math.round(v * 100) / 100;
  let t = String(v).replace(/[^0-9.,\-]/g, '');
  const dec = t.match(/[.,](\d{2})$/);
  t = dec ? `${t.slice(0, -3).replace(/[.,]/g, '')}.${dec[1]}` : t.replace(/,/g, '');
  const n = Number(t);
  return Number.isFinite(n) ? Math.round(n * 100) / 100 : undefined;
}
const SYMBOL = { USD: '$', CAD: 'CA$', AUD: 'A$', EUR: '€', GBP: '£', INR: '₹', JPY: '¥' };
export const money = (n, cur = 'USD') =>
  `${SYMBOL[cur] ?? cur + ' '}${(n ?? 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

// What an open item is worth if the user acts in time. Warranties protect value
// rather than recover it, so they don't count towards "recoverable".
export const atStake = (it) => (it.kind === 'warranty' ? 0 : it.potential ?? it.amount ?? 0);

// ───────────────────────────── errors / io ─────────────────────────────

class CbError extends Error {
  constructor(code, message, exitCode = 2) {
    super(message);
    this.code = code;
    this.exitCode = exitCode;
  }
}

function readJSON(file, fallback) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (e) {
    if (e.code === 'ENOENT') return fallback;
    throw new CbError('BAD_FILE', `${file} is not valid JSON: ${e.message}`);
  }
}
function writeJSON(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const tmp = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2) + '\n');
  fs.renameSync(tmp, file);
}

export function loadLedger() {
  const l = readJSON(ledgerPath(), null) ?? { version: 1, currency: 'USD', items: [], events: [] };
  l.items ??= [];
  l.events ??= [];
  return l;
}
export const saveLedger = (l) => writeJSON(ledgerPath(), l);

// ───────────────────────────── policies ─────────────────────────────

const norm = (s) => String(s ?? '').toLowerCase().replace(/[^a-z0-9]/g, '');

export function loadPolicies() {
  const bundled = readJSON(BUNDLED_POLICIES, { merchants: [] }).merchants ?? [];
  const user = readJSON(userPoliciesPath(), { merchants: [] }).merchants ?? [];
  // User-taught policies win over bundled ones with the same name.
  const seen = new Set(user.map((p) => norm(p.name)));
  return [...user.map((p) => ({ ...p, origin: 'taught' })), ...bundled.filter((p) => !seen.has(norm(p.name))).map((p) => ({ ...p, origin: 'bundled' }))];
}

export function findPolicy(merchant) {
  const key = norm(merchant);
  if (!key) return undefined;
  const all = loadPolicies();
  return (
    all.find((p) => norm(p.name) === key || (p.aliases ?? []).some((a) => norm(a) === key)) ??
    all.find((p) => key.includes(norm(p.name)) || norm(p.name).includes(key))
  );
}

// Holiday windows: items bought between purchased_from and purchased_to (MM-DD)
// can be returned until return_by (MM-DD), in the year after purchased_from if the
// window wraps past New Year.
export function holidayDeadline(policy, purchase) {
  const h = policy?.holiday_window;
  if (!h) return undefined;
  const y = Number(purchase.slice(0, 4));
  for (const startYear of [y, y - 1]) {
    const from = `${startYear}-${h.purchased_from}`;
    const toYear = h.purchased_to < h.purchased_from ? startYear + 1 : startYear;
    const to = `${toYear}-${h.purchased_to}`;
    if (purchase >= from && purchase <= to) {
      const byYear = h.return_by < h.purchased_from ? startYear + 1 : startYear;
      return `${byYear}-${h.return_by}`;
    }
  }
  return undefined;
}

// ───────────────────────────── obligations ─────────────────────────────

const KINDS = {
  return: { action: 'return it', verb: 'Return' },
  trial: { action: 'cancel before it renews', verb: 'Cancel' },
  price_adjust: { action: 'claim the price adjustment', verb: 'Claim' },
  rebate: { action: 'submit the rebate', verb: 'Submit' },
  refund_pending: { action: 'chase the refund', verb: 'Chase' },
  warranty: { action: 'file a warranty claim if it breaks', verb: 'Claim' },
};
const KIND_ALIASES = {
  returns: 'return', 'return-window': 'return', subscription: 'trial', 'free-trial': 'trial', free_trial: 'trial',
  'price-adjust': 'price_adjust', 'price-protection': 'price_adjust', price_protection: 'price_adjust', price_match: 'price_adjust',
  refund: 'refund_pending', 'refund-pending': 'refund_pending', guarantee: 'warranty',
};
const normKind = (k) => {
  const s = String(k ?? '').toLowerCase().trim();
  const kind = KIND_ALIASES[s] ?? s;
  if (!KINDS[kind]) throw new CbError('BAD_KIND', `Unknown kind "${k}". Use one of: ${Object.keys(KINDS).join(', ')}.`);
  return kind;
};

const makeId = (it) =>
  'cb-' + crypto.createHash('sha1').update([it.kind, norm(it.merchant), norm(it.order_id), norm(it.item)].join('|')).digest('hex').slice(0, 6);

// Loose text match for quotes: case, spacing, dashes and curly quotes don't matter.
const squash = (t) => String(t).toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/[\u2013\u2014]/g, '-').replace(/\s+/g, ' ').trim();

// A return or price-adjustment window that isn't from a known policy must come with the merchant's own
// words. This is what stops a model from filling in "30 days" when it couldn't find the real policy.
// If the source email is on disk (as the scan found it), the words must actually be in it.
function checkEvidence(it, field, scanDir) {
  const ask = `ask the user in your reply, or find the store's policy page and run: policy-set "${it.merchant}" ${it.kind === 'price_adjust' ? '--price-adjust-days' : '--days'} N --source <url> --evidence "<the page's words>"`;
  if (!it.evidence)
    throw new CbError('EVIDENCE_NEEDED', `You gave ${field} for ${it.merchant} without "evidence": the exact words from the email or receipt that state it. If the document doesn't state it, don't guess: drop ${field} and ${ask}.`, 3);
  // The quote has to state the number it backs: "30" for a 30-day window, the day for a date.
  const days = it.kind === 'price_adjust' ? it.price_adjust_days : it.return_days;
  const number = it.deadline ? String(Number(String(parseDate(it.deadline, 'deadline')).slice(8))) : days != null ? String(Number(days)) : undefined;
  if (number && !new RegExp(`(^|\\D)0?${number}(\\D|$)`).test(String(it.evidence)))
    throw new CbError('EVIDENCE_NOT_FOUND', `The evidence for ${it.merchant} doesn't state ${it.deadline ? `the date (${pretty(parseDate(it.deadline, 'deadline'))})` : `${number} days`}. Quote the words that do, or if the email doesn't state it, drop it and ${ask}.`, 3);
  const file = [it.source, scanDir && it.source && path.join(scanDir, path.basename(it.source))].find((f) => f && /\.(eml|txt|html?|md)$/i.test(f) && fs.existsSync(f));
  if (!file) return undefined;
  const raw = fs.readFileSync(file, 'utf8');
  const decoded = parseEmail(raw);
  // The raw file, plus its decoded text when it's a real MIME email (base64, quoted-printable, HTML).
  const text = squash(decoded.mime ? `${decoded.headers.subject ?? ''}\n${decoded.body}` : raw);
  const quotes = String(it.evidence).split(/\.\.\.|\u2026/).map((q) => squash(q).replace(/^["']|["']$/g, '').trim()).filter(Boolean);
  const missing = quotes.find((q) => !text.includes(q));
  if (missing) throw new CbError('EVIDENCE_NOT_FOUND', `"${missing}" isn't in ${path.basename(file)}. Quote the email exactly, or if it doesn't state ${field}, drop it and ${ask}.`, 3);
  // The words are real, but are they still true? A later email from the same store about the same
  // terms ("holiday returns now end Jan 10") wins over the receipt, unless it says the same thing.
  const newest = laterTerms(file, it)[0];
  const stale = newest && quotes.find((q) => !squash(newest.text).includes(q));
  if (stale) {
    const terms = it.kind === 'price_adjust' ? 'price adjustments' : 'returns';
    throw new CbError('EVIDENCE_STALE', `${path.basename(file)} isn't ${it.merchant}'s latest word on ${terms}: ${newest.file} (${newest.date}) came later, talks about ${terms} too, and doesn't say "${stale}". Read ${newest.file}. If it changes the terms, quote it instead, with "source": "${newest.file}". If you can't tell whether it applies to this order, drop ${field} and ${ask}.`, 3);
  }
  const other = !userSaid(it) && contradicts(file, it);
  if (other)
    throw new CbError('EVIDENCE_CONFLICT', `Two emails from ${it.merchant} disagree, and neither is newer (${other.why}): ${path.basename(file)} says "${String(it.evidence).trim()}", ${other.file} says "${other.said}". Don't pick one. List this item as UNKNOWN, quote both, and ask the user in your reply which one applies. When they answer, add it again quoting that email, with applies_said: "<their words>".`, 3);
  return file;
}

// The user's own answer about which email applies to this order.
const userSaid = (it) => (typeof it.applies_said === 'string' ? it.applies_said.trim() : '');

// Words in an email that set or change a store's terms for returns or price adjustments.
const TERMS = {
  return: /\breturn(s|ed|able)?\b[^\n.]{0,80}?(\b\d+\s*-?\s*days?\b|\buntil\b|\bthrough\b|\bwindow\b|\bpolicy\b|\bno longer\b|\bextended\b|\bclos(e|es|ed|ing)\b|\bends?\b|\b(by|before)\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b|\b\d{4}-\d{2}-\d{2}\b)|\bfinal sale\b/i,
  price_adjust: /price (protection|adjustment|match|guarantee)|refund the difference/i,
};

const orderIds = (text) => [...new Set([
  ...[...String(text).matchAll(/order\s*(?:#|no\.?|number|id)\s*[:.]?\s*((?=[A-Z-]*\d)[A-Z0-9][A-Z0-9-]{4,})/gi)].map((m) => m[1]),
  // "Your order 0412007719934500218-5521907 has been delivered": a long number right after "order".
  ...[...String(text).matchAll(/\border\s+([0-9][0-9-]{5,}[0-9])\b/gi)].map((m) => m[1]),
])];

// Emails in the same folder, from the same store, sent after this one (or before it, with earlier),
// that talk about the same terms, newest first. An email about a different order doesn't count: its terms
// are its own. A later store-wide email with no order can change an order's terms. An earlier store-wide one
// counts only against another store-wide email, so a new order's own terms don't "replace" an old announcement.
function laterTerms(file, it, { earlier = false } = {}) {
  const src = original(file);
  const root = domainRoot(src.from);
  if (!root || Number.isNaN(src.at)) return [];
  const terms = TERMS[it.kind === 'price_adjust' ? 'price_adjust' : 'return'];
  const ours = new Set([it.order_id, ...src.ids].filter(Boolean).map(norm));
  const storeWide = !earlier || !aboutOrder(src, it);
  return neighbours(file)
    .filter((e) => (earlier ? e.at < src.at : e.at > src.at) && domainRoot(e.from) === root && terms.test(e.text) && (e.ids.some((i) => ours.has(norm(i))) || (storeWide && !e.ids.length)))
    .sort((a, b) => b.at - a.at);
}

const neighbours = (file) => fs.readdirSync(path.dirname(file))
  .filter((f) => /\.(eml|txt|html?|md)$/i.test(f) && f !== path.basename(file))
  .map((f) => original(path.join(path.dirname(file), f)));

// Is this email about one purchase (it has an order number, or names this product or its price), rather
// than a store-wide announcement?
const aboutOrder = (e, it) => e.ids.length > 0 || [it.order_id, it.item, it.amount != null && Number(it.amount).toFixed(2)]
  .some((v) => v && squash(e.text).includes(squash(v)));

// The window a line of an email states, as a date and as short words: "until January 10" → Jan 10, and
// "within 30 days" → 30 days after the purchase. A date without a year is the next one after the email.
function windowIn(line, it, at) {
  const found = line.match(/\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}(?:, \d{4})?\b|\b\d{4}-\d{2}-\d{2}\b/i)?.[0] ?? line.match(DATE_DAY_FIRST)?.[0];
  if (found) {
    const sent = Number.isNaN(at) ? it.purchase_date ?? today() : new Date(at).toISOString().slice(0, 10);
    const inYear = (y) => isoOrUndefined(`${found}, ${y}`);
    const year = Number(sent.slice(0, 4));
    const date = /\d{4}/.test(found) ? isoOrUndefined(found) : inYear(year) >= sent ? inYear(year) : inYear(year + 1);
    if (date) return { date, was: pretty(date).replace(/^\w+, /, '') };
  }
  const days = /\b(business|working) days?\b|\bprocess/i.test(line) ? undefined : line.match(/\b(\d+)\s*-?\s*days?\b/i);
  if (!days) return undefined;
  return { days: Number(days[1]), was: days[0].replace(/\s*-\s*/, ' '), ...(it.purchase_date ? { date: addDays(it.purchase_date, Number(days[1])) } : {}) };
}

// An email that contradicts the quoted one when neither is known to be newer: both were sent at the same
// moment, or one has no date. There is no right one to pick, so the user has to say which applies.
// The order's own email beats a store-wide one, and a window that ended before the purchase isn't about it.
function contradicts(file, it) {
  const src = original(file);
  const root = domainRoot(src.from);
  if (!root) return undefined;
  const terms = TERMS[it.kind === 'price_adjust' ? 'price_adjust' : 'return'];
  const ours = new Set([it.order_id, ...src.ids].filter(Boolean).map(norm));
  const own = aboutOrder(src, it);
  const days = it.kind === 'price_adjust' ? it.price_adjust_days : it.return_days;
  const quoted = it.deadline ? parseDate(it.deadline, 'deadline') : it.purchase_date ? addDays(it.purchase_date, Number(days)) : undefined;
  for (const e of neighbours(file)) {
    if (!(Number.isNaN(e.at) || Number.isNaN(src.at) || e.at === src.at)) continue;
    if (domainRoot(e.from) !== root || !(e.ids.some((i) => ours.has(norm(i))) || (!own && !e.ids.length))) continue;
    const said = e.text.split('\n').map((l) => l.trim()).filter((l) => terms.test(l))
      .map((line) => ({ line, ...windowIn(line, it, e.at) }))
      .filter((w) => w.was && !(w.date && it.purchase_date && w.date < it.purchase_date));
    if (!said.length || said.some((w) => (w.date && w.date === quoted) || (w.days != null && w.days === Number(days)))) continue;
    return { file: e.file, said: said[0].line, why: e.at === src.at ? 'they were sent at the same time' : `${Number.isNaN(e.at) ? e.file : src.file} has no date` };
  }
  return undefined;
}

// When the quoted email replaced something an earlier email from the store said, the deadline's "why"
// says so, with the quotes, so the user hears that the date moved instead of the agent choosing quietly.
// A date that moved more than once keeps the whole trail, newest first, in `before`: the list line and
// reminders stay short ("moved from Jan 20"), and the why still shows what the receipt first promised.
function replaced(file, it) {
  const terms = TERMS[it.kind === 'price_adjust' ? 'price_adjust' : 'return'];
  const src = original(file);
  const seen = [squash(src.text)];
  // Does the quoted (newer) email name this order? A store-wide email may not cover every order.
  // Anywhere in it counts ("Order LH-20411: ...", "your order LH-20411"), not only an "Order number:" line.
  const named = !!it.order_id && src.ids.some((i) => norm(i) === norm(it.order_id)) || (!!it.order_id && squash(src.text).includes(squash(it.order_id)));
  const trail = [];
  for (const e of laterTerms(file, it, { earlier: true })) {
    const said = e.text.split('\n').map((l) => l.trim()).find((l) => /\d/.test(l) && terms.test(l) && !seen.some((t) => t.includes(squash(l))));
    if (!said) continue;
    seen.push(squash(said));
    // What the old terms were, short enough for a list line or a reminder: "Jan 31" or "30 days".
    const { date, was } = windowIn(said, it, e.at) ?? {};
    // A store-wide email only counts if it gives a window this purchase could fall in (not last season's).
    if (!e.ids.length && !(date && !(it.purchase_date && date < it.purchase_date))) continue;
    trail.push({ file: e.file, on: new Date(e.at).toISOString().slice(0, 10), said, ...(was ? { was } : {}), ...(date ? { was_on: date } : {}) });
  }
  if (!trail.length) return undefined;
  const [last, ...before] = trail;
  return { ...last, ...(before.length ? { before } : {}), named };
}

// The CLI's own text (list lines and the reminders it sends with no model) says a date moved, so the
// user hears it even when an agent's reply leaves it out.
const movedNote = (it) => it.replaces ? `date moved${it.replaces.was ? ` from ${it.replaces.was}` : ''} by a later email` : '';
// A later date that wasn't applied, because the email giving it doesn't name this order.
const heldNote = (it) => it.held ? `a later email says ${pretty(it.held.later).replace(/^\w+, /, '')} but doesn't name this order; ask before relying on it` : '';
const warnNote = (it) => [movedNote(it), heldNote(it)].filter(Boolean).join('; ');

// Who sent an email and when. A forwarded email counts as the original, with its own sender and date:
// forwarding an old receipt today doesn't make its terms new.
function original(file) {
  const raw = fs.readFileSync(file, 'utf8');
  const { headers, body, mime } = parseEmail(raw);
  const fwd = (mime ? body : raw).match(/-{2,}\s*Forwarded message\s*-{2,}\s*\n([\s\S]*)/i)?.[1];
  const inner = (name) => fwd?.match(new RegExp(`^\\s*${name}:\\s*(.+)$`, 'im'))?.[1].trim();
  const from = (fwd && inner('From')) || headers.from;
  const date = (fwd && inner('Date')) || headers.date;
  const text = `${headers.subject ?? ''}\n${body}`;
  return { file: path.basename(file), from, date, at: Date.parse(String(date ?? '').replace(/\s+at\s+/i, ' ')), text, ids: orderIds(text) };
}

// Works out the deadline, and records in plain words how it got there, so the
// agent can explain it and the user can check it.
export function computeDeadline(it, now = today(), opts = {}) {
  const r = deadlineFromTerms(it, now, opts);
  const prev = r.replaces;
  if (!prev?.was_on || r.deadline <= prev.was_on) return r;
  // A later date is the risky direction: wrongly trusting an extension is how a refund is missed.
  // If the email giving it doesn't name this order, it may not cover it, so the item keeps the
  // earlier date (an early reminder costs nothing, a late one costs the refund) until the user says
  // the extension applies, quoted in applies_said.
  const confirmed = userSaid(it);
  if (prev.named || confirmed)
    return confirmed && !prev.named ? { ...r, basis: `${r.basis} (you confirmed it covers this order: "${confirmed}")` } : r;
  // Holding a date that is already gone would file the item as missed. Only the user can say if it is.
  if (prev.was_on < now)
    throw new CbError('EVIDENCE_CONFLICT', `${prev.file} gave ${it.merchant} until ${pretty(prev.was_on)}, which has already passed. A later email says ${pretty(r.deadline)} but doesn't name this order, so it may not cover it. Don't pick one: ask the user in your reply whether the later date covers this order. If they say it does, add it again with applies_said: "<their words>".`, 3);
  return {
    deadline: prev.was_on,
    basis: `${r.basis}. Holding ${pretty(prev.was_on)}: that email gives a later date (${pretty(r.deadline)}) but doesn't name this order, so it may not cover it. Ask the user; if they say it does, add it again with applies_said: "<their words>"`,
    held: { later: r.deadline, ...(it.source ? { file: path.basename(String(it.source)) } : {}) },
    // The date it holds may itself have moved (Jan 31 → Jan 10, then a vague "now Jan 25"): keep that.
    replaces: prev.before?.length ? { ...prev.before[0], ...(prev.before.length > 1 ? { before: prev.before.slice(1) } : {}) } : undefined,
  };
}

function deadlineFromTerms(it, now, { scanDir } = {}) {
  const stated = it.kind === 'return' ? (it.deadline ? 'a deadline' : it.return_days != null ? 'return_days' : undefined)
    : it.kind === 'price_adjust' ? (it.deadline ? 'a deadline' : it.price_adjust_days != null ? 'price_adjust_days' : undefined) : undefined;
  const file = stated ? checkEvidence(it, stated, scanDir) : undefined;
  const replaces = file ? replaced(file, it) : undefined;
  const other = file && userSaid(it) ? contradicts(file, it) : undefined;
  const picked = other ? ` (${other.file} says "${other.said}", and neither is newer; you said: "${userSaid(it)}")` : '';
  const says = it.evidence ? `the merchant says: "${String(it.evidence).trim().replace(/^["']|["']$/g, '')}"${picked}${replaces ? `, which replaces what ${replaces.file} said on ${pretty(replaces.on)}: "${replaces.said}"${(replaces.before ?? []).map((b) => `, which itself replaced what ${b.file} said on ${pretty(b.on)}: "${b.said}"`).join('')}` : ''}` : undefined;
  if (it.deadline) return { deadline: parseDate(it.deadline, 'deadline'), basis: it.deadline_basis ?? says ?? 'date stated by the merchant', replaces };
  const purchase = parseDate(it.purchase_date, 'purchase_date') ?? now;
  const policy = findPolicy(it.merchant);
  const cite = !policy ? ''
    : policy.origin !== 'taught' ? ` (known policy${policy.source ? `: ${policy.source}` : ''})`
    // The page can change later, so the why (saved with the item) says when it said this.
    : policy.evidence ? ` (the store's policy says: "${policy.evidence}"${policy.source ? `, ${policy.source}` : ''}${policy.learned_at ? `, read ${pretty(policy.learned_at)}` : ''})`
    : /^user\b/i.test(policy.source ?? '') ? ` (you told me${policy.user_said ? `: "${policy.user_said}"` : ''})`
    : ` (policy you taught me${policy.source ? `: ${policy.source}` : ''})`;

  switch (it.kind) {
    case 'return': {
      const days = it.return_days ?? policy?.return_days;
      if (days == null) throw new CbError('POLICY_UNKNOWN', `I don't know ${it.merchant}'s return window. Don't guess and don't set it yourself: list it as UNKNOWN and ask the user in your reply, or find the store's own policy page and run: policy-set "${it.merchant}" --days N --source <url> --evidence "<the page's words>".`, 3);
      let deadline = addDays(purchase, Number(days));
      let basis = `${days}-day return window from ${pretty(purchase)}${it.return_days != null ? ` (${says})` : cite}`;
      const moved = it.return_days != null ? replaces : undefined;
      // Bought inside the holiday range? Then the holiday date is the deadline, as the policy says,
      // even when it falls before the normal window would end: a reminder that's early costs
      // nothing, one that's late costs the refund.
      const hol = it.return_days == null ? holidayDeadline(policy, purchase) : undefined;
      if (hol) {
        deadline = hol;
        basis = `holiday return window: bought ${pretty(purchase)}, returnable until ${pretty(hol)}${cite}`;
      }
      return { deadline, basis, replaces: hol ? undefined : moved };
    }
    case 'trial': {
      const start = parseDate(it.start_date, 'start_date') ?? purchase;
      const renews = parseDate(it.renews_on, 'renews_on') ?? (it.trial_days != null ? addDays(start, Number(it.trial_days)) : undefined);
      if (!renews) throw new CbError('MISSING_FIELD', 'A trial needs renews_on, or trial_days with start_date.');
      return { deadline: addDays(renews, -1), basis: `renews ${pretty(renews)}, so cancel by the day before` };
    }
    case 'price_adjust': {
      const days = it.price_adjust_days ?? policy?.price_adjust_days;
      if (days == null) throw new CbError('POLICY_UNKNOWN', `I don't know ${it.merchant}'s price-adjustment window. Don't guess and don't set it yourself: list it as UNKNOWN and ask the user in your reply, or find the store's own policy page and run: policy-set "${it.merchant}" --price-adjust-days N --source <url> --evidence "<the page's words>".`, 3);
      return { deadline: addDays(purchase, Number(days)), basis: `${days}-day price-adjustment window from ${pretty(purchase)}${it.price_adjust_days != null ? ` (${says})` : cite}`, replaces: it.price_adjust_days != null ? replaces : undefined };
    }
    case 'warranty': {
      const months = it.warranty_months ?? policy?.warranty_months;
      if (months == null) throw new CbError('MISSING_FIELD', 'A warranty needs warranty_months (or a deadline).');
      return { deadline: addDays(addMonths(purchase, Number(months)), -1), basis: `${months}-month warranty from ${pretty(purchase)}` };
    }
    case 'refund_pending': {
      const due = parseDate(it.expected_by, 'expected_by') ?? addDays(purchase, 14);
      return { deadline: due, basis: it.expected_by ? 'refund promised by this date' : 'no date promised; chasing after 14 days' };
    }
    case 'rebate':
      throw new CbError('MISSING_FIELD', 'A rebate needs its submit-by date as deadline.');
  }
}

const FIELDS = ['kind', 'merchant', 'item', 'amount', 'potential', 'currency', 'order_id', 'purchase_date', 'start_date', 'renews_on',
  'trial_days', 'return_days', 'price_adjust_days', 'warranty_months', 'expected_by', 'deadline', 'deadline_basis', 'evidence', 'contact', 'source', 'notes', 'current_price', 'applies_said'];

export function addItem(ledger, raw, now = today()) {
  if (!raw || typeof raw !== 'object') throw new CbError('BAD_INPUT', 'Each item must be a JSON object.');
  const it = {};
  for (const f of FIELDS) if (raw[f] !== undefined && raw[f] !== null && raw[f] !== '') it[f] = raw[f];
  if (!it.merchant) throw new CbError('MISSING_FIELD', 'merchant is required.');
  it.kind = normKind(it.kind ?? 'return');
  for (const f of ['amount', 'potential', 'current_price']) if (it[f] !== undefined) it[f] = parseMoney(it[f]);
  for (const f of ['purchase_date', 'start_date', 'renews_on', 'expected_by']) if (it[f] !== undefined) it[f] = parseDate(it[f], f);
  if (it.kind === 'price_adjust' && it.potential === undefined && it.amount != null && it.current_price != null)
    it.potential = Math.max(0, Math.round((it.amount - it.current_price) * 100) / 100);
  it.currency = (it.currency ?? ledger.currency ?? 'USD').toUpperCase();

  const { deadline, basis, replaces, held } = computeDeadline(it, now, { scanDir: ledger.scan_dir });
  it.deadline = deadline;
  it.deadline_basis = basis;
  it.replaces = replaces;
  it.held = held;
  it.action = KINDS[it.kind].action;
  // The same product on the same order is one item, even when it's named a little differently
  // ("Barista Pro Espresso Machine" vs "Barista Pro Espresso Machine, Brushed Steel").
  const twin = (it.kind === 'return' || it.kind === 'price_adjust') && it.order_id
    && ledger.items.find((x) => x.kind === it.kind && x.status === 'open' && sameProduct(x, it));
  it.id = twin ? twin.id : makeId(it);

  const existing = ledger.items.find((x) => x.id === it.id);
  if (existing) {
    Object.assign(existing, it, { status: existing.status, added_at: existing.added_at });
    return { item: existing, created: false };
  }
  const item = { ...it, status: 'open', added_at: now };
  ledger.items.push(item);
  ledger.events.push({ at: now, id: item.id, type: 'added' });
  return { item, created: true };
}

// Open items whose deadline has passed become "missed" and their money counts as lost.
// A late refund isn't lost, it's overdue: it stays open so the agent keeps chasing it.
export function refresh(ledger, now = today()) {
  const changed = [];
  for (const it of ledger.items) {
    if (it.status === 'open' && it.kind !== 'refund_pending' && it.deadline < now) {
      it.status = 'missed';
      it.closed_at = now;
      ledger.events.push({ at: now, id: it.id, type: 'missed', amount: atStake(it) });
      changed.push(it);
    }
  }
  return changed;
}

// A return and a price adjustment on the same purchase are alternatives (you either send it
// back or get the difference), so only the bigger one counts towards "recoverable".
// A return and a price adjustment on the same product are two ways to get the same money back: you
// do one or the other. Different products on one order are separate money.
const sameProduct = (a, b) => {
  if (norm(a.merchant) !== norm(b.merchant) || norm(a.order_id) !== norm(b.order_id)) return false;
  if (!a.item || !b.item) return true;
  const [x, y] = [squash(a.item), squash(b.item)];
  return x.includes(y) || y.includes(x);
};

// Sum what's at stake, counting a return and its price adjustment once (the larger of the two).
const atStakeTotal = (items) => {
  const returns = items.filter((i) => i.kind === 'return');
  let sum = 0;
  for (const it of items) {
    const ret = it.kind === 'price_adjust' && returns.find((r) => sameProduct(r, it));
    sum += ret ? Math.max(0, atStake(it) - atStake(ret)) : atStake(it);
  }
  return sum;
};

// The currency totals are shown in: the one every item shares (a ledger of euro items shouldn't total
// in dollars), else the ledger's default (USD).
export function ledgerCurrency(ledger) {
  const used = new Set(ledger.items.map((i) => i.currency).filter(Boolean));
  return used.size === 1 ? [...used][0] : (ledger.currency ?? 'USD');
}

export function totals(ledger) {
  const t = { recoverable: 0, recovered: 0, lost: 0, open: 0, done: 0, missed: 0, skipped: 0 };
  for (const it of ledger.items) {
    t[it.status] = (t[it.status] ?? 0) + 1;
    if (it.status === 'done') t.recovered += it.recovered ?? 0;
  }
  t.recoverable = atStakeTotal(ledger.items.filter((i) => i.status === 'open'));
  t.lost = atStakeTotal(ledger.items.filter((i) => i.status === 'missed'));
  for (const k of ['recoverable', 'recovered', 'lost']) t[k] = Math.round(t[k] * 100) / 100;
  return t;
}

export function bucket(it, now = today()) {
  const d = daysBetween(now, it.deadline);
  if (d < 0) return 'overdue';
  if (d === 0) return 'today';
  if (d <= 2) return 'soon';
  if (d <= 7) return 'week';
  return 'later';
}

const getItem = (ledger, id) => {
  const it = ledger.items.find((x) => x.id === id || x.id === `cb-${id}`);
  if (!it) throw new CbError('NOT_FOUND', `No item ${id}. Run "list" to see ids.`);
  return it;
};

function when(it, now) {
  const d = daysBetween(now, it.deadline);
  if (d < 0) return `${-d} day${d === -1 ? '' : 's'} overdue`;
  if (d === 0) return 'last day is TODAY';
  if (d === 1) return 'last day is tomorrow';
  return `${d} days left (by ${pretty(it.deadline)})`;
}
function worth(it) {
  const cur = it.currency;
  if (it.kind === 'trial') return it.amount != null ? `${money(it.amount, cur)} renewal` : 'renewal charge';
  if (it.kind === 'price_adjust') return it.potential ? `${money(it.potential, cur)} back` : 'price drop';
  if (it.kind === 'warranty') return it.amount != null ? `covers ${money(it.amount, cur)}` : 'coverage';
  return it.amount != null ? money(it.amount, cur) : '';
}
// The item name without a repeated merchant prefix ("Glimmerstream Premium" from Glimmerstream).
const itemName = (it) => {
  if (!it.item) return '';
  const m = String(it.merchant ?? '');
  return it.item.toLowerCase().startsWith(m.toLowerCase() + ' ') ? it.item.slice(m.length + 1) : it.item;
};
export const line = (it, now = today()) =>
  `${it.id}  ${KINDS[it.kind].verb} · ${it.merchant}${itemName(it) ? ` — ${itemName(it)}` : ''}${worth(it) ? ` (${worth(it)})` : ''} · ${when(it, now)}${warnNote(it) ? ` · ⚠️ ${warnNote(it)}` : ''}`;

// ───────────────────────────── commands ─────────────────────────────

function cmdAdd(args) {
  let src = args.data ?? (args.file ? fs.readFileSync(args.file, 'utf8') : undefined);
  if (src === '-' || (src === undefined && !process.stdin.isTTY)) src = fs.readFileSync(0, 'utf8');
  if (!src) throw new CbError('BAD_INPUT', 'Pass the item as --data \'{"kind":"return",...}\', --file item.json, or on stdin.');
  let parsed;
  try {
    parsed = JSON.parse(src);
  } catch (e) {
    throw new CbError('BAD_INPUT', `Item is not valid JSON: ${e.message}`);
  }
  const ledger = loadLedger();
  const now = today();
  const out = [];
  const errors = [];
  for (const raw of Array.isArray(parsed) ? parsed : [parsed]) {
    try {
      out.push(addItem(ledger, raw, now));
    } catch (e) {
      if (!(e instanceof CbError)) throw e;
      errors.push({ merchant: raw?.merchant, item: raw?.item, code: e.code, message: e.message });
    }
  }
  refresh(ledger, now);
  saveLedger(ledger);
  const gaps = untracked(ledger).filter((h) => !errors.some((e) => e.merchant && norm(e.merchant) === norm(h.merchant)));
  if (args.json) return print({ added: out.map((o) => ({ ...o.item, created: o.created })), errors, not_tracked: gaps });
  for (const o of out) print(`${o.created ? 'Added' : 'Updated'} ${line(o.item, now)}\n  why: ${o.item.deadline_basis}`);
  for (const e of errors) print(`NEEDS INPUT [${e.code}] ${e.merchant ?? ''}${e.item ? ` — ${e.item}` : ''}: ${e.message}`);
  if (gaps.length) {
    print(`NOT TRACKED YET: the last scan found ${gaps.length === 1 ? 'this' : 'these'}, and nothing covers ${gaps.length === 1 ? 'it' : 'them'}. Add ${gaps.length === 1 ? 'it' : 'each one'}, or if the user says it doesn't matter, run ignore <file>.`);
    for (const h of gaps) print(`• ${untrackedLine(h)}`);
  }
  // Exit 3 whenever the user has to supply something, even if other items in the batch were saved.
  if (errors.some((e) => /^(POLICY_UNKNOWN|EVIDENCE_)/.test(e.code))) process.exitCode = 3;
  else if (errors.length) process.exitCode = out.length ? 0 : 2;
}

function cmdList(args) {
  const ledger = loadLedger();
  const now = today();
  refresh(ledger, now);
  saveLedger(ledger);
  const status = args.status ?? 'open';
  const items = ledger.items.filter((i) => status === 'all' || i.status === status).sort((a, b) => a.deadline.localeCompare(b.deadline));
  if (args.json) return print(items);
  if (!items.length) return print(status === 'open' ? 'Nothing open. Every deadline is handled.' : `No ${status} items.`);
  for (const it of items) print(`${status === 'all' ? `[${it.status}] ` : ''}${line(it, now)}`);
}

function cmdDue(args) {
  const ledger = loadLedger();
  const now = today();
  refresh(ledger, now);
  saveLedger(ledger);
  const within = Number(args.within ?? 7);
  const items = ledger.items
    .filter((i) => i.status === 'open' && daysBetween(now, i.deadline) <= within)
    .sort((a, b) => a.deadline.localeCompare(b.deadline));
  if (args.json) return print(items);
  if (!items.length) return print(`Nothing due in the next ${within} days.`);
  for (const it of items) print(line(it, now));
}

export function digest(ledger, now = today(), { within = 14 } = {}) {
  const newlyMissed = refresh(ledger, now);
  const t = totals(ledger);
  const cur = ledgerCurrency(ledger);
  const open = ledger.items.filter((i) => i.status === 'open').sort((a, b) => a.deadline.localeCompare(b.deadline));
  const groups = { overdue: [], today: [], soon: [], week: [], later: [] };
  for (const it of open) groups[bucket(it, now)].push(it);
  const out = [`🦞 Clawback · ${pretty(now)}`, `${money(t.recoverable, cur)} still recoverable · ${money(t.recovered, cur)} clawed back · ${money(t.lost, cur)} lost`];
  const section = (title, items, limit = Infinity) => {
    if (!items.length) return;
    out.push('', title);
    for (const it of items.slice(0, limit)) out.push(`• ${line(it, now)}`);
    if (items.length > limit) out.push(`• …and ${items.length - limit} more`);
  };
  if (newlyMissed.length) section('💸 MISSED since last check', newlyMissed);
  section('⏰ OVERDUE — chase now', groups.overdue);
  section('🔴 TODAY', groups.today);
  section('🟠 NEXT 2 DAYS', groups.soon);
  section('🟡 THIS WEEK', groups.week);
  section(`🟢 LATER`, groups.later.filter((i) => daysBetween(now, i.deadline) <= within), 3);
  const gaps = untracked(ledger);
  if (gaps.length) {
    out.push('', '📥 FOUND IN YOUR INBOX, NOT TRACKED YET');
    for (const h of gaps) out.push(`• ${untrackedLine(h)}`);
  }
  if (!open.length) out.push('', gaps.length ? 'Nothing open yet.' : 'Nothing open. Every deadline is handled. ✨');
  return out.join('\n');
}

function cmdDigest(args) {
  const ledger = loadLedger();
  const before = ledger.items.filter((i) => i.status === 'open').length;
  const text = digest(ledger, today(), { within: Number(args.within ?? 30) });
  saveLedger(ledger);
  // --silent (used by scheduled jobs): nothing open and nothing newly missed → OpenClaw's silence token.
  const quiet = !before && !ledger.items.some((i) => i.status === 'open');
  print(args.silent && quiet ? SILENT : text);
}

async function cmdClose(args, status) {
  const ledger = loadLedger();
  const now = today();
  const it = getItem(ledger, args._[0]);
  if (it.status !== 'open' && it.status !== 'missed') throw new CbError('ALREADY_CLOSED', `${it.id} is already ${it.status}.`);
  it.status = status;
  it.closed_at = now;
  if (status === 'done') it.recovered = parseMoney(args.recovered) ?? atStake(it);
  if (args.reason) it.close_reason = String(args.reason);
  ledger.events.push({ at: now, id: it.id, type: status, amount: it.recovered });
  // Sent it back? Then its price-adjustment window no longer matters.
  const retired = [];
  if (status === 'done' && it.kind === 'return')
    for (const pa of ledger.items.filter((x) => x.kind === 'price_adjust' && x.status === 'open' && sameProduct(x, it))) {
      pa.status = 'skipped';
      pa.closed_at = now;
      pa.close_reason = `returned instead (${it.id})`;
      ledger.events.push({ at: now, id: pa.id, type: 'skipped' });
      retired.push(pa);
    }
  saveLedger(ledger); // the close counts even if the gateway is slow or down
  const [cancelled] = await Promise.all([cancelReminders(it), ...retired.map(cancelReminders)]);
  saveLedger(ledger);
  const t = totals(ledger);
  const tail = cancelled ? ` (${cancelled} reminder${cancelled === 1 ? '' : 's'} cancelled)` : '';
  if (status === 'done') print(`✅ ${it.id} done — ${money(it.recovered, it.currency)} clawed back. Total recovered: ${money(t.recovered, ledgerCurrency(ledger))}.${tail}`);
  else print(`👍 ${it.id} skipped (keeping it). ${money(t.recoverable, ledgerCurrency(ledger))} still recoverable.${tail}`);
}

// OpenClaw drops a scheduled job's output when it is exactly this token.
const SILENT = 'NO_REPLY';

// What a scheduled reminder says when it fires. NOTHING_TO_DO means stay quiet.
export function remindText(it, now = today()) {
  if (!it || it.status !== 'open') return 'NOTHING_TO_DO';
  const d = daysBetween(now, it.deadline);
  const what = `${it.merchant}${itemName(it) ? ` ${itemName(it)}` : ''}`;
  const w = `${worth(it) ? ` (${worth(it)})` : ''}${warnNote(it) ? ` (⚠️ ${warnNote(it)})` : ''}`;
  if (d < 0 && it.kind === 'refund_pending') return `⏰ ${what}${w}: the refund was due ${pretty(it.deadline)} and hasn't been marked received. Want me to draft a follow-up? [${it.id}]`;
  if (d < 0) return 'NOTHING_TO_DO';
  if (d === 0) return `🔴 Last day to ${it.action ?? KINDS[it.kind].action}: ${what}${w}. Want me to draft it now? [${it.id}]`;
  if (d <= 2) return `🟠 ${d} day${d === 1 ? '' : 's'} left to ${it.action ?? KINDS[it.kind].action}: ${what}${w}. [${it.id}]`;
  return `🟡 Heads-up: ${d} days left to ${it.action ?? KINDS[it.kind].action}: ${what}${w}, by ${pretty(it.deadline)}. [${it.id}]`;
}

function cmdRemind(args) {
  const ledger = loadLedger();
  const now = today();
  refresh(ledger, now);
  saveLedger(ledger);
  const it = ledger.items.find((x) => x.id === args._[0] || x.id === `cb-${args._[0]}`);
  const text = remindText(it, now);
  print(args.silent && text === 'NOTHING_TO_DO' ? SILENT : text);
}

const shellLine = (argv) => `$ ${openclawBin()} ${argv.map((a) => (/[\s"'*$]/.test(a) ? JSON.stringify(a) : a)).join(' ')}`;

function runOpenclaw(argv) {
  return new Promise((resolve, reject) =>
    execFile(openclawBin(), argv, { encoding: 'utf8', maxBuffer: 8 << 20 }, (e, stdout, stderr) =>
      e ? reject(new CbError('OPENCLAW_FAILED', `openclaw ${argv.slice(0, 2).join(' ')} failed: ${(stderr || e.message || '').toString().trim()}`, 1)) : resolve(stdout.trim()),
    ),
  );
}

// Each openclaw CLI call takes a second or two, so run several at once.
async function inParallel(items, fn, width = 6) {
  const queue = [...items];
  await Promise.all(Array.from({ length: Math.min(width, queue.length) }, async () => {
    while (queue.length) await fn(queue.shift());
  }));
}

const jobId = (out) => {
  try {
    const j = JSON.parse(out); // plain job, or { created, job } when a declaration key is used
    return j.job?.id ?? j.id;
  } catch {
    return out.match(/[0-9a-f]{8}-[0-9a-f-]{27}/i)?.[0];
  }
};

// A handled item's pending reminders would only fire to stay silent, so cancel them.
async function cancelReminders(it) {
  let n = 0;
  const pending = (it.reminders ?? []).filter((r) => r.job && !r.cancelled && new Date(r.at) > new Date());
  await inParallel(pending, async (r) => {
    try {
      await runOpenclaw(['automations', 'remove', r.job]);
      r.cancelled = true;
      n++;
    } catch {
      // Best effort: if the job is gone or the gateway is down, the reminder still stays quiet.
    }
  });
  return n;
}

// Local wall-clock time on a calendar day, as an ISO instant.
const localISO = (date, hhmm) => {
  const [y, m, d] = date.split('-').map(Number);
  const [h, mi] = hhmm.split(':').map(Number);
  return new Date(y, m - 1, d, h, mi).toISOString();
};

export function reminderPlan(it, now = today(), time = '09:00', nowInstant = new Date()) {
  const plan = [];
  for (const before of [7, 2, 0]) {
    const day = addDays(it.deadline, -before);
    if (day < now) continue;
    const at = localISO(day, time);
    if (new Date(at) <= nowInstant) continue;
    plan.push({ before, day, at, name: `clawback ${it.id} T-${before}` });
  }
  return plan;
}

// The node a scheduled job should run, weeks from now. process.execPath can be a versioned path
// (Homebrew's Cellar/node/23.7.0/…) that an upgrade deletes, so prefer the PATH entry that points
// at the same binary (e.g. /opt/homebrew/bin/node).
function nodeBin() {
  const real = (p) => { try { return fs.realpathSync(p); } catch { return undefined; } };
  const self = real(process.execPath);
  for (const dir of (process.env.PATH ?? '').split(path.delimiter).filter(Boolean)) {
    const p = path.join(dir, process.platform === 'win32' ? 'node.exe' : 'node');
    if (path.isAbsolute(p) && real(p) === self) return p;
  }
  return process.execPath;
}

// How a scheduled job runs and where its text goes.
// Default: an OpenClaw command job. The Gateway runs this script itself (no model turn, no
// tokens) and announces its stdout to the chat the user last talked on, unless --channel/--to
// (or CLAWBACK_CHANNEL/CLAWBACK_TO in the skill's env) pin one. A handled item prints NO_REPLY, which OpenClaw suppresses. The reminder lands in
// that chat's transcript, so a reply like "draft it" reaches the agent with context.
// --agent-turn: run an isolated agent turn with `prompt` instead (for Gateways that disable
// host command jobs). --main: drop `prompt` into the main session as a system event.
function deliveryArgs(args, cliArgs, prompt) {
  const agent = args.agent ?? agentId();
  const channel = args.channel ?? process.env.CLAWBACK_CHANNEL ?? 'last';
  const to = args.to ?? process.env.CLAWBACK_TO;
  const route = ['--announce', '--channel', String(channel), ...(to ? ['--to', String(to)] : [])];
  let run;
  if (args.main) run = ['--session', 'main', '--system-event', prompt];
  else if (args['agent-turn']) run = ['--message', prompt, '--session', 'isolated', ...route];
  else {
    const env = [`CLAWBACK_HOME=${path.resolve(home())}`, ...(process.env.CLAWBACK_TODAY ? [`CLAWBACK_TODAY=${process.env.CLAWBACK_TODAY}`] : [])];
    run = ['--command-argv', JSON.stringify([nodeBin(), path.join(SKILL_DIR, 'scripts', 'clawback.mjs'), ...cliArgs, '--silent']), ...env.flatMap((e) => ['--command-env', e]), ...route];
  }
  return [...run, ...(agent ? ['--agent', String(agent)] : [])];
}

async function cmdSchedule(args) {
  const ledger = loadLedger();
  const now = today();
  const ids = args.all ? ledger.items.filter((i) => i.status === 'open').map((i) => i.id) : [args._[0]];
  if (!ids[0]) throw new CbError('BAD_INPUT', 'Give an item id, or --all.');
  const time = String(args.time ?? '09:00');
  const todo = [];
  for (const id of ids) {
    const it = getItem(ledger, id);
    it.reminders ??= [];
    for (const r of reminderPlan(it, now, time)) {
      if (it.reminders.some((x) => x.name === r.name && x.at === r.at && x.job)) continue;
      const prompt = `Clawback reminder for ${it.id}. Run: node "${SKILL_DIR}/scripts/clawback.mjs" remind ${it.id} — if it prints NOTHING_TO_DO, reply exactly NO_REPLY. Otherwise reply with that text and offer to draft the message.`;
      // The declaration key makes a retry return the existing job instead of a duplicate.
      const argv = ['automations', 'create', '--at', r.at, '--name', r.name, '--declaration-key', `${r.name}@${r.at}`, ...deliveryArgs(args, ['remind', it.id], prompt), '--delete-after-run'];
      todo.push({ it, r, argv });
    }
  }
  if (!todo.length) return print('No new reminders to schedule (already scheduled, or the dates have passed).');
  if (args['dry-run']) return todo.forEach((t) => print(shellLine(t.argv)));
  let failed = 0;
  await inParallel(todo, async ({ it, r, argv }) => {
    try {
      const job = jobId(await runOpenclaw(argv));
      it.reminders = it.reminders.filter((x) => !(x.name === r.name && x.at === r.at));
      it.reminders.push({ name: r.name, at: r.at, job });
      saveLedger(ledger); // after every job, so an interrupted run keeps what it made
      print(`⏰ ${r.name} → ${pretty(r.day)} ${time}${job ? ` (job ${job.slice(0, 8)})` : ''}`);
    } catch (e) {
      failed++;
      print(`⚠️ ${r.name}: ${e.message}`);
    }
  });
  if (failed) throw new CbError('OPENCLAW_FAILED', `${failed} of ${todo.length} reminders could not be scheduled. Run schedule again to retry them.`, 1);
}

async function cmdSetup(args) {
  const time = String(args.time ?? '09:00');
  const [h, m] = time.split(':').map(Number);
  const tz = String(args.tz ?? Intl.DateTimeFormat().resolvedOptions().timeZone);
  const prompt = `Clawback daily digest. Run: node "${SKILL_DIR}/scripts/clawback.mjs" digest — then reply with its output exactly as printed. If it says nothing is open, reply exactly NO_REPLY.`;
  const argv = ['automations', 'create', '--cron', `${m} ${h} * * *`, '--tz', tz, '--name', 'clawback daily digest', '--declaration-key', 'clawback-daily-digest', ...deliveryArgs(args, ['digest'], prompt)];
  if (args['dry-run']) return print(shellLine(argv));
  const job = jobId(await runOpenclaw(argv));
  print(`🦞 Daily digest scheduled at ${time} (${tz})${job ? ` (job ${job.slice(0, 8)})` : ''}.`);
}

export function draftText(it) {
  const order = it.order_id ? ` (order ${it.order_id})` : '';
  const thing = it.item ?? 'my purchase';
  const paid = it.amount != null ? money(it.amount, it.currency) : '';
  const bought = it.purchase_date ? ` on ${pretty(it.purchase_date)}` : '';
  const to = it.contact ? `To: ${it.contact}\n` : '';
  switch (it.kind) {
    case 'return':
      return `${to}Subject: Return request${order}\n\nHi ${it.merchant} team,\n\nI'd like to return ${thing}${order}, bought${bought}${paid ? ` for ${paid}` : ''}. It's within your return window (${it.deadline_basis}; last day ${pretty(it.deadline)}).\n\nCould you send a return label or tell me how to drop it off? Please refund the original payment method.\n\nThanks!`;
    case 'trial':
      return `${to}Subject: Please cancel my subscription before renewal\n\nHi ${it.merchant} support,\n\nPlease cancel my ${thing} subscription so it doesn't renew${it.renews_on ? ` on ${pretty(it.renews_on)}` : ''}${paid ? ` at ${paid}` : ''}. Please confirm by email that the cancellation went through and that I won't be charged.\n\nThanks!`;
    case 'price_adjust':
      return `${to}Subject: Price adjustment request${order}\n\nHi ${it.merchant} team,\n\nI bought ${thing}${order}${bought}${paid ? ` for ${paid}` : ''}. It's now listed${it.current_price != null ? ` at ${money(it.current_price, it.currency)}` : ' for less'}. I'm still inside your price-adjustment window (until ${pretty(it.deadline)}), so could you refund the difference${it.potential ? ` of ${money(it.potential, it.currency)}` : ''}?\n\nThanks!`;
    case 'rebate':
      return `Rebate checklist — ${it.merchant} ${thing}\n• Submit by ${pretty(it.deadline)} (postmark/online)\n• Have ready: receipt, UPC/barcode cut from the box, order${order || ' number'}\n• Expected back: ${paid || 'see rebate form'}\n• Keep a photo of everything you send`;
    case 'refund_pending':
      return `${to}Subject: Where is my refund?${order}\n\nHi ${it.merchant} team,\n\nI returned ${thing}${order}${paid ? ` (${paid})` : ''} and the refund was due by ${pretty(it.deadline)}, but I haven't received it yet. Could you check on it and confirm when it will reach my original payment method?\n\nThanks!`;
    case 'warranty':
      return `${to}Subject: Warranty claim${order}\n\nHi ${it.merchant} team,\n\n${thing}${order}, bought${bought}, has stopped working properly: [describe the fault]. It's still under warranty (until ${pretty(it.deadline)}). How can I get it repaired or replaced?\n\nThanks!`;
  }
}

function cmdDraft(args) {
  const it = getItem(loadLedger(), args._[0]);
  print(draftText(it));
}

// ── inbox sweep: cheap, deterministic pre-filter so the model reads 6 emails, not 600 ──

// ── real email: MIME parts, base64 / quoted-printable, charsets and =?UTF-8?B?…?= headers ──
// What Gmail's "Download message", Apple Mail and a Takeout .mbox actually contain. A plain email with
// no Content-Type (like the demo inbox) takes the simple path below, unchanged.

function splitHead(raw) {
  const sep = raw.search(/\r?\n\r?\n/);
  const head = sep > 0 ? raw.slice(0, sep) : '';
  const headers = {};
  if (!/^[A-Za-z-]+:/.test(head)) return { headers, body: raw, hasHead: false };
  for (const l of head.replace(/\r?\n[ \t]+/g, ' ').split(/\r?\n/)) {
    const m = l.match(/^([A-Za-z-]+):\s*(.*)$/);
    if (m) headers[m[1].toLowerCase()] = m[2];
  }
  return { headers, body: raw.slice(sep).replace(/^\r?\n\r?\n/, ''), hasHead: true };
}

// Windows-1252 is Latin-1 except 0x80–0x9F (€, curly quotes, dashes…). Decoded by hand: some Node
// builds return an empty string from TextDecoder('windows-1252').
const CP1252 = '€\u0081‚ƒ„…†‡ˆ‰Š‹Œ\u008dŽ\u008f\u0090‘’“”•–—˜™š›œ\u009džŸ';
function decodeBytes(buf, charset) {
  const cs = String(charset || 'utf-8').trim().replace(/^"|"$/g, '').toLowerCase();
  if (/^(windows-1252|cp-?1252|iso-8859-1|iso8859-1|latin-?1|us-ascii|ascii)$/.test(cs))
    return Array.from(buf, (b) => (b >= 0x80 && b <= 0x9f ? CP1252[b - 0x80] : String.fromCharCode(b))).join('');
  try {
    const s = new TextDecoder(cs).decode(buf);
    if (s || !buf.length) return s;
  } catch { /* unknown charset: fall through */ }
  return buf.toString('utf8');
}

function qpBytes(s) {
  const src = Buffer.from(s.replace(/=\r?\n/g, ''), 'utf8');
  const out = [];
  for (let i = 0; i < src.length; i++) {
    const hex = src[i] === 0x3d && src.subarray(i + 1, i + 3).toString('latin1');
    if (hex && /^[0-9A-Fa-f]{2}$/.test(hex)) { out.push(parseInt(hex, 16)); i += 2; } else out.push(src[i]);
  }
  return Buffer.from(out);
}

// "=?UTF-8?B?8J+OgSBZb3VyIG9yZGVy?=" → "🎁 Your order"
const decodeWords = (s) => s == null ? s : String(s)
  .replace(/(\?=)\s+(=\?)/g, '$1$2')
  .replace(/=\?([^?]+)\?([BbQq])\?([^?]*)\?=/g, (_, cs, enc, txt) =>
    decodeBytes(enc.toUpperCase() === 'B' ? Buffer.from(txt, 'base64') : qpBytes(txt.replace(/_/g, ' ')), cs));

const htmlToText = (h) => h
  .replace(/<(style|script|head)[\s\S]*?<\/\1>/gi, ' ')
  .replace(/<br\s*\/?>|<\/(p|div|tr|li|h\d|table)>/gi, '\n')
  .replace(/<\/t[dh]>/gi, ' ')
  .replace(/<[^>]+>/g, ' ')
  .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Number(n)))
  .replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16)))
  .replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'").replace(/&amp;/g, '&');

// The readable text of one MIME entity: text/plain wins over text/html in an alternative,
// attachments that aren't text are skipped, and a forwarded message/rfc822 part is kept.
function mimeText(headers, body, depth = 0) {
  const ct = headers['content-type'] ?? 'text/plain';
  const type = ct.split(';')[0].trim().toLowerCase();
  const boundary = ct.match(/boundary\s*=\s*"?([^";]+)"?/i)?.[1];
  if (type.startsWith('multipart/') && boundary && depth < 8) {
    const parts = body.split(new RegExp(`^--${boundary.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?:--)?[ \\t]*$`, 'm')).slice(1)
      .map((p) => splitHead(p.replace(/^\r?\n/, ''))).filter((p) => p.hasHead || p.body.trim())
      .map((p) => ({ type: (p.headers['content-type'] ?? 'text/plain').split(';')[0].trim().toLowerCase(), text: mimeText(p.headers, p.body, depth + 1) }))
      .filter((p) => p.text.trim());
    if (type === 'multipart/alternative') {
      // Read the plain version first, then add any line from the HTML version it doesn't have: some
      // stores (H&M) leave the order number and "your refund is on the way" out of the plain part.
      // Short lines (an order number in its own table cell) are kept even when the plain part mentions
      // them, since it may do so only inside a tracking link.
      const plain = parts.find((p) => p.type === 'text/plain' && p.text.trim().length > 40);
      const rich = parts.filter((p) => p !== plain && p.type !== 'text/plain');
      if (!plain) return (parts.at(-1) ?? { text: '' }).text;
      const have = squash(plain.text.replace(/\s+/g, ' '));
      const extra = rich.flatMap((p) => tidy(p.text).split('\n')).filter((l) => l.trim().length > 2 && (l.trim().length < 25 || !have.includes(squash(l))));
      return [plain.text, ...new Set(extra)].join('\n');
    }
    return parts.map((p) => p.text).join('\n');
  }
  if (type === 'message/rfc822') {
    const inner = splitHead(body);
    const h = inner.headers;
    return `---------- Forwarded message ---------\nFrom: ${decodeWords(h.from) ?? ''}\nDate: ${h.date ?? ''}\nSubject: ${decodeWords(h.subject) ?? ''}\n\n${mimeText(h, inner.body, depth + 1)}`;
  }
  if (!type.startsWith('text/') || /^\s*attachment/i.test(headers['content-disposition'] ?? '') && type !== 'text/plain') return '';
  const cte = (headers['content-transfer-encoding'] ?? '').trim().toLowerCase();
  const charset = ct.match(/charset\s*=\s*"?([^";]+)"?/i)?.[1];
  const text = cte === 'base64' ? decodeBytes(Buffer.from(body.replace(/\s+/g, ''), 'base64'), charset)
    : cte === 'quoted-printable' ? decodeBytes(qpBytes(body), charset)
    : body;
  return type === 'text/html' ? htmlToText(text) : text;
}

const tidy = (t) => t.replace(/\r/g, '').replace(/[ \t\u00a0]+/g, ' ').replace(/ *\n */g, '\n').replace(/\n\s*\n+/g, '\n').trim();

function parseEmail(raw) {
  const { headers, body: rest, hasHead } = splitHead(raw);
  if (hasHead && (headers['content-type'] || headers['content-transfer-encoding'] || headers['mime-version'])) {
    for (const k of ['subject', 'from', 'to']) if (headers[k]) headers[k] = decodeWords(headers[k]);
    return { headers, body: tidy(mimeText(headers, rest)), mime: true };
  }
  let body = hasHead ? rest.trim() : raw;
  body = body
    .replace(/=\r?\n/g, '')
    .replace(/=([0-9A-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/[ \t]+/g, ' ')
    .replace(/\n\s*\n+/g, '\n')
    .trim();
  return { headers, body };
}

const SIGNALS = [
  ['trial', /free trial|trial (ends|period|expires)|will (automatically )?renew|renews on|auto-?renew/i],
  ['price_adjust', /price (protection|adjustment|match|guarantee)/i],
  ['rebate', /rebate/i],
  ['refund_pending', /refund (is|has been)? ?(being processed|initiated|issued|on (its|the) way)|(processing|issued) your refund|we('ve| have) received your return|return (received|processed)|return has (arrived|been received)/i],
  ['warranty', /warranty|guarantee period/i],
  ['return', /order (confirmation|#|number|no)|thanks for your (order|purchase)|receipt|your order|order total|return (policy|window|by)/i],
];

// Dates as stores write them: "Jan 31, 2027", "2027-01-31", and day-first "17.12.2026", "21/12/2026",
// "17 December 2026".
const DATE_RE = /\b(?:\d{4}-\d{2}-\d{2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}(?:, \d{4})?)\b/g;
const DATE_DAY_FIRST = /(?<!\d)(?:\d{1,2}[./]\d{1,2}[./]\d{4}|\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4})(?!\d)/g;
const datesIn = (text) => [...new Set([...(text.match(DATE_RE) ?? []), ...(text.match(DATE_DAY_FIRST) ?? [])])].slice(0, 6);
const amountsIn = (text) => [...new Set([
  ...(text.match(/(?:[$€£₹]|USD\s?)\s?\d[\d,]*(?:\.\d{2})?/g) ?? []),
  ...(text.match(/(?<![\d.,])\d[\d.,]*\d\s?(?:€|EUR\b)/g) ?? []), // "18.99€", "5,99 €"
])].slice(0, 6);

// What the agent reads of each email. A short email is shown whole. A long one (real store emails run to
// thousands of characters, with the deadline far down) gets its opening plus every line that mentions a
// trial, a return, a refund, a date, an amount or an order, and loses its long tracking links.
const KEY_LINE = new RegExp([...SIGNALS.map(([, re]) => re.source), DATE_RE.source, DATE_DAY_FIRST.source, '[$€£₹]\\s?\\d', '\\d\\s?€', '\\b\\d+ days?\\b', 'cancel', 'refund'].join('|'), 'i');
const DEADLINE_LINE = /trial|renew|cancel|refund|rebate|warranty|price (protection|adjustment|match)|\b\d+ days?\b|\buntil\b|\bby (?:\w+ )?\d|deadline|expire/i;
export function excerptOf(body, max = 900) {
  if (body.length <= max) return body;
  const lines = body.replace(/\(?<?https?:\/\/[^\s)>]{30,}>?\)?/g, '').split('\n').map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean);
  const out = [];
  let used = 0;
  const add = (l) => { if (used + l.length + 1 > max || out.includes(l)) return; out.push(l); used += l.length + 1; };
  // A long paragraph is cut around what matters in it ("…within 30 days after your receipt…"), not at its start.
  const cut = (l, re) => {
    if (l.length <= 300) return l;
    const at = re ? Math.max(0, (l.search(re) ?? 0) - 120) : 0;
    return `${at ? '…' : ''}${l.slice(at, at + 300)}…`;
  };
  for (const l of lines) { if (used > max / 3) break; add(cut(l)); }
  // Lines that state a deadline come first, then the rest (amounts, dates, order numbers).
  for (const l of lines) if (DEADLINE_LINE.test(l)) add(cut(l, DEADLINE_LINE));
  for (const l of lines) if (KEY_LINE.test(l)) add(cut(l, KEY_LINE));
  return out.join('\n');
}

export function scanFile(file) {
  const { headers, body } = parseEmail(fs.readFileSync(file, 'utf8'));
  const text = `${headers.subject ?? ''}\n${body}`;
  const kinds = SIGNALS.filter(([, re]) => re.test(text)).map(([k]) => k);
  // No order, no trial, but it changes a store's return or price-adjustment terms.
  if (!kinds.length && (TERMS.return.test(text) || TERMS.price_adjust.test(text))) kinds.push('terms_change');
  if (!kinds.length) return null;
  const amounts = amountsIn(text);
  const orders = orderIds(text);
  const dates = datesIn(text);
  return {
    file: path.basename(file),
    from: headers.from,
    subject: headers.subject,
    date: headers.date,
    looks_like: kinds,
    amounts,
    order_ids: orders,
    dates_mentioned: dates,
    excerpt: excerptOf(body),
  };
}

// A whole mailbox export (Gmail Takeout's .mbox, Apple Mail's "Export Mailbox…", Thunderbird) becomes one
// .eml per recent email, ready for scan. It streams, so a multi-gigabyte Takeout file is fine, and it keeps
// only the last --days (default 120): money-back deadlines are about recent purchases.
async function cmdImport(args) {
  let src = args._[0];
  if (!src) throw new CbError('BAD_INPUT', 'Give a .mbox file (Gmail Takeout, Apple Mail export, Thunderbird) to import.');
  // Apple Mail exports "Inbox.mbox" as a folder with the messages in a file called "mbox".
  if (fs.existsSync(src) && fs.statSync(src).isDirectory() && fs.existsSync(path.join(src, 'mbox'))) src = path.join(src, 'mbox');
  if (!fs.existsSync(src)) throw new CbError('BAD_INPUT', `No such file: ${src}`);
  const days = Number(args.days ?? 120);
  if (!(days > 0)) throw new CbError('BAD_INPUT', '--days must be a positive number.');
  const since = toUTC(addDays(today(), -days));
  const out = path.resolve(String(args.to ?? path.join(home(), 'inbox')));
  fs.mkdirSync(out, { recursive: true, mode: 0o700 });
  const { createInterface } = await import('node:readline');
  const lines = createInterface({ input: fs.createReadStream(src, { encoding: 'latin1' }), crlfDelay: Infinity });
  let msg = null, total = 0, kept = 0, undated = 0;
  const flush = () => {
    if (!msg) return;
    total++;
    // Bytes were read as latin1 so nothing is lost; turn them back into the original bytes.
    const raw = Buffer.from(msg.join('\n'), 'latin1').toString('utf8');
    const { headers } = splitHead(raw);
    const at = Date.parse(String(headers.date ?? '').replace(/\s+\(.*\)$/, ''));
    if (Number.isNaN(at)) undated++;
    if (!Number.isNaN(at) && at < since) return;
    kept++;
    const subject = decodeWords(headers.subject) ?? '';
    const slug = subject.normalize('NFKD').replace(/[^\w]+/g, '-').replace(/^-|-$/g, '').slice(0, 50).toLowerCase() || 'email';
    fs.writeFileSync(path.join(out, `${String(kept).padStart(4, '0')}-${slug}.eml`), raw, { mode: 0o600 });
  };
  for await (const line of lines) {
    if (/^From \S/.test(line)) { flush(); msg = []; continue; }
    if (msg) msg.push(line.replace(/^>(>*From )/, '$1'));
  }
  flush();
  if (!total) throw new CbError('BAD_INPUT', `${src} doesn't look like an mbox file (no "From " separator lines).`);
  print(`Imported ${kept} of ${total} emails (the last ${days} days${undated ? `, plus ${undated} with no readable date` : ''}) into ${out}\nNext: scan "${out}"`);
}

function cmdScan(args) {
  const dir = args._[0];
  if (!dir) throw new CbError('BAD_INPUT', 'Give a folder of .eml/.txt/.html files to sweep.');
  const files = fs
    .readdirSync(dir)
    .filter((f) => /\.(eml|txt|html?|md)$/i.test(f))
    .sort()
    .map((f) => path.join(dir, f));
  const ledger = loadLedger();
  const result = sweep(files, ledger);
  print(result);
  // Remember where the emails are, so add can check quoted evidence against them,
  // and what was found, so add and digest can point out anything that was never tracked.
  ledger.scan_dir = path.resolve(dir);
  ledger.last_scan = result.results.filter((h) => !h.looks_like.includes('terms_change') && (!h.looks_like.includes('possible_price_drop') || h.suggested_item)).map((h) => ({
    file: h.file, merchant: senderName(h.from), from: h.from, subject: h.subject, kind: primaryKind(h),
    order_ids: h.order_ids, amount: h.suggested_item?.amount != null ? money(h.suggested_item.amount - h.suggested_item.current_price) : h.amounts[0],
  }));
  saveLedger(ledger);
}

const domainRoot = (from) => {
  const m = String(from ?? '').match(/@([a-z0-9.-]+)/i);
  return m ? norm(m[1].split('.').slice(-2, -1)[0] ?? m[1]) : '';
};

const MONEY = /[$€£₹]\s?(\d[\d,]*(?:\.\d{2})?)/;
const senderName = (from) => String(from ?? '').replace(/<.*>/, '').replace(/"/g, '').trim();
const isoOrUndefined = (v) => { try { return parseDate(v, 'date'); } catch { return undefined; } };

// "Barista Pro Espresso Machine now $299.00 (was $349.00)" in a sale email, plus the same product in
// a purchase from that store, is a price drop you can claim. Work it out here, exactly, and hand the
// agent a ready item instead of hoping it connects the two emails.
function priceDropSuggestion(body, file, purchases) {
  for (const text of body.split('\n')) {
    const m = text.match(/^\s*[-•*]?\s*(.+?)\s*[-–:]?\s+(?:now|only|just|sale price:?)\s+[$€£₹]\s?(\d[\d,]*(?:\.\d{2})?)/i);
    if (!m) continue;
    const product = m[1].trim();
    const price = parseMoney(m[2]);
    for (const p of purchases) {
      const bought = p.lines.find((l) => squash(l).includes(squash(product)));
      const paid = bought && parseMoney((bought.match(MONEY) ?? [])[1]);
      if (paid == null || !(price < paid)) continue;
      return {
        kind: 'price_adjust', merchant: p.merchant, item: product, amount: paid, current_price: price,
        ...(p.order_id ? { order_id: p.order_id } : {}), ...(p.purchase_date ? { purchase_date: p.purchase_date } : {}),
        ...(p.contact ? { contact: p.contact } : {}), source: path.basename(file),
      };
    }
  }
}

// Two passes. First, emails that are obviously obligations. Second, a marketing email is
// normally noise, but a sale from a merchant you just bought from may mean a price drop
// you can claim back, so those come through too, tagged possible_price_drop.
// What an email from the sweep is mainly about. Order emails mention policies too ("price protection",
// "guarantee"), so the specific kinds win and an order receipt counts as a return.
function primaryKind(h) {
  if (h.looks_like.includes('possible_price_drop')) return 'price_adjust';
  return ['trial', 'refund_pending', 'rebate', 'return'].find((k) => h.looks_like.includes(k)) ?? h.looks_like[0];
}

// Emails the last scan found that no item covers and the user hasn't ignored. Matching is by kind, so a
// price-drop claim on order CK-1 does not count as the return of that order.
export function untracked(ledger) {
  const ignored = new Set(ledger.ignored ?? []);
  return (ledger.last_scan ?? []).filter((h) => {
    if (ignored.has(h.file)) return false;
    const kinds = h.kind === 'return' ? ['return', 'warranty'] : [h.kind];
    return !ledger.items.some((i) => kinds.includes(i.kind) && (
      i.source === h.file
      || (i.order_id && h.order_ids?.includes(i.order_id))
      || (norm(i.merchant) && norm(h.merchant) && (norm(i.merchant).includes(norm(h.merchant)) || norm(h.merchant).includes(norm(i.merchant))))));
  });
}

const untrackedLine = (h) => `${h.file} · ${h.merchant || h.from} · "${h.subject}" (${KINDS[h.kind]?.action ?? h.kind}${h.amount ? `, ${h.amount}` : ''})`;

function cmdIgnore(args) {
  const file = args._[0];
  if (!file) throw new CbError('BAD_INPUT', 'Give the email file to ignore, as the scan listed it.');
  const ledger = loadLedger();
  ledger.ignored = [...new Set([...(ledger.ignored ?? []), path.basename(file)])];
  saveLedger(ledger);
  print(`Ignoring ${path.basename(file)}: it won't be listed as not tracked again.`);
}

export function sweep(files, ledger) {
  const tracked = new Set(ledger.items.map((i) => i.source).filter(Boolean));
  const hits = [];
  const rest = [];
  for (const f of files) {
    const r = scanFile(f);
    if (r) hits.push({ ...r, already_tracked: tracked.has(r.file) });
    else rest.push(f);
  }
  const bought = new Set([
    ...hits.filter((h) => h.looks_like.includes('return')).map((h) => domainRoot(h.from)),
    ...ledger.items.filter((i) => i.status === 'open' && i.kind === 'return').map((i) => norm(i.merchant)),
  ].filter(Boolean));
  // What you bought, per store: from this sweep's order emails and from the ledger.
  const purchases = (root) => [
    ...hits.filter((h) => h.looks_like.includes('return') && domainRoot(h.from) === root).map((h) => ({
      merchant: senderName(h.from), lines: h.excerpt.split('\n'), order_id: h.order_ids[0],
      purchase_date: isoOrUndefined(h.dates_mentioned[0]) ?? isoOrUndefined(h.date), contact: (h.excerpt.match(/[\w.+-]+@[\w-]+\.[\w.-]+/) ?? String(h.from).match(/<([^>]+)>/) ?? [])[1] ?? (h.excerpt.match(/[\w.+-]+@[\w-]+\.[\w.-]+/) ?? [])[0],
    })),
    ...ledger.items.filter((i) => i.kind === 'return' && i.status === 'open' && (norm(i.merchant).includes(root) || root.includes(norm(i.merchant)))).map((i) => ({
      merchant: i.merchant, lines: [`${i.item ?? ''} $${i.amount}`], order_id: i.order_id, purchase_date: i.purchase_date, contact: i.contact,
    })),
  ];
  let noise = 0;
  for (const f of rest) {
    const { headers, body } = parseEmail(fs.readFileSync(f, 'utf8'));
    const root = domainRoot(headers.from);
    const amounts = body.match(/[$€£₹]\s?\d[\d,]*(?:\.\d{2})?/g) ?? [];
    const match = root && [...bought].some((b) => b.includes(root) || root.includes(b));
    if (match && amounts.length) {
      const suggested = priceDropSuggestion(body, f, purchases(root));
      hits.push({
        file: path.basename(f), from: headers.from, subject: headers.subject, date: headers.date,
        looks_like: ['possible_price_drop'], amounts: [...new Set(amounts)].slice(0, 6), order_ids: [], dates_mentioned: [],
        excerpt: excerptOf(body), already_tracked: tracked.has(path.basename(f)),
        ...(suggested
          ? { suggested_item: suggested, hint: `Price drop on something you bought: ${suggested.item} was ${money(suggested.amount)}, now ${money(suggested.current_price)}. Add suggested_item as it is; the CLI checks the store's price-adjustment window.` }
          : { hint: 'Marketing email from a merchant you bought from. If it shows a lower price for something you bought inside its price-adjustment window, add a price_adjust item with current_price.' }),
      });
    } else noise++;
  }
  // An email that changes a store's terms ("holiday returns now end Jan 10") with no order of its own
  // applies to the earlier orders from that store. Say so, so the agent quotes it instead of the receipt.
  for (const h of hits) {
    if (h.order_ids.length || h.hint || !(TERMS.return.test(h.excerpt) || TERMS.price_adjust.test(h.excerpt))) continue;
    const at = Date.parse(h.date ?? '');
    const earlier = hits.filter((o) => o !== h && o.order_ids.length && domainRoot(o.from) === domainRoot(h.from) && Date.parse(o.date ?? '') < at);
    if (earlier.length) h.hint = `Looks like a change to ${senderName(h.from)}'s terms, sent after ${earlier.map((o) => o.file).join(', ')}. If it changes the return or price-adjustment deadline for those orders, quote this email as the evidence ("source": "${h.file}"), not the receipt.`;
  }
  return { scanned: files.length, candidates: hits.length, ignored_as_noise: noise, results: hits };
}

function cmdStats(args) {
  const ledger = loadLedger();
  refresh(ledger, today());
  saveLedger(ledger);
  const t = totals(ledger);
  if (args.json) return print(t);
  const cur = ledgerCurrency(ledger);
  print(
    `🦞 Clawback scoreboard\n  Clawed back:  ${money(t.recovered, cur)} (${t.done ?? 0} done)\n  Recoverable:  ${money(t.recoverable, cur)} (${t.open ?? 0} open)\n  Lost:         ${money(t.lost, cur)} (${t.missed ?? 0} missed)\n  Kept on purpose: ${t.skipped ?? 0}`,
  );
}

function cmdPolicy(args) {
  const name = args._.join(' ');
  if (!name) {
    for (const p of loadPolicies()) print(`${p.name} [${p.origin}]: ${p.return_days ?? '?'}-day returns${p.holiday_window ? ', holiday window' : ''}${p.price_adjust_days ? `, ${p.price_adjust_days}-day price adjust` : ''}`);
    return;
  }
  const p = findPolicy(name);
  print(p ?? `UNKNOWN: no policy for "${name}". Ask the user or look it up, then policy-set.`);
}

function cmdPolicySet(args) {
  const name = args._.join(' ');
  if (!name) throw new CbError('BAD_INPUT', 'Give the merchant name.');
  // A policy decides real deadlines, so it needs a real origin: the user said it, or the store's own
  // words that state each number. A guess with a plausible URL attached is exactly what this stops.
  // "The user said so" is only taken with the user's own words, and only once they have actually
  // replied: the CLI can't see the chat, so a model that hasn't asked yet must not claim it.
  const fromUser = /^user\b/i.test(String(args.source ?? ''));
  const proof = fromUser ? args['user-said'] : args.evidence;
  const numbers = [args.days, args['price-adjust-days'], args['warranty-months'], args['holiday-until'] && String(args['holiday-until']).slice(-2)]
    .filter((v) => v != null && v !== true).map((v) => String(Number(v)));
  const how = `If you don't have that yet, don't guess and don't set it: list the item as UNKNOWN and ask the user in your reply.`;
  if (fromUser && (!proof || proof === true))
    throw new CbError('EVIDENCE_NEEDED', `--source user needs --user-said "<the user's message, word for word>", from a reply they already sent you. ${how}`, 3);
  if (!fromUser && (!proof || proof === true))
    throw new CbError('EVIDENCE_NEEDED', `A policy for ${name} needs proof: --evidence "<the exact words from the store's policy page>" with --source <its url>. ${how}`, 3);
  const missing = numbers.find((n) => !new RegExp(`(^|\\D)0?${n}(\\D|$)`).test(String(proof)));
  if (missing) throw new CbError('EVIDENCE_NOT_FOUND', `The ${fromUser ? "user's words" : 'evidence'} for ${name} ${fromUser ? "don't" : "doesn't"} state ${missing}. Quote the words that do. ${how}`, 3);
  const file = userPoliciesPath();
  const data = readJSON(file, { merchants: [] });
  data.merchants ??= [];
  let p = data.merchants.find((x) => norm(x.name) === norm(name));
  if (!p) data.merchants.push((p = { name }));
  if (args.days != null) p.return_days = Number(args.days);
  if (args['price-adjust-days'] != null) p.price_adjust_days = Number(args['price-adjust-days']);
  if (args['warranty-months'] != null) p.warranty_months = Number(args['warranty-months']);
  if (args['holiday-until']) p.holiday_window = { purchased_from: String(args['holiday-from'] ?? '11-01'), purchased_to: String(args['holiday-to'] ?? '12-31'), return_by: String(args['holiday-until']) };
  if (args.source) p.source = String(args.source);
  const quote = String(proof).trim().replace(/^["']|["']$/g, '');
  if (fromUser) { delete p.evidence; p.user_said = quote; } else { delete p.user_said; p.evidence = quote; }
  if (args.notes) p.notes = String(args.notes);
  if (args.alias) p.aliases = [...new Set([...(p.aliases ?? []), String(args.alias)])];
  p.learned_at = today();
  writeJSON(file, data);
  print(`📚 Learned ${p.name}'s policy: ${JSON.stringify(p)}`);
}

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

export function dashboardHTML(ledger, now = today()) {
  refresh(ledger, now);
  const t = totals(ledger);
  const cur = ledgerCurrency(ledger);
  const open = ledger.items.filter((i) => i.status === 'open').sort((a, b) => a.deadline.localeCompare(b.deadline));
  const closed = ledger.items.filter((i) => i.status !== 'open').sort((a, b) => (b.closed_at ?? '').localeCompare(a.closed_at ?? ''));
  const tone = { overdue: '#b42318', today: '#b42318', soon: '#c4320a', week: '#a15c07', later: '#3b6b3b' };
  const row = (it) => {
    const b = bucket(it, now);
    const d = daysBetween(now, it.deadline);
    return `<tr><td><span class="pill" style="background:${tone[b]}">${d < 0 ? `${-d}d late` : d === 0 ? 'today' : `${d}d`}</span></td><td><b>${esc(it.merchant)}</b><div class="sub">${esc(it.item ?? '')}</div></td><td>${esc(KINDS[it.kind].action)}</td><td class="num">${esc(worth(it))}</td><td><div>${esc(pretty(it.deadline))}</div><div class="sub">${esc(it.deadline_basis)}</div></td></tr>`;
  };
  const crow = (it) =>
    `<tr><td><span class="tag ${it.status}">${it.status}</span></td><td><b>${esc(it.merchant)}</b><div class="sub">${esc(it.item ?? '')}</div></td><td class="num">${it.status === 'done' ? money(it.recovered, it.currency) : it.status === 'missed' ? '−' + money(atStake(it), it.currency) : '—'}</td><td class="sub">${esc(it.closed_at ?? '')}</td></tr>`;
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Clawback</title><style>
:root{color-scheme:light;--ink:#1d1a16;--muted:#6b645b;--line:#e7e1d8;--bg:#fbf8f3}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg)}
main{max-width:920px;margin:0 auto;padding:32px 20px 48px}h1{font-size:26px;margin:0}h2{font-size:15px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:32px 0 10px}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}.date{color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:20px}.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px}
.card .k{color:var(--muted);font-size:13px}.card .v{font-size:28px;font-weight:700;font-variant-numeric:tabular-nums;margin-top:4px}
.v.good{color:#2f6f3e}.v.warn{color:#a15c07}.v.bad{color:#b42318}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:12px;overflow:hidden}
td{padding:10px 12px;border-top:1px solid var(--line);vertical-align:top}tr:first-child td{border-top:0}.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.sub{color:var(--muted);font-size:13px}.pill{display:inline-block;color:#fff;border-radius:999px;padding:2px 9px;font-size:12px;font-weight:600;white-space:nowrap}
.tag{font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.04em}.tag.done{color:#2f6f3e}.tag.missed{color:#b42318}.tag.skipped{color:var(--muted)}
@media (max-width:640px){.cards{grid-template-columns:1fr}td:nth-child(3){display:none}}
</style></head><body><main>
<div class="top"><h1>🦞 Clawback</h1><div class="date">${esc(pretty(now))}</div></div>
<div class="cards"><div class="card"><div class="k">Clawed back</div><div class="v good">${money(t.recovered, cur)}</div></div><div class="card"><div class="k">Still recoverable</div><div class="v warn">${money(t.recoverable, cur)}</div></div><div class="card"><div class="k">Lost to missed deadlines</div><div class="v bad">${money(t.lost, cur)}</div></div></div>
<h2>Open deadlines (${open.length})</h2>${open.length ? `<table>${open.map(row).join('')}</table>` : '<p>Nothing open. Every deadline is handled.</p>'}
${closed.length ? `<h2>History</h2><table>${closed.map(crow).join('')}</table>` : ''}
</main></body></html>`;
}

function cmdDashboard(args) {
  const ledger = loadLedger();
  const html = dashboardHTML(ledger, today());
  saveLedger(ledger);
  const out = path.resolve(String(args.out ?? path.join(home(), 'dashboard.html')));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, html);
  print(out);
}

// ───────────────────────────── cli ─────────────────────────────

const BOOL = new Set(['json', 'dry-run', 'all', 'main']);
export function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const [k, v] = a.slice(2).split(/=(.*)/s);
      if (v !== undefined) args[k] = v;
      else if (BOOL.has(k) || i + 1 >= argv.length || argv[i + 1].startsWith('--')) args[k] = true;
      else args[k] = argv[++i];
    } else args._.push(a);
  }
  return args;
}

process.stdout.on('error', (e) => {
  if (e.code === 'EPIPE') process.exit(0);
  throw e;
});

function print(x) {
  process.stdout.write((typeof x === 'string' ? x : JSON.stringify(x, null, 2)) + '\n');
}

const HELP = `clawback — never miss a return window, trial cancellation or refund again

  add --data '<json>' | --file f.json | stdin   add or update obligation(s); computes the deadline
  import <file.mbox> [--to dir] [--days 120]    split a mailbox export (Gmail Takeout, Apple Mail) into .eml files
  scan <folder>                                 pre-filter an inbox export for money-back emails
  ignore <file>                                 stop listing a scanned email as not tracked
  digest [--within 30] [--silent]               today's chat digest (--silent: NO_REPLY if nothing open)
  list [--status open|done|missed|skipped|all]  list items      due [--within 7]   due soon
  remind <id> [--silent]                        text for a reminder (NOTHING_TO_DO, or NO_REPLY with --silent, if handled)
  draft <id>                                    ready-to-send return / cancel / claim message
  done <id> [--recovered 12.34]                 mark recovered   skip <id> [--reason ...]  keep it
  schedule <id>|--all [--time 09:00] [--channel telegram --to <chat>] [--agent-turn|--main] [--dry-run]
  setup [--time 09:00] [--tz Area/City] [--channel ... --to ...] [--agent-turn|--main] [--dry-run]   daily digest job
                      (jobs run this script with no model turn and post to the chat you last used,
                       unless --channel/--to pin one; --agent-turn makes them agent turns instead)
  policy [merchant]   policy-set <merchant> --days N [--holiday-until 01-31] [--price-adjust-days N]
                        --source <url> --evidence "<the page's words>"  |  --source user --user-said "<their reply>"
  stats               dashboard [--out file.html]

Item fields: kind (return|trial|price_adjust|rebate|refund_pending|warranty), merchant, item, amount,
currency, order_id, purchase_date, start_date, renews_on, trial_days, return_days, price_adjust_days,
current_price, warranty_months, expected_by, deadline, contact, source, notes.
Exit 3 = a merchant policy is unknown: ask the user or look it up, then policy-set and add again.
Data: $CLAWBACK_HOME (default ~/.clawback). Pin "today" with CLAWBACK_TODAY=YYYY-MM-DD.`;

const COMMANDS = {
  add: cmdAdd, list: cmdList, due: cmdDue, digest: cmdDigest, remind: cmdRemind, draft: cmdDraft,
  done: (a) => cmdClose(a, 'done'), skip: (a) => cmdClose(a, 'skipped'),
  schedule: cmdSchedule, setup: cmdSetup, scan: cmdScan, import: cmdImport, stats: cmdStats,
  policy: cmdPolicy, 'policy-set': cmdPolicySet, dashboard: cmdDashboard, ignore: cmdIgnore,
};

export async function main(argv) {
  const [cmd, ...rest] = argv;
  if (!cmd || cmd === 'help' || cmd === '--help' || cmd === '-h') return print(HELP);
  const fn = COMMANDS[cmd];
  if (!fn) {
    print(`Unknown command "${cmd}".\n\n${HELP}`);
    process.exitCode = 2;
    return;
  }
  try {
    await fn(parseArgs(rest));
  } catch (e) {
    if (!(e instanceof CbError)) throw e;
    process.stderr.write(`ERROR [${e.code}] ${e.message}\n`);
    process.exitCode = e.exitCode;
  }
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) main(process.argv.slice(2));
