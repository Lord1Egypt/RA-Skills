#!/usr/bin/env node
/**
 * Smart Backup & Sync — local file copies and digest verification
 * 
 * Modes:
 *   --backup <source> <destination>          → Create backup
 *   --backup --dry-run <source> <dest>       → Preview backup without creating
 *   --sync <source> <destination>            → Sync files between locations
 *   --sync --dry-run <source> <dest>         → Preview sync
 *   --verify <backup_file>                   → Verify backup integrity
 *   --dedup <dir>                            → Content-aware deduplication
 *   --list                                   → List available backups
 *   --restore <backup_dir> <destination>     → Restore from backup
 *   --status                                 → Backup status overview
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const WORKSPACE = (() => {
  if (process.env.BACKUP_DIR) return process.env.BACKUP_DIR;
  let dir = __dirname;
  for (let i = 0; i < 10; i++) {
    if (fs.existsSync(path.join(dir, 'MEMORY.md'))) return dir;
    dir = path.resolve(dir, '..');
  }
  return path.resolve(__dirname, '..', '..');
})();

let BACKUP_DIR = path.join(WORKSPACE, 'backups', 'smart-backups');
const HASH_DIR = path.join(WORKSPACE, 'memory', 'backup-hashes');

function ensureDir(dir) {
  checkedPath(dir, true);
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
}

function checkedPath(target, directory = false) {
  const absolute = path.resolve(target);
  const { root } = path.parse(absolute);
  const components = absolute.slice(root.length).split(path.sep).filter(Boolean);
  let current = root;
  for (const [index, component] of components.entries()) {
    current = path.join(current, component);
    const stat = fs.lstatSync(current, { throwIfNoEntry: false });
    if (!stat) break;
    const needsDirectory = index < components.length - 1 || directory;
    if (needsDirectory ? !stat.isDirectory() : !stat.isFile() || stat.nlink !== 1) {
      throw new Error(`Unexpected file type or linked path: ${current}`);
    }
  }
  return absolute;
}

function containedPath(root, relative) {
  const components = relative.split('/');
  if (components.some(part => !part || part === '.' || part === '..' ||
      /[\\:\x00-\x1f<>|?*"]|[. ]$/.test(part) ||
      /^(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)/i.test(part))) {
    throw new Error('Invalid backup entry path');
  }
  return checkedPath(path.join(root, ...components));
}

function rootPair(source, destination, allowNestedDestination = false) {
  const src = checkedPath(source, true);
  const dst = checkedPath(destination, true);
  if (!fs.existsSync(src)) throw new Error(`Source does not exist: ${src}`);
  const isOutside = relative => relative === '..' || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative);
  if (!isOutside(path.relative(dst, src)) || (!allowNestedDestination && !isOutside(path.relative(src, dst)))) {
    throw new Error('Source and destination must be separate directory trees');
  }
  return [src, dst];
}

function copyChecked(source, destination, overwrite = false) {
  checkedPath(source);
  checkedPath(destination);
  ensureDir(path.dirname(destination));
  if (!overwrite) {
    fs.copyFileSync(source, destination, fs.constants.COPYFILE_EXCL);
    return;
  }
  const temporary = `${destination}.tmp-${crypto.randomUUID()}`;
  try {
    fs.copyFileSync(source, temporary, fs.constants.COPYFILE_EXCL);
    fs.renameSync(temporary, destination);
  } finally {
    fs.rmSync(temporary, { force: true });
  }
}

function loadJSON(file, fallback) {
  try {
    const data = fs.readFileSync(file, 'utf8');
    return JSON.parse(data);
  } catch { return fallback || {}; }
}

function saveJSON(file, data) {
  ensureDir(path.dirname(file));
  checkedPath(file);
  const temporary = `${file}.tmp-${crypto.randomUUID()}`;
  try {
    fs.writeFileSync(temporary, JSON.stringify(data, null, 2), { flag: 'wx', mode: 0o600 });
    fs.renameSync(temporary, file);
  } finally {
    fs.rmSync(temporary, { force: true });
  }
}

function getToday() {
  return new Date().toISOString().split('T')[0];
}

function getFileHash(filepath) {
  const fd = fs.openSync(checkedPath(filepath), fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW ?? 0));
  try {
    if (!fs.fstatSync(fd).isFile()) throw new Error('Expected a regular file');
    const buffer = Buffer.alloc(64 * 1024);
    const hash = crypto.createHash('sha256');
    let bytes;
    while ((bytes = fs.readSync(fd, buffer)) > 0) hash.update(buffer.subarray(0, bytes));
    return hash.digest('hex');
  } finally {
    fs.closeSync(fd);
  }
}

function formatBytes(bytes) {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

function collectFiles(dir, skipDirs = ['.git', 'node_modules', '.cache', '.npm'], excluded = null) {
  const files = [];
  checkedPath(dir, true);
  if (!fs.existsSync(dir)) return files;
  
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    if (excluded && path.relative(fullPath, excluded) === '') continue;
    if (entry.isDirectory()) {
      if (!skipDirs.includes(entry.name)) {
        files.push(...collectFiles(fullPath, skipDirs, excluded));
      }
    } else if (entry.isFile()) {
      const stat = fs.lstatSync(fullPath);
      if (stat.isFile() && stat.nlink === 1) files.push({ path: fullPath, name: entry.name, size: stat.size });
    }
  }
  return files;
}

// ─── BACKUP ────────────────────────────────────────────────────────────────

function createBackup(source, destination, dryRun = false) {
  [source, destination] = rootPair(source, destination, true);
  const sourceFiles = collectFiles(source, undefined, destination);
  const timestamp = getToday() + '-' + Date.now();
  const backupName = `backup-${timestamp}`;
  const backupPath = path.join(destination, backupName);
  
  if (dryRun) {
    console.log(`[smart-backup] Would backup ${sourceFiles.length} files:`);
    console.log(`  Source: ${source}`);
    console.log(`  Destination: ${backupPath}`);
    const totalSize = sourceFiles.reduce((s, f) => s + f.size, 0);
    console.log(`  Total size: ${formatBytes(totalSize)}`);
    return { dryRun: true, fileCount: sourceFiles.length, totalSize };
  }
  
  ensureDir(destination);
  fs.mkdirSync(backupPath, { mode: 0o700 });
  
  // Create manifest
  const manifest = {
    schemaVersion: 2,
    name: backupName,
    source,
    created: getToday(),
    fileCount: sourceFiles.length,
    totalSize: sourceFiles.reduce((s, f) => s + f.size, 0),
    files: []
  };
  
  let copied = 0;
  for (const file of sourceFiles) {
    const relPath = path.relative(source, file.path).split(path.sep).join('/');
    const destPath = containedPath(path.join(backupPath, 'files'), relPath);
    copyChecked(file.path, destPath);
    manifest.files.push({ path: relPath, size: fs.statSync(destPath).size, hash: getFileHash(destPath) });
    copied++;
  }
  
  saveJSON(path.join(backupPath, 'manifest.json'), manifest);
  
  console.log(`[smart-backup] ✅ Backed up ${copied} files to ${backupPath}`);
  console.log(`[smart-backup] Total size: ${formatBytes(manifest.totalSize)}`);
  return manifest;
}

// ─── INCREMENTAL BACKUP ───────────────────────────────────────────────────

function loadHashManifest(source) {
  const key = crypto.createHash('sha256').update(source).digest('hex');
  const file = path.join(HASH_DIR, `${key}.json`);
  return loadJSON(checkedPath(file), {});
}

function saveHashManifest(source, hashes) {
  const key = crypto.createHash('sha256').update(source).digest('hex');
  ensureDir(HASH_DIR);
  const file = path.join(HASH_DIR, `${key}.json`);
  saveJSON(file, hashes);
}

function createIncrementalBackup(source, destination, fromManifest = null, dryRun = false) {
  [source, destination] = rootPair(source, destination, true);
  const sourceFiles = collectFiles(source, undefined, destination);
  const timestamp = getToday() + '-' + Date.now();
  const backupName = `backup-${timestamp}-incr`;
  const backupPath = path.join(destination, backupName);
  
  // Load previous hashes
  const prevHashes = fromManifest ? Object.fromEntries(
    readBackupManifest(path.dirname(fromManifest), fromManifest).map(entry => [
      containedPath(source, entry.relative), { hash: entry.hash }
    ])
  ) : loadHashManifest(source);
  
  // Find changed/new files
  const changedFiles = [];
  let unchangedCount = 0;
  
  for (const file of sourceFiles) {
    const currentHash = getFileHash(file.path);
    const prevHash = prevHashes[file.path];
    
    if (!prevHash || prevHash.hash !== currentHash) {
      changedFiles.push({ ...file, currentHash });
    } else {
      unchangedCount++;
    }
  }
  
  if (dryRun) {
    console.log(`[smart-backup] Incremental backup (dry-run):`);
    console.log(`  Source: ${source}`);
    console.log(`  Files to backup: ${changedFiles.length}`);
    console.log(`  Unchanged (skipped): ${unchangedCount}`);
    const totalSize = changedFiles.reduce((s, f) => s + f.size, 0);
    console.log(`  Size to backup: ${formatBytes(totalSize)}`);
    return { dryRun: true, fileCount: changedFiles.length, unchangedCount, totalSize };
  }
  
  if (changedFiles.length === 0) {
    console.log(`[smart-backup] No changes detected. Skipping backup (${unchangedCount} files unchanged).`);
    return { changed: 0, unchanged: unchangedCount };
  }
  
  ensureDir(destination);
  fs.mkdirSync(backupPath, { mode: 0o700 });
  
  // Copy only changed files
  let copied = 0;
  const manifestFiles = [];
  for (const file of changedFiles) {
    const relPath = path.relative(source, file.path).split(path.sep).join('/');
    const destPath = containedPath(path.join(backupPath, 'files'), relPath);
    copyChecked(file.path, destPath);
    const hash = getFileHash(destPath);
    if (hash !== file.currentHash) throw new Error(`Source changed during backup: ${relPath}`);
    manifestFiles.push({ path: relPath, size: fs.statSync(destPath).size, hash });
    copied++;
  }
  
  // Save manifest
  const manifest = {
    schemaVersion: 2,
    name: backupName,
    source,
    type: 'incremental',
    created: getToday(),
    fileCount: copied,
    unchangedCount,
    totalSize: changedFiles.reduce((s, f) => s + f.size, 0),
    files: manifestFiles
  };
  saveJSON(path.join(backupPath, 'manifest.json'), manifest);
  
  // Update hash manifest
  const newHashes = { ...prevHashes };
  for (const file of sourceFiles) {
    newHashes[file.path] = { hash: getFileHash(file.path), mtime: fs.statSync(file.path).mtimeMs };
  }
  saveHashManifest(source, newHashes);
  
  console.log(`[smart-backup] ✅ Incremental backup: ${copied} files (${formatBytes(manifest.totalSize)})`);
  console.log(`[smart-backup]   Skipped ${unchangedCount} unchanged files`);
  return manifest;
}

// ─── SYNC ──────────────────────────────────────────────────────────────────

function syncFiles(source, destination, dryRun = false, deleteAllowed = false, forceMode = false) {
  [source, destination] = rootPair(source, destination);
  const sourceFiles = collectFiles(source);
  const destFiles = collectFiles(destination);
  
  const sourceMap = new Map();
  for (const f of sourceFiles) {
    const relPath = path.relative(source, f.path);
    sourceMap.set(relPath, f);
  }
  
  const destMap = new Map();
  for (const f of destFiles) {
    const relPath = path.relative(destination, f.path);
    destMap.set(relPath, f);
  }
  
  const toCopy = [];
  const toUpdate = [];
  const toDelete = [];
  
  // Find new and updated files
  for (const [relPath, sourceFile] of sourceMap) {
    const destFile = destMap.get(relPath);
    if (!destFile) {
      toCopy.push(sourceFile);
    } else if (getFileHash(sourceFile.path) !== getFileHash(destFile.path)) {
      toUpdate.push({ source: sourceFile, dest: destFile });
    }
  }
  
  // Find files to delete (in dest but not in source)
  for (const [relPath] of destMap) {
    if (!sourceMap.has(relPath)) {
      toDelete.push({ path: path.join(destination, relPath) });
    }
  }
  
  if (dryRun) {
    console.log(`[smart-backup] Sync preview:\n`);
    console.log(`  New files: ${toCopy.length}`);
    for (const f of toCopy.slice(0, 5)) console.log(`    + ${f.path}`);
    console.log(`  Updated files: ${toUpdate.length}`);
    for (const f of toUpdate.slice(0, 5)) console.log(`    ~ ${f.source.path}`);
    console.log(`  To delete: ${toDelete.length}`);
    for (const f of toDelete.slice(0, 5)) console.log(`    - ${f.path}`);
    return { dryRun: true };
  }
  
  // Perform sync
  for (const file of sourceFiles) checkedPath(path.join(destination, path.relative(source, file.path)));
  for (const file of toCopy) {
    const relPath = path.relative(source, file.path);
    const destPath = path.join(destination, relPath);
    copyChecked(file.path, destPath);
  }
  
  if (forceMode) {
    for (const file of toUpdate) copyChecked(file.source.path, file.dest.path, true);
  } else if (toUpdate.length) {
    console.log(`Skipping ${toUpdate.length} existing files (use --force after reviewing a dry run)`);
  }
  
  if (deleteAllowed) {
    if (forceMode) {
      // Delete all files unconditionally, logging each one
      for (const file of toDelete) {
        console.log(`[smart-backup] DELETED: ${file.path}`);
        fs.unlinkSync(checkedPath(file.path));
      }
    } else {
      // List what would be deleted, require explicit --delete to proceed
      if (toDelete.length > 0) {
        console.log(`[smart-backup] WARNING: ${toDelete.length} file(s) would be deleted:\n`);
        for (const file of toDelete) {
          console.log(`  - ${file.path}`);
        }
        console.log(`  Use --force to delete, or --no-delete (default) to skip.`);
      }
    }
  } else {
    if (toDelete.length > 0) {
      console.log(`[smart-backup] WARNING: ${toDelete.length} file(s) found in destination but not in source (skipping deletion, use --delete to enable).`);
    }
  }
  
  console.log(`[smart-backup] Synced: ${toCopy.length} new, ${forceMode ? toUpdate.length : 0} updated, ${forceMode && deleteAllowed ? toDelete.length : 0} deleted`);
}

// ─── VERIFY ────────────────────────────────────────────────────────────────

function readBackupManifest(backupRoot, manifestPath = path.join(backupRoot, 'manifest.json')) {
  checkedPath(backupRoot, true);
  const file = checkedPath(manifestPath);
  if (fs.statSync(file).size > 32 * 1024 * 1024) throw new Error('Backup manifest is too large');
  const manifest = JSON.parse(fs.readFileSync(file, 'utf8'));
  if (!Array.isArray(manifest.files) || (manifest.schemaVersion !== undefined && manifest.schemaVersion !== 2)) {
    throw new Error('Invalid backup manifest');
  }
  const modern = manifest.schemaVersion === 2;
  const seen = new Set();
  const entries = manifest.files.map(entry => {
    if (typeof entry?.path !== 'string' || typeof entry.hash !== 'string' ||
        !(modern ? /^[a-f0-9]{64}$/ : /^(?:[a-f0-9]{16}|[a-f0-9]{64})$/).test(entry.hash)) {
      throw new Error('Invalid backup entry');
    }
    let relative = entry.path;
    if (!modern) {
      if (typeof manifest.source !== 'string' || !manifest.source) throw new Error('Invalid legacy backup path');
      const parser = /^[a-z]:/i.test(manifest.source) || manifest.source.includes('\\') || entry.path.includes('\\')
        ? path.win32 : path.posix;
      if (parser.isAbsolute(manifest.source) !== parser.isAbsolute(entry.path)) throw new Error('Invalid legacy backup path');
      relative = parser.relative(manifest.source, entry.path).split(parser.sep).join('/');
    }
    const source = containedPath(modern ? path.join(backupRoot, 'files') : backupRoot, relative);
    const key = relative.toLowerCase();
    if (seen.has(key) || (!modern && key === 'manifest.json')) throw new Error('Conflicting backup entries');
    seen.add(key);
    return { relative, source, hash: entry.hash };
  });
  for (const { relative } of entries) {
    const components = relative.toLowerCase().split('/');
    while (components.length > 1) {
      components.pop();
      if (seen.has(components.join('/'))) throw new Error('Conflicting backup entries');
    }
  }
  if (entries.some(entry => entry.hash.length === 16)) {
    console.warn('[smart-backup] Legacy backup: integrity checks use a truncated digest');
  }
  return entries;
}

function verifyBackup(backupFile) {
  const entries = readBackupManifest(backupFile);
  let verified = 0;
  let failed = 0;
  
  for (const file of entries) {
    const restoredPath = file.source;
    if (!fs.existsSync(restoredPath)) {
      console.log(`  ❌ Missing: ${file.relative}`);
      failed++;
      continue;
    }
    
    const restoredHash = getFileHash(restoredPath);
    if (restoredHash.slice(0, file.hash.length) === file.hash) {
      verified++;
    } else {
      console.log(`  ❌ Hash mismatch: ${file.relative}`);
      failed++;
    }
  }
  
  console.log(`[smart-backup] Verification: ${verified} OK, ${failed} failed`);
  if (failed) process.exitCode = 1;
}

// ─── LIST ──────────────────────────────────────────────────────────────────

function listBackups() {
  ensureDir(BACKUP_DIR);
  const backups = fs.readdirSync(BACKUP_DIR, { withFileTypes: true })
    .filter(entry => entry.isDirectory() && entry.name.startsWith('backup-')).map(entry => entry.name);
  
  if (backups.length === 0) {
    console.log('[smart-backup] No backups found.');
    return;
  }
  
  console.log(`[smart-backup] Backups (${backups.length}):\n`);
  console.log(`${'Name'.padEnd(30)} ${'Date'.padEnd(12)} ${'Files'.padEnd(8)} ${'Size'.padEnd(12)}`);
  console.log('-'.repeat(65));
  
  for (const name of backups) {
    const manifestPath = checkedPath(path.join(BACKUP_DIR, name, 'manifest.json'));
    if (!fs.existsSync(manifestPath)) continue;
    const manifest = loadJSON(manifestPath, {});
    const size = manifest.totalSize || 0;
    console.log(`${name.padEnd(30)} ${(manifest.created || 'unknown').padEnd(12)} ${String(manifest.fileCount || 0).padEnd(8)} ${formatBytes(size).padEnd(12)}`);
  }
}

// ─── RESTORE ───────────────────────────────────────────────────────────────

function restoreBackup(backupFile, destination, forceMode = false) {
  [backupFile, destination] = rootPair(backupFile, destination);
  const entries = readBackupManifest(backupFile).map(entry => ({
    ...entry, destination: containedPath(destination, entry.relative)
  }));
  for (const entry of entries) {
    if (getFileHash(entry.source).slice(0, entry.hash.length) !== entry.hash) {
      throw new Error(`Backup integrity check failed: ${entry.relative}`);
    }
  }
  let restored = 0;
  let overwritten = 0;
  let skipped = 0;
  
  for (const { source: sourcePath, destination: destPath } of entries) {
    
    if (fs.existsSync(destPath)) {
      if (forceMode) {
        console.log(`[smart-backup] OVERWRITE: ${destPath}`);
        copyChecked(sourcePath, destPath, true);
        overwritten++;
      } else {
        console.log(`[smart-backup] WARNING: Skipping existing file (use --force to overwrite): ${destPath}`);
        skipped++;
      }
    } else {
      copyChecked(sourcePath, destPath);
      restored++;
    }
  }
  
  let msg = `[smart-backup] ✅ Restored ${restored} files to ${destination}`;
  if (overwritten > 0) msg += `, ${overwritten} overwritten`;
  if (skipped > 0) msg += `, ${skipped} skipped (existing)`;
  console.log(msg);
}

// ─── DEDUP ─────────────────────────────────────────────────────────────────

function findDuplicates(dir) {
  const files = collectFiles(dir);
  const hashMap = new Map();
  
  for (const file of files) {
    const hash = getFileHash(file.path);
    if (!hash) continue;
    if (!hashMap.has(hash)) hashMap.set(hash, []);
    hashMap.get(hash).push(file);
  }
  
  const duplicates = [];
  for (const [hash, files] of hashMap) {
    if (files.length >= 2) {
      duplicates.push({ hash, files, size: files[0].size });
    }
  }
  
  return duplicates;
}

// ─── STATUS ────────────────────────────────────────────────────────────────

function showStatus() {
  ensureDir(BACKUP_DIR);
  const backups = fs.readdirSync(BACKUP_DIR, { withFileTypes: true })
    .filter(entry => entry.isDirectory() && entry.name.startsWith('backup-')).map(entry => entry.name);
  const totalSize = backups.reduce((sum, name) => {
    const manifestPath = checkedPath(path.join(BACKUP_DIR, name, 'manifest.json'));
    if (!fs.existsSync(manifestPath)) return sum;
    const manifest = loadJSON(manifestPath, {});
    return sum + (manifest.totalSize || 0);
  }, 0);
  
  console.log('[smart-backup] Status:\n');
  console.log(`  Backups: ${backups.length}`);
  console.log(`  Total backup size: ${formatBytes(totalSize)}`);
  console.log(`  Backup directory: ${BACKUP_DIR}`);
}

// ─── CLI ───────────────────────────────────────────────────────────────────

const args = process.argv.slice(2);
const operations = new Set(['backup', 'sync', 'verify', 'dedup', 'list', 'restore', 'status']);
const positional = [];
let mode;
let searchQuery = null;
let incremental = false;
let fromManifest = null;
let deleteFlag = false;    // --delete: enable file deletion during sync
let forceFlag = false;      // --force: overwrite existing files (restore) or proceed with deletion (sync)

for (let i = 0; i < args.length; i++) {
  const arg = args[i];
  if (arg.startsWith('--') && operations.has(arg.slice(2))) {
    if (mode) throw new Error('Select one backup operation');
    mode = arg.slice(2);
  } else if (arg === '--dry-run') searchQuery = 'dryrun';
  else if (arg === '--incr') incremental = true;
  else if (arg === '--from-manifest' && args[i + 1] && !args[i + 1].startsWith('--')) fromManifest = args[++i];
  else if (arg === '--dir' && args[i + 1] && !args[i + 1].startsWith('--')) BACKUP_DIR = path.resolve(args[++i]);
  else if (arg === '--delete') deleteFlag = true;
  else if (arg === '--no-delete') deleteFlag = false;
  else if (arg === '--force') forceFlag = true;
  else if (!arg.startsWith('--')) positional.push(arg);
  else throw new Error(`Invalid option: ${arg}`);
}

mode ??= 'status';
if ((mode === 'backup' && ![1, 2].includes(positional.length)) ||
    (['restore', 'sync'].includes(mode) && positional.length !== 2) ||
    (mode === 'verify' && positional.length !== 1) ||
    (mode === 'dedup' && positional.length !== 1) ||
    (['list', 'status'].includes(mode) && positional.length) ||
    (searchQuery && !['backup', 'sync'].includes(mode))) {
  throw new Error(`Invalid arguments for --${mode}`);
}
switch (mode) {
  case 'backup': {
    const [source, dest = BACKUP_DIR] = positional;
    if (!source || !dest) {
      console.log('Usage: smart-backup.js --backup <source> <destination>');
    } else {
      if (incremental) {
        createIncrementalBackup(source, dest, fromManifest, searchQuery === 'dryrun');
      } else {
        createBackup(source, dest, searchQuery === 'dryrun');
      }
    }
    break;
  }
  case 'sync': {
    const [source, dest] = positional;
    if (!source || !dest) {
      console.log('Usage: smart-backup.js --sync <source> <destination>');
    } else {
      syncFiles(source, dest, searchQuery === 'dryrun', deleteFlag, forceFlag);
    }
    break;
  }
  case 'verify': {
    verifyBackup(positional[0]);
    break;
  }
  case 'dedup': {
    const dups = findDuplicates(positional[0]);
    console.log(`[smart-backup] Found ${dups.length} groups of duplicate files:\n`);
    for (const d of dups.slice(0, 5)) {
      console.log(`  ${d.files.length} files (${formatBytes(d.size)})`);
      for (const f of d.files) console.log(`    → ${f.path}`);
    }
    break;
  }
  case 'list':
    listBackups();
    break;
  case 'restore': {
    const [backup, dest] = positional;
    if (!backup || !dest) {
      console.log('Usage: smart-backup.js --restore <backup> <destination>');
    } else {
      restoreBackup(backup, dest, forceFlag);
    }
    break;
  }
  default:
    showStatus();
    break;
}
