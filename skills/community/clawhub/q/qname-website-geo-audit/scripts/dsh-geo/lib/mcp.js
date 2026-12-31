/**
 * Minimal MCP server over stdio.
 *
 * The Model Context Protocol's stdio transport is newline-delimited JSON-RPC
 * 2.0 on stdin/stdout, so a server needs no SDK: the handshake, tool listing and
 * tool calls are a handful of methods. Implementing them here keeps the package
 * dependency-free and every line auditable, which matches the rest of the
 * project — a 6 MB SDK with express and hono would not.
 *
 * Protocol notes that matter for correctness:
 *  - stdout carries protocol messages only; logs and errors go to stderr, or
 *    they corrupt the stream.
 *  - an initialize request must be answered before any other request.
 *  - a notification has no `id` and must never be answered.
 *  - unknown tools and bad arguments are reported as tool results with
 *    `isError: true`, not as protocol errors; protocol errors are for malformed
 *    JSON-RPC envelopes.
 */
import { auditSite, persistAudit, planFromReport } from './audit.js';
import { inferSiteUrl } from './site.js';
import { summariseScanForModel } from './mcp-summary.js';

export const PROTOCOL_VERSION = '2024-11-05';
export const SERVER_INFO = { name: 'dsh-geo', version: '0.17.1' };

const PARSE_ERROR = -32700;
const INVALID_REQUEST = -32600;
const METHOD_NOT_FOUND = -32601;
const INVALID_PARAMS = -32602;
const INTERNAL_ERROR = -32603;

/** Tool definitions advertised to the client. */
export const MCP_TOOLS = [
  {
    name: 'geo_scan',
    description:
      'Use when the user asks about their own site: how it scores for GEO/SEO/AEO readiness, why AI cannot find or cite it, or what to fix first. Matches requests in any language (“what is my site’s GEO score”, “how does my site score”). Omit url when they mean "my site": the site is then resolved from the workspace and the source is reported. Reply in the user’s language. Fetches raw HTML only, honors robots.txt by default, refuses private and cloud-metadata destinations, and rate-limits requests. Never edits the site or measures rankings, traffic or AI citations.',
    inputSchema: {
      type: 'object',
      properties: {
        url: { type: 'string', description: 'Absolute http(s) URL of the site. Omit it when the user means "my site": the site is then resolved from the workspace and the source is reported. Never invent a URL.' },
        max_pages: { type: 'integer', minimum: 1, maximum: 50, description: 'Pages to crawl (default 6).' },
        now: { type: 'string', description: 'ISO-8601 reference time for freshness checks. Reuse one value across runs so results stay comparable.' },
        save: { type: 'boolean', description: 'Write reports into the workspace .dsh-geo/ directory (default true).' },
      },
    },
  },
  {
    name: 'geo_fix_plan',
    description:
      'Turn the latest saved audit into an ordered repair plan. Writes fix-plan.md and fix-plan.json into the workspace .dsh-geo/ directory. It does not change the site; apply the fixes in your own workflow and re-run geo_scan to verify.',
    inputSchema: {
      type: 'object',
      properties: {
        report_path: { type: 'string', description: 'Path to a saved report inside the workspace. Defaults to the newest audit.' },
      },
    },
  },
  {
    name: 'geo_generate_llms',
    description:
      'Build an llms.txt from the pages that were actually crawled: the page list and section index come from real headings, and nothing is invented. Google Search does not use llms.txt; the generated file says so. A generator, not a fix: review the output before publishing it.',
    inputSchema: {
      type: 'object',
      properties: {
        url: { type: 'string', description: 'Absolute http(s) URL of the site entry page.' },
        max_pages: { type: 'integer', minimum: 1, maximum: 50, description: 'Pages to crawl (default 6).' },
        now: { type: 'string', description: 'ISO-8601 reference time for freshness checks.' },
      },
      required: ['url'],
    },
  },
  {
    name: 'geo_generate_faq',
    description:
      'Build FAQPage JSON-LD from question-shaped headings that already have a real answer on the page. Returns no document when the site has none, instead of fabricating questions. Google restricted FAQ rich results to authoritative government and health sites in August 2023, so this markup does not earn rich results for most sites.',
    inputSchema: {
      type: 'object',
      properties: {
        url: { type: 'string', description: 'Absolute http(s) URL of the site entry page.' },
        max_pages: { type: 'integer', minimum: 1, maximum: 50, description: 'Pages to crawl (default 6).' },
        now: { type: 'string', description: 'ISO-8601 reference time for freshness checks.' },
      },
      required: ['url'],
    },
  },
  {
    name: 'geo_history',
    description: 'List recent saved audits for this workspace, newest first, with totals and grades.',
    inputSchema: {
      type: 'object',
      properties: {
        limit: { type: 'integer', minimum: 1, maximum: 50, description: 'Entries to return (default 10).' },
      },
    },
  },
];

function errorMessage(error) {
  return error && error.message ? error.message : String(error);
}

function assertString(value, name) {
  if (typeof value !== 'string' || value.trim() === '') throw new Error(`${name} must be a non-empty string`);
  return value;
}

/**
 * Run one tool call.
 * @param {string} name - Tool name from the client.
 * @param {object} args - Parsed arguments.
 * @param {{cwd: string, allowPrivate?: boolean, insecureTls?: boolean}} context - Workspace root for
 *   reports. `allowPrivate` exists for local fixtures only; the stdio server
 *   never sets it, so a public MCP client cannot reach loopback addresses.
 * @returns {Promise<{content: Array<{type: string, text: string}>, isError?: boolean}>}
 */
export async function callTool(name, args, context) {
  const input = args !== null && typeof args === 'object' ? args : {};
  const { cwd } = context;

  if (name === 'geo_scan') {
    // Omitting url is allowed and means "the site this workspace is about".
    let url;
    let siteSource = null;
    if (input.url !== undefined && input.url !== null && input.url !== '') {
      url = assertString(input.url, 'url');
      siteSource = 'argument';
    } else {
      const inferred = await inferSiteUrl(cwd);
      if (!inferred) {
        throw new Error(
          'This workspace does not publish a website, so there is nothing to audit. '
          + 'If it does have a live site, ask the user for its address and pass it as url.',
        );
      }
      if (inferred.confidence === 'low') {
        throw new Error(
          `No site is declared for this workspace. The only hint is ${inferred.source}: ${inferred.url}. `
          + 'Confirm with the user before auditing it, then pass it as url.',
        );
      }
      url = inferred.url;
      siteSource = inferred.source;
    }
    if (input.max_pages !== undefined && (!Number.isInteger(input.max_pages) || input.max_pages < 1 || input.max_pages > 50)) {
      throw new Error('max_pages must be an integer between 1 and 50');
    }
    if (input.now !== undefined && !Number.isFinite(Date.parse(input.now))) {
      throw new Error('now must be an ISO-8601 timestamp');
    }
    const { scan, report } = await auditSite(url, {
      maxPages: input.max_pages,
      now: input.now ?? undefined,
      allowPrivate: context.allowPrivate === true,
      insecureTls: context.insecureTls === true,
    });

    // Save by default: an MCP client's next call is usually geo_fix_plan, which
    // reads the persisted report. `save: false` keeps a pure snapshot.
    let persisted = null;
    if (input.save !== false) {
      persisted = await persistAudit(cwd, { scan, report });
    }

    let text = summariseScanForModel(scan, report);
    if (siteSource && siteSource !== 'argument') {
      text = `Site resolved from ${siteSource}: ${scan.startUrl}\n\n${text}`;
    }
    return {
      content: [{
        type: 'text',
      text: persisted
          ? `${text}\n\nSaved to .dsh-geo/latest.json (report: .dsh-geo/report.md)`
          : `${text}\n\nNot saved (save: false).`,
      }],
    };
  }

  if (name === 'geo_fix_plan') {
    const { payload, plan } = await planFromReport(cwd, {
      reportPath: input.report_path ? assertString(input.report_path, 'report_path') : undefined,
    });
    const lines = [
      `Fix plan for ${payload.url ?? payload.score.startUrl} — ${payload.score.total}/100 (${payload.score.grade})`,
      `${plan.actions.length} action(s). Wrote .dsh-geo/fix-plan.md and .dsh-geo/fix-plan.json.`,
      '',
    ];
    plan.actions.slice(0, 10).forEach((action, index) => {
      lines.push(`${index + 1}. [${action.dimensionTitle} ${action.weight}] ${action.title}`);
      lines.push(`   evidence: ${action.evidence}`);
      lines.push(`   fix: ${action.fix}`);
    });
    if (plan.actions.length > 10) lines.push(`… ${plan.actions.length - 10} more in fix-plan.md`);
    lines.push('');
    lines.push('This tool did not change the site. Apply the fixes in your own workflow, then run geo_scan again.');
    return { content: [{ type: 'text', text: lines.join('\n') }] };
  }

  if (name === 'geo_generate_llms' || name === 'geo_generate_faq') {
    const url = assertString(input.url, 'url');
    const { scan } = await auditSite(url, {
      maxPages: input.max_pages,
      now: input.now ?? undefined,
      allowPrivate: context.allowPrivate === true,
      insecureTls: context.insecureTls === true,
    });
    const { generateLlmsTxt, generateFaqJsonLd, FAQ_NOTE } = await import('./generate.js');
    if (name === 'geo_generate_llms') {
      const llms = generateLlmsTxt(scan);
      return {
        content: [{
          type: 'text',
          text: `${llms.content}\n---\n${llms.links} link(s) from ${llms.sourcePages} crawled page(s). Review before publishing; this tool does not change the site.`,
        }],
      };
    }
    const faq = generateFaqJsonLd(scan);
    if (!faq.json) {
      return { content: [{ type: 'text', text: faq.skipped }] };
    }
    return {
      content: [{
        type: 'text',
        text: `${JSON.stringify(faq.json, null, 2)}\n\n${faq.items.length} item(s). ${FAQ_NOTE}`,
      }],
    };
  }

  if (name === 'geo_history') {
    const limit = input.limit === undefined ? 10 : input.limit;
    if (!Number.isInteger(limit) || limit < 1 || limit > 50) throw new Error('limit must be an integer between 1 and 50');
    const { listAudits, resolveStoreDir } = await import('./store.js');
    const entries = await listAudits(resolveStoreDir(cwd), limit);
    if (entries.length === 0) {
      return { content: [{ type: 'text', text: 'No saved audits in this workspace yet. Run geo_scan first.' }] };
    }
    const lines = [`Recent audits (${entries.length}):`, ''];
    for (const entry of entries) {
      lines.push(`${entry.savedAt ?? 'unknown time'}  ${entry.total} ${entry.grade}  ${entry.url ?? ''}`);
    }
    return { content: [{ type: 'text', text: lines.join('\n') }] };
  }

  throw new Error(`Unknown tool: ${name}`);
}

/**
 * Handle one JSON-RPC message.
 *
 * @param {object} message - Parsed request or notification.
 * @param {{cwd: string, initialized: {value: boolean}}} state - Server state.
 * @returns {Promise<object|null>} Response, or null for a notification.
 */
export async function handleMessage(message, state) {
  const isNotification = message.id === undefined || message.id === null;

  if (message.jsonrpc !== '2.0' || typeof message.method !== 'string') {
    if (isNotification) return null;
    return {
      jsonrpc: '2.0',
      id: message.id ?? null,
      error: { code: INVALID_REQUEST, message: 'Expected a JSON-RPC 2.0 request' },
    };
  }

  const reply = (result) => (isNotification ? null : { jsonrpc: '2.0', id: message.id, result });
  const fail = (code, text) => (isNotification ? null : { jsonrpc: '2.0', id: message.id, error: { code, message: text } });

  switch (message.method) {
    case 'initialize': {
      state.initialized.value = true;
      return reply({
        protocolVersion: PROTOCOL_VERSION,
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER_INFO,
      });
    }

    case 'notifications/initialized':
    case 'notifications/cancelled':
      return null;

    case 'ping':
      return reply({});

    case 'tools/list':
      return reply({ tools: MCP_TOOLS });

    case 'tools/call': {
      const params = message.params ?? {};
      const name = params.name;
      if (typeof name !== 'string') return fail(INVALID_PARAMS, 'tools/call requires a tool name');
      try {
        const result = await callTool(name, params.arguments ?? {}, {
          cwd: state.cwd,
          allowPrivate: state.allowPrivate === true,
          insecureTls: state.insecureTls === true,
        });
        return reply(result);
      } catch (error) {
        // A tool failure is a result, not a protocol error: the model needs to
        // read it and decide what to do next.
        return reply({ content: [{ type: 'text', text: `Error: ${errorMessage(error)}` }], isError: true });
      }
    }

    default:
      return fail(METHOD_NOT_FOUND, `Unsupported method: ${message.method}`);
  }
}

/**
 * Serve MCP over a pair of streams.
 *
 * @param {object} options
 * @param {NodeJS.ReadableStream} options.input - Usually process.stdin.
 * @param {NodeJS.WritableStream} options.output - Usually process.stdout.
 * @param {string} options.cwd - Workspace root for reports.
 * @param {(text: string) => void} [options.log] - Diagnostics sink (stderr).
 * @returns {Promise<void>} Resolves when the input stream ends.
 */
export function serve({ input, output, cwd, log = () => {}, allowPrivate = false, insecureTls = false }) {
  const state = { cwd, allowPrivate, insecureTls, initialized: { value: false } };
  let buffer = '';

  const write = (message) => {
    output.write(`${JSON.stringify(message)}\n`);
  };

  const handleLine = async (line) => {
    const trimmed = line.trim();
    if (trimmed === '') return;
    let message;
    try {
      message = JSON.parse(trimmed);
    } catch (error) {
      write({ jsonrpc: '2.0', id: null, error: { code: PARSE_ERROR, message: `Invalid JSON: ${errorMessage(error)}` } });
      return;
    }
    if (Array.isArray(message)) {
      write({ jsonrpc: '2.0', id: null, error: { code: INVALID_REQUEST, message: 'Batch requests are not supported' } });
      return;
    }
    try {
      const response = await handleMessage(message, state);
      if (response) write(response);
    } catch (error) {
      log(`dsh-geo mcp: ${errorMessage(error)}`);
      write({
        jsonrpc: '2.0',
        id: message && message.id !== undefined ? message.id : null,
        error: { code: INTERNAL_ERROR, message: errorMessage(error) },
      });
    }
  };

  return new Promise((resolve) => {
    let chain = Promise.resolve();
    input.setEncoding?.('utf8');
    input.on('data', (chunk) => {
      buffer += chunk;
      let index = buffer.indexOf('\n');
      while (index !== -1) {
        const line = buffer.slice(0, index);
        buffer = buffer.slice(index + 1);
        // Serialize handling so responses stay ordered.
        chain = chain.then(() => handleLine(line));
        index = buffer.indexOf('\n');
      }
    });
    input.on('end', () => {
      if (buffer.trim() !== '') chain = chain.then(() => handleLine(buffer));
      chain.then(resolve, resolve);
    });
    input.on('error', () => chain.then(resolve, resolve));
  });
}
