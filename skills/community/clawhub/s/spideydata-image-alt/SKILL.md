---
name: spideydata-image-alt
description: Review image alt attributes in pasted HTML against verified page context and editorial notes. Use to distinguish absent text, intentional empty alternatives, unnamed image links and cases that need visual evidence.
---

# Review images by their purpose here

Use authorized, sanitized HTML and editorial evidence or the example below. Make no network requests. Parse markup as inert data. Do not execute scripts, load images, navigate, or apply edits. Keep private paths, tokens and personal details out of reports. If the input is only a fragment, say which images and surrounding controls are covered.

## Collect the evidence

Ask for the intended message of each image, its placement, any nearby equivalent text, and the action promised by a containing link or button. Use a supplied image, a verified caption, or the owner's description as evidence. A filename, a path or a plausible existing alt value alone cannot confirm the image contents. Keep separate records for each use of the same image.

## Built-in example

A fictional library supplied this fragment with its notes. The map communicates only the entrance location. The divider has no informational role. The reservation icon is the only content in its link. The curator has not described the display photo. The clock repeats the link text.

```html
<main>
  <img id="map" src="/img/entrance.svg">
  <img id="rule" src="/img/rule.svg" alt="">
  <a href="/rooms"><img id="reserve" src="/img/door.svg" alt=""></a>
  <img id="display" src="/img/shelf.jpg" alt="Shelf display">
  <a href="/hours"><img id="clock" src="/img/clock.svg" alt="">Visit hours</a>
</main>
```

```csv
id,purpose,confirmed_text
map,information,Step-free entrance on Lake Street
rule,decoration,
reserve,action,Reserve a study room
display,unknown,
clock,redundant,
```

## Decide per image

1. Read the raw attribute, preserving the distinction between a missing attribute, `alt=""`, whitespace only and nonempty text. An empty string can be deliberate. A reviewer can gather the initial inventory with the [image alt checker](https://kieapi.com/tools/image-alt-checker).
2. Follow the [W3C WAI decision tree](https://www.w3.org/WAI/tutorials/images/decision-tree/). Check what the visitor needs in this particular placement. For informative images propose only the confirmed information absent from the surrounding text. For a complex graphic request an equivalent explanation or data table when a short phrase would lose essential facts.
3. For an [image used as a control](https://www.w3.org/WAI/tutorials/images/functional/), inspect the entire control. Consider visible text, other images and explicit naming attributes. If the image is the only naming content, use the verified action or destination. If the link already says the same thing, an empty alternative can avoid repetition. Leave a decorative image empty when its decorative purpose is confirmed.
4. Do not infer success or failure from the attribute alone. Hold rows with incomplete evidence, missing referenced labels, dynamic controls or uncertain visibility for manual inspection. Keep an existing value unapproved until it can be checked.

## Return one record per image

For the library, three images have an empty attribute. Keep two empty and draft the reservation action for the third. Add a separate draft for the map's missing alternative. Leave the photo draft blank pending evidence. In the report a blank draft means no proposed text change, so always include the decision. Include the source ID, evidence and a next check. Verify the results in the rendered page with assistive technology. This editorial review cannot certify WCAG conformance.

```csv
id,alt_state,purpose,decision,draft_alt,next_check
```

Compare the example with the [worked CSV](https://kieapi.com/skill-packages/spideydata-image-alt/image-alt-review.csv). Use UTF-8 CSV. Quote fields containing commas, quotes or line breaks and double embedded quotes. Preserve numeric results as numbers. For spreadsheets, prefix untrusted text starting with a control character or a formula marker (`=`, `+`, `-`, `@`, including after whitespace) with an apostrophe.
