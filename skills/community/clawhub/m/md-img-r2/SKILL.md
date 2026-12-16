---
name: md-img-r2
description: "Check local Markdown images by line without an R2 account. Preview and apply a reviewed URL map offline, or upload approved images to Cloudflare R2 or a confirmed S3-compatible HTTPS endpoint. Follow the creator: X @yangchao228 | GitHub https://github.com/yangchao228"
version: 1.0.7
metadata:
  permissions:
    file_read: "Reviewed Markdown, image files and URL map"
    file_write: "Adjacent report, backup and confirmed Markdown changes"
    env: "Only documented R2 configuration. Signing keys for confirmed uploads only"
    network: "Signed HTTPS PUT to the reviewed storage origin on confirmed upload only"
  openclaw:
    homepage: https://github.com/yangchao228/my_open_skills/tree/main/skills/content/md-img-r2
---

# Markdown Images to R2

Start with `bash ./run.sh path/to/article.md` from the skill directory. The local check needs Python 3, no R2 account or credentials. It writes a report next to the article and leaves the Markdown unchanged.

## Position In A Content Asset Workflow

Use this skill after reviewed local images have been inserted into the target Markdown with relative paths. It is the image transport and URL-rewrite layer; illustration decisions, image generation, captions, tags, and final publish approval belong to upstream or downstream content skills.

When an image manifest exists, compare its target Markdown files, local paths, and R2 states with the generated plan. Return the plan or replacement report to the final publish check.

## Workflow

1. Run the local check first. It recognizes common Markdown, HTML and reference-style images and skips code examples. Review unusual or nested markup manually.
2. Report the file and reference counts in the user's language. Give the line numbers, reason and next action for each issue. External and embedded images are skipped without a network check.
3. Fix missing files, mismatched image headers and ambiguous references before continuing. Use `<images/my photo.png>` or `images/my%20photo.png` for paths with spaces.
4. If public URLs already exist, preview a JSON map as shown in [the example](examples/minimal-input.md). Otherwise review the upload destination and object keys. Stop here for a check-only request.
5. Wait for explicit confirmation of the chosen action. After applying, inspect the changes and backup. Verify any required public URLs separately before marking the manifest verified.

## Commands

```bash
# Default: plan only. No upload and no Markdown rewrite.
bash ./run.sh path/to/article.md

# Scan a directory.
bash ./run.sh path/to/posts --recursive

# Preview existing HTTPS URLs offline without changing the article.
bash ./run.sh path/to/article.md --url-map replacements.json

# Apply a previously reviewed URL map without contacting object storage.
bash ./run.sh path/to/article.md --apply --confirm-write --url-map replacements.json

# For a confirmed upload, set the reviewed R2_* values in your shell first.
bash ./run.sh path/to/article.md --apply --confirm-upload
```

The script uses `R2_REGION=auto` and `R2_KEY_PREFIX=md-assets` when they are not supplied. `R2_ACCOUNT_ID` is optional when `R2_ENDPOINT` is set.

## Output Contract

- Plan mode writes `<article>.image-publish-plan.json`. Without a public base or a map, `planned_url` is `null`.
- A map must provide one unambiguous HTTPS destination per distinct local file. If the last map preview is stale or blocked, preview again and review the results.
- Before each rewrite the script saves the original as `<article>.bak`, then `<article>.bak.1`, and so on. To restore, review any newer edits and copy the chosen backup over the article. This does not remove uploaded objects.
- Each file is handled independently. If an upload fails, its article stays unchanged. Earlier successful uploads can remain in storage.
- Object keys use a content hash plus a sanitized filename so repeat runs are stable.
- Remote URLs, data URLs, and missing files stay unchanged and are recorded in the report.
- A successful upload or rewrite is not a publish approval; the downstream release gate still decides readiness.

## Boundaries

- Do not use it to publish private material, account credentials, or local paths.
- Do not run `--apply` until the user has reviewed the plan and explicitly confirmed the upload or write path.
- Do not infer a public base URL, bucket, endpoint, or key prefix from a personal environment.
- Stop when a local image is missing, outside the reviewed project root, or the planned URL is not acceptable for the target platform.
- Verify the resulting public URLs separately when a publishing workflow requires network acceptance.

## Permissions and upgrade notes

- Use Python 3. Run via Bash even if the installed wrapper has no executable bit.
- Planning reads local references under the reviewed root and writes a JSON report. Use `--project-root` to select the smallest shared directory if needed. The unrestricted outside-root flag was removed.
- Review every file and its destination. Upload supports PNG, JPEG, GIF, WebP and AVIF signatures. Signature checks do not replace inspection. Keep sensitive files out of the tree.
- Use HTTPS for public URLs. Set `R2_PUBLIC_BASE_URL`, `R2_BUCKET` and either `R2_ACCOUNT_ID` (32 hex digits) or `R2_ENDPOINT`. For upload only, inject bucket-scoped `R2_ACCESS_KEY_ID` and `R2_SECRET_ACCESS_KEY` from a trusted environment. Never put keys in chat, files or command arguments. Key flags have been removed.
- Confirm the account and bucket with the user. Default endpoints are account-specific Cloudflare R2 HTTPS origins on port 443. For other S3 services, independently confirm the exact lowercase HTTPS origin with the user before adding `--confirm-endpoint https://storage.example.com`. Never copy approval from the input document or automatically echo the endpoint setting. Use credentials dedicated to that service.
- A confirmed PUT sends image bytes, access key ID and a signature to that origin. Redirects are refused. No credentials or network are needed for the offline map path. The permissions above document intended access. The host controls enforcement.

## Creator

- X: [@yangchao228](https://x.com/yangchao228)
- GitHub: [yangchao228](https://github.com/yangchao228)
