#!/usr/bin/env node
/**
 * JavaScript / TypeScript Approximate Cyclomatic Complexity Analyzer (Fallback Aid)
 *
 * NOTE: Dependency-free regex/brace heuristic for relative triage only.
 * Prefer authoritative tools (ESLint complexity, SonarJS, CodeScene) when available.
 * Does NOT compute cognitive complexity.
 *
 * Usage:
 *   node scripts/measure-js.js <file-path> [--all] [--breakdown]
 *
 * Options:
 *   --all         Show all functions, not just complexity >= 5
 *   --breakdown   Show complexity breakdown per function
 */

const fs = require('fs');

const CONTROL_STATEMENT_NAMES = new Set(['if', 'for', 'while', 'switch', 'catch']);

const FUNCTION_MATCHERS = [
  {
    // Match function declarations (including export / export default / async)
    regex: /^(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s+(\w+)/gm,
    nameIndex: 1,
  },
  {
    // Match arrow functions assigned to const (parenthesized or single identifier param, including export)
    regex: /^(?:export\s+)?const\s+(\w+)\s*=\s*(?:async\s+)?(?:\(|\w+\s*=>)/gm,
    nameIndex: 1,
  },
  {
    // Match ES6 class methods (horizontal indent only, including _ and # private methods), excluding control keywords
    regex: /^[ \t]+(?:async[ \t]+)?(#?\w+)[ \t]*\([^)]*\)[ \t]*\{/gm,
    nameIndex: 1,
    excludedNames: CONTROL_STATEMENT_NAMES,
  },
];

function analyzeComplexity(content) {
  const results = [];
  const seenOffsets = new Set();

  for (const matcher of FUNCTION_MATCHERS) {
    collectFunctionMatches(content, matcher, results, seenOffsets);
  }

  return results.sort((a, b) => a.line - b.line);
}

function collectFunctionMatches(content, matcher, results, seenOffsets) {
  matcher.regex.lastIndex = 0;
  let match = matcher.regex.exec(content);
  while (match !== null) {
    appendFunctionResult(content, matcher, match, results, seenOffsets);
    match = matcher.regex.exec(content);
  }
}

function appendFunctionResult(content, matcher, match, results, seenOffsets) {
  const funcName = match[matcher.nameIndex];
  if (matcher.excludedNames && matcher.excludedNames.has(funcName)) {
    return;
  }

  const lineNum = content.slice(0, Math.max(0, match.index)).split('\n').length;
  const dedupeKey = `${lineNum}:${funcName}`;
  if (seenOffsets.has(dedupeKey)) {
    return;
  }

  const result = extractComplexity(content, funcName, match.index, lineNum);
  if (result) {
    seenOffsets.add(dedupeKey);
    results.push(result);
  }
}

function findFunctionBodyStart(content, startIdx) {
  const arrowIdx = content.indexOf('=>', startIdx);
  const parenStart = content.indexOf('(', startIdx);
  const braceStart = content.indexOf('{', startIdx);

  // Only treat `=>` as this declaration's arrow if it appears before any `{` or `(`
  const isUnparenthesizedArrow =
    arrowIdx !== -1 &&
    (parenStart === -1 || arrowIdx < parenStart) &&
    (braceStart === -1 || arrowIdx < braceStart);
  if (isUnparenthesizedArrow) {
    return content.indexOf('{', arrowIdx + 2);
  }

  // Skip the parameter list `( ... )` so destructured defaults like `({ x })` are not mistaken for the body
  if (parenStart !== -1 && (braceStart === -1 || parenStart < braceStart)) {
    let parenDepth = 1;
    let idx = parenStart + 1;
    while (parenDepth > 0 && idx < content.length) {
      if (content[idx] === '(') {
        parenDepth++;
      } else if (content[idx] === ')') {
        parenDepth--;
      }
      idx++;
    }
    return content.indexOf('{', idx);
  }

  return braceStart;
}

function extractComplexity(content, funcName, startIdx, lineNum) {
  const bodyStart = findFunctionBodyStart(content, startIdx);
  if (bodyStart === -1) {
    return null;
  }

  let braceCount = 1;
  let bodyEnd = bodyStart + 1;
  while (braceCount > 0 && bodyEnd < content.length) {
    if (content[bodyEnd] === '{') {
      braceCount++;
    } else if (content[bodyEnd] === '}') {
      braceCount--;
    }
    bodyEnd++;
  }

  const funcBody = content.slice(bodyStart, bodyEnd);

  let complexity = 1;
  // \bif\s*\( already matches both `if` and `else if`; avoid double counting
  const patterns = [
    { regex: /\bif\s*\(/gu, name: 'if' },
    // Exclude both `?` chars in `??` and optional chaining `?.` before matching ternary `? ... :`
    { regex: /(?<!\?)\?(?![.?])[^:]*:/gu, name: 'ternary' },
    { regex: /\bcatch\s*\(/gu, name: 'catch' },
    { regex: /\|\|/gu, name: '||' },
    { regex: /&&/gu, name: '&&' },
    { regex: /\?\?/gu, name: '??' },
    { regex: /\bfor\s*\(/gu, name: 'for' },
    { regex: /\bwhile\s*\(/gu, name: 'while' },
    { regex: /\bcase\s+/gu, name: 'case' },
    { regex: /\?\./gu, name: '?.' },
  ];

  const breakdown = {};
  for (const { regex, name } of patterns) {
    const matches = funcBody.match(regex);
    if (matches) {
      complexity += matches.length;
      breakdown[name] = matches.length;
    }
  }

  return { line: lineNum, name: funcName, complexity, breakdown };
}

function analyzeFile(filePath) {
  try {
    // eslint-disable-next-line security/detect-non-literal-fs-filename -- filePath is from CLI argument
    const content = fs.readFileSync(filePath, 'utf8');
    return analyzeComplexity(content);
  } catch (error_) {
    process.stderr.write(`Error reading file: ${error_.message}\n`);
    return [];
  }
}

function printResults(results, filePath, options = {}) {
  const { showAll = false, minComplexity = 5, showBreakdown = false } = options;

  printHeader(filePath);
  const filtered = filterResults(results, showAll, minComplexity);
  printFunctionRows(filtered, showBreakdown, minComplexity);
  process.stdout.write(`\n${'='.repeat(70)}\n`);
  printSummary(results, minComplexity);
}

function printHeader(filePath) {
  process.stdout.write(`\nComplexity Analysis (Fallback Cyclomatic Approx): ${filePath}\n`);
  process.stdout.write(`${'='.repeat(70)}\n`);
}

function filterResults(results, showAll, minComplexity) {
  if (showAll) {
    return results;
  }

  return results.filter(result => result.complexity >= minComplexity);
}

function printFunctionRows(filtered, showBreakdown, minComplexity) {
  if (filtered.length === 0) {
    process.stdout.write(`No functions found with complexity >= ${minComplexity}\n`);
    return;
  }

  for (const result of filtered) {
    printFunctionRow(result, showBreakdown);
  }
}

function printFunctionRow(result, showBreakdown) {
  process.stdout.write(`Line ${result.line}: ${result.name} - complexity ${result.complexity}\n`);

  if (showBreakdown && Object.keys(result.breakdown).length > 0) {
    process.stdout.write(`  └─ [${formatBreakdown(result.breakdown)}]\n`);
  }
}

function formatBreakdown(breakdown) {
  return Object.entries(breakdown)
    .map(([key, value]) => `${key}:${value}`)
    .join(', ');
}

function printSummary(results, minComplexity) {
  if (results.length === 0) {
    process.stdout.write('No functions found in file\n');
    return;
  }

  const summary = summarizeResults(results, minComplexity);
  process.stdout.write(`Total functions: ${results.length}\n`);
  process.stdout.write(`Average complexity: ${summary.avgComplexity.toFixed(2)}\n`);
  process.stdout.write(
    `Functions with complexity >= ${minComplexity}: ${summary.highComplexityCount}\n`
  );

  if (summary.avgComplexity >= 4.0) {
    process.stdout.write(
      `\n⚠️  Average complexity (${summary.avgComplexity.toFixed(2)}) exceeds recommended threshold (4.0)\n`
    );
  }
}

function summarizeResults(results, minComplexity) {
  const totalComplexity = results.reduce((sum, result) => sum + result.complexity, 0);
  return {
    avgComplexity: totalComplexity / results.length,
    highComplexityCount: results.filter(result => result.complexity >= minComplexity).length,
  };
}

if (require.main === module) {
  const filePath = process.argv[2];
  const showAll = process.argv.includes('--all');
  const showBreakdown = process.argv.includes('--breakdown');

  if (!filePath) {
    process.stderr.write('Usage: node scripts/measure-js.js <file-path> [--all] [--breakdown]\n');
    process.stderr.write('  --all         Show all functions, not just complexity >= 5\n');
    process.stderr.write('  --breakdown   Show complexity breakdown per function\n');
    process.exit(1);
  }

  // eslint-disable-next-line security/detect-non-literal-fs-filename -- filePath is from CLI argument
  if (!fs.existsSync(filePath)) {
    process.stderr.write(`Error: File not found: ${filePath}\n`);
    process.exit(1);
  }

  const results = analyzeFile(filePath);
  printResults(results, filePath, {
    showAll,
    showBreakdown,
    minComplexity: 5,
  });
}

module.exports = { analyzeComplexity, analyzeFile };
