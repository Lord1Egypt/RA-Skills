# Example: a family group chat from an iPhone

`_chat.txt` is an invented iPhone export with the usual mix: encryption and "created group" system lines, a
two-line message, a photo, an edited message, a deleted one, a photo left out of the export, a voice note, and
text in three languages.

    python scripts/chat_export.py examples/family_group/_chat.txt --out examples/family_group/output --me Sam --title "Rivera Family" --formats md,csv

`output/` holds the Markdown, CSV and report. Run without `--formats` to get the HTML and PDF as well; given the
whole `.zip`, the HTML shows the photo and plays the voice note, and the PDF prints the photo.
