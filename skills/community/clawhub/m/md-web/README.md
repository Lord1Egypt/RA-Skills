# MD Web

[中文](README.zh.md) · [Agent instructions](SKILL.md)

Install with `clawhub install md-web` or copy the entire directory. Node 20+. Each upload creates a **public** Markdown URL. Review inline HTML and private information first. Readers should treat page content as untrusted.

## Bucket setup

Use a dedicated public-read S3-compatible bucket supporting ETags and conditional writes. On R2, create a bucket, enable a public domain and scope an Object Read & Write token to that bucket. Use the S3 API hostname as endpoint and the reader-facing URL as public_url.

Create `~/.md-web/config.json` privately. Settings and the deployment marker persist across upgrades. If this file is absent, the CLI copies legacy config.json from the skill directory on first use. Verify that source before use and remove any old credential copy after migration. For AWS use the actual region.

```json
{"endpoint":"ACCOUNT_ID.r2.cloudflarestorage.com","bucket":"md-web","public_url":"https://pub-XXXX.r2.dev","region":"auto"}
```

Set MD_WEB_ACCESS_KEY and MD_WEB_SECRET_KEY locally. File fields access_key and secret_key take precedence. Keep secrets out of chat and Git. Restrict access to the owner (Unix directory 0700, file 0600).

## Local project checks

From the project, use `node "$SKILL_DIR/check-project.mjs" --config "/path/to/config.json" --viewer public draft.md`. Omit unavailable inputs. This checks local files. Verify access and public rendering separately.

## Retention and recovery

Document uploads leave retention unchanged. Viewer setup (`--setup --confirm-shared-writes`) also preserves policy by default, even with expire_days configured. Only with separate approval append `--confirm-expire-days N` matching expire_days. Positive days expire existing and future documents under md-web/ and zero removes this skill’s rule. R2 lifecycle changes need Admin Read & Write. Coordinate with other administrators because updates replace the policy. Other rules can still expire files.

SETUP_REQUIRED means the document was not uploaded. Authorized setup writes versioned assets and the shared README before switching index.html. Keep prior assets for cached links. On SETUP_CONFLICT inspect the active index and conditional write support before retrying. A lifecycle warning can follow a successful viewer switch. Read back policy and check old and new links.
