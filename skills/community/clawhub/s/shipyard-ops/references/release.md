# Release a change and check it is really live

This works for any app with a GitHub repo, made by Shipyard or not. "Done" means the student can open the live address and see the change. A green check or a merged pull request is not that.

## Steps

1. **Say the plan in one line, and list the risky actions.** For example: "Merge pull request 42, apply one database change, then check the live site." The risky actions are the merge, any database change and any redeploy. This is the ops ask-first rule: one clear yes covers exactly the actions on that list for this release, so do not ask again at each step. Something new that was not on the list needs its own yes.
2. **Does the default branch publish on push?** Look at the repo's workflows and the hosting settings. If it does, a merge is a release: say so before merging. Several ready branches go into one release pull request, so one merge is one deploy. A big one follows the review skill's stacked pull requests (`references/ship.md` there).
3. **Wait for green checks with the tool's own wait:** `gh pr checks <number> --watch`. Never a sleep loop in the chat. If a check on the default branch is red or flaky and it blocks the deploy, that is the headline of your next message, not a footnote.
4. **Merge only with the yes from step 1.** If a permission or safety stop blocks the merge, do not try other forms of the same command. Give the student the one command to run and the pull request link, and keep going with the checks that do not need the merge.
5. **Database changes:** apply them, then read back that the change is there (the new column, table or rule exists). A migration file in the repo is not a change in the database.
6. **Check the live address with the script, not by eye:**
   `node "${CLAUDE_PLUGIN_ROOT}/scripts/live-check.mjs" https://<live address> --expect "<text the change adds>" --commit <sha> --repo <owner/name> --wait 300`
   Pass the full 40-character id of the merged commit (`gh pr view <number> --json mergeCommit --jq .mergeCommit.oid`); a short one costs an extra lookup. It waits up to 300 seconds for GitHub to say that commit's production deploy succeeded, then checks the address answers 200, is not a login wall, and has the new text, re-reading the page until the text shows or the 300 seconds run out. If the last line says the commit could not be confirmed, the page checks passed but the deploy was not: do not call it live until step 7 shows the change. Add `--path /<page>` for other pages and `--signed-out-api /api/<route>` for an API route that must answer 401 JSON when signed out.
7. **For anything a person sees,** open the live address in a browser you control, do the one thing the change was for, at phone width too, and keep a screenshot.
8. **Report.** The first line is the live link and one of exactly three words:
   - **saved**: on this computer or on a branch, not in the default branch yet.
   - **merged**: in the default branch, not yet seen live.
   - **live**: you opened the live address and saw the change.

   Then what was checked, what was not, and what is left, each with a link (pull request, live page, deploy).
9. **If the live check fails, say that first.** Do not call it done. Offer to undo it with a revert pull request (`gh pr create` from a branch made with `git revert <merge commit>`), which goes through the same checks.

## Honest limits

- Preview links are often behind a login wall. The script says so instead of passing. Check the real public address, or pass `--bypass-from <NAME>` with the name of a saved hosting bypass value, such as `VERCEL_AUTOMATION_BYPASS_SECRET` (the script reads it and never prints it). It only takes a name with BYPASS in it and refuses every Shipyard key.
- A page drawn in the browser by JavaScript may not have the text in its source. The script then says to use a browser check (step 7).
- No `gh` tool, or a host that does not report deploys to GitHub: the script warns that it could not confirm which commit is live, and stops waiting at once when the repo has no deploys on GitHub at all. Step 7 is then the proof.
