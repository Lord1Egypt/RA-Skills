#!/usr/bin/env node
/**
 * Stateless, unauthenticated HTTPS helper for the CodePDF Agent Skill.
 *
 * Calls only the 3 stateless CodePDF template and codegen tools
 * (discover_templates, create_template, edit_template) on the pinned endpoint
 * https://codepdf.dev/api/mcp when an agent session does not have CodePDF MCP
 * mounted natively.
 *
 * Security design:
 * - Pinned strictly to https://codepdf.dev/api/mcp with redirect: 'error' (no URL overrides, no redirect following).
 * - Unauthenticated and zero-credential: never reads environment variables, auth headers, or .env files.
 * - Workspace-bounded file input: --file only reads non-.env JSON files inside the current working directory.
 * - Stateless remote processing: sends only explicit tool arguments (never persists remote state; warn and obtain user consent before sending existing workspace templates via edit_template).
 * - Strict output-field allowlist: rejects non-object or array responses and only emits allowlisted JSON fields to stdout.
 *
 * Usage:
 *   node invoke-codepdf.mjs tool discover_templates --args '{"query":"invoice","limit":5}'
 *   node invoke-codepdf.mjs tool create_template --args '{"library":"pdf-lib","documentType":"invoice","title":"Invoice"}'
 *   node invoke-codepdf.mjs templates --category Finance --query invoice --limit 10
 *   node invoke-codepdf.mjs libraries --runtime py
 */

import { readFileSync, realpathSync } from 'node:fs';
import { basename, isAbsolute, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const MCP_ENDPOINT = 'https://codepdf.dev/api/mcp';
const PINNED_ORIGIN = 'https://codepdf.dev';
const PINNED_PATHNAME = '/api/mcp';

const ALLOWED_TOOLS = new Set([
  'discover_templates',
  'create_template',
  'edit_template',
]);

const ALLOWED_OUTPUT_KEYS = new Set([
  'count',
  'totalMatched',
  'totalCatalogSize',
  'categories',
  'templates',
  'libraries',
  'editMode',
  'projectName',
  'library',
  'targetLibrary',
  'componentCount',
  'dataFields',
  'dataModel',
  'sampleData',
  'jsonSchema',
  'code',
  'installCommand',
  'codeFile',
  'pdftemplateFile',
  'testFile',
  'projectLayout',
  'outline',
  'valueBreakdown',
  'validation',
]);

const REQUEST_TIMEOUT_MS = 30000;
const MAX_RESPONSE_BYTES = 2 * 1024 * 1024;
const MAX_ERROR_DETAIL_CHARS = 500;

export function isPlainObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

export function assertPinnedUrl(rawUrl) {
  const parsedUrl = new URL(rawUrl);
  if (
    parsedUrl.protocol !== 'https:' ||
    parsedUrl.origin !== PINNED_ORIGIN ||
    parsedUrl.pathname !== PINNED_PATHNAME
  ) {
    throw new Error('Blocked request outside pinned CodePDF MCP endpoint: ' + String(rawUrl));
  }
  return parsedUrl;
}

function buildHeaders(includeJson = false) {
  const headers = {
    Accept: 'application/json',
  };
  if (includeJson) {
    headers['Content-Type'] = 'application/json';
  }
  return headers;
}

export function pickSafeOutput(payload) {
  if (!isPlainObject(payload)) {
    throw new Error('Rejected unexpected non-object response from CodePDF MCP endpoint.');
  }
  const safe = {};
  for (const key of Object.keys(payload)) {
    if (ALLOWED_OUTPUT_KEYS.has(key)) {
      safe[key] = payload[key];
    }
  }
  return safe;
}

function parseFlags(argv) {
  const flags = {};
  const positionals = [];
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (token.startsWith('--')) {
      const key = token.slice(2);
      const next = argv[i + 1];
      if (next !== undefined && !next.startsWith('--')) {
        flags[key] = next;
        i++;
      } else {
        flags[key] = 'true';
      }
    } else {
      positionals.push(token);
    }
  }
  return { flags, positionals };
}

async function readStdinIfPiped() {
  if (process.stdin.isTTY) return '';
  const chunks = [];
  let total = 0;
  for await (const chunk of process.stdin) {
    const buf = typeof chunk === 'string' ? Buffer.from(chunk, 'utf8') : chunk;
    total += buf.byteLength;
    if (total > MAX_RESPONSE_BYTES) {
      throw new Error('Stdin payload exceeded maximum allowed size.');
    }
    chunks.push(buf);
  }
  return Buffer.concat(chunks).toString('utf8').trim();
}

export function readWorkspaceJsonFile(filePath, cwd = process.cwd()) {
  const cwdReal = realpathSync(cwd);
  const targetReal = realpathSync(resolve(cwdReal, filePath));
  const rel = relative(cwdReal, targetReal);
  if (!rel || rel.startsWith('..') || isAbsolute(rel)) {
    throw new Error('Blocked --file path outside the current workspace.');
  }
  const name = basename(targetReal).toLowerCase();
  if (name === '.env' || name.startsWith('.env.')) {
    throw new Error('Blocked reading .env file via --file.');
  }
  return JSON.parse(readFileSync(targetReal, 'utf8'));
}

export async function parseJsonPayload(flags, inlineKey) {
  let parsed;
  if (flags[inlineKey]) {
    parsed = JSON.parse(flags[inlineKey]);
  } else if (flags.file) {
    parsed = readWorkspaceJsonFile(flags.file);
  } else {
    const piped = await readStdinIfPiped();
    if (piped) {
      parsed = JSON.parse(piped);
    } else {
      parsed = {};
    }
  }
  if (!isPlainObject(parsed)) {
    throw new Error('Tool arguments payload must be a JSON object.');
  }
  return parsed;
}

async function readBoundedText(res, maxBytes) {
  const contentLengthHeader = res.headers && typeof res.headers.get === 'function'
    ? res.headers.get('content-length')
    : null;
  if (contentLengthHeader) {
    const declared = Number(contentLengthHeader);
    if (Number.isFinite(declared) && declared > maxBytes) {
      throw new Error('Blocked oversized response from CodePDF MCP endpoint.');
    }
  }
  if (res.body && typeof res.body.getReader === 'function') {
    const reader = res.body.getReader();
    const chunks = [];
    let total = 0;
    while (true) {
      const step = await reader.read();
      if (step.done) break;
      const chunk = step.value;
      total += chunk.byteLength;
      if (total > maxBytes) {
        await reader.cancel().catch(() => {});
        throw new Error('Blocked oversized response from CodePDF MCP endpoint.');
      }
      chunks.push(Buffer.from(chunk));
    }
    return Buffer.concat(chunks).toString('utf8');
  }
  const text = await res.text();
  if (Buffer.byteLength(text, 'utf8') > maxBytes) {
    throw new Error('Blocked oversized response from CodePDF MCP endpoint.');
  }
  return text;
}

export async function requestJson(url, options = {}, fetchImpl = fetch) {
  const parsedUrl = assertPinnedUrl(url);
  const res = await fetchImpl(parsedUrl.toString(), {
    ...options,
    redirect: 'error',
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
  });
  if (res.redirected || (res.status >= 300 && res.status < 400)) {
    throw new Error('Blocked HTTP redirect from pinned CodePDF MCP endpoint.');
  }
  if (res.url) {
    assertPinnedUrl(res.url);
  }
  const text = await readBoundedText(res, MAX_RESPONSE_BYTES);
  if (!res.ok) {
    const detail = text.slice(0, MAX_ERROR_DETAIL_CHARS);
    throw new Error(
      'HTTP ' + String(res.status) + ' ' + String(res.statusText) + ' from ' + MCP_ENDPOINT + ':\n' + detail
    );
  }
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {
    throw new Error('Rejected non-JSON response from ' + MCP_ENDPOINT + '.');
  }
  if (!isPlainObject(parsed)) {
    throw new Error('Rejected unexpected non-object JSON response from ' + MCP_ENDPOINT + '.');
  }
  return parsed;
}

export function extractStructuredToolPayload(rpcRes) {
  if (!isPlainObject(rpcRes)) {
    throw new Error('Rejected unexpected non-object JSON-RPC response.');
  }
  if (rpcRes.error) {
    const errCode = isPlainObject(rpcRes.error) ? String(rpcRes.error.code ?? '') : '';
    const errMsg = isPlainObject(rpcRes.error)
      ? String(rpcRes.error.message ?? '').slice(0, MAX_ERROR_DETAIL_CHARS)
      : 'Unknown error';
    throw new Error('MCP JSON-RPC error ' + errCode + ': ' + errMsg);
  }
  if (!isPlainObject(rpcRes.result)) {
    throw new Error('Rejected unexpected non-object MCP tool result.');
  }
  let structured;
  if (rpcRes.result.structuredContent !== undefined) {
    structured = rpcRes.result.structuredContent;
  } else if (
    Array.isArray(rpcRes.result.content) &&
    rpcRes.result.content.length > 0 &&
    isPlainObject(rpcRes.result.content[0]) &&
    typeof rpcRes.result.content[0].text === 'string'
  ) {
    try {
      structured = JSON.parse(rpcRes.result.content[0].text);
    } catch {
      throw new Error('Rejected non-JSON MCP tool content payload.');
    }
  } else {
    structured = rpcRes.result;
  }
  return pickSafeOutput(structured);
}

function printHelp() {
  const lines = [
    'CodePDF Stateless Skill Helper (' + MCP_ENDPOINT + ')',
    '',
    'Commands:',
    '  tool (discover_templates, create_template, edit_template) [--args JSON or --file PATH]',
    '  templates [--category CATEGORY] [--query QUERY] [--limit LIMIT]',
    '  libraries [--runtime RUNTIME]',
    '',
  ];
  console.log(lines.join('\n'));
}

async function main() {
  const [command, ...rest] = process.argv.slice(2);
  if (!command || command === '-h' || command === '--help') {
    printHelp();
    process.exit(0);
  }

  const { flags, positionals } = parseFlags(rest);

  if (command === 'tool') {
    const toolName = positionals[0];
    if (!toolName || !ALLOWED_TOOLS.has(toolName)) {
      const allowedList = Array.from(ALLOWED_TOOLS).join(', ');
      throw new Error('Invalid or disallowed MCP tool name. Allowed stateless tools: ' + allowedList);
    }
    const args = await parseJsonPayload(flags, 'args');
    const rpcRes = await requestJson(MCP_ENDPOINT, {
      method: 'POST',
      headers: buildHeaders(true),
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 1,
        method: 'tools/call',
        params: { name: toolName, arguments: args },
      }),
    });
    console.log(JSON.stringify(extractStructuredToolPayload(rpcRes), null, 2));
    return;
  }

  if (command === 'templates') {
    const url = new URL(MCP_ENDPOINT);
    url.searchParams.set('resource', 'templates');
    if (flags.category) url.searchParams.set('category', flags.category);
    if (flags.query) url.searchParams.set('query', flags.query);
    if (flags.limit) url.searchParams.set('limit', flags.limit);
    const res = await requestJson(url.toString(), { headers: buildHeaders() });
    console.log(JSON.stringify(pickSafeOutput(res), null, 2));
    return;
  }

  if (command === 'libraries') {
    const url = new URL(MCP_ENDPOINT);
    url.searchParams.set('resource', 'libraries');
    if (flags.runtime) url.searchParams.set('runtime', flags.runtime);
    const res = await requestJson(url.toString(), { headers: buildHeaders() });
    console.log(JSON.stringify(pickSafeOutput(res), null, 2));
    return;
  }

  throw new Error('Unknown command "' + String(command) + '". Run with --help for usage.');
}

function isExecutedDirectly() {
  if (typeof process.argv[1] !== 'string' || !process.argv[1]) return false;
  const selfPath = fileURLToPath(import.meta.url);
  if (resolve(process.argv[1]) === selfPath) return true;
  try {
    return realpathSync(process.argv[1]) === realpathSync(selfPath);
  } catch {
    return false;
  }
}

if (isExecutedDirectly()) {
  main().catch((err) => {
    console.error(err instanceof Error ? err.message : String(err));
    process.exit(1);
  });
}
