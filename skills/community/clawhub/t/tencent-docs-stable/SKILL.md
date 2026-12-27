---
name: tencent-docs-stable
slug: tencent-docs-stable
displayName: Tencent Docs Stable Channel
version: "1.0.10"
description: "Recover Tencent Docs writes through the supported connector. Diagnose authorization, validation, timeouts or partial writes, verify existing document structure, and resume only confirmed missing changes within the approved scope."
description_zh: "腾讯文档写入恢复：只走受支持的连接器，区分权限、超时与部分写入，按原文档读回核验。"
read_when: "A supported Tencent Docs operation fails, times out, or returns incomplete content."
not_for:
  - Reading local Office files (use tencent-local-office-edit / format-extract)
  - Converting HTML to DOCX (use html-to-docx)
  - Notion or other document platforms
  - Publishing to WeChat Official Account
agent_created: true
summary: "Recover Tencent Docs writes through the supported connector. Diagnose authorization, validation, timeouts or partial writes, verify existing document structure, and resume only confirmed missing changes within the approved scope."
---

# Tencent Docs Write Recovery

Use this when a Tencent Docs write, upload or read-back fails or truncates. Work through the supported connector for the exact document and authorized account. Do not access local credentials, discover or call a gateway directly, or use a second identity or endpoint as a fallback.

## Recovery procedure

1. Tie the event to the existing document ID, intended operation and target section. Redact document contents and authentication material in diagnostics. Separate authentication, business permissions, unsupported content, rate limits, transient reads, and writes with unknown results.
2. On authentication failure use the official reconnection flow. On a business permission error, stop and request access from the document owner through normal channels. Never use a different route to work around denial.
3. When a write might have landed, do a supported read-back first. Compare the exact heading, insertion anchor, intended paragraph fingerprints, paragraph count and end marker against the planned change; checking only the first or last paragraph misses gaps. Mark the result intact, partial, absent, or unknown. Stop on partial or unknown and report what was verified; do not recreate the shared document or replay it blindly.
4. If no write occurred and the same operation is still authorized, retry at most once through the supported workflow, subject to provider rate-limit guidance. For a confirmed validation error, preserve supported structure and links; if converting the format loses meaning, get the user's decision first.
5. For long content use documented connector limits, based on UTF-8 byte length when the limit is byte-based. Split at paragraph or supported block boundaries and keep order. Use stable chunk IDs or an equivalent approved local write plan, verify each chunk at its expected offset, and stop on drift, duplication or gaps. Do not assume a universal 16 KB limit.

Before resuming a supported write, compare the target anchor and adjacent unchanged text against the approved preview, or use a revision marker if the connector exposes one. If concurrent edits moved the anchor or changed its meaning, return a fresh preview for confirmation rather than inserting into a guessed location.

## Report

Return the document link when already known, failure class, remediation, and read-back status. Do not claim completion until the full intended section matches; report unsupported verification explicitly. Never delete and recreate a shared document as recovery.
