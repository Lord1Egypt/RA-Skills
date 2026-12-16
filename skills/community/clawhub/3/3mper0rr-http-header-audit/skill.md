---
name: http-header-audit
description: Audits HTTP response headers against a hardening baseline and returns findings with severity plus copy-paste fixes. Use when the user pastes response headers, a curl -I dump, or asks to review CSP, HSTS, CORS, or cookie flags.
---

# HTTP Header Audit

Passive review of headers the user supplies. Only fetch headers yourself if the
user explicitly authorizes the target; a single `curl -sSI` is the maximum.

## Checks

| Check | Pass condition | Severity if failed |
|-------|----------------|--------------------|
| HSTS | `max-age >= 15552000`, `includeSubDomains` on HTTPS | Medium |
| CSP | present; no `unsafe-inline`/`unsafe-eval` in `script-src`; no wildcard sources | Medium |
| Framing | `frame-ancestors 'none'/'self'` or `X-Frame-Options: DENY/SAMEORIGIN` | Medium |
| MIME sniffing | `X-Content-Type-Options: nosniff` | Low |
| Referrer | `Referrer-Policy: strict-origin-when-cross-origin` or stricter | Low |
| Permissions | `Permissions-Policy` restricts camera/microphone/geolocation | Info |
| CORS | no `ACAO: *` together with `ACAC: true`; no blind origin reflection; no `null` | High |
| Cookies | session cookies have `Secure`, `HttpOnly`, `SameSite=Lax/Strict` | High if session cookie, else Medium |
| Disclosure | `Server`, `X-Powered-By`, `X-AspNet-Version` without version strings | Low |
| Caching | authenticated responses use `Cache-Control: no-store` | Low |
| Isolation | `Cross-Origin-Opener-Policy: same-origin` where applicable | Info |

## Output

1. One-line verdict: `X findings (H high / M medium / L low)`.
2. Findings table: `Header | Observed | Expected | Severity | Impact (1 line)`.
3. **Fix block** — only the headers that need changing, e.g.:

```
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
```

4. **Not assessable from headers alone**: list what needs a browser or an
   authenticated session (DOM XSS, CSP bypass via JSONP endpoints, cookie
   scope on subdomains).

## Rules

- Judge cookies by name/context; if you cannot tell which cookie is the session
  cookie, say so instead of guessing.
- A missing header is a hardening gap, not a confirmed vulnerability. Never
  write "exploitable" without evidence.
- If the input is truncated, audit what is present and flag the gap.
