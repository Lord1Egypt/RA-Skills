#!/usr/bin/env node
import {readFileSync, realpathSync} from 'node:fs';

const PLACEHOLDER = /\{\{\s*[\w.-]+\s*\}\}|\$?\{[\w.-]+\}|%%|%\d+\$[sdif]|(?<!\p{Nd})%[sdif]|%[sdif](?!\w)|<[A-Z][A-Z_\d]*>/gu;
const NUMBER = /[+\-−]?\p{Nd}+(?:[.,]\p{Nd}+)*(?:[%％])?/gu;

function document(path) {
  const text = new TextDecoder('utf-8', {fatal: true}).decode(readFileSync(path));
  if (!text.trim()) throw Error('expected nonempty text');
  return text.replace(/\r\n?/g, '\n').replace(/\n$/, '');
}

function signature(text) {
  const tokens = [];
  const take = token => { tokens.push(token); return ' '; };
  // Extract named tokens before printf escapes: 45%%NAME% is 45% followed by %NAME%.
  const rest = text.replace(/%[A-Z_][A-Z_\d]*%/g, take).replace(PLACEHOLDER, take);
  return {tokens: JSON.stringify(tokens.sort()), numbers: JSON.stringify((rest.match(NUMBER) ?? []).sort())};
}

const [source, translation, ...extra] = process.argv.slice(2);
if (!source || !translation || extra.length) {
  console.error('Usage: node check-translation.mjs source.txt translation.txt');
  process.exitCode = 2;
} else {
  try {
    if (realpathSync(source) === realpathSync(translation)) throw Error('supply distinct source and translation files');
    const original = document(source);
    const result = document(translation);
    const originalLines = original.split('\n');
    const resultLines = result.split('\n');
    const issues = [];
    if (originalLines.length !== resultLines.length ||
      originalLines.some((line, i) => Boolean(line.trim()) !== Boolean(resultLines[i].trim()))) {
      issues.push('line breaks or blank lines changed');
    } else {
      for (const [i, line] of originalLines.entries()) {
        const a = signature(line), b = signature(resultLines[i]);
        if (a.tokens !== b.tokens)
          issues.push('line ' + (i + 1) + ': placeholder tokens changed');
        if (a.numbers !== b.numbers)
          issues.push('line ' + (i + 1) + ': numeric tokens changed');
      }
    }
    if (issues.length) throw Error(issues.join('\nERROR: '));
    console.log('PASS: line breaks, placeholders and numeric tokens');
  } catch (error) {
    console.error('ERROR: ' + error.message);
    process.exitCode = 1;
  }
}
