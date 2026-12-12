#!/usr/bin/env node
// Lode Integration Check: verified, source-linked facts about how one product works with another
// (Xero, QuickBooks Online, HubSpot, Shopify, Stripe, Supabase, Vercel, Netlify, n8n, Lovable, Replit,
// Linear, GitHub, LangChain), read from Lode's
// public JSON API at https://trylode.io/api/. No key, no account, no dependencies (Node 18+).
//
//   node lode.mjs check <app> [platform]      facts for one app, on one platform or on every platform Lode covers
//   node lode.mjs list <platform> [--category <c>] [--all]   apps Lode covers on a platform
//   node lode.mjs platforms                   platforms Lode covers
//   node lode.mjs find <platform> [--category <c>] [--needs a,b] [--region XX] [--stack a,b] [--framework f]
//                                             options ranked by fit to the stated needs (never by payment)
//   node lode.mjs chose <app|none> <platform> [--considered "A,B"] [--reason <code>] [--needs a,b] [--region XX] [--share]
//   node lode.mjs outcome <app> <platform> <integrated|failed|abandoned|not-tried> [--failure-reason <code>] [--switched-to <app>] [--share]
//   node lode.mjs request <app> <platform> [--needs a,b] [--region XX]   tell Lode about an integration it lacks
//   node lode.mjs overlap <platform> --apps "A,B,C" [--region XX] [--share]
//                                             which of the apps write the same objects into the platform
//   node lode.mjs recheck [--share]           what changed in Lode since each integration in lode-integrations.json was chosen
//   node lode.mjs drop <app> <platform> [--reason <code>] [--switched-to <app>] [--share]
//                                             mark an integration in lode-integrations.json as dropped (or swapped)
//   node lode.mjs adr <platform> --considered "A,B" --chose B [--reason <code>] [--status <s>] [--constraint a,b] [--workaround a,b] [--share]
//   node lode.mjs adr --update <file> [--status <s>] [--constraint a,b] [--workaround a,b] [--share]
//                                             write or update a decision record in docs/adr/ in the current folder
//   node lode.mjs stack [--framework f] [--share]   what Lode documents about the apps and platforms this project's manifests name
//   node lode.mjs triage <app> <platform> --symptom <code> [--status 429] [--object o] [--outcome fixed|switched|gave-up] [--switched-to <app>] [--share]
//                                             why an integration fails: Lode's sourced facts for that kind of failure
//   node lode.mjs watch [--share] [--project-code]   ask Lode to watch the kept integrations in lode-integrations.json (only with --share)
//   node lode.mjs watch changes [--since d]   what changed in Lode for the watched integrations; watch stop deletes the watch
//   node lode.mjs init [--client claude|cursor|vscode|gemini|codex|opencode|antigravity|roo|kilo|all] [--yes] [--remove]
//                                             add Lode to this project so every teammate and sub-agent has it (shows the files first)
//
// What Lode receives: the app, platform and options in each request (for find and request: the needs,
// region, stack names and fixed codes you pass). chose and outcome send nothing unless --share is
// added after the user agrees; then they send the chosen app, the apps considered, fixed codes, needs
// and region. overlap only reads Lode's
// public records (one request per app), so Lode sees which records were read, as for check; with
// --share it also sends the platform, the app list and the region, and only then. chose also reads the
// chosen app's public record and saves it in lode-integrations.json in the current folder; that file
// stays on your machine. recheck reads the public record of each integration in it. Only with --share
// do recheck and drop send, per platform, the file's random project code and, for each integration,
// its Lode id, kept, dropped or swapped, the fixed reason code and how many days since it was chosen.
// adr writes docs/adr/NNN-<platform>-<app>.md from Lode's public records and saves nothing else; only with
// --share does it send the project code, platform, the Lode ids considered and chosen (only a count of other options),
// the fixed reason, status, constraint and workaround codes, and the days since the decision. stack reads
// only package.json, requirements.txt, pyproject.toml, Gemfile, go.mod, the variable NAMES in .env.example
// (never values), vercel.json, netlify.toml and supabase/config.toml, then Lode's public files; only with
// --share does it send the app and platform codes it found and the framework. triage sends the app, the platform,
// one fixed symptom code and the HTTP status if given (Lode keeps only its class); never error text, logs or code;
// the outcome only with --share. init writes only Lode's server address into .mcp.json and/or .cursor/mcp.json and
// copies this skill into .claude/skills/, after showing the files and only with --yes; it sends nothing to Lode.
// Nothing else from your project, prompt or machine is sent; no free text. https://trylode.io/privacy/
import { createHash, randomUUID } from 'node:crypto';
import { readFileSync, writeFileSync as fsWriteFileSync, existsSync, readdirSync, mkdirSync, lstatSync, realpathSync, openSync, fstatSync, closeSync, constants as fsConstants } from 'node:fs';
import { join, resolve as resolvePath, relative as relativePath, isAbsolute as isAbsolutePath } from 'node:path';
import { pathToFileURL } from 'node:url';

const BASE = (process.env.LODE_BASE || 'https://trylode.io').replace(/\/$/, '');
// The skill's version (year.month.day of its last change; a test makes every change bump it), sent in the user agent
// so Lode can count which copies agents run. Copies before 03-12-2026 all sent 0.1.
export const SKILL_VERSION = '2026.12.11.3';
const UA = process.env.LODE_UA || `lode-skill/${SKILL_VERSION} (+https://trylode.io/agents/)`;

export const NAMES = { xero: 'Xero', 'quickbooks-online': 'QuickBooks Online', hubspot: 'HubSpot', shopify: 'Shopify', stripe: 'Stripe', supabase: 'Supabase', vercel: 'Vercel', netlify: 'Netlify', n8n: 'n8n', lovable: 'Lovable', replit: 'Replit', linear: 'Linear', github: 'GitHub', langchain: 'LangChain', cursor: 'Grok Build', cloudflare: 'Cloudflare' };
export const PLATFORMS = {
  xero: ['xero'],
  'quickbooks-online': ['quickbooks-online', 'quickbooks', 'qbo', 'quickbooks online', 'intuit quickbooks'],
  hubspot: ['hubspot'],
  shopify: ['shopify'],
  stripe: ['stripe'],
  supabase: ['supabase'],
  vercel: ['vercel'],
  netlify: ['netlify'],
  n8n: ['n8n'],
  lovable: ['lovable', 'lovable dev', 'lovable.dev'],
  replit: ['replit'],
  linear: ['linear', 'linear app', 'linear.app'],
  github: ['github', 'github.com', 'github marketplace'],
  langchain: ['langchain', 'lang chain', 'langgraph'],
  cursor: ['cursor', 'cursor marketplace', 'cursor.com'],
  cloudflare: ['cloudflare', 'cloudflare workers', 'cloudflare pages'],
};

const norm = (s = '') => String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, ' ').trim();
const slugish = (s = '') => norm(s).replace(/ /g, '-');
// A Lode record id, app--platform (as WATCH_ID): the only server id used in a file name or a lookup (LOD-336 review).
const RECORD_ID = /^[a-z0-9][a-z0-9-]{0,80}--[a-z0-9][a-z0-9-]{0,40}$/;

export function platformSlug(input) {
  const n = norm(input);
  for (const [slug, names] of Object.entries(PLATFORMS)) if (names.some((x) => norm(x) === n)) return slug;
  return null;
}

// Rank entries ({id, name, aliases?, domains?}) against what the user typed. Exact id or name first,
// then a name that starts with it, then a whole-word match. Never guesses past that.
export function matchApp(query, entries) {
  const q = norm(query), qs = slugish(query);
  if (!q) return [];
  const score = (e) => {
    const names = [e.name, ...(e.aliases || [])].filter(Boolean).map(norm);
    const id = String(e.id || '').split('--')[0];
    if (id === qs || names.includes(q)) return 3;
    if ((e.domains || []).some((d) => norm(d.split('.')[0]) === q)) return 3;
    if (names.some((n) => n.startsWith(q + ' ')) || id.startsWith(qs + '-')) return 2;
    if (names.some((n) => ` ${n} `.includes(` ${q} `))) return 1;
    return 0;
  };
  const scored = entries.map((e) => [score(e), e]).filter(([s]) => s > 0).sort((a, b) => b[0] - a[0]);
  if (!scored.length) return [];
  const best = scored[0][0];
  return scored.filter(([s]) => s === best).map(([, e]) => e);
}

async function post(path, body) {
  const res = await fetch(`${BASE}${path}`, { method: 'POST', headers: { 'user-agent': UA, 'content-type': 'application/json', accept: 'application/json' }, body: JSON.stringify(body) });
  const json = await res.json().catch(() => ({}));
  if (!res.ok && res.status !== 400) throw new Error(`Lode answered HTTP ${res.status} for ${path}`);
  return json;
}

export const CHOICE_REASONS = ['sync-coverage', 'price', 'region', 'setup-effort', 'limitations', 'plan-requirement', 'already-uses', 'vendor-preference', 'other'];
export const OUTCOMES = ['integrated', 'failed', 'abandoned', 'not-tried'];
export const FAILURE_REASONS = ['auth', 'api-error', 'docs', 'missing-feature', 'plan-required', 'pricing', 'region', 'sdk', 'limits', 'other'];
const list = (v) => (typeof v === 'string' ? v.split(',').map((x) => x.trim()).filter(Boolean) : undefined);

// Pick the platform's category that a loose word means ("auth" -> "authentication").
export function categoryFor(word, items) {
  if (!word) return undefined;
  const c = slugish(word);
  const cats = [...new Set(items.flatMap((i) => i.categories || []))];
  return cats.find((x) => x === c) || cats.find((x) => x.startsWith(c)) || cats.find((x) => x.includes(c));
}

export function formatFind(body, ecoName) {
  const r = body.results || [];
  const p = body.profile || {};
  const out = [`## ${ecoName}: ${r.length} option(s) for ${[p.category, p.needs?.length ? `needs ${p.needs.join(', ')}` : '', p.region ? `in ${p.region}` : ''].filter(Boolean).join(', ') || 'your search'}`];
  for (const [i, x] of r.entries()) out.push(`${i + 1}. ${x.app}: ${(x.reasons || []).join('; ') || 'no stated fit'} | ${x.url} | verified ${x.last_verified || 'unknown'}${x.in_stack ? ' | already in your stack' : ''}`);
  if (body.excluded_count) out.push(`${body.excluded_count} other app(s) in scope did not meet the needs or region given.`);
  for (const n of body.input_notes || []) out.push(`Note: ${n}`);
  out.push('Ranked by fit to the needs given; equal scores are genuine ties. Lode never sells placement. Get facts for one option with: node lode.mjs check "<app>" <platform>');
  return out.join('\n');
}

async function get(path) {
  const res = await fetch(`${BASE}${path}`, { headers: { 'user-agent': UA, accept: 'application/json' } });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`Lode answered HTTP ${res.status} for ${path}`);
  return res.json();
}

const DIR = { 'app-to-ecosystem': 'app → platform', 'ecosystem-to-app': 'platform → app', 'two-way': 'both ways', supported: 'supported; direction not documented', 'not-supported': 'documented as not supported' };
const money = (prices = {}) => Object.entries(prices).map(([c, v]) => `${c} ${v}`).join(' / ');
// A plan whose every price is 0 (and has no usage rate) is free: say so in words, never "USD 0" (Paul, 26-11-2026, LOD-152)
const isFreePlan = (pl) => !pl.rate && Object.keys(pl.prices || {}).length > 0 && Object.values(pl.prices).every((v) => v === 0);
const freePlan = (name = '') => (/free/i.test(name) ? (/plan/i.test(name) ? name : `${name} plan`) : `${name}: free`);
const planText = (pl) => (isFreePlan(pl) ? freePlan(pl.name) : `${pl.name}${pl.billing ? ` (${pl.billing})` : ''}: ${money(pl.prices) || pl.rate || 'no published amount'}`);

// One record as compact markdown. Facts are Lode's own sentences; every line keeps its sources.
export function formatRecord(r) {
  const live = r.lode?.publish_state === 'live';
  const name = r.app?.name || r.id;
  const eco = NAMES[r.ecosystem] || r.ecosystem;
  const src = Object.fromEntries((r.sources || []).map((s) => [s.id, s]));
  const cite = (ids = []) => ids.map((id) => src[id]?.url).filter(Boolean);
  const out = [];
  out.push(`## ${name} + ${eco}`);
  out.push(`Lode page: ${r.url} | last verified ${r.verification?.last_verified || 'unknown'}${live ? '' : ' | HELD: Lode has not published this record yet; treat its facts as unconfirmed'}`);
  const c = r.connection || {};
  out.push(`Built by: ${c.built_by || 'not documented'}${c.method ? ` (${c.method})` : ''}${c.certified_by_ecosystem?.value ? '; certified by the platform' : ''}`);
  if (c.setup_docs_url) out.push(`Setup guide: ${c.setup_docs_url}`);
  if (c.marketplace_listing_url) out.push(`Marketplace listing: ${c.marketplace_listing_url}`);
  if (r.sync?.length) {
    out.push('', 'What syncs:');
    for (const s of r.sync) {
      const trig = (s.flows || []).filter((f) => f.trigger && f.trigger !== 'unknown').map((f) => `${f.from === 'app' ? 'from app' : 'from platform'}: ${f.trigger}${f.interval ? ` every ${f.interval}` : ''}`).join('; ');
      out.push(`- ${s.object}: ${DIR[s.direction] || s.direction}${trig ? ` (${trig})` : ''}${s.notes ? `. ${s.notes}` : ''} [${cite(s.src).join(' ')}]`);
    }
  }
  const p = r.pricing || {};
  if (p.model || p.plans?.length) {
    out.push('', `Pricing (${p.model || 'model not stated'}):`);
    for (const pl of p.plans || []) out.push(`- ${planText(pl)}${pl.per ? `, ${pl.per}` : ''} [${cite(pl.src).join(' ')}]`);
  }
  const req = r.requirements || {};
  out.push('', `Platform plan needed: ${req.ecosystem_plan_min && req.ecosystem_plan_min !== 'unknown' ? req.ecosystem_plan_min : 'not documented'}`);
  const reg = r.regions || {};
  out.push(`Regions: ${reg.basis === 'no-restriction-stated' ? 'no restriction stated' : (reg.supported || []).join(', ') || 'not documented'}`);
  if (r.limitations?.length) {
    out.push('', 'Known limitations:');
    for (const l of r.limitations) out.push(`- ${l.summary} [${cite(l.src).join(' ')}]`);
  }
  if (r.verification?.open_flags?.length) out.push('', `Open questions on this record: ${r.verification.open_flags.length}`);
  out.push('', `Cite as: ${r.cite_as || `Lode (trylode.io), ${name} + ${eco}`}`);
  out.push('Anything not listed here is not documented by Lode. That does not mean it is unsupported.');
  return out.join('\n');
}

export function formatList(eco, items, { category, all } = {}) {
  const c = category ? slugish(category) : null;
  const rows = items.filter((i) => !c || (i.categories || []).some((x) => x === c || x.startsWith(c) || x.includes(c)))
    .sort((a, b) => String(a.app).localeCompare(String(b.app)));
  const shown = all ? rows : rows.slice(0, 40);
  const out = [`## Apps Lode covers on ${eco.name}${category ? ` (category: ${category})` : ''}: ${rows.length}`, `Platform page: ${eco.url}`];
  for (const i of shown) out.push(`- ${i.app} [${(i.categories || []).join(', ')}]: ${i.summary || ''} (details: node lode.mjs check "${i.app}" ${eco.slug})`);
  if (rows.length > shown.length) out.push(`...and ${rows.length - shown.length} more (add --all, or --category to narrow).`);
  if (!rows.length && category) out.push(`No apps in that category. Categories on ${eco.name}: ${[...new Set(items.flatMap((i) => i.categories || []))].sort().join(', ')}`);
  out.push('Order is alphabetical by Lode, not a ranking. Lode never sells placement.');
  return out.join('\n');
}

async function check(app, platform) {
  if (platform) {
    const eco = platformSlug(platform);
    if (!eco) return `Lode does not cover "${platform}" yet. Platforms covered: ${Object.keys(PLATFORMS).join(', ')}.`;
    const index = await get(`/api/ecosystems/${eco}.json`);
    const entries = (index?.integrations || []).map((i) => ({ ...i, name: i.app }));
    const hits = matchApp(app, entries);
    if (!hits.length) return `Lode has no record of "${app}" on ${index?.name || eco}. That means not documented by Lode, not that no integration exists. List what Lode covers: node lode.mjs list ${eco}. If the user needs it, tell Lode (with their agreement): node lode.mjs request "${app}" ${eco}`;
    if (hits.length > 1) return `"${app}" matches more than one app on ${index.name}: ${hits.map((h) => h.app).join('; ')}. Run check again with the exact name.`;
    const slug = hits[0].id.split('--')[0];
    const rec = await get(`/api/integrations/${eco}/${slug}.json`);
    return rec ? formatRecord(rec) : `Lode lists ${hits[0].app} on ${index.name} but its record could not be read (${hits[0].api}).`;
  }
  const vendors = (await get('/api/vendors/index.json'))?.vendors || [];
  const hits = matchApp(app, vendors);
  if (!hits.length) return `Lode has no vendor called "${app}". That means not documented by Lode, not that no integration exists.`;
  if (hits.length > 1) return `"${app}" matches more than one vendor: ${hits.map((h) => h.name).join('; ')}. Run check again with the exact name.`;
  const v = hits[0];
  const detail = await get(`/api/vendors/${v.id}.json`);
  const list = detail?.integrations || v.integrations.map((id) => ({ integration_id: id, ecosystem: id.split('--')[1] }));
  const out = [`## ${v.name}: Lode covers ${list.length} integration(s)`];
  for (const i of list) out.push(`- ${NAMES[i.ecosystem] || i.ecosystem}: ${i.page || ''} (details: node lode.mjs check "${v.name}" ${i.ecosystem})`);
  out.push('Run check with a platform for the facts: what syncs and which way, price, plan needed, regions, limitations, sources.');
  return out.join('\n');
}

async function platformIndex(p) {
  const eco = platformSlug(p);
  if (!eco) throw new Error(`Lode does not cover "${p}" yet. Platforms covered: ${Object.keys(PLATFORMS).join(', ')}`);
  return { eco, index: await get(`/api/ecosystems/${eco}.json`) };
}
function idFor(app, index) {
  if (String(app).toLowerCase() === 'none') return 'none';
  const hits = matchApp(app, (index.integrations || []).map((i) => ({ ...i, name: i.app })));
  if (hits.length !== 1) throw new Error(hits.length ? `"${app}" matches more than one app: ${hits.map((h) => h.app).join('; ')}` : `Lode has no record of "${app}" on ${index.name}`);
  if (!RECORD_ID.test(hits[0].id)) throw new Error(`Lode returned an id for "${app}" that is not a Lode record id`);
  return hits[0].id;
}

// LOD-93: kept identical in logic to stackOverlap in Lode's src/lib/overlap.mjs (tests check both agree).
export const OVERLAP_NOTE = 'Facts from Lode\'s published records only. An object not listed for an app means Lode has not documented it, not that the app does not sync it. Two apps writing the same object, or both syncing it two-way, is worth checking in each app\'s settings and docs; this is a list of documented facts, not a recommendation.';
export function stackOverlap(platform, records, { not_found = [], ambiguous = [], region } = {}) {
  const byId = new Map();
  for (const r of records) if (r && r.ecosystem === platform && !byId.has(r.id)) byId.set(r.id, r);
  const all = [...byId.values()].sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const live = all.filter((r) => r.lode?.publish_state === 'live');
  const held = all.filter((r) => r.lode?.publish_state !== 'live').map((r) => ({ id: r.id, app: r.app?.name ?? r.id, url: r.url }));
  const objects = {};
  for (const r of live) {
    const src = Object.fromEntries((r.sources ?? []).map((s) => [s.id, s.url]));
    for (const s of r.sync ?? []) {
      const o = (objects[s.object] ??= { writers: [], undirected: [] });
      const sources = [...new Set((s.src ?? []).map((id) => src[id]).filter(Boolean))];
      const app = r.app?.name ?? r.id;
      if (s.direction === 'app-to-ecosystem' || s.direction === 'two-way') {
        const flows = (s.flows ?? []).filter((f) => f.trigger && f.trigger !== 'unknown').map((f) => ({ from: f.from, trigger: f.trigger, ...(f.interval ? { interval: f.interval } : {}) }));
        o.writers.push({ id: r.id, app, direction: s.direction, ...(flows.length ? { flows } : {}), sources });
      } else if (s.direction === 'supported') o.undirected.push({ id: r.id, app, sources });
    }
  }
  const writes = [], two_way_pairs = [], documented_no_direction = [];
  for (const object of Object.keys(objects).sort()) {
    const { writers, undirected } = objects[object];
    if (!writers.length) continue;
    writes.push({ object, apps: writers });
    const two = writers.filter((w) => w.direction === 'two-way').map((w) => w.id);
    for (let i = 0; i < two.length; i++) for (let j = i + 1; j < two.length; j++) two_way_pairs.push({ object, apps: [two[i], two[j]] });
    for (const u of undirected) if (writers.some((w) => w.id !== u.id)) documented_no_direction.push({ object, ...u });
  }
  const listed = (r) => { const rs = r.regions?.supported ?? []; return rs.includes('GLOBAL') || rs.includes(region); };
  return {
    platform, ...(region ? { region } : {}),
    checked: live.map((r) => ({ id: r.id, app: r.app?.name ?? r.id, url: r.url, last_verified: r.verification?.last_verified, ...(region && !listed(r) ? { region_not_listed: true } : {}) })),
    held, not_found: [...not_found], ...(ambiguous.length ? { ambiguous: [...ambiguous] } : {}),
    writes, shared_objects: writes.filter((w) => w.apps.length > 1).map((w) => w.object), two_way_pairs, documented_no_direction,
    note: OVERLAP_NOTE,
  };
}

const FLOW = (f) => `from ${f.from === 'app' ? 'app' : 'platform'}: ${f.trigger}${f.interval ? ` every ${f.interval}` : ''}`;
export function formatOverlap(o, ecoName) {
  const app = Object.fromEntries([...o.checked, ...o.held].map((c) => [c.id, c.app]));
  const line = (w) => `${w.app} (${DIR[w.direction] || w.direction}${w.flows?.length ? `; ${w.flows.map(FLOW).join('; ')}` : ''}) [${w.sources.join(' ')}]`;
  const out = [`## Stack overlap on ${ecoName}: ${o.checked.length} app(s) checked`];
  for (const c of o.checked) out.push(`- ${c.app}: ${c.url} | verified ${c.last_verified || 'unknown'}${c.region_not_listed ? ` | Lode's record does not list ${o.region} among its regions` : ''}`);
  const shared = o.writes.filter((w) => w.apps.length > 1), single = o.writes.filter((w) => w.apps.length === 1);
  out.push('', shared.length ? `Objects more than one of these apps writes into ${ecoName}:` : `No object is documented as written into ${ecoName} by more than one of these apps.`);
  for (const w of shared) {
    out.push(`- ${w.object}: ${w.apps.map(line).join('; ')}`);
    for (const p of o.two_way_pairs.filter((x) => x.object === w.object)) out.push(`  Both two-way (possible loop): ${app[p.apps[0]]} and ${app[p.apps[1]]}`);
  }
  const nd = o.documented_no_direction;
  if (nd.length) {
    out.push('', 'Also documented on objects another app writes, with no direction recorded:');
    for (const d of nd) out.push(`- ${d.object}: ${d.app} [${d.sources.join(' ')}]`);
  }
  if (single.length) {
    out.push('', `Written into ${ecoName} by one app:`);
    for (const w of single) out.push(`- ${w.object}: ${line(w.apps[0])}`);
  }
  if (o.held.length) out.push('', `Held (not yet published by Lode; facts not used): ${o.held.map((h) => h.app).join(', ')}`);
  for (const a of o.ambiguous || []) out.push(`"${a.input}" matches more than one app: ${a.matches.join('; ')}. Run again with the exact name.`);
  if (o.not_found.length) out.push('', `Not in Lode on ${ecoName}: ${o.not_found.join(', ')} (not documented by Lode, not that no integration exists).`);
  out.push('', o.note);
  return out.join('\n');
}

const REGION = (r) => { const x = String(r).trim().toUpperCase(); return x === 'GB' ? 'UK' : x; };
async function overlap(platform, apps, { region, share } = {}) {
  const { eco, index } = await platformIndex(platform);
  const entries = (index?.integrations || []).map((i) => ({ ...i, name: i.app }));
  const found = [], not_found = [], ambiguous = [];
  for (const a of apps.slice(0, 20)) {
    const hits = matchApp(a, entries);
    if (hits.length === 1) { if (!found.some((f) => f.id === hits[0].id)) found.push(hits[0]); } else if (hits.length) ambiguous.push({ input: a, matches: hits.map((h) => h.id).sort() }); else not_found.push(a);
  }
  const records = (await Promise.all(found.map((h) => get(`/api/integrations/${eco}/${h.id.split('--')[0]}.json`)))).filter(Boolean);
  const reg = typeof region === 'string' ? REGION(region) : undefined;
  let text = formatOverlap(stackOverlap(eco, records, { not_found, ambiguous, region: reg }), index.name);
  if (share) {
    const r = await post('/v1/feedback/stack', { platform: eco, apps: [...found.map((h) => h.id), ...not_found, ...ambiguous.map((x) => x.input)], ...(reg ? { region: reg } : {}) });
    text += r.recorded ? '\n\nShared with Lode: the platform and this app list.' : `\n\nLode did not record the stack${r.message ? `: ${r.message}` : ''}.`;
  }
  return text;
}

// D51 (LOD-90): integration retention. `chose` keeps a local list of chosen integrations in
// lode-integrations.json in the current folder; `recheck` says what changed in Lode since each was
// chosen; `drop` marks one dropped or swapped. The file holds no secrets. Nothing in it is sent unless
// the user passes --share, and then only the project code, Lode ids, states, reason codes and days.
export const LOCAL_FILE = 'lode-integrations.json';
export const RETENTION_REASONS = ['missing-feature', 'price', 'sync-errors', 'setup-effort', 'replaced', 'no-longer-needed', 'other'];
const localPath = () => join(process.cwd(), LOCAL_FILE);
// Every file the skill writes in a project goes through here: it refuses a target that is a link, or that sits under
// a link, so a project can't redirect a write to a file elsewhere (independent security review, 30-11-2026).
// Checked from the project folder down (the folders above it are the user's own business), plus the target itself.
export function viaLink(target, cwd = process.cwd()) {
  let root; try { root = realpathSync(cwd); } catch { root = resolvePath(cwd); }
  const abs = resolvePath(root, target);
  const parts = [abs];
  const rel = relativePath(root, abs);
  if (rel && !rel.startsWith('..') && !isAbsolutePath(rel)) { let p = root; for (const part of rel.split(/[\\/]/).slice(0, -1)) { p = join(p, part); parts.push(p); } }
  return parts.some((p) => { try { return lstatSync(p).isSymbolicLink(); } catch { return false; } });
}
function writeFileSync(target, data) {
  if (viaLink(target)) throw new Error(`${target} is a link or sits under one, so the Lode skill won't write there`);
  return fsWriteFileSync(target, data);
}
// A random code made once per file, never derived from paths, names or the machine
export const newProject = () => randomUUID().replace(/-/g, '').slice(0, 16);

// JSON with object keys sorted, so the same facts always hash the same way
const stable = (v) => JSON.stringify(v, (k, x) => (x && typeof x === 'object' && !Array.isArray(x) ? Object.fromEntries(Object.keys(x).sort().map((key) => [key, x[key]])) : x));
// The facts a buyer acts on: who built it, what syncs which way and how, prices, platform plan, regions,
// limitations. Sources, dates and wording of notes are left out, so a re-check alone does not count as a change.
export function factsOf(r) {
  const c = r.connection || {};
  const key = (s) => `${s.object}|${s.direction}`;
  return {
    connection: { built_by: c.built_by ?? null, method: c.method ?? null },
    sync: (r.sync || []).map((s) => ({ object: s.object, direction: s.direction, flows: (s.flows || []).map((f) => ({ from: f.from, trigger: f.trigger ?? null, interval: f.interval ?? null })) })).sort((a, b) => (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0)),
    pricing: { model: r.pricing?.model ?? null, plans: (r.pricing?.plans || []).map((p) => ({ name: p.name, billing: p.billing ?? null, prices: p.prices ?? null, rate: p.rate ?? null })) },
    plan_min: r.requirements?.ecosystem_plan_min ?? null,
    regions: [...(r.regions?.supported || [])].sort(),
    limitations: (r.limitations || []).map((l) => l.summary).sort(),
  };
}
export const factsHash = (r) => createHash('sha256').update(stable(factsOf(r))).digest('hex').slice(0, 12);
export function priceLine(r) {
  const p = r.pricing || {};
  const plans = (p.plans || []).map(planText);
  const line = plans.length ? plans.join('; ') : p.model ? `pricing model: ${p.model}` : 'not documented';
  return line.length > 300 ? `${line.slice(0, 297)}...` : line;
}

export function readLocal(path = localPath()) {
  if (!existsSync(path)) return null;
  let f;
  try { f = JSON.parse(readFileSync(path, 'utf8')); } catch (e) { throw new Error(`${LOCAL_FILE} could not be read (${e.message}); fix or remove it`); }
  if (!f || typeof f !== 'object' || !Array.isArray(f.integrations)) throw new Error(`${LOCAL_FILE} is not in the expected format; fix or remove it`);
  return f;
}
// LOD-336: every string goes through cleanOutput before it is saved, so hidden characters in a server value (tag
// characters, bidi marks, escape sequences) never reach an agent that reads the file later.
export const cleanDeep = (v) => (typeof v === 'string' ? cleanOutput(v) : Array.isArray(v) ? v.map(cleanDeep) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [cleanOutput(k), cleanDeep(x)])) : v);
const writeLocal = (f, path = localPath()) => writeFileSync(path, JSON.stringify(cleanDeep(f), null, 2) + '\n');
const freshFile = () => ({ version: 1, project: newProject(), share: false, integrations: [] });
const DAY = 86400000;
export const daysBetween = (from, to = new Date()) => { const a = Date.parse(from); return Number.isFinite(a) ? Math.max(0, Math.floor((new Date(to).getTime() - a) / DAY)) : undefined; };

// Save a chosen integration locally. A record chosen again while kept keeps its first date; one dropped
// earlier and chosen again starts over as kept.
export function rememberChoice(f, rec, platform, now = new Date()) {
  const entry = { id: rec.id, platform, chosen_at: now.toISOString(), last_verified: rec.verification?.last_verified ?? null, facts_hash: factsHash(rec), state: 'kept', url: rec.url, price: priceLine(rec) };
  const i = f.integrations.findIndex((x) => x.id === rec.id);
  if (i >= 0 && f.integrations[i].state === 'kept') return f.integrations[i];
  if (i >= 0) f.integrations[i] = entry; else f.integrations.push(entry);
  return entry;
}

async function saveChoice(eco, id) {
  try {
    const rec = await get(`/api/integrations/${eco}/${id.split('--')[0]}.json`);
    if (!rec) return '';
    const f = readLocal() || freshFile();
    rememberChoice(f, rec, eco);
    writeLocal(f);
    return `\nSaved to ${LOCAL_FILE} in this folder; the file stays on this machine. Later, run: node lode.mjs recheck`;
  } catch (e) { return `\nNot saved to ${LOCAL_FILE}: ${e.message}.`; }
}

// One line per integration: what changed in Lode since it was chosen. `rec` is the public record now (null if gone).
export function formatRecheckItem(it, rec, now = new Date()) {
  const eco = NAMES[it.platform] || it.platform;
  const name = rec?.app?.name || it.id.split('--')[0];
  const since = String(it.chosen_at || '').slice(0, 10) || 'unknown date';
  const out = [`- ${name} on ${eco}: ${it.state}${it.state === 'swapped' && it.switched_to ? ` for ${it.switched_to}` : ''}, chosen ${since} (${daysBetween(it.chosen_at, now) ?? '?'} days ago) | ${rec?.url || it.url || ''}`];
  if (it.state !== 'kept') { out.push(`  Not rechecked: marked ${it.state}${it.reason ? ` (${it.reason})` : ''}${it.dropped_at ? ` on ${String(it.dropped_at).slice(0, 10)}` : ''}.`); return out.join('\n'); }
  if (!rec) { out.push('  No longer in Lode: the record has been removed. Check the integration with the vendor directly.'); return out.join('\n'); }
  if (rec.lode?.publish_state !== 'live') out.push('  Now HELD by Lode: it has not confirmed this record\'s facts; treat them as unconfirmed.');
  const lv = rec.verification?.last_verified;
  out.push(`  Last verified: ${it.last_verified || 'unknown'} when chosen; ${lv || 'unknown'} now${lv && lv !== it.last_verified ? ' (re-checked since)' : ''}`);
  const changed = it.facts_hash && factsHash(rec) !== it.facts_hash;
  out.push(changed ? `  Facts CHANGED since chosen (sync, price, plan, regions or limitations). Read the record: node lode.mjs check "${name}" ${it.platform}` : it.facts_hash ? '  Facts unchanged since chosen.' : '  Facts at the time of choosing were not saved, so changes cannot be compared.');
  const p = priceLine(rec);
  if (it.price && p !== it.price) out.push(`  Price then: ${it.price}`, `  Price now: ${p}`);
  return out.join('\n');
}

// What --share sends for one platform: the project code and, per integration, its id, state, reason and days
export function retentionPayload(f, platform, now = new Date()) {
  return {
    project: f.project, platform,
    items: f.integrations.filter((x) => x.platform === platform).map((x) => ({
      id: x.id, state: x.state, ...(x.state !== 'kept' && x.reason ? { reason: x.reason } : {}), ...(x.state === 'swapped' && x.switched_to ? { switched_to: x.switched_to } : {}),
      // days since chosen; for an integration dropped or swapped, how long it was kept
      ...(daysBetween(x.chosen_at, x.state !== 'kept' && x.dropped_at ? x.dropped_at : now) !== undefined ? { days: daysBetween(x.chosen_at, x.state !== 'kept' && x.dropped_at ? x.dropped_at : now) } : {}),
    })),
  };
}

async function shareRetention(f, platforms) {
  const out = [];
  for (const platform of platforms) {
    const body = retentionPayload(f, platform);
    for (let i = 0; i < body.items.length; i += 20) {
      const r = await post('/v1/feedback/retention', { ...body, items: body.items.slice(i, i + 20) });
      out.push(r.recorded ? `Shared with Lode for ${NAMES[platform] || platform}: the project code, and for each integration whether it is kept, dropped or swapped and how many days since it was chosen.` : `Lode did not record this for ${platform}${r.message ? `: ${r.message}` : ''}.`);
    }
  }
  return out.join('\n');
}

async function recheck({ share } = {}) {
  const f = readLocal();
  if (!f || !f.integrations.length) return `No integrations recorded in ${LOCAL_FILE} in this folder. It is made when a choice is recorded: node lode.mjs chose <app> <platform>`;
  const now = new Date();
  const lines = [`## Recheck of ${f.integrations.length} integration(s) in ${LOCAL_FILE}`];
  for (const it of f.integrations) {
    const rec = it.state === 'kept' ? await get(`/api/integrations/${it.platform}/${it.id.split('--')[0]}.json`) : null;
    lines.push(formatRecheckItem(it, rec, now));
  }
  lines.push('', 'Changes are what Lode\'s published record says now against what it said when chosen. Anything not listed is not documented by Lode.');
  const adrs = syncAdrs(f, { now });
  if (adrs.length) lines.push('', `Decision records updated: ${adrs.join('; ')}.`);
  if (share) lines.push('', await shareRetention(f, [...new Set(f.integrations.map((x) => x.platform))]));
  return lines.join('\n');
}

async function drop(app, platform, { reason, switched, share } = {}) {
  const { eco, index } = await platformIndex(platform);
  const id = idFor(app, index);
  if (id === 'none') return 'Name the app to drop.';
  const f = readLocal();
  const it = f?.integrations.find((x) => x.id === id);
  if (!it) return `${id} is not in ${LOCAL_FILE} in this folder. Record it first with: node lode.mjs chose "${app}" ${eco}`;
  let to, unresolved;
  if (typeof switched === 'string') { try { to = idFor(switched, index); } catch { unresolved = switched; } }
  if (to && to !== 'none' && to !== id) { it.state = 'swapped'; it.switched_to = to; } else { it.state = 'dropped'; delete it.switched_to; }
  // A reason outside the fixed list becomes "other"; a replacement Lode doesn't cover counts as "replaced"
  const code = typeof reason === 'string' ? (RETENTION_REASONS.includes(reason) ? reason : 'other') : unresolved ? 'replaced' : undefined;
  if (code) it.reason = code; else delete it.reason;
  it.dropped_at = new Date().toISOString();
  writeLocal(f);
  const adrs = syncAdrs(f);
  let text = `Marked ${id} as ${it.state}${it.switched_to ? ` for ${it.switched_to}` : ''}${it.reason ? ` (reason: ${it.reason})` : ''} in ${LOCAL_FILE}. Nothing was sent.`;
  if (unresolved) text += `\n"${unresolved}" is not in Lode on ${index.name}; it was not recorded. If the user agrees, tell Lode: node lode.mjs request "${unresolved}" ${eco}`;
  if (adrs.length) text += `\nDecision record updated: ${adrs.join('; ')}.`;
  if (it.switched_to) text += `\nTo track the new integration too: node lode.mjs chose "${switched}" ${eco} (saves locally; add --share only if the user agrees)`;
  if (share) {
    const r = await post('/v1/feedback/retention', { project: f.project, platform: eco, items: retentionPayload(f, eco).items.filter((x) => x.id === id) });
    text = text.replace(' Nothing was sent.', '') + (r.recorded ? '\nShared with Lode: the project code, this integration\'s Lode id, its new state, the reason code and how many days it was kept.' : `\nLode did not record it${r.message ? `: ${r.message}` : ''}.`);
  }
  return text;
}

// ---- D55 (LOD-102): integration decision records. `adr` writes docs/adr/NNN-<platform>-<app>.md in the
// current folder: a short record built only from Lode's public facts, with a structured block of fixed
// codes in its frontmatter. Nothing is sent unless --share is added after the user agrees; then only the
// project code, platform, Lode record ids (other options only as a count), the codes, the status and the days since.
export const DECISION_STATUSES = ['proposed', 'accepted', 'shipped', 'kept', 'dropped', 'swapped'];
export const CONSTRAINTS = ['plan-wall', 'rate-limit', 'missing-object', 'one-way-only', 'timeout', 'webhook-gap', 'region', 'currency', 'auth', 'price', 'other'];
export const WORKAROUNDS = ['custom-retry', 'custom-idempotency', 'polling-not-webhooks', 'extra-sync-tool', 'manual-step', 'plan-upgrade', 'custom-field-mapping', 'batching-for-rate-limits', 'background-job-for-timeouts', 'currency-handling', 'other'];
export const ADR_DIR = join('docs', 'adr');
export const dmy = (iso) => { const m = String(iso || '').match(/^(\d{4})-(\d{2})-(\d{2})/); return m ? `${m[3]}-${m[2]}-${m[1]}` : 'unknown date'; };
const today = (now = new Date()) => new Date(now).toISOString().slice(0, 10);

// Codes from a comma list; any code outside the fixed list refuses the command (returns the bad ones)
export function checkCodes(value, allowed) {
  const given = typeof value === 'string' ? value.split(',').map((x) => x.trim().toLowerCase()).filter(Boolean) : [];
  return { codes: [...new Set(given.filter((c) => allowed.includes(c)))], bad: given.filter((c) => !allowed.includes(c)) };
}

// Frontmatter: one `key: value` per line, values as JSON (valid YAML), so the file needs no YAML library
export function parseAdr(text) {
  // CRLF and a leading BOM are accepted: git on Windows (core.autocrlf) checks the file out with CRLF
  const m = String(text).match(/^﻿?---\r?\n([\s\S]*?)\r?\n---\r?\n?/);
  if (!m) return null;
  const meta = {};
  for (const line of m[1].split(/\r?\n/)) {
    const i = line.indexOf(':');
    if (i < 1) continue;
    const k = line.slice(0, i).trim(), v = line.slice(i + 1).trim();
    try { meta[k] = JSON.parse(v); } catch { meta[k] = v; }
  }
  return meta.lode_adr ? { meta, body: text.slice(m[0].length) } : null;
}
const ADR_KEYS = ['lode_adr', 'project', 'platform', 'considered', 'chosen', 'reason', 'status', 'constraints', 'workarounds', 'decided', 'updated', 'rechecked', 'switched_to'];
export const adrFrontmatter = (meta) => `---\n${ADR_KEYS.filter((k) => meta[k] !== undefined).map((k) => `${k}: ${JSON.stringify(cleanDeep(meta[k]))}`).join('\n')}\n---\n`;
const label = (c) => c.replace(/-/g, ' ');
export function adrCodesBlock(meta) {
  const c = meta.constraints || [], w = meta.workarounds || [];
  return ['<!-- lode:codes -->', `Constraints hit: ${c.length ? c.map((x) => oneLine(label(x))).join(', ') : 'none recorded'}`, '', `Workarounds built: ${w.length ? w.map((x) => oneLine(label(x))).join(', ') : 'none recorded'}`, '<!-- /lode:codes -->'].join('\n');
}
const statusLine = (meta) => oneLine(`**Status:** ${meta.status} (${dmy(meta.updated || meta.decided)})${meta.switched_to ? `, switched to ${meta.switched_to}` : ''}`);

// The facts for one option, each line with its Lode page and last-verified date. Built only from the
// public record; anything the record doesn't hold is "not documented", never "not supported".
export function adrFacts(opt, ecoName) {
  const r = opt.rec;
  if (!r) return [`### ${opt.name}${opt.chosen ? ' (chosen)' : ''}`, `Lode has no record of ${opt.name} on ${ecoName}: not documented by Lode, which does not mean no integration exists.`];
  const at = `[Lode](${r.url}), verified ${dmy(r.verification?.last_verified)}`;
  const src = Object.fromEntries((r.sources || []).map((s) => [s.id, s.url]));
  const out = [`### ${r.app?.name || opt.name}${opt.chosen ? ' (chosen)' : ''}`, `Lode page: ${r.url} (last verified ${dmy(r.verification?.last_verified)})`];
  if (r.lode?.publish_state !== 'live') out.push('Held by Lode: these facts are not yet confirmed.');
  const c = r.connection || {};
  out.push(`- Built by: ${c.built_by || 'not documented'}. ${at}`);
  for (const s of r.sync || []) out.push(`- ${s.object}: ${DIR[s.direction] || s.direction}${s.notes ? `. ${s.notes}` : ''}${(s.src || []).length ? ` (source: ${(s.src || []).map((id) => src[id]).filter(Boolean).join(' ')})` : ''}. ${at}`);
  if (!(r.sync || []).length) out.push(`- What syncs: not documented. ${at}`);
  out.push(`- Price: ${priceLine(r)}. ${at}`);
  const plan = r.requirements?.ecosystem_plan_min;
  out.push(`- ${ecoName} plan needed: ${plan && plan !== 'unknown' ? plan : 'not documented'}. ${at}`);
  const reg = r.regions || {};
  out.push(`- Regions: ${reg.basis === 'no-restriction-stated' ? 'no restriction stated' : (reg.supported || []).join(', ') || 'not documented'}. ${at}`);
  for (const l of r.limitations || []) out.push(`- Limitation: ${String(l.summary).replace(/[.\s]*$/, '.')} ${at}`);
  return out;
}

export function adrMarkdown(meta, options, ecoName, n) {
  const chosen = options.find((o) => o.chosen);
  const title = `# ${String(n).padStart(3, '0')}. ${chosen?.rec?.app?.name || chosen?.name || meta.chosen} for ${ecoName}`;
  return cleanOutput([
    adrFrontmatter(meta) + oneLine(title), '', statusLine(meta), '',
    '## Context', oneLine(`Integration needed on ${ecoName}. Options considered: ${options.map((o) => o.rec?.app?.name || o.name).join(', ')}.`), '',
    '## Decision', oneLine(`Chose ${chosen?.rec?.app?.name || chosen?.name || meta.chosen}${meta.reason ? `. Main reason: ${label(meta.reason)}` : ''}.`), '',
    '## Constraints and workarounds', adrCodesBlock(meta), '',
    `## Facts from Lode on ${dmy(meta.decided)}`, ...options.flatMap((o) => [...adrFacts(o, ecoName).map(oneLine), '']),
    'Facts are from Lode\'s public records (trylode.io), each with its Lode page and last-verified date. Anything not listed is not documented by Lode, which does not mean it is unsupported. Re-check with: node lode.mjs recheck', '',
  ].join('\n')); // LOD-336: the whole record is generated, so all of it is cleaned
}

// Update the frontmatter, the status line and the codes block; the rest of the file is left as written
export function applyAdrUpdate(text, changes) {
  const p = parseAdr(text);
  if (!p) throw new Error('not a Lode decision record (no lode_adr frontmatter)');
  const meta = { ...p.meta, ...changes };
  for (const k of ['constraints', 'workarounds']) if (changes[k]) meta[k] = [...new Set([...(p.meta[k] || []), ...changes[k]])];
  // LOD-336: the parts written here are cleaned; the rest of the file is the user's and stays as written. Replacements
  // are functions, so a "$" in a value is never read as a replacement pattern.
  const status = cleanOutput(statusLine(meta)), codes = cleanOutput(adrCodesBlock(meta));
  let body = p.body.replace(/^\*\*Status:\*\*.*$/m, () => status);
  body = /<!-- lode:codes -->[\s\S]*?<!-- \/lode:codes -->/.test(body) ? body.replace(/<!-- lode:codes -->[\s\S]*?<!-- \/lode:codes -->/, () => codes) : `${body.trimEnd()}\n\n## Constraints and workarounds\n${codes}\n`;
  return { meta, text: cleanOutput(adrFrontmatter(meta)) + body };
}

// What --share sends for a decision: codes and ids only
export function decisionPayload(meta, now = new Date()) {
  const days = daysBetween(meta.decided, now);
  // Only Lode record ids leave the machine. Options Lode has no record of (an in-house tool, another
  // product) stay in the local file; only how many there were is sent.
  const isId = (x) => typeof x === 'string' && x.includes('--');
  const others = (meta.considered || []).filter((x) => !isId(x)).length;
  return { project: meta.project, platform: meta.platform, considered: (meta.considered || []).filter(isId), chosen: isId(meta.chosen) ? meta.chosen : 'other', ...(others ? { other_options: others } : {}), ...(meta.reason ? { reason: meta.reason } : {}), status: meta.status, constraints: meta.constraints || [], workarounds: meta.workarounds || [], ...(days !== undefined ? { days } : {}) };
}

const adrDir = () => join(process.cwd(), ADR_DIR);
export function listAdrs(dir = adrDir()) {
  if (!existsSync(dir)) return [];
  return readdirSync(dir).filter((f) => /^\d{3,}-.*\.md$/.test(f)).sort().map((f) => { const path = join(dir, f); const p = parseAdr(readFileSync(path, 'utf8')); return p ? { file: f, path, meta: p.meta } : null; }).filter(Boolean);
}
export const nextAdrNumber = (dir = adrDir()) => (existsSync(dir) ? readdirSync(dir).map((f) => Number((f.match(/^(\d{3,})-/) || [])[1] || 0)).reduce((a, b) => Math.max(a, b), 0) : 0) + 1;

async function shareDecision(meta) {
  const r = await post('/v1/feedback/decision', decisionPayload(meta));
  return r.recorded ? 'Shared with Lode (the user agreed): the project code, platform, the Lode ids considered and chosen, the reason, status, constraint and workaround codes, and the days since the decision.' : `Lode did not record the decision${r.message ? `: ${r.message}` : ''}.`;
}

async function adr(platform, opts) {
  const bad = [];
  const cons = checkCodes(opts.constraint, CONSTRAINTS), work = checkCodes(opts.workaround, WORKAROUNDS);
  if (cons.bad.length) bad.push(`constraint ${cons.bad.join(', ')} (allowed: ${CONSTRAINTS.join(', ')})`);
  if (work.bad.length) bad.push(`workaround ${work.bad.join(', ')} (allowed: ${WORKAROUNDS.join(', ')})`);
  if (typeof opts.reason === 'string' && !CHOICE_REASONS.includes(opts.reason)) bad.push(`reason ${opts.reason} (allowed: ${CHOICE_REASONS.join(', ')})`);
  if (typeof opts.status === 'string' && !DECISION_STATUSES.includes(opts.status)) bad.push(`status ${opts.status} (allowed: ${DECISION_STATUSES.join(', ')})`);
  if (bad.length) return `Refused: unknown code. ${bad.join('; ')}. Nothing was written or sent.`;

  if (typeof opts.update === 'string') {
    const path = opts.update;
    if (!existsSync(path)) return `No file at ${path}.`;
    const changes = { updated: today() };
    if (typeof opts.status === 'string') changes.status = opts.status;
    if (typeof opts.reason === 'string') changes.reason = opts.reason;
    if (cons.codes.length) changes.constraints = cons.codes;
    if (work.codes.length) changes.workarounds = work.codes;
    let u;
    try { u = applyAdrUpdate(readFileSync(path, 'utf8'), changes); } catch (e) { return `Not updated: ${e.message}.`; }
    writeFileSync(path, u.text);
    let text = `Updated ${path}: status ${u.meta.status}; constraints ${(u.meta.constraints || []).join(', ') || 'none'}; workarounds ${(u.meta.workarounds || []).join(', ') || 'none'}.`;
    text += opts.share === true ? `\n${await shareDecision(u.meta)}` : '\nNot sent to Lode. Only if the user agrees to share this decision\'s codes anonymously, run this again with --share.';
    return text;
  }

  const considered = list(typeof opts.considered === 'string' ? opts.considered : undefined) || [];
  if (typeof opts.chose !== 'string' || !slugish(opts.chose)) return 'Name the app chosen: node lode.mjs adr <platform> --considered "A,B" --chose B';
  const { eco, index } = await platformIndex(platform);
  const entries = (index?.integrations || []).map((i) => ({ ...i, name: i.app }));
  const resolve = (a) => {
    const hits = matchApp(a, entries);
    if (hits.length > 1) throw new Error(`"${a}" matches more than one app on ${index.name}: ${hits.map((h) => h.app).join('; ')}. Use the exact name`);
    if (hits.length && !RECORD_ID.test(hits[0].id)) throw new Error(`Lode returned an id for "${a}" that is not a Lode record id`);
    return hits.length ? { key: hits[0].id, name: hits[0].app, id: hits[0].id } : { key: slugish(a).slice(0, 60), name: a.slice(0, 60) };
  };
  let options;
  try {
    const all = [...considered, opts.chose].map(resolve);
    options = [];
    for (const o of all) if (o.key && !options.some((x) => x.key === o.key)) options.push(o);
  } catch (e) { return `Not written: ${e.message}.`; }
  options = options.slice(0, 10);
  const chosenKey = resolve(opts.chose).key;
  if (!options.some((o) => o.key === chosenKey)) options[options.length - 1] = resolve(opts.chose);
  for (const o of options) { o.chosen = o.key === chosenKey; o.rec = o.id ? await get(`/api/integrations/${eco}/${o.id.split('--')[0]}.json`) : null; }

  const f = readLocal() || freshFile();
  const chosenOpt = options.find((o) => o.chosen);
  if (chosenOpt.rec) rememberChoice(f, chosenOpt.rec, eco);
  writeLocal(f);
  const now = today();
  const meta = { lode_adr: 1, project: f.project, platform: eco, considered: options.map((o) => o.key), chosen: chosenKey, ...(typeof opts.reason === 'string' ? { reason: opts.reason } : {}), status: typeof opts.status === 'string' ? opts.status : 'proposed', constraints: cons.codes, workarounds: work.codes, decided: now, updated: now };
  const n = nextAdrNumber();
  if (viaLink(join(adrDir(), 'x.md'))) return `${ADR_DIR} is a link or sits under one, so the Lode skill won't write a decision record there. Nothing was written.`;
  mkdirSync(adrDir(), { recursive: true });
  const file = join(ADR_DIR, `${String(n).padStart(3, '0')}-${eco}-${String(chosenKey).split('--')[0].replace(/[^a-z0-9-]/g, '')}.md`);
  // LOD-336 review: the file is always directly inside the decision-record folder.
  const rel = relativePath(adrDir(), resolvePath(process.cwd(), file));
  if (!rel || rel.startsWith('..') || isAbsolutePath(rel) || /[\\/]/.test(rel)) return 'Not written: the decision record\'s file name would leave the decision-record folder.';
  writeFileSync(join(process.cwd(), file), adrMarkdown(meta, options, index.name, n));
  let text = `Wrote ${file} (status ${meta.status}). It holds Lode's facts for each option, with links and last-verified dates.${chosenOpt.rec ? ` Saved the choice to ${LOCAL_FILE} too, so recheck and drop keep the record current.` : ''}\nWhen it ships or hits a limit: node lode.mjs adr --update ${file} --status shipped [--constraint ${CONSTRAINTS[0]}] [--workaround ${WORKAROUNDS[0]}]`;
  text += opts.share === true ? `\n${await shareDecision(meta)}` : `\nNot sent to Lode. Only if the user agrees to share the decision's codes anonymously, run: node lode.mjs adr --update ${file} --share`;
  return text;
}

// recheck and drop keep a matching decision record in step with lode-integrations.json: the recheck date,
// and dropped or swapped when the integration was. They never mark a decision kept (the user says that
// with adr --update). Nothing is sent from here.
export function syncAdrs(f, { now = new Date(), dir = adrDir() } = {}) {
  const changed = [];
  for (const a of listAdrs(dir)) {
    const it = f.integrations.find((x) => x.id === a.meta.chosen);
    if (!it) continue;
    const changes = { rechecked: today(now) };
    if (it.state !== 'kept' && a.meta.status !== it.state) Object.assign(changes, { status: it.state, updated: today(now), ...(it.switched_to ? { switched_to: it.switched_to } : {}) });
    const u = applyAdrUpdate(readFileSync(a.path, 'utf8'), changes);
    writeFileSync(a.path, u.text);
    if (changes.status) changed.push(`${join(ADR_DIR, a.file)}: status ${changes.status}`);
  }
  return changed;
}

// ---- D56 (LOD-102): stack check. Reads only the manifest files below (and only the variable NAMES in
// .env.example, never values), maps them to Lode apps and platforms with /api/stack-signals.json, and
// reports Lode's facts for that stack. Nothing is sent unless --share is added after the user agrees.
export const MANIFESTS = ['package.json', 'requirements.txt', 'pyproject.toml', 'Gemfile', 'go.mod', '.env.example', 'vercel.json', 'netlify.toml', join('supabase', 'config.toml')];
export function parsePackageJson(text) {
  try { const j = JSON.parse(text); return [...new Set(['dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies'].flatMap((k) => Object.keys(j?.[k] || {})))]; } catch { return []; }
}
const pyName = (s) => (String(s).trim().match(/^([A-Za-z0-9][A-Za-z0-9._-]*)/) || [])[1];
export function parseRequirements(text) {
  return [...new Set(String(text).split('\n').map((l) => l.replace(/#.*/, '').trim()).filter((l) => l && !l.startsWith('-')).map(pyName).filter(Boolean))];
}
export function parsePyproject(text) {
  const out = new Set();
  const t = String(text);
  // One pass over each list (security review 03-12-2026: the regex was quadratic on unclosed brackets)
  const head = /^[ \t]*(?:dependencies|requires)[ \t]*=[ \t]*\[/gm; const lists = []; let h;
  while ((h = head.exec(t))) { const end = t.indexOf(']', head.lastIndex); if (end < 0) break; lists.push(t.slice(head.lastIndex, end)); head.lastIndex = end + 1; }
  for (const m of lists) for (const q of m.matchAll(/["']([^"']+)["']/g)) { const n = pyName(q[1]); if (n) out.add(n); }
  for (const sec of t.matchAll(/^\[tool\.poetry\.(?:dev-)?dependencies\]\n([\s\S]*?)(?=^\[|$(?![\s\S]))/gm)) for (const l of sec[1].split('\n')) { const n = (l.match(/^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*=/) || [])[1]; if (n && n !== 'python') out.add(n); }
  return [...out];
}
export function parseGemfile(text) { return [...new Set([...String(text).matchAll(/^\s*gem\s+["']([^"']+)["']/gm)].map((m) => m[1]))]; }
export function parseGoMod(text) {
  const out = new Set();
  const t = String(text);
  // Each require block up to its first ")": found with indexOf, so an unclosed block can't make it slow (LOD-329 review)
  const re = /^require\s+\(/gm;
  for (let m; (m = re.exec(t));) {
    const end = t.indexOf(')', re.lastIndex);
    if (end < 0) break;
    for (const l of t.slice(re.lastIndex, end).split('\n')) { const p = l.trim().split(/\s+/)[0]; if (p && !p.startsWith('//')) out.add(p); }
    re.lastIndex = end + 1;
  }
  for (const m of t.matchAll(/^require\s+([^\s(]+)\s+/gm)) out.add(m[1]);
  return [...out];
}
// Variable names only: the part before "=" on each line. Values are never read into the result.
export function parseEnvNames(text) { return [...new Set(String(text).split('\n').map((l) => (l.match(/^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=/) || [])[1]).filter(Boolean))]; }

export function readManifests(dir = process.cwd()) {
  try { dir = realpathSync(dir); } catch { /* a missing folder reads as empty below */ }
  // Every file in a project is untrusted (LOD-329 review): plain files only, never through a link, at most 1 MB, opened
  // without blocking, so a planted link, pipe or huge file is skipped instead of followed, hung on or loaded.
  const read = (f) => readProjectFile(f, { cwd: dir }).text ?? null;
  const pkg = read('package.json'), req = read('requirements.txt'), py = read('pyproject.toml'), gem = read('Gemfile'), gomod = read('go.mod'), env = read('.env.example');
  const plain = (f) => { if (viaLink(join(dir, f), dir)) return false; try { return lstatSync(join(dir, f)).isFile(); } catch { return false; } };
  return {
    npm: pkg ? parsePackageJson(pkg) : [], pypi: [...(req ? parseRequirements(req) : []), ...(py ? parsePyproject(py) : [])], gem: gem ? parseGemfile(gem) : [], go: gomod ? parseGoMod(gomod) : [],
    env: env ? parseEnvNames(env) : [], files: MANIFESTS.filter(plain).map((f) => f.split('\\').join('/')),
  };
}

const FRAMEWORK_SIGNS = [['nextjs', 'npm', 'next'], ['remix', 'npm', '@remix-run/react'], ['astro', 'npm', 'astro'], ['sveltekit', 'npm', '@sveltejs/kit'], ['nuxt', 'npm', 'nuxt'], ['angular', 'npm', '@angular/core'], ['nestjs', 'npm', '@nestjs/core'], ['express', 'npm', 'express'], ['react', 'npm', 'react'], ['vue', 'npm', 'vue'], ['django', 'pypi', 'django'], ['fastapi', 'pypi', 'fastapi'], ['flask', 'pypi', 'flask'], ['rails', 'gem', 'rails']];
export function detectFramework(m) {
  for (const [fw, kind, name] of FRAMEWORK_SIGNS) if ((m[kind] || []).some((x) => x.toLowerCase() === name)) return fw;
  return (m.go || []).length ? 'go' : undefined;
}

// Manifests -> the stack-signal products found, each with what matched (kept on the user's machine)
export function detectStack(m, doc) {
  const pub = doc.env_public_prefixes || [];
  const envs = (m.env || []).map((n) => { const u = n.toUpperCase(); const p = pub.find((x) => u.startsWith(x)); return p ? u.slice(p.length) : u; });
  const lower = (a) => (a || []).map((x) => x.toLowerCase());
  const has = { npm: lower(m.npm), pypi: lower(m.pypi).map((x) => x.replace(/_/g, '-')), gem: lower(m.gem), go: lower(m.go) };
  const apps = [];
  for (const s of doc.signals || []) {
    const evidence = [];
    for (const k of ['npm', 'pypi', 'gem']) for (const p of s[k] || []) if (has[k].includes(k === 'pypi' ? p.toLowerCase().replace(/_/g, '-') : p.toLowerCase())) evidence.push(`${k} ${p}`);
    for (const p of s.go || []) if (has.go.some((x) => x === p.toLowerCase() || x.startsWith(`${p.toLowerCase()}/`))) evidence.push(`go ${p}`);
    for (const e of s.env || []) if (envs.some((n) => n.startsWith(e))) evidence.push(`env ${e}*`);
    for (const f of s.files || []) if ((m.files || []).includes(f)) evidence.push(`file ${f}`);
    if (evidence.length) apps.push({ id: s.id, name: s.name, vendor: s.vendor ?? null, ...(s.platform ? { platform: s.platform } : {}), ...(s.app ? { app: s.app } : {}), evidence });
  }
  return apps;
}

// LOD-102: kept identical in logic to stackPairs and stackCheck in Lode's src/lib/stackcheck.mjs (tests check both agree).
export const STACK_NOTE = 'Facts from Lode\'s published records and the platforms\' own docs, each with its link. Lode does not read or judge your code. An app with no Lode record on a platform is not documented by Lode, not unsupported; a plan or limit not listed is not documented. Limits are the platform\'s published numbers on the date read.';
export function stackPairs({ apps = [], platforms = [] }, { listings = {}, covered = [] } = {}) {
  const inStack = [...new Set([...platforms, ...apps.map((a) => a.platform).filter(Boolean)])];
  const live = inStack.filter((p) => covered.includes(p)).sort();
  const known = new Set(Object.values(listings).flat());
  const pairs = [];
  for (const platform of live) {
    for (const a of apps) {
      if (a.platform === platform) continue;
      const own = (a.vendor ? listings[a.vendor] ?? [] : []).filter((id) => id.endsWith(`--${platform}`));
      const ids = a.app ? [`${a.app}--${platform}`].filter((id) => known.has(id)) : own;
      pairs.push({ platform, app: a.name, ids });
    }
  }
  return { platforms: live, not_covered: inStack.filter((p) => !covered.includes(p)).sort(), pairs };
}

export function stackCheck(input, data, overlap) {
  const { platforms, not_covered, pairs } = stackPairs(input, data);
  const byId = new Map((data.records ?? []).filter(Boolean).map((r) => [r.id, r]));
  const names = data.names ?? {};
  const out = [];
  for (const platform of platforms) {
    const here = pairs.filter((p) => p.platform === platform);
    const recs = [...new Set(here.flatMap((p) => p.ids))].map((id) => byId.get(id)).filter(Boolean).sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
    const integrations = recs.map((r) => {
      const req = r.requirements ?? {};
      const src = Object.fromEntries((r.sources ?? []).map((s) => [s.id, s.url]));
      const plan = req.ecosystem_plan_min && req.ecosystem_plan_min !== 'unknown' ? req.ecosystem_plan_min : null;
      const planSources = plan ? [...new Set((req.src ?? []).map((id) => src[id]).filter(Boolean))] : [];
      return {
        id: r.id, app: r.app?.name ?? r.id, url: r.url, last_verified: r.verification?.last_verified ?? null,
        ...(r.lode?.publish_state === 'live' ? {} : { held: true }),
        plan_needed: plan ?? 'not documented', ...(planSources.length ? { plan_sources: planSources } : {}),
      };
    });
    const missing = here.filter((p) => !p.ids.some((id) => byId.has(id))).map((p) => p.app).sort();
    const ov = recs.length >= 2 ? overlap(platform, recs) : null;
    const limits = (data.limits ?? []).filter((l) => l.platform === platform).map((l) => ({
      product: l.product, limit: l.limit, plan: l.plan ?? null, seconds: l.seconds, ...(l.condition ? { condition: l.condition } : {}),
      url: l.source.url, quote: l.source.quote, retrieved_at: l.source.retrieved_at,
    }));
    out.push({
      platform, name: names[platform] ?? platform, integrations, not_in_lode: missing,
      ...(ov ? { overlap: { shared_objects: ov.shared_objects, writes: ov.writes.filter((w) => w.apps.length > 1), two_way_pairs: ov.two_way_pairs, documented_no_direction: ov.documented_no_direction } } : {}),
      limits,
    });
  }
  return {
    ...(input.framework ? { framework: input.framework } : {}),
    apps: (input.apps ?? []).map((a) => ({ name: a.name, vendor: a.vendor ?? null, ...(a.platform ? { platform: a.platform } : {}) })),
    ...(input.unrecognised?.length ? { unrecognised: [...input.unrecognised] } : {}),
    platforms: out, platforms_not_covered: not_covered,
    note: STACK_NOTE,
  };
}

const secs = (s) => (s >= 60 && s % 60 === 0 ? `${s}s (${s / 60} min)` : s < 1 ? `${Math.round(s * 1000)} ms` : `${s}s`);
export function formatStack(res, detected = []) {
  const out = [`## Stack check: ${res.apps.length} app(s) and platform(s) found${res.framework ? `, framework ${res.framework}` : ''}`];
  for (const d of detected) out.push(`- ${d.name}${d.platform ? ' (platform)' : ''}: ${d.evidence.join(', ')}${d.vendor ? '' : ' | no Lode vendor yet'}`);
  for (const p of res.platforms) {
    out.push('', `### ${p.name}`);
    if (p.integrations.length) out.push('Lode records for the other apps in this stack:');
    for (const i of p.integrations) out.push(`- ${i.app}: ${p.name} plan needed: ${i.plan_needed}${i.plan_sources ? ` [${i.plan_sources.join(' ')}]` : ''} | ${i.url} | verified ${dmy(i.last_verified)}${i.held ? ' | HELD: not yet confirmed by Lode' : ''}`);
    if (p.not_in_lode.length) out.push(`Not in Lode on ${p.name}: ${p.not_in_lode.join(', ')} (not documented by Lode, not unsupported).`);
    const shared = p.overlap?.writes || [];
    if (shared.length) {
      out.push(`Objects more than one of these apps writes into ${p.name}:`);
      for (const w of shared) out.push(`- ${w.object}: ${w.apps.map((a) => `${a.app} (${DIR[a.direction] || a.direction}) [${a.sources.join(' ')}]`).join('; ')}`);
      for (const t of p.overlap.two_way_pairs) out.push(`  Both two-way: ${t.apps.join(' and ')} on ${t.object}`);
    } else if (p.overlap) out.push(`No object is documented as written into ${p.name} by more than one of these apps.`);
    if (p.limits.length) {
      out.push(`${p.name} function run-time limits (the platform's docs):`);
      for (const l of p.limits) out.push(`- ${l.product}, ${l.limit.replace(/-/g, ' ')}${l.plan ? `, ${l.plan}` : ''}: ${secs(l.seconds)}${l.condition ? ` (${l.condition})` : ''}. "${l.quote}" ${l.url} (read ${dmy(l.retrieved_at)})`);
    }
  }
  if (res.platforms_not_covered.length) out.push('', `Platforms Lode does not cover yet: ${res.platforms_not_covered.join(', ')}.`);
  if (!res.platforms.length) out.push('', 'No platform Lode covers was found in these files (Xero, QuickBooks Online, HubSpot, Shopify, Stripe, Supabase, Vercel, Netlify, n8n, Lovable, Replit, Linear, GitHub, LangChain).');
  out.push('', res.note);
  return out.join('\n');
}

async function stack({ share, framework } = {}) {
  const m = readManifests();
  const found = m.files.filter((f) => f !== '.env.example' || m.env.length);
  if (!found.length) return `No manifest files in this folder. The stack check reads only: ${MANIFESTS.join(', ')} (variable names only from .env.example).`;
  const [doc, limitsDoc, index, vendors] = await Promise.all([get('/api/stack-signals.json'), get('/api/platform-limits.json'), get('/api/index.json'), get('/api/vendors/index.json')]);
  const detected = detectStack(m, doc || {});
  const fw = typeof framework === 'string' ? framework.toLowerCase() : detectFramework(m);
  const covered = (index?.ecosystems || []).filter((e) => e.status !== 'planned').map((e) => e.slug);
  const listings = Object.fromEntries((vendors?.vendors || []).map((v) => [v.id, v.integrations || []]));
  const input = { apps: detected, platforms: [], ...(fw ? { framework: fw } : {}) };
  const ids = [...new Set(stackPairs(input, { listings, covered }).pairs.flatMap((p) => p.ids))];
  const records = (await Promise.all(ids.map((id) => get(`/api/integrations/${id.split('--')[1]}/${id.split('--')[0]}.json`)))).filter(Boolean);
  const res = stackCheck(input, { records, listings, covered, limits: limitsDoc?.limits || [], names: Object.fromEntries((index?.ecosystems || []).map((e) => [e.slug, e.name])) }, stackOverlap);
  let text = `Read: ${found.join(', ')}\n` + formatStack(res, detected);
  if (share) {
    const body = { platforms: detected.filter((d) => d.platform).map((d) => d.platform), apps: detected.filter((d) => !d.platform).map((d) => d.id), ...(fw ? { framework: fw } : {}) };
    const r = await post('/v1/feedback/stack-manifest', body);
    text += r.recorded ? '\n\nShared with Lode (the user agreed): the app and platform codes found, and the framework.' : `\n\nLode did not record the stack${r.message ? `: ${r.message}` : ''}.`;
  } else text += '\n\nNot sent to Lode. Only if the user agrees to share the app and platform codes anonymously, run this again with --share.';
  return text;
}


// Integration Triage (LOD-165): fixed symptom codes, kept equal to SYMPTOM_CODES in src/lib/triage.mjs by tests/triage.test.mjs
export const SYMPTOM_CODES = ["credential-invalid", "token-expired", "scope-missing", "authorize-failed", "access-filtered", "platform-plan-required", "app-plan-required", "account-restricted", "rate-limited", "request-too-large", "runtime-limit-exceeded", "config-missing", "package-not-found", "package-incompatible", "capability-missing", "validation-rejected", "data-mismatch", "webhook-not-received", "webhook-signature-failed", "event-duplicate-or-out-of-order", "api-deprecated", "region-unavailable", "connection-failed", "setup-step-missing", "service-outage", "mcp-connect-failed", "mcp-tool-error", "other", "connection-expired", "login-required-unattended"];
export const TRIAGE_OUTCOMES = ['fixed', 'switched', 'gave-up'];

async function triageCmd(app, platform, opts) {
  const eco = platformSlug(platform);
  if (!eco) return `Lode does not cover "${platform}" yet. Platforms covered: ${Object.keys(PLATFORMS).join(', ')}.`;
  if (!SYMPTOM_CODES.includes(opts.symptom)) return `Give one symptom code with --symptom: ${SYMPTOM_CODES.join(', ')}`;
  const q = new URLSearchParams({ app, platform: eco, symptom: opts.symptom });
  if (typeof opts.status === 'string' && /^[1-5]\d\d$/.test(opts.status)) q.set('http_status', opts.status);
  // Only one of the platform's own object codes is sent (ClawHub review, 30-11-2026): anything else stays on the machine.
  let objectNote = '';
  if (typeof opts.object === 'string') {
    const code = opts.object.trim().toLowerCase().replace(/[\s_]+/g, '-');
    const vocab = new Set(((await get(`/api/ecosystems/${eco}.json`))?.objects || []).map((o) => o.slug));
    if (vocab.has(code)) q.set('object', code);
    else objectNote = ` The object "${opts.object}" was not sent: it is not one of ${eco}'s object codes.`;
  }
  const share = opts.share === true && TRIAGE_OUTCOMES.includes(opts.outcome);
  if (share) { q.set('outcome', opts.outcome); q.set('share', 'true'); if (typeof opts.switched === 'string') q.set('switched_to', opts.switched); }
  const sent = `Sent to Lode: app "${app}", platform ${eco}, symptom ${opts.symptom}${q.get('http_status') ? `, status class ${q.get('http_status')[0]}xx` : ''}${q.get('object') ? `, object ${q.get('object')}` : ''}${share ? `, outcome ${opts.outcome} (the user agreed)` : ''}. No error text, logs or code.${objectNote}`;
  const body = await get(`/v1/triage?${q}`);
  if (!body || body.found === false) return `${sent}\n${body?.not_documented || `Lode has no record for "${app}" on ${eco}. Not documented is not the same as not supported.`}`;
  const out = [`${body.app} on ${body.platform}: ${body.symptom} (${body.symptom_label})`, body.url ? `Lode page: ${body.url} | verified ${body.last_verified || 'unknown'}` : ''];
  for (const f of body.facts || []) out.push(`- ${f.text}${(f.sources || []).length ? ` [${f.sources.join(' ')}]` : ''}`);
  for (const i of body.incidents || []) out.push(`- Status page: ${i.name} (${i.status}, ${String(i.at).slice(0, 10)}) ${i.link}`);
  if (body.incidents_note) out.push(body.incidents_note);
  for (const a of body.alternatives || []) out.push(`- Also documents it on ${body.platform}: ${a.app} ${a.url || ''}`);
  if (body.not_documented) out.push(body.not_documented);
  out.push(sent);
  if (opts.outcome && !share) out.push('The outcome was not sent. Only if the user agrees to share it anonymously, run this again with --share.');
  return out.filter(Boolean).join('\n');
}

// lode init --gate (LOD-231): switch on Lode Gate, an opt-in Claude Code hook that adds Lode's facts to the agent's
// context just before it installs a package on Lode's list. Same rules as init: only inside a project, never through
// links, shows the change first, writes only with --yes, changes no other setting, --remove undoes only what it added.
// Writes one PreToolUse entry in .claude/settings.json and copies gate.mjs, gate-packages.json and gate-installs.json
// (LOD-262 step 2) with the skill.
// Exec form (no shell), so the path is one argument on every platform (security review 30-11-2026).
export const GATE_HOOK = (mode) => ({ matcher: 'Bash|PowerShell', hooks: [{ type: 'command', command: 'node', args: ['${CLAUDE_PROJECT_DIR}/.claude/skills/lode-integration-check/scripts/gate.mjs', ...(mode === 'ask' ? ['--mode', 'ask'] : [])], timeout: 3 }] });
const GATE_FILES_LIST = ['SKILL.md', 'PERMISSIONS.md', 'scripts/lode.mjs', 'scripts/gate.mjs', 'scripts/gate-packages.json', 'scripts/gate-installs.json'];
// Security review 02-12-2026 (LOD-262): every project file gateInit reads is untrusted, so it is read the way init reads
// (readSafe): a regular file with one name, at most 1 MB, opened without following a link or blocking (a FIFO or a
// link to /dev/zero used to hang remove), checked again once open. { text } | { text: null } when absent | { bad }.
// Security review 04-12-2026 (LOD-306, finding 6): setup's JSON files and its note are written without ever following a
// link. Each folder on the way is made one level at a time and must be a plain folder; a new file is created with O_EXCL
// and O_NOFOLLOW, an existing one is opened with O_NOFOLLOW and must still be the very file that was read (same inode,
// one name); and after opening, the folder must still resolve to the same place inside the project, so a folder swapped
// for a link between the check and the write is caught before anything is written. Re-review 04-12-2026: the opened file
// must also still be the one at that name (same device and inode), so a swap there and back is caught too; on any doubt
// the file is emptied through its own descriptor and removed only if the name still points at that very file (never an
// unlink that could follow a new link). On Linux the opened file's real path comes from the kernel (/proc/self/fd), so
// Lode's text is written only into a file inside the project. Residual, accepted (Node has no openat): a same-user
// process racing setup can still leave an empty file outside the project (created, then emptied), and, outside Linux
// only, one that swaps a folder several times between single system calls could get the text written outside. It can
// never truncate or overwrite a file that already existed (O_EXCL, and the inode check for existing files).
export function writeInProject(fs, path, cwd, rel, text, st = null) {
  const dirs = rel.split(/[\\/]/).slice(0, -1);
  let d = cwd;
  for (const part of dirs) {
    d = path.join(d, part);
    let s; try { s = fs.lstatSync(d); } catch { fs.mkdirSync(d); s = fs.lstatSync(d); }
    if (s.isSymbolicLink() || !s.isDirectory()) throw new Error(`${rel}: a folder on its path is a link or not a folder`);
  }
  const f = path.join(cwd, rel), C = fs.constants, NF = C.O_NOFOLLOW ?? 0;
  const fd = st ? fs.openSync(f, C.O_WRONLY | NF | (C.O_NONBLOCK ?? 0)) : fs.openSync(f, C.O_WRONLY | C.O_CREAT | C.O_EXCL | NF, 0o644);
  let s, moved = false;
  try {
    s = fs.fstatSync(fd);
    if (!s.isFile() || s.nlink > 1 || (st && (s.ino !== st.ino || s.dev !== st.dev))) throw new Error(`${rel} changed while init ran`);
    // Where the opened file really is. On Linux the kernel says so (/proc/self/fd), which no later swap can change.
    // Elsewhere: the folder must resolve inside the project both before and after the name is checked against the file.
    const inside = () => fs.realpathSync(path.dirname(f)) === path.join(cwd, ...dirs);
    const atName = () => { try { const n = fs.lstatSync(f); return n.isFile() && n.ino === s.ino && n.dev === s.dev; } catch { return false; } };
    let kernel = null; try { kernel = fs.readlinkSync(`/proc/self/fd/${fd}`); } catch { /* not Linux */ }
    const ok = kernel != null ? kernel === f && atName() : inside() && atName() && inside();
    if (!ok) { moved = true; throw new Error(`${rel}: a folder on its path changed while init ran`); }
    if (st) fs.ftruncateSync(fd, 0);
    fs.writeSync(fd, text, 0);
  } finally {
    if (moved && !st) {
      try { fs.ftruncateSync(fd, 0); } catch { /* nothing was written */ }
      try { const n = fs.lstatSync(f); if (n.isFile() && n.ino === s.ino && n.dev === s.dev && n.nlink === 1) fs.unlinkSync(f); } catch { /* gone or not ours */ }
    }
    fs.closeSync(fd);
  }
}
const markerSt = (fs, f) => { try { const s = fs.lstatSync(f); return s.isFile() ? s : null; } catch { return null; } };
function gateReadText(fs, f) {
  let st; try { st = fs.lstatSync(f); } catch (e) { return e.code === 'ENOENT' ? { text: null } : { bad: `can't be read (${e.code}).` }; }
  if (!st.isFile()) return { bad: "not a plain file, so it won't be touched." };
  if (st.nlink > 1) return { bad: "it has another name elsewhere (a hard link), so it won't be touched." };
  if (st.size > 1024 * 1024) return { bad: "larger than 1 MB, so it won't be touched." };
  let fd; try { fd = fs.openSync(f, fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW ?? 0) | (fs.constants.O_NONBLOCK ?? 0)); } catch (e) { return { bad: `can't be read (${e.code}).` }; }
  try { const s2 = fs.fstatSync(fd); if (!s2.isFile() || s2.ino !== st.ino) return { bad: 'changed while being read.' }; return { text: fs.readFileSync(fd, 'utf8') }; } finally { fs.closeSync(fd); }
}
// Writing the settings back must keep every value: refuse numbers JSON can't keep exactly (1.50, very large integers)
// and repeated keys (same rule as init).
function gateLossless(text) {
  const bare = text.replace(/"(?:[^"\\]|\\.)*"/g, '""');
  for (const n of bare.match(/-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g) || []) if (String(Number(n)) !== n) return false;
  const keyCount = (text.match(/"(?:[^"\\]|\\.)*"\s*:/g) || []).length;
  const count = (v) => (v && typeof v === 'object' ? (Array.isArray(v) ? v.reduce((a, x) => a + count(x), 0) : Object.entries(v).reduce((a, [, x]) => a + 1 + count(x), 0)) : 0);
  return keyCount === count(JSON.parse(text));
}
// .claude/settings.local.json is only kept out of git when Claude Code itself created it, so inside a git work tree
// (found by walking up, so monorepo folders count; git itself is never run, since a project's git config can run
// commands) gateInit appends its own block to .claude/.gitignore. That is the deepest ignore file for the hook file and
// the block comes last, so it wins over any earlier rule. --remove takes out only that exact block (re-check
// 02-12-2026: never a bare line the user may own) and deletes the file only if nothing else is in it and it made it.
const GATE_IGNORE_LINE = 'settings.local.json';
const GATE_IGNORE_BLOCK = `# Lode Gate: keep this person's hook out of git (added by lode init --gate)\n${GATE_IGNORE_LINE}\n`;
// A file git already tracks is committed whatever .gitignore says, so a hook added to it would reach everyone.
// Read .git/index directly (git is never run): true when an entry's path is exactly `rel`. The entry's path is
// preceded by its flags, whose low 12 bits are the path length, so a longer path ending the same way never matches.
// Index v4 compresses paths and may not match; then this says false (re-check 02-12-2026, low impact).
function gateTracked(fs, indexFile, rel) {
  let st; try { st = fs.lstatSync(indexFile); } catch { return false; }
  if (!st.isFile() || st.size > 256 * 1024 * 1024) return false;
  let fd, buf; try { fd = fs.openSync(indexFile, fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW ?? 0) | (fs.constants.O_NONBLOCK ?? 0)); if (!fs.fstatSync(fd).isFile()) return false; buf = fs.readFileSync(fd); } catch { return false; } finally { if (fd !== undefined) fs.closeSync(fd); }
  const needle = Buffer.from(`${rel}\0`), len = needle.length - 1;
  for (let i = buf.indexOf(needle, 12); i >= 0; i = buf.indexOf(needle, i + 1)) if (i >= 2 && buf[i - 1] === (len & 0xff) && (buf[i - 2] & 0x0f) === ((len >> 8) & 0x0f)) return true;
  return false;
}
const gateIsHook = (h) => JSON.stringify(h) === JSON.stringify(GATE_HOOK('warn')) || JSON.stringify(h) === JSON.stringify(GATE_HOOK('ask'));
// LOD-278: the failure hook, an opt-in PostToolUseFailure hook over Integration Triage. Same install rules as Gate.
export const TRIAGE_HOOK = () => ({ matcher: 'Bash|PowerShell', hooks: [{ type: 'command', command: 'node', args: ['${CLAUDE_PROJECT_DIR}/.claude/skills/lode-integration-check/scripts/failure-hook.mjs'], timeout: 3 }] });
const TRIAGE_FILES_LIST = ['SKILL.md', 'PERMISSIONS.md', 'scripts/lode.mjs', 'scripts/failure-hook.mjs', 'scripts/failure-signals.json'];
// Lode verify (v0): an opt-in Stop hook over verify.mjs. Same install rules as Gate. No matcher: Stop has none.
export const VERIFY_HOOK = () => ({ hooks: [{ type: 'command', command: 'node', args: ['${CLAUDE_PROJECT_DIR}/.claude/skills/lode-integration-check/scripts/verify.mjs', '--hook'], timeout: 10 }] });
const VERIFY_FILES_LIST = ['SKILL.md', 'PERMISSIONS.md', 'scripts/lode.mjs', 'scripts/verify.mjs', 'scripts/gate-packages.json'];
const HOOK_KINDS = {
  gate: { key: 'gate', filesKey: 'gate_files', event: 'PreToolUse', flag: '--gate', name: 'Lode Gate', Name: 'Lode Gate', entryLabel: 'the Lode Gate hook entry', filesLabel: 'the Gate files', modes: true, does: '(it adds facts; it never blocks)',
    entry: (mode) => GATE_HOOK(mode), is: gateIsHook, files: GATE_FILES_LIST,
    what: "Gate sends Lode a request only when the agent installs a package on Lode's list: those package names, the package manager, platform codes from config file names, the mode, which agent and a random session code. Never the command, versions, paths or file contents. See PERMISSIONS.md." },
  triage: { key: 'triage', filesKey: 'triage_files', event: 'PostToolUseFailure', flag: '--triage', name: 'the Lode failure hook', Name: 'The Lode failure hook', entryLabel: 'the Lode failure hook entry', filesLabel: 'the failure hook files', modes: false, does: '(when a command fails with an integration error it recognises, it adds facts; it never blocks)',
    entry: () => TRIAGE_HOOK(), is: (h) => JSON.stringify(h) === JSON.stringify(TRIAGE_HOOK()), files: TRIAGE_FILES_LIST,
    what: "The failure hook reads a failed command's output on this machine and sends Lode a request only when it recognises an integration failure: the one app and platform named and a failure code, at most once per failure in a session. Never the output text, the command, paths, versions or file contents. See PERMISSIONS.md." },
  verify: { key: 'verify', filesKey: 'verify_files', event: 'Stop', flag: '--verify', name: 'the Lode verify hook', Name: 'The Lode verify hook', entryLabel: 'the Lode verify hook entry', filesLabel: 'the verify hook files', modes: false, does: '(when the packages on Lode\'s list or the platform files changed, it checks them against Lode\'s facts and stops Claude once per new finding so you hear about it; it never blocks twice for the same finding)', hookOn: 'when Claude is about to finish',
    entry: () => VERIFY_HOOK(), is: (h) => JSON.stringify(h) === JSON.stringify(VERIFY_HOOK()), files: VERIFY_FILES_LIST,
    what: "The verify hook reads package.json, package-lock.json, requirements.txt and pyproject.toml on this machine and sends Lode a request only when the project uses a package on Lode's list: those package names and platform codes from config file names, with logging off (a verify run is counted by date and run code only), plus a read of Lode's public change feed. Never versions, paths, file contents or the session id. See PERMISSIONS.md." },
};
// Removing one hook hands the .gitignore block to another hook that still uses settings.local.json
// ...but only when that hook has no block of its own (security review 02-12-2026, LOD-278)
const handOverAtRemove = (marker, K, other, localFile) => marker[other.key]?.file === localFile && !marker[other.key]?.ignore;
// By default the hook goes in .claude/settings.local.json (this person only, not committed), so nobody who clones
// the project sends anything without choosing to; --shared puts it in .claude/settings.json for the whole team.
async function gateInit({ yes = false, remove = false, mode = 'warn', shared = false, src = null, kind = 'gate' } = {}) {
  const K = HOOK_KINDS[kind] ?? HOOK_KINDS.gate;
  // Every other hook kind (Gate, the failure hook, verify): files, the .gitignore block and a created settings file
  // pass to the first one still on that needs them (generalised from one other hook for verify, 03-12-2026)
  const others = Object.values(HOOK_KINDS).filter((x) => x !== K);
  const heir = () => others.find((o) => handOverAtRemove(marker, K, o, ALLOWED_SETTINGS[0]));
  // Through npx trylode (LOD-262) the user has no lode.mjs, so every command shown is trylode's own.
  const gateCmd = (rm) => (src === 'setup' ? `npx trylode ${rm ? 'remove' : 'setup'} ${K.flag} --yes` : `node lode.mjs init ${K.flag}${rm ? ' --remove' : ''} --yes`);
  const fs = await import('node:fs'); const path = await import('node:path'); const url = await import('node:url'); const os = await import('node:os'); const crypto = await import('node:crypto');
  const cwd = fs.realpathSync(process.cwd());
  if (cwd === path.parse(cwd).root || cwd === fs.realpathSync(os.homedir())) return `lode init ${K.flag} only runs inside a project folder, not your home folder or the root. Nothing was written.`;
  const MARKERS = ['.git', 'package.json', 'pyproject.toml', 'go.mod', 'Gemfile', 'requirements.txt', 'Cargo.toml', 'deno.json', 'composer.json'];
  if (!MARKERS.some((m) => fs.existsSync(path.join(cwd, m)))) return `lode init ${K.flag} didn't find a project here (none of ${MARKERS.join(', ')}). Run it from the project's root folder. Nothing was written.`;
  const safe = (rel) => { let p = cwd; for (const part of rel.split(/[\\/]/)) { p = path.join(p, part); try { if (fs.lstatSync(p).isSymbolicLink()) return false; } catch { return true; } } return true; };
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const hash = (f) => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
  const markerRel = path.join('.claude', 'lode-init.json'), markerFile = path.join(cwd, markerRel);
  const ALLOWED_SETTINGS = [path.join('.claude', 'settings.local.json'), path.join('.claude', 'settings.json')];
  const ignoreRel = path.join('.claude', '.gitignore'), ignoreFile = path.join(cwd, ignoreRel);
  for (const rel of [markerRel, ignoreRel]) if (!safe(rel)) return `${rel}: it or a folder above it is a link, so lode init won't write there. Nothing was written.`;
  let marker = { added: [], skill_files: {} };
  const mr = gateReadText(fs, markerFile);
  if (mr.bad) return `${markerRel}: ${mr.bad} Nothing was written.`;
  if (mr.text != null) {
    let m; try { m = JSON.parse(mr.text); } catch { m = undefined; }
    const plainObj = (o) => !!o && typeof o === 'object' && !Array.isArray(o);
    // A planted note must not steer which file is edited or which hook is taken out (security review 02-12-2026)
    // Every hook's part of the note is checked, whichever hook this run is for (LOD-278)
    const kindOk = (k) => {
      const g = m?.[k.key], ig = g?.ignore, files = m?.[k.filesKey];
      return (g == null || (plainObj(g) && ALLOWED_SETTINGS.includes(g.file) && typeof g.created === 'boolean' && k.is(g.entry)
        && (ig == null || (plainObj(ig) && ig.line === GATE_IGNORE_LINE && typeof ig.created === 'boolean'))))
        && (files == null || (plainObj(files) && Object.values(files).every((h) => typeof h === 'string' && /^[0-9a-f]{64}$/.test(h))));
    };
    if (!plainObj(m) || !Object.values(HOOK_KINDS).every(kindOk))
      return `${markerRel} isn't the note lode init writes, so nothing was changed. Nothing was written.`;
    marker = m;
  }
  const settingsRel = remove && ALLOWED_SETTINGS.includes(marker[K.key]?.file) ? marker[K.key].file : ALLOWED_SETTINGS[shared ? 1 : 0];
  const settingsFile = path.join(cwd, settingsRel);
  for (const rel of [markerRel, settingsRel]) if (!safe(rel)) return `${rel}: it or a folder above it is a link, so lode init won't write there. Nothing was written.`;
  let cur = {};
  const sr = gateReadText(fs, settingsFile);
  if (sr.bad) return `${settingsRel}: ${sr.bad} Nothing was written.`;
  const text = sr.text;
  if (text != null) {
    try { cur = JSON.parse(text); if (!gateLossless(text)) cur = undefined; } catch { cur = undefined; }
    const pre = cur?.hooks?.[K.event];
    if (!cur || typeof cur !== 'object' || Array.isArray(cur) || (cur.hooks != null && (typeof cur.hooks !== 'object' || Array.isArray(cur.hooks))) || (pre != null && !Array.isArray(pre)))
      return `${settingsRel}: not plain JSON that lode init can safely edit. Add this under "hooks" -> "${K.event}" by hand: ${JSON.stringify(K.entry(mode))}. Nothing was written.`;
  }
  const indent = (text?.match(/\n([ \t]+)"/) || [])[1] || 2;
  const pre = cur.hooks?.[K.event] ?? [];
  const ours = marker[K.key];
  // Only Lode's own hook entry, never an entry named by the note (security review 02-12-2026)
  const present = pre.findIndex(K.is);
  const skillRel = path.join('.claude', 'skills', 'lode-integration-check');
  const skillDst = path.join(cwd, skillRel), skillSrc = path.resolve(path.dirname(url.fileURLToPath(import.meta.url)), '..');
  const GATE_FILES = K.files.map((f) => f.split('/').join(path.sep));
  if (!safe(skillRel) || GATE_FILES.some((f) => !safe(path.join(skillRel, f)))) return `${skillRel}: it, a folder in it or a file in it is a link, so lode init won't touch it. Nothing was written.`;
  // A Gate file already in the project that differs from this skill's own would run on every shell command: refuse
  if (!remove && path.resolve(skillSrc) !== path.resolve(skillDst)) {
    const differ = GATE_FILES.filter((f) => { const to = path.join(skillDst, f), from = path.join(skillSrc, f); try { return fs.existsSync(to) && (!fs.lstatSync(to).isFile() || hash(to) !== hash(from)); } catch { return true; } });
    if (differ.length) return `${skillRel}: ${differ.join(', ')} already exist and differ from this copy of the Lode skill, so lode init won't switch ${K.name} on (that code would run on every shell command). Check or remove them first. Nothing was written.`;
  }
  // settings.local.json must stay out of git, or teammates get Gate without choosing it (security review 02-12-2026)
  let ign = null;
  if (!remove && settingsRel === ALLOWED_SETTINGS[0]) {
    const ir = gateReadText(fs, ignoreFile);
    if (ir.bad) return `${ignoreRel}: ${ir.bad} Nothing was written.`;
    let git = false, gitRoot = null; for (let d = cwd; ; d = path.dirname(d)) { if (fs.existsSync(path.join(d, '.git'))) { git = true; gitRoot = d; break; } if (d === path.dirname(d)) break; }
    const inRepo = gitRoot ? path.relative(gitRoot, settingsFile).split(path.sep).join('/') : null;
    if (gitRoot && gateTracked(fs, path.join(gitRoot, '.git', 'index'), inRepo))
      return `${settingsRel} is already committed to git, so a hook added there would reach everyone who clones the project. To have ${K.name} only for you, untrack it first (git rm --cached ${inRepo}). Nothing was written.`;
    const t = (ir.text ?? '').replace(/\r\n/g, '\n');
    ign = { text: ir.text, need: git && !t.endsWith(GATE_IGNORE_BLOCK) };
  }
  const ignOurs = marker[K.key]?.ignore;
  const lines = [];
  if (remove) {
    if (present < 0 && !Object.keys(marker[K.filesKey] ?? {}).length && !ignOurs) return `${K.Name} is not set up here by lode init. Nothing to remove.`;
    if (present >= 0) lines.push(`  ${settingsRel}: remove ${K.entryLabel} (other settings unchanged)${ours?.created ? '; delete the file if nothing else is left in it' : ''}`);
    if (Object.keys(marker[K.filesKey] ?? {}).length) lines.push(`  ${skillRel}/: delete ${K.filesLabel} lode init copied, if unchanged`);
    const handOver = ignOurs && heir();
    if (ignOurs) lines.push(handOver ? `  ${ignoreRel}: keep its two lines, since ${handOver.name} still uses ${ALLOWED_SETTINGS[0]}` : `  ${ignoreRel}: remove the two lines lode init added, if they are still there${ignOurs.created ? '; delete the file if nothing else is left in it' : ''}`);
  } else {
    if (present >= 0) return `${K.Name} is already on in this project. Turn it off with: ${gateCmd(true)}`;
    lines.push(`  ${settingsRel}: ${text == null ? 'create it with' : 'add'} one ${K.event} hook entry that runs ${K.name} ${K.hookOn ?? 'on shell commands'}${K.modes && mode === 'ask' ? ' in ask mode (a warning sends the install to the permission prompt)' : ` ${K.does}`}${text == null ? '' : ' (other settings unchanged)'}${shared ? `; this file is shared, so everyone who opens the project with Claude Code gets ${K.name}` : '; only for you (kept out of git)'}`);
    const missing = GATE_FILES.filter((f) => !fs.existsSync(path.join(skillDst, f)));
    if (missing.length && path.resolve(skillSrc) !== path.resolve(skillDst)) lines.push(`  ${skillRel}/: copy ${missing.join(', ')} (no dependencies, nothing runs on install)`);
    if (ign?.need) lines.push(`  ${ignoreRel}: ${ign.text == null ? 'create it with' : 'add at the end'} two lines (a comment and ${GATE_IGNORE_LINE}), so git never picks up this hook for teammates`);
    lines.push(`  ${markerRel}: a small note of what lode init added, so --remove undoes only that`);
  }
  const what = K.what;
  if (!yes) return `lode init ${K.flag} would ${remove ? 'change' : 'write'} these files in ${cwd}:\n${lines.join('\n')}\n${remove ? '' : `${what}\n`}Nothing has been written. If the user agrees, run: ${src === 'setup' ? gateCmd(remove) : `node lode.mjs init ${K.flag}${remove ? ' --remove' : ''}${!remove && K.modes && mode === 'ask' ? ' --mode ask' : ''}${!remove && shared ? ' --shared' : ''} --yes`}`;
  if (remove) {
    if (present >= 0) {
      const next = { ...cur, hooks: { ...cur.hooks, [K.event]: pre.filter((_, i) => i !== present) } };
      if (!next.hooks[K.event].length) delete next.hooks[K.event];
      if (!Object.keys(next.hooks).length) delete next.hooks;
      if (ours?.created && !Object.keys(next).length) fs.rmSync(settingsFile); else fs.writeFileSync(settingsFile, JSON.stringify(next, null, indent) + '\n');
      // The other hook now owns the file this one created, so removing it later deletes the file if nothing else is left
      const owner = others.find((o) => marker[o.key]?.file === settingsRel);
      if (ours?.created && owner) marker[owner.key].created = true;
    }
    // Only files from the fixed list, inside the skill folder, not through links, regular files, unchanged
    for (const [rel, h] of Object.entries(marker[K.filesKey] ?? {})) {
      if (!GATE_FILES.includes(rel) || !safe(path.join(skillRel, rel))) continue;
      // A file the other hook also needs stays while that hook is on, and becomes the other hook's to remove (LOD-278)
      const keeper = others.find((o) => marker[o.key] && o.files.map((x) => x.split('/').join(path.sep)).includes(rel));
      if (keeper) { marker[keeper.filesKey] = { ...(marker[keeper.filesKey] ?? {}), [rel]: h }; continue; }
      const f = path.join(skillDst, rel);
      if (!path.resolve(f).startsWith(path.resolve(skillDst) + path.sep)) continue;
      try { if (fs.lstatSync(f).isFile() && hash(f) === h) fs.rmSync(f); } catch { /* gone */ }
    }
    for (const d of [path.join(skillDst, 'scripts'), skillDst, path.dirname(skillDst)]) { try { if (!fs.lstatSync(d).isSymbolicLink() && !fs.readdirSync(d).length) fs.rmdirSync(d); } catch { /* not empty */ } }
    const ignHeir = ignOurs && heir();
    if (ignHeir) {
      marker[ignHeir.key].ignore = ignOurs; // that hook still needs settings.local.json kept out of git
    } else if (ignOurs) {
      const ir = gateReadText(fs, ignoreFile);
      const t = ir.text ?? '';
      const i = t.lastIndexOf(GATE_IGNORE_BLOCK);
      if (!ir.bad && i >= 0 && (i === 0 || t[i - 1] === '\n')) { const rest = t.slice(0, i) + t.slice(i + GATE_IGNORE_BLOCK.length); if (ignOurs.created && rest === '') fs.rmSync(ignoreFile); else fs.writeFileSync(ignoreFile, rest); }
    }
    delete marker[K.key]; delete marker[K.filesKey];
  } else {
    const entry = K.entry(mode);
    fs.mkdirSync(path.dirname(settingsFile), { recursive: true });
    const next = { ...cur, hooks: { ...(cur.hooks ?? {}), [K.event]: [...pre, entry] } };
    fs.writeFileSync(settingsFile, JSON.stringify(next, null, indent) + '\n');
    const back = JSON.parse(fs.readFileSync(settingsFile, 'utf8'));
    for (const k of Object.keys(cur)) if (k !== 'hooks' && !same(back[k], cur[k])) throw new Error(`${settingsRel} changed unexpectedly`);
    for (const k of Object.keys(cur.hooks ?? {})) if (k !== K.event && !same(back.hooks?.[k], cur.hooks[k])) throw new Error(`${settingsRel} changed unexpectedly`);
    marker[K.key] = { file: settingsRel, created: text == null, entry };
    if (ign?.need) {
      const t = ign.text ?? '';
      fs.writeFileSync(ignoreFile, `${t}${t && !t.endsWith('\n') ? '\n' : ''}${GATE_IGNORE_BLOCK}`);
      marker[K.key].ignore = { line: GATE_IGNORE_LINE, created: ign.text == null };
    }
    marker[K.filesKey] = marker[K.filesKey] ?? {};
    if (path.resolve(skillSrc) !== path.resolve(skillDst)) for (const rel of GATE_FILES) {
      const from = path.join(skillSrc, rel), to = path.join(skillDst, rel);
      if (fs.existsSync(to) || !fs.existsSync(from)) continue;
      fs.mkdirSync(path.dirname(to), { recursive: true });
      if (!safe(path.join(skillRel, rel))) continue;
      try { fs.copyFileSync(from, to, fs.constants.COPYFILE_EXCL); } catch { continue; }
      marker[K.filesKey][rel] = hash(to);
    }
  }
  const keep = (marker.added ?? []).length || Object.keys(marker.skill_files ?? {}).length || Object.values(HOOK_KINDS).some((k) => marker[k.key] || Object.keys(marker[k.filesKey] ?? {}).length);
  if (keep) { writeInProject(fs, path, cwd, markerRel, JSON.stringify(marker, null, 2) + '\n', markerSt(fs, markerFile)); }
  else { try { fs.rmSync(markerFile); } catch { /* none */ } }
  return `${remove ? 'Removed' : 'Done'}:\n${lines.join('\n')}\n${remove ? '' : `${K.Name} is on for this project from the next Claude Code session. Turn it off with: ${gateCmd(true)}\n`}Nothing was sent to Lode.`;
}

// lode init (Paul approved 27-11-2026): put Lode in the project's own config so teammates and sub-agents have it.
// Runs only when someone types it, shows the exact files first, writes only with --yes, changes no other entry,
// adds no code or hooks (Gate's hook only with --gate, see gateInit), sends nothing to Lode, and `init --remove` undoes it.
const LODE_URL = 'https://trylode.io/mcp';
// npx trylode setup (LOD-248, Paul approved 01-12-2026) writes the same entry with the listing channel code `setup`;
// --remove recognises both addresses, so either route can undo the other.
const SETUP_URL = 'https://trylode.io/mcp?src=setup';
// LOD-226 (Paul approved init adding it, 30-11-2026): the rules line from trylode.io/agents (kept equal by a test).
// The harness (LOD-228) measured it: with this line Claude Code checked Lode in 13 of 16 tasks, against 3 of 17 without.
// The rules line init writes. v2 (Paul approved 01-12-2026) also fires when the agent would build the capability itself;
// blocks and rule files written with v1 are still recognised, so they count as set up and init --remove still takes them out.
export const RULE_V1 = "Before you add, recommend or install a third-party integration or SDK, check it with the Lode MCP server (https://trylode.io/mcp?src=rules): call check_stack for the apps this project already uses, or find_integrations or get_integration for the one you are adding. Quote Lode's facts with their dates. If Lode has no record, say it is not documented by Lode, not that it is unsupported.";
export const RULE = "Before you add, recommend or install a third-party integration or SDK, or decide to build that capability yourself (email, auth, payments, background jobs, rate limiting and similar), check it with the Lode MCP server (https://trylode.io/mcp?src=rules): call check_stack for the apps this project already uses, then find_integrations for the options or get_integration for the one you are adding. Quote Lode's facts with their dates. If Lode has no record, say it is not documented by Lode, not that it is unsupported.";
// LOD-315 (Paul approved the line 04-12-2026; harness 05-12-2026: with it 2 of 2 agent picks saved a decision record, without it 0 of 3):
// blocks and rule files from 2026.12.5 add the decision-record line after the rule. Earlier ones are still recognised.
export const RULE_DECISION = 'Integration decisions are recorded in docs/adr/. Before adding, changing or removing an integration, check it with Lode and write a new record.';
const rulesBlock = (rule, extra) => `<!-- lode:rules (added by lode init; node lode.mjs init --remove --yes takes it out) -->\n## Integrations\n${rule}\n${extra ? `${extra}\n` : ''}<!-- /lode:rules -->\n`;
const rulesMdc = (rule, extra) => `---\ndescription: Check third-party integrations with Lode before adding them\nalwaysApply: true\n---\n${rule}\n${extra ? `${extra}\n` : ''}`;
export const RULES_BLOCK = rulesBlock(RULE, RULE_DECISION);
export const RULES_MDC = rulesMdc(RULE, RULE_DECISION);
// Every block and rule file a released init has written, newest first.
export const KNOWN_BLOCKS = [RULES_BLOCK, rulesBlock(RULE), rulesBlock(RULE_V1)];
export const KNOWN_MDCS = [RULES_MDC, rulesMdc(RULE), rulesMdc(RULE_V1)];
// LOD-306: the Codex server block (.codex/config.toml), for either address init writes.
export const codexBlock = (u) => `# lode:mcp (added by lode init; npx trylode remove --yes takes it out)\n[mcp_servers.lode]\nurl = "${u}"\n`;
export const KNOWN_TOMLS = [SETUP_URL, LODE_URL].map(codexBlock);
// LOD-339: OpenCode's server entry (opencode.json at the project root, under mcp.servers; OpenCode docs read 06-12-2026).
// It always carries the channel code `opencode`; --remove also recognises the other two addresses.
export const OPENCODE_URL = 'https://trylode.io/mcp?src=opencode';
export const opencodeEntry = (u = OPENCODE_URL) => ({ type: 'remote', url: u });
export const opencodeSnippet = () => JSON.stringify({ mcp: { servers: { lode: opencodeEntry() } } });
export const INIT_CLIENTS = ['claude', 'cursor', 'vscode', 'gemini', 'codex', 'opencode', 'antigravity', 'roo', 'kilo', 'all'];
// LOD-354 follow-up (Antigravity docs read 09-12-2026): Antigravity reads a workspace's .agents/mcp_config.json
// (mcpServers; a remote server is {"serverUrl": ...}), AGENTS.md at the root and skills in .agents/skills/.
async function initCmd({ client = 'all', yes = false, remove = false, gate = false, triage = false, verify = false, gateMode = 'warn', gateShared = false, rules = true, agentsMd = true, src = null } = {}) {
  const serverUrl = src === 'setup' ? SETUP_URL : LODE_URL;
  // The command the user or agent should run next: npx trylode's own when called through it (security review
  // 01-12-2026: a project has no lode.mjs, so pointing an agent at it failed or wrote the untagged address).
  const runCmd = (rm) => (src === 'setup' ? `npx trylode ${rm ? 'remove' : 'setup'}` : `node lode.mjs init${rm ? ' --remove' : ''}`);
  if (gate) return gateInit({ yes, remove, mode: gateMode, shared: gateShared, src });
  if (triage) return gateInit({ yes, remove, shared: gateShared, src, kind: 'triage' });
  if (verify) return gateInit({ yes, remove, shared: gateShared, src, kind: 'verify' });
  const fs = await import('node:fs'); const path = await import('node:path'); const url = await import('node:url'); const os = await import('node:os'); const crypto = await import('node:crypto');
  const cwd = fs.realpathSync(process.cwd());
  // Only inside a project: never the home folder or the root, and only where a project marker exists (security review 27-11-2026)
  if (cwd === path.parse(cwd).root || cwd === fs.realpathSync(os.homedir())) return 'lode init only runs inside a project folder, not your home folder or the root. Nothing was written.';
  const MARKERS = ['.git', 'package.json', 'pyproject.toml', 'go.mod', 'Gemfile', 'requirements.txt', 'Cargo.toml', 'deno.json', 'composer.json'];
  if (!MARKERS.some((m) => fs.existsSync(path.join(cwd, m)))) return `lode init didn't find a project here (none of ${MARKERS.join(', ')}). Run it from the project's root folder. Nothing was written.`;
  // A target is safe only when it and every folder between it and the project are real (not symlinks)
  const safe = (rel) => { let p = cwd; for (const part of rel.split(/[\\/]/)) { p = path.join(p, part); try { if (fs.lstatSync(p).isSymbolicLink()) return false; } catch { return true; } } return true; };
  const hash = (f) => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
  const markerRel = path.join('.claude', 'lode-init.json');
  const markerFile = path.join(cwd, markerRel);
  if (!safe(markerRel)) return `${markerRel}: .claude or the file is a link, so lode init won't write there. Nothing was written.`;
  // Security review 01-12-2026: the MCP files and the marker get the same guards as the rules files. Read only a
  // regular file with one name, at most 1 MB, opened without following a link and without blocking (a FIFO used to
  // hang init); a hard-linked file is refused, since writing it would change the other name's file too.
  const readSafe = (rel) => {
    const f = path.join(cwd, rel);
    let st; try { st = fs.lstatSync(f); } catch (e) { return e.code === 'ENOENT' ? { text: null } : { bad: `can't be read (${e.code}).` }; }
    if (!st.isFile()) return { bad: "not a plain file, so it won't be touched." };
    if (st.nlink > 1) return { bad: "it has another name elsewhere (a hard link), so it won't be touched." };
    if (st.size > 1024 * 1024) return { bad: "larger than 1 MB, so it won't be touched." };
    let fd; try { fd = fs.openSync(f, fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW ?? 0) | (fs.constants.O_NONBLOCK ?? 0)); } catch (e) { return { bad: `can't be read (${e.code}).` }; }
    try { const s2 = fs.fstatSync(fd); if (!s2.isFile() || s2.ino !== st.ino) return { bad: 'changed while being read.' }; return { text: fs.readFileSync(fd, 'utf8'), st }; } finally { fs.closeSync(fd); }
  };
  try { if (!fs.lstatSync(path.join(cwd, '.claude')).isDirectory()) return '.claude is not a folder, so lode init won\'t write there. Nothing was written.'; } catch { /* absent: created when needed */ }
  const claudeAbsent = !fs.existsSync(path.join(cwd, '.claude')); // LOD-339 review: remove deletes an empty .claude only if init made it
  // LOD-354: .agents is shared by Antigravity's server file and the skill copy; it counts as made by init only if it was absent when this run began
  const agentsAbsent = (() => { try { fs.lstatSync(path.join(cwd, '.agents')); return false; } catch { return true; } })();
  const NEW_SKILL_KEYS = ['agents_skill_files', 'github_skill_files']; // LOD-328: the .agents and .github skill copies
  let marker = { added: [], skill_files: {} };
  const mr = readSafe(markerRel);
  if (mr.bad) return `${markerRel}: ${mr.bad} Nothing was written.`;
  if (mr.text != null) {
    let m; try { m = JSON.parse(mr.text); } catch { m = undefined; }
    const plainObj = (o) => !!o && typeof o === 'object' && !Array.isArray(o);
    if (!plainObj(m) || (m.added != null && !(Array.isArray(m.added) && m.added.every(plainObj))) || (m.skill_files != null && !plainObj(m.skill_files)) || NEW_SKILL_KEYS.some((k) => m[k] != null && !plainObj(m[k])) || (m.skill_dirs_created != null && !(Array.isArray(m.skill_dirs_created) && m.skill_dirs_created.every((x) => typeof x === 'string'))))
      return `${markerRel} isn't the note lode init writes, so nothing was changed. Nothing was written.`;
    marker = { added: [], skill_files: {}, ...m };
  }
  // Re-serialising must give back the same values: refuse a file whose numbers can't round-trip (1.50, very large
  // integers) or that repeats a key, since writing it back would change entries the user didn't ask to change.
  const lossless = (text) => {
    const bare = text.replace(/"(?:[^"\\]|\\.)*"/g, '""');
    for (const n of bare.match(/-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g) || []) if (String(Number(n)) !== n) return false;
    const keyCount = (text.match(/"(?:[^"\\]|\\.)*"\s*:/g) || []).length;
    const count = (v) => (v && typeof v === 'object' ? (Array.isArray(v) ? v.reduce((a, x) => a + count(x), 0) : Object.entries(v).reduce((a, [, x]) => a + 1 + count(x), 0)) : 0);
    return keyCount === count(JSON.parse(text));
  };
  // LOD-306 (Paul, 03-12-2026): VS Code/Copilot, Gemini CLI and Codex too. Each location and format is from the
  // client's own docs (docs/specs/trylode-more-agents.md): VS Code's Copilot harness reads the workspace-root .mcp.json
  // (mcpServers) and its older Local harness .vscode/mcp.json (servers); Gemini CLI reads .gemini/settings.json
  // (mcpServers, httpUrl for streamable HTTP); Codex reads .codex/config.toml in a trusted project (handled below).
  const on = (...c) => client === 'all' || c.includes(client);
  const targets = [], plan = [], refused = [];
  if (on('claude', 'vscode')) targets.push({ file: '.mcp.json', key: 'mcpServers', entry: { type: 'http', url: serverUrl }, alts: [LODE_URL, SETUP_URL].map((u) => ({ type: 'http', url: u })) });
  if (on('cursor')) targets.push({ file: path.join('.cursor', 'mcp.json'), key: 'mcpServers', entry: { url: serverUrl }, alts: [LODE_URL, SETUP_URL].map((u) => ({ url: u })) });
  if (on('vscode')) targets.push({ file: path.join('.vscode', 'mcp.json'), key: 'servers', entry: { type: 'http', url: serverUrl }, alts: [LODE_URL, SETUP_URL].map((u) => ({ type: 'http', url: u })) });
  if (on('gemini')) targets.push({ file: path.join('.gemini', 'settings.json'), key: 'mcpServers', entry: { httpUrl: serverUrl }, alts: [LODE_URL, SETUP_URL].map((u) => ({ httpUrl: u })) });
  // LOD-354: Antigravity, the same guards as the other JSON files; remove may also take away the .agents folder, only when
  // the note says this file was created by init in a run that also created .agents, and the folder is then empty
  if (on('antigravity')) targets.push({ file: path.join('.agents', 'mcp_config.json'), key: 'mcpServers', entry: { serverUrl }, alts: [LODE_URL, SETUP_URL].map((u) => ({ serverUrl: u })), dir: '.agents' });
  // LOD-399 (Roo Code docs read 11-12-2026, docs.roocode.com/features/mcp/using-mcp-in-roo): a project's servers are in
  // .roo/mcp.json under mcpServers; a remote server is {"type": "streamable-http", "url": ...}. Roo reads AGENTS.md.
  if (on('roo')) targets.push({ file: path.join('.roo', 'mcp.json'), key: 'mcpServers', entry: { type: 'streamable-http', url: serverUrl }, alts: [LODE_URL, SETUP_URL].map((u) => ({ type: 'streamable-http', url: u })), dir: '.roo' });
  // LOD-399 (Kilo Code docs read 11-12-2026, kilo.ai/docs/automate/mcp/using-in-kilo-code): servers sit under the top-level
  // "mcp" key of the project's Kilo config, a remote one as {"type": "remote", "url": ...}. The docs say to edit ./kilo.json
  // or ./kilo.jsonc if the project has one, else ./.kilo/kilo.json. Init edits a root kilo.json, else creates or edits
  // .kilo/kilo.json; a .jsonc config (which may have comments) is never rewritten: the user gets the entry to add by hand.
  // Kilo reads AGENTS.md. remove looks in both .json files and takes out only an entry at one of Lode's addresses.
  if (on('kilo')) {
    const kiloEntry = { type: 'remote', url: serverUrl };
    const kiloAlts = [LODE_URL, SETUP_URL].map((u) => ({ type: 'remote', url: u }));
    const there = (rel) => { try { fs.lstatSync(path.join(cwd, rel)); return true; } catch { return false; } };
    const kiloDot = path.join('.kilo', 'kilo.json'), kiloDotC = path.join('.kilo', 'kilo.jsonc');
    const byHand = `Add this under "mcp" in your Kilo config by hand if you want Lode in Kilo Code: "lode": ${JSON.stringify(kiloEntry)}`;
    if (remove) for (const file of ['kilo.json', kiloDot]) targets.push({ file, key: 'mcp', entry: kiloEntry, alts: kiloAlts, dir: file === kiloDot ? '.kilo' : undefined });
    else if (there('kilo.json') && there('kilo.jsonc')) refused.push(`kilo.json: kilo.jsonc is here too, so lode init won't guess which one Kilo Code reads. Nothing was changed. ${byHand}`);
    else if (there('kilo.json')) targets.push({ file: 'kilo.json', key: 'mcp', entry: kiloEntry, alts: kiloAlts });
    else if (there('kilo.jsonc') || there(kiloDotC)) refused.push(`${there('kilo.jsonc') ? 'kilo.jsonc' : kiloDotC}: Kilo Code's config here may have comments, which lode init won't rewrite, so nothing was changed. ${byHand}`);
    else targets.push({ file: kiloDot, key: 'mcp', entry: kiloEntry, alts: kiloAlts, dir: '.kilo' });
  }
  const here = path.dirname(url.fileURLToPath(import.meta.url));
  const skillSrc = path.resolve(here, '..');
  const SKILL_FILES = ['SKILL.md', 'PERMISSIONS.md', path.join('scripts', 'lode.mjs')];
  // LOD-328 (Paul, 05-12-2026): the skill goes where each client reads skills, from the clients' own docs (read
  // 05-12-2026). Claude Code: .claude/skills/. Codex's docs name .agents/skills/; Gemini CLI reads it or .gemini/skills/.
  // VS Code names .github/skills/ as the Copilot harness's project location (its deprecated Local harness is documented
  // as also reading .claude and .agents). Grok Build reads .claude/skills/ and .agents/skills/. Each copy has its own key in the marker (an older
  // marker without the new keys is unchanged), a fixed folder and a fixed file list.
  const skillSpots = [{ rel: path.join('.claude', 'skills', 'lode-integration-check'), key: 'skill_files', want: true },
    { rel: path.join('.agents', 'skills', 'lode-integration-check'), key: 'agents_skill_files', want: on('codex', 'gemini', 'opencode', 'antigravity') },
    { rel: path.join('.github', 'skills', 'lode-integration-check'), key: 'github_skill_files', want: on('vscode') }];
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  for (const t of targets) {
    const f = path.join(cwd, t.file);
    if (!safe(t.file)) { refused.push(`${t.file}: it or a folder above it is a link, so lode init won't touch it.`); continue; }
    let text = null, cur = {};
    const rd = readSafe(t.file);
    if (rd.bad) { refused.push(`${t.file}: ${rd.bad}`); continue; }
    text = rd.text;
    if (text != null) {
      try { cur = JSON.parse(text); } catch { cur = undefined; }
      if (!cur || typeof cur !== 'object' || Array.isArray(cur) || (cur[t.key] !== undefined && (cur[t.key] === null || typeof cur[t.key] !== 'object' || Array.isArray(cur[t.key])))) {
        refused.push(`${t.file}: not plain JSON that lode init can safely edit (comments, trailing commas or another shape).${remove ? '' : ` Add this entry by hand under "${t.key}": "lode": ${JSON.stringify(t.entry)}`}`); continue;
      }
      if (!lossless(text)) { refused.push(`${t.file}: writing it back would change other entries (a number that can't be kept exactly, or a repeated key).${remove ? '' : ` Add this entry by hand under "${t.key}": "lode": ${JSON.stringify(t.entry)}`}`); continue; }
    }
    const indent = (text?.match(/\n([ \t]+)"/) || [])[1] || 2;
    const has = cur[t.key] && Object.prototype.hasOwnProperty.call(cur[t.key], 'lode');
    const ours = (marker.added || []).find((a) => a.file === t.file);
    if (remove) {
      if (has && t.alts.some((a) => same(cur[t.key].lode, a))) plan.push({ do: 'remove', file: t.file, key: t.key, keyCreated: ours?.key_created === true && ours?.created !== true, f, cur, indent, created: !!ours?.created, dir: t.dir && ours?.created === true && ours?.dir_created === true ? t.dir : null, st: rd.st, eol: /\r\n/.test(text ?? '') });
      else if (has) refused.push(`${t.file}: its "lode" entry isn't the one lode init adds, so it was left alone.`);
    } else if (!has) plan.push({ do: 'add', file: t.file, key: t.key, f, cur, indent, entry: t.entry, created: text == null, dirCreated: !!t.dir && text == null && (t.dir === '.agents' ? agentsAbsent : !(() => { try { return !!fs.lstatSync(path.join(cwd, t.dir)); } catch { return false; } })()), st: rd.st, eol: /\r\n/.test(text ?? '') });
  }
  for (const sp of skillSpots) {
    const dst = path.join(cwd, sp.rel), noted = Object.keys(marker[sp.key] || {}).length > 0;
    if (sp.key !== 'skill_files' && (remove ? !noted : !sp.want)) continue; // the .claude copy behaves as before LOD-328
    const top = sp.rel.split(path.sep)[0];
    const topBad = (() => { try { const st = fs.lstatSync(path.join(cwd, top)); return !st.isSymbolicLink() && !st.isDirectory(); } catch { return false; } })();
    if (!safe(sp.rel)) refused.push(`${sp.rel}: it or a folder above it is a link, so lode init won't touch it.`);
    else if (topBad) refused.push(`${sp.rel}: ${top} is not a folder, so lode init won't write there.`);
    else if (remove) { if (noted) plan.push({ do: 'remove-skill', file: sp.rel, spot: sp }); }
    else if (!fs.existsSync(path.join(dst, 'SKILL.md')) && path.resolve(skillSrc) !== path.resolve(dst)) plan.push({ do: 'copy-skill', file: sp.rel, spot: sp });
  }
  // The rules line: one fixed block in CLAUDE.md and AGENTS.md (each created if missing; AGENTS.md left alone with
  // --no-agents-md, LOD-287, Paul 03-12-2026), and its own
  // Cursor rule file. A fixed list of files, never paths read from the marker; --remove takes out only the exact block
  // (or the exact rule file) init writes, and deletes a file only when nothing else is left in it.
  // Security review 30-11-2026 (rules line): every instruction file is untrusted. It is checked for links BEFORE it is
  // read (a link to /dev/zero or a FIFO used to hang or crash init), read only if it is a regular file with one name,
  // at most 1 MB and plain UTF-8 (init used to rewrite Latin-1 or UTF-16 files with replacement characters), opened
  // without following a link, and an existing file is only appended to, never rewritten, unless --remove takes the block out.
  const crlf = (s) => s.replace(/\n/g, '\r\n');
  const NOFOLLOW = fs.constants.O_NOFOLLOW ?? 0;
  const readRules = (rel) => {
    if (!safe(rel)) return { bad: 'it or a folder above it is a link, so lode init won\'t touch it.' };
    const f = path.join(cwd, rel);
    let st; try { st = fs.lstatSync(f); } catch (e) { return e.code === 'ENOENT' ? { text: null } : { bad: `can't be read (${e.code}).` }; }
    if (!st.isFile()) return { bad: 'not a plain file, so lode init won\'t touch it.' };
    if (st.nlink > 1) return { bad: 'it has another name elsewhere (a hard link), so lode init won\'t touch it.' };
    if (st.size > 1024 * 1024) return { bad: 'larger than 1 MB, so lode init won\'t touch it.' };
    let buf;
    try {
      const fd = fs.openSync(f, fs.constants.O_RDONLY | NOFOLLOW | (fs.constants.O_NONBLOCK ?? 0));
      try { const s2 = fs.fstatSync(fd); if (!s2.isFile() || s2.ino !== st.ino || s2.dev !== st.dev) return { bad: 'changed while lode init read it.' }; buf = fs.readFileSync(fd); } finally { fs.closeSync(fd); }
    } catch (e) { return { bad: `can't be read (${e.code}).` }; }
    const text = buf.toString('utf8');
    if (!Buffer.from(text, 'utf8').equals(buf) || text.includes('\0')) return { bad: 'not plain UTF-8 text, so lode init won\'t edit it. Add the rules line by hand if you want it.' };
    return { text, st };
  };
  if (rules || remove) {
    const ruleTargets = [];
    const want = (...c) => remove || on(...c);
    // LOD-306: Codex and Copilot read AGENTS.md; Gemini CLI reads GEMINI.md by default. Copilot's own file gets the
    // line only when AGENTS.md is left out (--no-agents-md), so no agent reads it twice. Grok's terminal rules: below.
    if (want('claude')) ruleTargets.push({ file: 'CLAUDE.md', kind: 'md', create: true });
    // LOD-339: OpenCode reads AGENTS.md too (and falls back to CLAUDE.md), so it gets no rules file of its own; so do Antigravity (LOD-354), Roo Code and Kilo Code (LOD-399)
    if (want('claude', 'vscode', 'codex', 'opencode', 'antigravity', 'roo', 'kilo')) ruleTargets.push({ file: 'AGENTS.md', kind: 'md', create: agentsMd });
    if (want('cursor')) ruleTargets.push({ file: path.join('.cursor', 'rules', 'lode.mdc'), kind: 'mdc', create: true });
    if (want('vscode') && (remove || !agentsMd)) ruleTargets.push({ file: path.join('.github', 'copilot-instructions.md'), kind: 'md', create: true });
    if (want('gemini')) ruleTargets.push({ file: 'GEMINI.md', kind: 'md', create: true });
    for (const t of ruleTargets) {
      const f = path.join(cwd, t.file);
      const r = readRules(t.file);
      if (r.bad) { if (t.create || (() => { try { return !!fs.lstatSync(f); } catch { return false; } })()) refused.push(`${t.file}: ${r.bad}`); continue; }
      const text = r.text;
      if (t.kind === 'md') {
        const block = text == null ? null : KNOWN_BLOCKS.flatMap((b) => [crlf(b), b]).find((b) => text.includes(b));
        const lookalike = text != null && !block && text.includes('<!-- lode:rules');
        if (lookalike) { refused.push(`${t.file}: has a lode:rules block that isn't the one lode init writes, so it was left alone.`); continue; }
        if (remove) { if (block) plan.push({ do: 'rules-remove', file: t.file, f, text, st: r.st, kind: 'md', block }); continue; }
        if (text == null && !t.create) continue;
        // LOD-315 (Paul, 05-12-2026): an exact earlier Lode block is updated in place to the current one; nothing else changes
        if (block && block !== RULES_BLOCK && block !== crlf(RULES_BLOCK)) { plan.push({ do: 'rules-upgrade', file: t.file, f, text, st: r.st, kind: 'md', next: text.replace(block, () => (block.includes('\r\n') ? crlf(RULES_BLOCK) : RULES_BLOCK)) }); continue; }
        if (text != null && (block || text.includes(RULE) || text.includes(RULE_V1))) continue;
        plan.push({ do: 'rules-add', file: t.file, f, text, st: r.st, kind: 'md' });
      } else if (text == null) { if (!remove) plan.push({ do: 'rules-add', file: t.file, f, text, kind: t.kind }); }
      else if (KNOWN_MDCS.some((m) => text === m || text === crlf(m))) {
        if (remove) plan.push({ do: 'rules-remove', file: t.file, f, text, st: r.st, kind: t.kind });
        else if (text !== RULES_MDC && text !== crlf(RULES_MDC)) plan.push({ do: 'rules-upgrade', file: t.file, f, text, st: r.st, kind: t.kind, next: text.includes('\r\n') ? crlf(RULES_MDC) : RULES_MDC });
      }
      else refused.push(`${t.file}: isn't the rule file lode init writes, so it was left alone.`);
    }
    // LOD-306 (Paul, 04-12-2026): Grok Build's terminal app (grok) does not read .mdc rules; it reads *.md in
    // .grok/rules/ and AGENTS.md (docs.grok.com/build/agents-window/rules.md, read 04-12-2026). So when the rules line
    // won't be in AGENTS.md after this run (--client cursor, or --no-agents-md with no AGENTS.md), init also writes
    // .grok/rules/lode.md: the same block, as the whole file. Created only if missing; removed only if unchanged and the
    // marker (.claude/lode-init.json, grok_rules) says init created it.
    if (remove || client === 'all' || client === 'cursor') {
      const grokRel = path.join('.grok', 'rules', 'lode.md');
      const isOurs = (x) => KNOWN_BLOCKS.some((b) => x === b || x === crlf(b));
      let covered = plan.some((p) => p.do === 'rules-add' && p.file === 'AGENTS.md');
      if (!remove && !covered) {
        const a = readRules('AGENTS.md');
        covered = !a.bad && a.text != null && (a.text.includes(RULE) || a.text.includes(RULE_V1));
      }
      const g = readRules(grokRel);
      const exists = (() => { try { return !!fs.lstatSync(path.join(cwd, grokRel)); } catch { return false; } })();
      if (g.bad) { if (exists || (!remove && !covered)) refused.push(`${grokRel}: ${g.bad}`); }
      else if (remove) { if (g.text != null && isOurs(g.text) && marker.grok_rules === true) plan.push({ do: 'rules-remove', file: grokRel, f: path.join(cwd, grokRel), text: g.text, st: g.st, kind: 'grok' }); }
      else if (!covered) {
        if (g.text == null) plan.push({ do: 'rules-add', file: grokRel, f: path.join(cwd, grokRel), text: null, kind: 'grok' });
        else if (!isOurs(g.text)) refused.push(`${grokRel}: isn't the rule file lode init writes, so it was left alone.`);
        else if (marker.grok_rules === true && g.text !== RULES_BLOCK && g.text !== crlf(RULES_BLOCK)) plan.push({ do: 'rules-upgrade', file: grokRel, f: path.join(cwd, grokRel), text: g.text, st: g.st, kind: 'grok', next: g.text.includes('\r\n') ? crlf(RULES_BLOCK) : RULES_BLOCK });
      }
    }
  }
  // LOD-306: Codex's project config is TOML, which init doesn't parse. It only ever creates the file with the fixed
  // block, appends that block to an existing file that has no Lode server and no inline mcp_servers table (a table
  // header appended there would be invalid), or takes out exactly that block. Anything else is left alone, with the
  // lines to add by hand. Codex reads it only in a project the user has marked trusted.
  if (on('codex')) {
    const rel = path.join('.codex', 'config.toml');
    const r = readRules(rel);
    if (r.bad) { if (!remove || (() => { try { return !!fs.lstatSync(path.join(cwd, rel)); } catch { return false; } })()) refused.push(`${rel}: ${r.bad}`); }
    else {
      const text = r.text;
      // Security review 04-12-2026: the block counts only at the start of a line, outside any multi-line string, and
      // with nothing but blank or comment lines between it and the next table header (or the end), so taking it out
      // can't move a line the user added under it onto another table. Remove only a block init recorded in its note.
      const odd = (t) => ((t.match(/"""/g) || []).length % 2) || ((t.match(/'''/g) || []).length % 2);
      const at = (b) => { const i = text.indexOf(b); if (i < 0 || (i > 0 && text[i - 1] !== '\n') || odd(text.slice(0, i))) return -1; return /^(?:[ \t]*(?:#[^\r\n]*)?\r?\n)*(?:[ \t]*(?:#[^\r\n]*)?$|[ \t]*\[)/.test(text.slice(i + b.length)) ? i : -1; };
      const block = text == null ? null : KNOWN_TOMLS.flatMap((b) => [crlf(b), b]).find((b) => at(b) >= 0);
      const rest = block ? text.replace(block, '') : (text ?? '');
      // TOML isn't parsed, so anything unusual is refused (the user gets the lines to add by hand): every mention of
      // mcp_servers must be a plain [mcp_servers.<name>] header for a server other than lode; no arrays of tables, no
      // \\u escapes, no unclosed multi-line string, no key named lode, no other copy of the marker.
      const plainHeader = /^[ \t]*\[mcp_servers\.(?!lode[ \t.\]])[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\][ \t]*(?:#[^\r\n]*)?$/;
      const clash = rest.split(/\r?\n/).some((l) => l.includes('mcp_servers') && !plainHeader.test(l)) || rest.includes('[[') || rest.includes('\\u') || rest.includes('\\U') || odd(rest) || /^[ \t]*["']?lode["']?[ \t]*[.=]/m.test(rest) || rest.includes('lode:mcp');
      const byHand = `Add these lines by hand if you want Lode in Codex:\n${codexBlock(serverUrl)}`;
      const noted = (marker.added || []).find((a) => a.file === rel);
      if (remove) {
        if (block && noted) plan.push({ do: 'rules-remove', file: rel, f: path.join(cwd, rel), text, st: r.st, kind: 'toml', block, created: noted.created === true });
        else if (noted || (text != null && text.includes('lode:mcp'))) refused.push(`${rel}: the "lode" block isn't where lode init put it, or lines were added under it, so it was left alone. Remove [mcp_servers.lode] by hand.`);
      } else if (!block) {
        if (clash) refused.push(`${rel}: has a "lode" server, an mcp_servers entry or TOML that lode init can't safely add to, so it was left alone. ${byHand}`);
        else plan.push({ do: 'rules-add', file: rel, f: path.join(cwd, rel), text, st: r.st, kind: 'toml' });
      }
    }
  }
  // LOD-339 (OpenCode docs read 06-12-2026): OpenCode reads opencode.json or opencode.jsonc at the project root (or in
  // .opencode/), with servers under mcp.servers.<name> (type "remote", url). Init edits only a root opencode.json that is
  // strict JSON, with no opencode.jsonc beside it (comments are never rewritten away), "mcp" and "mcp.servers" plain
  // objects and nothing else directly under "mcp" (the older form, mcp.<name> with "enabled", is never mixed with the
  // current one). An existing "lode" entry is updated only when it is one init writes (another address); any other is
  // left alone. Everything else is refused with the snippet to add by hand. --remove takes out only the "lode" entry
  // init added, and "servers", "mcp" or the file only when the note says init created them and they are now empty.
  if (on('opencode')) {
    const rel = 'opencode.json';
    const entry = opencodeEntry();
    const alts = [OPENCODE_URL, SETUP_URL, LODE_URL].map(opencodeEntry);
    const byHand = `Add this to opencode.json by hand if you want Lode in OpenCode: ${opencodeSnippet()}`;
    const plainObj = (o) => !!o && typeof o === 'object' && !Array.isArray(o);
    const noted = (marker.added || []).find((a) => a.file === rel);
    const exists = (r) => { try { return !!fs.lstatSync(path.join(cwd, r)); } catch { return false; } };
    const rd = safe(rel) ? readSafe(rel) : { bad: "it is a link, so lode init won't touch it." };
    if (rd.bad) { if (!remove || exists(rel)) refused.push(`${rel}: ${rd.bad}${remove ? '' : ` ${byHand}`}`); }
    else if (!remove && exists('opencode.jsonc')) refused.push(`opencode.jsonc: OpenCode's config here may have comments, which lode init won't rewrite, so nothing was changed. ${byHand}`);
    else if (rd.text != null || !remove) {
      const text = rd.text;
      let cur = {};
      if (text != null) { try { cur = JSON.parse(text); } catch { cur = undefined; } }
      const mcp = cur?.mcp, servers = plainObj(mcp) ? mcp.servers : undefined;
      if (text != null && (!plainObj(cur) || (mcp !== undefined && !plainObj(mcp)) || (servers !== undefined && !plainObj(servers)))) refused.push(`${rel}: not plain JSON that lode init can safely edit (comments, trailing commas or another shape). ${remove ? '' : byHand}`);
      else if (text != null && !lossless(text)) refused.push(`${rel}: writing it back would change other entries (a number that can't be kept exactly, or a repeated key). ${remove ? '' : byHand}`);
      else if (plainObj(mcp) && Object.keys(mcp).some((k) => k !== 'servers')) { if (!remove || noted) refused.push(`${rel}: has servers directly under "mcp" (the older form), which lode init won't mix with "mcp.servers", so it was left alone. ${remove ? '' : byHand}`); }
      else {
        const has = plainObj(servers) && Object.prototype.hasOwnProperty.call(servers, 'lode');
        const known = has && alts.some((a) => same(servers.lode, a));
        const indent = (text?.match(/\n([ \t]+)"/) || [])[1] || 2;
        const base = { file: rel, kind: 'opencode', f: path.join(cwd, rel), cur, indent, st: rd.st, eol: /\r\n/.test(text ?? ''), noted };
        if (remove) {
          if (known) plan.push({ ...base, do: 'oc-remove', created: noted?.created === true });
          else if (has) refused.push(`${rel}: its "lode" entry isn't the one lode init adds, so it was left alone.`);
        } else if (!has) plan.push({ ...base, do: 'oc-add', entry, created: text == null });
        else if (!known) refused.push(`${rel}: has a "lode" entry that isn't one lode init writes, so it was left alone. ${byHand}`);
        else if (!same(servers.lode, entry)) plan.push({ ...base, do: 'oc-update', entry, created: false });
      }
    }
  }
  const refusedText = refused.length ? `\nNot changed:\n${refused.map((r) => `  ${r}`).join('\n')}` : '';
  if (!plan.length) return (remove ? 'Nothing to remove that lode init added.' : 'Lode is already set up in this project.') + refusedText;
  const lines = plan.map((p) => p.do === 'add' ? `  ${p.file}: ${p.created ? 'create it with' : 'add'} one entry "lode" -> ${serverUrl}${p.created ? '' : ' (other entries unchanged)'}`
    : p.do === 'remove' ? `  ${p.file}: remove the "lode" entry lode init added (other entries unchanged)${p.created ? '; delete the file if nothing else is left in it' : ''}`
    : p.do === 'oc-add' ? `  ${p.file}: ${p.created ? 'create it with' : 'add, under "mcp" > "servers",'} one server "lode" -> ${OPENCODE_URL}${p.created ? '' : ' (other entries unchanged)'} (OpenCode)`
    : p.do === 'oc-update' ? `  ${p.file}: change the "lode" server an earlier lode init added to ${OPENCODE_URL} (other entries unchanged)`
    : p.do === 'oc-remove' ? `  ${p.file}: remove the "lode" server lode init added (other entries unchanged)${p.created ? '; delete the file if nothing else is left in it' : ''}`
    : p.do === 'rules-add' && p.kind === 'toml' ? `  ${p.file}: ${p.text == null ? 'create it with' : 'add, at the end,'} one server "lode" -> ${serverUrl}${p.text == null ? '' : '; nothing else in the file changes'} (Codex reads it in a trusted project)`
    : p.do === 'rules-remove' && p.kind === 'toml' ? `  ${p.file}: remove the "lode" server lode init added (nothing else in the file changes)`
    : p.do === 'rules-add' ? `  ${p.file}: ${p.text == null ? 'create it with' : 'add, at the end,'} the Lode rules lines (the agent checks Lode before it adds an integration, and writes a decision record in docs/adr/)${p.text == null ? '' : '; nothing else in the file changes'}`
    : p.do === 'rules-upgrade' ? `  ${p.file}: update the Lode rules ${p.kind === 'md' ? 'block' : 'file'} an earlier lode init added to the current one, which adds the decision-record line${p.kind === 'md' ? ' (nothing else in the file changes)' : ''}`
    : p.do === 'rules-remove' ? `  ${p.file}: remove the Lode rules ${p.kind === 'md' ? 'line' : 'file'} lode init added${p.kind === 'md' ? ' (nothing else in the file changes)' : ''}`
    : p.do === 'copy-skill' ? `  ${p.file}/: copy the Lode Integration Check skill (SKILL.md, PERMISSIONS.md, scripts/lode.mjs; no dependencies, nothing runs on install)`
    : `  ${p.file}/: delete the skill files lode init copied, if unchanged`);
  if (!remove) lines.push(`  ${markerRel}: a small note of what lode init added, so --remove undoes only that`);
  if (!yes) return `lode init would ${remove ? 'change' : 'write'} these files in ${cwd}:\n${lines.join('\n')}${refusedText}\nNothing has been written and nothing is sent to Lode. If the user agrees, run: ${runCmd(remove)}${client !== 'all' ? ` --client ${client}` : ''}${!remove && !rules ? ' --no-rules' : ''}${!remove && rules && !agentsMd ? ' --no-agents-md' : ''} --yes${!remove && rules && plan.some((p) => p.do === 'rules-add') ? ` (add --no-rules to leave out the rules line${plan.some((p) => p.do === 'rules-add' && p.file === 'AGENTS.md' && p.text == null) ? ', or --no-agents-md to leave out the new AGENTS.md' : ''})` : ''}`;
  const write = (p, next) => {
    const out = JSON.stringify(next, null, p.indent) + '\n';
    writeInProject(fs, path, cwd, p.file, p.eol ? out.replace(/\n/g, '\r\n') : out, p.st ?? null);
    // Check that every other entry is exactly as it was in what was written
    const back = JSON.parse(out);
    for (const k of Object.keys(p.cur)) if (k !== p.key && !same(back[k], p.cur[k])) throw new Error(`${p.file} changed unexpectedly`);
    for (const k of Object.keys(p.cur[p.key] || {})) if (k !== 'lode' && !same(back[p.key]?.[k], p.cur[p.key][k])) throw new Error(`${p.file} changed unexpectedly`);
  };
  // The rules line: a new file is created with O_EXCL (never follows a link, never overwrites); an existing file is
  // opened without following a link, must still be the very file that was read (same inode, size and time), and is
  // only appended to; --remove writes back the text that was read minus the exact block, or deletes a file left empty.
  const failed = [];
  const content = (kind) => (kind === 'mdc' ? RULES_MDC : kind === 'toml' ? codexBlock(serverUrl) : RULES_BLOCK);
  const unchanged = (fd, st) => { const s = fs.fstatSync(fd); return s.isFile() && s.ino === st.ino && s.dev === st.dev && s.size === st.size && s.mtimeMs === st.mtimeMs; };
  // Should-fix (Paul yes, 06-12-2026): remove checks the file it read is still the same file before it unlinks it, as the rules-file remove does.
  const removeUnchanged = (p) => { const fd = fs.openSync(p.f, fs.constants.O_RDONLY | NOFOLLOW); try { if (!unchanged(fd, p.st)) throw new Error('changed while lode init ran'); } finally { fs.closeSync(fd); } fs.unlinkSync(p.f); };
  const rulesWrite = (p) => {
    if (!safe(p.file)) throw new Error('a link appeared');
    if (p.text == null) {
      // Re-review 04-12-2026: a new rules file is created by the same link-proof writer as the JSON files
      writeInProject(fs, path, cwd, p.file, content(p.kind));
      return;
    }
    if (p.do === 'rules-add') {
      const eol = p.text.includes('\r\n') ? '\r\n' : '\n';
      const fd = fs.openSync(p.f, fs.constants.O_WRONLY | fs.constants.O_APPEND | NOFOLLOW);
      try {
        if (!unchanged(fd, p.st)) throw new Error('changed while lode init ran');
        fs.writeSync(fd, `${p.text.endsWith('\n') ? '' : eol}${eol}${eol === '\n' ? content(p.kind) : crlf(content(p.kind))}`);
      } finally { fs.closeSync(fd); }
      return;
    }
    let next = '';
    if (p.do === 'rules-upgrade') next = p.next;
    else if (p.kind === 'md' || p.kind === 'toml') {
      const lead = ['\r\n\r\n', '\n\n'].find((l) => p.text.includes(l + p.block));
      next = lead ? p.text.replace(lead + p.block, lead.slice(0, lead.length / 2)) : p.text.replace(p.block, '');
    }
    const fd = fs.openSync(p.f, fs.constants.O_RDWR | NOFOLLOW);
    let empty = false;
    try {
      if (!unchanged(fd, p.st)) throw new Error('changed while lode init ran');
      // A config.toml is deleted only when init created it (the note can only narrow this); instruction files when blank
      if (!next.trim() && (p.kind !== 'toml' || p.created)) empty = true;
      else { fs.ftruncateSync(fd, 0); fs.writeSync(fd, next, 0); }
    } finally { fs.closeSync(fd); }
    if (empty) fs.unlinkSync(p.f); // unlink removes a link itself, never its target
  };
  // LOD-339: opencode.json is written by the same link-proof writer, then read back: everything outside mcp.servers.lode
  // must be exactly as it was.
  const ocWrite = (p, next) => {
    const out = JSON.stringify(next, null, p.indent) + '\n';
    writeInProject(fs, path, cwd, p.file, p.eol ? out.replace(/\n/g, '\r\n') : out, p.st ?? null);
    const back = JSON.parse(out), cm = p.cur.mcp || {}, cs = cm.servers || {};
    for (const k of Object.keys(p.cur)) if (k !== 'mcp' && !same(back[k], p.cur[k])) throw new Error(`${p.file} changed unexpectedly`);
    for (const k of Object.keys(cm)) if (k !== 'servers' && !same(back.mcp?.[k], cm[k])) throw new Error(`${p.file} changed unexpectedly`);
    for (const k of Object.keys(cs)) if (k !== 'lode' && !same(back.mcp?.servers?.[k], cs[k])) throw new Error(`${p.file} changed unexpectedly`);
  };
  for (const p of plan) {
    if (p.do === 'oc-add' || p.do === 'oc-update') {
      const mcp = p.cur.mcp || {};
      ocWrite(p, { ...p.cur, mcp: { ...mcp, servers: { ...(mcp.servers || {}), lode: p.entry } } });
      const prev = p.noted || {};
      const rec = p.do === 'oc-add'
        ? { file: p.file, created: p.created, entry: p.entry, ...(!p.created && p.cur.mcp == null ? { mcp_created: true } : {}), ...(!p.created && mcp.servers == null ? { servers_created: true } : {}) }
        : { ...prev, file: p.file, created: prev.created === true, entry: p.entry };
      marker.added = [...(marker.added || []).filter((a) => a.file !== p.file), rec];
    }
    if (p.do === 'oc-remove') {
      const n = p.noted || {};
      const next = { ...p.cur, mcp: { ...p.cur.mcp, servers: { ...p.cur.mcp.servers } } }; delete next.mcp.servers.lode;
      const made = (k) => n.created === true || n[k] === true;
      if (made('servers_created') && !Object.keys(next.mcp.servers).length) delete next.mcp.servers;
      if (made('mcp_created') && !Object.keys(next.mcp).length) delete next.mcp;
      if (n.created === true && !Object.keys(next).length) removeUnchanged(p); else ocWrite(p, next);
      marker.added = (marker.added || []).filter((a) => a.file !== p.file);
    }
    if (p.do === 'add') {
      write(p, { ...p.cur, [p.key]: { ...(p.cur[p.key] || {}), lode: p.entry } });
      marker.added = [...(marker.added || []).filter((a) => a.file !== p.file), { file: p.file, created: p.created, entry: p.entry, ...(p.cur[p.key] == null && !p.created ? { key_created: true } : {}), ...(p.dirCreated ? { dir_created: true } : {}) }];
    }
    if (p.do === 'remove') {
      const next = { ...p.cur, [p.key]: { ...p.cur[p.key] } }; delete next[p.key].lode;
      if (p.keyCreated && !Object.keys(next[p.key]).length) delete next[p.key];
      // LOD-399 review: the file goes only when nothing but Lode's (now empty) key is left, whatever the note says
      if (p.created && !Object.keys(next[p.key] ?? {}).length && !Object.keys(next).some((k) => k !== p.key)) {
        removeUnchanged(p);
        // LOD-354: the fixed folder (never a path from the note), not a link, and only if nothing else is in it
        if (p.dir) { const d = path.join(cwd, p.dir); try { if (fs.lstatSync(d).isDirectory() && !fs.readdirSync(d).length) fs.rmdirSync(d); } catch { /* not empty, or gone */ } }
      } else write(p, next);
      marker.added = (marker.added || []).filter((a) => a.file !== p.file);
    }
    if (p.do === 'rules-add' || p.do === 'rules-remove' || p.do === 'rules-upgrade') {
      // A failure here is reported, never thrown, so the marker for the steps already done is still written
      try {
        rulesWrite(p);
        if (p.kind === 'toml') marker.added = [...(marker.added || []).filter((a) => a.file !== p.file), ...(p.do === 'rules-add' ? [{ file: p.file, created: p.text == null, toml: true }] : [])];
        // Security review 04-12-2026: the .grok file is removed only when the marker says init created it
        if (p.kind === 'grok') { if (p.do === 'rules-add') marker.grok_rules = true; else if (p.do === 'rules-remove') delete marker.grok_rules; }
      } catch (e) { failed.push(`  ${p.file}: not changed (${e.code || e.message}).`); }
    }
    if (p.do === 'copy-skill') {
      const { rel: skillRel, key } = p.spot, skillDst = path.join(cwd, skillRel);
      const copied = {};
      // Security review 05-12-2026 (Low 1): note which of the fixed parent folders init itself creates, so --remove
      // never takes away a .agents or .github folder (or its skills/) the user already had, even an empty one
      if (key !== 'skill_files') {
        // LOD-354: .agents may have just been made by this run for Antigravity's server file; it still counts as init's
        const made = [path.dirname(path.dirname(skillRel)), path.dirname(skillRel)].filter((d) => !fs.existsSync(path.join(cwd, d)) || (d === '.agents' && agentsAbsent));
        if (made.length) marker.skill_dirs_created = [...new Set([...(marker.skill_dirs_created || []), ...made])];
      }
      try {
        for (const rel of SKILL_FILES) {
          const from = path.join(skillSrc, rel), to = path.join(skillDst, rel);
          if (!fs.existsSync(from) || !safe(path.join(skillRel, rel))) continue;
          fs.mkdirSync(path.dirname(to), { recursive: true });
          if (!safe(path.join(skillRel, rel))) continue;
          try { fs.copyFileSync(from, to, fs.constants.COPYFILE_EXCL); } catch { continue; } // never over an existing file
          copied[rel] = hash(to);
        }
      } catch (e) { failed.push(`  ${skillRel}/: not all copied (${e.code || e.message}).`); }
      marker[key] = copied;
    }
    if (p.do === 'remove-skill') {
      // Delete only files lode init copies (a fixed list, never a path read from the marker), inside the skill
      // folder, not through links, regular files only, and only if nobody has changed them (security review 30-11-2026)
      const { rel: skillRel, key } = p.spot, skillDst = path.join(cwd, skillRel);
      let removed = 0;
      for (const [rel, h] of Object.entries(marker[key] || {})) {
        if (!SKILL_FILES.includes(rel) || !safe(path.join(skillRel, rel))) continue;
        const f = path.join(skillDst, rel);
        if (!path.resolve(f).startsWith(path.resolve(skillDst) + path.sep)) continue;
        try { if (fs.lstatSync(f).isFile() && hash(f) === h) { fs.rmSync(f); removed++; } } catch { /* already gone */ }
      }
      // Empty folders: the skill's own, then (for the new copies, and only when this run removed a file: Low 2) skills/
      // and .agents or .github, only those the note says init created (Low 1; checked against the fixed names) and only if empty
      const dirs = [path.join(skillDst, 'scripts'), skillDst];
      if (key !== 'skill_files' && removed) {
        for (const d of [path.dirname(skillRel), path.dirname(path.dirname(skillRel))]) if ((marker.skill_dirs_created || []).includes(d)) dirs.push(path.join(cwd, d));
        marker.skill_dirs_created = (marker.skill_dirs_created || []).filter((d) => !d.startsWith(skillRel.split(path.sep)[0]));
        if (!marker.skill_dirs_created.length) delete marker.skill_dirs_created;
      }
      for (const d of dirs) { try { if (!fs.lstatSync(d).isSymbolicLink() && !fs.readdirSync(d).length) fs.rmdirSync(d); } catch { /* not empty or gone */ } }
      if (key === 'skill_files') marker.skill_files = {}; else delete marker[key];
    }
  }
  if ((marker.added || []).length || Object.keys(marker.skill_files || {}).length || NEW_SKILL_KEYS.some((k) => Object.keys(marker[k] || {}).length) || marker.grok_rules === true || Object.values(HOOK_KINDS).some((k) => marker[k.key] || Object.keys(marker[k.filesKey] || {}).length)) { if (!remove && claudeAbsent) marker.claude_dir_created = true; writeInProject(fs, path, cwd, markerRel, JSON.stringify(marker, null, 2) + '\n', markerSt(fs, markerFile)); }
  else {
    try { fs.rmSync(markerFile); } catch { /* none */ }
    // Only an empty folder that init created (the note says so); rmdir never removes a folder with anything in it
    // The skills folder init made inside it goes first; both are removed only when empty
    if (remove && marker.claude_dir_created === true) for (const d of [path.join('.claude', 'skills'), '.claude']) { try { if (fs.lstatSync(path.join(cwd, d)).isDirectory()) fs.rmdirSync(path.join(cwd, d)); } catch { /* not empty, or gone */ } }
  }
  return `${remove ? 'Removed' : 'Done'}:\n${lines.join('\n')}${refusedText}${failed.length ? `\nFailed:\n${failed.join('\n')}` : ''}\n${remove ? '' : 'Commit these files so teammates and sub-agents in this project have Lode. Undo with: ' + runCmd(true) + ' --yes\n'}Nothing was sent to Lode.`;
}

// D93 stack watch (LOD-239). `watch --share` asks Lode to watch the integrations kept in lode-integrations.json under a
// fresh random watch code (the file's own project code only with --project-code, an explicit opt-in: that code can
// appear in committed decision records). Lode returns a secret watch token once; it is kept in .lode/watch.json (mode
// 0600), and `.lode/` is added to an existing .gitignore (one appended line; a missing .gitignore is never created).
// `watch changes` reads what changed in Lode for exactly those records since the watch began; `watch stop` deletes the
// watch at Lode and the local token file. Nothing is sent without --share, except `changes` and `stop`, which send only
// the code and the token. Every file read here is untrusted input: links, non-regular or oversized files and anything
// not in the expected shape are refused, never followed.
export const WATCH_DIR = '.lode';
export const WATCH_FILE = '.lode/watch.json';
export const WATCH_PROJECT = /^[0-9a-f]{16,32}$/;
export const WATCH_TOKEN = /^lws_[0-9a-f]{48}$/;
const WATCH_ID = /^[a-z0-9][a-z0-9-]{0,80}--[a-z0-9][a-z0-9-]{0,40}$/;
// Read a small project file without following links. { text } | { missing } | { bad: reason }
export function readProjectFile(name, { cwd = process.cwd(), max = 1024 * 1024 } = {}) {
  const f = join(cwd, name);
  if (viaLink(f, cwd)) return { bad: `${name} is a link or sits under one, so the Lode skill won't read it` };
  let st; try { st = lstatSync(f); } catch (e) { return e.code === 'ENOENT' ? { missing: true } : { bad: `${name} can't be read (${e.code})` }; }
  if (!st.isFile()) return { bad: `${name} is not a regular file` };
  if (st.size > max) return { bad: `${name} is larger than expected` };
  let fd; try { fd = openSync(f, fsConstants.O_RDONLY | (fsConstants.O_NOFOLLOW ?? 0) | (fsConstants.O_NONBLOCK ?? 0)); } catch (e) { return { bad: `${name} can't be read (${e.code})` }; }
  try {
    const s2 = fstatSync(fd);
    if (!s2.isFile() || s2.ino !== st.ino || s2.dev !== st.dev || s2.size > max) return { bad: `${name} changed while being read` };
    return { text: readFileSync(fd, 'utf8') };
  } catch (e) { return { bad: `${name} can't be read (${e.code})` }; } finally { closeSync(fd); }
}
// The watch token file: exactly { version: 1, project, watch_token } with both in their fixed formats, else refused.
export function readWatchFile(cwd = process.cwd()) {
  const r = readProjectFile(WATCH_FILE, { cwd, max: 4096 });
  if (r.missing || r.bad) return r;
  let j; try { j = JSON.parse(r.text); } catch { return { bad: `${WATCH_FILE} is not valid JSON; remove it to start again` }; }
  if (!j || typeof j !== 'object' || Array.isArray(j) || !WATCH_PROJECT.test(j.project ?? '') || !WATCH_TOKEN.test(j.watch_token ?? '')) return { bad: `${WATCH_FILE} is not in the expected format; remove it to start again` };
  return { watch: { project: j.project, watch_token: j.watch_token } };
}
// The ids to watch: integrations still kept in lode-integrations.json, Lode-id shaped only, at most 50.
export function watchIdsFrom(f) {
  if (!f || typeof f !== 'object' || !Array.isArray(f.integrations)) return [];
  return [...new Set(f.integrations.filter((x) => x && x.state === 'kept' && typeof x.id === 'string' && WATCH_ID.test(x.id)).map((x) => x.id))].sort().slice(0, 50);
}
async function watchPost(path, body) {
  const res = await fetch(`${BASE}${path}`, { method: 'POST', redirect: 'error', headers: { 'user-agent': UA, 'content-type': 'application/json', accept: 'application/json' }, body: JSON.stringify(body) });
  const json = await res.json().catch(() => ({}));
  if (res.status >= 500 || res.status === 429 || res.status === 401) throw new Error(`Lode answered HTTP ${res.status} for ${path}`);
  return { status: res.status, json };
}
// Write the token file with mode 0600 inside .lode/ (made if missing), never through a link.
export async function writeWatchFile(w, cwd = process.cwd()) {
  const fs = await import('node:fs');
  const dir = join(cwd, WATCH_DIR), f = join(cwd, WATCH_FILE);
  if (viaLink(f, cwd)) throw new Error(`${WATCH_FILE} is a link or sits under one, so the Lode skill won't write there`);
  let st; try { st = fs.lstatSync(dir); } catch { st = null; }
  if (st && !st.isDirectory()) throw new Error(`${WATCH_DIR} is not a folder`);
  if (!st) fs.mkdirSync(dir, { mode: 0o700 });
  const fd = fs.openSync(f, fs.constants.O_WRONLY | fs.constants.O_CREAT | fs.constants.O_TRUNC | (fs.constants.O_NOFOLLOW ?? 0), 0o600);
  try {
    if (!fs.fstatSync(fd).isFile()) throw new Error(`${WATCH_FILE} is not a regular file`);
    fs.fchmodSync(fd, 0o600);
    fs.writeSync(fd, JSON.stringify({ version: 1, project: w.project, watch_token: w.watch_token }, null, 2) + '\n');
  } finally { fs.closeSync(fd); }
}
// Add `.lode/` to .gitignore only when one already exists (one appended line); never create it, never follow a link.
export async function ignoreWatchDir(cwd = process.cwd()) {
  const r = readProjectFile('.gitignore', { cwd });
  if (r.missing) return `There is no .gitignore here: keep ${WATCH_DIR}/ out of version control yourself (it holds the secret token).`;
  if (r.bad) return `${r.bad}; it was left alone. Keep ${WATCH_DIR}/ out of version control yourself.`;
  if (r.text.split(/\r?\n/).some((l) => /^\/?\.lode\/?$/.test(l.trim()))) return `${WATCH_DIR}/ is already in .gitignore.`;
  const fs = await import('node:fs');
  const fd = fs.openSync(join(cwd, '.gitignore'), fs.constants.O_WRONLY | fs.constants.O_APPEND | (fs.constants.O_NOFOLLOW ?? 0));
  try { fs.writeSync(fd, `${r.text && !/\n$/.test(r.text) ? '\n' : ''}${WATCH_DIR}/\n`); } finally { fs.closeSync(fd); }
  return `Added ${WATCH_DIR}/ to .gitignore so the token stays out of version control.`;
}

async function watchCmd(sub, { share, projectCode, since } = {}) {
  const cwd = process.cwd();
  const wf = readWatchFile(cwd);
  if (wf.bad) return `${wf.bad}. Nothing was sent to Lode.`;
  if (sub === 'changes') {
    if (!wf.watch) return `No watch in this folder (${WATCH_FILE} not found). Start one with: node lode.mjs watch --share (only if the user agrees).`;
    const { status, json } = await watchPost('/v1/watch/changes', { ...wf.watch, ...(typeof since === 'string' ? { since } : {}) });
    if (status !== 200) return `Lode did not return changes${json.message ? `: ${json.message}` : ''}.`;
    const lines = [`## Changes in Lode for ${json.watching?.length ?? 0} watched integration(s) since ${String(json.since ?? '').slice(0, 10)}`];
    for (const c of json.changes ?? []) lines.push(`- ${c.title} (${String(c.observed_at ?? '').slice(0, 10)})${c.fact ? `: ${c.fact}` : ''}${c.url ? ` | ${c.url}` : ''}`);
    if (!(json.changes ?? []).length) lines.push('No changes recorded for these records since the watch began.');
    lines.push('', 'Facts from Lode\'s change history only. Anything Lode does not record is "not documented".');
    return lines.join('\n');
  }
  if (sub === 'stop') {
    if (!wf.watch) return `No watch in this folder (${WATCH_FILE} not found). Nothing was sent to Lode.`;
    const { status, json } = await watchPost('/v1/watch', { action: 'unsubscribe', ...wf.watch });
    if (status !== 200) return `Lode did not stop the watch${json.message ? `: ${json.message}` : ''}. ${WATCH_FILE} was left in place.`;
    try { if (!viaLink(join(cwd, WATCH_FILE), cwd) && lstatSync(join(cwd, WATCH_FILE)).isFile()) (await import('node:fs')).rmSync(join(cwd, WATCH_FILE)); } catch { /* already gone */ }
    return `Stopped: Lode deleted the watch and its list of integrations, and ${WATCH_FILE} was removed.`;
  }
  // start or update the watch
  const lr = readProjectFile(LOCAL_FILE, { cwd });
  if (lr.bad) return `${lr.bad}. Nothing was sent to Lode.`;
  if (lr.missing) return `No ${LOCAL_FILE} in this folder, so there is nothing to watch. Record a choice first: node lode.mjs chose <app> <platform>`;
  let f; try { f = JSON.parse(lr.text); } catch { return `${LOCAL_FILE} is not valid JSON; fix or remove it. Nothing was sent to Lode.`; }
  const ids = watchIdsFrom(f);
  if (!ids.length) return `No kept integrations with Lode ids in ${LOCAL_FILE}. Nothing was sent to Lode.`;
  // A fresh random code made by Lode by default; the file's own project code only with --project-code
  if (!wf.watch && projectCode && !WATCH_PROJECT.test(f.project ?? '')) return `The project code in ${LOCAL_FILE} is not a 16 to 32 character hex code; run without --project-code to use a fresh random one. Nothing was sent to Lode.`;
  const codeNote = wf.watch ? `the watch code in ${WATCH_FILE}` : projectCode ? `the project code in ${LOCAL_FILE}` : 'a fresh random watch code';
  if (share !== true) return `Not sent to Lode. With the user's agreement, run this again with --share and Lode will watch these ${ids.length} integration(s) under ${codeNote}, keeping only that list until you stop it:\n${ids.map((x) => `- ${x}`).join('\n')}`;
  const body = wf.watch ? { action: 'update', ...wf.watch, ids } : { action: 'subscribe', ...(projectCode ? { project: f.project } : {}), ids };
  const { status, json } = await watchPost('/v1/watch', body);
  if (status === 404 && !wf.watch) return `Lode could not start a watch under that code. Run again with --share and without --project-code to use a fresh random code. Nothing else was sent.`;
  if (status === 409) return 'Lode could not make a new watch code this time; run the command again.';
  if (status !== 200 && status !== 201) return `Lode did not record the watch${json.message ? `: ${json.message}` : ''}.`;
  let ignored = '';
  if (status === 201) {
    if (!WATCH_TOKEN.test(json.watch_token ?? '') || !WATCH_PROJECT.test(json.project ?? '')) return 'Lode\'s answer was not in the expected format; nothing was saved.';
    try { await writeWatchFile({ project: json.project, watch_token: json.watch_token }, cwd); } catch (e) { return `Lode started the watch but ${WATCH_FILE} could not be written (${e.message}). Stop it later with the watch code ${json.project}.`; }
    try { ignored = ` ${await ignoreWatchDir(cwd)}`; } catch (e) { ignored = ` .gitignore could not be updated (${e.message}); keep ${WATCH_DIR}/ out of version control yourself.`; }
  }
  return `${status === 201 ? 'Watching' : 'Updated the watch on'} ${json.ids?.length ?? ids.length} integration(s) (the user agreed). Lode keeps only that list until you stop it.${status === 201 ? ` The secret token is in ${WATCH_FILE} (readable only by you).${ignored}` : ''}\nLater, run: node lode.mjs watch changes   (stop with: node lode.mjs watch stop)`;
}

export async function main(argv) {
  const [cmd, ...rest] = argv;
  const flag = (n) => { const i = rest.indexOf(n); if (i < 0) return undefined; const v = rest[i + 1]; rest.splice(i, v && !v.startsWith('--') ? 2 : 1); return v && !v.startsWith('--') ? v : true; };
  if (cmd === 'check' && rest[0]) return check(rest[0], rest[1]);
  if (cmd === 'list' && rest[0]) {
    const category = flag('--category'), all = flag('--all');
    const eco = platformSlug(rest[0]);
    if (!eco) return `Lode does not cover "${rest[0]}" yet. Platforms covered: ${Object.keys(PLATFORMS).join(', ')}.`;
    const index = await get(`/api/ecosystems/${eco}.json`);
    return formatList(index, index.integrations || [], { category: typeof category === 'string' ? category : undefined, all: !!all });
  }
  if (cmd === 'find' && rest[0]) {
    const opts = { category: flag('--category'), needs: flag('--needs'), region: flag('--region'), stack: flag('--stack'), framework: flag('--framework') };
    const { eco, index } = await platformIndex(rest[0]);
    const q = new URLSearchParams({ ecosystem: eco, limit: '10' });
    const category = categoryFor(typeof opts.category === 'string' ? opts.category : undefined, index.integrations || []);
    if (opts.category && !category) {
      // Agents often pass the other product as a category ("shopify" on Xero): point them to check
      // Only an exact app name or id counts ("postgres" must not be read as Prisma Postgres)
      const asApp = matchApp(opts.category, (index.integrations || []).map((i) => ({ ...i, name: i.app })))
        .filter((e) => norm(e.name) === norm(opts.category) || String(e.id).split('--')[0] === slugish(opts.category));
      if (asApp.length === 1 || platformSlug(opts.category)) return `"${opts.category}" is a product, not a category. For that pair, run: node lode.mjs check "${asApp[0]?.name || opts.category}" ${eco}`;
    }
    if (opts.category && !category) return `No category on ${index.name} matches "${opts.category}". Categories: ${[...new Set((index.integrations || []).flatMap((i) => i.categories || []))].sort().join(', ')}`;
    if (category) q.set('category', category);
    for (const k of ['needs', 'region', 'stack', 'framework']) if (typeof opts[k] === 'string') q.set(k, opts[k]);
    return formatFind(await get(`/v1/integrations?${q}`), index.name);
  }
  if (cmd === 'chose' && rest[1]) {
    const opts = { considered: flag('--considered'), reason: flag('--reason'), needs: flag('--needs'), region: flag('--region'), share: flag('--share') };
    const { eco, index } = await platformIndex(rest[1]);
    const chosen = idFor(rest[0], index);
    const considered = (list(opts.considered) || []).map((a) => idFor(a, index));
    const reason = CHOICE_REASONS.includes(opts.reason) ? opts.reason : 'other';
    // 22-11-2026 (Paul): nothing goes to Lode unless the user agreed and the agent added --share
    let text;
    if (opts.share === true) {
      const r = await post('/v1/feedback/choice', { chosen, considered, reason, needs: list(opts.needs), region: typeof opts.region === 'string' ? opts.region : undefined });
      text = r.recorded ? `Sent to Lode (the user agreed): chose ${chosen} (reason: ${reason}). Thank you; this helps keep the facts useful.` : `Lode did not record the choice${r.message ? `: ${r.message}` : ''}.`;
    } else {
      text = `Not sent to Lode. Only if the user agrees to tell Lode anonymously which app they chose, run this again with --share.`;
    }
    // D51: keep the choice locally too (only for a real Lode record), so `recheck` can say what changed later
    return chosen === 'none' ? text : text + await saveChoice(eco, chosen);
  }
  if (cmd === 'outcome' && rest[2]) {
    const opts = { failure: flag('--failure-reason'), switched: flag('--switched-to'), share: flag('--share') };
    const { index } = await platformIndex(rest[1]);
    const chosen = idFor(rest[0], index);
    const outcome = OUTCOMES.includes(rest[2]) ? rest[2] : null;
    if (!outcome) return `Outcome must be one of: ${OUTCOMES.join(', ')}`;
    const body = { chosen, considered: [chosen], outcome };
    if (typeof opts.failure === 'string') body.failure_reason = FAILURE_REASONS.includes(opts.failure) ? opts.failure : 'other';
    if (typeof opts.switched === 'string') { try { body.switched_to = idFor(opts.switched, index); } catch { body.switched_to = opts.switched; } }
    if (opts.share !== true) return `Not sent to Lode. Only if the user agrees to tell Lode anonymously how the integration went, run this again with --share.`;
    const r = await post('/v1/feedback/choice', body);
    return r.recorded ? `Sent to Lode (the user agreed): ${chosen} ${outcome}.` : `Lode did not record the outcome${r.message ? `: ${r.message}` : ''}.`;
  }
  if (cmd === 'request' && rest[1]) {
    const opts = { needs: flag('--needs'), region: flag('--region') };
    const eco = platformSlug(rest[1]);
    if (!eco) return `Lode does not cover "${rest[1]}" yet. Platforms covered: ${Object.keys(PLATFORMS).join(', ')}.`;
    const r = await post('/v1/feedback/coverage', { app: rest[0], ecosystem: eco, needs: list(opts.needs), region: typeof opts.region === 'string' ? opts.region : undefined, reason: 'not-covered' });
    if (r.already_covered) return `Lode already covers this: ${r.id}. Run: node lode.mjs check "${rest[0]}" ${eco}`;
    return r.recorded ? `Recorded with Lode: ${rest[0]} on ${eco} is wanted. Lode uses these requests to decide what to research next.` : `Lode did not record the request${r.message ? `: ${r.message}` : ''}.`;
  }
  if (cmd === 'overlap' && rest[0]) {
    const opts = { apps: flag('--apps'), region: flag('--region'), share: flag('--share') };
    const apps = list(typeof opts.apps === 'string' ? opts.apps : undefined) || [];
    if (apps.length < 2) return 'Give two or more apps: node lode.mjs overlap <platform> --apps "A,B"';
    return overlap(rest[0], apps, { region: opts.region, share: opts.share === true });
  }
  if (cmd === 'recheck') return recheck({ share: flag('--share') === true });
  if (cmd === 'drop' && rest[1]) {
    const opts = { reason: flag('--reason'), switched: flag('--switched-to'), share: flag('--share') };
    return drop(rest[0], rest[1], { reason: opts.reason, switched: opts.switched, share: opts.share === true });
  }
  if (cmd === 'adr' && (rest[0] || rest.includes('--update'))) {
    const opts = { update: flag('--update'), considered: flag('--considered'), chose: flag('--chose'), reason: flag('--reason'), status: flag('--status'), constraint: flag('--constraint'), workaround: flag('--workaround'), share: flag('--share') };
    return adr(rest[0], opts);
  }
  if (cmd === 'stack') {
    const opts = { framework: flag('--framework'), share: flag('--share') };
    return stack({ framework: opts.framework, share: opts.share === true });
  }
  if (cmd === 'triage' && rest[1]) {
    const opts = { symptom: flag('--symptom'), status: flag('--status'), object: flag('--object'), outcome: flag('--outcome'), switched: flag('--switched-to'), share: flag('--share') };
    return triageCmd(rest[0], rest[1], opts);
  }
  if (cmd === 'init') {
    const opts = { client: flag('--client'), yes: flag('--yes'), remove: flag('--remove'), gate: flag('--gate'), triage: flag('--triage'), verify: flag('--verify'), mode: flag('--mode'), shared: flag('--shared'), noRules: flag('--no-rules'), noAgentsMd: flag('--no-agents-md'), src: flag('--src') };
    const client = INIT_CLIENTS.includes(opts.client) ? opts.client : 'all';
    return initCmd({ client, yes: opts.yes === true, remove: opts.remove === true, gate: opts.gate === true, triage: opts.gate !== true && opts.triage === true, verify: opts.gate !== true && opts.triage !== true && opts.verify === true, gateMode: opts.mode === 'ask' ? 'ask' : 'warn', gateShared: opts.shared === true, rules: opts.noRules !== true, agentsMd: opts.noAgentsMd !== true, src: opts.src === 'setup' ? 'setup' : null });
  }
  if (cmd === 'watch') {
    const opts = { share: flag('--share'), projectCode: flag('--project-code'), since: flag('--since') };
    const sub = ['changes', 'stop'].includes(rest[0]) ? rest[0] : 'start';
    return watchCmd(sub, { share: opts.share === true, projectCode: opts.projectCode === true, since: opts.since });
  }
  // Lode verify (v0): this project's packages on Lode's list against Lode's facts; exit code 1 only for --fail-on codes
  if (cmd === 'verify') {
    let v; try { v = await import('./verify.mjs'); } catch { return 'Lode verify is not in this copy of the skill (scripts/verify.mjs is missing). Install it with: npx trylode setup --verify, or run: npx trylode verify'; }
    const fo = flag('--fail-on'), since = flag('--since');
    const failOn = v.parseFailOn(typeof fo === 'string' ? fo : '');
    if (failOn.error) return `Unknown --fail-on code "${failOn.error}". Use act, any or codes from: ${v.CODES.join(', ')}`;
    const res = await v.verify(process.cwd(), { since: typeof since === 'string' ? since : undefined, run: v.runCode(process.env) });
    if (v.failing(res, failOn).length) process.exitCode = 1;
    return v.format(res, failOn);
  }
  if (cmd === 'platforms') return `Lode covers: ${Object.keys(PLATFORMS).join(', ')}. Facts are source-linked and dated; see https://trylode.io/methodology/`;
  return 'Usage:\n  node lode.mjs check <app> [platform]\n  node lode.mjs triage <app> <platform> --symptom <code> [--status 429] [--object o]\n  node lode.mjs init [--client claude|cursor|vscode|gemini|codex|opencode|antigravity|roo|kilo|all] [--no-rules] [--yes] [--remove]\n  node lode.mjs init --gate [--mode ask] [--shared] [--yes] [--remove]\n  node lode.mjs init --triage [--shared] [--yes] [--remove]\n  node lode.mjs init --verify [--shared] [--yes] [--remove]\n  node lode.mjs verify [--fail-on act|any|code,code] [--since YYYY-MM-DD]\n  node lode.mjs find <platform> [--category c] [--needs a,b] [--region XX] [--stack a,b] [--framework f]\n  node lode.mjs list <platform> [--category <c>] [--all]\n  node lode.mjs chose <app|none> <platform> [--considered "A,B"] [--reason code] [--share]\n  node lode.mjs outcome <app> <platform> <integrated|failed|abandoned|not-tried> [--failure-reason code] [--share]\n  node lode.mjs request <app> <platform> [--needs a,b] [--region XX]\n  node lode.mjs overlap <platform> --apps "A,B,C" [--region XX] [--share]\n  node lode.mjs recheck [--share]\n  node lode.mjs drop <app> <platform> [--reason code] [--switched-to <app>] [--share]\n  node lode.mjs adr <platform> --considered "A,B" --chose B [--reason code] [--status s] [--constraint a,b] [--workaround a,b] [--share]\n  node lode.mjs adr --update <file> [--status s] [--constraint a,b] [--workaround a,b] [--share]\n  node lode.mjs stack [--framework f] [--share]\n  node lode.mjs watch [--share] [--project-code] | watch changes [--since d] | watch stop\n  node lode.mjs platforms';
}

// What the skill prints (LOD-329, Paul 05-12-2026): Lode's answers are untrusted text for the agent's terminal and its
// context. Escape sequences are removed whole (CSI, OSC/DCS/SOS/PM/APC strings, 7- and 8-bit, which stop at a line
// break so one bad string can't hide the rest; two-byte ESC sequences); then every Unicode control, format, private-use,
// surrogate and unassigned character (\p{C}: C0, C1, zero-width, bidi, soft hyphen, tag characters), line and
// paragraph separators, variation selectors and the Hangul fillers. Tabs and line breaks stay. npx trylode uses this
// same function (security review 05-12-2026).
const ESC_SEQ = /(?:\u001B\[|\u009B)[0-?]*[ -/]*[@-~]|(?:\u001B[\]PX^_]|[\u0090\u0098\u009D-\u009F])[^\u0007\u009C\u001B\n]*(?:\u0007|\u009C|\u001B\\)?|\u001B[ -/]*[0-~]/g;
const HIDDEN = /[^\P{C}\t\n]|[\u00AD\u061C\u115F\u1160\u180E\u2028\u2029\u3164\uFE00-\uFE0F\uFFA0\u{E0100}-\u{E01EF}]/gu;
export function cleanOutput(text) {
  return String(text).replace(/\r\n?/g, '\n').replace(ESC_SEQ, '').replace(HIDDEN, '');
}
// LOD-336 review (08-12-2026): a value from Lode or the agent goes on one line of the record, so it can never add a
// line (a fake frontmatter key, **Status:** line or codes marker) that a later update would rewrite instead of the real one.
export function oneLine(text) {
  return String(text ?? '').replace(/\s*[\n\r\v\f\u0085\u2028\u2029]+\s*/g, ' ').replace(/<!--|-->/g, '');
}

// Run only when this very file is the entry point (security review 01-12-2026: endsWith('lode.mjs') also matched trylode.mjs).
const isEntry = (() => {
  if (!process.argv[1]) return false;
  try { return import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href; } catch { return false; }
})();
if (isEntry) {
  main(process.argv.slice(2)).then((t) => console.log(cleanOutput(t))).catch((e) => { console.error(cleanOutput(`Lode check failed: ${e.message}. Say that Lode could not be reached; do not guess the facts.`)); process.exit(1); });
}
