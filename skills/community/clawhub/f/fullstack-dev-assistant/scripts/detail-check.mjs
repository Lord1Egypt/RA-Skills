#!/usr/bin/env node
/**
 * 详细设计检查：确认模块/状态/数据/接口/错误码/幂等/测试矩阵是否写清
 *
 * 用法:
 *   node detail-check.mjs                        # 自动发现 docs/design/*detail*.md
 *   node detail-check.mjs --file docs/design/x-detail.md
 *   node detail-check.mjs --min 85 --strict
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir, report, flag, hasFlag, valueFlag, readText, walkFiles, args, c } from './_lib.mjs';

const cwd = targetDir();
const r = report('🔬 详细设计检查');

const fileArg = valueFlag('file', 'docs/detailed-design.md');
let targets = fileArg ? [path.resolve(cwd, fileArg)] : [];
if (targets.length === 0) {
  const explicit = args.positional.filter((item) => !item.startsWith('-')).map((item) => path.resolve(cwd, item));
  targets = explicit;
}
if (targets.length === 0) {
  const found = [];
  for (const dir of ['docs/design', 'docs/detailed-design', 'docs/detail']) {
    const full = path.resolve(cwd, dir);
    if (!fs.existsSync(full)) continue;
    found.push(...walkFiles(full, { exts: ['.md'], maxFiles: 50 }));
  }
  targets = found.filter((file) => /detail|详细|详细设计/i.test(path.basename(file)));
  if (targets.length === 0) {
    const fallback = found.find((file) => /design|设计/i.test(path.basename(file)));
    if (fallback) targets = [fallback];
  }
  if (targets.length > 0) r.info(("" + "自动发现 " + (targets.length) + " 份详细设计"));
}
if (targets.length === 0) {
  r.fail('没有找到详细设计文档（用 --file 指定，或放一份到 docs/design/xxx-detail.md）');
  r.done();
  process.exit(1);
}

const MIN = Number(flag('min', 80));
const strict = hasFlag('strict');

const SECTIONS = [
  { key: 'modules', label: '模块划分与职责', weight: 10, re: /(模块|职责|组件|module|component)/i },
  { key: 'flow', label: '流程与时序', weight: 10, re: /(流程|时序|sequence|调用链)/i },
  { key: 'state', label: '状态机 / 状态转换', weight: 8, re: /(状态机|状态转换|状态流转|state\s*machine|transition)/i },
  { key: 'data', label: '数据设计（表/索引/约束）', weight: 10, re: /(数据设计|表结构|索引|约束|ddl|schema)/i },
  { key: 'api', label: '接口详细设计', weight: 10, re: /(接口详细|api\s*详细|endpoint|请求.*响应)/i },
  { key: 'errors', label: '错误码表', weight: 8, re: /(错误码|error\s*cod|错误对照)/i },
  { key: 'idem', label: '幂等与并发', weight: 10, re: /(幂等|并发|idempoten|锁|乐观锁)/i },
  { key: 'security', label: '安全与权限', weight: 6, re: /(安全|权限|越权|鉴权|security|permission)/i },
  { key: 'observability', label: '可观测性（日志/指标/告警）', weight: 6, re: /(可观测|日志|指标|告警|observability|metric)/i },
  { key: 'tests', label: '测试矩阵（需求→测试层级）', weight: 12, re: /(测试矩阵|test\s*matrix|单元测试.*集成|验收测试)/i },
  { key: 'migration', label: '迁移与回滚', weight: 6, re: /(迁移|回滚|migration|rollback)/i },
  { key: 'risks', label: '风险与未决', weight: 4, re: /(风险|未决|假设|risk|open\s*question)/i },
];
const CORE = new Set(['modules', 'flow', 'data', 'api', 'idem', 'tests']);
const PLACEHOLDER = /\b(TBD|TODO|FIXME|XXX)\b|待定|待补|稍后补|\?\?\?/gi;
const VAGUE = /(适当|尽量|合理|若干|友好|等等|之类的|差不多|大概)/g;

let worst = 100;
for (const file of targets) {
  const text = readText(file);
  r.section(path.relative(cwd, file));
  if (!text) {
    r.fail('文件不可读');
    worst = 0;
    continue;
  }
  const lines = text.split('\n');
  const headings = [];
  lines.forEach((line, index) => {
    const match = line.match(/^(#{1,6})\s+(.+?)\s*$/);
    if (match) headings.push({ level: match[1].length, title: match[2], index });
  });

  let earned = 0;
  let total = 0;
  const found = [];
  for (const section of SECTIONS) {
    total += section.weight;
    const hit = headings.find((heading) => section.re.test(heading.title));
    if (hit) {
      found.push({ section, heading: hit });
      earned += section.weight;
      r.ok(("" + "包含 " + (section.label)));
    } else if (CORE.has(section.key)) {
      r.fail(("" + "缺少 " + (section.label)));
    } else {
      r.warn(("" + "缺少 " + (section.label)));
    }
  }

  const bodyOf = (heading) => {
    if (!heading) return '';
    const next = headings.find((item) => item.index > heading.index && item.level <= heading.level);
    return lines.slice(heading.index + 1, next ? next.index : lines.length).join('\n');
  };
  const errorBody = bodyOf(found.find((item) => item.section.key === 'errors')?.heading);
  const testBody = bodyOf(found.find((item) => item.section.key === 'tests')?.heading);
  const errorRows = errorBody.split('\n').filter((line) => /^\s*[|]/.test(line)).length;
  const testRows = testBody.split('\n').filter((line) => /^\s*[|]/.test(line)).length;
  if (errorRows >= 3) r.ok(("" + "错误码表 " + (errorRows - 2) + " 行"));
  else r.warn('错误码表不足 3 条（至少列错误码、HTTP、用户提示）');
  if (testRows >= 3) r.ok(("" + "测试矩阵 " + (testRows - 2) + " 行"));
  else r.warn('测试矩阵不足 3 行（需求要映射到单元/集成/系统/验收）');

  const placeholders = [...text.matchAll(PLACEHOLDER)].map((match) => match[0]);
  const vague = [...text.matchAll(VAGUE)].map((match) => match[0]);
  let score = Math.round((earned / total) * 80);
  if (errorRows >= 3) score += 5;
  if (testRows >= 3) score += 10;
  score -= Math.min(15, placeholders.length * 5);
  score -= Math.min(8, vague.length * 2);
  score = Math.max(0, Math.min(100, score));

  if (placeholders.length) r.fail(("" + "未决占位符: " + ([...new Set(placeholders)].join(', '))));
  if (vague.length) r.warn(("" + "模糊表述: " + ([...new Set(vague)].slice(0, 6).join(', '))));
  if (score < MIN) r.fail(("" + "得分 " + (score) + "/100（低于 " + (MIN) + "）"));
  else if (score < 90) r.warn(("" + "得分 " + (score) + "/100"));
  else r.ok(("" + "得分 " + (score) + "/100"));
  worst = Math.min(worst, score);
}

r.done({
  // strict 交给 done()：否则上面设的 exitCode 会被 done 的三态重算覆盖
  exitWhen: strict && worst < 90,
  extra: [
    '',
    ("" + "最低分 " + (worst) + "/100（阈值 " + (MIN) + "）"),
    c.gray('模板: references/detailed-design.md；核心是“数据/接口/幂等/测试矩阵”。'),
  ],
});
