#!/usr/bin/env node
/**
 * Smart Web Scraping — Extract structured data from websites
 * 
 * Modes:
 *   --extract <url>                      → Extract structured data from page
 *   --extract --table <url>              → Extract tables from page
 *   --extract --list <url>               → Extract lists from page
 *   --extract --price <url>              → Extract prices from page
 *   --extract --article <url>            → Extract article content
 *   --extract --all <url>                → Extract everything
 *   --parse <html>                       → Parse raw HTML
 *   --status                             → Scraping status
 */

const fs = require('fs');
const path = require('path');
const { fetchPublicText, publicUrl } = require('./public-http');
const { createHash, randomUUID } = require('node:crypto');

const WORKSPACE = (() => {
  if (require.main === module && process.argv[2] === '--dir') {
    if (!process.argv[3] || process.argv[3].startsWith('--')) throw new Error('--dir requires a workspace');
    return path.resolve(process.argv[3]);
  }
  if (process.env.SCRAPER_DIR) {
    // Validate: resolve to real path and ensure it's not traversing into dangerous areas
    const customDir = path.resolve(process.env.SCRAPER_DIR);
    // Block absolute paths that point to root, /etc, /proc, /sys, /dev etc.
    const blockedRoots = ['/', '/etc', '/proc', '/sys', '/dev', '/bin', '/sbin', '/boot', '/lib', '/usr', '/var', '/opt'];
    for (const root of blockedRoots) {
      if (customDir === root || customDir.startsWith(root + path.sep)) {
        return path.resolve(__dirname, '..', '..');
      }
    }
    return customDir;
  }
  let dir = __dirname;
  const root = path.parse(dir).root;
  for (let i = 0; i < 10; i++) {
    if (path.resolve(dir) === root) break;
    if (fs.existsSync(path.join(dir, 'MEMORY.md'))) return dir;
    dir = path.resolve(dir, '..');
  }
  return path.resolve(__dirname, '..', '..');
})();

const CACHE_DIR = path.join(WORKSPACE, 'memory', 'scraper-cache');
const CACHE_FILE = path.join(CACHE_DIR, 'cache.json');
const DIFFS_DIR = path.join(CACHE_DIR, 'diffs');

// ── Cache limits ─────────────────────────────────────────────────────────────
const MAX_CACHE_ENTRIES = 50;
const MAX_CACHE_BYTES = 10 * 1024 * 1024; // 10MB
const CACHE_TTL = 300000; // 5 minutes

// ── CLI flags ────────────────────────────────────────────────────────────────
let useCache = false; // Cache disabled by default; --cache to enable

// ── Redirect limits ──────────────────────────────────────────────────────────
const REQUEST_TIMEOUT = 15000; // 15 seconds
const RATE_LIMIT_MS = 100; // minimum delay between requests

// ── JSON parse limits ─────────────────────────────────────────────────────
const MAX_JSON_FILE_BYTES = 10 * 1024 * 1024; // 10MB before parse

function ensureDir(dir) {
  checkStatePath(dir);
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  if (process.platform !== 'win32') fs.chmodSync(dir, 0o700);
}

function checkStatePath(file) {
  let current = path.resolve(file);
  while (current !== path.dirname(current)) {
    if (fs.lstatSync(current, { throwIfNoEntry: false })?.isSymbolicLink()) {
      throw new Error('Scraper state cannot use linked paths');
    }
    current = path.dirname(current);
  }
}

function loadJSON(file, fallback) {
  try {
    checkStatePath(file);
    const stat = fs.lstatSync(file);
    if (!stat.isFile() || stat.nlink !== 1 || stat.size > MAX_JSON_FILE_BYTES) {
      console.error(`[smart-scraper] Cache file too large (${formatBytes(stat.size)}), ignoring`);
      return fallback || {};
    }
    const data = fs.readFileSync(file, 'utf8');
    return JSON.parse(data);
  } catch { return fallback || {}; }
}

function saveJSON(file, data) {
  ensureDir(path.dirname(file));
  const serialized = JSON.stringify(data);
  if (Buffer.byteLength(serialized) > MAX_CACHE_BYTES) throw new Error('Scraper state exceeds its byte limit');
  const temporary = `${file}.tmp-${randomUUID()}`;
  try {
    fs.writeFileSync(temporary, serialized, { mode: 0o600, flag: 'wx' });
    fs.renameSync(temporary, file);
  } finally {
    fs.rmSync(temporary, { force: true });
  }
}

function getToday() {
  return new Date().toISOString().split('T')[0];
}

// ─── URL VALIDATION ────────────────────────────────────────────────────────

function validateUrl(inputUrl) {
  try {
    return { valid: true, parsed: publicUrl(inputUrl) };
  } catch (error) {
    return { valid: false, error: error.message };
  }
}

// ─── HTTP FETCH (safe, with redirect limit and rate limiting) ────────────

let lastRequestTime = 0;

async function fetchPage(url) {
  // Rate limiting
  const now = Date.now();
  const wait = RATE_LIMIT_MS - (now - lastRequestTime);
  if (wait > 0) await new Promise(r => setTimeout(r, wait));
  lastRequestTime = Date.now();

  return fetchPublicText(url, { timeout: REQUEST_TIMEOUT });
}

// ─── HTML PARSING ──────────────────────────────────────────────────────────

function decodeHtmlEntities(text) {
  const entities = {
    '&amp;': '&',
    '&lt;': '<',
    '&gt;': '>',
    '&quot;': '"',
    '&#39;': "'",
    '&#x27;': "'",
    '&#x2F;': '/',
    '&#x60;': '`',
    '&#x3D;': '=',
    '&nbsp;': ' ',
    '&copy;': '©',
    '&reg;': '®',
    '&trade;': '™',
    '&mdash;': '—',
    '&ndash;': '–',
    '&hellip;': '…',
    '&lsquo;': "'",
    '&rsquo;': "'",
    '&ldquo;': '"',
    '&rdquo;': '"',
    '&bull;': '•',
    '&middot;': '·',
  };
  // Decode named entities first
  for (const [entity, char] of Object.entries(entities)) {
    text = text.split(entity).join(char);
  }
  // Decode numeric entities like &#123; and &#x1F;
  const decodeCodePoint = (code, radix) => {
    const number = parseInt(code, radix);
    return number <= 0x10ffff && !(number >= 0xd800 && number <= 0xdfff) ? String.fromCodePoint(number) : '\uFFFD';
  };
  text = text.replace(/&#(\d{1,7});/g, (_, code) => decodeCodePoint(code, 10));
  text = text.replace(/&#[xX]([0-9a-fA-F]{1,6});/g, (_, code) => decodeCodePoint(code, 16));
  return text;
}

function stripHtml(html) {
  return decodeHtmlEntities(html
    .replace(/<script[^>]*>[\s\S]{0,50000}?<\/script>/gi, '')
    .replace(/<style[^>]*>[\s\S]{0,50000}?<\/style>/gi, '')
    .replace(/<[^>]{0,1024}>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim());
}

function parseHtml(html) {
  if (Buffer.byteLength(html) > 1024 * 1024) throw new Error('HTML exceeds the 1 MiB input limit');
  // Simple HTML parser for common patterns
  const result = {
    title: '',
    headings: [],
    paragraphs: [],
    links: [],
    tables: [],
    lists: [],
    prices: [],
    images: [],
    metadata: {}
  };
  
  // Extract title
  const titleMatch = html.match(/<title[^<>]{0,100}>([^<]{1,1024})<\/title>/i);
  if (titleMatch) result.title = decodeHtmlEntities(titleMatch[1].trim()).slice(0, 300);
  
  // Extract headings
  const headingRegex = /<h([1-6])[^>]{0,1024}>([^<]{0,10000})<\/h\1>/gi;
  let match;
  while (result.headings.length < 200 && (match = headingRegex.exec(html)) !== null) {
    result.headings.push({ level: parseInt(match[1]), text: decodeHtmlEntities(match[2].trim()) });
  }
  
  // Extract paragraphs
  const paraRegex = /<p[^>]{0,1024}>([\s\S]{0,100000})<\/p>/gi;
  while (result.paragraphs.length < 200 && (match = paraRegex.exec(html)) !== null) {
    const text = stripHtml(match[1]).trim();
    if (text.length > 20) result.paragraphs.push(text);
  }
  
  // Extract links
  const linkRegex = /<a[^>]{0,1024}href="([^"]{0,2048})"[^>]{0,1024}>([^<]{0,10000})<\/a>/gi;
  while (result.links.length < 500 && (match = linkRegex.exec(html)) !== null) {
    result.links.push({ url: match[1], text: decodeHtmlEntities(match[2].trim()) });
  }
  
  // Extract images
  const imgRegex = /<img[^>]{0,1024}src="([^"]{0,2048})"[^>]{0,1024}alt="([^"]{0,2048})"[^>]{0,1024}\/?>/gi;
  while (result.images.length < 200 && (match = imgRegex.exec(html)) !== null) {
    result.images.push({ src: match[1], alt: match[2] });
  }
  
  // Extract tables
  const tableRegex = /<table[\s\S]{0,500000}?<\/table>/gi;
  while (result.tables.length < 30 && (match = tableRegex.exec(html)) !== null) {
    const tableHtml = match[0];
    const rows = [];
    const rowRegex = /<tr[\s\S]{0,500000}?<\/tr>/gi;
    let rowMatch;
    while ((rowMatch = rowRegex.exec(tableHtml)) !== null) {
      const cells = [];
      const cellRegex = /<(th|td)[^>]{0,1024}>([\s\S]{0,100000})<\/\1>/gi;
      let cellMatch;
      while ((cellMatch = cellRegex.exec(rowMatch[0])) !== null) {
        cells.push(stripHtml(cellMatch[2]).trim());
      }
      if (cells.length > 0) rows.push(cells.slice(0, 40));
    }
    if (rows.length > 0) result.tables.push(rows);
  }
  
  // Extract lists
  const listRegex = /<ul[\s\S]{0,500000}?<\/ul>|<ol[\s\S]{0,500000}?<\/ol>/gi;
  while (result.lists.length < 100 && (match = listRegex.exec(html)) !== null) {
    const listHtml = match[0];
    const items = [];
    const itemRegex = /<li[^>]{0,1024}>([\s\S]{0,100000})<\/li>/gi;
    let itemMatch;
    while ((itemMatch = itemRegex.exec(listHtml)) !== null) {
      const text = stripHtml(itemMatch[1]).trim();
      if (text.length > 0) items.push(text);
    }
    if (items.length > 0) result.lists.push(items);
  }
  
  // Extract prices (common patterns)
  const priceRegex = /[\$€£¥]\s*\d+(?:,\d{3})*(?:\.\d{2})?/g;
  let priceMatch;
  while (result.prices.length < 200 && (priceMatch = priceRegex.exec(html)) !== null) {
    result.prices.push(priceMatch[0]);
  }
  
  // Extract meta tags
  const metaRegex = /<meta[^<>]{0,256}(?:name|property|itemprop)=["']([^"']{1,100})["'][^<>]{0,256}content=["']([^"']{1,1024})["'][^<>]{0,256}\/?>/gi;
  while ((match = metaRegex.exec(html)) !== null) {
    if (!Object.hasOwn(Object.prototype, match[1])) result.metadata[match[1]] = decodeHtmlEntities(match[2]);
  }
  
  return result;
}

// ─── EXTRACT ───────────────────────────────────────────────────────────────

async function extractFromUrl(url, mode = 'all') {
  // Validate URL before fetching
  const validation = validateUrl(url);
  if (!validation.valid) {
    throw new Error(validation.error);
  }

  // Check cache
  const cache = useCache ? loadJSON(CACHE_FILE, {}) : {};
  const cacheKey = urlToHash(validation.parsed.href);
  let data = null;
  
  // Use cache only if enabled AND we have a valid cache entry
  const hasValidCache = cache[cacheKey] && (Date.now() - cache[cacheKey].timestamp < CACHE_TTL);
  
  if (useCache && hasValidCache) {
    console.log(`[smart-scraper] Cache hit: ${validation.parsed.origin}`);
    data = cache[cacheKey].data;
  } else {
    // Evict expired entries
    const now = Date.now();
    for (const [key, entry] of Object.entries(cache)) {
      if (!Number.isFinite(entry?.timestamp) || now - entry.timestamp > CACHE_TTL) {
        delete cache[key];
      }
    }
    // Evict oldest if over limit
    while (Object.keys(cache).length >= MAX_CACHE_ENTRIES) {
      let oldestKey = null;
      let oldestTime = Infinity;
      for (const [key, entry] of Object.entries(cache)) {
        if (entry.timestamp < oldestTime) {
          oldestTime = entry.timestamp;
          oldestKey = key;
        }
      }
      if (oldestKey === null) break;
      delete cache[oldestKey];
    }

    // Fetch page
    const html = await fetchPage(url);

    // Parse
    data = parseHtml(html);
    data.url = validation.parsed.origin + validation.parsed.pathname;
    data.fetchedAt = new Date().toISOString();
    data.contentLength = html.length;

    // Cache (only if --cache specified)
    if (useCache) {
      // SECURITY: Warn every time caching is active — privacy must be visible
      console.error(`⚠️  [smart-scraper] Caching scraped data to disk: ${CACHE_FILE}`);
      console.error(`    Stored: title, headings, paragraphs, links, tables, lists, prices, images, metadata`);
      console.error(`    To enable: add --cache to your command`);
      // Store full parsed data for cache hits to work correctly
      cache[cacheKey] = { timestamp: Date.now(), data };
      for (const key of Object.keys(cache).sort((a, b) => cache[a].timestamp - cache[b].timestamp)) {
        if (Buffer.byteLength(JSON.stringify(cache)) <= MAX_CACHE_BYTES) break;
        delete cache[key];
      }
      saveJSON(CACHE_FILE, cache);
    }
  }
  
  // Output based on mode
  switch (mode) {
    case 'table':
      console.log(`[smart-scraper] Tables found (${data.tables.length}):\n`);
      for (const table of data.tables.slice(0, 3)) {
        for (const row of table.slice(0, 5)) {
          console.log('  ' + row.join(' | ').slice(0, 500));
        }
        console.log('');
      }
      break;
    case 'list':
      console.log(`[smart-scraper] Lists found (${data.lists.length}):\n`);
      for (const list of data.lists.slice(0, 3)) {
        console.log(`  ${list.length} items:`);
        for (const item of list.slice(0, 10)) {
          console.log(`    • ${item.substring(0, 80)}`);
        }
        console.log('');
      }
      break;
    case 'price':
      console.log(`[smart-scraper] Prices found (${data.prices.length}):\n`);
      for (const price of data.prices.slice(0, 20)) {
        console.log(`  ${price}`);
      }
      break;
    case 'article':
      console.log(`[smart-scraper] Article content:\n`);
      console.log(`  Title: ${data.title}`);
      console.log(`  Headings: ${data.headings.length}`);
      console.log(`  Paragraphs: ${data.paragraphs.length}`);
      console.log('\n  First paragraphs:');
      for (const p of data.paragraphs.slice(0, 5)) {
        console.log(`    ${p.substring(0, 120)}...`);
      }
      break;
    default: // all
      console.log(`[smart-scraper] Extracted from ${validation.parsed.origin}:\n`);
      console.log(`  Title: ${data.title}`);
      console.log(`  Headings: ${data.headings.length}`);
      console.log(`  Paragraphs: ${data.paragraphs.length}`);
      console.log(`  Links: ${data.links.length}`);
      console.log(`  Tables: ${data.tables.length}`);
      console.log(`  Lists: ${data.lists.length}`);
      console.log(`  Prices: ${data.prices.length}`);
      console.log(`  Images: ${data.images.length}`);
      console.log(`  Metadata keys: ${Object.keys(data.metadata).length}`);
      console.log(`  Content length: ${data.contentLength.toLocaleString()} chars`);
      break;
  }
  
  return data;
}

// ─── CHANGE MONITORING ─────────────────────────────────────────────────────

function urlToHash(url) {
  return createHash('sha256').update(url).digest('hex');
}

function loadSnapshot(url) {
  const hash = urlToHash(url);
  const file = path.join(DIFFS_DIR, `${hash}.json`);
  const snapshot = loadJSON(file, {});
  return Date.now() - Date.parse(snapshot.timestamp) < 7 * 86400000 ? snapshot : null;
}

function saveSnapshot(url, data) {
  const hash = urlToHash(url);
  ensureDir(DIFFS_DIR);
  const file = path.join(DIFFS_DIR, `${hash}.json`);
  saveJSON(file, { timestamp: new Date().toISOString(), data });
  const snapshots = fs.readdirSync(DIFFS_DIR, { withFileTypes: true })
    .filter(entry => entry.isFile() && /^[a-f0-9]{1,64}\.json$/.test(entry.name))
    .map(entry => {
      const target = path.join(DIFFS_DIR, entry.name);
      const { mtimeMs, size } = fs.lstatSync(target);
      return { target, mtimeMs, size };
    }).sort((a, b) => b.mtimeMs - a.mtimeMs);
  let bytes = 0;
  for (const [index, snapshot] of snapshots.entries()) {
    bytes += snapshot.size;
    if (index >= MAX_CACHE_ENTRIES || bytes > MAX_CACHE_BYTES || Date.now() - snapshot.mtimeMs > 7 * 86400000) {
      fs.unlinkSync(snapshot.target);
    }
  }
}

function diffSnapshots(oldData, newData) {
  const changes = [];
  for (const [category, field, keyFor] of [
    ['price', 'prices', value => typeof value === 'string' ? value : value.text],
    ['heading', 'headings', value => value.text],
    ['link', 'links', value => value.url ?? value.href]
  ]) {
    const before = new Set(oldData[field].map(keyFor));
    const after = new Set(newData[field].map(keyFor));
    for (const value of after) if (!before.has(value)) changes.push({ type: 'new', category, value });
    for (const value of before) if (!after.has(value)) changes.push({ type: 'removed', category, value });
  }
  if (JSON.stringify(oldData.lists) !== JSON.stringify(newData.lists)) {
    changes.push({ type: 'changed', category: 'lists', from: `${oldData.lists.length} lists`, to: `${newData.lists.length} lists` });
  }
  return changes;
}

async function watchMode(url, interval = null, alertOnChange = false, diffOnly = false) {
  const target = publicUrl(url);
  if (!diffOnly) console.warn(`[smart-scraper] Watch mode persists a baseline in ${DIFFS_DIR} for up to seven days of reuse.`);
  url = target.href;
  const snapshot = loadSnapshot(url);
  
  console.log(`[smart-scraper] Watching: ${target.origin}`);
  
  if (!snapshot) {
    if (diffOnly) throw new Error('No current baseline. Run --watch first to create one.');
    // First run — capture baseline
    console.log('[smart-scraper] No baseline found. Capturing baseline...');
    const data = await extractFromUrl(url, 'all');
    saveSnapshot(url, data);
    console.log(`[smart-scraper] ✅ Baseline captured (${data.contentLength.toLocaleString()} chars)`);
    return 0;
  }
  
  // Re-scrape
  console.log('[smart-scraper] Re-scraping...');
  const newData = await extractFromUrl(url, 'all');
  
  // Compare
  const changes = diffSnapshots(snapshot.data, newData);
  
  if (changes.length === 0) {
    if (!diffOnly) saveSnapshot(url, newData);
    console.log('[smart-scraper] No changes detected.');
    return 0;
  }
  
  // Show changes
  console.log(`\n[smart-scraper] ${changes.length} change(s) detected:\n`);
  for (const c of changes.slice(0, 100)) {
    switch (c.type) {
      case 'new':
        console.log(`  ➕ New ${c.category}: ${String(c.value).slice(0, 200)}`);
        break;
      case 'removed':
        console.log(`  ➖ Removed ${c.category}: ${String(c.value).slice(0, 200)}`);
        break;
      case 'changed':
        console.log(`  🔄 Changed ${c.category}: ${c.from || c.text} → ${c.to || 'N/A'}`);
        break;
    }
  }
  
  // Update snapshot
  if (!diffOnly) saveSnapshot(url, newData);
  
  return alertOnChange ? 1 : 0;
}

// ─── STATUS ────────────────────────────────────────────────────────────────

function showStatus() {
  const cache = loadJSON(CACHE_FILE, {});
  let cacheSize = 0;
  for (const [, data] of Object.entries(cache)) {
    cacheSize += JSON.stringify(data.data).length;
  }
  
  console.log('[smart-scraper] Status:\n');
  console.log(`  Cached pages: ${Object.keys(cache).length}`);
  console.log(`  Cache size: ${formatBytes(cacheSize)}`);
}

function formatBytes(bytes) {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

// ─── CLI ───────────────────────────────────────────────────────────────────

if (require.main === module) {
  (async () => {
    const [, , ...args] = process.argv;
    if (args[0] === '--dir') args.splice(0, 2);
    const command = args.shift() ?? '--status';
    switch (command) {
      case '--extract': {
        const modes = ['--table', '--list', '--price', '--article', '--all'];
        const mode = args.find(arg => modes.includes(arg));
        const urls = args.filter(arg => !arg.startsWith('--'));
        if (urls.length !== 1 || args.some(arg => arg.startsWith('--') &&
            ![...modes, '--cache', '--no-cache'].includes(arg))) throw new Error('Usage: --extract <url> [--cache]');
        useCache = args.includes('--cache') && !args.includes('--no-cache');
        await extractFromUrl(urls[0], mode?.slice(2) ?? 'all');
        break;
      }
      case '--watch': {
        const [url, ...options] = args;
        const alert = options.includes('--alert-on-change');
        const diffOnly = options.includes('--diff-only');
        const intervalFlag = options.indexOf('--interval');
        const interval = intervalFlag >= 0 ? Number(options[intervalFlag + 1]) : null;
        if (!url || (intervalFlag >= 0 && (!Number.isInteger(interval) || interval < 60 || interval > 86400))) {
          throw new Error('Usage: --watch <url> [--interval <60–86400 seconds>] [--diff-only] [--alert-on-change]');
        }
        do {
          process.exitCode = await watchMode(url, null, alert, diffOnly);
          if (!interval || process.exitCode) break;
          await new Promise(resolve => setTimeout(resolve, interval * 1000));
        } while (true);
        break;
      }
      case '--purge': {
        if (args.length !== 1 || args[0] !== '--confirm') throw new Error('Use --purge --confirm to clear scraper state');
        checkStatePath(CACHE_FILE);
        checkStatePath(DIFFS_DIR);
        fs.rmSync(CACHE_FILE, { force: true });
        if (fs.existsSync(DIFFS_DIR)) {
          for (const entry of fs.readdirSync(DIFFS_DIR, { withFileTypes: true })) {
            if (entry.isFile() && /^[a-f0-9]{1,64}\.json$/.test(entry.name)) fs.unlinkSync(path.join(DIFFS_DIR, entry.name));
          }
        }
        break;
      }
      case '--parse': {
        const [html] = args;
        if (!html) {
          console.log('Usage: smart-scraper.js --parse "<html content>"');
        } else {
          const data = parseHtml(html);
          console.log('[smart-scraper] Parsed HTML:\n');
          console.log(`  Title: ${data.title}`);
          console.log(`  Headings: ${data.headings.length}`);
          console.log(`  Paragraphs: ${data.paragraphs.length}`);
          console.log(`  Links: ${data.links.length}`);
          console.log(`  Tables: ${data.tables.length}`);
          console.log(`  Lists: ${data.lists.length}`);
          console.log(`  Prices: ${data.prices.length}`);
        }
        break;
      }
      case '--status':
        showStatus();
        break;
      default:
        throw new Error('Unknown scraper operation');
    }
  })().catch(error => { console.error(error.message); process.exitCode = 1; });
}

module.exports = {
  validateUrl,
  fetchPage,
  parseHtml,
  extractFromUrl,
  watchMode,
  showStatus,
  formatBytes,
  diffSnapshots,
  loadSnapshot,
  saveSnapshot,
  urlToHash,
  loadJSON,
  saveJSON,
  ensureDir,
  decodeHtmlEntities,
  stripHtml
};
