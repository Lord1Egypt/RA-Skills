#!/usr/bin/env node
/**
 * Email Manager — Read, search, compose, and manage email
 * 
 * Modes:
 *   --inbox [count]                    → Show inbox (default: last 10)
 *   --inbox --unread                   → Show only unread
 *   --inbox --read <id>                → Mark as read
 *   --inbox --delete <id>              → Delete email
 *   --search <query>                   → Search emails
 *   --compose <to> <subject> [body]    → Compose email
 *   --compose --preview <to> <subject> → Inspect a draft without saving
 *   --thread <id>                      → Show email thread
 *   --status                           → Email status overview
 */

const fs = require('fs');
const path = require('path');
const { randomUUID } = require('node:crypto');

const WORKSPACE = (() => {
  if (process.env.EMAIL_DIR) return process.env.EMAIL_DIR;
  let dir = __dirname;
  for (let i = 0; i < 10; i++) {
    if (fs.existsSync(path.join(dir, 'MEMORY.md'))) return dir;
    dir = path.resolve(dir, '..');
  }
  return path.resolve(__dirname, '..', '..');
})();

let dataDir = path.join(WORKSPACE, 'memory', 'email');
let EMAILS_FILE = path.join(dataDir, 'emails.json');
let SETTINGS_FILE = path.join(dataDir, 'settings.json');

function ensureDir(dir) {
  checkPath(dir);
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  if (process.platform !== 'win32') fs.chmodSync(dir, 0o700);
}

function checkPath(file) {
  let current = path.resolve(file);
  while (current !== path.dirname(current)) {
    const stat = fs.lstatSync(current, { throwIfNoEntry: false });
    if (stat?.isSymbolicLink() || (stat?.isFile() && stat.nlink !== 1)) throw new Error('Linked mail storage is not supported');
    current = path.dirname(current);
  }
}

function loadJSON(file, fallback) {
  try {
    checkPath(file);
    if (!fs.lstatSync(file).isFile()) throw new Error('Invalid mail store file');
    if (process.platform !== 'win32') {
      fs.chmodSync(path.dirname(file), 0o700);
      fs.chmodSync(file, 0o600);
    }
    const data = fs.readFileSync(file, 'utf8');
    return JSON.parse(data);
  } catch (error) {
    if (error.code === 'ENOENT') return fallback;
    throw error;
  }
}

function saveJSON(file, data) {
  ensureDir(path.dirname(file));
  checkPath(file);
  const tmp = `${file}.tmp-${randomUUID()}`;
  try {
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2), { mode: 0o600, flag: 'wx' });
    fs.renameSync(tmp, file);
  } finally {
    fs.rmSync(tmp, { force: true });
  }
}

function getToday() {
  return new Date().toISOString().split('T')[0];
}

function generateId() {
  return Date.now().toString(36) + Math.random().toString(36).substring(2, 8);
}

// ─── INBOX ─────────────────────────────────────────────────────────────────

function getInbox(count = 10, unreadOnly = false) {
  const emails = loadJSON(EMAILS_FILE, []);
  let filtered = emails.sort((a, b) => new Date(b.date) - new Date(a.date));
  
  if (unreadOnly) {
    filtered = filtered.filter(e => !e.read);
  }
  
  return filtered.slice(0, count);
}

function showInbox(count = 10, unreadOnly = false) {
  const emails = getInbox(count, unreadOnly);
  
  if (emails.length === 0) {
    console.log('[email-manager] ' + (unreadOnly ? 'No unread emails.' : 'Inbox is empty.'));
    return;
  }
  
  const label = unreadOnly ? 'Unread' : 'Inbox';
  console.log(`[email-manager] ${label} (${emails.length}):\n`);
  
  for (const email of emails) {
    const icon = email.read ? '📧' : '🔔';
    const date = new Date(email.date).toLocaleString();
    const preview = (email.body || '').substring(0, 80).replace(/\n/g, ' ');
    console.log(`  ${icon} ${email.from}`);
    console.log(`     ${email.subject}`);
    console.log(`     ${date}`);
    console.log(`     ${preview}...`);
    console.log(`     ID: ${email.id}`);
    console.log('');
  }
}

// ─── SEARCH ────────────────────────────────────────────────────────────────

function searchEmails(query) {
  const emails = loadJSON(EMAILS_FILE, []);
  const queryLower = query.toLowerCase();
  
  const results = emails.filter(e => {
    const searchable = `${e.from} ${e.to} ${e.subject} ${e.body || ''}`.toLowerCase();
    return searchable.includes(queryLower);
  });
  
  console.log(`[email-manager] Found ${results.length} results for "${query}":\n`);
  for (const email of results.slice(0, 20)) {
    const date = new Date(email.date).toLocaleString();
    console.log(`  📧 ${email.from} — ${email.subject}`);
    console.log(`     ${date}`);
    console.log('');
  }
}

// ─── COMPOSE ───────────────────────────────────────────────────────────────

function composeEmail(to, subject, body = '', preview = false) {
  const email = {
    id: generateId(),
    from: '', // Configured in settings
    to,
    subject,
    body,
    date: new Date().toISOString(),
    read: true,
    sent: false,
    folder: 'drafts'
  };
  
  // Get configured sender
  if (preview) {
    console.log('[email-manager] Preview only; nothing sent or saved:');
    console.log(`  To: ${email.to}`);
    console.log(`  Subject: ${email.subject}`);
  } else {
    const emails = loadJSON(EMAILS_FILE, []);
    const settings = loadJSON(SETTINGS_FILE, {});
    email.from = typeof settings.sender === 'string' ? settings.sender : '';
    emails.push(email);
    saveJSON(EMAILS_FILE, emails);
    console.log(`[email-manager] Draft saved: ${email.id}`);
  }
  
  return email;
}

// ─── THREAD ────────────────────────────────────────────────────────────────

function showThread(id) {
  const emails = loadJSON(EMAILS_FILE, []);
  const thread = emails.filter(e => e.threadId === id || e.id === id);
  
  if (thread.length === 0) {
    console.log(`[email-manager] No thread found for: ${id}`);
    return;
  }
  
  console.log(`[email-manager] Thread (${thread.length} messages):\n`);
  for (const email of thread.sort((a, b) => new Date(a.date) - new Date(b.date))) {
    const date = new Date(email.date).toLocaleString();
    const icon = email.read ? '📧' : '🔔';
    console.log(`  ${icon} ${email.from}`);
    console.log(`     ${email.subject}`);
    console.log(`     ${date}`);
    console.log(`     ${(email.body || '').substring(0, 100)}...`);
    console.log('');
  }
}

// ─── MARK READ ─────────────────────────────────────────────────────────────

function markAsRead(id) {
  const emails = loadJSON(EMAILS_FILE, []);
  const email = emails.find(e => e.id === id);
  if (email) {
    email.read = true;
    saveJSON(EMAILS_FILE, emails);
    console.log(`[email-manager] Marked as read: ${email.subject}`);
  } else {
    console.log(`[email-manager] Not found: ${id}`);
  }
}

// ─── DELETE ────────────────────────────────────────────────────────────────

function deleteEmail(id) {
  let emails = loadJSON(EMAILS_FILE, []);
  const idx = emails.findIndex(e => e.id === id);
  if (idx >= 0) {
    const email = emails[idx];
    emails.splice(idx, 1);
    saveJSON(EMAILS_FILE, emails);
    console.log(`[email-manager] Deleted: ${email.subject}`);
  } else {
    console.log(`[email-manager] Not found: ${id}`);
  }
}

// ─── STATUS ────────────────────────────────────────────────────────────────

function showStatus() {
  const emails = loadJSON(EMAILS_FILE, []);
  const unread = emails.filter(e => !e.read).length;
  const drafts = emails.filter(e => e.folder === 'drafts').length;
  const sent = emails.filter(e => e.folder === 'sent').length;
  
  console.log('[email-manager] Status:\n');
  console.log(`  Total emails: ${emails.length}`);
  console.log(`  Unread: ${unread}`);
  console.log(`  Drafts: ${drafts}`);
  console.log(`  Sent: ${sent}`);
  
  if (unread > 0) {
    console.log(`\n  ⚠️ You have ${unread} unread emails.`);
  }
}

// ─── CLI ───────────────────────────────────────────────────────────────────

function runCLI(args) {
  if (args[0] === '--dir') {
    if (!args[1] || args[1].startsWith('--')) throw new Error('--dir requires a dedicated mail data directory');
    dataDir = path.resolve(args[1]);
    if (dataDir === path.dirname(dataDir)) throw new Error('Use a dedicated mail data directory');
    EMAILS_FILE = path.join(dataDir, 'emails.json');
    SETTINGS_FILE = path.join(dataDir, 'settings.json');
    args = args.slice(2);
  }
  const [mode = '--status', ...values] = args;
  const previewFlags = ['--preview', '--dry-run', '--send'];
  if (mode === '--inbox' && values.includes('--dry-run')) {
    throw new Error('--dry-run is only supported for compose');
  }
  switch (mode.slice(2)) {
    case 'inbox': {
      if (values[0] === '--read' && values.length === 2) {
        markAsRead(values[1]);
      } else if (values[0] === '--delete') {
        if (values.length !== 3 || !values[1] || values[1].startsWith('--') || values[2] !== '--confirm-delete') {
          throw new Error('Deletion requires --inbox --delete <id> --confirm-delete');
        }
        deleteEmail(values[1]);
      } else {
        if (values.some(value => value !== '--unread' && !/^\d+$/.test(value))) throw new Error('Invalid inbox option');
        const count = Math.min(1000, Number(values.find(value => /^\d+$/.test(value)) || 10));
        showInbox(count, values.includes('--unread'));
      }
      break;
    }
    case 'search': {
      const [query] = values;
      if (!query) {
        console.log('Usage: email-manager.js --search <query>');
      } else {
        searchEmails(query);
      }
      break;
    }
    case 'compose': {
      const flag = values[0];
      const prefixed = previewFlags.includes(flag);
      const [to, subject, body = '', ...tail] = prefixed ? values.slice(1) : values;
      if (!to || !subject || to.startsWith('--') || tail.some(option => !previewFlags.includes(option))) {
        throw new Error('Usage: --compose [--preview] <to> <subject> [body]');
      }
      composeEmail(to, subject, previewFlags.includes(body) ? '' : body,
        prefixed || previewFlags.includes(body) || tail.length > 0);
      break;
    }
    case 'thread':
      showThread(values[0]);
      break;
    case 'status':
      showStatus();
      break;
    case 'clean-settings': {
      if (values.length !== 1 || values[0] !== '--confirm') throw new Error('Use --clean-settings --confirm to remove legacy settings fields');
      const settings = loadJSON(SETTINGS_FILE, null);
      if (settings) saveJSON(SETTINGS_FILE, typeof settings.sender === 'string' ? { sender: settings.sender } : {});
      break;
    }
    default:
      throw new Error(`Unknown mail operation: ${mode}`);
  }
}

if (require.main === module) {
  try { runCLI(process.argv.slice(2)); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
