// Shared helpers for llm-wiki-vault scripts. No dependencies.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

export function expandHome(p) {
  if (!p) return p;
  return p.startsWith('~/') ? path.join(os.homedir(), p.slice(2)) : p;
}

export function loadConfig(file) {
  const here = path.dirname(fileURLToPath(import.meta.url));
  const candidates = [file, process.env.VAULT_CONFIG,
    path.join(process.cwd(), 'vault.config.json'),
    path.join(here, '..', 'vault.config.json')].filter(Boolean);
  const found = candidates.find((f) => fs.existsSync(f));
  if (!found) throw new Error('No config. Copy config.example.json to vault.config.json and set vault.');
  const cfg = JSON.parse(fs.readFileSync(found, "utf8"));
  if (!cfg.vault) throw new Error("config.vault is required");
  cfg.vault = path.resolve(expandHome(cfg.vault));
  cfg.rawDir = cfg.rawDir || 'raw';
  cfg.maintenanceDir = cfg.maintenanceDir || '00 Inbox/Maintenance';
  cfg.excludeDirs = cfg.excludeDirs || [];
  cfg.indexDirs = cfg.indexDirs || [];
  cfg.hubs = cfg.hubs || [];
  cfg.themes = cfg.themes || [];
  cfg.locale = cfg.locale || 'en';
  return cfg;
}

export function walkMd(dir, opts) {
  opts = opts || {};
  const out = [];
  const depth = opts.depth == null ? Infinity : opts.depth;
  const root = opts.root || dir;
  const exclude = new Set((opts.excludeDirs || []).map((d) => path.resolve(root, d)));
  const walk = (d, level) => {
    if (!fs.existsSync(d)) return;
    for (const ent of fs.readdirSync(d, { withFileTypes: true })) {
      if (ent.name.startsWith('.')) continue;
      const abs = path.join(d, ent.name);
      if (ent.isDirectory()) {
        if (exclude.has(abs)) continue;
        if (level < depth) walk(abs, level + 1);
      } else if (ent.name.endsWith('.md')) out.push(abs);
    }
  };
  walk(dir, 0);
  return out;
}

export function parseFrontmatter(text) {
  const o = {};
  if (!text.startsWith('---')) return o;
  const end = text.indexOf('\n---', 3);
  if (end < 0) return o;
  for (const line of text.slice(3, end).split('\n')) {
    const m = line.match(/^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$/);
    if (!m) continue;
    let v = m[2].trim();
    if (v.startsWith('[') && v.endsWith(']')) {
      v = v.slice(1, -1).split(',').map(stripQuotes).filter(Boolean);
    } else v = stripQuotes(v);
    o[m[1]] = v;
  }
  return o;
}

function stripQuotes(s) {
  let v = String(s).trim();
  if (v.charAt(0) === String.fromCharCode(34) || v.charAt(0) === String.fromCharCode(39)) v = v.slice(1);
  const n = v.length;
  if (n && (v.charAt(n - 1) === String.fromCharCode(34) || v.charAt(n - 1) === String.fromCharCode(39))) v = v.slice(0, -1);
  return v;
}

export function stripFrontmatter(text) {
  if (!text.startsWith('---')) return text;
  const end = text.indexOf('\n---', 3);
  if (end < 0) return text;
  return text.slice(end + 4).replace(/^\n/, '');
}

export function firstHeading(body) {
  for (const l of body.split('\n')) {
    const m = l.match(/^#\s+(.+)$/);
    if (m) return m[1].trim();
  }
  return '';
}

export function firstPara(body) {
  for (const raw of body.split('\n')) {
    let l = raw.trim();
    if (!l) continue;
    if (/^(-{3,}|\*{3,}|_{3,}|#|>|\||~~~)/.test(l)) continue;
    if (l.startsWith('```')) continue;
    l = l.replace(/^[-*+]\s+/, '').replace(/^\d+\.\s+/, '');
    const clean = l.replace(/\[\[([^\]|]+)(\|[^\]]+)?\]\]/g, '$1')
      .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
      .replace(/[*_`]/g, '').trim();
    if (clean) return clean.length > 80 ? clean.slice(0, 79) + String.fromCharCode(8230) : clean;
  }
  return '';
}

export function oneLine(s) {
  return String(s == null ? '' : s).replace(/\|/g, '\\|').replace(/\s+/g, ' ').trim();
}

export function today() {
  return new Date().toLocaleDateString('en-CA');
}

export function writeIfChanged(file, content) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const prev = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '';
  if (prev === content) return false;
  fs.writeFileSync(file, content);
  return true;
}

export function rel(base, abs) {
  return path.relative(base, abs).split(path.sep).join('/');
}