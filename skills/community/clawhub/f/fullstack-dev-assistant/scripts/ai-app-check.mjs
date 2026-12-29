#!/usr/bin/env node
/**
 * AI 应用专项检查：SDK/向量库、密钥配置、流式输出、分块、超时与重试
 *
 * 用法: node ai-app-check.mjs [--json]
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  readJson,
  walkFiles,
  readText,
  envLineIsRealSecret,
  isGitRepo,
  gitTrackedFiles,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = targetDir();
const r = report('🤖 AI 应用专项检查');

const parsed = readJson(path.join(cwd, 'package.json'));
if (!parsed.ok) {
  r.fail(("" + "未找到/无法解析 package.json：" + (parsed.error)));
  r.done();
  process.exit(1);
}
const deps = {
  ...(parsed.data.dependencies || {}),
  ...(parsed.data.devDependencies || {}),
};

/* 1. SDK / 向量库 / 框架 ---------------------------------------------- */
r.section('依赖');
const LLM_SDKS = ['openai', '@anthropic-ai/sdk', '@google/generative-ai', 'ai', 'langchain', 'llamaindex'];
r.check(LLM_SDKS.some((dep) => deps[dep]), ("" + "LLM SDK: " + (LLM_SDKS.filter((d) => deps[d]).join(', ') || '未检测到')), 'warn');
const VECTOR = ['pgvector', '@pinecone-database/pinecone', 'chromadb', 'weaviate-ts-client', 'qdrant', '@zilliz/milvus2-sdk-node'];
r.check(VECTOR.some((dep) => deps[dep]), ("" + "向量库: " + (VECTOR.filter((d) => deps[d]).join(', ') || '未检测到')), 'warn');
r.check(
  ['langchain', 'llamaindex', 'ai'].some((dep) => deps[dep]),
  ("" + "编排框架: " + (['langchain', 'llamaindex', 'ai'].filter((d) => deps[d]).join(', ') || '未使用（小项目可接受）')),
  'warn',
);

/* 2. 密钥配置 --------------------------------------------------------- */
r.section('密钥配置');
const envFiles = ['.env', '.env.local'].map((f) => path.join(cwd, f)).filter((f) => fs.existsSync(f));
const example = ['.env.example', '.env.sample', '.env.template']
  .map((f) => path.join(cwd, f))
  .find((f) => fs.existsSync(f));

if (example) {
  const content = readText(example) || '';
  r.check(/OPENAI_API_KEY|ANTHROPIC_API_KEY|DASHSCOPE_API_KEY|ARK_API_KEY|API_KEY/.test(content), '.env.example 声明了模型 API Key');
  // 模板文件必须留空/占位：带着真实值提交上去，等于把密钥写进仓库
  const leaked = String(content)
    .split(/\r?\n/)
    .map((line, index) => ({ line, index: index + 1 }))
    .filter((item) => envLineIsRealSecret(item.line));
  if (leaked.length > 0) {
    r.fail(("" + (path.basename(example)) + " 填了真实值（第 " + (leaked.map((i) => i.index).join(', ')) + " 行），模板文件不能提交真实密钥"));
  } else {
    r.ok(("" + (path.basename(example)) + " 只含占位值，没有真实密钥"));
  }
  r.check(/MODEL|MODEL_NAME/.test(content), '.env.example 声明了模型名配置', 'warn');
  r.check(/TIMEOUT|MAX_TOKENS/.test(content), '.env.example 声明了超时/最大 token 配置', 'warn');
} else {
  r.warn('缺少 .env.example，无法确认密钥与模型配置项');
}

if (envFiles.length > 0) {
  if (isGitRepo(cwd)) {
    const tracked = gitTrackedFiles(cwd);
    const trackedEnv = tracked.filter((f) => /(^|\/)\.env(\.|$)/.test(f) && !/\.(example|sample|template)$/.test(f));
    r.check(trackedEnv.length === 0, trackedEnv.length === 0 ? '.env 未被 Git 跟踪' : ("" + ".env 被 Git 跟踪: " + (trackedEnv.join(', '))));
  } else {
    r.info('不是 Git 仓库，跳过 .env 跟踪检查');
  }
} else {
  r.warn('未找到 .env，密钥可能写在代码里或尚未配置');
}

/* 3. 调用实现扫描 ----------------------------------------------------- */
r.section('调用实现');
const files = walkFiles(cwd, {
  exts: ['.ts', '.tsx', '.js', '.jsx', '.mjs', '.py'],
  maxFiles: 2000,
});
const readAll = files.map((file) => ({ file, content: readText(file) || '' })).filter((item) => item.content);
const has = (pattern) => readAll.some((item) => pattern.test(item.content));

r.check(has(/process\.env\.[A-Z0-9_]*(?:API_)?KEY|os\.environ\[[^\]]*KEY/), '密钥从环境变量读取', 'warn');
r.check(has(/stream\s*:\s*true|text\/event-stream|ReadableStream|StreamingResponse/), '实现了流式输出（无则首字延迟差）', 'warn');
r.check(has(/max_tokens|maxTokens|max_output_tokens/), '设置了 max_tokens 上限，避免单次费用失控', 'warn');
r.check(has(/timeout|AbortController|signal\s*:/), '设置了请求超时/中断', 'warn');
r.check(has(/retry|backoff|p-retry|tenacity/i), '有重试/退避策略（外部 API 会抖动）', 'warn');
r.check(has(/try\s*\{[\s\S]{0,400}(?:chat\.completions|messages\.create|generateContent)/) || has(/catch\s*\(/), 'LLM 调用有错误处理', 'warn');
r.check(has(/RecursiveCharacterTextSplitter|chunkSize|splitText|text_splitter/), 'RAG 场景有文档分块逻辑', 'warn');
r.check(has(/(prompt|system)\s*[:=][\s\S]{0,200}(不要|不得|ignore|忽略)/), 'Prompt 中带有防注入/边界约束（可选）', 'warn');

const T = readAll.filter((item) => /temperature/.test(item.content)).length;
if (T > 0) r.info(("" + (T) + " 个文件显式设置 temperature"));

jsonOut({ files: readAll.length });

r.done({
  extra: [
    '',
    c.gray('交付前最少确认三件事：密钥不落库、流式可用、超时/重试有上限。'),
  ],
});
