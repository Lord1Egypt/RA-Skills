#!/usr/bin/env node
/**
 * API 契约检查：OpenAPI/Swagger 结构校验 + 与 Git 上一版对比破坏性变更
 *
 * 用法:
 *   node api-contract-check.mjs                     # 自动查找 openapi/swagger JSON/YAML
 *   node api-contract-check.mjs --spec api/openapi.yaml
 *   node api-contract-check.mjs --allow-breaking    # 允许删除端点（只警告）
 *
 * 说明：零依赖解析 JSON 与常见 OpenAPI YAML 子集；支持跨格式与 Git 上一版对比。
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir, report, flag, hasFlag, valueFlag, readStructured, parseSpecText, run, jsonOut, c } from './_lib.mjs';

const cwd = targetDir();
const r = report('🧾 API 契约检查');
const allowBreaking = hasFlag('allow-breaking');
const HTTP_METHODS = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options'];

const candidates = [
  'openapi.json', 'openapi.yaml', 'openapi.yml',
  'swagger.json', 'swagger.yaml', 'swagger.yml',
  'api/openapi.json', 'api/openapi.yaml', 'docs/openapi.json', 'docs/openapi.yaml', 'docs/api/openapi.json', 'public/openapi.json',
];
const specArg = valueFlag('spec', 'openapi.yaml');
const specPath = specArg
  ? path.resolve(cwd, specArg)
  : candidates.map((file) => path.join(cwd, file)).find((file) => fs.existsSync(file));

if (!specPath || !fs.existsSync(specPath)) {
  r.fail('未找到 OpenAPI/Swagger 文件（用 --spec 指定 .json/.yaml/.yml）');
  r.done();
  process.exit(1);
}
r.info(("" + "契约文件: " + (path.relative(cwd, specPath))));

const parsed = readStructured(specPath);
if (!parsed.ok) {
  r.fail(("" + "契约无法解析: " + (parsed.error)));
  r.done();
  process.exit(1);
}
r.info(("" + "格式: " + (parsed.format)));
const spec = parsed.data;

/* 1. 基本结构 --------------------------------------------------------- */
r.section('结构');
r.check(Boolean(spec.openapi || spec.swagger), '声明了 openapi/swagger 版本');
r.check(Boolean(spec.info && spec.info.title), '包含 info.title', 'warn');
r.check(Boolean(spec.info && spec.info.version), '包含 info.version', 'warn');

const paths = spec.paths || {};
const entries = [];
for (const [route, item] of Object.entries(paths)) {
  for (const method of Object.keys(item)) {
    if (HTTP_METHODS.includes(method)) entries.push({ route, method: method.toUpperCase(), operation: item[method], pathItem: item });
  }
}
r.check(entries.length > 0, ("" + "定义了 " + (entries.length) + " 个操作"));
if (entries.length === 0) {
  r.done();
  process.exit(1);
}

/* 2. 每个操作 --------------------------------------------------------- */
r.section('操作完整性');
let missingResponses = 0;
let missingParams = 0;
let noSuccess = 0;
let noOperationId = 0;
for (const entry of entries) {
  const op = entry.operation || {};
  const responses = op.responses || {};
  const codes = Object.keys(responses);
  if (codes.length === 0) missingResponses++;
  else if (!codes.some((code) => code.startsWith('2'))) noSuccess++;

  const params = [
    ...(entry.pathItem.parameters || []),
    ...(op.parameters || []),
  ].map((param) => param && (param.name || (param.$ref ? param.$ref.split('/').pop() : ''))).filter(Boolean);
  const placeholders = [...entry.route.matchAll(/\{([^}]+)\}/g)].map((match) => match[1]);
  if (placeholders.some((name) => !params.includes(name))) missingParams++;

  if (!op.operationId) noOperationId++;
}

if (missingResponses > 0) r.fail(("" + (missingResponses) + " 个操作没有定义 responses"));
else r.ok('所有操作都定义了 responses');
if (noSuccess > 0) r.warn(("" + (noSuccess) + " 个操作没有 2xx 响应"));
if (missingParams > 0) r.warn(("" + (missingParams) + " 个路径参数没有在 parameters 中声明"));
if (noOperationId > 0) r.warn(("" + (noOperationId) + " 个操作没有 operationId（不利于生成 SDK/文档）"));
else r.ok('所有操作都有 operationId');

const schemes = (spec.components && spec.components.securitySchemes) || spec.securityDefinitions || {};
const usesSecurity = Boolean(spec.security) || entries.some((entry) => entry.operation.security);
r.check(!usesSecurity || Object.keys(schemes).length > 0, 'security 使用了已定义的方案', 'warn');
if (usesSecurity && Object.keys(schemes).length === 0) r.warn('声明了 security 但没有 securitySchemes');

/* 3. 与上一版对比 ----------------------------------------------------- */
r.section('破坏性变更');
const rel = path.relative(cwd, specPath).split(path.sep).join('/');
const stem = rel.replace(/\.(json|ya?ml)$/i, '');
const oldCandidates = [
  rel,
  ("" + (stem) + ".json"), ("" + (stem) + ".yaml"), ("" + (stem) + ".yml"),
  'openapi.json', 'openapi.yaml', 'openapi.yml',
  'swagger.json', 'swagger.yaml', 'swagger.yml',
];
let old = null;
let oldRel = null;
for (const candidate of [...new Set(oldCandidates)]) {
  const attempt = run('git', ['show', ("" + "HEAD:" + (candidate))], { cwd, timeout: 20_000 });
  if (attempt.ok && attempt.stdout.trim()) {
    old = attempt;
    oldRel = candidate;
    break;
  }
}
if (!old) {
  r.info('无法读取上一版（未提交或不在 Git 仓库），跳过对比');
} else {
  r.info(("" + "上一版: " + (oldRel)));
  let oldSpec = null;
  try {
    oldSpec = parseSpecText(old.stdout);
  } catch {
    oldSpec = null;
  }
  if (!oldSpec) {
    r.warn('上一版契约不是合法 JSON，跳过对比');
  } else {
    const oldOps = new Set();
    for (const [route, item] of Object.entries(oldSpec.paths || {})) {
      for (const method of Object.keys(item)) {
        if (HTTP_METHODS.includes(method)) oldOps.add(("" + (method.toUpperCase()) + " " + (route)));
      }
    }
    const newOps = new Set(entries.map((entry) => ("" + (entry.method) + " " + (entry.route))));
    const removed = [...oldOps].filter((item) => !newOps.has(item));
    if (removed.length > 0) {
      const message = ("" + "删除了 " + (removed.length) + " 个已有端点: " + (removed.slice(0, 8).join(', ')));
      if (allowBreaking) r.warn(("" + (message) + "（--allow-breaking）"));
      else r.fail(message);
    } else {
      r.ok('没有删除已有端点（非破坏性）');
    }
    const added = [...newOps].filter((item) => !oldOps.has(item));
    if (added.length > 0) r.info(("" + "新增 " + (added.length) + " 个端点"));
  }
}

jsonOut({ spec: path.relative(cwd, specPath), operations: entries.length });

r.done({
  extra: [
    '',
    c.gray('契约先行：先改 OpenAPI，再改实现；破坏性变更需要版本号/迁移说明。'),
  ],
});
