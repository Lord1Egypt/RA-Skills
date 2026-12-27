# Security, Multi-Tenancy, Encryption & Common Pitfalls

## 1. Multi-Tenant & Per-User Isolation

- Semcache reuses answers inside `(cache_id, bundle_id, bundle_version)`.
- **Versions separate document revisions, not people.** Always run your app's authorization check *before* querying Semcache.
- Use **separate caches with cache-scoped API keys** when tenants require hard security boundaries or different data residency regions.
- Use **`bundle_id`** to separate documents, workspaces, or knowledge bases inside a cache.
- Never store user-private data (account balances, personal PII answers) inside a shared bundle — pass `cacheable: false`.
- Keep question text clean: client-side encryption protects stored answers, not `question` or `bundle_id`. Strip credentials and unnecessary personal identifiers before querying.

## 2. Zero-Knowledge Client-Side AES-256-GCM Encryption

Answers are encrypted locally before leaving your app and decrypted locally on reads, listings, and diffs. TypeScript, Python, Rust, Go, and `@semcache/mcp` share one identical key format.

- Generate a 32-byte base64 key once:
  - TypeScript: `Keyring.generateKeyBase64()`
  - Python: `Keyring.generate_key_base64()`
- Rotate keys with zero downtime by passing the new key as `current` and older keys in `previous`.

## 3. Versioned Bundles & Cross-Version Diffs

- Compute `bundleVersion([(name, content), ...])` (TS) or `bundle_version([(name, content), ...])` (Python) whenever source documents change.
- Never overwrite an older version in place — switching to the new version invalidates stale answers instantly while keeping old versions available for `bundle.diff(v1, v2, question)`.

## 4. Common Pitfalls to Avoid

1. **Wrong Python package:** Always install `semcache-sdk`, never `pip install semcache`.
2. **Mutually exclusive options:**
   - Pass either `region` or `endpoint` (never both).
   - Pass either `expireInSeconds` / `expire_in_seconds` or `expireAt` / `expire_at` (never both).
   - Pass at most one write guard (`onlyIfNew`, `ifMatch`, or `ifRevision`).
3. **Regional `421 wrong_region` errors:** Never swallow `421` in `"active"` mode. Pin `region: "eu-central-1"` (or opt in to `followRegionRedirects: true` when connecting through `https://api.semcache.io`).
4. **Stuffing entire RAG documents into `question`:** Keep `question` focused on the user's question; represent the retrieved/source document set via `(bundle_id, bundle_version)`.
5. **Caching tool calls or partial streams:** Never cache side-effecting tool outputs, truncated `length` completions, or cancelled streams.
