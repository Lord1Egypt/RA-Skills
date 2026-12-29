---
name: md-web
description: >-
  Publish public Markdown links to S3-compatible storage, deploy the shared Docsify viewer, or explicitly manage bucket lifecycle rules for automatic expiry under md-web/. 发布 Markdown、部署查看器、设置文档过期。

permissions:
  - filesystem
  - network
  - env

metadata:
  version: "1.3.29"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/md-web
    emoji: "🌐"
    requires:
      bins: ["node"]
    envVars:
      - name: MD_WEB_ACCESS_KEY
        required: false
        description: Bucket access key fallback when access_key is omitted from config.json.
      - name: MD_WEB_SECRET_KEY
        required: false
        description: Bucket secret key fallback when secret_key is omitted from config.json.
    files:
      - upload.js
      - check-markdown.mjs
      - check-project.mjs
      - "docsify-server/**"
      - "tests/**"
---

# MD Web

Only publish on explicit public-sharing requests. Keep previews local. Tell the user the link is public. Review privacy, front matter and untrusted HTML. Redact in a copy. Follow [configuration](README.md) or [中文](README.zh.md). Keep credentials private.

Use Node 20+ with the installed skill directory. Prepare UTF-8 Markdown with an H1/H2, absolute HTTPS images and alternatives for math and Mermaid. Check nested syntax manually.

```sh
node "{SKILL_DIR}/check-project.mjs" draft.md
node "{SKILL_DIR}/upload.js" draft.md api-docs
```

Return the title and final stdout URL. If a write is uncertain, verify before retrying. On failure provide the local copy and next recovery step.

SETUP_REQUIRED stops upload. A single public link request does not authorize replacing shared index.html, README.md or assets. After separate viewer approval run `node "{SKILL_DIR}/upload.js" --setup --confirm-shared-writes`. This leaves bucket policy unchanged. Only with explicit bucket lifecycle approval append `--confirm-expire-days N` matching configured `expire_days`. Positive N expires all documents under `md-web/` after N days, including existing documents. Zero removes this skill’s rule. S3 replaces the entire lifecycle policy, so coordinate with other administrators and verify the result. Follow [recovery](README.md#retention-and-recovery) on conflicts or warnings.
