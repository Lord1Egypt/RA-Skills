---
name: simplified-to-traditional
version: 1.0.14
category: docs
description: >
  Use for an explicit request to convert, sync, update, or check a Simplified and Traditional article pair in ai-thoughts/docs/.
  Triggers include sim-2-tra, 做繁體版, 同步繁简, and zh-hant. Work on the named article only.
---

# 简繁同步

Use `docs/<slug>-zh-hans.md` as the source. Generate `docs/<slug>-zh-hant.md` from it. Never use an English article as input.

## Scope and approval

1. Identify the requested `docs/<YYMMDD-slug>-zh-hans.md` file. If unclear, list candidates and ask which one.
2. Reject bare `.md` and legacy `-chn.md` inputs. Ask for the Simplified source if necessary.
3. Confirm the source, output path, and cross-link changes before writing. If the twin exists, get explicit update permission.
4. For a check alone, skip the write command. Never backfill other articles during a sync.

## Run from the ai-thoughts repository root

For an approved conversion or update:

```bash
python3 .opencode/skills/simplified-to-traditional/scripts/sync_tra.py docs/<slug>-zh-hans.md
```

The script uses OpenCC `s2twp.json` for Taiwan Traditional Chinese. If OpenCC or its dictionary fails, report the error and stop.

## Check the links

- Verify one cross-link below each H1 and above any infographic. Use the current file's title as the link text.
- In the Simplified file, expect `繁体版` and a target ending in `-zh-hant.md`.
- In the Traditional file, expect `簡體版` and a target ending in `-zh-hans.md`.
- Both targets start with `https://github.com/j3ffyang/ai-thoughts/blob/main/docs/`.
- Check that the Simplified body remains unchanged. Check the shared image path on disk.

### 引用来源

1. For Wikisource citations, use `https://zh.wikisource.org/zh-hans/` in the Simplified source when available.
2. The script switches that path prefix to `/zh-hant/` in the twin. It keeps the page path, query, and fragment intact.
3. Use inline links, reference definitions, angle-bracket autolinks, or standalone HTTP(S) URLs. Keep other destinations unchanged, including Chinese filenames.
4. Inspect complex Markdown manually, especially nested parentheses and URLs adjacent to Chinese prose. Prefer explicit Markdown links in these cases.
5. Open each converted citation. Check the edition, chapter number, full heading, and passage against the Traditional page.
6. If the target fails or the edition differs, report the discrepancy. Do not substitute an unverified source.

## Review conversion in context

Review each warning against the intended meaning or cited text. The warning list samples ambiguous forms and cannot establish accuracy.

- Compare every inline and block quotation with its source. Preserve edition-specific forms even when another spelling seems more natural.
- Example: 第四十八回 uses `閑步` and `閑閑罷`. Keep the same character in the discussion of the four occurrences.
- Check pronouns and names separately. In 第七十六回, the cited page reads `余亦詫異` and `徹旦休雲倦`.

### Markdown boundaries

The script compares lines with simple emphasis or inline links against a second conversion without those markers. It reports differences for review only. A correct article override can also cause a difference.

1. Inspect flagged lines, complex formatting, and verse breaks. Compare the visible words with the same phrase without markup.
2. To isolate a boundary effect, convert both versions with the same dictionary:

   ```bash
   printf '%s\n' '晒干' '晒**干**' | opencc -c s2twp.json
   ```

3. If the outputs differ after removing markup, check which reading fits. For example, `曬乾` can become `曬**幹**`.
4. If both readings are wrong, check the phrase itself. Both `露初干` and `露初**干**` need `乾` in the poem.
5. Check each rhyme character against the poem and its rhyme list. Preserve the original emphasis and verse breaks.
6. Render the twin with `cmark-gfm`. Inspect headings, emphasis, breaks, citation links, and image destinations.

### Record verified corrections

After approval, add the narrowest matching replacement to `scripts/sync_tra.py`. Never patch the generated twin by hand.

| Scope | Location | Example |
|---|---|---|
| A correction valid across articles | `OVERRIDES` | `幹淨` → `乾淨` |
| A specific edition, phrase, or marked-up passage | `ARTICLE_OVERRIDES` keyed by the full Simplified filename | `露初**幹**` → `露初**乾**` |

The script applies shared rules first, then article rules, then restores protected destinations. Keep markup in the match where necessary. After a rename, move the article key to the new source filename. Check both `原文：` links separately. Regenerate the pair after approved corrections.

## Verify

```bash
python3 .opencode/skills/simplified-to-traditional/scripts/sync_tra.py docs/<slug>-zh-hans.md --check
```

The check rebuilds both expected files in memory. It checks both cross-links and the complete Traditional output without writing. Exit zero confirms synchronization. Review warnings separately. On failure, distinguish stale files from conversion errors.

After changing shared logic, compare read-only results for all existing pairs before and after the change. Report new failures separately from existing drift. Never overwrite unrelated pairs to clear a check.
