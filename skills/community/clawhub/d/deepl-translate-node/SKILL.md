---
name: deepl-translate-node
description: >-
  Translate with DeepL on explicit request or cross-check ambiguous wording when
  a mistranslation has material consequences. 指定使用 DeepL 翻译，或核对高风险歧义译法。

metadata:
  version: "1.1.28"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/deepl-translate-node
    emoji: "🔤"
    requires:
      bins: ["node"]
      env: ["DEEPL_API_KEY"]
    primaryEnv: DEEPL_API_KEY
    envVars:
      - name: DEEPL_API_HOST
        required: false
        description: Point at api.deepl.com for a Pro key; the Free host is the default.
    files:
      - translate.mjs
      - check-translation.mjs
      - tests/translation.test.mjs
---

# DeepL Translate

Use DeepL for explicit requests or consequential ambiguity. Confirm external processing is allowed. Send only the requested passage or the disputed phrase with essential context. Keep routine work local.

Use Node 18+ and the installed skill path. Supply DEEPL_API_KEY privately through the environment. For Pro set DEEPL_API_HOST=api.deepl.com. Never disclose the key. If unavailable, report an explicit request as blocked or flag the unchecked term for optional verification.

```sh
node "{SKILL_DIR}/translate.mjs" --target ZH-HANS --text="motion to compel discovery"
node "{SKILL_DIR}/check-translation.mjs" source.txt translation.txt
```

Choose the requested locale. Check live language support if uncertain. The glossary replaces literal substrings in translated output, including parts of words. After offline checks pass, review meaning, negation, units, token placement and custom placeholders against the source. Flag unresolved ambiguity.
