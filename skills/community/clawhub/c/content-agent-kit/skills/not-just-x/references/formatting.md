# Formatting, typography and layout

Formatting is part of voice. A clean sentence in 10px grey text on a 120-character line still reads like slop, and a CV with four fonts reads as noise. Match the type to the medium, keep the facts, and let structure do the work.

Run `node scripts/format.mjs styles.css` or `file.html` to check CSS and HTML for font piles, tiny text, tight line height, overly wide measure and cramped page margins.

## Quick numbers

| Element | Screen | Print / document |
|---|---|---|
| Body text | 16px (1rem), never below 14px | 10.5 to 12pt, never below 9.5pt for body |
| Secondary text | 13 to 14px | 9 to 10pt |
| Captions and footnotes | 12 to 13px, high contrast | 8.5 to 9.5pt |
| Heading scale | One h1 plus 2 to 3 steps, not five near-sizes | Same, with 14 to 20pt for h2 and clear spacing |
| Line height | 1.45 to 1.6 for body, 1.15 to 1.3 for headings | 1.2 to 1.35 for body |
| Line length | 45 to 75 characters (60ch to 75ch, about 640 to 760px) | 60 to 80 characters |
| Side margins | 16 to 20px phones, 24 to 40px desktop | 15 to 25mm (0.6 to 1in) |
| Font families | One text family plus optional display and mono (2 to 3 total) | Two families at most |
| Paragraphs | Space between blocks; no first-line indent on screen | Small space or a 4 to 6mm indent, not both |

## What reads as machine formatting

- **Font pile.** Four or five families because each section wanted a mood. Pick one text family and one display family; add one monospace for code and numbers.
- **Micro text.** 10px labels, 12px body on desktop, 8pt body in print, grey text at 2.5:1 contrast.
- **Wall of text.** No paragraph breaks, edges touching the screen, a 1000px column on a wide monitor, or a centered paragraph of 12 lines.
- **Everything centered or everything bold.** Center only short display lines and CTAs; bold only the few words that carry the point. Use 400 and 600 weights instead of 700 everywhere.
- **Fake polish.** Default gradient hero, three icon cards with equal length blurbs, nested boxes, a giant empty banner above the actual answer. Remove framing before adding decoration.
- **Tiny print traps.** `@page { margin: 0 }`, 0.3in margins that clip on office printers, no page numbers, tables without repeated headers.
- **All caps or letter-spaced lowercase long text.** Reserve caps for short labels and use a little tracking only on caps.
- **Justified text on the web.** Rivers of white space appear because browsers have no hyphenation. Use left alignment for screen text.
- **Number columns.** Use tabular figures (`font-variant-numeric: tabular-nums`) and right-align numbers in tables; left-align text.

## Keeping a person's voice in the layout

- Match the format to the person or brand, not to a template trend. A plain one-column page with good margins feels more human than a decorated grid with lorem structure.
- Keep the writer's own headings, lists, short paragraphs, jokes and sign-offs. Do not convert casual bullets into a corporate 3x3 icon grid.
- Use white space to separate ideas, not to make the page look "premium".
- Keep one visual hierarchy per page. If the headline, subtitle, badge, card, quote and footer all shout, none reads.
- Shorten before you decorate. Cut filler blocks first, then pick type scale and margins.

## Per medium

| Domain | Sub-mediums | Font | Size and spacing |
|---|---|---|---|
| content | caption, email, long-form, ads, script | Body family; mono only for code or prices in tables | Caption 15 to 17px and short lines; email 15 to 17px with 1.5 line height and 32 to 48px side padding; long-form 17 to 20px, 65ch measure, 1.6 line height; script use 12pt monospace or a clean 12pt sans with scene cues on their own line; ads follow the platform's safe text area, no micro legal text under 12px |
| product | landing, listing, pricing-support, seo | One display + one text family; mono for code, keys and prices where aligned | Landing hero headline clamps 32 to 56px, body 16 to 18px, container max 72rem, section gap 48 to 96px; listing title 18 to 24px, price 20 to 28px with tabular numbers, body 15 to 16px; pricing cards align features on one grid, 14 to 16px, no 10px footnotes; SEO titles and meta descriptions are plain text written to survive search-result truncation |
| career | cv, cover-letter, profile, reviews | CV: one text family plus optional one heading family; cover letter: one family; profile and reviews follow the platform but keep body 15 to 16px | CV body 10 to 11pt, margins 15 to 20mm, dates right-aligned on one line, no text below 9pt; cover letter 11 to 12pt, 1.15 to 1.3 line height, 20 to 25mm margins, no more than one page unless asked; profile 16px body; reviews 14 to 16px with readable line breaks |
| academic | abstract, paper, citations-stats | One serif for body and one sans for headings if the venue allows; mono for code | Paper body 10 to 12pt, 1.15 to 1.3 line height depending on the venue template, margins 20 to 25mm, tables and figures numbered and called out in text; abstract and stats match body size, not 8pt; citations consistent style from first line to last |
| code | comments, commits-pr, readme-docs, errors-logs | Mono for code, commands and identifiers; text family for prose | Code blocks 12 to 14px with 1.4 to 1.5 line height and horizontal scroll rather than wrapping; README body 16px, headings spaced clearly; error messages 14 to 16px with the error code in mono; logs keep timestamps aligned with tabular numbers |
| ux | errors, microcopy, notifications-a11y, alt-text | System UI stack or the product's text family | Body and inputs at least 16px on mobile, 14 to 15px minimum on dense desktop; labels 13 to 14px; touch targets at least 44px; contrast at least 4.5:1 for text; error text near the field, not at 11px at the bottom |
| docs | readme-api, runbook-adr, changelog-release, guide | One text family plus mono for code | Body 16px, 60 to 75ch measure, 16 to 24px paragraph gap; code 13 to 14px; callouts and steps spaced by one rhythm; changelog dates and versions aligned in mono or tabular figures |
| prompt | system, tools, rag-structured, image-prompts | Plain text or mono for literal templates | Prompt text stays plain text, 12 to 14pt or the editor default, with clear separators and short sections; do not cram instructions into walls; keep variable placeholders visually distinct ({{variable}} or [slot]) |
| data | dashboard, charts, metrics-dictionary | Text family plus mono or tabular figures for numbers | KPI numbers large (28 to 40px) with labels 13 to 14px; chart ticks and legends at least 12px, axis labels 13 to 14px; tables 13 to 14px with aligned numeric columns; metrics definitions 15 to 16px with 65ch measure |
| education | feedback, rubric-lesson, quiz | One readable text family; mono for code and formulas if needed | Feedback 15 to 16px with short paragraphs; rubrics use a clean table, 14 to 15px, criteria columns aligned; quiz questions 16 to 18px with options 15 to 16px and clear spacing between items |
| formal | letters, notices, policy-sop, speech, slides | One serif or clean sans for the whole document | Letters and notices 11 to 12pt, 20 to 25mm margins, dates and references aligned consistently; policy/SOP 10.5 to 11.5pt with numbered clauses and space before headings; speech 12 to 14pt large-print with 1.5 line height for reading aloud; slides 28 to 40pt titles and 18 to 24pt body, one idea per slide, nothing below 14pt |

## Handover checks

1. Count the font families. Three or fewer? If more, justify each or remove.
2. Are body text and its line height readable at arm's length on a phone and in print?
3. Is the reading column 45 to 75 characters with real side margins?
4. Do headings, labels and captions form a short scale instead of five near-identical sizes?
5. Does the layout keep the writer's structure and register instead of forcing a template?
6. Are numbers and tables aligned and legible, not shrunk to fit?
7. Check the page with the format guard: `node scripts/format.mjs <file.css|file.html>`.
