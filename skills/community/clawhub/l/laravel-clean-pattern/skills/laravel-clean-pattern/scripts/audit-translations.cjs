#!/usr/bin/env node
/**
 * Audit translation parity between lang/en/messages.php and lang/ar/messages.php
 * (or any additional locales passed as arguments).
 *
 * Usage:
 *   node audit-translations.cjs [projectRoot] [locales=en,ar]
 */

const fs = require('fs');
const path = require('path');

const projectRoot = path.resolve(process.argv[2] || '.');
const locales = (process.argv[3] || 'en,ar')
  .split(',')
  .map((l) => l.trim())
  .filter(Boolean);

if (locales.length < 2) {
  console.error('Provide at least two locales, e.g. en,ar');
  process.exit(2);
}

function parsePhpLangArray(filePath) {
  if (!fs.existsSync(filePath)) {
    return null;
  }
  const content = fs.readFileSync(filePath, 'utf8');
  const entries = new Map();
  // Match single- or double-quoted top-level key => value pairs
  const regex = /['"]([a-zA-Z0-9_.-]+)['"]\s*=>\s*(['"])((?:\\.|(?!\2).)*)\2/g;
  let match;
  while ((match = regex.exec(content)) !== null) {
    entries.set(match[1], match[3]);
  }
  return entries;
}

function extractPlaceholders(value) {
  const matches = value.match(/:[a-zA-Z_][a-zA-Z0-9_]*/g) || [];
  return [...new Set(matches)].sort();
}

const baseLocale = locales[0];
const langRoots = [];

const globalLangDir = path.join(projectRoot, 'lang');
if (fs.existsSync(path.join(globalLangDir, baseLocale, 'messages.php'))) {
  langRoots.push({ label: 'lang', dir: globalLangDir });
}

const modulesDir = path.join(projectRoot, 'app', 'Modules');
if (fs.existsSync(modulesDir)) {
  for (const entry of fs.readdirSync(modulesDir, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const modLang = path.join(modulesDir, entry.name, 'Lang');
    if (fs.existsSync(modLang)) {
      langRoots.push({ label: `Modules/${entry.name}/Lang`, dir: modLang });
    }
  }
}

if (langRoots.length === 0) {
  console.error(`No translation roots found under ${globalLangDir} or app/Modules/*/Lang`);
  process.exit(1);
}

let issues = 0;
let totalKeys = 0;

for (const { label, dir } of langRoots) {
  const baseFile = path.join(dir, baseLocale, 'messages.php');
  const baseMap = parsePhpLangArray(baseFile);
  if (!baseMap) {
    console.error(`[MISSING BASE FILE in ${label}] ${baseFile}`);
    issues++;
    continue;
  }
  totalKeys += baseMap.size;

  for (const locale of locales.slice(1)) {
    const targetFile = path.join(dir, locale, 'messages.php');
    const targetMap = parsePhpLangArray(targetFile);

    if (!targetMap) {
      console.error(`[MISSING FILE in ${label}] ${targetFile}`);
      issues++;
      continue;
    }

    for (const [key, baseVal] of baseMap.entries()) {
      if (!targetMap.has(key)) {
        console.error(`[MISSING KEY in ${label}/${locale}] ${key}`);
        issues++;
        continue;
      }

      const basePh = extractPlaceholders(baseVal);
      const targetPh = extractPlaceholders(targetMap.get(key));
      if (basePh.join(',') !== targetPh.join(',')) {
        console.error(
          `[PLACEHOLDER MISMATCH in ${label}/${locale}] ${key}: expected [${basePh.join(', ')}], got [${targetPh.join(', ')}]`
        );
        issues++;
      }
    }

    for (const key of targetMap.keys()) {
      if (!baseMap.has(key)) {
        console.error(`[EXTRA KEY in ${label}/${locale} missing from ${baseLocale}] ${key}`);
        issues++;
      }
    }
  }
}

if (issues > 0) {
  console.error(`\nTranslation parity audit FAILED with ${issues} issue(s).`);
  process.exit(1);
}

console.log(
  `Translation parity audit PASSED: ${totalKeys} keys matched across ${langRoots.length} root(s) [${locales.join(', ')}] with identical placeholders.`
);
