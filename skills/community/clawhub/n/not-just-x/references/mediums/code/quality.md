# Code quality
Use when: code quality reports, findings and review checklists, static analysis summaries, refactoring or technical-debt notes, standards crosswalks and secure-coding guidance. For a plain review reply or issue, use `commits-pr.md`; for lint messages and logs, use `errors-logs.md`.

## Specific checks
- **Evidence before verdict.** Quote the file, symbol, line and the smallest code fragment that shows the issue. Say what the code does now, the trigger or input that exposes the problem, and the impact. If you did not run a tool or test, say "not run" or "unchecked"; never invent counts, severity scores, coverage numbers or passing checks.
- **Use a plain severity scale.** State the scale once and use it consistently, for example blocker (wrong result, data loss or exploitable flaw), major (real failure or hard maintenance cost), minor (local clarity or consistency issue), nit (optional preference). Severity is about impact and likelihood, not taste.
- **Name the standard only when it helps.** Use the exact standard, edition and requirement ID when the source gives one, such as ISO/IEC 25010:2023 quality characteristics, ISO/IEC 5055:2021 structural measures, OWASP ASVS 5.0.0 requirement IDs, CWE IDs, SEI CERT rule IDs, NIST SP 800-218 SSDF practices or WCAG 2.2 success criteria. Do not invent a clause or requirement number. A mapping is a pointer for review, not proof of compliance or certification.
- **Separate facts, risks and preferences.** A test failure or out-of-bounds read is a fact; a maintenance risk is a judgement with a reason; naming style is a preference unless the project style guide requires it. Keep the writer's/team's existing conventions and style guide ahead of generic advice.
- **Make the fix actionable and small.** Say the concrete change, the test or check that should fail before and pass after, and any migration or rollback risk. Do not tell a team to "refactor everything" or "use best practices". Leave a missing fact as `[fill in: owner/date/test?]` rather than inventing it.
- **Keep security and privacy honest.** Describe the threat and affected input without publishing secrets, tokens, private data or a working exploit payload against a real target. Redact sensitive values and point to `SECURITY.md` for vulnerability reporting.
- **Indonesian reports** keep technical terms the team actually uses (test, deploy, input, error, endpoint), write actions with bare verbs, and keep every code identifier, flag, number and standard ID exact. Keep hyphenated line ranges such as `42-51` exact too; do not turn the hyphen into an en dash.

## Standards lenses (short reference)
- **ISO/IEC 25010:2023:** nine product quality characteristics: functional suitability, performance efficiency, compatibility, interaction capability, reliability, security, maintainability, flexibility and safety.
- **ISO/IEC 5055:2021:** automated source-code measures for security, reliability, performance efficiency and maintainability, built from severe CWE weaknesses.
- **OWASP ASVS 5.0.0 / OWASP Top 10:** verifiable web application security requirements and common risk categories.
- **CWE Top 25 (2025) / SEI CERT:** common weakness identifiers and language-specific secure-coding rules (C, C++, Java, Perl, Android).
- **NIST SP 800-218 SSDF 1.1:** secure development practices grouped as prepare the organization, protect the software, produce well-secured software and respond to vulnerabilities.
- **WCAG 2.2:** accessibility success criteria for web content and UI copy.
- **Google Engineering Practices and style guides:** practical code review criteria (design, functionality, complexity, tests, naming, comments, style, documentation) and language conventions; use the project's own guide first.

Full links and the project self-check are in [docs/CODE-QUALITY.md](../../../../../docs/CODE-QUALITY.md).

## Avoid
- "The code is clean, robust and enterprise-grade", "100% secure", "fully compliant", "best-in-class" or "industry-leading" without a named check and evidence.
- A wall of findings with no location, trigger, impact or suggested check; a severity badge with no reason.
- Copying a generic standard checklist onto a small project and calling every gap a blocker.
- Comments about the author ("sloppy work", "obviously wrong") instead of the code and its effect.
- Claiming a linter, type checker, security scan or test suite passed when it was skipped or never run.

## Example (finding, English)
Before: "This module has some serious code quality issues and does not follow best practices. The error handling is bad and could be a security risk. It should be refactored to be more robust and compliant with ISO standards."
After: "`parseInvoice` in `billing/parse.mjs` (lines 42-51) calls `JSON.parse` on the uploaded request body without a size limit or `try/catch`; malformed input throws an unhandled `SyntaxError` and returns a 500. Impact: one bad upload fails the request and fills the error log. Suggested fix: reject bodies over 1 MB before parsing and return a 400 with the field name. Add a test with `"{bad"` that expects 400. CWE-20 (input validation) is the closest mapping; no security scan has been run."

## Example (review checklist item, Indonesian)
Before: "Kualitas kodenya kurang bagus dan belum mengikuti standar global. Sebaiknya semua fungsi dirapikan agar lebih bersih dan aman."
After: "Temuan major: `hitungTotal` di `keranjang.js` baris 18-24 menjumlahkan `harga` tanpa memeriksa `null`; satu item tanpa harga membuat total `NaN`. Dampak: pesanan tersimpan dengan total kosong. Perbaikan: lewati atau tolak item tanpa `harga`, lalu tambah tes satu item tanpa harga yang harus mengembalikan galat validasi. Belum ada pemindaian keamanan yang dijalankan."

## Second pass for this medium
- Does every finding quote a location and evidence, and separate verified facts from risks and preferences?
- Are severity, standard IDs and edition names accurate, with no invented clause or compliance claim?
- Is the fix small, testable and honest about checks that were not run or gaps left as `[fill in: ...]`?
