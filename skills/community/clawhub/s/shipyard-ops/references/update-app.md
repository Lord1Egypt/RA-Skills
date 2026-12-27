# Bring an app up to date with Shipyard

A new Shipyard has fixes for the files it once put into the student's app: sign-in, privacy, payments, the error log, the checks. They reach the app only through this step. `which-app.mjs` says when an app is behind. Offer it; do not start it in the middle of other work.

1. Commit what is open and make a branch. Run `node "${CLAUDE_PLUGIN_ROOT}/scripts/update-app.mjs" <appDir> --dry-run` and tell the student in one or two sentences what they get (read "Not released yet" and the versions since theirs in `CHANGELOG.md`), not the file list.
2. Run it without `--dry-run`. Files they never changed are replaced, changed ones are combined, their own pages and deleted files are left alone.
3. **Both changed**: for each file in `.shipyard/update/`, read both marked parts. Keep what the student's app does and take our fix. Write the finished text into the app's own file, then delete `.shipyard/update/`. Never paste a file with `<<<<<<<` marks into the app.
4. **Yours, left alone**: these pages were once ours and are now the student's. Look at what changed in the template's version (`${CLAUDE_PLUGIN_ROOT}/template/<file>`) and bring over only fixes that matter there, for example an error message where a failed read showed "nothing here yet".
5. Own tables: compare with `template/supabase/migrations/` and `template/AGENTS.md`. New rules (length limits, `ACCOUNT_DATA_TABLES`, `on delete cascade`) need a new migration for the student's tables. Never edit a migration that is in the app.
6. `npm install`, `legal-generate.mjs` when the app has legal pages, then `npm run typecheck`, `npm run lint`, `npm test`, `npm run build`. A test that fails now usually names something the app missed: fix the app, not the test.
7. Database first, then the site: `provision-supabase.mjs` (new migrations), `provision-vercel.mjs` (new settings), open a pull request, merge when it is green, deploy, `verify`.

A second run right after says the app has everything. The version is kept in `.shipyard-app.json` (`templateVersion`).
