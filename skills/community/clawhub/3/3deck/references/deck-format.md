# The flat deck

The 3D version is built from the **flat deck**: an ordinary HTML file in any style, as long as it follows these rules.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Talk title</title>
  <style>/* the deck's own styles */</style>
</head>
<body>
<div id="stage">
  <section class="slide cover" data-name="Cover">…</section>
  <section class="slide" data-chapter="Why">…</section>
  <section class="slide" data-chapter="Why">… <div data-step="1">…</div> …</section>
  <section class="slide" data-chapter="How">…</section>
  <section class="slide end" data-name="Thanks">…</section>
</div>
</body>
</html>
```

## Rules

| Rule | Notes |
| --- | --- |
| One `<div id="stage">` | The canvas is 1280×720; the runtime scales it to the window |
| One top-level `<section class="slide">` per slide | Only direct children of `#stage` count |
| `cover` on the cover, `end` on the closing slide | They belong to no chapter; the camera gives them their own wide shots |
| `data-chapter="name"` on every content slide | A chapter's slides must be consecutive. The name shows on the zone rail, in the contents and on the scene's signs |
| `data-step="n"` for builds | Appears on the n-th press of →; can be nested anywhere. Only the order counts: steps 1, 3, 4 play as three presses, never a press that shows nothing |
| Optional `data-name` | The name in the contents; defaults to the first `h1` or `h2` |
| Optional `img[data-zoom]` | Click to enlarge |
| Optional `data-on="<surface>"` | Puts this element on a named surface in the 3D scene (a painting, a book, a monitor, a nameplate): the page is *about* that object and the object displays the words. Structural only, like `data-chapter`; the words are untouched. See below |
| Optional `data-skin="paper\|board\|screen\|plaque"` | With `data-on`: how the content looks on the surface. Default follows the surface kind (frame → paper sheet; book, paper → page ink; board; screen; plaque, sign). The ink (light or dark) follows the surface's own colour automatically |
| Optional `data-at="<point>"` | Pins this element beside a point on an object in the 3D scene, with a leader line: the words *describe* that object (a drain grate, a downpipe, a bee). See below |
| Optional `data-side="left\|right\|up\|down"` | With `data-at`: the side of the point the label prefers. It moves to another side only when that one would cover the title or another label. Default: chosen automatically |
| Optional `table[data-chart="bar\|line\|share"]` | Draws the table as a chart that grows with the slide's steps. The table stays the source and the text. See below |
| Optional `data-cue="name:value"` | Lets this element drive the scene while it shows: the rain gets heavier, a route lights up, a beacon marks an object. See below |
| Optional `data-fit="box"` | With `data-on`: keep the element's declared width and height instead of fitting the content to the surface |
| No navigation script of its own | Keys, touch, contents and URL position belong to the 3deck runtime |
| Local images by relative path | The build inlines them as data URIs |
| `<html lang>` set | The runtime's buttons, contents and messages follow it: `zh…` gets Chinese, anything else English. A talk in two languages is two flat decks, each with its own `<html lang>`, and one variant per language with its own `source` |

The runtime gives each slide's top-level blocks a staggered rise-in entrance. There is no need to write one.

## Content that belongs to the scene: `data-on` and `data-at`

Every page can put its words on the thing it talks about, and the camera then looks at that thing. There are two ways; pick by one rule. A page with no such thing floats, or leans back with `data-lean` (below).

- **`data-on` (a surface)**: when the object would really *display* these words: a book page, a notice, a monitor, a whiteboard, a nameplate, a painting's label. The text sits on the object.
  A surface can also lie flat: words printed on the floor or the ground (a space's `floor`) are read standing at their foot, looking down at about 50 degrees; the fit counts the angle.
- **`data-at` (a callout)**: when the words *describe* the object and it has no flat face to carry them: a drain grate, a downpipe, a kerb inlet, a bee on a flower, one module on a tower. The text sits beside it with a thin leader line to the object.

Both stay real text: selectable, crisp and counted by the text check. In the flat deck, or without WebGL, the element is the card you wrote.

### `data-on`

```html
<section class="slide" data-chapter="Gallery">
  <div data-on="painting">
    <h2>The Harvest, 1902</h2><p>Oil on canvas.</p>
  </div>
</section>
```

The rule for authors: **wrap the slide's title and content in the `data-on` element.** The camera flies to face the named surface and the content rides on it: small and angled at first, then flat and large.

- Put `data-on` on a direct child of the `<section>`, wrapping the title and the content. Leave the slide's footer line (`.foot`) outside it. Nothing else is needed: no width, no height. A card grid or a list goes inside as it is.
- One page per carrier: two pages cannot share a name (`build.mjs` stops). Give the room or the scene a carrier for each page.
- The engine fits the *content*, not the box: it reflows the element to the surface's aspect (it picks the width) and maps the real extent of the content, build steps included so nothing jumps, onto the surface as large as it fits, centred. Text is never stretched and never scaled past twice its authored size. A panel's own width (`style="width:720px"`) gives way on a surface when the words would otherwise sit as a strip across the face. Authors who really want their own box write `data-fit="box"`. Match the page to its carrier: a title and two short lines belong on a sign, a poster or a plaque, not on a big whiteboard (`verify carrier` fails words that reach down less than half the face).
- The ink follows the surface: a pale face gets dark ink, a dark face gets light ink. The glass panel (background, blur, border, shadow) is removed from the element and from nested blurred panels. Layout inside the element stays as written.
- A book has two pages. `data-on="book"` means the whole spread: the content flows from the left page to the right page, as columns, and a paragraph is never split across the gutter. A short page (a title and a few lines) gets its title on the left page and the words on the right, when that reads larger. `data-on="book.R"` is the right page alone; if its text would come out too small the engine moves it to the spread by itself.
- The element is shown only while the surface faces the camera and is large enough on screen. A surface with a `reveal` (a book cover) shows it once the cover is open.
- A carrier's page reads at its own size, not at the sheet's: judge it on a full-size screenshot or by verify `read`. Make a board wider (`w`) only when `read` or the engine's warning says the text is too small.
- Keep the text short. The engine warns on the console (`[3deck] … px on a 720 px high screen`) when the smallest text would come out under 14 px at 720p once settled. `__3deckAnchor.items()` lists that size as `minPx` for every element.
- `data-step` works on the anchored element and on anything inside it. A `data-on` name the scene did not register stays a flat card; verify `place` fails it and names the slide.

### `data-at`

```html
<section class="slide" data-chapter="Route">
  <div data-at="inlet" data-step="1"><b>1 · Kerb inlet</b> Takes the first flush.</div>
  <div data-at="grate" data-step="2"><b>2 · Drain grate</b> Catches leaves and grit.</div>
</section>
```

- Put `data-at` on a short label or a small card, one element per object. A row of cards (`<div class="cols"><div class="card" data-at>`) or a list (`<ul><li data-at>`) may stay as it is: the flat deck keeps its layout, and in 3D the engine lifts each callout out of the row, in order, and hides the empty row. That works only when the row has no words of its own: drop arrows between the cards and keep a heading outside the row; the leader lines show which object each one is about. Keep it short: a title and a line or two. A step row (number, text, a note on the right) works too: when it would not fit on one line in the label, the engine lays it out as a block, the text across the full width and the note under it. A callout in a row with words of its own, one inside another callout, and a name the scene did not register all fail verify `place`.
- One thing may carry a page on one slide (`data-on`) and be pointed at from another (`data-at`): a notice board that holds the plan on slide 3 can be "who owns the land" on slide 2.
- The camera frames all the slide's points with room for the labels, below the slide's title: a two-line title makes the camera stand back a little. A slide with both `data-on` and `data-at` frames the surface and widens until the pins are in view.
- Each label is placed beside its point, clear of the screen edges, the slide's title and the other callouts on the slide (with a small margin); when the spot right beside the point is taken it slides along the object, with a longer leader line. When the labels cannot all find a clear spot in order, the engine tries other orders (an earlier label taking another side to make room) and keeps the layout that overlaps least. The leader line is thin (the look's accent colour) ending in a ring on the object. `data-side` names the preferred side; the label leaves it only when it would cover something there. A label with an inline `width` keeps that width; others are at most 300 px wide, widened up to 440 px when they would be taller than 150 px.
- With `data-step` the callouts appear in order, each line drawing in as its text appears. A callout hides when its point is behind the camera or off screen.
- With no styling the label is a compact dark glass chip, at most 300 px wide; a label that would fold taller than about 150 px (a name column beside the text, a long sentence) is widened, up to 440 px, so it reads as a short block. Any style you give the element wins, a width included.

### `data-lean`

```html
<section class="slide cover" data-lean>
  <h1>Ten years of the river path</h1>
  <p class="lead">How a towpath nobody used became the way half the town walks to work.</p>
</section>
```

Words that lie back and run away from the eye, like an opening crawl. Use it on the cover, the end, and pages with no carrier: an opening, a story, the background, a closing line. It needs nothing else.

- On the `<section>` it leans everything on the slide but the footer; on one top-level block it leans that block.
- The words tilt back about their last line, so the foot stays where it was written and the rest recedes toward a point above their own middle. They keep their place on the slide (the scene's subject stays clear) and their alignment.
- On arrival the block slides up along the tilted plane and stops. It never keeps scrolling: people read at their own pace. With motion off it simply appears.
- The engine picks the tilt: up to 40 degrees, less when the line farthest away would read under 14 px at 720p (a line already set smaller keeps five sixths of its size). A long block therefore leans less. Keep it to a few lines; verify `read` fails a block that cannot lean far enough to show and still read.
- Words only: a block with a panel behind it (a `.glass` card, any background or backdrop blur) stays upright, because a tilted card reads as a skewed shape, not as words lying back. On a bright scene, where the cover's words need a panel, leave `data-lean` off.
- Only with the runtime (`html.d3`): the flat deck stays as written.

## Charts and linkage: `data-chart` and `data-cue`

A page can do what a picture of a slide cannot: a chart that grows as the speaker talks, and words that change the world behind them. Both stay plain HTML in the flat deck.

### `data-chart`

```html
<div class="glass chart" style="width:600px">
  <table data-chart="bar">
    <thead><tr><th>Time</th><th>Rain (mm per hour)</th></tr></thead>
    <tbody>
      <tr><td>18:00</td><td>4</td></tr>
      <tr data-step="1"><td>19:00</td><td>12</td></tr>
      <tr data-step="2"><td>20:00</td><td>38</td></tr>
    </tbody>
  </table>
  <p class="src">An example forecast for one evening</p>
</div>
```

- The header row names what the rows are and each series (with its unit). Each body row is a category (first cell, as written) and its values. The number drawn is the first number in the cell (`38 mm` → 38, `1,200` → 1200); the cell's own text is what the chart prints beside the mark, so every word on screen is the author's.
- `bar`: a bar per row and series. `line`: a line per series across the rows. `share`: a ring with one arc per row (the first value column), the category and value listed beside it. Values are 0 or more.
- A row with `data-step` appears with that step: its bar rises, its stretch of line draws, its arc sweeps. The latest revealed row is the one being talked about: its mark is bright, the others step back (their words stay readable).
- Colours follow the look: `--d3-c0` … `--d3-c5` (accent, accent2, dim and paler tints of each). `data-color` on a row (share) or a header cell (bar, line) sets one mark's colour; use it when a colour means something (sun yellow, sea blue).
- `data-h` on the table sets the chart's height in px; the width is its container's. Put the table in a panel with a width, on a page of its own or beside one short card.
- Write numbers you can stand behind. Illustrative numbers say so on the slide (`An example forecast for one evening`).
- In the flat deck and without the runtime it is the table you wrote. In 3D the table stays in the page for screen readers and the text check; the chart beside it is drawn by the engine. A table it cannot read (a cell with no number, a negative value) keeps showing as a table and verify `link` names it.

### `data-cue`

```html
<ol class="steps glass" data-at="inlet" data-step="1" data-cue="route:2">…</ol>
<tr data-step="2" data-cue="storm:1"><td>20:00</td><td>38</td></tr>
<tr data-step="1" data-cue="panels"><td>Sun</td><td>30%</td></tr>
```

- `data-cue="name"` or `"name:value"` (value 1 when left out; several separated by spaces) on any element of a slide, the `<section>` included. While the element shows, the scene follows: a cue element with a `data-step` takes over when its step is pressed.
- The scene owns the names. Each scene lists its cues in its file header (rain: `route` 0–4, `storm` −1…1; toon: `solar` 0–2). A cue moves smoothly to its new value and back to 0 when the page leaves; with motion off it changes at once.
- Any point of the scene (the names `data-at` takes) also works as a cue: the engine lights a beacon on that object (a halo and a ring in the accent colour), and the camera frames every point named this way like a callout's pin, on the side of the slide its own blocks leave free. Use it to tie a chart row or a list item to the thing it is about.
- Changes on the slide's own entrance wait until the camera has arrived. Cue only what the words are saying at that moment: one cue per element, matching the text (the 20:00 bar drives the downpour, not the 18:00 one).
- A name the scene does not know fails verify `link`.
- The audience can point at what is linked. Hovering an element with a `data-cue`, or a chart's row, focuses it: its cues take its values, the slide's other cue names go to 0 (a cue on an element around it, the `<section>` say, keeps its value), a chart row becomes the current row, and the slide's other linked elements step back. Hovering the scene near the element's point does the same (its `data-at` point, else the first of its cue names that is a point), so the room answers the words and the words answer the room. A click pins the focus; a click on nothing, a page turn or a step lets it go; on touch a tap pins. Only what already shows on the slide takes part, so the talk's own order is never undone. Nothing to write for it: a cue that suits its words suits the pointer too. verify `focus` points at each one with a real mouse.

## Keep the text readable over a 3D world

The scene replaces whatever background the flat deck had, so:
- Put body text in dark translucent panels, e.g. `background: rgba(6,12,20,.62)` with `backdrop-filter: blur(10px)`. The scene behind a panel is softened, so text and lines don't fight.
- Give large cover and end titles without a panel a `text-shadow`.
- Keep body text on the left and in the middle; leave the right to the scene's subject.

`assets/deck-starter.html` is a starting style that follows these rules.

## Importing another HTML deck

The goal is to change the structure and not one word:
1. Wrap each slide in `<section class="slide">` inside `<div id="stage">`.
2. Add `cover`, `end` and `data-chapter`. Prefer chapter names the original already uses in its footers or contents.
3. Remove the original navigation scripts and key handlers. Keep its styles.
4. Content that a script generated (e.g. counting numbers) becomes static text, or tell the user it will differ.
5. Check the text:

```bash
node scripts/outline.mjs original.html --diff flat.html
```

It must print `same text`. If not, look at each difference: removed navigation text ("Previous", "1/20") is fine; changed body text must be fixed.
