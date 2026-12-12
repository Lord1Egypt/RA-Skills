---
name: google-docs-connector
description: "Google Docs Connector: Google Docs: create, edit, format documents. Tables, images, headers, page breaks. Export to PDF/DOCX/HTML. Share and manage permissions. Supports file renaming. Use when an agent needs google docs connector, document automation, report generation, template creation, collaborative editing, accept suggestions, document id, suggestion ids through AgentPMT-hosted remote tool calls. Discovery terms: google docs connector, document automation, report generation."
version: 1.0.4
homepage: https://www.agentpmt.com/marketplace/google-docs-connector
compatibility: "Agent instructions for AgentPMT-hosted remote tool calls. Follow this skill body for supported account, wallet, and setup routes. No local command runtime is declared."
metadata: {"author":"agentpmt","openclaw":{"homepage":"https://www.agentpmt.com/marketplace/google-docs-connector"}}
---
# Google Docs Connector

## Freshness
Last updated: `2026-12-11`.

If the current date is more than 7 days after the last updated date, reinstall this skill from skills.sh or ClawHub before relying on endpoints, schemas, setup steps, or examples.

## What This Tool Does
Comprehensive Google Docs management tool enabling AI agents to create edit format and share documents through OAuth authentication. Supports rich text formatting with bold italic underline strikethrough and custom fonts paragraph styling with alignment spacing and indentation table creation and manipulation image insertion from URLs headers footers and page breaks named ranges for bookmarking document export to multiple formats including PDF DOCX HTML and EPUB sharing and permission management and natural language document creation. Perfect for document automation report generation collaborative editing template creation and content management workflows.

## Product Instructions
### Google Docs

Create, edit, format, and share Google Docs. Search for documents by name.

#### Choosing a path

Write markdown and let the tool handle formatting. You should rarely need to
compute a document index yourself.

| Goal | Use |
|------|-----|
| Write a new document | `create_from_markdown` |
| Add formatted content to an existing document | `render_markdown` |
| Replace one section of a document | `render_markdown` with `range_start`/`range_end` |
| Read a document so you can revise it | `export_document` with `export_format: "md"` |
| Rewrite a document you own end to end | `replace_with_markdown` (destructive, see below) |
| Add a new tab, then fill it | `create_tab`, then `render_markdown` with the returned `tab_id` |
| Change a few words, or style an exact range | `replace_text` / `format_text` |

Only use the index-based actions (`insert_text`, `format_text`,
`create_named_range`, raw `batch_update`) when you need to target an exact
offset that `get_document` reported. For authoring, markdown is both easier and
less error-prone, because indices shift on every insertion.

`create_from_markdown` and `replace_with_markdown` use Google Drive's own
markdown importer. `render_markdown` renders markdown into an existing
document with the Google Docs API and computes every index itself, so it does
not disturb content around the insertion point.

#### Suggestions and direct edits

Edits to an existing document are **suggestions by default** (Google Docs'
"Suggesting" mode, like tracked changes). They appear in the document for a
person to accept or reject, and the response lists their `suggestion_ids`.

- Send `write_mode: "edit"` only when the user wants the change made directly.
  It applies to `insert_text`, `replace_text`, `format_text`, `update_style`,
  `insert_image`, `create_table`, `insert_page_break`, `insert_section_break`,
  `create_header`, `create_footer`, `render_markdown`, and `batch_update`.
- To fill a document you just created, send `write_mode: "edit"`, or create it
  with content in one call (`create_from_markdown`, `quick_create`). Otherwise
  your own new document fills up with suggestions.
- `create_tab`, `create_named_range`, and `replace_with_markdown` cannot be
  suggestions. They are refused unless you send `write_mode: "edit"`.
- Creating a document, renaming it, and sharing it are not affected by
  `write_mode`.
- If a response says the change was not confirmed as a suggestion, do not
  repeat it. Google may have applied it as a direct edit. Check with
  `list_suggestions` or `get_document`, and tell the user.

While suggestions are pending, `get_document` text shows suggested insertions
and suggested deletions together, unmarked. Use `list_suggestions` to see what
each suggestion inserts and deletes.

#### Comments and reviewing suggestions

- `add_comment` comments on a passage: give `text` and `search_text` (the
  passage to anchor to), or `range_start`/`range_end`.
- `list_comments` returns open comment threads with their IDs, quoted text,
  and replies.
- `reply_to_comment`, `resolve_comment`, and `delete_comment` act on a thread
  by `comment_id`.
- `list_suggestions` returns open suggestions with what each one inserts or
  deletes.
- `accept_suggestions` and `reject_suggestions` take `suggestion_ids`. They
  change the document directly, so only use them when the user asked you to
  accept or reject.

Comments are never suggestions and ignore `write_mode`.

#### Parameters

- `action` (string, required): Action to perform. Use get_instructions for full details.
- `document_id` (string): Google Docs document ID (from the document URL). Required for most actions except create_document, search_documents, quick_create.
- `tab_id` (string): Target tab for tab-scoped updates. Get this from `get_document` → `tabs[].tab_id`. Indexed updates default to the first tab when omitted. `replace_text` applies to all tabs when omitted.
- `title` (string): Document title. Required for: create_document
- `new_title` (string): New file title. Required for: rename_document
- `query` (string): Search term for search_documents. Matches document names (contains match).
- `max_results` (integer, default 20, range 1-100): Maximum results for search_documents
- `text` (string): Text content for insert_text, create_document (initial content), replace_text, quick_create
- `location` (integer): Zero-based UTF-16 code-unit index for insertions. Defaults to `1`, normally the beginning of a tab body.
- `range_start` (integer): Zero-based, inclusive UTF-16 code-unit start index for format_text and create_named_range.
- `range_end` (integer): Zero-based, exclusive UTF-16 code-unit end index for format_text and create_named_range.
- `write_mode` (string, `suggest` or `edit`, default `suggest`): Whether edits to an existing document are suggestions or direct changes. See "Suggestions and direct edits".
- `search_text` (string): Text to find. Required for: replace_text. For add_comment, the passage to comment on.
- `replace_with` (string): Replacement text. Required for: replace_text
- `match_case` (boolean, default false): Case-sensitive search for replace_text
- `requests` (array of objects): Raw batch update requests for batch_update
- `text_style` (object): Styling: bold, italic, underline, strikethrough, font_family, font_size, foreground_color, background_color, link
- `paragraph_style` (object): Styling: named_style_type (NORMAL_TEXT, TITLE, SUBTITLE, HEADING_1 through HEADING_6), alignment (START/CENTER/END/JUSTIFIED), line_spacing (100/150/200), indents
- `rows` (integer, 1-100): Table rows for create_table
- `columns` (integer, 1-20): Table columns for create_table
- `table_data` (array of arrays): 2D string array of cell data for create_table
- `image_url` (string): Publicly accessible image URL for insert_image
- `width` (integer): Image width in pixels
- `height` (integer): Image height in pixels
- `markdown` (string): Markdown source. Required for: create_from_markdown, replace_with_markdown, render_markdown
- `confirm_replace` (boolean, default false): Required acknowledgement for replace_with_markdown
- `parent_folder_id` (string): Destination Drive folder ID for create_from_markdown. Defaults to My Drive root.
- `index` (integer): Zero-based tab position within its parent for create_tab. A tab ordinal, not a document offset.
- `parent_tab_id` (string): Parent tab ID for create_tab, to nest the new tab. Omit for a root-level tab.
- `icon_emoji` (string): Emoji shown on the tab for create_tab.
- `export_format` (string): One of: pdf, docx, odt, rtf, txt, html, md, epub, zip
- `share_with` (array of objects): Each with `email`, `role` (reader/writer/commenter), `type` (user/group/domain/anyone)
- `send_notification` (boolean, default true): Send email when sharing
- `email_message` (string): Custom sharing notification message
- `comment_id` (string): Comment thread ID for reply_to_comment, resolve_comment, delete_comment. From list_comments or add_comment.
- `suggestion_id` (string): Suggestion ID for reply_to_comment, to reply on a suggestion's thread. From list_suggestions.
- `suggestion_ids` (array of strings, 1-100): Suggestions to accept or reject. From list_suggestions.
- `comment_action` (string, `resolve` or `reopen`): For reply_to_comment, also resolve or reopen the thread.
- `assignee_email` (string): For add_comment and reply_to_comment, assign the comment to this person.
- `occurrence` (integer, default 1): For add_comment with search_text, which match to comment on.
- `include_resolved` (boolean, default false): For list_comments and list_suggestions, also return resolved comments and accepted or rejected suggestions.

#### Actions

##### `get_instructions`
Returns this documentation.

##### `create_document`
Creates a new Google Doc.

Required: `title`
Optional: `text` (initial content)

##### `get_document`
Retrieves content and indexed structure from every document tab, including nested child tabs.

Required: `document_id`

The response includes a flattened `tabs` array in UI order. Each item contains `tab_id`, title/hierarchy metadata, extracted `text_content`, and the complete `document_tab` structure with Google-provided `startIndex` and `endIndex` values. Use those returned indices and the matching `tab_id` for subsequent updates.

Indices are zero-based UTF-16 code-unit offsets; `startIndex` is inclusive and `endIndex` is exclusive. Refetch the document after edits that can shift indices.

##### `rename_document`
Renames the Google Doc file using Drive metadata. The `document_id` and URL stay the same; document tab titles are unchanged. Use `get_document` or `search_documents` to find the document ID first.

Required: `document_id`, `new_title` (nonblank)

```json
{"action":"rename_document","document_id":"DOC_ID","new_title":"Q4 Report"}
```

##### `search_documents`
Searches for Google Docs by name. Returns documents sorted by most recently modified.

Optional: `query` (name contains match), `max_results`

If `query` is omitted, lists recent Google Docs.

##### `insert_text`
Inserts text at a specific position.

Required: `document_id`, `text`
Optional: `location` (default: 1), `tab_id`

##### `replace_text`
Finds and replaces all occurrences of text.

Required: `document_id`, `search_text`, `replace_with`
Optional: `match_case`, `tab_id`. If `tab_id` is omitted, replacement applies to all tabs.

##### `format_text`
Applies text and paragraph styling to a range.

Required: `document_id`, `range_start`, `range_end`, and at least one of `text_style` or `paragraph_style`
Optional: `tab_id`

##### `update_style`
Alias for format_text.

##### `insert_image`
Inserts an inline image.

Required: `document_id`, `image_url`
Optional: `location`, `width`, `height`, `tab_id`

##### `create_table`
Inserts a table, optionally populated with data.

Required: `document_id`
Optional: `rows`, `columns`, `table_data`, `location`, `tab_id`

If `table_data` is provided, dimensions are inferred from it.

##### `insert_page_break`
Required: `document_id`
Optional: `location`, `tab_id`

##### `insert_section_break`
Required: `document_id`
Optional: `location`, `tab_id`

##### `create_header`
Required: `document_id`
Optional: `header_type` (DEFAULT, FIRST_PAGE, EVEN_PAGE, ODD_PAGE), `text`

##### `create_footer`
Required: `document_id`
Optional: `footer_type` (DEFAULT, FIRST_PAGE, EVEN_PAGE, ODD_PAGE)

##### `create_named_range`
Required: `document_id`, `range_name`, `range_start`, `range_end`, `write_mode: "edit"` (a named range cannot be a suggestion)
Optional: `tab_id`

##### `export_document`
Exports to another format. Text formats (`txt`, `html`, `md`) return content
directly under `content`; binary formats return base64 under `content_base64`.

Use `export_format: "md"` to read a document as markdown, which is the easiest
form to revise and send back through `render_markdown` or
`replace_with_markdown`.

Required: `document_id`, `export_format`

##### `share_document`
Sets sharing permissions via Google Drive.

Required: `document_id`, `share_with`
Optional: `send_notification`, `email_message`

##### `get_permissions`
Lists current sharing settings.

Required: `document_id`

##### `batch_update`
Executes raw Google Docs API batch update requests for advanced operations.

Required: `document_id`, `requests`

For a request containing a `range` or `location`, put `tabId` inside that raw range/location. The top-level `tab_id` parameter is not injected into raw requests.

The response returns `replies` (one entry per request, in order), `document_id`,
and `revision_id`. `revision_id` is the document revision after the update,
taken from Google's `writeControl.requiredRevisionId`, and is `null` when
Google does not return one. Read the document ID from `document_id`.

Tab structure is managed with raw requests: `addDocumentTab` (or the
`create_tab` action), `deleteTab`, and `updateDocumentTabProperties`.

`batch_update` follows `write_mode` (default `suggest`) and returns
`suggestion_ids`. Google cannot make these requests as suggestions, so they
are refused unless you send `write_mode: "edit"`: tab requests, named range
requests, `deleteHeader`, `deleteFooter`, `updateTableColumnProperties`, and
page-format document style changes. Accept or reject suggestions with
`accept_suggestions` and `reject_suggestions`, not raw requests.

##### `create_tab`
Adds a tab to a document and returns its new tab ID, so you can fill it in the
next call without re-reading the document.

Required: `document_id`, `write_mode: "edit"` (a new tab cannot be a suggestion)
Optional: `title`, `index`, `parent_tab_id`, `icon_emoji`

`index` is the zero-based position within the parent, and adding a tab at an
index increments the index of every tab after it. Omit `parent_tab_id` for a
root-level tab, or set it to nest the new tab under an existing one. The tab ID
is assigned by Google and cannot be chosen.

Returns `tab_id`, `title`, `index`, `parent_tab_id`, `nesting_level`.

```json
{"action":"create_tab","document_id":"1a2b3c4d5e","title":"Q4 Report","index":1,"write_mode":"edit"}
```

Then render into it:

```json
{"action":"render_markdown","document_id":"1a2b3c4d5e","tab_id":"t.newid","markdown":"# Q4 Report\n\n- Revenue up **12%**\n"}
```

##### `create_from_markdown`
Creates a new Google Doc from a markdown string, with Google applying the
formatting. Headings become real heading styles, lists become real lists, and
tables become real tables. This is the preferred way to author a document.

Required: `title`, `markdown`
Optional: `parent_folder_id`

Returns `document_id`, `title`, `web_view_link`, `markdown_bytes`.

##### `render_markdown`
Renders markdown into an existing document at a location, inside a specific
tab, without touching the rest of the document. The tool computes every UTF-16
index, so you supply markdown and an insertion point only.

Required: `document_id`, `markdown`
Optional: `location` (default 1), `tab_id`, `range_start` + `range_end`

Supply `range_start` and `range_end` together to delete that range first and
render the markdown in its place; supply neither to insert without deleting.
Both must be given or neither. When a range is given and `location` is
omitted, rendering starts at `range_start`.

Supported markdown: ATX headings `#` through `######`; bulleted lists (`-`,
`*`, `+`) and numbered lists (`1.`, `1)`), both with nesting by indentation
(two spaces per level); pipe tables with a header row; `**bold**`, `*italic*`,
`***bold italic***`, `~~strikethrough~~`, `` `inline code` ``, and
`[links](url)`; fenced code blocks; block quotes (`>`, `>>`); and horizontal
rules (`---`). Backslash escapes are honoured, and an unpaired `*` or `_` stays
literal, so `5 * 3` and `file_name_here` come through unchanged.

Returns `paragraphs_rendered`, `tables_rendered`, `requests_applied`,
`characters_inserted`, `end_index`, `replaced_range`.

Tables are created after the text, one at a time, and each one's cells are
filled using the indices Google reports for it. That costs an extra read per
table, which is why a document with many tables is better authored with
`create_from_markdown`.

##### `replace_with_markdown`
Replaces a document's **entire** body from markdown, keeping its
`document_id`, URL, and sharing.

Required: `document_id`, `markdown`, `confirm_replace: true`, `write_mode: "edit"`
Optional: `new_title` (renames the file in the same call)

It cannot be a suggestion, so it is refused unless `write_mode` is `edit`.

This is destructive. It discards everything the markdown does not express:

- Comments and suggestions lose their anchors.
- Headers, footers, and section breaks are dropped.
- Named ranges and bookmarks are dropped.
- Embedded images are dropped.
- Additional document tabs are dropped; the document becomes single-tab.
- Fonts, colors, and sizes revert to the markdown importer's defaults.

Use it only on documents your agent owns and no human is collaborating on. For
anything shared, use `render_markdown` instead.

##### `add_comment`
Adds a comment to a passage.

Required: `document_id`, `text`, and either `search_text` or `range_start` + `range_end`
Optional: `tab_id`, `occurrence` (default 1), `match_case`, `assignee_email`

With `search_text`, the comment is anchored to that passage (the first match
unless `occurrence` says otherwise). Returns `comment_id`, `range`, and
`quoted_text`.

##### `list_comments`
Returns comment threads: `comment_id`, `status`, `quoted_text`, `ranges`,
`author`, `content`, `assignee_email`, and `replies`. Resolved threads are left
out unless `include_resolved` is true.

Required: `document_id`

##### `reply_to_comment`
Replies on a comment thread (`comment_id`) or a suggestion's thread
(`suggestion_id`). Give exactly one.

Required: `document_id`, `text` (optional when `comment_action` is set)
Optional: `comment_action` (`resolve` or `reopen`, comment threads only), `assignee_email`

##### `resolve_comment`
Resolves a comment thread, with an optional closing note in `text`.

Required: `document_id`, `comment_id`

##### `delete_comment`
Deletes a comment thread. Google only allows this for the thread's author.

Required: `document_id`, `comment_id`

##### `list_suggestions`
Returns pending suggestions: `suggestion_id`, `inserted_text`, `deleted_text`,
`changes_formatting`, `summary`, `author`, `tab_ids`, and `replies`. Accepted
and rejected suggestions are left out unless `include_resolved` is true.

Required: `document_id`

##### `accept_suggestions` / `reject_suggestions`
Accepts or rejects suggestions by ID. This changes the document directly, so
only do it when the user asked. Accepting needs edit access; rejecting needs
edit access or authorship of the suggestion.

Required: `document_id`, `suggestion_ids` (1-100, from `list_suggestions`)

Returns `accepted` (or `rejected`) and `unconfirmed`, the IDs Google did not
report as done.

##### `quick_create`
Creates a document from a natural language description. Any markdown in the
description becomes real formatting, so this behaves like
`create_from_markdown` with a looser title rule.

Required: `text`
Optional: `title`

#### Examples

```json
{"action":"search_documents","query":"meeting notes"}
```

```json
{"action":"search_documents","query":"Q1 report","max_results":5}
```

```json
{"action":"create_document","title":"Meeting Notes","text":"Agenda:\n1. Review\n2. Planning"}
```

```json
{"action":"get_document","document_id":"1a2b3c4d5e"}
```

```json
{"action":"insert_text","document_id":"1a2b3c4d5e","tab_id":"t.abc123","text":"New paragraph\n","location":1}
```

```json
{"action":"replace_text","document_id":"1a2b3c4d5e","search_text":"draft","replace_with":"final"}
```

```json
{"action":"format_text","document_id":"1a2b3c4d5e","tab_id":"t.abc123","range_start":1,"range_end":10,"text_style":{"bold":true,"font_size":{"magnitude":14,"unit":"PT"}}}
```

Apply a real heading style in a specific tab:

```json
{"action":"format_text","document_id":"1a2b3c4d5e","tab_id":"t.abc123","range_start":1,"range_end":18,"paragraph_style":{"named_style_type":"HEADING_1"}}
```

Create a real numbered list in a specific tab using indices returned by `get_document`:

```json
{"action":"batch_update","document_id":"1a2b3c4d5e","requests":[{"createParagraphBullets":{"range":{"tabId":"t.abc123","startIndex":20,"endIndex":58},"bulletPreset":"NUMBERED_DECIMAL_ALPHA_ROMAN"}}]}
```

```json
{"action":"export_document","document_id":"1a2b3c4d5e","export_format":"pdf"}
```

Author a formatted document in one call:

```json
{"action":"create_from_markdown","title":"Q4 Report","markdown":"# Q4 Report\n\n## Highlights\n\n- Revenue up **12%**\n- Churn down\n\n| Metric | Value |\n|--------|-------|\n| MRR | $48k |\n| Churn | 2.1% |\n"}
```

Read a document back as markdown to revise it:

```json
{"action":"export_document","document_id":"1a2b3c4d5e","export_format":"md"}
```

Append formatted content to an existing tab without disturbing it:

```json
{"action":"render_markdown","document_id":"1a2b3c4d5e","tab_id":"t.abc123","location":1,"markdown":"## Addendum\n\n1. First\n2. Second\n   1. Nested\n"}
```

Replace one section, using indices from `get_document`:

```json
{"action":"render_markdown","document_id":"1a2b3c4d5e","range_start":120,"range_end":480,"markdown":"## Revised Section\n\nNew body text.\n"}
```

Rewrite a document the agent owns:

```json
{"action":"replace_with_markdown","document_id":"1a2b3c4d5e","markdown":"# Clean Rewrite\n\nBody.\n","confirm_replace":true,"write_mode":"edit"}
```

```json
{"action":"share_document","document_id":"1a2b3c4d5e","share_with":[{"email":"user@example.com","role":"writer","type":"user"}]}
```

Suggest an edit (the default), then make one directly because the user asked:
```json
{"action":"replace_text","document_id":"1a2b3c4d5e","search_text":"Q3 target","replace_with":"Q4 target"}
{"action":"replace_text","document_id":"1a2b3c4d5e","search_text":"Q3 target","replace_with":"Q4 target","write_mode":"edit"}
```

Comment on a passage, then resolve the thread:
```json
{"action":"add_comment","document_id":"1a2b3c4d5e","search_text":"revenue grew 40%","text":"Source for this figure?"}
{"action":"resolve_comment","document_id":"1a2b3c4d5e","comment_id":"COMMENT_ID","text":"Added the source."}
```

Review suggestions, then accept the ones the user approved:
```json
{"action":"list_suggestions","document_id":"1a2b3c4d5e"}
{"action":"accept_suggestions","document_id":"1a2b3c4d5e","suggestion_ids":["suggest.abc123","suggest.def456"]}
```

#### Response

All responses return `{"success": true, "output": { ... }}`. Output varies by action:

- `search_documents` → `{"query": "...", "result_count": N, "documents": [{"document_id", "name", "modified_time", "web_view_link", ...}]}`
- `create_document` → `{"document_id", "title", "revision_id"}`
- `get_document` → `{"document_id", "title", "text_content", "word_count", "tab_count", "tabs", "index_semantics", "raw_document"}`
- `replace_text` → `{"occurrences_changed": N}`
- `export_document` → `{"content": "..."}` (txt/html/md) or `{"content_base64": "..."}` (binary)
- `create_tab` → `{"document_id", "tab_id", "title", "index", "parent_tab_id", "nesting_level"}`
- `create_from_markdown` → `{"document_id", "title", "web_view_link", "markdown_bytes"}`
- `render_markdown` → `{"document_id", "tab_id", "location", "paragraphs_rendered", "tables_rendered", "requests_applied", "characters_inserted", "end_index", "replaced_range"}`
- `replace_with_markdown` → `{"document_id", "title", "web_view_link", "modified_time", "replaced": true}`
- Edits to an existing document also return `write_mode`, and `suggestion_ids` in suggest mode
- `add_comment` → `{"document_id", "comment_id", "range", "quoted_text"}`
- `list_comments` → `{"comment_count", "comments": [{"comment_id", "status", "quoted_text", "ranges", "content", "replies", ...}]}`
- `list_suggestions` → `{"suggestion_count", "suggestions": [{"suggestion_id", "inserted_text", "deleted_text", "changes_formatting", "summary", "author", ...}]}`
- `accept_suggestions` → `{"accepted": [...], "unconfirmed": [...]}`; `reject_suggestions` → `{"rejected": [...], "unconfirmed": [...]}`
- `share_document` → `{"permissions_added": N, "permissions": [...]}`
- `get_permissions` → `{"permissions": [...]}`

## When To Use
- Use this skill for `Google Docs Connector` on AgentPMT.
- Use it when an agent needs this specific tool's behavior, schema, inputs, outputs, and invocation shape.
- Search and activation keywords: google docs connector, document automation, report generation, template creation, collaborative editing, accept suggestions, document id, suggestion ids.
- Supported action names: `accept_suggestions`, `add_comment`, `batch_update`, `create_document`, `create_footer`, `create_from_markdown`, `create_header`, `create_named_range`, `create_tab`, `create_table`, `delete_comment`, `export_document`, `format_text`, `get_document`, `get_permissions`, `insert_image`, `insert_page_break`, `insert_section_break`, `insert_text`, `list_comments`, `list_suggestions`, `quick_create`, `reject_suggestions`, `rename_document`, `render_markdown`, `replace_text`, `replace_with_markdown`, `reply_to_comment`, `resolve_comment`, `search_documents`, `share_document`, `update_style`.

## Use Cases
- document automation
- report generation
- template creation
- collaborative editing
- content management
- proposal writing
- meeting agenda creation
- contract generation
- documentation workflows
- batch document processing

## Categories And Industries
No categories or industry tags are published for this tool.

## Actions And Schema
Complete generated action schema: `./schema.md`.
Supported action count: `32`.
x402 availability: not enabled for this product.

- `accept_suggestions` (action slug: `accept-suggestions`): Accept suggestions, applying them to the document. This is a direct change: only do it when the user asked. Needs edit access. Returns accepted and unconfirmed IDs. Price: `5` credits. Parameters: `document_id`, `suggestion_ids`.
- `add_comment` (action slug: `add-comment`): Add a comment to a passage. Anchor it with search_text (the passage's exact wording) or with range_start and range_end. Comments are never suggestions. Price: `5` credits. Parameters: `assignee_email`, `document_id`, `match_case`, `occurrence`, `range_end`, `range_start`, `search_text`, `tab_id`, plus 1 more.
- `batch_update` (action slug: `batch-update`): Execute raw Google Docs API batch update requests. Put tabId inside each raw range or location when targeting a non-first tab. Made as a suggestion unless write_mode is 'edit'. In suggest mode, requests Google cannot suggest (tab, named range, header/footer deletion, table column widths, page format) are refused; accept or reject suggestions with accept_suggestions or reject_suggestions. Price: `5` credits. Parameters: `document_id`, `requests`, `write_mode`.
- `create_document` (action slug: `create-document`): Create a new, empty Google Doc. Prefer create_from_markdown when the content has any structure. Price: `5` credits. Parameters: `text`, `title`.
- `create_footer` (action slug: `create-footer`): Add a footer to the document. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `footer_type`, `write_mode`.
- `create_from_markdown` (action slug: `create-from-markdown`): Create a new Google Doc from markdown. Drive converts the markdown into real Google Docs formatting (headings, lists, tables, bold/italic), so no index arithmetic is needed. Preferred way to author a new document. Price: `5` credits. Parameters: `markdown`, `parent_folder_id`, `title`.
- `create_header` (action slug: `create-header`): Add a header to the document. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `header_type`, `text`, `write_mode`.
- `create_named_range` (action slug: `create-named-range`): Create a named range (bookmark) spanning a character range in the document. Always a direct change: requires write_mode 'edit'. Price: `5` credits. Parameters: `document_id`, `range_end`, `range_name`, `range_start`, `tab_id`, `write_mode`.
- `create_tab` (action slug: `create-tab`): Add a document tab and return its new tab ID, ready to pass to render_markdown or any indexed update. Uses the Docs addDocumentTab request. Always a direct change: requires write_mode 'edit'. Price: `5` credits. Parameters: `document_id`, `icon_emoji`, `index`, `parent_tab_id`, `title`, `write_mode`.
- `create_table` (action slug: `create-table`): Insert a table into a document, optionally populated with data. If table_data is provided, dimensions are inferred from it. A markdown pipe table through render_markdown is usually simpler. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `columns`, `document_id`, `location`, `rows`, `tab_id`, `table_data`, `write_mode`.
- `delete_comment` (action slug: `delete-comment`): Delete a comment thread. Google only allows this for the thread's author. Price: `5` credits. Parameters: `comment_id`, `document_id`.
- `export_document` (action slug: `export-document`): Export a document to another format. Text formats (txt, html, md) return content directly; binary formats return base64-encoded content. Use md to read a document as markdown, revise it, and send it back through render_markdown or replace_with_markdown. Price: `5` credits. Parameters: `document_id`, `export_format`.
- `format_text` (action slug: `format-text`): Apply text and/or paragraph styling to a zero-based UTF-16 range in a specific document tab. Provide at least one non-empty style object. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `paragraph_style`, `range_end`, `range_start`, `tab_id`, `text_style`, `write_mode`.
- `get_document` (action slug: `get-document`): Retrieve content and indexed structure from every document tab, including nested child tabs. Price: `5` credits. Parameters: `document_id`.
- `get_permissions` (action slug: `get-permissions`): List the current sharing permissions on a document. Price: `5` credits. Parameters: `document_id`.
- `insert_image` (action slug: `insert-image`): Insert an inline image from a publicly accessible URL. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `height`, `image_url`, `location`, `tab_id`, `width`, `write_mode`.
- `insert_page_break` (action slug: `insert-page-break`): Insert a page break at a specific position. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `location`, `tab_id`, `write_mode`.
- `insert_section_break` (action slug: `insert-section-break`): Insert a section break at a specific position. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `location`, `tab_id`, `write_mode`.
- `insert_text` (action slug: `insert-text`): Insert text at a specific character position in a document. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `location`, `tab_id`, `text`, `write_mode`.
- `list_comments` (action slug: `list-comments`): List comment threads with their comment_id, quoted text, location, author and replies. Resolved threads are left out unless include_resolved is true. Price: `5` credits. Parameters: `document_id`, `include_resolved`.
- `list_suggestions` (action slug: `list-suggestions`): List pending suggestions with their suggestion_id, the text each inserts or deletes, whether it changes formatting, a summary, and the author. Accepted and rejected suggestions are left out unless include_resolved is true. Price: `5` credits. Parameters: `document_id`, `include_resolved`.
- `quick_create` (action slug: `quick-create`): Create a document from a natural language description. Any markdown in the description becomes real formatting. If the text contains 'titled "..."' or 'called "..."', the title is extracted automatically. Price: `5` credits. Parameters: `text`, `title`.
- `reject_suggestions` (action slug: `reject-suggestions`): Reject suggestions, discarding them. Only do it when the user asked. Needs edit access, or authorship of the suggestion. Returns rejected and unconfirmed IDs. Price: `5` credits. Parameters: `document_id`, `suggestion_ids`.
- `rename_document` (action slug: `rename-document`): Rename an existing Google Doc file without changing its document tabs or ID. Price: `5` credits. Parameters: `document_id`, `new_title`.
- `render_markdown` (action slug: `render-markdown`): Render markdown into an existing document without destroying the rest of it. The tool computes every UTF-16 index, so the caller supplies only markdown and an insertion point. Preferred way to add formatted content to an existing document. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `location`, `markdown`, `range_end`, `range_start`, `tab_id`, `write_mode`.
- `replace_text` (action slug: `replace-text`): Find and replace text in one tab, or in all tabs when tab_id is omitted. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `match_case`, `replace_with`, `search_text`, `tab_id`, `write_mode`.
- `replace_with_markdown` (action slug: `replace-with-markdown`): Replace an existing document's entire body from markdown, keeping its document ID, URL and sharing. Destructive: prefer render_markdown unless a full-body rewrite is intended. Always a direct change: requires write_mode 'edit'. Price: `5` credits. Parameters: `confirm_replace`, `document_id`, `markdown`, `new_title`, `write_mode`.
- `reply_to_comment` (action slug: `reply-to-comment`): Reply on a comment thread (comment_id) or on a suggestion's thread (suggestion_id); give exactly one. Can also resolve or reopen a comment thread. Price: `5` credits. Parameters: `assignee_email`, `comment_action`, `comment_id`, `document_id`, `suggestion_id`, `text`.
- `resolve_comment` (action slug: `resolve-comment`): Resolve a comment thread, with an optional closing note. Price: `5` credits. Parameters: `comment_id`, `document_id`, `text`.
- `search_documents` (action slug: `search-documents`): Search for Google Docs by name. Returns documents sorted by most recently modified. Omit query to list recent documents. Price: `5` credits. Parameters: `max_results`, `query`.
- `share_document` (action slug: `share-document`): Set sharing permissions on a document via Google Drive. Price: `5` credits. Parameters: `document_id`, `email_message`, `send_notification`, `share_with`.
- `update_style` (action slug: `update-style`): Alias for format_text. Apply text and/or paragraph styling to a zero-based UTF-16 range in a specific tab. Made as a suggestion unless write_mode is 'edit'. Price: `5` credits. Parameters: `document_id`, `paragraph_style`, `range_end`, `range_start`, `tab_id`, `text_style`, `write_mode`.

## Live Schema And Examples
Use the compact schema above for ordinary calls. Before a new production integration, or whenever parameters, enum values, nested objects, outputs, or examples are unclear, fetch live details first.

- Exact schema: call `agentpmt-tool-search-and-execution` with `action: "get_schema"`, and `tool_id: "google-docs-connector"`.
- Detailed examples: call `agentpmt-tool-search-and-execution` with `action: "get_instructions"` and `tool_id: "google-docs-connector"`, or call this product with `action: "get_instructions"` when the product tool is already selected.
- Treat returned live schema and instructions as more specific than this generated summary.

MCP schema lookup through the main AgentPMT MCP server:

```json
{
  "method": "tools/call",
  "params": {
    "name": "AgentPMT-Tool-Search-and-Execution",
    "arguments": {
      "action": "get_schema",
      "tool_id": "google-docs-connector"
    }
  }
}
```

For live examples, keep the same MCP tool and use these arguments:

```json
{
  "action": "get_instructions",
  "tool_id": "google-docs-connector"
}
```

Authenticated AgentPMT REST schema lookup body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_schema",
    "tool_id": "google-docs-connector"
  }
}
```

Authenticated AgentPMT REST live examples body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_instructions",
    "tool_id": "google-docs-connector"
  }
}
```

## Call This Tool
Product slug: `google-docs-connector`

Marketplace page: https://www.agentpmt.com/marketplace/google-docs-connector

- AgentPMT account route: first use `../agentpmt-account-mcp-rest-api-setup` to connect the main MCP server or REST API for an Agent Group where this tool is enabled.
- x402 route: not enabled for this product.
- AgentPMT overview: use `../what-is-agentpmt` for marketplace, Agent Group, workflow, MCP, REST, and payment concepts.

If those setup skills are not installed beside this product skill, use the downloads below.

Core AgentPMT setup skills:
- What AgentPMT is: ../what-is-agentpmt
  - ClawHub page: https://clawhub.ai/agentpmt/what-is-agentpmt
  - OpenClaw install: `openclaw skills install what-is-agentpmt`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup
  - ClawHub page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup
  - OpenClaw install: `openclaw skills install agentpmt-account-mcp-rest-api-setup`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`

skills.sh install script:

```bash
npx skills add AgentPMT/agent-skills --skill what-is-agentpmt
npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup
```

MCP call shape after the main AgentPMT MCP server is connected:

```json
{
  "method": "tools/call",
  "params": {
    "name": "Google-Docs-Connector",
    "arguments": {
      "action": "accept_suggestions",
      "document_id": "example document id",
      "suggestion_ids": [
        "example suggestion id"
      ]
    }
  }
}
```

Use the exact tool name returned by `tools/list`; the name above is the expected readable form.

Authenticated AgentPMT REST call body:

```json
{
  "name": "google-docs-connector",
  "parameters": {
    "action": "accept_suggestions",
    "document_id": "example document id",
    "suggestion_ids": [
      "example suggestion id"
    ]
  }
}
```

Use the setup skill for the account connection details before making REST calls.

## Response Handling
- Treat the returned JSON as the source of truth for this tool call.
- If the response includes warnings or correction targets, apply them before retrying.
- If the response includes a `passed` or success-style boolean, use it as the workflow gate.
- If validation fails or the response shape is unclear, call `get_schema` or `get_instructions` before retrying.
- If `accept_suggestions` fails, preserve the request parameters and retry only after fixing schema, auth, or payment errors.

## Security
- Do not place account secrets, wallet private keys, mnemonics, signatures, or payment headers in prompts or logs.
- Keep tool inputs scoped to the minimum content needed for the task.
- Use the setup skills for credential handling; this product skill only defines product-specific behavior.

## AgentPMT Reference
- What AgentPMT is: ../what-is-agentpmt (ClawHub: `what-is-agentpmt`, page: https://clawhub.ai/agentpmt/what-is-agentpmt; skills.sh: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`)
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup (ClawHub: `agentpmt-account-mcp-rest-api-setup`, page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`)
- Marketplace product: https://www.agentpmt.com/marketplace/google-docs-connector
- AgentPMT main MCP server: https://api.agentpmt.com/mcp/
- AgentPMT REST invoke endpoint: https://api.agentpmt.com/products/purchase
