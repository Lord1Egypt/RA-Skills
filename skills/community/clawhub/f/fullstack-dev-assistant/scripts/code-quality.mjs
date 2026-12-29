#!/usr/bin/env node
/**
 * 代码质量扫描：调试残留、TODO、长文件、any、@ts-ignore
 *
 * 用法:
 *   node code-quality.mjs              # 报告，不阻塞
 *   node code-quality.mjs --strict     # 有 debugger/console 时退出码 1
 *   node code-quality.mjs --changed --report artifacts/quality.json
 *   node code-quality.mjs --max-lines 800
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  hasFlag,
  walkFilesAsync,
  readTextAsync,
  truncate,
  applyChangedFilter,
  runPool,
  IO_CONCURRENCY,
  jsonOut,
  writeReport,
  c,
  cliRawFlag,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🔍 代码质量扫描');
const strict = hasFlag('strict');
const maxLines = Number(flag('max-lines', 500));

const allFiles = await walkFilesAsync(cwd, {
  exts: ['.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.vue', '.svelte', '.py', '.go', '.rs', '.java'],
  maxFiles: 5000,
});
const selected = applyChangedFilter(allFiles, cwd, hasFlag('changed'));
if (selected.notRepo) r.info('--changed：当前目录不是 Git 仓库，改为全量扫描');
else if (hasFlag('changed')) r.info(("" + "--changed：只扫描 " + (selected.files.length) + " 个变更文件（全量 " + (allFiles.length) + "）"));
const files = selected.files;
r.info(("" + "扫描 " + (files.length) + " 个源码文件"));
// 一个文件都没扫到就没有任何证据：此时 7 个“通过”是假绿灯，
// 正确语义是“未验证”（exit 2），并提示可能扫错了目录或扩展名。
const noSource = files.length === 0;
if (noSource) {
  // 用“不适用”而不是“未验证”：没有源码可查时阻塞交付没有意义（纯文档项目也会中招）。
  // 但文案必须点明“没检查”，否则就成了新的假绿灯。
  r.warn('不适用：未扫描到源码文件 —— 本次没有检查证据，不代表代码干净（确认目录是否正确）');
  r.note('   --changed 只在 Git 仓库内生效；子目录里的源码请直接传入该目录');
}

const stats = {
  console: [],
  debugger: [],
  todo: [],
  any: [],
  tsIgnore: [],
  eslintDisable: [],
  longFile: [],
  varKeyword: [],
};

// 一行只做一次关键词预判，命中才跑后面的细规则
const HINT_RE = /console\.|debugger|todo|fixme|hack|xxx|:\s?any|as any|@ts-|eslint-disable|\bvar\s/;

const parts = await runPool(
  files,
  async (file) => {
    const content = await readTextAsync(file);
    if (!content) return null;
    const rel = path.relative(cwd, file);
    const local = { console: [], debugger: [], todo: [], any: [], tsIgnore: [], eslintDisable: [], longFile: [], varKeyword: [] };
    const lines = content.split('\n');
    if (lines.length > maxLines) local.longFile.push({ file: rel, lines: lines.length });
    for (let index = 0; index < lines.length; index++) {
      const line = lines[index];
      if (line.length > 800) continue;
      const lower = line.toLowerCase();
      if (!HINT_RE.test(lower)) continue;
      if (lower.includes('console.') && /\bconsole\.(log|debug|info)\s*\(/.test(line) && !/eslint-disable/.test(line)) {
        local.console.push({ file: rel, line: index + 1 });
      }
      if (lower.includes('debugger') && /\bdebugger\b/.test(line)) {
        local.debugger.push({ file: rel, line: index + 1 });
      }
      if ((lower.includes('todo') || lower.includes('fixme') || lower.includes('hack') || lower.includes('xxx')) &&
        /TODO|FIXME|HACK|XXX/.test(line) && !/eslint|@ts-/.test(line)) {
        local.todo.push({ file: rel, line: index + 1, text: truncate(line.trim(), 80) });
      }
      if ((lower.includes(': any') || lower.includes(':any') || lower.includes('as any')) && /:\s*any\b|as\s+any\b/.test(line)) {
        local.any.push({ file: rel, line: index + 1 });
      }
      if (lower.includes('@ts-') && /@ts-(ignore|nocheck)/.test(line)) {
        local.tsIgnore.push({ file: rel, line: index + 1 });
      }
      if (lower.includes('eslint-disable') && /eslint-disable(-next-line)?/.test(line)) {
        local.eslintDisable.push({ file: rel, line: index + 1 });
      }
      if (line.startsWith('var ') || /^\s*var\s+[A-Za-z_$]/.test(line)) {
        local.varKeyword.push({ file: rel, line: index + 1 });
      }
    }
    return local;
  },
  IO_CONCURRENCY,
);

for (const part of parts) {
  if (!part) continue;
  for (const key of Object.keys(stats)) stats[key].push(...part[key]);
}
const byLocation = (a, b) => a.file.localeCompare(b.file) || (a.line || 0) - (b.line || 0);
for (const key of ['console', 'debugger', 'todo', 'any', 'tsIgnore', 'eslintDisable', 'varKeyword']) {
  stats[key].sort(byLocation);
}
stats.longFile.sort(byLocation);

const show = (list, limit = 5) => {
  list.slice(0, limit).forEach((item) => r.note(("" + "  " + (item.file) + ":" + (item.line) + (item.text ? ("" + "  " + (item.text)) : ''))));
  if (list.length > limit) r.note(("" + "  ... 另有 " + (list.length - limit) + " 处"));
};

r.section('调试残留');
r.check(stats.debugger.length === 0, ("" + "debugger 语句 " + (stats.debugger.length) + " 处"));
if (stats.debugger.length > 0) show(stats.debugger);
r.check(stats.console.length === 0, ("" + "console.log/debug " + (stats.console.length) + " 处（上线前清理或接入日志库）"), 'warn');
if (stats.console.length > 0) show(stats.console);

r.section('待办与类型逃逸');
r.info(("" + "TODO/FIXME " + (stats.todo.length) + " 处"));
if (stats.todo.length > 0) show(stats.todo);
r.check(stats.any.length === 0, ("" + "TypeScript any " + (stats.any.length) + " 处"), 'warn');
if (stats.any.length > 0) show(stats.any);
r.check(stats.tsIgnore.length === 0, ("" + "@ts-ignore/nocheck " + (stats.tsIgnore.length) + " 处（建议补类型而不是忽略）"), 'warn');
if (stats.tsIgnore.length > 0) show(stats.tsIgnore);
r.check(stats.eslintDisable.length === 0, ("" + "eslint-disable " + (stats.eslintDisable.length) + " 处（确认原因合理）"), 'warn');

r.section('文件规模与语法习惯');
r.check(stats.longFile.length === 0, ("" + "超过 " + (maxLines) + " 行的文件 " + (stats.longFile.length) + " 个"), 'warn');
stats.longFile.slice(0, 5).forEach((item) => r.note(("" + "  " + (item.file) + "  " + (item.lines) + " 行")));
r.check(stats.varKeyword.length === 0, ("" + "使用 var " + (stats.varKeyword.length) + " 处（用 const/let）"), 'warn');

const summary = {
  title: '代码质量扫描',
  scope: hasFlag('changed') ? 'changed' : 'all',
  scanned: files.length,
  counts: Object.fromEntries(Object.entries(stats).map(([key, value]) => [key, value.length])),
  files: {
    console: stats.console.slice(0, 50),
    debugger: stats.debugger.slice(0, 50),
    longFile: stats.longFile,
  },
};
jsonOut(summary);
if (cliRawFlag('report')) {
  const file = writeReport(cliRawFlag('report'), summary);
  r.info(("" + "报告已写入 " + (file)));
}

r.done({
  toolError: noSource,
  exitWhen: strict && (stats.debugger.length > 0 || stats.console.length > 0),
  extra: [
    '',
    '建议:',
    '  - 用 ESLint + Prettier 统一风格，CI 里跑 --max-warnings 0',
    '  - console 走结构化日志（pino/winston），生产按级别输出',
    '  - 长文件按职责拆分，不要靠注释分块',
    '',
    c.gray('说明：静态统计，不判断代码正确性；严格的评审清单见 references/code-review-checklist.md。'),
  ],
});
