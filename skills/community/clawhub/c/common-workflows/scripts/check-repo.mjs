#!/usr/bin/env node
/**
 * Checks a repository against the common-workflows rules and settings.
 *
 *   node check-repo.mjs [folder] [--json]     the folder defaults to the current one
 *
 * Each line of the output is one check:
 *   PASS  it holds
 *   FAIL  a file is missing, broken or contradicts another one
 *   WARN  it differs from the shape or from a setting; read it and decide
 *   SKIP  the setting turns it off, or there is nothing to compare
 *
 * Exit code: 0 with no FAIL, 1 with at least one, 2 when the folder is not in a
 * git repository. The script only reads files and runs read-only git commands.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadConfig, REPO_FILE } from './config.mjs';

const args = process.argv.slice(2);
if (args.includes('-h') || args.includes('--help')) {
  console.log('Usage: node check-repo.mjs [folder] [--json]');
  process.exit(0);
}
const start = resolve(args.find((arg) => !arg.startsWith('-')) ?? '.');

/** Runs git and returns its output, or null when the command fails. */
function git(folder, ...command) {
  try {
    return execFileSync('git', command, { cwd: folder, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
  } catch {
    return null;
  }
}

const top = existsSync(start) ? git(start, 'rev-parse', '--show-toplevel') : null;
if (!top) {
  console.error(`${start} is not in a git repository. Run "git init" there first.`);
  process.exit(2);
}

const { settings, problems } = loadConfig(top);
const results = [];
const add = (level, part, message) => results.push({ level, part, message });
const at = (...names) => join(top, ...names);
const has = (...names) => existsSync(at(...names));
const read = (...names) => readFileSync(at(...names), 'utf8').replace(/^\uFEFF/, '').replace(/\r\n/g, '\n');
const isDate = (value) => /^\d{4}-\d{2}-\d{2}$/.test(value);

/** Markdown without its fenced code blocks, whose lines can look like headings. */
function withoutCode(markdown) {
  let fence = null;
  return markdown.split('\n').filter((line) => {
    const mark = line.match(/^\s*(`{3,}|~{3,})/)?.[1];
    if (fence) {
      if (mark && mark[0] === fence[0] && mark.length >= fence.length && line.trim() === mark) fence = null;
      return false;
    }
    if (mark) fence = mark;
    return !mark;
  }).join('\n');
}

const remote = git(top, 'remote', 'get-url', 'origin')?.match(/[:/]([^/:]+)\/([^/]+?)(?:\.git)?\/?$/);
const owner = remote?.[1] ?? null;
const repo = remote?.[2] ?? null;

function siteAddress() {
  if (settings.site.url) return settings.site.url.replace(/\/*$/, '/');
  if (settings.host !== 'github' || !owner) return null;
  const domain = `${owner.toLowerCase()}.github.io`;
  return repo.toLowerCase() === domain ? `https://${domain}/` : `https://${domain}/${repo}/`;
}

function manifestVersion() {
  if (has('package.json')) {
    try {
      return { file: 'package.json', version: JSON.parse(read('package.json')).version ?? null };
    } catch (error) {
      return { file: 'package.json', error: error.message };
    }
  }
  for (const [file, tables] of [['pyproject.toml', ['project', 'tool.poetry']], ['Cargo.toml', ['package', 'workspace.package']]]) {
    if (!has(file)) continue;
    let table = '';
    for (const line of read(file).split('\n')) {
      const heading = line.match(/^\s*\[([^[\]]+)\]/);
      if (heading) table = heading[1].trim();
      const version = tables.includes(table) && line.match(/^\s*version\s*=\s*["']([^"']+)["']/);
      if (version) return { file, version: version[1] };
    }
    return { file, version: null };
  }
  if (has('pubspec.yaml')) {
    return { file: 'pubspec.yaml', version: read('pubspec.yaml').match(/^version:\s*["']?([^\s"'#]+)/m)?.[1] ?? null };
  }
  return null;
}

const checks = {
  gitignore() {
    if (!has('.gitignore')) return add('FAIL', 'gitignore', '.gitignore is missing');
    const files = [
      '.gitignore', 'README.md', 'LICENSE', 'TODO.md', 'CHANGELOG.md', 'icon.png', 'assets/logo.svg', 'assets/icon.svg',
      'docs/index.md', 'docs/_config.yml', 'docs/_data/menu.yml', '.github/workflows/pages.yml', REPO_FILE,
    ].filter((file) => has(file));
    const ignored = git(top, 'check-ignore', '--no-index', ...files);
    if (ignored) add('FAIL', 'gitignore', `ignored by git, so never committed: ${ignored.split('\n').join(', ')}`);
    else add('PASS', 'gitignore', 'no file the repository needs is ignored');
  },

  manifest() {
    const manifest = manifestVersion();
    if (!manifest) return add('SKIP', 'manifest', 'no package.json, pyproject.toml, Cargo.toml or pubspec.yaml');
    if (manifest.error) return add('FAIL', 'manifest', `${manifest.file} cannot be read: ${manifest.error}`);
    if (!manifest.version) return add('SKIP', 'manifest', `${manifest.file} states no version`);
    const logged = has('CHANGELOG.md') && changelogHeadings().find((heading) => /^v?\d+\.\d/.test(heading) && !isDate(heading));
    if (!logged) return add('PASS', 'manifest', `${manifest.file} has version ${manifest.version}`);
    if (logged.replace(/^v/, '') === manifest.version) add('PASS', 'manifest', `${manifest.file} and CHANGELOG.md both say ${manifest.version}`);
    else add('FAIL', 'manifest', `${manifest.file} says ${manifest.version}, but the newest version in CHANGELOG.md is ${logged}`);
  },

  license() {
    const file = ['LICENSE', 'LICENSE.md', 'LICENSE.txt', 'COPYING'].find((name) => has(name));
    if (!file) return add('FAIL', 'license', 'LICENSE is missing');
    const lines = read(file).split('\n').map((line) => line.trim());
    const name = lines.find(Boolean) ?? 'an empty file';
    const holders = lines
      .map((line) => line.match(/^copyright\s+(?:(?:\(c\)|\u00a9)\s*)?(?:\d{4}(?:\s*[-,\u2013]\s*(?:\d{4}|present))*,?\s+)(.+)$/i)?.[1])
      .filter((holder) => holder && !/^Free Software Foundation/.test(holder))
      .map((holder) => holder.replace(/\.?\s*All rights reserved\.?$/i, '').trim());
    const key = Object.keys(settings.license.holders).find((entry) => entry.toLowerCase() === owner?.toLowerCase());
    const expected = key ? settings.license.holders[key] : settings.license.holder;
    if (!holders.length) {
      if (/^(MIT|ISC|BSD)\b/i.test(name)) return add('FAIL', 'license', `${file} (${name}) has no copyright line with a year and a holder`);
      return add('PASS', 'license', `${file}: ${name}. Its text names no holder`);
    }
    if (expected && !holders.includes(expected)) {
      return add('WARN', 'license', `${file} is held by ${holders.join(', ')}; the settings give ${expected}${key || !owner ? '' : ` (name ${owner} in license.holders when it has its own holder)`}`);
    }
    add('PASS', 'license', `${file}: ${name}, held by ${holders.join(', ')}`);
  },

  readme() {
    if (!has('README.md')) return add('FAIL', 'readme', 'README.md is missing');
    const markdown = withoutCode(read('README.md'));
    const [intro] = markdown.split(/^## /m, 1);
    if (/^# \S/m.test(intro)) add('PASS', 'readme', 'opens with a title');
    else add('FAIL', 'readme', 'has no level-1 title before its first section');

    if (settings.parts.site && settings.readme.links !== 'none') {
      const pattern = settings.readme.links === 'plain'
        ? /\[(?:read the )?doc(?:s|umentation)\]\(([^)\s]+)\)/i
        : /`Ctrl \+ click` to \[read the docs\]\(([^)\s]+)\)/;
      const link = intro.match(pattern)?.[1];
      const address = siteAddress();
      if (!link) add('FAIL', 'readme', 'has no link to the docs between the title and the first section');
      else if (address && /^https?:/.test(link) && !link.startsWith(address)) add('FAIL', 'readme', `links to ${link}, but the site's address is ${address}`);
      else add('PASS', 'readme', `links to the docs at ${link}`);
    }

    const first = markdown.match(/^## (.+)$/m)?.[1].trim();
    if (first && /^getting started$/i.test(first)) add('PASS', 'readme', 'its first section is "Getting Started"');
    else add('FAIL', 'readme', first ? `its first section is "${first}", not "Getting Started"` : 'has no "Getting Started" section');
  },

  todo() {
    if (!has('TODO.md')) return add('FAIL', 'todo', 'TODO.md is missing');
    const sections = withoutCode(read('TODO.md')).split(/^## /m).slice(1).map((section) => {
      const [name, ...lines] = section.split('\n');
      const items = [];
      for (const line of lines) {
        if (/^[-*] \[[ x]\] /i.test(line)) items.push({ open: /^[-*] \[ \]/.test(line), text: line });
        else if (items.length && /^\s+\S/.test(line)) items.at(-1).text += `\n${line}`;
      }
      return { name: name.trim(), lines, items };
    });
    const current = sections.find((section) => /^current\b/i.test(section.name));
    const roadmap = sections.filter((section) => section !== current && !/^complete/i.test(section.name));
    const open = [current, ...roadmap].filter(Boolean).flatMap((section) => section.items).filter((item) => item.open);
    const notes = [];
    if (!current) notes.push('it has no "## Current" section');
    const waiting = current?.items.filter((item) => item.open) ?? [];
    if (waiting.length > settings.todo.currentItems) {
      notes.push(`"## Current" holds ${waiting.length} open items, more than ${settings.todo.currentItems}`);
    }
    const unsourced = waiting.filter((item) => !/\n\s+[-*] From: \S/.test(item.text)).length;
    if (unsourced) notes.push(`${unsourced} open item(s) under "## Current" have no nested "- From:" line`);
    const unversioned = roadmap.filter((section) => !section.lines.some((line) => /^Next version: (major|minor|patch|none)\b/i.test(line)));
    if (unversioned.length) notes.push(`no "Next version:" line under ${unversioned.map((section) => `"${section.name}"`).join(', ')}`);
    if (notes.length) add('WARN', 'todo', notes.join('; '));
    else add('PASS', 'todo', `${open.length} open item(s), ${waiting.length} of them current`);
  },

  changelog() {
    if (!has('CHANGELOG.md')) return add('FAIL', 'changelog', 'CHANGELOG.md is missing');
    const headings = changelogHeadings();
    const newest = headings.find((heading) => !/^unreleased$/i.test(heading));
    if (!newest) return add('WARN', 'changelog', 'it has no entry with a version or a date yet');
    const dated = isDate(newest);
    if (!dated && !/^v?\d/.test(newest)) return add('WARN', 'changelog', `its newest entry, "${newest}", is neither a version nor a date`);
    const mode = settings.changelog.mode;
    if (mode !== 'auto' && dated !== (mode === 'dated')) {
      return add('WARN', 'changelog', `its entries are ${dated ? 'dated' : 'versions'}; the settings give "${mode}"`);
    }
    if (dated && !/^> Release mode: dated\b/m.test(read('CHANGELOG.md'))) {
      return add('WARN', 'changelog', 'its entries are dated, but no "> Release mode: dated" line says so');
    }
    add('PASS', 'changelog', `its newest entry is ${newest}`);
  },

  site() {
    if (settings.host !== 'github') {
      if (has('docs', 'index.md') || has('docs', 'README.md')) return add('PASS', 'site', 'docs/ has a first page');
      return add('FAIL', 'site', 'docs/ has no index.md or README.md');
    }
    const folder = at('.github', 'workflows');
    const workflows = existsSync(folder) ? readdirSync(folder).filter((name) => /\.ya?ml$/.test(name)) : [];
    const deploy = workflows.find((name) => /^\s*(?:-\s*)?uses:\s*actions\/deploy-pages@/m.test(read('.github', 'workflows', name)));
    if (!deploy) add('FAIL', 'site', 'no workflow in .github/workflows/ deploys to GitHub Pages');
    else if (!new RegExp(`(^|[\\s\\[,'"])${settings.branch.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}($|[\\s\\],'"])`, 'm').test(read('.github', 'workflows', deploy))) {
      add('WARN', 'site', `${deploy} does not name the branch "${settings.branch}"`);
    } else add('PASS', 'site', `${deploy} deploys the site from "${settings.branch}"`);

    if (settings.site.generator !== 'jekyll') return add('SKIP', 'site', `pages and menu: built by ${settings.site.generator}`);
    const missing = ['index.md', '_config.yml'].filter((name) => !has('docs', name));
    if (missing.length) return add('FAIL', 'site', `docs/ is missing ${missing.join(' and ')}`);
    if (!has('docs', '_data', 'menu.yml')) return add('WARN', 'site', 'docs/_data/menu.yml is missing; fine when the theme brings its own fixed menu');
    const pages = readdirSync(at('docs'), { recursive: true })
      .map((name) => String(name).replaceAll('\\', '/'))
      .filter((name) => name.endsWith('.md') && !name.split('/').some((segment) => /^[_.]/.test(segment)));
    const listed = [...read('docs', '_data', 'menu.yml').matchAll(/^\s*(?:-\s*)?page:\s*["']?([^"'#\n]+?)["']?\s*(?:#.*)?$/gm)].map((match) => match[1]);
    const gone = listed.filter((page) => !pages.includes(page));
    const unlisted = pages.filter((page) => !listed.includes(page));
    if (gone.length) add('FAIL', 'site', `the menu opens pages that do not exist: ${gone.join(', ')}`);
    if (unlisted.length) add('FAIL', 'site', `pages missing from docs/_data/menu.yml: ${unlisted.join(', ')}`);
    if (!gone.length && !unlisted.length) add('PASS', 'site', `the menu lists every page (${pages.length})`);
  },

  graphics() {
    const wanted = ['assets/logo.svg', 'assets/icon.svg', 'icon.png'];
    const missing = wanted.filter((file) => !has(file));
    if (settings.parts.site && settings.host === 'github' && settings.site.generator === 'jekyll'
      && !has('docs', 'favicon.ico') && !has('docs', 'favicon.png')) missing.push('docs/favicon.ico');
    if (missing.length) add('FAIL', 'graphics', `missing: ${missing.join(', ')}`);
    else add('PASS', 'graphics', 'the logo, the icon and the favicon exist');
    for (const file of wanted.slice(0, 2).filter((name) => has(name))) {
      if (!/<svg\b[^>]*\bviewBox=/.test(read(file))) add('FAIL', 'graphics', `${file} is not an SVG with a viewBox`);
    }
    if (!has('icon.png')) return;
    const png = readFileSync(at('icon.png'));
    const size = png.length > 24 && png.toString('latin1', 1, 4) === 'PNG' ? `${png.readUInt32BE(16)} by ${png.readUInt32BE(20)}` : null;
    if (size === '256 by 256') add('PASS', 'graphics', 'icon.png is 256 by 256 pixels');
    else add('FAIL', 'graphics', size ? `icon.png is ${size} pixels, not 256 by 256` : 'icon.png is not a PNG file');
  },
};

function changelogHeadings() {
  return [...withoutCode(read('CHANGELOG.md')).matchAll(/^## +\[?([^\]\s]+)/gm)].map((match) => match[1]);
}

/** Leftover template values, private details, and lines that talk about the request. */
function checkText() {
  const templates = fileURLToPath(new URL('../templates/', import.meta.url));
  const names = new Set(readdirSync(templates).flatMap((name) =>
    [...readFileSync(join(templates, name), 'utf8').matchAll(/\{\{([A-Z_]+)\}\}/g)].map((match) => match[1])));
  const files = (git(top, '-c', 'core.quotePath=false', 'ls-files', '--cached', '--others', '--exclude-standard') ?? '')
    .split('\n')
    .filter((file) => /^(README|TODO|CHANGELOG)\.md$|^(LICENSE|COPYING)|^\.gitignore$|^docs\/.+\.(md|ya?ml|html)$|^\.github\/workflows\/|^scripts\/serve\.mjs$/.test(file))
    .filter((file) => has(file) && statSync(at(file)).isFile());
  const home = homedir().replaceAll('\\', '/').toLowerCase();
  const email = git(top, 'config', 'user.email')?.toLowerCase();
  const found = { left: [], private: [], request: [] };
  for (const file of files) {
    const content = read(file);
    const left = [...content.matchAll(/\{\{([A-Z_]+)\}\}/g)].map((match) => match[1]).filter((name) => names.has(name));
    if (left.length) found.left.push(`${file} (${[...new Set(left)].join(', ')})`);
    const plain = content.replaceAll('\\', '/').toLowerCase();
    if ((home.length > 5 && plain.includes(home)) || (email && plain.includes(email))) found.private.push(file);
    if (/\b(as requested|per (the|your) (prompt|request|instructions?)|as you asked)\b/i.test(content)) found.request.push(file);
  }
  if (found.left.length) add('FAIL', 'text', `template values not replaced: ${found.left.join('; ')}`);
  if (found.private.length) add('WARN', 'text', `holds this machine's home folder or your git email: ${found.private.join(', ')}`);
  if (found.request.length) add('WARN', 'text', `talks about the request instead of the project: ${found.request.join(', ')}`);
  if (!found.left.length && !found.private.length && !found.request.length) add('PASS', 'text', `nothing left over in ${files.length} file(s)`);
}

for (const problem of problems) add('FAIL', 'settings', problem);
for (const [part, check] of Object.entries(checks)) {
  if (settings.parts[part]) check();
  else add('SKIP', part, 'turned off in the settings');
}
checkText();

const count = (level) => results.filter((result) => result.level === level).length;
if (args.includes('--json')) {
  console.log(JSON.stringify({ folder: top, results }, null, 2));
} else {
  for (const { level, part, message } of results) console.log(`${level}  ${part.padEnd(10)} ${message}`);
  console.log(`\n${count('PASS')} passed, ${count('FAIL')} failed, ${count('WARN')} to look at, ${count('SKIP')} skipped`);
}
process.exitCode = count('FAIL') ? 1 : 0;
