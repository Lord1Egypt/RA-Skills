# Example: Chrome and Firefox bookmarks into one set

`chrome.html` and `firefox.html` are invented exports. They overlap: the same news site saved as http and https,
the same recipe once with a newsletter tracking tag, a "Recipes" folder in both toolbars, an empty folder, a
Firefox "Most Visited" smart folder and a link to a file on one computer.

    python scripts/bookmarks.py examples/two_browsers/chrome.html examples/two_browsers/firefox.html --out examples/two_browsers/output/bookmarks-merged.html

`output/` holds the HTML to import, the CSV and the report. Eight bookmarks go in (one is the "Most Visited" smart
folder, which is left out); five come out in one Bookmarks bar with one Recipes folder, after two duplicates go.
