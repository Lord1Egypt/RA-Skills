#!/usr/bin/env node
/**
 * 仅合成大模型逐维度评价 JSON，不自行分析简历或岗位。
 */

import fs from 'node:fs';

const help = `用法:
  node score_match.mjs --evaluation-file <evaluation.json>
  node score_match.mjs --evaluation-json '<json>'

退出码：0 成功，2 参数或 JSON 格式错误。
`;

const WEIGHTS = {
  core_skills: 0.30,
  experience_relevance: 0.25,
  level_scope: 0.15,
  achievement_fit: 0.15,
  soft_skills: 0.10,
  potential: 0.05,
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

const dimensions = evaluation.dimensions;
if (!dimensions || typeof dimensions !== 'object') fail('缺少 dimensions 对象');

const detail = {};
let weightedSum = 0;
for (const [key, weight] of Object.entries(WEIGHTS)) {
  const item = dimensions[key];
  if (!item || typeof item !== 'object') fail(`缺少维度评价：${key}`);
  const score = scoreValue(Number(item.score), key);
  weightedSum += score * weight;
  detail[key] = {
    name: item.name || key,
    score,
    weight,
    level: item.level || '',
    evidence: Array.isArray(item.evidence) ? item.evidence : [],
    risks: Array.isArray(item.risks) ? item.risks : [],
  };
}

const knockout = evaluation.knockout || { enabled: false, passed: true, failed: [] };
if (typeof knockout.passed !== 'boolean') fail('knockout.passed 必须是 boolean');
if (!Array.isArray(knockout.failed)) fail('knockout.failed 必须是数组');

const gate = evaluation.gate || { passed: true, failed_reasons: [], penalty: 0 };
if (typeof gate.passed !== 'boolean') fail('gate.passed 必须是 boolean');
if (!Array.isArray(gate.failed_reasons)) fail('gate.failed_reasons 必须是数组');

const gatePenalty = Number.isFinite(Number(gate.penalty)) ? Math.min(0.5, Math.max(0, Number(gate.penalty))) : 0;
const ats = evaluation.ats_format || { enabled: false, penalty: 0, risks: [] };
const atsPenalty = Number.isFinite(Number(ats.penalty)) ? Math.min(0.7, Math.max(0, Number(ats.penalty))) : 0;

let score = weightedSum * 10;
score *= (1 - gatePenalty);
score *= (1 - atsPenalty);
score = Math.round(score * 100) / 100;

const rejected = knockout.enabled === true && knockout.passed === false;
if (rejected) {
  score = 0;
}

let level;
if (rejected) level = '差（硬性淘汰）';
else if (score >= 85) level = '强';
else if (score >= 75) level = '良';
else if (score >= 65) level = '中';
else if (score >= 50) level = '弱';
else level = '差';

const result = {
  is_successful: true,
  score,
  level,
  rejected,
  pass_threshold: 65,
  passed_preliminary: !rejected && score >= 65 && gate.passed !== false,
  dimensions: detail,
  knockout: {
    enabled: knockout.enabled === true,
    passed: knockout.passed,
    failed: knockout.failed,
  },
  gate: {
    passed: gate.passed,
    failed_reasons: gate.failed_reasons,
    penalty: gatePenalty,
  },
  ats_format: {
    enabled: ats.enabled === true,
    penalty: atsPenalty,
    risks: Array.isArray(ats.risks) ? ats.risks : [],
  },
};

process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
