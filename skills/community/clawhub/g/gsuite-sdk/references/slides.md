# Slides

`Slides(auth)` from `gsuite_slides`. Enable the **Google Slides API** in the
Cloud project; the default login already covers it (its Drive scope includes
Slides).

## CLI

```bash
gsuite slides create "Quarterly report" -o json            # prints id and url
gsuite slides add-slide PRESENTATION_ID --layout TITLE --title "Quarterly report" --body "Q3"
gsuite slides add-slide PRESENTATION_ID --title "Highlights" --body "Revenue up\nCosts down" --notes "Open with the numbers"
gsuite slides get PRESENTATION_ID -o json                  # slides: id, title, text, notes
gsuite slides notes PRESENTATION_ID SLIDE_ID "New speaker notes"
gsuite slides from-template TEMPLATE_ID "Report - Example Corp" -r "{{client}}=Example Corp" -i "{{logo}}=https://example.com/logo.png"
gsuite slides export PRESENTATION_ID --format pptx --out ./report.pptx
gsuite slides thumbnail PRESENTATION_ID SLIDE_ID --size LARGE   # PNG URL, valid ~30 minutes
```

`--layout` takes a predefined layout: `TITLE` (cover: title + subtitle),
`TITLE_AND_BODY` (default), `TITLE_ONLY`, `SECTION_HEADER`, `MAIN_POINT`,
`BIG_NUMBER`, `BLANK`... On `TITLE`, `--body` is the subtitle.

## Python SDK

Edits go through a batch: everything in the `with` block is sent as one
request when it ends, and Google applies it all or nothing. Methods that
create something return its ID right away.

```python
from gsuite_core import GoogleAuth
from gsuite_slides import Box, Slides, TextStyle

auth = GoogleAuth()
slides = Slides(auth)

deck = slides.create("Quarterly report")
with slides.batch(deck.id) as b:
    b.add_slide("TITLE", title="Quarterly report", body="Q3")
    s = b.add_slide("TITLE_AND_BODY", title="Highlights")
    b.add_text(s, "Revenue up\nCosts down", Box(40, 110, 400, 200),
               style=TextStyle(font_size=20, color="#202124"), bullets=True)
    b.add_table(s, [["Region", "Sales"], ["North", "120"]], Box(460, 110, 220, 80),
                header_style=TextStyle(bold=True))
    b.add_image(s, "https://example.com/chart.png", Box(460, 220, 220, 150))
    b.set_background(s, color="#f8f9fa")
print(deck.url)

deck = slides.get(deck.id)                  # None if it doesn't exist
for slide in deck.slides:
    print(slide.index, slide.id, slide.text, slide.notes)

slides.set_speaker_notes(deck.id, deck.slides[0].id, "Open with the numbers")
pdf = slides.export(deck.id, "pdf")        # or "pptx", "odp", "txt"
```

`Box(x, y, width, height)` is in points from the top-left corner; a 16:9
page is 720 x 405. Images must be **public** URLs (PNG, JPEG or GIF, under
50 MB): Slides downloads them itself.

Templates: put `{{markers}}` in a presentation, then copy and fill it.
`images` replaces every shape containing the marker with the image.

```python
report = slides.copy_from_template(
    "TEMPLATE_ID",
    "Report - Example Corp",
    replacements={"{{client}}": "Example Corp", "{{period}}": "2026-Q3"},
    images={"{{logo}}": "https://example.com/logo.png"},
)
```

Charts: create one with Sheets (`ws.add_chart(...)` returns its ID), then
`b.add_chart(slide_id, spreadsheet.id, chart_id, Box(...))`; refresh a linked
chart later with `b.refresh_chart(chart_object_id)`.

Other batch methods: `set_text` (replace the text of an existing shape),
`add_shape`, `duplicate`, `move_slides`, `skip_slide`, `delete`,
`replace_text`, `replace_shapes_with_image`, `set_alt_text`, and `add` for raw
Slides API requests. `slides.batch(deck.id, required_revision_id=deck.revision_id)`
fails instead of overwriting someone else's concurrent edits.
