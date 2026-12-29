---
name: bookmarks-merger-cleaner
description: Merge and clean browser bookmarks from Chrome, Edge, Firefox and Safari. Removes duplicate links and empty folders and writes one HTML file any browser can import.
summary: "Merge bookmarks from Chrome, Edge, Firefox and Safari into one clean file: duplicate links, tracking tags and empty folders removed, ready to import into any browser."
version: "1.0.1"
license: MIT
tags: ["productivity", "personal", "browser", "data", "cleanup", "file-conversion"]
keywords: ["merge bookmarks", "remove duplicate bookmarks", "import bookmarks", "chrome bookmarks", "firefox bookmarks", "safari bookmarks", "edge favorites", "bookmarks html", "switch browser", "clean bookmarks"]
use_cases:
  - "Merge my Chrome and Firefox bookmarks into one file"
  - "Remove duplicate bookmarks after importing twice"
  - "Move bookmarks from Safari to Chrome or Edge"
  - "Combine bookmarks from my old laptop and new laptop"
  - "Turn my bookmarks into a spreadsheet I can sort"
---

# Bookmarks merger and cleaner

Combines bookmark exports from several browsers or computers into one tidy set, then writes a standard bookmarks
HTML file that Chrome, Edge, Firefox, Safari, Brave, Opera and Vivaldi all import. Runs offline with the standard
library; the input files are never changed.

- **Reads**: the bookmarks HTML every browser exports, Chrome and Edge's `Bookmarks` file (from the profile folder),
  Firefox `.json` backups, Safari's `Bookmarks.plist`, and a CSV with `url,title,folder` columns.
- **Cleans**: one link per page (http vs https, `www.`, a trailing slash, an accented domain and its `xn--` form,
  and tracking tags like `utm_source`, `fbclid`, `gclid`, `gbraid`, `msclkid`, `mc_eid` and `_ga` don't make a new
  page); bookmarklets (`javascript:`), `data:` and `file:` links are kept exactly as they are; toolbar folders from different browsers become one Bookmarks bar;
  folders with the same name in the same place are merged; empty folders are removed; Firefox "Most visited" smart
  folders are left out. Safari's Reading List becomes a folder called "Reading List". Folder descriptions from
  Firefox stay with their folder.
- **Writes**: `<name>.html` to import, `<name>.csv` (title, url, folder, date added, note) and `<name>-report.md`:
  what was merged, every duplicate removed and where the kept copy is, and links worth a look (local `file:` links,
  entries that aren't web addresses).

Use it when someone is moving to a new browser or computer, has bookmarks spread over several browsers, has
imported the same bookmarks twice, or just wants a cleaner, de-duplicated bookmarks bar.

## Steps

1. **Get the exports.** Ask for each browser's export if they only describe it (`references/import-guide.md` has
   the steps for every browser). An HTML export is easiest everywhere.
2. **Merge.**
   `python scripts/bookmarks.py chrome.html firefox.html --out bookmarks-merged.html`
   Options: `--sort title|added`, `--separate` (each file in its own "From ..." folder instead of merging),
   `--strict` (only identical URLs are duplicates), `--keep-tracking`, `--keep-empty`.
3. **Read the report** and tell them the headline: how many went in, how many duplicates went, which folders were
   merged, and anything in "Worth a look".
4. **Hand over the HTML** with the import steps for their browser. Tell them to delete the old bookmarks first (or
   import into a new profile), otherwise the browser adds the import alongside what's already there. Chrome and Edge
   put an import in a folder called "Imported"; they can drag its contents to the bar.

## Rules

- Never delete anything from the browser yourself; the skill only writes new files.
- Among duplicates, the copy from the first file given wins (within one file, the Bookmarks bar copy): its title,
  folder and note stay. If another copy has the https address, that address is used. If they care which copy
  survives, put that file first.
- Dates the export doesn't have are left out of the HTML (Safari only dates Reading List items), so the browser
  doesn't show the import day as the date added.
- Links aren't checked online (no network), so dead pages stay. Say so if they ask about broken links.
- Compressed Firefox backups (`.jsonlz4`) can't be read without extra software: ask for an HTML export instead.

## Files

- `scripts/bookmark_io.py`: readers (HTML, Chrome JSON, Firefox JSON, Safari plist, CSV) and the HTML/CSV writers.
- `scripts/bookmarks.py`: merging, duplicate rules, cleaning and the report.
- `references/import-guide.md`: export and import steps for each browser, and where profile files live.
- `examples/two_browsers/`: an invented Chrome and Firefox export and the merged result.

## Works well with

Other skills by the same author, on Agensi:
- **CSV to VCF Converter: Contacts for iPhone, Google, Outlook**: for moving contacts to the new phone or computer.
- **Merge Duplicate Contacts: VCF and CSV for Google and iPhone**: the same clean-up for an address book.
