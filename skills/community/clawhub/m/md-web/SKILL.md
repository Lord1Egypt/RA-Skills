---
name: md-web
description: >-
  Publish raw Markdown to a public Docsify link in the user's S3-compatible bucket,
  or set up its shared viewer, on explicit request. 发布 Markdown 公开链接、初始化或更新查看器。

metadata:
  version: "1.3.28"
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

SETUP_REQUIRED stops upload. A single public link request does not authorize replacing shared index.html, README.md or assets. Verify setup scope and any retention change separately, including expire_days zero. Only then run `node "{SKILL_DIR}/upload.js" --setup --confirm-shared-writes`. Follow [recovery](README.md#retention-and-recovery) on conflicts or warnings.
