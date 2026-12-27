/**
 * agent-card-writer — HTTP, auth and submission rules (no dependencies; Node >= 18 fetch).
 *
 * Spec: javis.is/docs/superpowers/specs/2026-12-01-openclaw-a2a-ask-javis-design.md
 * Design 1, R1, R16. 0.2.0 (fix run 1): up to 3 topics per person, one row each.
 * 0.2.1 (fix run 2): the context command prints a compact index (compactContext).
 * 0.3.0 (a2a two-way conversation, R8/R11): each topic may carry last_updated (the depth
 * signal next to wiki_pages and notes); each compact page keeps its updated date. Auth follows todo-spend-tracker/scripts/lib.js: the gateway
 * token OPENCLAW_GATEWAY_TOKEN (injected in the openclaw container) as a Bearer,
 * against JAVIS_SERVER_URL (default http://javis-server:8000).
 */
'use strict';

const crypto = require('crypto');

const SLUG = 'agent-card-writer';
const TYPE = 'agent_card_summary';
const SKILL_VERSION = '0.3.0';
const DEFAULT_SERVER = 'http://javis-server:8000';

const LIMITS = {
  topic_max_chars: 120,
  summary_max_chars: 280,
  summary_min_sentences: 2,
  summary_max_sentences: 3,
  slug_max_chars: 60,
  topics_max: 3,
  source_page_ids_max: 50,
  source_page_id_max_chars: 200,
};

// The compact context (0.2.1): a 300-page index printed in full (146 KB) ran the
// cron turn out of time. The agent sees only the strongest pages.
const CONTEXT_LIMITS = {
  pages_shown_max: 60,
  page_summary_max_chars: 100,
  page_title_max_chars: 80,
};

// ---- auth / server -------------------------------------------------------
function serverUrl() {
  const raw = (process.env.JAVIS_SERVER_URL || '').trim() || DEFAULT_SERVER;
  return raw.replace(/\/+$/, '');
}

function requireToken() {
  const t = process.env.OPENCLAW_GATEWAY_TOKEN;
  if (!t || !t.trim()) throw new Error('OPENCLAW_GATEWAY_TOKEN is required (injected inside the openclaw container).');
  return t.trim();
}

// ---- HTTP ----------------------------------------------------------------
// Messages name the path and status only: never the token, never the body.
class HttpError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(method, urlPath, token, body) {
  const headers = { Authorization: `Bearer ${token}`, Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  let res;
  try {
    res = await fetch(`${serverUrl()}${urlPath}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (e) {
    const cause = e && e.cause && e.cause.code ? e.cause.code : (e && e.message) || 'network error';
    throw new Error(`${method} ${urlPath} failed: ${cause}`);
  }
  if (!res.ok) throw new HttpError(`${method} ${urlPath} -> HTTP ${res.status}`, res.status);
  try { return await res.json(); } catch (_) { return null; }
}

function getContext(token) {
  return request('GET', '/api/a2a-match/skill/context', token);
}

function postSkillData(token, body) {
  return request('POST', '/api/skill/data', token, body);
}

// ---- compact context ------------------------------------------------------
// Clip to at most max code points; a clipped string ends with "…".
function clip(v, max) {
  const chars = Array.from(cleanText(v == null ? '' : v));
  if (chars.length <= max) return chars.join('');
  return `${chars.slice(0, max - 1).join('').trimEnd()}…`;
}

function sourceCountOf(p) {
  const n = p && p.source_count;
  return typeof n === 'number' && Number.isFinite(n) && n > 0 ? Math.floor(n) : 0;
}

function updatedAtOf(p) {
  const t = p && typeof p.updated_at === 'string' ? Date.parse(p.updated_at) : NaN;
  return Number.isNaN(t) ? -Infinity : t;
}

// The page's updated date as YYYY-MM-DD (UTC), or null when missing or unparsable.
function updatedDateOf(p) {
  const t = updatedAtOf(p);
  return Number.isFinite(t) ? new Date(t).toISOString().slice(0, 10) : null;
}

function listOf(v) {
  return Array.isArray(v) ? v : [];
}

// Pure: the server's context -> what the agent reads. At most 60 pages, ranked by
// source_count desc, then updated_at desc (ties keep the server's order), each
// {slug, title, source_count, summary<=100 chars, updated: YYYY-MM-DD|null}; plus total_pages, existing,
// discarded and limits. Never throws on a missing or odd field.
function compactContext(ctx) {
  const c = ctx && typeof ctx === 'object' ? ctx : {};
  const pages = listOf(c.pages).filter((p) => p && typeof p === 'object');
  const ranked = pages
    .map((p, i) => ({ p, i, n: sourceCountOf(p), t: updatedAtOf(p) }))
    .sort((a, b) => (b.n - a.n) || (b.t === a.t ? 0 : (b.t > a.t ? 1 : -1)) || (a.i - b.i))
    .slice(0, CONTEXT_LIMITS.pages_shown_max)
    .map(({ p, n }) => ({
      slug: String(p.slug == null ? '' : p.slug),
      title: clip(p.title, CONTEXT_LIMITS.page_title_max_chars),
      source_count: n,
      summary: clip(p.summary, CONTEXT_LIMITS.page_summary_max_chars),
      updated: updatedDateOf(p),
    }));
  const limits = c.limits && typeof c.limits === 'object' && !Array.isArray(c.limits) ? c.limits : {};
  return {
    enabled: c.enabled === true,
    role: c.role == null ? null : c.role,
    total_pages: pages.length,
    pages_shown: ranked.length,
    pages: ranked,
    existing: listOf(c.existing),
    discarded: listOf(c.discarded),
    limits: { ...limits, ...CONTEXT_LIMITS },
  };
}

// The printed form: valid JSON, one page per line (no indentation inside a page).
function formatContext(compact) {
  const lines = ['{'];
  const keys = Object.keys(compact);
  keys.forEach((k, ki) => {
    const last = ki === keys.length - 1 ? '' : ',';
    const v = compact[k];
    if (Array.isArray(v) && v.length) {
      lines.push(`  ${JSON.stringify(k)}: [`);
      v.forEach((item, i) => lines.push(`    ${JSON.stringify(item)}${i === v.length - 1 ? '' : ','}`));
      lines.push(`  ]${last}`);
    } else {
      lines.push(`  ${JSON.stringify(k)}: ${JSON.stringify(v)}${last}`);
    }
  });
  lines.push('}');
  return lines.join('\n');
}

// ---- rules ---------------------------------------------------------------
function cleanText(v) {
  return String(v).normalize('NFC').replace(/\s+/g, ' ').trim();
}

// Lowercase, accents folded, every run of non-alphanumerics becomes "-",
// trimmed of "-", at most 60 chars. A topic with no ASCII letters or digits
// (e.g. Chinese) falls back to a stable "topic-<sha256 prefix>".
function topicSlug(topic) {
  const t = cleanText(topic);
  let s = t.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
  s = s.slice(0, LIMITS.slug_max_chars).replace(/-+$/g, '');
  if (s) return s;
  return `topic-${crypto.createHash('sha256').update(t.toLowerCase(), 'utf8').digest('hex').slice(0, 12)}`;
}

// Sentences end at . ! ? (ASCII or full-width) followed by whitespace or the
// end, or at 。！？ anywhere. A trailing fragment without an end mark counts
// as one. "v0.6.6.3" is one token, not four sentences.
function countSentences(text) {
  const s = cleanText(text);
  if (!s) return 0;
  const parts = s.split(/(?<=[.!?])\s+|(?<=[。！？])\s*/u)
    .map((p) => p.replace(/^[\s.!?。！？]+|[\s]+$/gu, ''))
    .filter((p) => /[\p{L}\p{N}]/u.test(p));
  return parts.length;
}

const EMAIL_RE = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/;
const ISO_DATE_RE = /\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?\b/g;
const PHONE_CANDIDATE_RE = /\+?\(?\d[\d\s().-]*\d/g;

// A digit run is a phone number when it holds 7-15 digits and looks dialled:
// a leading "+", three or more groups, a group of 7+ digits, or "ddd-dddd".
// Versions (0.6.6.3), years (2025-2026), ISO dates and counts (1,500) pass.
function looksLikePhone(text) {
  const masked = String(text).replace(ISO_DATE_RE, ' ');
  for (const m of masked.matchAll(PHONE_CANDIDATE_RE)) {
    const cand = m[0];
    const digits = cand.replace(/\D/g, '');
    if (digits.length < 7 || digits.length > 15) continue;
    if (/^\d+(\.\d+)+$/.test(cand) && !/^\d{3}\.\d{3}\.\d{4}$/.test(cand)) continue; // version-like
    const groups = cand.split(/[\s().-]+/).filter(Boolean);
    if (cand.startsWith('+') || groups.length >= 3 || groups.some((g) => g.length >= 7) || /(?<!\d)\d{3}-\d{4}(?!\d)/.test(cand)) {
      return true;
    }
  }
  return false;
}

// Returns the kind of personal data found, or null.
function findPersonalData(text) {
  if (EMAIL_RE.test(String(text))) return 'an email address';
  if (looksLikePhone(text)) return 'a phone number';
  return null;
}

const DATE_ONLY_RE = /^(\d{4})-(\d{2})-(\d{2})$/;

// Optional depth signal: the newest updated date of the pages counted, YYYY-MM-DD,
// a real calendar date, not after today (UTC). Returns the date or undefined.
function validateLastUpdated(v, now) {
  if (v === undefined || v === null) return undefined;
  const m = typeof v === 'string' ? v.match(DATE_ONLY_RE) : null;
  if (!m) throw new Error('last_updated must be a date YYYY-MM-DD (the newest updated date of the pages counted), or left out.');
  const d = new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])));
  if (d.toISOString().slice(0, 10) !== v) throw new Error(`last_updated ${v} is not a real date.`);
  const at = now instanceof Date ? now : new Date(now == null ? Date.now() : now);
  const today = at.toISOString().slice(0, 10);
  if (v > today) throw new Error(`last_updated ${v} is in the future (today is ${today}).`);
  return v;
}

function isCount(v) {
  return typeof v === 'number' && Number.isInteger(v) && v >= 0;
}

// Pure: the agent's JSON -> a normalised submission, or null for {"topic": null}.
// Throws a one-line Error naming the field on anything else.
function validateSubmission(input, { now } = {}) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) {
    throw new Error('submit expects a JSON object {topic, summary, wiki_pages, notes, source_page_ids} or {"topic": null}.');
  }
  if (!('topic' in input)) throw new Error('topic is required: a string, or null when there is nothing to write.');
  if (input.topic === null) return null;
  if (typeof input.topic !== 'string') throw new Error('topic must be a string or null.');
  const topic = cleanText(input.topic);
  if (!topic) throw new Error('topic must not be empty (use {"topic": null} when there is nothing to write).');
  if (topic.length > LIMITS.topic_max_chars) throw new Error(`topic is ${topic.length} chars; the limit is ${LIMITS.topic_max_chars}.`);

  if (typeof input.summary !== 'string' || !cleanText(input.summary)) throw new Error('summary must be a non-empty string.');
  const summary = cleanText(input.summary);
  if (summary.length > LIMITS.summary_max_chars) {
    throw new Error(`summary is ${summary.length} chars; the limit is ${LIMITS.summary_max_chars}.`);
  }
  const n = countSentences(summary);
  if (n < LIMITS.summary_min_sentences || n > LIMITS.summary_max_sentences) {
    throw new Error(`summary has ${n} sentence(s); write 2-3 sentences.`);
  }
  for (const [field, value] of [['topic', topic], ['summary', summary]]) {
    const kind = findPersonalData(value);
    if (kind) throw new Error(`${field} contains ${kind}; remove all personal data (emails, phone numbers, addresses, names).`);
  }

  if (!isCount(input.wiki_pages)) throw new Error('wiki_pages must be an integer >= 0.');
  if (!isCount(input.notes)) throw new Error('notes must be an integer >= 0.');

  const ids = input.source_page_ids;
  if (!Array.isArray(ids)) throw new Error('source_page_ids must be an array of strings.');
  if (ids.length > LIMITS.source_page_ids_max) {
    throw new Error(`source_page_ids has ${ids.length} entries; the limit is ${LIMITS.source_page_ids_max}.`);
  }
  const sourceIds = ids.map((id) => {
    if (typeof id !== 'string' || !id.trim() || id.trim().length > LIMITS.source_page_id_max_chars) {
      throw new Error(`source_page_ids must hold non-empty strings of at most ${LIMITS.source_page_id_max_chars} chars.`);
    }
    return id.trim();
  });

  const lastUpdated = validateLastUpdated(input.last_updated, now);

  const sub = {
    topic,
    topic_slug: topicSlug(topic),
    summary,
    wiki_pages: input.wiki_pages,
    notes: input.notes,
    source_page_ids: sourceIds,
  };
  if (lastUpdated !== undefined) sub.last_updated = lastUpdated;
  return sub;
}

// Word tokens of a topic slug (ASCII slugs only; a "topic-<hash>" fallback has none).
function slugWords(slug) {
  if (/^topic-[0-9a-f]{12}$/.test(slug)) return [];
  return slug.split('-').filter(Boolean);
}

// A topic is a sub-area of another when every word of one is in the other
// ("HiJavis" and "HiJavis iOS app", "Machine learning" and "AI and machine learning").
function isSubArea(slugA, slugB) {
  const a = slugWords(slugA);
  const b = slugWords(slugB);
  if (!a.length || !b.length) return false;
  const [small, big] = a.length <= b.length ? [a, b] : [b, a];
  const set = new Set(big);
  return small.every((w) => set.has(w));
}

// Pure: the agent's JSON -> a list of 0-3 normalised submissions, strongest first,
// each with rank 1..n. Takes {"topics": [...]}, {"topic": null} (nothing to write),
// or the 0.1.0 single-topic object. Throws a one-line Error naming the topic index.
function validateSubmissions(input, opts = {}) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) {
    throw new Error('submit expects a JSON object {"topics": [{topic, summary, wiki_pages, notes, source_page_ids}, ...]} or {"topics": []}.');
  }
  if (!('topics' in input)) {
    const one = validateSubmission(input, opts);
    return one === null ? [] : [{ ...one, rank: 1 }];
  }
  const list = input.topics;
  if (!Array.isArray(list)) throw new Error('topics must be an array (strongest first, at most 3).');
  if (list.length > LIMITS.topics_max) {
    throw new Error(`topics has ${list.length} entries; submit at most ${LIMITS.topics_max} topics.`);
  }
  const subs = list.map((item, i) => {
    let sub;
    try {
      if (!item || typeof item !== 'object' || Array.isArray(item)) throw new Error('must be an object {topic, summary, wiki_pages, notes, source_page_ids}.');
      if (item.topic === null || item.topic === undefined) throw new Error('topic must be a string (leave the topic out of the list instead of null).');
      sub = validateSubmission(item, opts);
    } catch (e) {
      throw new Error(`topics[${i}]: ${e.message}`);
    }
    return { ...sub, rank: i + 1 };
  });
  for (let i = 0; i < subs.length; i += 1) {
    for (let j = 0; j < i; j += 1) {
      if (subs[i].topic_slug === subs[j].topic_slug) {
        throw new Error(`topics[${i}] is the same topic as topics[${j}] (duplicate slug ${subs[i].topic_slug}).`);
      }
      if (isSubArea(subs[i].topic_slug, subs[j].topic_slug)) {
        throw new Error(`topics[${i}] and topics[${j}] overlap: one is a sub-area of the other; merge them into one topic.`);
      }
    }
  }
  return subs;
}

function rowItem(sub, now) {
  const payload = {
    topic: sub.topic,
    topic_slug: sub.topic_slug,
    summary: sub.summary,
    wiki_pages: sub.wiki_pages,
    notes: sub.notes,
    source_page_ids: sub.source_page_ids,
  };
  if (sub.last_updated !== undefined) payload.last_updated = sub.last_updated;
  if (sub.rank !== undefined) payload.rank = sub.rank;
  payload.written_at = now;
  payload.skill_version = SKILL_VERSION;
  return { dedup_key: sub.topic_slug, status: 'pending', payload };
}

// Pure: validated submissions -> ONE POST /api/skill/data upsert body, one pending
// row per topic in rank order. Upsert never deletes: rows not resent are kept.
function buildBodyMany(subs, { now } = {}) {
  const at = now || new Date().toISOString();
  return { skill: SLUG, type: TYPE, merge: 'upsert', items: subs.map((s) => rowItem(s, at)) };
}

// Pure: a validated submission -> the POST /api/skill/data body (one pending row).
function buildBody(sub, { now } = {}) {
  return buildBodyMany([sub], { now });
}

module.exports = {
  SLUG,
  TYPE,
  SKILL_VERSION,
  DEFAULT_SERVER,
  LIMITS,
  CONTEXT_LIMITS,
  HttpError,
  serverUrl,
  requireToken,
  getContext,
  compactContext,
  formatContext,
  postSkillData,
  topicSlug,
  countSentences,
  findPersonalData,
  validateSubmission,
  validateSubmissions,
  validateLastUpdated,
  isSubArea,
  buildBody,
  buildBodyMany,
};
