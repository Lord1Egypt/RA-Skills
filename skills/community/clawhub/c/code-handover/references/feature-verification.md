# Verify features in a handover

An entry file may register several paths or expose several actions. Check the actual entries and behaviors alongside the conventional file inventory.

Follow this only when the user asks for every function to be verified, or for one workflow or screen. To find what a draft leaves out, the [coverage check](workflow.md#verify-whole-project-coverage) is enough; for a large project say in the coverage section that this review was not done.

## Set the expected behavior from source

Run the writer for the selected application and module paths. Apply the same scopes and exclusions in later checks.

```text
python handover.py features --root <source> web server
```

Use the results to find literal Nuxt redirect declarations, local links and forms, Vue and HTML event bindings, React `onClick`-style JSX handlers, literal React Router JSX paths, and supported Spring and Express routes. JSP and HTML forms are included even when the action carries an expression such as `${order.id}`. Spring handlers are found by their mapping annotations in any `.java` file, whatever the class is named. The scanner reports conditions attached to the same template element. Read parent conditions, bindings, handlers and authority checks to determine the actual result. Inspect dynamic and file-based registrations, runtime configuration and other stacks through their source and add material entries that the scanner misses with `manual:<descriptive-id>`.

For each material feature, confirm the trigger, the condition that determines the outcome, and the result a person or downstream system observes. Record the full reviewed source lines and decide what the handover must say before drafting that section. For example, a disabled button and its deciding branch together explain when an action is unavailable. If two controls share a behavior, their records can reference the same complete explanation. A control that only dismisses a panel or records telemetry can be marked as supporting after its implementation is checked.

Keep a JSON object outside the handover directory. Copy each discovered ID exactly. The examples below use two discovered IDs.

```json
{
  "web/nuxt.config.ts#redirect:/old-catalog": {
    "status": "documented",
    "note": "details/catalog.md",
    "section": "이전 주소"
  },
  "web/pages/catalog.vue#action:@click runExport()": {
    "status": "documented",
    "note": "details/catalog.md",
    "section": "내보내기",
    "statement": "내보내기를 누르면 현재 검색 조건의 상품 목록을 CSV로 받는다.",
    "evidence": [
      {
        "path": "web/pages/catalog.vue",
        "line": 12,
        "text": "  <button @click=\"runExport()\">내보내기</button>"
      },
      {
        "path": "web/composables/useCatalog.js",
        "line": 24,
        "text": "  return downloadCsv(currentFilters.value)"
      }
    ]
  }
}
```

- **Documented** requires a note linked from the index and the exact heading text. A simple local redirect with an explicit status has a source-derived `expected_row`. Put it in a table with old URL, new URL and HTTP status in that order. For other entries use the reviewed `statement` as a complete visible line, list item or table cell. Include the registration line and decisive source excerpts in `evidence`. Use the same evidence in the saved note's claims so later changes can be tracked. A `statement` is compared with the visible line, list item or table cell exactly. In a Markdown table a literal `|` is written `\|` in the note, and the statement must use the same text the reader sees.
- **Supporting** is for ancillary controls and links. Supply a reason and exact source evidence covering the registration. Fold repeated links or controls into their business feature when the interaction matters to the user.
- **Unverified** requires a reason explaining what would establish the behavior. Make that gap visible in the handover's coverage. The check reports it as incomplete.

A large frontend can produce hundreds of action entries. Read `summary.by_kind` and `summary.busiest_files` first, then review page by page: open the page, write its behavior once, and give each of its entries a record that points at that same note, section and statement with the page's decisive evidence. Mark ancillary handlers (dismiss, retry, image fallback, keyboard shortcuts) as supporting with a reason. Print only what you need with `--kind route --kind form` (repeatable); the review still covers every feature, and `summary.omitted_by_kind_filter` counts the rest. To leave a block of entries honestly unreviewed, use one record whose key has a `*`, for example `"web/components/*#action:*": {"status": "unverified", "reason": "..."}`. A pattern can set only `unverified`; documented and supporting records need their own evidence, and an explicit id always overrides a pattern. Do not bulk-mark behavior-changing actions as unverified to reach a count: the check reports `complete: false`, and the handover's coverage section must say which pages were not reviewed.

## Compare the draft and the published notes

```text
python handover.py --output <delivery> features --root <source> web server --review features.json --draft <draft>
python handover.py --output <delivery> features --root <source> web server --review features.json
```

Run the first form on the draft before saving. Run the second form on the delivered notes after saving, in addition to the link and image check. Fix missing registrations, missing or conflicting text, invalid evidence and inaccessible notes. Report outstanding entries or files that could not be inspected without claiming full coverage. When the same scope is refreshed, compare the current registration IDs before reusing old statements.

The command checks the selected source registrations and the approved wording at its document location. Read the material conditions and results against the source before approval. Recheck summaries or diagrams that repeat an outcome. Verification of linked notes and image format stays with `validate`. Comparison with saved source excerpts stays with `check`. Keep the handover readable by recording the checks separately from the deliverable.
