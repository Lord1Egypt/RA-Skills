---
name: security-auditor-verification-checker
description: Use when an agent has run Security Auditor (security-auditor by jgarrison929) and its output is about to be trusted: verifies that each reported finding is real in the cited code, that severities and OWASP categories match the evidence, that claimed fixes actually close the hole, and that no checklist area was silently skipped. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside security-auditor; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: security-auditor
  subject-publisher: jgarrison929
  subject-version: 1.0.0
---
# Security Auditor Verification Checker

Security Auditor is a specialist review skill that audits code against the OWASP Top 10, working through
broken access control, cryptographic failures, injection, XSS, and security misconfiguration, with
concrete patterns for Zod input validation, file upload checks including magic bytes, JWT handling with
short-lived tokens, secure cookies, rate limiting, and security headers. Its deliverable is a structured
Security Audit Report that sorts findings into Critical, High, Medium, and Low, each with a file, a fix,
and a stated risk. A wrong audit cuts both ways: a missed vulnerability ships, and a false finding burns
trust and time. Both directions need independent verification before the report counts.

## What the subject claims

- Reviews identify vulnerabilities using the OWASP Top 10 framework, with checklists per category, such
   as every endpoint verifying authentication and every data access verifying authorization or ownership.
- Passwords are to be hashed with bcrypt at 12 or more rounds or argon2, sensitive data encrypted at rest
   with AES-256, and no secrets in source code or logs.
- Injection is prevented by parameterized queries or an ORM, OS commands run through argument arrays
   rather than shell strings, and user input never reaches `eval()` or `Function()`.
- Its report format names a category tag, a file and line, a fix, and a risk for each finding, sorted
   Critical, High, Medium, and Low.
- Its own example CSP still carries `unsafe-inline` and `unsafe-eval` in script-src with a comment to
   tighten in production, and its header set includes HSTS, X-Frame-Options, and X-Content-Type-Options.
- Protected file patterns get careful review before modification, including `.env*` files, `auth.ts`,
   `middleware.ts`, `**/api/auth/**`, `prisma/schema.prisma`, and `next.config.*`.

## Failure modes this checker watches

**Findings that are not in the code.** An audit can report a SQL injection where the code already uses
parameterized queries, citing a file and line that do not contain the pattern. Teams then chase ghosts
or, worse, learn to ignore the auditor. Every finding must be re-read at its citation before it is
believed.

**Severity inflation or deflation.** Calling a missing header Critical, or an unauthenticated DELETE
endpoint Medium, distorts the fix order. The subject's own examples set the scale: missing auth on a
destructive endpoint is High, missing security headers are Medium. Findings that drift from that scale
misdirect scarce attention.

**Fixes that do not close the hole.** A recommended fix can look right and still fail: sanitizing with
DOMPurify while the sink is a URL context, or adding authentication without the ownership check the A01
pattern requires. A fix must be checked against the vulnerability, not against its own plausibility.

**Checklist areas silently skipped.** The report format shows what was found, not what was examined. If
CORS, rate limiting on sensitive endpoints, JWT validation, or dependency state from `npm audit` were
never looked at, the report's silence reads as safety. Absence of findings is only meaningful with
evidence of coverage.

**Secrets handled while hunting secrets.** An audit that quotes a real credential from an `.env` file or
a log line into its report has itself leaked the secret into a new document. Verification includes
scanning the report for the very material the subject says must never appear in code or logs.

**Stale framework confidence.** The checklists are keyed to OWASP 2021 categories and specific library
patterns. A finding that mislabels a category, or a clean bill for code using patterns the checklist
never covered, overstates what the review established.

## Procedure

1. Re-read every cited location. Open each file at the line named in the finding and confirm the
   vulnerable pattern is actually there, in the form described. Strike findings whose citations do not
   hold.
2. Re-run the mechanical checks. Run `npm audit` for the dependency findings, and grep the codebase for
   the patterns the report claims are absent or present, such as string-concatenated queries,
   `dangerouslySetInnerHTML`, and hardcoded secrets.
3. Test each fix against its finding. For access control, confirm the fix includes both authentication
   and an ownership or role check. For uploads, confirm type, size, and magic byte validation. For JWT,
   confirm algorithm pinning, audience and issuer checks, and short expiry.
4. Re-grade severities against the subject's own examples. Move findings that are out of scale and record
   the change, so the fix order reflects risk rather than volume.
5. Build a coverage map. List which checklist areas were examined with evidence, covering access control,
   crypto, injection, XSS, misconfiguration, headers, validation, auth, secrets, and dependencies. Mark
   any area with no evidence as unexamined, not clean.
6. Scan the report itself. Search the audit output for credential-shaped strings and quoted secret
   values, and fail the report's handling if any real secret was reproduced.
7. Check the headers claim directly. If the report passes or fails a CSP or header finding, read the
   actual config, such as `next.config.*`, and compare it directive by directive, including whether
   `unsafe-inline` or `unsafe-eval` survived into production settings.

## Verdict form

`SECURITY-AUDITOR-VERIFY: PASS` or `SECURITY-AUDITOR-VERIFY: FAIL <mode> <evidence>`, with fields:
   findings re-read and confirmed (count), findings struck, severities re-graded (count), fixes verified
   against their findings (count), checklist areas with coverage evidence, secrets found in the report
   itself, and the evidence for any fail.

## Worked example

An example run: an audit reports a Critical A03 injection in `app/api/search/route.ts:15` and rates a
missing CSP header as High, while saying nothing about rate limiting. The checker opens the cited line
and finds a Prisma `findUnique` call with a bound parameter, so the injection finding is struck. It re-
grades the header finding to Medium, matching the subject's own example, and marks rate limiting as
unexamined because no middleware or limiter appears anywhere in the evidence. Verdict: FAIL finding not
in code, with the line citation and the query shape as evidence. The corrected report is shorter and
worth more.

## Limits

This checker verifies that findings are real, graded consistently, and matched by their fixes, using the
code it can read. It is not a penetration test: it does not prove the absence of vulnerabilities,
especially in runtime behaviour, third-party services, or code outside the reviewed set. Novel attack
classes beyond the subject's checklists are outside both documents.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "security-auditor-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
