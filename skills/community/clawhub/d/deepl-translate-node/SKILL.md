---
name: deepl-translate-node
description: >-
  Translate with DeepL on explicit request or cross-check ambiguous wording when
  a mistranslation has material consequences. 指定使用 DeepL 翻译，或核对高风险歧义译法。

metadata:
  version: "1.1.20"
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
---

# DeepL Translate

## Guardrails & Data Flow

For an explicit DeepL request translate the selected passage. For a terminology check send only the disputed wording and necessary context. Routine translation or validating UI keys need no external call. Confirm external processing is allowed before sending restricted material. Keep placeholders, figures, negations and line breaks intact. Resolve disagreements against the source and domain terminology, and flag residual ambiguity.

The CLI sends text and DEEPL_API_KEY via HTTPS. Keep the key out of chat and logs. Check the destination before sending. Use api-free.deepl.com by default or DEEPL_API_HOST=api.deepl.com for Pro (bare hostname).

## Translate

Missing key? Ask the user to configure it privately. If DeepL was optional, continue from local evidence and mark the unchecked term. If explicitly requested, report that the service was unavailable.

Requires **Node 18+**. Replace `{SKILL_DIR}` with this skill's installed directory and quote paths:

```bash
node "{SKILL_DIR}/translate.mjs" --target ZH-HANS --text "The plaintiff filed a motion to compel discovery."
node "{SKILL_DIR}/translate.mjs" --source JA --target EN-US --text "持分会社"
```

- Pass the text itself with `--text` or `-t`. To translate a literal flag, use an attached value such as `--text=-t` or `--text=--help`. Whitespace-only input is rejected before sending. Other text goes to DeepL with its original spacing.
- Set `--target` / `--target-lang` to the requested language. Omit `--source` / `--source-lang` for auto-detection.
- **Output & timeout:** Stdout outputs only the translation with paragraphs preserved; failures print `ERROR:` to stderr and exit non-zero. Requests time out at 60s (respect shorter task deadlines).
- **Optional `--glossary 'term=translation;term=translation'`:** Performs literal, case-sensitive substring replacement on **DeepL's output** (not DeepL's Glossary API). Example: `API=接口` also rewrites `APIs`. Avoid `;` inside terms; pairs without `=` are skipped with a stderr warning.

## Language Codes & Error Triage

- **Targets:** Follow the user's requested locale; common precise codes include `ZH-HANS`, `ZH-HANT`, `EN-US`, `EN-GB`, `PT-BR`, `PT-PT`.
- **Uncertain language support:** Do not rely on an outdated static list — query `GET https://<host>/v3/languages?resource=translate_text` with `Authorization: DeepL-Auth-Key <key>` (`resource` is required; entries distinguish `usable_as_source` / `usable_as_target`, returning BCP 47 codes while `translate.mjs` also accepts uppercase). Text translation calls `/v2/translate`. Branch on HTTP status, not exact error wording ([supported languages](https://developers.deepl.com/docs/resources/supported-languages)).

| Error | Action |
| --- | --- |
| `403` | Check `DEEPL_API_KEY`, `DEEPL_API_HOST` (Free vs Pro), and key permission scope. |
| `456` | Quota, Cost Control, or key-level limit reached — check the DeepL console. |
| `400` / unsupported language | Check the API error body, target variant, and live `/v3/languages` support. |
| Timeout / network error | Check connectivity and `DEEPL_API_HOST` before retrying. |
