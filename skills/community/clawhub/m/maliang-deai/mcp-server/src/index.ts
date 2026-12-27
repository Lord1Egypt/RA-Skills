#!/usr/bin/env node
/**
 * @maliangwriter/deai-mcp — Model Context Protocol (MCP) Server v0.2.0
 *
 * Local zero-key tools (5 domain profiles: fiction / article / academic / marketing / tech; ZH / EN / JA / KO):
 *   1. scan_ai_tics       — scan raw text with confidence, line numbers, & priority hotspots
 *   2. scan_file          — scan a local file directly
 *   3. scan_workspace     — batch-scan a directory of markdown/text files
 *   4. extract_fact_lock  — extract protected Fact-Lock v2 anchors before rewriting
 *   5. verify_fact_diff   — verify all Fact-Lock v2 anchors + before/after style delta
 *
 * Optional Maliang Writer Chinese De-AI API v1 tools (requires MALIANG_API_KEY):
 *   6. deai_account       — inspect balance, key scopes, and credit pricing
 *   7. deai_quote         — quote billable Chinese chars and credits before spending
 *   8. deai_rewrite       — submit async job with Idempotency-Key, spend guard, & auto Fact-Lock v2 audit
 *   9. deai_list_jobs     — list recent API jobs
 */

import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { z } from 'zod';
import { MaliangApiError, MaliangDeAiApiClient } from './client.js';
import {
  extractFactAnchors,
  scanAiTics,
  scanFile,
  scanWorkspace,
  verifyFactDiff,
} from './scanner.js';

const MODE_ENUM = z.enum(['auto', 'fiction', 'article', 'academic', 'marketing', 'tech']);
const MODEL_ENUM = z.enum(['auto', 'deepseek', 'gemini', 'claude', 'gpt']);
const LANG_ENUM = z.enum(['auto', 'zh', 'en', 'ja', 'ko']);

const server = new McpServer({
  name: 'maliang-deai',
  version: '0.2.0',
});

const api = new MaliangDeAiApiClient();

function okJson(data: unknown) {
  return {
    content: [{ type: 'text' as const, text: JSON.stringify(data, null, 2) }],
  };
}

function errJson(err: unknown) {
  const payload =
    err instanceof MaliangApiError
      ? { error: err.code, status: err.status, message: err.message, details: err.details }
      : { error: 'INTERNAL_ERROR', message: err instanceof Error ? err.message : String(err) };
  return {
    isError: true,
    content: [{ type: 'text' as const, text: JSON.stringify(payload, null, 2) }],
  };
}

server.tool(
  'scan_ai_tics',
  'Zero-key local AI writing-pattern scanner across 5 profiles (fiction/article/academic/marketing/tech) and 4 languages (ZH/EN/JA/KO). Outputs 0-100 style_signal_score (higher = stronger AI patterns), confidence, line-numbered priority paragraphs, and writing-pattern profile.',
  {
    text: z.string().min(1).describe('Text to scan'),
    mode: MODE_ENUM.optional().default('auto').describe('Domain profile: auto|fiction|article|academic|marketing|tech'),
    model: MODEL_ENUM.optional().default('auto').describe('Writing-pattern profile focus'),
    lang: LANG_ENUM.optional().default('auto').describe('Language override: auto|zh|en|ja|ko'),
    top_k: z.number().int().min(1).max(20).optional().default(5).describe('Max priority paragraphs to return'),
  },
  async ({ text, mode, model, lang, top_k }) => okJson(scanAiTics(text, { mode, model, lang, topK: top_k })),
);

server.tool(
  'scan_file',
  'Zero-key local scan of a text/markdown file on disk, returning line-numbered hotspots, profile, confidence, and credit estimates.',
  {
    file_path: z.string().min(1).describe('Path to a local .md/.txt/.rst/.tex file'),
    mode: MODE_ENUM.optional().default('auto'),
    model: MODEL_ENUM.optional().default('auto'),
    lang: LANG_ENUM.optional().default('auto'),
    top_k: z.number().int().min(1).max(20).optional().default(5),
  },
  async ({ file_path, mode, model, lang, top_k }) => {
    try {
      return okJson(scanFile(file_path, { mode, model, lang, topK: top_k }));
    } catch (e) {
      return errJson(e);
    }
  },
);

server.tool(
  'scan_workspace',
  'Zero-key batch scan of a local directory (.md/.txt/.rst/.tex), skipping node_modules/.git/dist and ranking hotspot files.',
  {
    dir_path: z.string().min(1).describe('Directory path to scan recursively'),
    mode: MODE_ENUM.optional().default('auto'),
    model: MODEL_ENUM.optional().default('auto'),
    lang: LANG_ENUM.optional().default('auto'),
    max_files: z.number().int().min(1).max(200).optional().default(50),
  },
  async ({ dir_path, mode, model, lang, max_files }) => {
    try {
      return okJson(scanWorkspace(dir_path, { mode, model, lang, maxFiles: max_files }));
    } catch (e) {
      return errJson(e);
    }
  },
);

server.tool(
  'extract_fact_lock',
  'Zero-key Fact-Lock v2 anchor extractor: lists protected numbers, prices, citations, LaTeX equations, code blocks, inline code, CLI flags, URLs, and dialogue quotes before rewriting.',
  {
    text: z.string().min(1).describe('Source text to extract protected anchors from'),
    mode: MODE_ENUM.optional().default('auto'),
    lang: LANG_ENUM.optional().default('auto'),
  },
  async ({ text, mode, lang }) => okJson(extractFactAnchors(text, mode, lang)),
);

server.tool(
  'verify_fact_diff',
  'Zero-key Fact-Lock v2 diff auditor: verifies all active domain anchors (numbers, prices, citations, equations, code blocks, CLI flags, URLs, quotes) and measures before/after style_signal_score change.',
  {
    original: z.string().min(1).describe('Original text before editing'),
    rewritten: z.string().min(1).describe('Rewritten text after editing'),
    mode: MODE_ENUM.optional().default('auto'),
    model: MODEL_ENUM.optional().default('auto'),
  },
  async ({ original, rewritten, mode, model }) => okJson(verifyFactDiff(original, rewritten, mode, model)),
);

server.tool(
  'deai_account',
  'Inspect Maliang Writer developer API key scopes, available credit balance, and De-AI pricing (requires MALIANG_API_KEY).',
  {},
  async () => {
    try {
      return okJson(await api.account());
    } catch (e) {
      return errJson(e);
    }
  },
);

server.tool(
  'deai_quote',
  'Quote billable Chinese characters and credits before submitting a Maliang De-AI API v1 job (requires MALIANG_API_KEY).',
  {
    text: z.string().optional().describe('Chinese text to quote'),
    chars: z.number().int().min(30).max(100000).optional().describe('Or pass non-whitespace char count directly'),
  },
  async ({ text, chars }) => {
    try {
      if (!text && !chars) {
        return errJson(new MaliangApiError(400, 'invalid_request', 'Provide either text or chars.'));
      }
      return okJson(await api.quote(text ? { text } : { chars }));
    } catch (e) {
      return errJson(e);
    }
  },
);

server.tool(
  'deai_rewrite',
  'Rewrite Chinese long-form prose via Maliang Writer Dedicated Chinese De-AI API v1 (supports Idempotency-Key, spend guard, and automatic post-rewrite Fact-Lock v2 verification; requires MALIANG_API_KEY).',
  {
    text: z.string().min(30).max(120000).describe('Chinese text to humanize (30 to 100,000 non-whitespace chars)'),
    mode: MODE_ENUM.optional().default('auto').describe('Domain profile for post-rewrite Fact-Lock v2 audit'),
    idempotency_key: z
      .string()
      .regex(/^[A-Za-z0-9_.:-]{4,128}$/)
      .optional()
      .describe('Optional Idempotency-Key (4-128 chars, [A-Za-z0-9_.:-])'),
    max_credits_guard: z.number().min(25).max(5000).optional().default(250).describe('Safety cap requiring confirmed=true if quoted credits exceed this'),
    confirmed: z.boolean().optional().default(false).describe('Set true after user confirms spend above max_credits_guard'),
    verify_facts: z.boolean().optional().default(true).describe('Automatically run verify_fact_diff on output'),
  },
  async ({ text, mode, idempotency_key, max_credits_guard, confirmed, verify_facts }) => {
    try {
      const res = await api.rewriteAndWait({
        text,
        idempotencyKey: idempotency_key,
        maxCreditsGuard: max_credits_guard,
        confirmed,
      });
      const out: Record<string, unknown> = { ...res };
      if (verify_facts && typeof res.job?.output === 'string' && res.job.output.trim()) {
        out.fact_audit = verifyFactDiff(text, res.job.output, mode);
      }
      return okJson(out);
    } catch (e) {
      return errJson(e);
    }
  },
);

server.tool(
  'deai_list_jobs',
  'List recent Maliang De-AI API jobs from the last 30 days (requires MALIANG_API_KEY).',
  {
    limit: z.number().int().min(1).max(50).optional().default(20),
  },
  async ({ limit }) => {
    try {
      return okJson(await api.listJobs(limit));
    } catch (e) {
      return errJson(e);
    }
  },
);

const transport = new StdioServerTransport();
await server.connect(transport);
