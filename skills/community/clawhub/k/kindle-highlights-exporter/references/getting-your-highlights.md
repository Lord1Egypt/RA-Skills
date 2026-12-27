# Getting your highlights out, and putting them somewhere

## From a Kindle e-reader (any model)

1. Connect the Kindle to a computer with its USB cable. It shows up as a drive called "Kindle".
2. Open the `documents` folder and copy `My Clippings.txt` to your computer.
3. Every highlight, note and bookmark ever made on that Kindle is in this one file, including books you have
   since deleted and documents you sent to the Kindle yourself.

Kindles that sync over Wi-Fi don't put highlights from the phone or tablet app into this file; use the app export
below for those.

## From the Kindle app (phone, tablet, Mac, PC)

1. Open the book, then the notebook (the page-with-lines icon).
2. Choose Export notes (or Share, then Export notebook) and pick "None" or "APA" for citation style.
3. The app emails or saves an HTML file. Give that file to the skill as it is.

The app export works one book at a time, keeps highlight colours, and still has highlights from books that hit the
publisher's clipping limit. It has no dates.

## Where each output goes

| Output | Use it for | How |
|---|---|---|
| `books/*.md` | Obsidian, Logseq, any Markdown notes app | Copy the `books` folder into the vault. Frontmatter gives title, author, highlight count and last date for Dataview queries. |
| `all-highlights.md` | Reading or printing everything at once, Word | Open in any editor; Word and Google Docs import Markdown via a converter or paste. |
| `highlights.csv` | Notion, Readwise, Excel, Google Sheets | Notion: Import, CSV, makes a database with one row per highlight. Readwise: Import, CSV (the columns are already in Readwise's order). |
| `highlights.json` | Scripts and other apps | One object per book with its entries. |

## Common questions

- **Duplicates.** If you extend a highlight, the Kindle saves both versions. The skill keeps the longer, newer one.
- **"You have reached the clipping limit"** in place of text: publishers cap clipping at around 10% of a book. Those
  highlights still exist in the Kindle app; export the notebook from there.
- **Wrong or missing author.** The author comes from the book's own metadata; sideloaded files often have none.
