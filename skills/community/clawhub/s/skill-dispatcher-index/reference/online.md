# When the library lacks a skill: look online, let the user decide (skill-dispatcher reference)

Read this when the local index has no fitting skill and the ability will be useful again (not a one-off).

1. Finish the task at hand first (without a skill, just do it directly); do not hold the user up looking for skills.
2. Search skills.sh with 2 to 4 **English** keywords (its catalogue is almost all English; non-English queries are refused):
   ```bash
   python3 <this folder>/scripts/index_skills.py --search-online "product post copywriting"
   ```
   Send only these keywords, never the user's words, file contents or anything about this computer. The script drops results whose names have nothing to do with the request and merges copies of the same skill.
   `npx skills find <keywords>` also works (it is what the find-skills skill uses).
3. Pick the 2 or 3 closest results, open their detail pages (the links in the results) to read the description, then report to the user: name, source repo, installs, which gap it fills, and the install command. For results marked as having a same-name skill installed locally, `--peek` the local one first; it may already do the job.
4. **The user decides whether to install.** Install nothing without a clear "install it".
5. Once they say yes, read the skill's SKILL.md and bundled scripts first, and tell the user whether it runs scripts, uses the network, and which files it reads or writes; after they confirm, install with the command from the results, then rebuild the index (`reference/rebuild.md`).
6. Under "Tasks with no fitting skill" in `SKILLS-NOTES.md`, log what was missing, which candidates came up and what the user decided.
