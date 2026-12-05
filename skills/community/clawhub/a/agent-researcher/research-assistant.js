#!/usr/bin/env node
/**
 * Research Assistant — Knowledge builder from web/docs/files
 * 
 * Modes:
 *   --extract <url> or <file>           → Extract entities and key facts
 *   --extract --all <dir>               → Extract from all files in directory
 *   --search <query>                    → Search knowledge base
 *   --search --query <query>            → Entity-aware search
 *   --add <file>                        → Add file to knowledge base
 *   --add --url <url>                   → Add URL to knowledge base
 *   --graph                             → Show knowledge graph
 *   --summarize <query>                 → Auto-summarize on topic
 *   --status                            → Knowledge base status
 */

const fs = require('fs');
const path = require('path');
const { randomUUID } = require('node:crypto');
const { fetchPublicText, publicUrl } = require('./public-http');

const WORKSPACE = fs.realpathSync((() => {
  if (process.env.RESEARCH_DIR) return process.env.RESEARCH_DIR;
  let dir = __dirname;
  for (let i = 0; i < 10; i++) {
    if (fs.existsSync(path.join(dir, 'MEMORY.md'))) return dir;
    dir = path.resolve(dir, '..');
  }
  return path.resolve(__dirname, '..', '..');
})());

let dataDir = path.join(WORKSPACE, 'memory', 'research');
const RETENTION_MS = 30 * 86400000;
const MAX_INPUT_BYTES = 256 * 1024;
const MAX_STORE_BYTES = 16 * 1024 * 1024;

function workspacePath(file) {
  const absolute = path.resolve(WORKSPACE, file);
  const relative = path.relative(WORKSPACE, absolute);
  if (relative === '..' || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative) || relative.includes(':')) {
    throw new Error('Path must stay within the research workspace');
  }
  let current = WORKSPACE;
  for (const part of relative.split(path.sep).filter(Boolean)) {
    current = path.join(current, part);
    const stat = fs.lstatSync(current, { throwIfNoEntry: false });
    if (!stat) break;
    if (stat.isSymbolicLink() || (stat.isFile() && stat.nlink !== 1)) {
      throw new Error('Linked research paths are not supported');
    }
  }
  return absolute;
}

function ensureDir(dir) {
  fs.mkdirSync(workspacePath(dir), { recursive: true, mode: 0o700 });
  if (process.platform !== 'win32') fs.chmodSync(dir, 0o700);
}

function loadKB() {
  const file = workspacePath(path.join(dataDir, 'knowledge-base.json'));
  const stat = fs.lstatSync(file, { throwIfNoEntry: false });
  if (!stat) return [];
  if (!stat.isFile() || stat.size > MAX_STORE_BYTES) throw new Error('Invalid research store');
  if (process.platform !== 'win32') fs.chmodSync(file, 0o600);
  return JSON.parse(fs.readFileSync(file, 'utf8')).filter(entry =>
    Date.now() - Date.parse(entry.extractedAt) <= RETENTION_MS);
}

function saveKB(entries) {
  const file = workspacePath(path.join(dataDir, 'knowledge-base.json'));
  ensureDir(dataDir);
  const serialized = JSON.stringify(entries);
  if (Buffer.byteLength(serialized) > MAX_STORE_BYTES) throw new Error('Research store exceeds its byte limit; remove old entries');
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

function normalizeText(text) {
  return text.toLowerCase().replace(/[\s_\-]+/g, ' ').trim();
}

// ─── ENTITY EXTRACTION ─────────────────────────────────────────────────────

function extractEntities(text) {
  const entities = [];
  const relations = [];
  
  // Extract capitalized phrases (potential proper nouns)
  const capitalizedPhrases = text.match(/[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*/g) || [];
  for (const phrase of capitalizedPhrases) {
    if (phrase.length > 3 && !['This', 'That', 'These', 'Those', 'There', 'Their', 'They', 'What', 'When', 'Where', 'Which', 'Who', 'How', 'Why', 'Could', 'Would', 'Should', 'May', 'Must', 'Can', 'Will', 'Have', 'Has', 'Had', 'Are', 'Was', 'Were', 'Be', 'Being', 'Been', 'And', 'But', 'For', 'Nor', 'Or', 'So', 'Yet', 'The', 'A', 'An', 'In', 'On', 'At', 'To', 'By', 'Of', 'With', 'From', 'About', 'After', 'Before', 'During', 'Between', 'Through', 'Under', 'Over', 'Up', 'Down', 'Out', 'Off', 'Into', 'Onto', 'Upon', 'Within', 'Without', 'Against', 'Along', 'Around', 'Aside', 'Behind', 'Below', 'Beneath', 'Beside', 'Beyond', 'Below', 'Below', 'Below'].includes(phrase)) {
      entities.push({ name: phrase, type: 'proper_noun', count: 1 });
    }
  }
  
  // Extract numbers/dates
  const numbers = text.match(/\b\d{4}[-/]\d{2}[-/]\d{2}\b|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d+\b/g) || [];
  for (const num of numbers) {
    if (num.length >= 4) {
      entities.push({ name: num, type: 'number', count: 1 });
    }
  }
  
  // Extract URLs
  const urls = text.match(/https?:\/\/[^\s<>"{}|\\^`\[\]]+/gi) || [];
  for (const url of urls) {
    entities.push({ name: url, type: 'url', count: 1 });
  }
  
  // NOTE: Email addresses are intentionally NOT extracted to avoid PII leakage
  
  // Extract relationships (X is Y, X was Y, X became Y)
  const relationshipPatterns = [
    /([A-Z][a-z]{1,80}(?:\s{1,5}[A-Z][a-z]{1,80}){0,6})\s{1,5}(?:is|was|became|serves as|works as|known as)\s{1,5}([A-Z][a-z]{1,80})/g,
    /([A-Z][a-z]{1,80}(?:\s{1,5}[A-Z][a-z]{1,80}){0,6})\s{1,5}(?:of|at|from|in)\s{1,5}([A-Z][a-z]{1,80})/g
  ];
  
  for (const pattern of relationshipPatterns) {
    let match;
    while ((match = pattern.exec(text)) !== null) {
      relations.push({ from: match[1], to: match[2], type: 'associated_with' });
    }
  }
  
  // Deduplicate entities
  const entityMap = new Map();
  for (const e of entities) {
    const key = e.name.toLowerCase();
    if (entityMap.has(key)) {
      entityMap.get(key).count++;
    } else {
      entityMap.set(key, { ...e });
    }
  }
  
  return {
    entities: Array.from(entityMap.values()).filter(entity => entity.name.length <= 300)
      .sort((a, b) => b.count - a.count).slice(0, 100),
    relations: relations.slice(0, 100)
  };
}

// ─── EXTRACT ───────────────────────────────────────────────────────────────

function extractFromFile(filepath) {
  filepath = workspacePath(filepath);
  const stat = fs.lstatSync(filepath);
  if (!stat.isFile() || stat.size > MAX_INPUT_BYTES) throw new Error('Expected a regular file at most 256 KiB');
  const fd = fs.openSync(filepath, fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW ?? 0));
  const buffer = Buffer.alloc(MAX_INPUT_BYTES + 1);
  let count;
  try { count = fs.readSync(fd, buffer); } finally { fs.closeSync(fd); }
  if (count > MAX_INPUT_BYTES) throw new Error('File exceeds 256 KiB');
  const content = buffer.toString('utf8', 0, count);
  const extracted = extractEntities(content);
  
  // Also extract summary (first paragraph or 200 chars)
  const summary = content.split('\n').find(line => line.trim().length > 50)?.substring(0, 200) || content.substring(0, 200);
  
  return {
    source: filepath,
    summary,
    entities: extracted.entities,
    relations: extracted.relations,
    wordCount: content.split(/\s+/).length,
    lineCount: content.split('\n').length,
    extractedAt: getToday()
  };
}

async function extractFromUrl(url) {
  const target = publicUrl(url);
  console.error(`[research-assistant] Fetching public web content from ${target.origin}`);
  const data = await fetchPublicText(target, { maxBytes: MAX_INPUT_BYTES });
  const text = data.replace(/<[^<>]*>/g, ' ').replace(/\s+/g, ' ').trim();
  return {
    source: target.origin + target.pathname,
    summary: text.substring(0, 200),
    ...extractEntities(text),
    wordCount: text.split(/\s+/).length,
    extractedAt: getToday()
  };
}

// ─── KNOWLEDGE BASE ────────────────────────────────────────────────────────

function addToKB(entry) {
  const kb = loadKB().filter(previous => previous.source !== entry.source);
  console.error(`[research-assistant] Persisting extracted source data in ${dataDir}`);
  saveKB([...kb, entry].slice(-1000));
  console.log(`[research-assistant] Added: ${entry.source} (${entry.entities.length} entities, ${entry.relations.length} relations)`);
}

// ─── SEARCH ────────────────────────────────────────────────────────────────

function searchKB(query) {
  const kb = loadKB();
  const queryLower = normalizeText(query);
  
  // Search KB
  const results = [];
  for (const entry of kb) {
    let score = 0;
    
    // Check entities
    for (const entity of entry.entities) {
      if (normalizeText(entity.name).includes(queryLower)) {
        score += entity.count * 2;
      }
    }
    
    // Check summary
    if (normalizeText(entry.summary).includes(queryLower)) {
      score += 1;
    }
    
    if (score > 0) {
      results.push({ ...entry, score });
    }
  }
  
  return results.sort((a, b) => b.score - a.score);
}

// ─── GRAPH ─────────────────────────────────────────────────────────────────

function showGraph() {
  const kb = loadKB();
  const relations = [...new Map(kb.flatMap(e => e.relations).map(r => [JSON.stringify(r), r])).values()];
  
  console.log(`[research-assistant] Knowledge graph:\n`);
  console.log(`  Sources: ${kb.length}`);
  console.log(`  Relations: ${relations.length}`);
  
  // Group relations by type
  const byType = {};
  for (const r of relations) {
    if (!byType[r.type]) byType[r.type] = [];
    byType[r.type].push(r);
  }
  
  for (const [type, rels] of Object.entries(byType)) {
    console.log(`\n  ${type}: ${rels.length}`);
    for (const r of rels.slice(0, 10)) {
      console.log(`    ${r.from} → ${r.to}`);
    }
    if (rels.length > 10) console.log(`    ... and ${rels.length - 10} more`);
  }
}

// ─── SUMMARIZE ─────────────────────────────────────────────────────────────

function summarize(query) {
  const results = searchKB(query);
  
  if (results.length === 0) {
    console.log(`[research-assistant] No results for: "${query}"`);
    return;
  }
  
  console.log(`[research-assistant] Summary for "${query}":\n`);
  
  // Collect relevant entities
  const entityMap = new Map();
  for (const r of results) {
    for (const e of r.entities) {
      if (e.count >= 2) {
        if (!entityMap.has(e.name.toLowerCase())) {
          entityMap.set(e.name.toLowerCase(), e);
        }
      }
    }
  }
  
  console.log('  Key entities:');
  for (const e of [...entityMap.values()].slice(0, 50)) {
    console.log(`    • ${e.name} (${e.type})`);
  }
  
  console.log('\n  Sources:');
  for (const r of results.slice(0, 5)) {
    console.log(`    • ${r.source}`);
  }
  
  console.log('\n  Snippets:');
  for (const r of results.slice(0, 3)) {
    console.log(`    "${r.summary.substring(0, 100)}..."`);
  }
}

// ─── STATUS ────────────────────────────────────────────────────────────────

function showStatus() {
  const kb = loadKB();
  const uniqueEntities = new Set(kb.flatMap(e => e.entities.map(entity => entity.name.toLowerCase())));
  
  console.log('[research-assistant] Knowledge base status:\n');
  console.log(`  Sources indexed: ${kb.length}`);
  console.log(`  Unique entities: ${uniqueEntities.size}`);
  console.log(`  Relations: ${kb.reduce((n, e) => n + e.relations.length, 0)}`);
  
  // Entity type breakdown
  const typeBreakdown = {};
  for (const entry of kb) {
    for (const e of entry.entities) {
      if (!typeBreakdown[e.type]) typeBreakdown[e.type] = 0;
      typeBreakdown[e.type] += e.count;
    }
  }
  
  console.log('\n  Entity types:');
  for (const [type, count] of Object.entries(typeBreakdown).sort((a, b) => b[1] - a[1]).slice(0, 10)) {
    console.log(`    ${type}: ${count}`);
  }
}

// ─── CLI ───────────────────────────────────────────────────────────────────

const args = process.argv.slice(2);
const command = args.shift() ?? '--status';
const mode = command.slice(2);
const target = args[0] === '--url' || args[0] === '--query' ? args[1] : args[0];
const flags = args.slice(args[0] === '--url' || args[0] === '--query' ? 2 : 1);
const dirIndex = args.indexOf('--dir');
if (dirIndex !== -1 && args[dirIndex + 1]) dataDir = workspacePath(args[dirIndex + 1]);

(async () => {
  switch (mode) {
    case 'extract': {
      if (!target) {
        console.log('Usage: research-assistant.js --extract <file|url>');
      } else if (flags.includes('--all')) {
        const dir = workspacePath(target);
        const files = fs.readdirSync(dir, { withFileTypes: true })
          .filter(entry => entry.isFile() && /\.(md|txt|json)$/i.test(entry.name)).slice(0, 50);
        for (const f of files) {
          console.log(JSON.stringify(extractFromFile(path.join(dir, f.name))));
        }
      } else {
        console.log(JSON.stringify(/^https?:\/\//i.test(target) ? await extractFromUrl(target) : extractFromFile(target)));
      }
      break;
    }
    case 'search': {
      const query = target;
      if (!query) {
        console.log('Usage: research-assistant.js --search <query>');
      } else {
        const results = searchKB(query);
        console.log(`[research-assistant] Found ${results.length} results for "${query}":\n`);
        for (const r of results.slice(0, 10)) {
          console.log(`  ✅ ${r.score} — ${r.source}`);
          console.log(`     "${r.summary.substring(0, 80)}..."`);
        }
      }
      break;
    }
    case 'add': {
      if (!target) {
        console.log('Usage: research-assistant.js --add <file|url>');
      } else {
        let entry;
        if (/^https?:\/\//i.test(target)) {
          entry = await extractFromUrl(target);
        } else {
          entry = extractFromFile(target);
        }
        addToKB(entry);
      }
      break;
    }
    case 'graph':
      showGraph();
      break;
    case 'summarize': {
      const query = target;
      if (!query) {
        console.log('Usage: research-assistant.js --summarize <query>');
      } else {
        summarize(query);
      }
      break;
    }
    case 'remove':
      if (!target || target.startsWith('--')) throw new Error('Pass the exact stored source to --remove');
      saveKB(loadKB().filter(entry => entry.source !== target));
      break;
    case 'prune':
      saveKB(loadKB());
      break;
    case 'purge':
      if (target !== '--force') throw new Error('Use --purge --force to clear saved research');
      saveKB([]);
      break;
    case 'status':
      showStatus();
      break;
    default:
      throw new Error(`Unknown research operation: ${command}`);
  }
})().catch(error => { console.error(error.message); process.exitCode = 1; });
