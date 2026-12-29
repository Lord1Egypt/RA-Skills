---
name: md-to-twitter
version: 1.0.4
category: docs
description: Export Markdown for X Articles with bold numbered sections. Copy and verify the rendered article by default on Wayland. Use --text for plain text.
---

# Export Markdown for X

## Browser-copy HTML (default)

Unless the user requests files only, include `--clip` on Wayland. Run the converter from the article repository root.

Set `SKILL_DIR` to the absolute directory that contains this `SKILL.md`. Replace `docs/story.md` with the requested article path.

If the terminal is interactive, run:

```sh
uv run "$SKILL_DIR/scripts/md2twitter.py" docs/story.md --clip
```

Keep unnumbered `##` section headings as `<h2>` in the HTML export. Numbered `##` headings render as standalone bold paragraphs. The title stays outside the body. The converter never posts.

If the session has no interactive terminal, open Kitty on the same desktop:

```sh
kitty --detach --directory "$PWD" uv run "$SKILL_DIR/scripts/md2twitter.py" docs/story.md --clip
```

Chromium copies the rendered article automatically. The converter checks both HTML and plain text with `wl-paste`, including the bold text in the HTML.

After a detached launch, verify both clipboard formats with `wl-paste` before reporting success. Compare the visible text with the exported body. Check the HTML for matching bold text and links. Never print clipboard contents. If verification fails, report the failure and give the manual copy steps.

1. When the terminal reports `Verified HTML and plain text`, switch directly to the X Article editor.
2. Paste into the article body with `Ctrl+V`.
3. After pasting, return to the terminal.
4. Press `Enter` to close Chromium.

## Manual copy (fallback)

For manual copy, use the existing HTML export. If you need to generate it, omit `--clip`.

1. Open the printed `file:///` address in a browser.
2. Click inside the rendered page.
3. Press `Ctrl+A`.
4. Press `Ctrl+C`.
5. Paste into the X Article body with `Ctrl+V`.

If X shows literal HTML tags, copy the rendered page again. Copying the HTML source directly to the clipboard did not preserve formatting in the editor.

## Finish the article in X

1. Enter the article title in X's title field.
2. Upload each image at its placeholder.
3. Delete the placeholder after insertion.

## Plain text (optional)

Run the converter with the path to the Markdown article:

```sh
uv run .opencode/skills/md-to-twitter/scripts/md2twitter.py docs/story.md --text --clip
```

For `docs/story.md`, the output is `exports/story-twitter.txt`. The converter writes one file regardless of length. It never posts. On Wayland, `--clip` also copies the file as `text/plain`.

Paste into the X editor with `Ctrl+V`. For an X Article, move the first line into the title field. Use the image reminders at the end to identify the files for manual upload. Delete the reminders after assembly.

Numbered Markdown section headings appear as `【一、宝玉又悟了】` or `【1. Introduction】`. The brackets remain visible after paste. The article title and unnumbered headings keep their text. Links include the URL. Quotes start with `>`. Code blocks keep their line breaks.

## Export files and options

| Rich export file | Purpose |
| --- | --- |
| `<stem>-twitter-article.html` | Body with headings, emphasis, lists, and media placeholders |
| `<stem>-twitter-article-instructions.md` | Title and assembly instructions |
| `<stem>-twitter-article.json` | Ordered asset manifest |
| `<stem>-twitter-article-assets/` | Code files and optional table screenshots |

| Option | Effect |
| --- | --- |
| `--article` | Select the default HTML format explicitly |
| `--clip` | Copy the rendered HTML through Chromium on Wayland |
| `--text --clip` | Copy the plain-text export as `text/plain` |
| `--out PATH` | Choose an `.html` output path or, with `--text`, a `.txt` path |
| `--article --tables list` | Convert each table row to a bullet (HTML default) |
| `--article --tables image` | Save each table as a PNG for manual upload |
| `--article --article-code fenced` | Include visible code fences (HTML default) |
| `--article --article-code native` | Create placeholders and code files for manual insertion |

## Verify the paste

For clipboard checks, compare the `<h2>` count and heading text with the export. Allow attributes that Chromium adds to the tags. X controls the displayed font size.

Check the numbered headings in the X editor. For rich HTML, compare each media placeholder with the asset manifest. Preview the assembled article before publication.
