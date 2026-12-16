---
name: md-web
description: >-
  Publish raw Markdown to a public Docsify link in the user's S3-compatible bucket,
  or set up its shared viewer, on explicit request. 发布 Markdown 公开链接、初始化或更新查看器。

metadata:
  version: "1.3.19"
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
      - "docsify-server/**"
---

# MD Web

Use only for explicit public sharing or viewer setup. Keep previews and drafts local. Tell the user the link is public. Review front matter, private data and untrusted HTML before upload. The viewer renders unsanitized elements. Redact only in a working copy.

## Publish one document

Keep nonempty UTF-8 Markdown without NUL bytes. Use absolute HTTPS images, convert Mermaid/math to text or images, and keep an H1/H2 for the tab title. Quote paths and substitute the installed directory.

```bash
node "{SKILL_DIR}/upload.js" "<local-file>" "api-docs"
```

This uploads only Markdown to a new randomized key under `md-web/`. It leaves retention unchanged. Return the final stdout URL with the title. Check uncertain writes before retrying. On failure give the cause, recovery step and local copy or text. Clean only your own temporary files.

## Shared viewer and retention

`SETUP_REQUIRED` means no document was uploaded. Setup uploads versioned assets and replaces bucket-root README.md and index.html. Explain the scope and verify authorization for shared writes **and** any configured retention change before running:

```bash
node "{SKILL_DIR}/upload.js" --setup --confirm-shared-writes
```

Omit `expire_days` to preserve policy. Positive days set expiry for `md-web/` only. Zero removes that rule. Changes need lifecycle permissions. A lifecycle warning means the viewer deployed but policy is unconfirmed. On SETUP_CONFLICT inspect the remote index and conditional writes before retrying. A local .deployed hint cannot confirm remote state. See [upgrade and recovery](README.md#viewer-upgrades-and-recovery). Report viewer address and warnings, then retry any pending authorized document.

## Configuration

Follow [bucket setup](README.md#bucket-setup) or [中文](README.zh.md). Use a dedicated public-read bucket. In `~/.md-web/config.json` set bare API hostname `endpoint`, bucket, public_url and region (auto for R2, actual AWS region). Supply object read/write credentials locally via MD_WEB_ACCESS_KEY and MD_WEB_SECRET_KEY or access_key and secret_key in the file, which take precedence. Never expose secrets in chat, logs or Git. Protect directory/file with 0700/0600 on Unix or user ACLs on Windows. Legacy adjacent config migrates automatically.

Repair invalid JSON in place preserving fields. Check key, region and bucket scope on signature or access errors. Check expiry and public_url if a link shows the landing page.
