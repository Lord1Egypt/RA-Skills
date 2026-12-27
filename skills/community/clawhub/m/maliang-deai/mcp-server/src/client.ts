/**
 * Native Node 18+ client for Maliang Writer External De-AI API v1 (v0.2).
 */
import crypto from 'node:crypto';

const DEFAULT_BASE_URL = 'https://maliangwriter.com/api/v1/external/v1';
const TERMINAL = new Set(['succeeded', 'partial', 'failed']);
const IDEM_RE = /^[A-Za-z0-9_.:-]{4,128}$/;

export class MaliangApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly details?: unknown,
  ) {
    super(`HTTP ${status} [${code}]: ${message}`);
  }
}

export class MaliangDeAiApiClient {
  private readonly apiKey: string;
  private readonly baseUrl: string;

  constructor(apiKey?: string, baseUrl?: string) {
    this.apiKey = (apiKey ?? process.env.MALIANG_API_KEY ?? '').trim();
    this.baseUrl = (baseUrl ?? process.env.MALIANG_API_BASE_URL ?? DEFAULT_BASE_URL).replace(/\/+$/, '');
  }

  private requireKey(): string {
    if (!this.apiKey) {
      throw new MaliangApiError(
        401,
        'MISSING_API_KEY',
        'MALIANG_API_KEY is not configured. Create a key at https://maliangwriter.com/developer/api-keys?source=deai-mcp (free accounts include 1,000 credits/month).',
      );
    }
    return this.apiKey;
  }

  private async request<T>(method: string, path: string, body?: unknown, extraHeaders?: Record<string, string>): Promise<T> {
    const key = this.requireKey();
    const headers: Record<string, string> = {
      Authorization: `Bearer ${key}`,
      Accept: 'application/json',
      'User-Agent': 'maliang-deai-mcp/0.2.0',
      ...extraHeaders,
    };
    const init: RequestInit = { method, headers, signal: AbortSignal.timeout(45_000) };
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json; charset=utf-8';
      init.body = JSON.stringify(body);
    }
    const resp = await fetch(`${this.baseUrl}${path}`, init);
    const raw = await resp.text();
    let parsed: any = {};
    try {
      parsed = raw.trim() ? JSON.parse(raw) : {};
    } catch {
      parsed = { message: raw.slice(0, 300) };
    }
    if (!resp.ok || parsed?.success === false) {
      throw new MaliangApiError(
        resp.status,
        String(parsed?.code || parsed?.errorCode || `HTTP_${resp.status}`),
        String(parsed?.message || parsed?.error || `Request failed with HTTP ${resp.status}`),
        parsed,
      );
    }
    return (parsed?.data !== undefined ? parsed.data : parsed) as T;
  }

  account() {
    return this.request<Record<string, any>>('GET', '/account');
  }

  quote(params: { text?: string; chars?: number }) {
    return this.request<Record<string, any>>('POST', '/de-ai/quote', params);
  }

  submitJob(text: string, idempotencyKey?: string) {
    const nonWs = text.replace(/\s+/g, '').length;
    if (nonWs < 30) {
      throw new MaliangApiError(400, 'too_short', 'Input must contain at least 30 non-whitespace characters.');
    }
    if (nonWs > 100_000) {
      throw new MaliangApiError(400, 'too_long', 'Input exceeds the 100,000 non-whitespace character limit per job.');
    }
    const headers: Record<string, string> = {};
    if (idempotencyKey) {
      const clean = idempotencyKey.trim();
      if (!IDEM_RE.test(clean)) {
        throw new MaliangApiError(400, 'invalid_idempotency_key', 'Idempotency-Key must match ^[A-Za-z0-9_.:-]{4,128}$.');
      }
      headers['Idempotency-Key'] = clean;
    }
    return this.request<Record<string, any>>('POST', '/de-ai/jobs', { text }, headers);
  }

  getJob(jobId: string, full = true) {
    return this.request<Record<string, any>>('GET', `/de-ai/jobs/${encodeURIComponent(jobId)}?full=${full ? 'true' : 'false'}`);
  }

  listJobs(limit = 20) {
    const n = Math.max(1, Math.min(50, Math.floor(limit)));
    return this.request<Array<Record<string, any>>>('GET', `/de-ai/jobs?limit=${n}`);
  }

  async rewriteAndWait(params: {
    text: string;
    idempotencyKey?: string;
    maxCreditsGuard?: number;
    confirmed?: boolean;
    pollIntervalMs?: number;
    maxWaitMs?: number;
  }) {
    const nonWs = params.text.replace(/\s+/g, '').length;
    if (nonWs < 30) {
      throw new MaliangApiError(400, 'too_short', 'Input must contain at least 30 non-whitespace characters.');
    }
    if (nonWs > 100_000) {
      throw new MaliangApiError(400, 'too_long', 'Input exceeds the 100,000 non-whitespace character limit per job.');
    }

    const quote = await this.quote({ text: params.text });
    const quoted = Number(quote.quotedCredits || 0);
    if (quote.affordable === false) {
      throw new MaliangApiError(
        402,
        'insufficient_credits',
        `Estimated ${quoted} credits, but account has ${quote.availableCredits} available.`,
        quote,
      );
    }
    const guard = params.maxCreditsGuard ?? 250;
    if (quoted > guard && !params.confirmed) {
      throw new MaliangApiError(
        412,
        'CONFIRMATION_REQUIRED',
        `Estimated ${quoted} credits for ${quote.chars} billable chars exceeds spend guard (${guard} credits). Ask the user to confirm, then call again with confirmed=true.`,
        quote,
      );
    }

    const idem =
      params.idempotencyKey ||
      `ml-${crypto.createHash('sha256').update(params.text, 'utf8').digest('hex').slice(0, 20)}`;
    const created = await this.submitJob(params.text, idem);
    const jobId = String(created.id || '');
    if (!jobId) {
      throw new MaliangApiError(500, 'INVALID_RESPONSE', 'API did not return a job id.', created);
    }

    let finalJob = created;
    if (!(TERMINAL.has(String(created.status)) && typeof created.output === 'string')) {
      const deadline = Date.now() + (params.maxWaitMs ?? 300_000);
      const step = Math.max(500, params.pollIntervalMs ?? 2000);
      while (true) {
        const cur = await this.getJob(jobId, false);
        if (TERMINAL.has(String(cur.status))) {
          finalJob = await this.getJob(jobId, true);
          break;
        }
        if (Date.now() >= deadline) {
          throw new MaliangApiError(504, 'POLL_TIMEOUT', `Job ${jobId} timed out (last status: ${cur.status}).`, cur);
        }
        await new Promise((r) => setTimeout(r, step));
      }
    }

    return { quote, idempotency_key: idem, replayed: Boolean(created.replayed), job: finalJob };
  }
}
