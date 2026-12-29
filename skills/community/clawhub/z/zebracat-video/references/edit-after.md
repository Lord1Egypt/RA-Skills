# Change a video that is already made

The editor's AI assistant edits, over the API. Paid plans only (a free plan answers 402
`ai_paid_only`, an AppSumo-only plan 403 `ai_not_in_plan`): then send the user the editor link.

| Step | MCP | REST (`/api/v1/public`) |
|------|-----|-------------------------|
| Read the video and the edits it takes | `get_video_edits(task_id)` | `GET /videos/{task_id}/edits` |
| What is said and shown when | `get_timeline(project_id)`: scenes, caption lines, voice and music in seconds; free | — |
| Look at the pictures | `get_video_frames(project_id, at=[…])`: one still per scene, or the frame at a time; free | — |
| Price the edits | `edit_video(task_id, ops, dry_run=true)` | `POST /videos/{task_id}/edits {"ops", "dry_run": true}` |
| Apply (after yes) | `edit_video(task_id, ops, base_rev=<rev>)` | the same body with `"base_rev"` |
| The new link | `get_edited_video(task_id)` once it is rendered | the edit's answer (`render`, `editor_url`) |
| Undo the last edit | `undo_video_edit(task_id)` | — |

Ops (the read lists each one with its args and cost):
- `captions {on}` and `change_line {line, text}`: free, applied at once as one new version. A changed
  caption line does not re-record the narration.
- `reanimate {scene, instruction}`: paid (the editor's re-animate price); the new clip lands in a few minutes.
- `change_voice {description}`, `replace_image {scene, instruction}`: made in the editor for now; the
  answer lists them under `in_editor` with `editor_url`.

Send `dry_run` first: it answers `credits` and the `rev`. Apply with `base_rev` = that `rev`; a `409
rev_conflict` means the video changed: read it again. Rendering the new version is free. CLI: `zebracat video edits` (read), `zebracat video edit` (change).
