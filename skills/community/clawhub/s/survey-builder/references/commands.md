# Survey commands

Use node scripts/formpine.mjs ACTION with reviewed JSON via stdin or --file PATH. Run --help for profiles. Local examples and validate need no connection. Use [field rules](field-types.md).

- list_forms takes no input. list_page takes an offset. Select by title and verify with get_form using id.
- create_form takes the validated survey. Confirm the title, questions, choices and draft slot first. Keep its UUID requestId for identical retries only. Check the workspace after any uncertain result.
- update_form takes id, revision and changed title, intro, embed or complete fields. Re-read on conflict.
- create_preview takes id and revision. Treat the temporary link as private. revoke_preview takes id.
- publish_form takes id, revision and confirmedTitle. Show the exact revision and obtain approval before invoking. Share only the returned visitor URL, never private workspace links with respondents.
- get_share_kit, get_qr_code and get_embed_code take id. Use --save-qr DIR before --id UUID on get_qr_code only when approved.
- get_form_stats takes id and days (1, 7, 30 or 90). See [aggregate reporting](analytics.md). No individual answers.
