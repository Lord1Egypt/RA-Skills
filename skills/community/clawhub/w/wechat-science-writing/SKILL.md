---
name: wechat-science-writing
description: "Research, write, revise, format, and save evidence-led science and ideas articles for WeChat Official Accounts. Use for long-form explanatory posts that need citations, mobile-friendly structure, and optional draft-box preparation."
---

# WeChat Science Writing

Create a WeChat-ready long-form article in science, technology, health, social science, or ideas. The skill supports research, drafting, revision, HTML segmentation, cover preparation, and saving to the WeChat draft box.

It is not a general marketing-copy generator. For medical, legal, financial, or other regulated claims, keep the evidence boundary explicit and recommend expert review when needed.

## Output Modes

Confirm which mode the user wants:

- **Write only:** produce Markdown and stop before browser actions.
- **Format only:** preserve the author's prose and prepare WeChat-ready HTML.
- **Save draft:** continue through the browser editor and stop at `保存为草稿`.

Never click a public-publish action unless the user explicitly requests it and confirms at action time.

## Required Reading

Read only the references needed for the current task:

1. Always read [references/style-guide.md](references/style-guide.md).
2. Before literature search, citation verification, claim checking, or figure-rights work, read [references/paper-research.md](references/paper-research.md).
3. Before drafting or revising prose, read [references/writing-craft.md](references/writing-craft.md).
4. Before browser actions, read [references/editor-workflow.md](references/editor-workflow.md).

Apply the local de-AI checklist in `style-guide.md`. A separate humanizer skill is optional, not required.

## Workflow

1. **Lock the brief**
   Confirm the target account or publication, reader, topic, tone, desired output mode, title status, cover source, summary, and any required brand or layout constraints.

   If the request is formatting-only, do not silently rewrite the prose. Preserve the argument and flag major concerns for approval.

2. **Research and verify the evidence**
   Use [references/paper-research.md](references/paper-research.md) when the article needs literature discovery, DOI verification, claim checking, open-access full text, or figure rights.

   Record an internal evidence ledger with design, sample, main finding, uncertainty, limitation, preprint or retraction status, open-access status, and figure license. If the evidence is insufficient, narrow the claim or stop.

   Do not invent citations or treat a news summary as primary evidence.

3. **Define the reader promise and structure**
   State the specific reader, surface question, reason it matters now, promise, strongest evidence, and evidence limit.

   When the title is open, generate up to three faithful candidates and select the most specific and defensible one. When a title is supplied, test it against the body rather than replacing it automatically.

   Choose a section structure that serves the argument. Do not force a fixed heading scheme. The optional reading-prompt box, numbered headings, and paper figures should be used only when the user or publication wants them.

4. **Draft or revise with the writing-craft guide**
   Apply [references/writing-craft.md](references/writing-craft.md):

   - Start with a scene, result, anomaly, or grounded question instead of generic background.
   - Give each major section a claim, evidence, interpretation, and relevant limit.
   - Replace vague abstraction with observable detail, mechanisms, or evidence.
   - Remove repetition and material that does not advance the argument.
   - Check paragraph rhythm for mobile reading.
   - End by answering the main question, stating the remaining uncertainty, and closing in the form the article actually needs.

   Do not invent facts, scenes, quotations, data, or citations.

5. **Remove AI writing tells**
   Rewrite formulaic prose before layout. Remove repeated binary constructions, mechanical three-item lists, generic transitions, inflated importance claims, vague attribution, excessive bold, slogan endings, and paragraphs that merely restate the previous point.

   Preserve evidence, uncertainty, technical terms, and the author's point of view. Recheck the title, claims, and ending after the edit.

6. **Prepare WeChat HTML segments**
   Use the included renderer when the article uses standard Markdown:

   ```powershell
   py -3 "<SKILL_DIR>\scripts\prepare_wechat_segments.py" `
     --input "<article.md>" `
     --output "<segments.json>" `
     --summary "<summary>"
   ```

   Optional reading-prompt parameters:

   ```powershell
   --word-count 4000 `
   --outline "Question one" `
   --outline "Question two"
   ```

   The script creates `before_first_image` and one `after_html` segment per image. Paste segment 0, upload image 1, paste segment 1, and continue in order.

7. **Prepare the summary and cover**
   Keep the summary concise and faithful to the article, normally 20 to 60 Chinese characters and never more than 120.

   Use a user-provided cover when available. Otherwise use a clear editorial image at the account's required aspect ratio, commonly 2.35:1. The included cover helper can crop an image and optionally add a configurable panel or wordmark:

   ```powershell
   py -3 "<SKILL_DIR>\scripts\compose_cover.py" `
     --hero "<hero-image>" `
     --out "<cover.jpg>" `
     --wordmark "<optional-name>" `
     --panel-width 240
   ```

   Do not add a publication name, logo, or panel unless the user requests it.

8. **Save to the WeChat draft box when requested**
   Use the available browser automation tool. Verify login, token, selected tab, target draft, title, body, figures, summary, and cover. Follow [references/editor-workflow.md](references/editor-workflow.md).

   If no browser tool is available, stop after producing Markdown, cover, and segment JSON, and explain what remains manual.

9. **Verify the terminal state**
   When saving a draft, verify:

   - Title and summary are correct.
   - Body and figure order match the Markdown.
   - Opening, headings, and ending satisfy the writing audit.
   - DOI, preprint, retraction, and figure-license checks are complete.
   - Cover preview is visible.
   - History shows a successful manual save.

## Non-Negotiable Invariants

- Titles must be faithful to the body. Do not use sensational or unsupported `真相`, `震惊`, `颠覆`, `必看`, or similar claims.
- The opening should create tension within its first two or three paragraphs. Do not begin with a generic era-setting or literature-review dump.
- Major claims need evidence, interpretation, and a relevant limit. Label speculation as speculation.
- Verify final DOI, author, year, and journal metadata through Crossref or the publisher. Search-result snippets are discovery aids, not final bibliographic verification.
- Broad claims need independent corroboration or an explicit evidence limit. Label preprints and non-peer-reviewed reports.
- Do not use unauthorized full-text copies. Record open-access status and figure licenses before reuse.
- Check corrections and retractions for consequential sources.
- Do not generalize animal, in-vitro, or narrow-sample findings beyond what the design supports.
- Do not use fear pressure, artificial scarcity, false authority, or urgency in place of evidence.
- If the request is formatting-only, preserve the author's prose.
- Reading prompts, numbered headings, and paper figures are optional. When used, keep them consistent and useful.
- The ending must answer the main question and state the evidence limit. It may be conclusive, conditional, or open depending on what the evidence supports.
- Paper figures keep their source, figure number, license, and caption.
- Cover dimensions and branding follow the user's account requirements. No default brand panel or wordmark.
- The default terminal action is `保存为草稿`. Public publishing requires a separate explicit request and action-time confirmation.

## Common Failures

- A generic title, background-dump opening, or heading such as `背景` or `分析` is a writing failure.
- Generating HTML before completing the writing-craft audit is a workflow failure.
- Citations without an explanation of what the source measured are insufficient evidence.
- Citing a search snippet, news summary, or social post as the primary source is a research failure.
- Using a preprint without labeling it, or using an unauthorized full-text copy, is a publishing failure.
- Reusing a figure without verified license or explicit permission is a rights failure.
- A style-only request must not silently change the article's structure, claims, or conclusion.
- Assuming a specific brand, fixed heading format, fixed ending, or fixed cover design is a generalization failure.
- If browser access is unavailable, do not claim the draft was saved.
