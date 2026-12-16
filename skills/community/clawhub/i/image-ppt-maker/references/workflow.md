# Workflow

Follow this workflow exactly. Pause only at the designated review gates. Image-prompt creation is not a review gate.

## 1. Confirm requirements

Parse the user's request and collect missing key details:

- topic and background;
- presentation goal: what the audience should understand, believe, decide, or do;
- audience: executives, customers, internal team, review panel, investors, or another group;
- duration and approximate slide count; use the duration as the total speaking-time budget for the final script;
- any information density preference or fixed target for specific pages;
- requested content mode or writing tone, preferred visual style, and any reference material;
- source material, facts, data, cases, and constraints;
- output language;
- whether to reserve a small LOGO area in the upper-left or upper-right corner, or no LOGO area;
- any content that must not be invented.

If the user is unsure, recommend practical defaults:

- duration: 10 minutes;
- slide count: 8-12 pages;
- LOGO area: no reserved LOGO area unless the user asks; if they want it, recommend a small upper-right area for corporate decks and upper-left for brand-led decks.

Select the content mode using the [content mode criteria](../SKILL.md#content-modes). The baseline is high for formal reporting and medium for McKinsey-style. Explain in the brief that [page density](visual-design.md#plan-the-whole-deck) varies with content and defaults to half a level higher on all pages except the cover. Record explicit density targets and the LOGO-space decision. Ask "以上需求、内容写法和假设是否需要修改？确认后我会生成总纲和分页大纲。"

## 2. Research and outline

Use the user's source material first. If internet research is requested or required for current facts, browse and cite sources in the final summary.

Create:

- A master outline using the selected mode's guide, either [formal reporting](formal-report-outline.md) or [McKinsey-style](mckinsey-outline.md).
- A page-by-page outline with purpose, final information density, [composition and reading order](visual-design.md#choose-an-exhibit), and suggested speaking time. In each `visualIdea`, describe what to draw and what readers can see from it. Check the sequence of body visuals before drafting prose. Apply the half-level increase once, counting visual evidence and labels. Allocate time by importance and complexity. Match the confirmed duration.

Ask: "这个总纲和分页大纲是否需要调整？确认后我会拓展每页内容。"

## 3. Expand outline content

After the user approves the master outline and page-by-page outline, expand the content before prompt writing.

Expand each slide using its mode guide. Draft direct labels and callouts for the planned visual first, then add only the explanation still needed on screen. Show the exact `visibleCopy` separately from supporting evidence and notes on layout. Place required source attributions, assumptions, definitions and qualifications in the visible copy now. For formal reports retain the reporting scope and status. For McKinsey-style decks develop the supporting logic and examples separately.

Do not output the final speaker notes in this stage. Final notes must be written after image generation and HTML assembly, using the approved outline and the final generated images.

Check the [whole sequence](visual-design.md#plan-the-whole-deck) before asking for content approval. On each body page, point to the evidence that answers the page's question. Preserve key comparisons, denominators and causes when shortening. Assign each fact a single home in the text, diagram or table. Confirm the layout can accommodate the copy at normal weight and size. Ask "拓展后的页面内容和视觉重点是否需要调整？确认后我会和你确定视觉风格。"

## 4. Confirm visual style

Recommend 2–4 [visual directions](visual-design.md#establish-the-visual-direction) suited to the audience, content and viewing conditions. Use the same representative body slide for each option. Describe the subject, viewpoint or diagram geometry, scale, and how the treatment carries to other pages. Recommend one with a reason. Preserve the confirmed content mode and apply only authorized reference or brand elements. Ask "你更倾向哪种视觉风格？确认后我会直接批量生成整套图片。"

## 5. Write image-2 prompts

Save the approved design in [the slide plan](image-2-prompts.md#record-the-approved-design). Carry each planned scene, diagram and proportional chart into `illustration`, `diagram` and `chartScale` respectively. Preserve orientation, relative sizes, emphasis and approved text. Check that each body-page focus identifies a figure, comparison, relationship or action.

Run the [composer and verification commands](image-2-prompts.md#compose-and-send) before launching image calls. An existing prompt file alone does not establish a successful run. Fix plan errors internally and proceed directly to the batch after verification.

## 6. Batch-generate images

Generate the full set with image-2 using the complete prompt for each page. Keep exactly one final 16:9 image per slide. On interruption, [recover the original prompts](image-2-prompts.md#resume-and-revise) and generate only outstanding pages.

Generation may take many minutes. When generating several pages in parallel or in a batch:

- announce that the operation is long-running and that no immediate new preview does not mean generation failed;
- keep the original generation task running and wait for its final return/completion signal;
- monitor completed files or returned images without launching a second batch;
- preserve already completed pages and report the current count when progress is available;
- retry only after explicit failure, confirmed timeout, or a post-completion check confirming missing, corrupt, or visibly defective output.

Never claim that a batch failed merely because it has been quiet for a while. Never start a duplicate batch while the original task may still be producing images.

Use ordered filenames when files can be saved locally:

```text
images/slide-01.png
images/slide-02.png
images/slide-03.png
```

If local saving is not supported by the active image tool, explain the limitation and provide the generated previews or prompt set.

The ordered filename is for storage and HTML sequencing only. It must never be rendered inside the slide image. Do not put slide numbers, page numbers, sequence labels, numeric badges, or file names in the title, footer, corner, diagram, timeline, or any other visible area unless the user explicitly requires a number as part of the page content.

Inspect all images using the [visual review](visual-design.md#review-the-finished-deck) in both modes. Before presenting, repair verified rendering defects with the approved copy and style. Recompose and verify the affected prompt, regenerate just that slide and inspect the replacement. Confirm any necessary changes to approved content or page splits first. Present the complete sequence with any unresolved defects or unchecked data identified by page. Ask "图片已生成。是否有页面需要修改？确认最终图片后，我会组装 HTML 播放器并生成逐页讲稿。"

Do not assemble HTML or write final speaker notes until the user explicitly approves the images. If the user requests image changes, regenerate only the affected pages where possible, then return to this image-review gate.

## 7. Automatically assemble playable HTML slideshow

After the user approves the final local slide images, automatically:

- create an output folder with `index.html` and `assets/`;
- copy or reference the final slide images in order as `assets/slide-01.png`, `assets/slide-02.png`, etc.;
- generate a full-viewport 16:9 player with the bundled script;
- include previous/next buttons, click zones, keyboard navigation, progress display, and fullscreen support;
- keep each image inside a 16:9 frame with `object-fit: contain`;
- do not alter the slide images while assembling the HTML.

Use `scripts/generate-html-player.mjs` when local image files are available. If images are not local files, explain that HTML assembly requires local image files and ask the user to provide them.

## 8. Write final speaker notes

After final images and HTML are ready, write the final speaker notes page by page. Use:

- the confirmed brief;
- the master outline and page-by-page outline;
- expanded content and examples;
- the final generated slide images and what each image visually emphasizes.

Treat the confirmed presentation duration as a delivery constraint. Before writing, allocate target speaking time to every slide and ensure the total matches the requested duration, allowing only a small buffer for natural pauses and page transitions. Give substantive pages more time than title, agenda, or closing pages.

For every slide, provide:

- `pageNumber`;
- `imagePath`;
- `targetDuration`: planned spoken time for the page;
- `talkTrack`: a complete, directly readable oral script, not an outline or speaking hints;
- `exampleLines`: examples, analogies, or mini-scenarios woven into the script where they improve clarity;
- `transition`: a conversational bridge to the next page.

Speaker notes should sound like a person presenting to the target audience. Write enough natural spoken content to fill each page's target duration at a normal pace: approximately 180-240 Chinese characters per minute for Chinese, or 120-150 words per minute for English; adapt for the target language and the user's requested pace. Use short sentences, natural transitions, and concrete examples where useful. For formal reporting, use measured spoken phrasing and explain the context, work completed, and results or current status as relevant. Avoid slogans, stiff corporate language, terse bullet-point notes, and mechanically reading every visible word on the slide.

Ask at the end: "已生成图片、HTML 播放器和逐页讲稿。是否有页面、HTML 播放效果或讲稿需要调整？"

## Revision handling

### Mandatory single-page revision loop

Use this loop for subsequent user requests, including small copy, layout, emphasis, example, data, or image corrections. Internal repairs that restore an image to its approved design before presentation follow step 6.

1. Identify the target page and clarify the requested outcome, required facts, constraints, and unchanged elements. Ask only for missing information.
2. Reuse the approved deck brief, content mode, LOGO decision, surrounding outline, and complete deck-wide style lock. Do not repeat visual-style confirmation unless the user explicitly requests a style change.
3. Rebuild that page's outline using the selected mode's fields. Reuse its final density unless the user changes it or the page's role changes. Revisit its layout and speaking time without changing other pages.
4. Rebuild that page's expanded content, labels, visual emphasis, and factual constraints using the same guide. Preserve required on-slide wording in formal reporting and revisit the logic and examples in McKinsey-style decks.
5. Present the consolidated revised page content to the user and ask: "这页修改后的逻辑、内容和视觉重点是否确认？确认后我会直接生成该页图片。"
6. After explicit content approval, update the page in the [saved plan and prompt set](image-2-prompts.md#resume-and-revise) using the original shared style. Keep the prompt internal.
7. Generate only the affected page image and preserve the other approved images. Apply the same post-generation checks before presenting the new image for review.
8. If the user requests another change to that page, restart this loop before generating again. Do not patch or regenerate the image directly from the latest feedback.
9. After the revised image is approved, regenerate the HTML and affected final speaker notes if those downstream artifacts already exist.

- Requirement edits, including a change of content mode, require revising the affected outline, expanded content, prompts, images, HTML, and final speaker notes.
- Outline edits require revising affected expanded content, prompts, images, HTML, and final speaker notes.
- Final speaker-note edits require revising prompts only if visible text, page logic, or visual emphasis changes.
- Style edits require revising all prompts, images, HTML, and final speaker notes unless the user limits the change to specific pages.
- Internal prompt edits require regenerating affected images, but prompts never require user approval.
- Image feedback should be applied through the mandatory single-page revision loop, followed by another explicit image review before HTML assembly and final speaker-note writing.
- HTML output must be regenerated after any final image change.

This skill stops at PPT-style images, playable HTML, and final speaker notes. Do not assemble a PPTX.
