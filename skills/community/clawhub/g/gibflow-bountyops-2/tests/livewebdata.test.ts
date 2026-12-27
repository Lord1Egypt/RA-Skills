import test from "node:test";
import assert from "node:assert/strict";
import { fetchPageEvidence } from "../src/livewebdata.js";

function mockResponse({ status = 200, body, headers = {} }: {
  status?: number;
  body: unknown;
  headers?: Record<string, string>;
}): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: new Headers(headers),
    async json() { return body; }
  } as Response;
}

test("requires an API key", async () => {
  await assert.rejects(
    () => fetchPageEvidence("https://example.com", { apiKey: "" }),
    /LIVEWEBDATA_API_KEY/
  );
});

test("rejects non-public and invalid URLs before making a request", async () => {
  const previousFetch = globalThis.fetch;
  let called = false;
  globalThis.fetch = async () => {
    called = true;
    throw new Error("fetch should not be called");
  };
  try {
    for (const url of ["file:///etc/passwd", "http://localhost", "http://127.0.0.1", "https://user:pass@example.com"]) {
      await assert.rejects(() => fetchPageEvidence(url, { apiKey: "test-key" }));
    }
    assert.equal(called, false);
  } finally {
    globalThis.fetch = previousFetch;
  }
});

test("fetches one page in plain mode and returns normalized evidence", async () => {
  const previousFetch = globalThis.fetch;
  let requestedOptions: RequestInit | undefined;
  globalThis.fetch = async (_input, options) => {
    requestedOptions = options;
    return mockResponse({
      body: {
        requestId: "req_test_123",
        results: [{ title: "Example Docs", url: "https://example.com/docs", markdown: "# Evidence", textTruncated: false }],
        statuses: [{ status: "success", source: "livecrawled", fetchedAt: "2026-12-13T00:00:00.000Z", credits: 1 }]
      }
    });
  };
  try {
    const result = await fetchPageEvidence("https://example.com/docs", {
      apiKey: "unit-test-secret",
      idempotencyKey: "gibflow-test-123"
    });
    assert.equal(result.title, "Example Docs");
    assert.equal(result.content, "# Evidence");
    assert.equal(result.credits, 1);
    assert.equal(requestedOptions?.method, "POST");
    const headers = new Headers(requestedOptions?.headers);
    assert.equal(headers.get("Authorization"), "Bearer unit-test-secret");
    assert.equal(headers.get("Idempotency-Key"), "gibflow-test-123");
    const body = JSON.parse(String(requestedOptions?.body));
    assert.deepEqual(body.urls, ["https://example.com/docs"]);
    assert.equal(body.renderFallback, false);
    assert.equal(body.livecrawlTimeout, 7000);
  } finally {
    globalThis.fetch = previousFetch;
  }
});

test("surfaces provider failures without inventing page content", async () => {
  const previousFetch = globalThis.fetch;
  globalThis.fetch = async () => mockResponse({
    body: { statuses: [{ status: "error", credits: 0, error: { tag: "SOURCE_BLOCKED" } }] }
  });
  try {
    await assert.rejects(
      () => fetchPageEvidence("https://example.com", { apiKey: "unit-test-secret" }),
      /SOURCE_BLOCKED/
    );
  } finally {
    globalThis.fetch = previousFetch;
  }
});

test("preserves the idempotency key when the provider returns 202", async () => {
  const previousFetch = globalThis.fetch;
  globalThis.fetch = async () => mockResponse({ status: 202, body: {}, headers: { "Retry-After": "6" } });
  try {
    await assert.rejects(
      () => fetchPageEvidence("https://example.com", { apiKey: "unit-test-secret", idempotencyKey: "gibflow-pending-123" }),
      /6 seconds.*gibflow-pending-123/
    );
  } finally {
    globalThis.fetch = previousFetch;
  }
});