---
name: create-feishu-doc
description: Create or write structured content into a Feishu document. Use when the user explicitly asks for a Feishu document, or when the requested deliverable is meant to be stored in Feishu as a report, PRD, meeting note, project plan, technical document, article, or similar content.
---

# Create Feishu Document

Create one Feishu document, write the requested content in order, verify the result, and return the document link.

## Capability check

1. Prefer an available Feishu document connector or `feishu_doc` tool.
2. If no Feishu document tool is available, use an authenticated Feishu browser UI only when browser control is available and the user has requested the document action.
3. If neither route is available, explain the blocker. Never fabricate a document ID, URL, write result, or verification result.
4. Read [references/feishu_api_guide.md](references/feishu_api_guide.md) only when the active connector exposes the documented API or when diagnosing an API error.

## Workflow

1. Resolve the document title and the complete body. If the user supplies raw material without a structure, organize it before creating the document.
2. Create one blank document and record the returned document ID and URL. If a create request times out, inspect the document list or creation result before retrying so the operation does not create duplicates.
3. Wait for document initialization when the connector requires it.
4. Split the body at headings and paragraph boundaries. Keep headings with their following content. Preserve tables and code blocks as one logical block when possible. Use the connector's documented size limit instead of assuming a fixed character count.
5. Append segments sequentially. Do not write segments in parallel because ordering matters.
6. When a write fails, read the document or inspect the connector's idempotency result before retrying. Retry a segment up to three times when the failure is recoverable. Simplify formatting only when the error indicates unsupported formatting or size.
7. Verify the title and representative content after all writes. Report any segment that could not be verified or written.
8. Return the document link, creation status, verification status, and any incomplete sections.

## Formatting

Prefer native Feishu headings, paragraphs, lists, tables, and code blocks when the connector supports them. Use plain text as a fallback. Keep user-provided wording and links intact unless the user asks for editing.

Do not claim that the document was created, written, or verified from a local simulation. A helper script may segment text, but document mutations and verification must come from a real connector or visible Feishu UI.
