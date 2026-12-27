# An editor that previews when unfocused and edits when focused

The document shows formatted until the user clicks into it, then becomes a plain `<textarea>` with the caret where they clicked, on the same screen line. Esc goes back, lined up with the caret.

## Parse in one place

The preview renders the backend parser's output (a `preview_script(body)` command), so it matches every other view exactly. Give every block its 0-based source `line`. Mark rendered elements with `data-b` (block index) and `data-t` (token index), and headings with `data-h`.

## Map clicks to text offsets (a pure, tested module)

- `lineStart(body, line)`, `lineOf(body, offset)`.
- `tokenOffsets(body, block)`: walk the block's source from its line start and find each token with `indexOf` from the previous match. Know the parser's tokenizing rules exactly, such as whether punctuation stays attached to a word; write the fixture from real parser output.
- `offsetForClick(body, block, token | null, charInToken)`: headings map to the title, code blocks to their first code line, the empty area to the end.
- `locate(body, blocks, offset) → { block, token }` for the reverse direction.
- Run them with `node --test` on the `.ts` file directly (Node 22 strips types; no enums).

## Switching

- Keep both views mounted (`hidden` on the textarea), so the textarea keeps its native undo history across switches.
- Click → `document.caretPositionFromPoint` (or `caretRangeFromPoint`) gives the node and offset; a `Range` from the token's start to that point gives the char offset inside the token. Ignore the click if a selection is being made or it hit a button or link.
- Enter edit with `flushSync(() => setMode("edit"))`, then `focus({ preventScroll: true })`, `setSelectionRange`, and set `scrollTop = caretTop(offset) - clickY` so the line stays under the mouse. `caretTop` uses a mirror div that copies the textarea's font, padding, width (`clientWidth`) and `white-space: pre-wrap`.
- Leave on blur only if `document.hasFocus()` (switching apps shouldn't flip the view), and on Esc. Remember the selection and the caret's y; after the preview re-parses the latest text, scroll it in a layout effect so the caret's block or token sits at that y. Hide the preview (opacity 0) while it's stale so it doesn't flash at the wrong scroll.
- Formatting buttons used in preview enter edit with the remembered selection first.
- Put the horizontal padding on the scroll container itself in both views. A percentage padding on an inner div resolves against a width without the scrollbar, and the two views end up a few pixels apart.
- A new document opens straight into edit with its starter line selected.

## A media editor's filmstrip: select without switching

For any editor with a strip of items beside one active item:

- A plain click in the strip makes the item active.
- Ctrl/⌘-click and Shift-click only change the selection; the active item stays the same.
- If modifier clicks also switch the active item, "Copy edits to selected" copies from whichever photo was clicked last. The copy then goes the wrong way and overwrites the edit the user meant to copy.
- The grid can keep "click moves the cursor" behaviour, because nothing in the grid reads the active item as a source.
