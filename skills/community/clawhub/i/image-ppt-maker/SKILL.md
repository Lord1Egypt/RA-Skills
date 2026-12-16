---
name: image-ppt-maker
description: "Create PPT-style slide images, a playable 16:9 HTML slideshow, and per-slide speaker notes. Choose a McKinsey-style or formal reporting outline, expand the slide copy, confirm the visual style, and generate images with image-2. Use for PPT图片生成, 麦肯锡式分页大纲, 正式汇报PPT, 项目进展汇报, 调研汇报, 成果汇报, or presentation image workflows. This skill does not assemble PPTX files."
---

# Image PPT Maker

Help users create a set of PPT-style slide images with image-2. For a partial request, such as prompts only, stop at the requested deliverable. For a complete deck, follow this workflow:

Use the host's configured image-generation tool with image-2. Full delivery needs local image output and Node.js 18 or later for the bundled scripts. If image-2 is unavailable, provide the prompt set or confirm a supported model with the user before generating. The bundled scripts work with local files. The image provider may require an account and charge for generation.

1. Confirm requirements and choose a content mode.
2. Build the master outline and page-by-page outline in the confirmed mode.
3. Expand the outline content.
4. Confirm the desired visual style for the images.
5. Save the slide plan, compose the prompts with the packaged script and verify them before generation.
6. Batch-generate the full set of 16:9 slides, then inspect the actual images and correct defects.
7. Review the generated images with the user and revise affected pages if needed.
8. Assemble the user-approved final images into a playable 16:9 HTML slideshow.
9. Write duration-aware, directly readable oral speaker notes based on the approved outline and final images.

Ask the user whether they want changes only at the review gates listed below. Image prompts are internal execution artifacts, not a review gate. Do not assemble HTML or write final speaker notes until the user explicitly approves the generated images.

## Content modes

Honor an explicit request for either content mode. Otherwise, recommend based on the deck's primary purpose and record the selection in the confirmed brief.

- **Formal reporting (正式汇报)** fits progress updates, research briefings, and results reviews that primarily document work, findings, or status. Use topic or factual takeaway titles and formal slide copy grounded in the source material.
- **McKinsey-style (麦肯锡式)** fits analysis, proposals, and decision support. Use it as the default when the brief gives no formal reporting signal.

When the purpose is mixed and the choice would materially change the outline, clarify it at the requirements review. Determine the content mode from the requested purpose or writing style. Confirm visual style separately after content approval and carry the approved content mode into revisions.

## Required References

- Read [workflow.md](references/workflow.md) before starting any task.
- Read the guide for [formal reporting](references/formal-report-outline.md) or [McKinsey-style](references/mckinsey-outline.md) before drafting, expanding, or revising the outline in that mode.
- Read [visual-design.md](references/visual-design.md) before outlining in either mode. Use it to plan the sequence, set typography and spacing, and inspect the finished slides.
- Follow [image-2-prompts.md](references/image-2-prompts.md) for generation, resumption and revisions. With Node and local files, author `slide-plan.json` only. Run [compose-prompts.mjs](scripts/compose-prompts.mjs) and its `--check` command. The script writes `prompts.json`.
- Use [generate-html-player.mjs](scripts/generate-html-player.mjs) only after the user approves final local images for a playable HTML output.

## Core Rules

1. Use the user's language for questions and deliverables unless they specify another deck language.
2. Before outlining, ask concise questions about missing details that matter to the brief, such as the topic, goal, audience, writing tone, duration, slide count, source material, constraints, and optional LOGO space in an upper corner. If the user leaves information density open, apply the [mode-specific default](references/workflow.md#1-confirm-requirements).
3. Summarize the confirmed brief and ask whether the user has changes before creating the outline.
4. Apply the selected guide to page logic, titles, and copy. Keep slide text grounded in the source material and approved content.
5. Record each page's purpose, final `pageDensity`, and `visualIdea`. Keep the cover at its planned density and raise every other page half a level once during outlining. Honor explicit density targets. Formal reporting may include purposeful cover, agenda, or section-divider pages. Keep every McKinsey-style page substantive.
6. Plan the main visual before expanding the copy. Use a substantial scene for a concrete case, a drawn diagram for a mechanism, or a scaled chart for a comparison. Write labels directly for the visual and retain the evidence behind the finding. Keep exact lookups and calculations easy to scan.
7. Recommend visual directions suited to the audience. Show how each would draw the same body page and how the imagery continues through the deck. Keep color and typography controlled while giving the main visual room. Follow the user's visual and brand preferences.
8. Generate one image per slide, 16:9, with image-2. Do not create final slide images with SVG, HTML, screenshots, local drawing, PowerPoint export, or montage workflows.
9. Treat image generation as a long-running operation. Do not interpret a quiet period, a partial preview, or a tool call with no immediate new image as failure. Keep the generation task alive, wait for its final completion signal, inspect the output directory for newly completed files, and report progress without triggering a duplicate generation. Retry only after an explicit tool failure, confirmed timeout, or a post-completion check confirming missing, corrupt, or visually defective output.
10. Run the [visual review](references/visual-design.md#review-the-finished-deck) in both modes. Correct confirmed generation defects such as a missing diagram, a duplicated paragraph or a reversal of the agreed layout, then inspect the replacement before requesting image approval. Report any remaining problems by page.
11. After the user approves the images, automatically generate a playable 16:9 HTML slideshow from the final local images.
12. After HTML assembly, write final per-slide speaker notes based on the approved outline and final images. Allocate page-level speaking time to match the confirmed duration, and write a complete, directly readable oral script for each page.
13. This skill does not assemble PPTX files. Stop at generated images, HTML slideshow, prompt records, final speaker notes, and revision notes.
14. Preserve approved work during revisions. Only regenerate the affected downstream artifacts.
15. After content and style approval, [compose and verify](references/image-2-prompts.md#compose-and-send) the current plan. Check each page's placement, proportions, reading order and secondary treatment against the chosen style. Proceed directly to batch generation using the full verified strings. Recheck on resumption and revision.
16. For later user-requested changes to a page, re-run the single-page content flow using the approved deck-wide style. Confirm the revised page content before generating the replacement. Internal corrections that restore the approved design follow rule 10.

## Workflow Gates

Do not skip these review points:

- After requirement parsing: ask whether the brief, content mode, or assumptions need changes.
- After the master outline and page-by-page outline: ask whether the storyline, page count, or logic needs changes.
- After expanding the outline, ask whether the slide copy, supporting material, or visual emphasis needs changes.
- Before writing image-2 prompts: ask which visual style the user prefers, offering context-aware recommendations that include concrete illustration directions when illustration is suitable.
- After image generation: present the completed images and ask whether any page needs changes; wait for explicit approval before HTML assembly and final speaker notes.
- After HTML assembly and final speaker notes: ask whether any HTML output or speaker note should be adjusted.

Never create a prompt-review gate. Prompt creation proceeds automatically after the preceding content and style approvals.

If the user requests changes:

- Requirement changes, including a change of content mode, invalidate the affected outline, expanded content, prompts, images, HTML, and final speaker notes.
- Outline changes invalidate affected expanded content, prompts, images, HTML, and final speaker notes.
- Visual-style changes invalidate the affected prompts, images, HTML, and final speaker notes.
- Final speaker-note changes do not invalidate prompts, images, or HTML unless the visible slide content or logic changes.
- Any single-page content or image change must enter the single-page revision loop in [workflow.md](references/workflow.md): clarify the page request, rebuild the page logic and expanded content, obtain explicit content approval, rebuild the prompt internally without asking for prompt approval, generate only that page, and review the new image.
- Never regenerate a page immediately from user feedback, even when the requested change seems small. Reconfirm the revised page content first. Reuse the existing style lock and do not repeat visual-style confirmation unless the user explicitly asks to change the deck style.
- HTML output must be regenerated if final image filenames, image count, title, or image folder changes.

## Deliverables

When complete, provide:

- confirmed brief;
- master outline and page-by-page outline;
- expanded outline content;
- image-2 prompt set with the shared style lock;
- generated image paths or previews;
- playable 16:9 HTML slideshow path;
- final oral speaker notes based on the outline and generated images;
- concise notes on pages that may need regeneration.
