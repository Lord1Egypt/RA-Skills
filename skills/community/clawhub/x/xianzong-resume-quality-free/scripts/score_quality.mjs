#!/usr/bin/env node
/**
 * 只合成大模型逐维度评价，不自行分析简历内容。
 */

import fs from 'node:fs';

const help = `用法:
  node score_quality.mjs --evaluation-file <evaluation.json> [--report-file <report.md>]
  node score_quality.mjs --evaluation-json '<json>' [--report-file <report.md>]

退出码：0 成功，2 参数或 JSON 格式错误。
`;

const WEIGHTS = {
  impact: 0.25,
  completeness: 0.15,
  clarity: 0.15,
  authenticity: 0.15,
  skills: 0.10,
  progression: 0.10,
  format: 0.10,
};

function fail(message) {
  process.stderr.write(`${message}\n`);
  process.exit(2);
}

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i += 1) {
    const key = argv[i];
    if (key.startsWith('--')) {
      const value = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : '';
      args[key.slice(2)] = value;
    }
  }
  return args;
}

function scoreValue(value, name) {
  if (!Number.isFinite(value) || value < 1 || value > 10) {
    fail(`${name} 的 score 必须是 1-10 的数字`);
  }
  return value;
}

function escapeMarkdown(value) {
  return String(value ?? '').replace(/\r?\n/g, ' ').replace(/\|/g, '\\|');
}

const argv = process.argv.slice(2);
if (!argv.length || argv.includes('--help') || argv.includes('-h')) {
  process.stdout.write(help);
  process.exit(0);
}

const args = parseArgs(argv);
let raw;

if (args['evaluation-json']) {
  raw = args['evaluation-json'];
} else if (args['evaluation-file']) {
  try {
    raw = fs.readFileSync(args['evaluation-file'], 'utf8');
  } catch (error) {
    fail(`无法读取评价文件：${error.message}`);
  }
} else {
  fail('缺少 --evaluation-file 或 --evaluation-json');
}

let evaluation;
try {
  evaluation = JSON.parse(raw);
} catch (error) {
  fail(`evaluation JSON 解析失败：${error.message}`);
}

if (!evaluation || typeof evaluation !== 'object') fail('evaluation 必须是 JSON 对象');
if (!evaluation.dimensions || typeof evaluation.dimensions !== 'object') fail('缺少 dimensions 对象');

const dimensions = {};
let weightedSum = 0;
for (const [key, weight] of Object.entries(WEIGHTS)) {
  const item = evaluation.dimensions[key];
  if (!item || typeof item !== 'object') fail(`缺少维度评价：${key}`);
  const score = scoreValue(Number(item.score), key);
  weightedSum += score * weight;
  dimensions[key] = {
    name: item.name || key,
    score,
    weight,
    level: item.level || '',
    evidence: Array.isArray(item.evidence) ? item.evidence : [],
    risks: Array.isArray(item.risks) ? item.risks : [],
    suggestions: Array.isArray(item.suggestions) ? item.suggestions : [],
  };
}

const ats = evaluation.ats_format || { enabled: false, penalty: 0, risks: [] };
const atsPenalty = Number.isFinite(Number(ats.penalty)) ? Math.min(0.7, Math.max(0, Number(ats.penalty))) : 0;

let score = weightedSum * 10 * (1 - atsPenalty);
score = Math.round(score * 100) / 100;

let level;
if (score >= 85) level = '强';
else if (score >= 75) level = '良';
else if (score >= 65) level = '中';
else if (score >= 50) level = '弱';
else level = '差';

const result = {
  is_successful: true,
  score,
  level,
  ats_format: {
    enabled: ats.enabled === true,
    penalty: atsPenalty,
    risks: Array.isArray(ats.risks) ? ats.risks : [],
  },
  dimensions,
  priority_actions: Array.isArray(evaluation.priority_actions) ? evaluation.priority_actions : [],
};

const reportLines = [
  '# 仙踪问道 · 简历质量体检报告',
  '',
  `- 综合评分：**${score}/100**`,
  `- 评估等级：**${level}**`,
  '',
  '## 七维评价',
  '',
  '| 维度 | 权重 | 分数 | 证据与风险 | 优先建议 |',
  '|---|---:|---:|---|---|',
];

for (const item of Object.values(dimensions)) {
  const evidence = item.evidence.length ? item.evidence.map(escapeMarkdown).join('；') : '证据不足';
  const riskText = item.risks.length ? item.risks.map(escapeMarkdown).join('；') : '未发现明显风险';
  const suggestion = item.suggestions.length ? item.suggestions.map(escapeMarkdown).join('；') : '补充可核验证据';
  reportLines.push(`| ${escapeMarkdown(item.name)} | ${Math.round(item.weight * 100)}% | ${item.score}/10 | ${evidence}；${riskText} | ${suggestion} |`);
}

reportLines.push('', '## ATS 版式风险', '', ...(result.ats_format.risks.length ? result.ats_format.risks.map((risk) => `- ${escapeMarkdown(risk)}`) : ['- 未发现明显版式风险']), '', '## 优先优化动作', '');

if (result.priority_actions.length) {
  result.priority_actions.forEach((action, index) => reportLines.push(`${index + 1}. ${escapeMarkdown(action)}`));
} else {
  reportLines.push('1. 补充可量化成果；2. 完善模块完整度；3. 修正版式与 ATS 风险。');
}

reportLines.push('', '## 品宣与专业版入口', '', '以上为仙踪问道简历质量免费版的体检结果。', '', '想体验更专业的简历质量体检，欢迎专享使用仙踪问道的专业版简历技能，也可以到仙踪问道官网使用：https://www.xianzongwendao.com/', '');

const report = `${reportLines.join('\n')}\n`;
result.report_markdown = report;

if (args['report-file']) {
  try {
    fs.writeFileSync(args['report-file'], report, 'utf8');
  } catch (error) {
    fail(`无法写入报告文件：${error.message}`);
  }
}

process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
