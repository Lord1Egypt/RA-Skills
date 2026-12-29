---
name: content-publishing-suite
slug: content-publishing-suite-skill
displayName: Content Publishing Suite
version: "1.1.23"
description: "This skill should be used when a fact-checked and compliance-approved final Markdown draft needs to be turned into multi-channel publishing assets — WeChat article (135-editor-compatible inline HTML), WeChat image-summary card (公众号发图/摘要图/图文卡/810×1080), LinkedIn post, standalone responsive HTML page, and an archive ledger (local record plus optional Notion entry). It only orchestrates publishing and format conversion; it does not repeat fact-checking and does not auto-publish. Can optionally pair with a dedicated WeChat-layout skill if one is installed. Trigger keywords: 发布物料, 排版并入库, 多平台发布, 定稿发到微信, 公众号发图, 摘要图, 图文卡, 810×1080, publishing suite, multi-channel publish, final draft to WeChat/LinkedIn, package for publishing."
description_zh: 内容发布套件
description_en: Content publishing suite
agent_created: true
---

# Content Publishing Suite

Create local channel assets and an archive record from a reviewed final Markdown draft. This is a packaging workflow; it neither fact-checks upstream content nor sends, creates a remote draft, publishes, or updates a remote archive by default.

## Input gate

Require either (1) an upstream `final-check.json` bound to the same source, with `Gate B` approved and explicit zero values for `red-line hits` and `credential/privacy P0`, or (2) a reviewed marker on the draft and the user's explicit confirmation. `--approved` attests to the second gate; it is not a substitute for it. If approval or source identity changes, stop and invalidate downstream asset approval. Keep the source read-only. A changed fact goes back for review.

## Channel contracts

- **WeChat article:** Follow `references/wechat-style.md` and `references/wechat_layout_baseline.json`. Use inline `<section>` blocks and end with `<v2></v2>`; no style/script blocks, external classes or outer div. Only the `<h1>` is centered. Use the 23 px title, 18 px subhead and 16 px / 1.8 body baseline. The article summary is distinct from the lead and card copy, at most 120 characters and normally at most 30. For an image rendition of a table, keep exactly one approved image placeholder and preserve the full evidence in the standalone asset. Otherwise use the supported vertical information-strip form; the Markdown separator row is not data.
- **Article cover and WeChat summary card:** Record the brief, prompt, generated cover source and final 2.35:1 cover before designing the card. Create the 810×1080 card by recomposing the final cover for the vertical A/B/C/D structure, not by cropping the landscape asset. Use the separately maintained §6.1 baseline and checker, including 56 px margins, left alignment, the same series palette with at most three colors, one primary structure and contrast, and distinct type scale. Check the intended mobile crop, article-specific content contract and independently approved baseline; do not compare the card to itself. No added account watermark. Put the card image, full copy, keywords, link placeholder and operating notes in the local package handoff; `wechat_summary_copy.md` is a copy, not a substitute.
- **English long-form, LinkedIn and X:** Require a separately finalized English article and an approved Claim / Evidence / Counterargument / Boundary / What the reader should not infer map. Apply the English authorship check to attribution, opening, reasoning and factual boundaries; no detector score decides approval. If the English source or its gate is missing, mark these dependencies blocked. Do not translate or excerpt the source-language draft to generate a placeholder. Prepare the channel text from the reviewed English file in a separate approved step; the bundled builder does not generate LinkedIn copy. Keep the English long-form and English social body as separate assets, and only index the long-form in the handoff.
- **Standalone and archive:** Use lightweight responsive HTML, clear spacing, a title, byline, date, navigation and references. Exclude glowing circuit imagery and digital grids from the visual style. Record channel status, file links and provenance in the local archive. Remote archive creation is separate and requires an approved destination and duplicate check.

## Workflow

1. Record source identity and approved facts; compare numbers, case names, qualifiers and citations across outputs. Do not replace unsupported tables, footnotes or anchors with a weaker claim; block only the affected channel when equivalent evidence cannot be retained.
2. Run `scripts/build_publish_package.py` with `--draft`, either `--approved-gate` or `--approved`, explicit `--channels`, and a separate `--output`. Supported builder channels are `wechat,html,archive`. It emits a local manifest, not a ready-to-publish package. When approved root-layout alias files are required, explicitly pass both `--root-layout-dir` and `--root-layout-stem` and verify their bytes match the packaged snippet and preview.
3. Run `scripts/validate_wechat_layout.py` with the bundled baseline and title. Run `scripts/validate_publish_output.py --enforce`; a P0 blocks readiness. For a summary-card package add `--require-visual-chain`, `--require-root-layout`, and the output folder, root-layout flags, cover brief/prompt/image, card image/HTML, card contract/copy, and approved summary baseline/checker arguments. Missing inputs or a failed independent baseline comparison block readiness. Preserve the factual and English review decisions when a generated validation report is refreshed.
4. Deliver a local handoff listing each asset, actual usable copy, verification state and blocking dependencies. Do not overwrite an existing ledger entry or claim a blocked asset exists. Rebuild only affected outputs after a source change and request fresh approval for the reviewed bytes.
5. Stop before external writes. Approval must identify the exact content, account and destination. Read back each separately approved write. For a denial stop; for an uncertain or partial result reconcile the affected channel first and never replay all channels or create a replacement merely to force success.

Before handoff, bind each channel's validation to the reviewed source revision, generated file list and hashes, and the applicable layout or card baseline version. After a manual export, image substitution, or regeneration, compare the actual delivery files with that record. Revalidate the affected channel before reuse; an older report for the same filename or output folder is not evidence that the current asset passed. For example, replacing a cover image invalidates the cover check and any summary-card check that depended on it, not the standalone article check.

## Local assets

Use `references/channel-contracts.md`, the bundled template and archive files, and the three `scripts/` helpers. The English and summary-card baselines are separate approved inputs. A missing external baseline is reported as unavailable, never treated as passed.
