# Cast characters and reuse auditions

Run commands in the game root or add `--dir "$GAME"`. Resolve `STUDIO` as described in SKILL.md. Read `data` from each JSON result. Use the latest `revision` for every mutation.

## Prepare the cast

- Match the active script and locale. Give each confirmed speaker a consistent, distinct `role`. Studio trims outer whitespace and matches case exactly. Keep unknown speakers blank. Dialogue with an unknown speaker stays in **Dialogue**. Leave music and effects out. Never infer a voice from an unrelated recording or silently group two different characters with the same display name.
- Use a verified existing character image for `cast[].portrait` if available. Supply a game-relative image path up to 32 MB. Omit missing portraits for an initial. Set each line’s `visual` separately for scene context. Leave manual overrides and existing media in place during rescans.
- A top-level `cast` array is optional. Each member can hold `role`, `voiceId`, `label` and `portrait`. Existing line-level `voiceId` values always win. A take’s voice is history, never an implicit assignment.
- Put audition recordings in `lines[].auditions`. Each item has a unique audio `path`, `voiceId`, `label` and its exact spoken `text`. For example, `{"path":"samples/intro.wav","voiceId":"local:reader","label":"Reader","text":"Welcome!"}`. Reserve `local:` for local recordings that cannot synthesize new speech. Put finished recordings in `takes`. Only chosen takes appear in the game preview. Importing a local file does not upload it.

## Set or change a role

The voice picker groups enabled Aniwaffle built-in voices and workspace voices. Project recordings remain playable when their voice is unavailable. Only voices returned by the active catalog or a completed design can synthesize new dialogue from the editor.

1. Read `node "$STUDIO" list -f query=Mio --json`. Check the named role, current default, exceptions, audition text and `effectiveVoiceId`. Preserve approvals and recorded audio. When the creator wants to choose, open **Character voices** and let them switch sample lines and audition candidates there.
2. To use an approved workspace voice, run `node "$STUDIO" cast --input '{"revision":"REV","role":"Mio","voiceId":"VOICE_ID","label":"Warm"}' --json`. Use JSON null for `voiceId` to clear the default. Neither operation generates audio.
3. For a single exception use `node "$STUDIO" edit --input '{"revision":"REV","changes":[{"id":"intro","voiceId":"OTHER_ID"}]}' --json`. Set that field to the empty string to follow the role again. A changed role or script never replaces a chosen take.

## Listen before generating

Reuse an existing take or audition when the speaker, voice and exact script match. If a new sample is needed, confirm the workspace, text and cost scope with the creator first. Run `node "$STUDIO" generate --org WORKSPACE_ID --input '{"revision":"REV","id":"intro","voiceId":"VOICE_ID","audition":true,"confirm":true}' --json`. This stores a candidate separately from recorded takes.

If you left Character voices before assignment, return to the same audition line and expand **Drafts and earlier auditions** to play, download or reuse the recording. Only matching text can be reused as a take.

For Voice Design, use **Character voices** when the CLI and workspace support it. Preview a short line, save to the workspace only on request and wait for ready status before assignment. With the agent CLI, a draft audition uses `draftId` in place of `voiceId`. When assigning its ready voice, pass `"preview":{"id":"intro","path":"RETURNED_PATH"}` in the cast input to associate the draft sample.

Use `node "$STUDIO" keep --input '{"revision":"REV","id":"intro","path":"RETURNED_PATH"}' --json` to reuse a matching audition as a take without another synthesis. It must match the saved text. The creator still chooses a take separately. Preserve the original transcript when revising dialogue.

## Compare one line in rounds

Save the dialogue first. Read `node "$STUDIO" list -f id=intro --json` and check the role, exact words, existing clips, override and effective voice. A round never assigns a role or selects a take. Pick one of these free previews.

- **Character voices → Compare voices** tries 3–5 different voices on the same saved line for a named role. Use real IDs from the workspace or this project. Matching auditions and takes are reused by line, exact text and voice ID. Local IDs require a matching recording.

  ```sh
  node "$STUDIO" round --input '{"mode":"voices","id":"intro","voices":[{"id":"A","label":"Warm"},{"id":"B","label":"Bright"},{"id":"C","label":"Low"}]}' --json
  ```

- **Dialogue → Generate** offers one take using `generate` or 2–5 fresh performances using `round`. The default is three. In `takes` mode pass a single `voice` for this round only. Omit it to use the line override or character default. The default spreads speeds from 0.90× to 1.10×. Set `vary` to false to keep 1.00× throughout. Repeated synthesis at the same settings can sound identical.

  ```sh
  node "$STUDIO" round --input '{"mode":"takes","id":"intro","voice":{"id":"A","label":"Warm"},"count":3,"vary":true}' --json
  ```

Show the line, ordered voices or speeds, reused paths, workspace, `calls` and `characters`. Characters measure text submitted across new calls. Actual billing depends on the workspace. For paid calls, get approval for this exact plan, then run the same command with `--org WORKSPACE_ID` and add `"revision":"REV","confirm":true` to the **original input** using the preview revision. If every voice has a matching clip, omit `--org` and use the same confirmation fields. Do not send the returned plan as input.

Studio saves each finished clip. Its stop button lets the current request finish. If the project or workspace changes or a call fails, inspect the latest list and usage before considering another round. Never automatically repeat a billed request. The latest group opens after a round. Use **All versions** to revisit earlier takes, including partial rounds. Play in order, star a candidate while listening, or switch between it and the pinned choice. Assign a voice with `cast`, reuse a matching audition with `keep`, or approve a performance separately with `choose` only when requested.

## Keep a project shortlist

**Starred & used** shows the current choice first and keeps earlier choices available for reuse. The star filter keeps the current choice for comparison. Role stars apply to that character in this project. Take stars apply to one cue, including imported recordings. Stars never put clips in **Selected audio**. Only current `choices` drive playtest and handoff.

```sh
node "$STUDIO" favorite --input '{"role":"Mio","voice":{"id":"A","label":"Warm"},"enabled":true,"revision":"REV"}' --json
node "$STUDIO" favorite --input '{"id":"intro","take":"PATH","enabled":true,"revision":"NEXT_REV"}' --json
```

Use the returned revision for the next edit. Set `enabled` to false to unstar. Read `favorites` and `used` on cast entries (voice objects) and lines (take paths). A line’s `rounds` hold ordered paths, requested size and mode. Treat missing fields as empty. Preserve this metadata when reconciling an older project. Keep it local to the game.

## Fill untouched lines

1. Run `node "$STUDIO" batch --input '{"role":"Mio"}' --json` for a free preview. It returns the default voice, revision and ordered IDs with text. It excludes other roles, line overrides, saved script changes, originals, takes, choices and matching auditions. Local-only voices have no synthesis queue. The CLI sees saved edits only. Prefer the in-app review if the creator has unsaved text.
2. Show the exact list, count, workspace and voice. Request approval for this scope before sending any text. A prepared batch or a cast choice grants no permission to spend.
3. Submit one approved line at a time. Pin the same approved workspace with `--org` on each invocation. Use `node "$STUDIO" generate --org WORKSPACE_ID --input '{"revision":"REV","id":"intro","text":"Welcome!","batchRole":"Mio","voiceId":"VOICE_ID","confirm":true}' --json` with the exact preview values. Advance only with the revision returned by that call. Stop on cancellation, a changed project, or any error. Inspect recordings and usage after an ambiguous failure. Never automatically retry a paid call, expand the approved list, auto-select, or apply the results.
