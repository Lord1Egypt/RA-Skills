---
name: sanzo-wada-colors
description: Picks color combinations from Sanzo Wada's Haishoku Sokan (1933-35), the book behind A Dictionary of Color Combinations. 436 combinations of 2 to 8 colors and 171 named colors, all measured from the original paper. Use it whenever a design needs colors, such as a website, app, landing page, brand, logo, slides, poster, illustration, chart or theme. Use it when the user gives a brand color and asks what goes with it, wants a palette for a mood, a season or a month, says the colors look generic or made by AI, needs text to stay readable, or mentions Sanzo Wada, Haishoku Sokan, Japanese color combinations or a combination by its number.
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - node
    homepage: https://www.wada1933.com
---

# Colors from Sanzo Wada's book

From 1933 to 1935 the painter Sanzo Wada edited *Haishoku Sōkan* (配色總鑑), hundreds of color combinations in chips of painted paper. The values here were measured from four original copies.

Every combination is a finished decision by a painter. Take one of them whole instead of inventing a palette.

## Find one

1. **See what is already fixed:** a brand color, CSS variables, a logo, the season, the mood, the number of colors. Take it from the project if you can. Ask only when nothing tells you.
2. **Run the script** from this skill's folder. It needs Node, no packages and no network.

   ```sh
   node scripts/pick.mjs --near "#0E7C66"               # what goes with a brand color
   node scripts/pick.mjs --mood calm,light --colors 3   # calm, bold, light, dark, warm, cool, earthy, playful
   node scripts/pick.mjs --family green --mood bold     # with a green in it
   node scripts/pick.mjs --month july                   # the book's own six cards for a month
   node scripts/pick.mjs --with lilac --text            # with a color from the book, readable without help
   node scripts/pick.mjs --show four-color-2            # one in full, with CSS
   ```

   A brand color wins over a mood. Add the mood to it, as in `--near "#0E7C66" --mood calm`, and take the calmest of its combinations. Add `--near` to `--show` as well, to get the CSS and every contrast with the brand color in place.

   Conditions can be combined, and `--help` lists them all. Put other moods into these words first: premium can be dark or calm, fresh is light and cool, autumn is warm and earthy.
3. **Choose for this job.** Read all the results and picture each one filling the screen. Take the one that fits what the product says, not simply the first. Run a mood again to see others. If the user wants a say, offer two or three that are really different, each with its colors and one sentence.

Without Node, open `https://www.wada1933.com/near/RRGGBB.md` with the six digits of the brand color for RRGGBB. It lists every combination that goes with it, and each opens with the brand color in place. Or search `references/combinations.csv` directly. One row is one combination: `id`, `modern_number`, `month`, `colors` (ids from `references/colors.csv`), `hexes`, `shares` in percent for the monthly cards, and `contrast`, the best contrast between two of its colors. The colors stand in the printed order: left to right for two and three, then top, left, right, bottom for four, and the large field first for the cards.

## Use it

- **Keep it whole.** Use its exact values, and don't add colors from another combination. If you need more colors, for a chart for example, take a combination that has more: the monthly cards go up to seven.
- **Let one color lead.** On the 72 monthly cards the main color fills 55 to 78 % of the strip, and every other color 7 to 16 %. So give the leading color a real field: the whole page, a full section, a cover. Small colored buttons on a white page waste the combination.
- **Check every text.** Normal text needs 4.5:1, large text and icons 3:1. With `--show` the script says what is readable on each color. Only 147 combinations have one among their own colors. For the others add White #F8F3E8 or Black #2C2726 from the same book, which is enough for 429 of the 436.
- **In a chart, keep neighbors apart.** Two colors of a combination can be equally dark, and then look the same to a color-blind reader. Put a much lighter or darker one between them, or a thin line, and write the names or values on the chart.
- **Let the colors meet.** They were made as flat pieces of paper laid edge to edge. A gradient between two of them makes colors nobody chose.
- **Make in-between tones from the set.** For a border, a hover state or a softer surface, mix two of its colors: `color-mix(in oklab, var(--diamine-green) 12%, #F8F3E8)`.
- **A brand color stays exactly as it is.** It takes the place of the closest paint, and its partners come from the book. The script does this for you. If it says "only the same family" or "not close", tell the user that the book has nothing really near their color.
- **Say what you used,** in one line with its link: "Four-color 2 from Sanzo Wada's *Haishoku Sōkan*, https://www.wada1933.com/combinations/four-color-2".

## Good to know

- `modern_number` is the number in the modern *A Dictionary of Color Combinations*. When somebody says "combination 148", run `--show 148`. 88 combinations here are not in that book, among them the monthly cards.
- Three English names stand for two colors each: Eugenia Red, Grayish Lavender and Pale King's Blue. Use the ids.
- The values are the paper as it looks today, about ninety years old. Don't call them the original colors of 1933-35. Expect an error of about 3 ΔE, and more in the strongest reds and greens.
- Every combination has a page with its original paper: https://www.wada1933.com/combinations/four-color-2, and the same address with `.md` at the end for plain text.
- For questions about the book, its editions or how it was measured, read `references/the-book.md`.
