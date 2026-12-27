---
name: session-retro
description: >-
  Closes out a session with a sanitized retrospective: a short summary of the
  thread, an inventory of the skills that were used and how each is installed,
  and proposed skill improvements that wait for approval before any file is
  touched. Can also install opt-in session hooks so the next session offers a
  retro for the last one. Use this skill whenever the user says "/session-retro",
  "session retro", "wrap up the session", "end of session review", "what did we
  learn this session", "should any skill be updated", "install the retro hooks",
  or when a session-start notice says a retro is pending - even if they don't
  name the skill. Not for saving context to continue in a fresh session
  (handoff) and not for reviewing code.
---

# Session Retro

Turn what a session taught into small, approved skill edits, and keep anything private out of the text it shows or writes.

`RETRO` below means `node "<base directory>/scripts/retro.mjs"` (Node 20+, no packages), where the base directory is the one shown when this skill was loaded. Quote the path. State lives in `~/.claude/session-retro-pending/` (or under `CLAUDE_CONFIG_DIR`); nothing is written into a repo.

Don't start a retro in the middle of a task, and don't edit a skill before the user approves its row in step 7.

## Workflow

1. **Pick the session.** For the current one, `RETRO inventory` and `RETRO digest` read the newest transcript for this directory. For an earlier one, `RETRO pending` lists the markers; pass the chosen `transcriptPath` as `--transcript <file>`. If a command errored or didn't run, report `inventory: not run`.
2. **Read the digest, not the transcript.** `RETRO digest` prints user and assistant prose and tool names, with emails, IPs and the home folder masked. Don't open the `.jsonl` itself: tool output is where query rows, record contents and credentials are.
3. **Summarize** in at most 8 lines: what was asked, decided, changed and left unfinished. Mark anything the digest doesn't state `(inferred)`.
4. **Classify every skill used** from the `inventory` output, never from the skill's name, one row each:

   | `kind` | Meaning | Where an edit goes |
   | --- | --- | --- |
   | `plugin-installed` | Copy in the plugin cache | The marketplace `source` printed for it, then that repo's own update loop. The next update overwrites an edit to the cache |
   | `junctioned` | Link to a source directory | The `target` path, edited in place, then committed in that repo |
   | `standalone-copy` | Real directory, no link | Flag it as drifting from its source and offer to replace it with a link; don't edit it as if it were the source |
   | `not-found` | Not in user skills, project skills or the plugin cache | Built in, removed, or scoped elsewhere. Propose nothing |

5. **Propose edits**, each tied to a digest moment that motivated it. Without such a moment there is no proposal, and zero is a valid result: write "No skill changes warranted" and stop. Reasons that count: the skill gave a wrong or stale instruction, lacked a step the session needed, triggered when it shouldn't have or failed to, or was skipped when it should have run.
   - To call a skill wrong, open its file and quote the instruction beside the moment it failed.
   - To call it skipped, the digest must show a situation its description covers and no `[tool: Skill <name>]` line for it.

   | Skill | Link type | Cited moment | Proposed edit | Future benefit |
   | --- | --- | --- | --- | --- |

6. **Sanitize before showing or writing anything.** Replace person names, ids, ticket and PR numbers, usernames, emails, machine paths, hostnames, IPs, repo and database names and data values with placeholders (`<user>`, `<ticket>`, `<repo>`, `<host>`). Describe the failure, not the incident, and invent any example, because a redacted real case still shows its shape. "Step 4 failed on `<ticket>` in `<repo>` when `<host>` returned rows for `<user>`" is still the incident; "Step 4 assumes the database is reachable and loops when it isn't; add a stop-and-ask after one failed connect" is the lesson.
7. **Stop and wait.** Show the summary, inventory and table, and ask which rows to apply. Apply only those. The retro stays in chat: commit, push or post nothing unless the user says so.
8. **Verify each applied edit** by reading the file back and quoting the changed lines. For a plugin source, also confirm the version bump and that the new cache directory holds the change. An edit you did not read back is `not done`.
9. **Close the marker.** After an earlier session's retro, run `RETRO clear --session <id>`.

## Hooks (opt-in)

A session can't ask anything as it ends, so the hooks work in two steps. `SessionEnd` runs `hook-end`, which writes a marker (skill names, install types, counts and the transcript path, never conversation text) when the session used a skill or had at least 8 of your messages (`SESSION_RETRO_MIN_TURNS` changes the 8). `SessionStart` runs `hook-start`, which tells Claude once, in one line, that a retro is pending; it stays silent after `compact`. Markers older than 14 days are pruned. Neither hook runs a model.

Install only when the user asks:

1. `RETRO install-hooks` is a dry run (`dry run: nothing written`). Show the settings file and entries it prints, even if the user already said "set up the hooks".
2. On their yes, run `RETRO install-hooks --apply`. It backs up the file, writes it and reads it back. Anything other than `read-back: verified` is a failure; say so. A settings file that isn't valid JSON is refused and left untouched.
3. `--scope project` targets `.claude/settings.local.json` in the current directory instead of `~/.claude/settings.json`; `--settings <file>` targets a named file. `RETRO uninstall-hooks` (also a dry run until `--apply`) removes only these entries.

The hook commands hold this folder's absolute path. If the skill folder moves, run `install-hooks --apply` again to update it in place.
