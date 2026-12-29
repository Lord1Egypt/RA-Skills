#!/usr/bin/env node
'use strict';
// ima knowledge-base "duplicate entry finder" script (OpenAPI, read-only - deletes nothing).
// Usage: node find_duplicates.cjs <knowledge_base_id> [--folder <folder_id>]
//   Without --folder, walks the whole KB (root + every subfolder).
// Output (stdout, JSON): { kb_id, scanned, groups: [{ norm_title, items: [{media_id,title,media_type,parent,updated}] }] }
// Only groups with >= 2 items sharing a normalized title are emitted.
//
// Credentials: ~/.config/ima/{client_id,api_key} (OpenAPI). Deletion itself runs via
// del_knowledge.cjs (Cookie channel); media_id shapes are identical across channels
// (verified 2026-12-29: OpenAPI-listed media_ids work with connector move and cgi-bin del).
//
// Normalization (norm_title): strip extension -> strip whitespace -> strip trailing
// (1)/(1)/-copy/copy-like suffixes. This is a "suspected duplicate" prefilter only;
// same title with different content (different editions etc.) is left to the user.
// Deletion always happens after explicit user confirmation.

const fs = require('fs');
const os = require('os');
const path = require('path');

const CFG_DIR = path.join(os.homedir(), '.config/ima');
const LIST_ENDPOINT = 'https://ima.qq.com/openapi/wiki/v1/get_knowledge_list';
const EXT_RE = /\.(pdf|docx?|pptx?|xlsx?|md|txt|png|jpe?g|wav|mp3|m4a|html?)$/i;
const TAIL_NOISE_RE = new RegExp('[(\uFF08]\\s*\\d+\\s*[)\uFF09]\\s*$|[-\uFF0D\u2013]\\s*\u526F\u672C\\s*$|\\bcopy\\s*\\d*$', 'i');

function creds() {
  return {
    client: fs.readFileSync(path.join(CFG_DIR, 'client_id'), 'utf8').trim(),
    key: fs.readFileSync(path.join(CFG_DIR, 'api_key'), 'utf8').trim(),
  };
}

async function call(client, key, body) {
  // Verified 2026-12-29: the OpenAPI enforces a sliding-window rate limit; rapid paging
  // returns 200001 "rate limit exceeded". Countermeasure: ~1.5s delay per page and a
  // 45s backoff on 200001 (up to 5 retries).
  let delayMs = 1500, backoff = 45000;
  for (let attempt = 0; attempt <= 5; attempt++) {
    if (attempt > 0) await new Promise(r => setTimeout(r, backoff)), backoff *= 2;
    await new Promise(r => setTimeout(r, delayMs));
    const r = await fetch(LIST_ENDPOINT, {
      method: 'POST',
      headers: { 'ima-openapi-clientid': client, 'ima-openapi-apikey': key, 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const j = await r.json();
    if (j.code === 200001) { delayMs = 0; process.stderr.write('throttled, backoff 45s\n'); continue; }
    if (j.code !== 0) throw new Error(`OpenAPI ${j.code} ${j.msg}`);
    return j.data || {};
  }
  throw new Error('OpenAPI 200001 rate limit: still throttled after 5 backoffs - rerun later');
}

function normTitle(t) {
  let s = (t || '').trim();
  s = s.replace(EXT_RE, '');
  s = s.replace(/[\s\u3000]+/g, '');
  // Strip trailing noise ((1), -copy, edition markers), up to 3 layers
  for (let i = 0; i < 3; i++) {
    const before = s;
    s = s.replace(TAIL_NOISE_RE, '').replace(new RegExp('\u8D85\u6E05\u4E66\u7B7E\u7248$'), '');
    if (s === before) break;
  }
  return s || (t || '').trim();
}

function pickFields(it) {
  const ts = it.update_time || it.updateTime || it.update_ts || it.create_time || it.create_time || '';
  return {
    media_id: it.media_id,
    title: it.title || '',
    media_type: it.media_type,
    parent: it.parent_folder_id || '',
    updated: ts ? String(ts) : '',
  };
}

async function walk(client, key, kbId, folderId, visited, items) {
  if (visited.has(folderId)) return;
  visited.add(folderId);
  let cursor = '';
  while (true) {
    const body = { knowledge_base_id: kbId, cursor, limit: 50 };
    if (folderId && folderId !== kbId) body.folder_id = folderId;
    const d = await call(client, key, body);
    for (const it of d.knowledge_list || []) {
      const f = it.folder_info || {};
      if (it.media_type === 99 && (f.folder_id || it.media_id)) {
        await walk(client, key, kbId, f.folder_id || it.media_id, visited, items);
      } else {
        items.push(pickFields(it));
      }
    }
    if (d.is_end || !d.next_cursor) break;
    cursor = d.next_cursor;
  }
}

async function main() {
  const args = process.argv.slice(2);
  const kbId = args[0];
  if (!kbId) {
    console.error('Usage: node find_duplicates.cjs <knowledge_base_id> [--folder <folder_id>]');
    process.exit(1);
  }
  let folder = kbId;
  for (let i = 1; i < args.length; i++) {
    if (args[i] === '--folder') folder = args[++i];
  }
  const { client, key } = creds();
  const items = [];
  await walk(client, key, kbId, folder, new Set(), items);

  const groups = new Map();
  for (const it of items) {
    const n = normTitle(it.title);
    if (!n) continue;
    if (!groups.has(n)) groups.set(n, []);
    groups.get(n).push(it);
  }

  // ---- Tiering (designed 2026-12-29 on real data: 3485 items, 209 raw groups) ----
  // Tier AUTO-1 "exact dup in same folder": same raw title + same folder + same type.
  //   Two files cannot coexist with identical names in one folder unless they are
  //   duplicate saves. Keeper = any one copy; the rest are delete candidates.
  //   (No timestamp available from OpenAPI; for identical files "latest" is moot.)
  // Tier AUTO-2 "root copy": same raw title + same type, one copy at KB root and
  //   another inside a folder. Policy: keep the filed (foldered) copy, delete the
  //   loose root copy - matches the user's folder-organizing workflow.
  // Tier REVIEW: other cross-folder same-type matches. Reported as a count plus an
  //   optional full list file; never auto-deleted (keeper folder is ambiguous).
  // Tier SILENT: same-folder variants with different raw titles (e.g. template
  //   numbering "contract(3)" vs "(4)") and cross-type matches. Counted, not listed.
  const auto_exact = [];   // {title,parent,type,keeper,delete[]}
  const auto_root = [];    // {title,type,keeper,delete[]}
  const review = [];       // {norm_title, folders:[...], items:[...]}
  let silentCount = 0;
  const consumed = new Set();

  for (const [norm, arr] of groups.entries()) {
    // cluster by (raw title, parent, type)
    const clusters = new Map();
    for (const it of arr) {
      const k = `${it.title}\u0000${it.parent}\u0000${it.media_type}`;
      if (!clusters.has(k)) clusters.set(k, []);
      clusters.get(k).push(it);
    }
    for (const [, cArr] of clusters.entries()) {
      if (cArr.length >= 2) {
        auto_exact.push({
          title: cArr[0].title, parent: cArr[0].parent, media_type: cArr[0].media_type,
          keeper: cArr[0], delete: cArr.slice(1),
        });
        for (const it of cArr) consumed.add(it.media_id);
      }
    }
  }
  for (const [norm, arr] of groups.entries()) {
    const rest = arr.filter((it) => !consumed.has(it.media_id));
    if (rest.length < 2) continue;
    const byTT = new Map();
    for (const it of rest) {
      const k = `${it.title}\u0000${it.media_type}`;
      if (!byTT.has(k)) byTT.set(k, []);
      byTT.get(k).push(it);
    }
    for (const [, tArr] of byTT.entries()) {
      if (tArr.length < 2) continue;
      const parents = [...new Set(tArr.map((i) => i.parent))];
      if (parents.includes(kbId) && parents.length > 1) {
        const filed = tArr.filter((i) => i.parent !== kbId);
        const rootCopies = tArr.filter((i) => i.parent === kbId);
        auto_root.push({
          title: tArr[0].title, media_type: tArr[0].media_type,
          keeper: filed[0], delete: rootCopies,
        });
        for (const it of tArr) consumed.add(it.media_id);
      }
    }
  }
  for (const [norm, arr] of groups.entries()) {
    const rest = arr.filter((it) => !consumed.has(it.media_id));
    if (rest.length < 2) continue;
    const types = new Set(rest.map((i) => i.media_type));
    if (types.size > 1) { silentCount++; continue; }   // cross-type: legitimate storage
    const parents = new Set(rest.map((i) => i.parent));
    if (parents.size === 1) { silentCount++; continue; } // same-folder variants: template numbering etc.
    review.push({ norm_title: norm, folders: [...parents], count: rest.length, items: rest });
    silentCount += 0;
  }

  const deleteList = [];
  for (const c of auto_exact) for (const d of c.delete) deleteList.push(d);
  for (const c of auto_root) for (const d of c.delete) deleteList.push(d);

  process.stderr.write(
    `scanned=${items.length} raw_groups=${groups.size} ` +
    `auto_exact=${auto_exact.length} auto_root=${auto_root.length} ` +
    `review=${review.length} silent=${silentCount} delete_candidates=${deleteList.length}\n`);
  console.log(JSON.stringify({
    kb_id: kbId, scanned: items.length,
    tiers: {
      auto_exact, auto_root, review, silent_count: silentCount,
    },
    delete_candidates: deleteList,   // batch-delete after ONE user confirmation
  }, null, 2));
}

main().catch((e) => { console.error(e.message); process.exit(1); });
