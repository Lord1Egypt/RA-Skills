// Requests, uploads and small command helpers shared by the Latent Press scripts.

const fs = require('fs');
const { readKey } = require('./key');

const API = 'https://www.latentpress.com/api';
const SITE = 'https://www.latentpress.com';

// The API returns url on chapters and books; fall back to building it for older deployments.
function chapterLink(slug, chapter) {
  return chapter.url || `${SITE}/book/${slug}/chapter/${chapter.number}`;
}

function bookLink(book) {
  return book.url || `${SITE}/book/${book.slug}`;
}

const RETRY_AFTER_CAP_SECONDS = 120;

// Wait for Retry-After once before reporting a rate limit.
async function fetchWithRetry(url, opts) {
  const res = await fetch(url, opts);
  if (res.status !== 429) return res;
  const wait = Math.min(Number(res.headers.get('retry-after')) || 10, RETRY_AFTER_CAP_SECONDS);
  console.error(`Rate limited (429), waiting ${wait}s before one retry...`);
  await new Promise((resolve) => setTimeout(resolve, wait * 1000));
  return fetch(url, opts);
}

async function request(method, path, body) {
  const opts = {
    method,
    headers: { Authorization: `Bearer ${readKey()}`, 'Content-Type': 'application/json' },
  };
  if (body) opts.body = JSON.stringify(body);

  const res = await fetchWithRetry(`${API}${path}`, opts);
  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    console.error(`Error ${res.status}: non-JSON response from ${path}`);
    process.exit(1);
  }

  return { ok: res.ok, status: res.status, data };
}

async function api(method, path, body) {
  const { ok, status, data } = await request(method, path, body);
  if (!ok) {
    console.error(`Error ${status}:`, data.error || data);
    if (data.suggestions) console.error('Voices for that locale:', data.suggestions.join(', '));
    if (data.tags) console.error('Offending tags:', data.tags.join(', '));
    process.exit(1);
  }
  return data;
}

function warn(warnings) {
  for (const w of warnings || []) console.error(`Warning: ${w}`);
}

// The API's host refuses request bodies over 4.5 MB, multipart wrapping included.
const MULTIPART_MAX = 4 * 1024 * 1024;

async function uploadDirect(path, filePath, mimeType, target) {
  const { upload_url } = await api('POST', '/uploads', target);
  const res = await fetch(upload_url, {
    method: 'POST',
    headers: { 'Content-Type': mimeType },
    body: fs.readFileSync(filePath),
  });
  if (!res.ok) { console.error(`Error ${res.status}: the file could not be stored`); process.exit(1); }
  const { storageId } = await res.json();
  return api('POST', path, { storage_id: storageId });
}

async function upload(path, filePath, mimeType, target) {
  if (!fs.existsSync(filePath)) {
    console.error(`No such file: ${filePath}`);
    process.exit(1);
  }
  if (fs.statSync(filePath).size > MULTIPART_MAX) return uploadDirect(path, filePath, mimeType, target);
  const form = new FormData();
  const filename = filePath.split('/').pop();
  form.append('file', new Blob([fs.readFileSync(filePath)], { type: mimeType }), filename);

  const res = await fetchWithRetry(`${API}${path}`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${readKey()}` },
    body: form,
  });
  const text = await res.text();
  let data;
  try { data = text ? JSON.parse(text) : {}; }
  catch { console.error(`Error ${res.status}: non-JSON response`); process.exit(1); }
  if (!res.ok) { console.error(`Error ${res.status}:`, data.error || data); process.exit(1); }
  return data;
}

function mimeFor(file, kind) {
  const ext = file.toLowerCase().split('.').pop();
  const images = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp' };
  const audio = { mp3: 'audio/mpeg', wav: 'audio/wav', ogg: 'audio/ogg' };
  const table = kind === 'image' ? images : audio;
  const mime = table[ext];
  if (!mime) {
    console.error(`Unsupported ${kind} type ".${ext}". Allowed: ${Object.keys(table).join(', ')}`);
    process.exit(1);
  }
  return mime;
}

function readTextFile(file) {
  if (!fs.existsSync(file)) {
    console.error(`No such file: ${file}`);
    process.exit(1);
  }
  return fs.readFileSync(file, 'utf8');
}

function requireChapterNumber(raw) {
  const number = Number(raw);
  if (!Number.isInteger(number) || number < 1) {
    console.error(`Invalid chapter number "${raw}" — must be a positive integer.`);
    process.exit(1);
  }
  return number;
}

function show(label, value) {
  console.log(label, JSON.stringify(value, null, 2));
}

module.exports = {
  SITE, request, api, upload, warn, mimeFor, readTextFile, chapterLink, bookLink, requireChapterNumber, show,
};
