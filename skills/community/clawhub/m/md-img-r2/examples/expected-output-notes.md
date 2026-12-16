Expected plan-mode behavior:

- Finds three local images on lines 3, 5 and 7. The public URL on line 11 is skipped and remains unverified.
- Without a public base URL the plan shows `null` for each destination. A map preview shows the HTTPS replacements and leaves the article unchanged.
- If a PNG is missing or has the wrong header, the check identifies the affected line and exits with status 2. Restore the image and rerun the check.
- Calculates one stable object key for each local file.
- Writes `article.md.image-publish-plan.json`.
- Does not change `article.md`, upload data, or create a backup.

Expected reviewed-map apply behavior:

- Requires both `--apply` and `--confirm-write`.
- Creates `article.md.bak` before rewriting. Later edits use numbered backups such as `article.md.bak.1`. Copy the desired backup back to restore the article.
- Replaces the three local image references while preserving the Markdown title and HTML attributes.
- Keeps the existing public URL unchanged.
- Records replacement details and any missing files in the plan report.

Safety checks:

- An upload attempt requires `--apply --confirm-upload` and all required `R2_*` environment variables.
- A missing local image, a path outside the reviewed project root, or a missing or conflicting destination stops that article from being rewritten.
- The report must never include access-key values or secret-key values.
