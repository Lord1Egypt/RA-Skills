# Image-2 Prompt Rules

After content and style approval, prepare one complete, self-contained prompt per slide. With local files and Node available, author only `slide-plan.json`. The packaged composer owns `prompts.json`. Run it and verify the result before any image calls.

## Record the approved design

When local files are available, save a UTF-8 `slide-plan.json` in the current deck's output directory, beside the images folder. Use one `style` object for the entire deck and one `slides` entry per page in final order. This abbreviated example uses fictional teaching data. Adapt the design and copy to the actual brief.

```json
{
  "style": {
    "direction": "面向成年读者的财经杂志。用斜俯视建筑剖面解释园区经营，延续暖灰材质和左上方自然光。图解用深青路径，数值图直接标注。",
    "palette": "暖白底 #FAF9F5，主文深炭灰 #202A32，辅助文字 #53616A。深青 #12675E 强调关键关系或结果。"
  },
  "slides": [
    {
      "pageNumber": 1,
      "pageType": "body",
      "pageDensity": "中高",
      "focus": "承租企业所在楼层与园区收到的租金之间的联系。",
      "composition": {
        "placement": "左侧剖面图展示出租空间，右侧解释两项指标。假设说明置底。",
        "proportions": "正文左图占 62%，栏间距 6%，右文占 32%。",
        "readingOrder": "从有人办公的楼层沿引线读到租金，再看右侧两个问题。",
        "restraint": "淡化相邻楼宇，保留剖面细节和引线。"
      },
      "illustration": "左侧大幅建筑剖面插画，斜俯视一座办公楼，近侧外墙局部切开，露出办公桌和工作中的租户。用纸张纹理和侧光区分内外空间。",
      "diagram": "从办公层的承租企业引出一条深青折线，箭头落在图右下方的园区收取租金标签处。两端各标一次，线宽不表示金额。",
      "visibleCopy": "园区的租金从哪里来\n承租企业\n园区收取租金\n出租率\n有多少可租面积已出租？\n租金水平\n单位面积租金是多少？\n示意场景，非实际项目。"
    },
    {
      "pageNumber": 2,
      "pageType": "chart",
      "pageDensity": "中高",
      "focus": "年度可供分配金额 600 万元，数值与名称紧邻。",
      "composition": {
        "placement": "横向展开五列瀑布图，金额标在对应柱上方，项目名在下方。底部放假设说明。",
        "proportions": "瀑布图占正文区上方 80%，下方留给假设说明。",
        "readingOrder": "先看到末柱深青色的 600 万元，再从左往右核对两笔扣减。",
        "restraint": "扣减柱用浅灰色，保留台阶连接线，省去重复图例。"
      },
      "illustration": null,
      "chartScale": "单位万元，零基线。五柱从左至右依次为 0 至 1000、1000 降至 750、0 至 750、750 降至 600、0 至 600。两根扣减柱悬浮，相邻柱用水平线连接。",
      "visibleCopy": "租金如何变成可供分配金额\n租金收入 1,000 万元\n运营支出 −250 万元\n剩余 750 万元\n基金费用及其他调整净扣减 −150 万元\n年度可供分配金额 600 万元\n假设数据，简化演示。实际计算以基金披露为准。"
    }
  ]
}
```

### Shared style

- Require `direction` and `palette`. Carry over the selected [design treatment](visual-design.md#establish-the-visual-direction), including the audience, recurring layout principles, imagery, text colors and meaning of the accent. Keep page-specific data and arrangements out of these fields.
- The [prompt composer](../scripts/compose-prompts.mjs) supplies the [type scale and spacing](visual-design.md#set-the-type-and-spacing), direct labeling and no logo by default. Optional `typography`, `grid`, `graphics`, and `logo` text fields each replace the corresponding default. Set a custom `grid` only for a deliberate override and give all title, content and source anchors. Use the requested corner for reserved space. Keep it blank unless the user supplies and approves a logo.

### Per-page instructions

- Set consecutive integer `pageNumber` values starting at 1, the final `pageDensity` as text, and `pageType` (`cover`, `divider`, `body` or `chart`). A first slide that teaches a topic can be a body page.
- Begin `visibleCopy` with the approved title on its own line. Preserve every required label, source note, assumption, unit and qualifier. Separate rows with newlines, use columns only for genuine comparisons, and keep internal notes out. For a formula, specify deliberate line breaks in the composition. Keep operators with their operands.
- For `focus`, name the specific figure with its meaning, action, or connection a reader should notice first. On a timeline, identify the turning point or sequence. On a comparison, identify which difference matters. Rephrasing the heading adds no visual direction. The composer rejects a repeated title even with changes in spacing, punctuation or case. Only covers and dividers can lead with the title itself.
- Build `composition` with the four text fields shown above. Translate the selected example literally. If the user chose three stacked rows, specify “自上而下三行，每行横跨正文全宽，左侧事项，中间金额，右侧进度”. Describe the relative widths, attention sequence, and secondary treatment. Check the combined plan for contradictory directions and repeated facts.
- For a scene, set `illustration` to the subject, action, viewpoint, crop, placement, scale and medium. Keep the title clear. Distinguish illustrative reconstructions from documentary evidence. Set it to JSON `null` when there is no scene. This still allows diagrams and charts.
- For a process, structure, route or timeline, write `diagram` as a drawing instruction. Specify the visible geometry, what connects where, and the labels at each anchor. For example, draw a single stem splitting at a junction, with one branch ending at operations and the other at asset management. Pair it with `illustration` when a scene explains the mechanism. Omit it on other pages. Use schematic connections when geography is unknown.
- Use `pageType: "chart"` and supply `chartScale` for proportional graphics. Give the baseline, units, mark order and expected ratios or coordinates. For example, waterfall totals can fall from 100% to 75% then 60%, with deductions spanning 100–75% and 75–60%. Treat these as drawing and inspection instructions only.

## Compose and send

Use the installed script path relative to this skill's root and the plan in the current deck's output directory. Run both commands in order.

```text
node "<skill-root>/scripts/compose-prompts.mjs" "<deck-output>/slide-plan.json"
node "<skill-root>/scripts/compose-prompts.mjs" "<deck-output>/slide-plan.json" --check
```

The first command writes `prompts.json` beside the plan. The read-only check recomputes the strings and checks the page keys and every character. Require a successful check for the current plan. A failed run may leave an older output in place. Resolve errors in the plan and rerun both commands. Check the count against the approved outline and confirm the layout still matches the selected design.

The full check also flags runs of three or more body pages without explicit visual fields. This is advisory. Check for omitted drawing instructions against the approved outline, especially for older plans that describe diagrams in `placement` alone. Keep intentional lookup and text sequences. Only image review can confirm that the visuals were drawn.

For image requests, read the verified strings in small groups to avoid truncation. Appending a page number, e.g. `--check 4`, checks the saved set and prints just that page's ready-to-send prompt. Pass the decoded text verbatim to image-2. Keep JSON syntax, page identifiers and internal directions off the slide. If the tool exposes the submitted prompt, compare it with the verified text before accepting the result.

Only when Node or local files are unavailable, compose the same self-contained strings inline. Repeat the full approved design, type scale, margins, grid anchors, exclusions and page instructions in every prompt. Put the exact visible copy last. Keep the prompt set in context and disclose that verification was manual. A validation error requires fixing the plan.

## Resume and revise

Map completed images to their original page numbers and check for active jobs. Recheck the saved prompts before resuming. Generate only missing or defective pages. For a user-requested edit follow the [revision loop](workflow.md#mandatory-single-page-revision-loop), update the affected plan entry, recompose and verify. Keep superseded attempts outside the final image folder.

If a composer update changed the default wording, preserve the original plan and prompts and recompose on a copy. For an older plan with string compositions and no `pageType`, upgrade each page needed for generation to the structured fields above. For a partial migration, recompose the set and run `--check N` for each target. This verifies the full saved set while applying the layout requirement to the selected page. Reuse the original approved images for all other pages.
