# Cleanup guide: running dupe-clean on a real folder

The tool is safe by default (dry run, never deletes), but a document
folder can hold the only copy of something legally important. This guide
covers the habits that keep a cleanup safe.

## Before the first run

1. **Back up the folder.** Copy it somewhere else, or confirm the
   cloud backup is current. The quarantine is reversible, but a backup
   is the real safety net.
2. **Pick one folder, not the whole drive.** Start with one folder of
   contracts or proposals, not `~/Documents`. The report is easier to
   review, and a mistake stays small.
3. **Run the dry run first.** No flags. Read the whole report before
   touching `--quarantine`.

## Reading the report

- **Exact groups** are safe to clean: same bytes, same content. Keep
  the keeper, quarantine the rest.
- **Near groups** need a human look. Open the keeper and one other
  member side by side and check: is the difference a date, a price, a
  clause, or a signature? If any of those differ, both documents matter
  and the group should be left alone.
- **The keeper reason matters.** "Newest" usually means the latest
  version. "Longest" usually means the most complete version. If the
  newest file looks wrong (a draft saved over the final), pick a
  different keeper by hand: move the wrong keeper out of the folder
  first, then re-run.
- **Too short to judge** means under 50 words. Short files are left
  alone because their similarity is mostly noise. If a short file is
  really a duplicate, delete it by hand.
- **Unreadable** means the file could not be opened or parsed. Check the
  file itself; the tool never guesses.

## Quarantining

1. Quarantine to a folder OUTSIDE the scanned folder. Inside is refused.
2. After the run, check the quarantine folder and the receipt. The
   receipt lists every moved file with its original path.
3. Work with the folder for a week. If nothing is missing, delete the
   quarantine folder by hand, in your file manager, when you are sure.
   The tool will not do it for you.
4. If anything is missing, restore from the receipt. One command puts
   every file back.

## What not to do

- Do not quarantine a group you have not opened. The similarity number
  is a heuristic, not a verdict.
- Do not run it on a folder that another program is writing to (a sync
  folder mid-sync, a shared drive mid-upload). Move-then-sync can
  confuse the sync.
- Do not lower the threshold below 0.5 to "find more". At 0.5 the groups
  fill with documents that share a template but differ in every number
  that matters.
- Do not use the tool as a backup strategy. Quarantine is a holding
  area, not an archive.
